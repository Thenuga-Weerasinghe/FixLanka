"""The core flows: a citizen's report coming in, and an officer's fix being checked."""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai import gemini
from ..ai.gemini import Media
from ..ai.schemas import FixVerdict, FixVerdictKind, ReportAnalysis
from ..config import get_settings
from ..models import Report, Ticket, TicketEvent, TicketStatus
from . import privacy
from .geo import distance_m
from .notify import notify, notify_ticket
from .routing import deadline_for, pick_office
from .serialize import EMERGENCY_NUMBERS, REDIRECTS, ticket_json

log = logging.getLogger("civic.pipeline")
settings = get_settings()
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_token() -> str:
    return secrets.token_urlsafe(24)


def _new_code(db: Session) -> str:
    while True:
        code = "LK-" + "".join(secrets.choice(_ALPHABET) for _ in range(5))
        if not db.query(Ticket).filter(Ticket.code == code).first():
            return code


async def _analyze(text: str, photos: list[Media], audio: Media | None, lat, lng) -> tuple[ReportAnalysis, bool]:
    """Real Gemini, falling back to mock rules if the API fails, so the demo never dies."""
    try:
        return await gemini.analyze_report(text, photos, audio, lat, lng), False
    except Exception as e:
        log.exception("Gemini analysis failed, using fallback: %s", e)
        return gemini._mock_analyze(text, photos, audio), True


async def submit_report(db: Session, *, text: str, photos: list[bytes], audio: Media | None,
                        lat: float, lng: float, token: str | None, anonymous: bool,
                        contact: str | None) -> dict:
    if not (text.strip() or photos or audio):
        raise HTTPException(422, "Send a photo, a voice note or a description.")
    token = token or new_token()

    ai_photos = [Media(privacy.normalize(p), "image/jpeg") for p in photos]
    analysis, fallback = await _analyze(text, ai_photos, audio, lat, lng)
    ai = analysis.model_dump(mode="json") | {"fallback": fallback}

    report = Report(reporter_token=token, anonymous=anonymous, contact=None if anonymous else contact,
                    text=text, transcript=analysis.transcript, language=analysis.detected_language,
                    lat=lat, lng=lng, ai_json=ai)

    # 1. Not a public problem -> reject with a pointer to the right channel. Nothing is stored but the text.
    if not analysis.is_public_issue and not analysis.is_emergency:
        report.kind = "rejected"
        db.add(report)
        db.commit()
        return {"status": "rejected", "reporter_token": token, "message": analysis.reject_reason,
                "redirects": REDIRECTS, "analysis": ai}

    # 2. Blur faces and plates, strip EXIF, then store.
    stored = []
    for p in photos:
        clean, _ = await privacy.protect(p)
        stored.append(privacy.save_photo(clean))
    report.photo_paths = stored
    emergency = {"emergency": analysis.is_emergency, "emergency_numbers": EMERGENCY_NUMBERS} \
        if analysis.is_emergency else {}

    if not analysis.is_public_issue:  # emergency only (e.g. a fire): show numbers, no ticket
        report.kind = "emergency"
        db.add(report)
        db.commit()
        return {"status": "emergency", "reporter_token": token, "analysis": ai,
                "message": "This looks like an emergency. Call now.", **emergency}

    # 3. Same problem already reported nearby? Merge instead of creating a second ticket.
    nearby = []
    for t in db.query(Ticket).filter(Ticket.status.in_(TicketStatus.ACTIVE),
                                     Ticket.category == analysis.category.value).all():
        d = distance_m(lat, lng, t.lat, t.lng)
        if d <= settings.duplicate_radius_m:
            nearby.append((d, t))
    for d, t in sorted(nearby, key=lambda x: x[0])[:3]:
        try:
            check = await gemini.compare_same_issue(
                privacy.load_photo(t.before_photo), ai_photos[0] if ai_photos else None,
                analysis.category.value, d, t.summary_en, analysis.summary_en)
        except Exception as e:
            log.warning("duplicate check failed: %s", e)
            continue
        if check.same_issue:
            report.kind = "duplicate"
            report.ticket = t
            t.report_count += 1
            t.severity = max(t.severity, analysis.severity)
            t.is_critical = t.is_critical or analysis.is_critical
            db.add(report)
            db.add(TicketEvent(ticket=t, type="merged", note=f"Duplicate report merged ({d:.0f} m away)",
                               ai_json=check.model_dump()))
            notify(db, token, f"Already reported: {t.code}",
                   f"{t.report_count} people have reported this. We'll tell you when it's fixed.", t)
            db.commit()
            return {"status": "merged", "reporter_token": token, "ticket": ticket_json(t),
                    "message": f"This problem is already reported ({t.report_count} reports). Priority raised.",
                    "follow_up_question": analysis.follow_up_question, "analysis": ai, **emergency}

    # 4. New ticket, routed to the responsible office.
    office = pick_office(db, analysis.category.value, analysis.road_type.value, lat, lng)
    t = Ticket(code=_new_code(db), category=analysis.category.value, road_type=analysis.road_type.value,
               severity=max(1, min(5, analysis.severity)), is_critical=analysis.is_critical or analysis.is_emergency,
               lat=lat, lng=lng, title=analysis.title, summary_en=analysis.summary_en,
               summary_si=analysis.summary_si, summary_ta=analysis.summary_ta,
               before_photo=stored[0] if stored else None, ai_confidence=analysis.confidence,
               office=office, deadline=deadline_for(analysis.severity))
    report.kind = "new"
    report.ticket = t
    db.add_all([t, report,
                TicketEvent(ticket=t, type="created", note=analysis.title, photo_path=t.before_photo, ai_json=ai),
                TicketEvent(ticket=t, type="assigned", note=office.name if office else "No office found")])
    db.flush()
    notify(db, token, f"Report received: {t.code}",
           f"Sent to {office.name if office else 'the responsible office'}. We'll update you.", t)
    db.commit()
    return {"status": "created", "reporter_token": token, "ticket": ticket_json(t),
            "message": f"Sent to {office.name if office else 'the responsible office'}.",
            "follow_up_question": analysis.follow_up_question, "analysis": ai, **emergency}


async def submit_fix(db: Session, ticket: Ticket, *, photo: bytes, lat: float | None, lng: float | None,
                     officer: str, note: str) -> dict:
    if ticket.status == TicketStatus.FIXED:
        raise HTTPException(409, "Ticket is already verified as fixed.")
    clean, _ = await privacy.protect(photo)
    path = privacy.save_photo(clean)
    dist = distance_m(lat, lng, ticket.lat, ticket.lng) if lat is not None and lng is not None else None
    db.add(TicketEvent(ticket=ticket, type="fix_submitted", actor=officer, note=note, photo_path=path))

    if dist is not None and dist > settings.fix_max_distance_m:
        verdict = FixVerdict(verdict=FixVerdictKind.wrong_place, confidence=1.0,
                             reason_en=f"The photo was taken {dist:.0f} m from the reported location.",
                             reason_si=f"ඡායාරූපය ගෙන ඇත්තේ වාර්තා කළ ස්ථානයේ සිට මීටර් {dist:.0f}ක් ඈතිනි.")
    else:
        try:
            verdict = await gemini.verify_fix(privacy.load_photo(ticket.before_photo), Media(clean, "image/jpeg"),
                                              ticket.category, ticket.summary_en, dist)
        except Exception as e:
            # Don't record a rejection the AI never made: roll back and ask the officer to retry.
            log.exception("fix verification failed: %s", e)
            db.rollback()
            raise HTTPException(503, "The AI checker is busy right now. Nothing was saved, please try again "
                                     "in a minute.") from e

    v = verdict.model_dump(mode="json")
    if verdict.verdict == FixVerdictKind.fixed:
        ticket.status = TicketStatus.FIXED
        ticket.fixed_at = datetime.now(timezone.utc)
        ticket.after_photo = path
        db.add(TicketEvent(ticket=ticket, type="verified", actor="AI", note=verdict.reason_en,
                           photo_path=path, ai_json=v))
        db.flush()
        n = notify_ticket(db, ticket, f"Fixed and verified: {ticket.title}",
                          f"{ticket.code} was repaired and the AI confirmed it from photos. "
                          f"Not fixed? Reopen it in the app.")
        v["notified"] = n
    else:
        ticket.status = TicketStatus.IN_PROGRESS
        db.add(TicketEvent(ticket=ticket, type="fix_rejected", actor="AI", note=verdict.reason_en,
                           photo_path=path, ai_json=v))
    db.commit()
    return {"verdict": v, "ticket": ticket_json(ticket, with_events=True)}


def add_metoo(db: Session, ticket: Ticket, token: str | None) -> dict:
    token = token or new_token()
    if ticket.status == TicketStatus.FIXED:
        raise HTTPException(409, "This ticket is already fixed. Reopen it if the problem is back.")
    if any(r.reporter_token == token for r in ticket.reports):
        return {"reporter_token": token, "ticket": ticket_json(ticket), "message": "You already backed this."}
    db.add(Report(ticket=ticket, kind="metoo", reporter_token=token, lat=ticket.lat, lng=ticket.lng))
    ticket.report_count += 1
    db.add(TicketEvent(ticket=ticket, type="metoo", note=f"{ticket.report_count} reports"))
    db.commit()
    return {"reporter_token": token, "ticket": ticket_json(ticket), "message": "Thanks, priority raised."}


def reopen(db: Session, ticket: Ticket, token: str, reason: str) -> dict:
    if not any(r.reporter_token == token for r in ticket.reports):
        raise HTTPException(403, "Only people who reported this ticket can reopen it.")
    if ticket.status != TicketStatus.FIXED:
        raise HTTPException(409, "Ticket is not closed.")
    ticket.status = TicketStatus.IN_PROGRESS
    ticket.fixed_at = None
    ticket.escalated_at = None
    ticket.deadline = deadline_for(ticket.severity)
    db.add(TicketEvent(ticket=ticket, type="reopened", actor="citizen", note=reason))
    db.commit()
    return ticket_json(ticket, with_events=True)
