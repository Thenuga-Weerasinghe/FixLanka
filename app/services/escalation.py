"""Overdue tickets get a formal escalation letter to the office supervisor."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..ai import gemini
from ..config import get_settings
from ..models import Ticket, TicketEvent, TicketStatus
from .notify import notify_ticket

log = logging.getLogger("civic.escalation")
settings = get_settings()


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def overdue_tickets(db: Session) -> list[Ticket]:
    now = datetime.now(timezone.utc)
    return [t for t in db.query(Ticket).filter(Ticket.status.in_(TicketStatus.ACTIVE),
                                               Ticket.escalated_at.is_(None)).all()
            if _aware(t.deadline) < now]


async def escalate(db: Session, t: Ticket) -> dict:
    now = datetime.now(timezone.utc)
    office = t.office
    letter = await gemini.write_escalation_letter(
        supervisor=office.supervisor_name if office else "the Head of Office",
        office=office.name if office else "the responsible office",
        code=t.code, title=t.title, category=t.category, severity=t.severity,
        lat=round(t.lat, 5), lng=round(t.lng, 5), created=_aware(t.created_at).date().isoformat(),
        report_count=t.report_count, deadline=_aware(t.deadline).date().isoformat(),
        overdue_days=max(1, (now - _aware(t.deadline)).days), status=t.status, summary=t.summary_en)
    rel = f"letters/{t.code}.txt"
    (settings.storage_dir / rel).write_text(
        f"To: {office.supervisor_email if office else ''}\nSubject: {letter.subject}\n\n"
        f"{letter.body_en}\n\n----- සිංහල -----\n\n{letter.body_si}\n", encoding="utf-8")
    t.escalated_at = now
    db.add(TicketEvent(ticket=t, type="escalated", actor="Escalation agent",
                       note=letter.subject, ai_json=letter.model_dump() | {"file": rel}))
    db.flush()
    notify_ticket(db, t, f"Escalated: {t.code}", "The repair is overdue, so we've written to the office's supervisor.")
    db.commit()
    log.info("escalated %s", t.code)
    return {"code": t.code, "subject": letter.subject, "letter_url": f"{settings.public_base_url}/media/{rel}",
            "body_en": letter.body_en, "body_si": letter.body_si}


async def run_escalations(db: Session) -> list[dict]:
    return [await escalate(db, t) for t in overdue_tickets(db)]
