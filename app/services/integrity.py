"""Integrity mode: anonymous complaints about bribery or misconduct by officials.

The app never decides guilt and never publishes anything. It interviews the citizen,
builds a clean complaint for the right investigating body (CIABOC or the National Police
Commission), and lets the citizen send it themselves.
"""
from __future__ import annotations

import hashlib
import re
import secrets
import time
from collections import defaultdict, deque

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..ai import gemini
from ..ai.gemini import Media
from ..models import IntegrityCase, IntegrityMessage
from .geo import distance_m
from .serialize import iso

BODIES = {
    "ciaboc": {"name": "Commission to Investigate Allegations of Bribery or Corruption (CIABOC)",
               "short": "CIABOC", "hotline": "1954", "email": "ciaboc_gen@ciaboc.gov.lk"},
    "npc": {"name": "National Police Commission, Public Complaints Investigation Division",
            "short": "National Police Commission", "hotline": "1960", "email": ""},
    "pnb": {"name": "Sri Lanka Police, narcotics information line (Police Special Bureau)",
            "short": "Police narcotics line", "hotline": "1997", "email": "1997@police.lk"},
}
HELP = {"name": "National Dangerous Drugs Control Board (NDDCB)", "hotline": "1927",
        "message": "Free, confidential help to stop using drugs: treatment, rehabilitation and counselling, "
                   "for the person and their family. Nobody is reported to the police for calling."}
HOTSPOT_RADIUS_M = 300

INVESTIGATION = {  # what the reporter sees
    "received": "Received by investigators",
    "investigating": "Under investigation",
    "closed_action": "Closed: action taken",
    "closed_insufficient": "Closed: not enough evidence to act",
    "referred": "Referred to another authority",
}
MAX_MESSAGES = 40
FALSE_COMPLAINT_WARNING = ("Making a false complaint is an offence. Only report what you saw or experienced. "
                           "The investigating body, not this app, decides what happened.")
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

# Rate limit kept in memory only (IP addresses are never written to the database).
_recent: dict[str, deque] = defaultdict(deque)
MAX_NEW_CASES_PER_HOUR = 5


def check_rate_limit(client_ip: str) -> None:
    q, now = _recent[client_ip], time.time()
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= MAX_NEW_CASES_PER_HOUR:
        raise HTTPException(429, "Too many complaints from this device in the last hour. Please try later.")
    q.append(now)


def _hash(salt: str, pin: str) -> str:
    return hashlib.sha256(f"{salt}:{pin}".encode()).hexdigest()


def get_case(db: Session, code: str, pin: str) -> IntegrityCase:
    c = db.query(IntegrityCase).filter(IntegrityCase.code == code.upper().strip()).first()
    if not c or not secrets.compare_digest(c.pin_hash, _hash(c.pin_salt, (pin or "").strip())):
        raise HTTPException(404, "No case with that code and PIN.")
    return c


def _conversation_text(conv: list[dict]) -> str:
    return "\n".join(f"{'Citizen' if m['role'] == 'citizen' else 'Assistant'}: {m['text']}" for m in conv)


def _messages(db: Session, c: IntegrityCase) -> list:
    return db.query(IntegrityMessage).filter(IntegrityMessage.case_id == c.id).order_by(IntegrityMessage.id).all()


def _new_replies(db: Session, c: IntegrityCase) -> int:
    """Reporter messages that arrived after the investigators last wrote."""
    count = 0
    for m in reversed(_messages(db, c)):
        if m.sender != "reporter":
            break
        count += 1
    return count


def _add_message(db: Session, c: IntegrityCase, sender: str, text: str) -> None:
    text = (text or "").strip()
    if not text:
        raise HTTPException(422, "Write a message first.")
    if len(text) > 2000:
        raise HTTPException(422, "Please keep it under 2000 characters.")
    if db.query(IntegrityMessage).filter(IntegrityMessage.case_id == c.id).count() >= MAX_MESSAGES:
        raise HTTPException(429, "This case has too many messages. Call the hotline instead.")
    db.add(IntegrityMessage(case_id=c.id, sender=sender, text=text))


def reporter_reply(db: Session, c: IntegrityCase, text: str) -> dict:
    """The anonymous reporter answers the investigators (only possible with code + PIN)."""
    if c.status != "sent":
        raise HTTPException(409, "Send your report first; then you can message the investigators here.")
    _add_message(db, c, "reporter", text)
    db.commit()
    return case_json(db, c)


def investigator_message(db: Session, user, code: str, text: str) -> dict:
    from .auth import audit
    c = _for_agency(db, user, code)
    _add_message(db, c, "investigator", text)
    audit(db, user, "messaged reporter", c.code)
    db.commit()
    return case_json(db, c, for_investigator=True)


def set_investigation(db: Session, user, code: str, status: str, note: str) -> dict:
    from .auth import audit
    if status not in INVESTIGATION:
        raise HTTPException(422, f"Status must be one of: {', '.join(INVESTIGATION)}.")
    c = _for_agency(db, user, code)
    c.investigation = status
    c.public_note = (note or "").strip()[:500] or c.public_note
    db.add(IntegrityMessage(case_id=c.id, sender="system",
                            text=INVESTIGATION[status] + (f": {note.strip()}" if (note or "").strip() else "")))
    audit(db, user, "updated case status", c.code, INVESTIGATION[status])
    db.commit()
    return case_json(db, c, for_investigator=True)


def _for_agency(db: Session, user, code: str) -> IntegrityCase:
    c = db.query(IntegrityCase).filter(IntegrityCase.code == code.strip().upper()).first()
    if not c or (user.agency and c.body != user.agency):
        raise HTTPException(404, "Case not found.")
    return c


def _approx(v: float | None) -> float | None:
    """Round to 3 decimals (~110 m) so the stored point is an area, not a doorstep."""
    return None if v is None else round(float(v), 3)


def _badge_key(badge: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (badge or "").upper())


def case_json(db: Session, c: IntegrityCase, *, for_investigator: bool = False) -> dict:
    facts = c.facts or {}
    body = BODIES.get(c.body, BODIES["ciaboc"])
    urgent = bool(facts.get("still_ongoing")) and facts.get("bribe_paid") != "yes"
    data = {
        "case_code": c.code,
        "status": c.status,
        "body": c.body,
        "body_name": body["name"],
        "hotline": body["hotline"],
        "email": body["email"],
        "anonymity": c.anonymity,
        "facts": {k: facts.get(k) for k in ("kind", "official_type", "badge_number", "rank_or_role",
                                            "official_name", "station_or_office", "date", "time", "place",
                                            "amount_lkr", "what_happened_en", "vehicle_numbers", "witnesses",
                                            "still_ongoing", "bribe_paid", "drug_activity", "drug_types",
                                            "time_pattern", "near_school", "people_description")},
        "missing_fields": facts.get("missing_fields", []),
        "next_question": facts.get("next_question", "") if c.status == "interviewing" else "",
        "conversation": c.conversation,
        "urgent": urgent,
        "urgent_message": (f"If the payment hasn't happened yet, call {body['short']} on {body['hotline']} now: "
                           f"investigators can act before the money is paid.") if urgent else "",
        "letter": c.letter or None,
        "warning": FALSE_COMPLAINT_WARNING,
        "safety_note": ("For your safety: don't watch, follow, photograph or confront anyone. "
                        "If someone is in danger right now, call 119.") if c.body == "pnb" else "",
        "has_location": c.lat is not None,
        "investigation": c.investigation,
        "investigation_label": INVESTIGATION.get(c.investigation or "", "Waiting for investigators" if c.status == "sent" else ""),
        "public_note": c.public_note or "",
        "messages": [{"from": m.sender, "text": m.text, "at": iso(m.created_at)} for m in _messages(db, c)],
    }
    if for_investigator:
        data["contact"] = c.contact if c.anonymity == "confidential" else None
        data["created_at"] = iso(c.created_at)
        data["lat"], data["lng"] = c.lat, c.lng
        data["same_badge_reports"] = (db.query(IntegrityCase).filter(IntegrityCase.badge_key == c.badge_key).count()
                                      if c.badge_key else 1)
    return data


async def _update_from_ai(c: IntegrityCase, audio: Media | None) -> None:
    ex = await gemini.extract_integrity(_conversation_text(c.conversation), audio)
    conv = list(c.conversation)
    if ex.transcript and conv:
        conv[-1] = {**conv[-1], "text": (conv[-1]["text"] + " " + ex.transcript).strip()}
    c.conversation = conv
    c.facts = ex.model_dump(mode="json")
    c.body = ex.body.value if ex.body.value != "none" else c.body
    c.badge_key = _badge_key(ex.badge_number)
    if ex.next_question:
        c.conversation = [*c.conversation, {"role": "ai", "text": ex.next_question}]
        c.status = "interviewing"
    else:
        c.status = "ready"


async def start(db: Session, *, text: str, audio: Media | None, anonymity: str, contact: str | None,
                lat: float | None = None, lng: float | None = None) -> dict:
    if not (text.strip() or audio):
        raise HTTPException(422, "Tell us what happened, by text or voice.")
    conv = [{"role": "citizen", "text": text.strip() or "(voice note)"}]
    ex = await gemini.extract_integrity(_conversation_text(conv), audio)
    if ex.seeking_help:
        return {"status": "help", "help": HELP,
                "message": ex.redirect or "Someone needs help to stop using drugs. Call 1927."}
    if not ex.is_integrity_case:
        return {"status": "redirect", "message": ex.redirect or "This doesn't look like misconduct by an official."}
    pin = f"{secrets.randbelow(10**6):06d}"
    salt = secrets.token_hex(8)
    code = "IC-" + "".join(secrets.choice(_ALPHABET) for _ in range(8))
    c = IntegrityCase(code=code, pin_salt=salt, pin_hash=_hash(salt, pin),
                      anonymity="confidential" if anonymity == "confidential" else "anonymous",
                      contact=contact if anonymity == "confidential" else None, conversation=conv,
                      lat=_approx(lat), lng=_approx(lng))
    if ex.transcript:
        conv[0]["text"] = (text.strip() + " " + ex.transcript).strip()
    c.facts = ex.model_dump(mode="json")
    c.body = ex.body.value
    c.badge_key = _badge_key(ex.badge_number)
    if ex.next_question:
        c.conversation = [*conv, {"role": "ai", "text": ex.next_question}]
    else:
        c.status = "ready"
    db.add(c)
    db.commit()
    return case_json(db, c) | {"pin": pin, "pin_note": "Write down your case code and PIN. They are the only way "
                                                        "to see this case again; we can't recover them."}


async def answer(db: Session, c: IntegrityCase, *, text: str, audio: Media | None) -> dict:
    if c.status in ("prepared", "sent"):
        raise HTTPException(409, "This complaint is already prepared.")
    c.conversation = [*c.conversation, {"role": "citizen", "text": text.strip() or "(voice note)"}]
    await _update_from_ai(c, audio)
    db.commit()
    return case_json(db, c)


async def finalize(db: Session, c: IntegrityCase) -> dict:
    body = BODIES.get(c.body, BODIES["ciaboc"])
    facts = {k: v for k, v in (c.facts or {}).items()
             if k not in ("missing_fields", "next_question", "is_integrity_case", "redirect", "transcript",
                          "detected_language", "body") and v not in ("", None, [])}
    letter = await gemini.write_complaint(body["name"], c.code, facts)
    c.letter = letter.model_dump() | {"to": body["name"], "email": body["email"], "hotline": body["hotline"]}
    c.status = "prepared"
    db.commit()
    return case_json(db, c)


def submit_anonymously(db: Session, c: IntegrityCase) -> dict:
    """Deliver the report through FixLanka's own channel, so the agency never sees the citizen's email
    or phone. In this build it lands in the investigators' inbox (#/investigator); in production the
    server would also forward it from FixLanka's own address / the agency's API. Nothing about the
    sender is stored: no IP, no device, no account."""
    if c.status not in ("prepared", "sent"):
        raise HTTPException(409, "Prepare the complaint first.")
    from datetime import datetime, timezone
    c.letter = {**(c.letter or {}), "delivered": {"via": "FixLanka anonymous channel",
                                                   "at": iso(datetime.now(timezone.utc))}}
    c.status = "sent"
    db.commit()
    return case_json(db, c)


def mark_sent(db: Session, c: IntegrityCase) -> dict:
    if c.status != "prepared":
        raise HTTPException(409, "Prepare the complaint first.")
    c.status = "sent"
    db.commit()
    return case_json(db, c)


def _visible(db: Session, agency: str | None):
    q = db.query(IntegrityCase).filter(IntegrityCase.status.in_(("prepared", "sent", "ready")))
    if agency:
        q = q.filter(IntegrityCase.body == agency)
    return q.order_by(IntegrityCase.id.desc())


def investigator_list(db: Session, agency: str | None) -> list[dict]:
    """Summaries only (no conversation, no contact). The full case is behind investigator_open, which is logged."""
    out = []
    for c in _visible(db, agency).all():
        full = case_json(db, c, for_investigator=True)
        f = c.facts or {}
        out.append({k: full.get(k) for k in ("case_code", "status", "body", "body_name", "hotline", "created_at",
                                            "same_badge_reports", "lat", "lng", "anonymity")}
                   | {"summary": (f.get("what_happened_en") or "")[:160], "kind": f.get("kind", ""),
                      "near_school": bool(f.get("near_school")), "sample": bool(f.get("sample")),
                      "delivered": bool((c.letter or {}).get("delivered")),
                      "investigation": c.investigation, "new_replies": _new_replies(db, c)})
    return out


def investigator_open(db: Session, user, code: str) -> dict:
    from .auth import audit
    c = db.query(IntegrityCase).filter(IntegrityCase.code == code.strip().upper()).first()
    if not c or (user.agency and c.body != user.agency):
        raise HTTPException(404, "Case not found.")
    audit(db, user, "opened anonymous case", c.code, f"{BODIES.get(c.body, {}).get('short', c.body)}")
    if c.status == "sent" and not c.investigation:  # first look by the right agency = received
        c.investigation = "received"
        db.add(IntegrityMessage(case_id=c.id, sender="system", text=INVESTIGATION["received"]))
    db.commit()
    return case_json(db, c, for_investigator=True)


def hotspots(db: Session, agency: str | None = None) -> dict:
    """Investigator view: separate anonymous drug reports that point at the same area (within 300 m).
    2 reports = pattern, 3+ = hotspot. Also badge numbers named by more than one complaint.
    A pattern is a reason to look, never proof."""
    drug = [] if agency not in (None, "pnb") else \
        [c for c in db.query(IntegrityCase).filter(IntegrityCase.body == "pnb").all() if c.lat is not None]
    clusters: list[dict] = []
    for c in sorted(drug, key=lambda x: x.id):
        for cl in clusters:
            if distance_m(cl["lat"], cl["lng"], c.lat, c.lng) <= HOTSPOT_RADIUS_M:
                cl["cases"].append(c)
                n = len(cl["cases"])
                cl["lat"] += (c.lat - cl["lat"]) / n
                cl["lng"] += (c.lng - cl["lng"]) / n
                break
        else:
            clusters.append({"lat": c.lat, "lng": c.lng, "cases": [c]})
    out = []
    for cl in clusters:
        cases = cl["cases"]
        facts = [x.facts or {} for x in cases]
        types = sorted({t.strip() for f in facts for t in (f.get("drug_types") or "").split(",") if t.strip()})
        out.append({
            "lat": round(cl["lat"], 4), "lng": round(cl["lng"], 4), "reports": len(cases),
            "level": "hotspot" if len(cases) >= 3 else "pattern" if len(cases) == 2 else "single",
            "near_school": any(f.get("near_school") for f in facts),
            "drug_types": types,
            "time_patterns": sorted({f.get("time_pattern") for f in facts if f.get("time_pattern")}),
            "places": sorted({f.get("place") for f in facts if f.get("place")}),
            "latest": iso(max(x.created_at for x in cases)),
            "case_codes": [x.code for x in cases],
        })
    out.sort(key=lambda h: (-h["reports"], not h["near_school"]))
    badges: dict[str, list[IntegrityCase]] = defaultdict(list)
    bq = db.query(IntegrityCase).filter(IntegrityCase.badge_key != "")
    if agency:
        bq = bq.filter(IntegrityCase.body == agency)
    for c in bq.all():
        badges[c.badge_key].append(c)
    badge_patterns = sorted(
        [{"badge": (cs[0].facts or {}).get("badge_number") or k, "reports": len(cs),
          "stations": sorted({(x.facts or {}).get("station_or_office") for x in cs if (x.facts or {}).get("station_or_office")}),
          "kinds": sorted({(x.facts or {}).get("kind") for x in cs if (x.facts or {}).get("kind")}),
          "case_codes": [x.code for x in cs]}
         for k, cs in badges.items() if len(cs) >= 2], key=lambda b: -b["reports"])
    return {"radius_m": HOTSPOT_RADIUS_M, "hotspots": out, "badge_patterns": badge_patterns}
