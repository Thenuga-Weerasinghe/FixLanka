"""Public, read-only numbers for the home screen, the city map and the transparency dashboard.
Nothing here identifies a reporter."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Office, Report, Ticket, TicketEvent, TicketStatus
from ..services.serialize import iso, ticket_json

router = APIRouter(prefix="/api", tags=["public"])


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    """Totals, per-category counts, the live activity feed and recently fixed tickets."""
    tickets = db.query(Ticket).all()
    now = datetime.now(timezone.utc)
    fixed = [t for t in tickets if t.status == TicketStatus.FIXED and t.fixed_at]
    hours = [(_aware(t.fixed_at) - _aware(t.created_at)).total_seconds() / 3600 for t in fixed]
    by_cat: dict[str, dict] = {}
    for t in tickets:
        c = by_cat.setdefault(t.category, {"category": t.category, "total": 0, "fixed": 0, "open": 0})
        c["total"] += 1
        c["fixed" if t.status == TicketStatus.FIXED else "open"] += 1

    events = db.query(TicketEvent).order_by(TicketEvent.id.desc()).limit(25).all()
    feed = [{"type": e.type, "at": iso(e.created_at), "note": e.note, "code": e.ticket.code,
             "title": e.ticket.title, "category": e.ticket.category, "status": e.ticket.status}
            for e in events if e.type in ("created", "merged", "metoo", "in_progress", "verified",
                                          "fix_rejected", "escalated", "reopened")][:15]
    recent_fixed = sorted(fixed, key=lambda t: _aware(t.fixed_at), reverse=True)[:8]
    return {
        "totals": {
            "tickets": len(tickets),
            "reports": db.query(Report).filter(Report.kind != "rejected").count(),
            "open": sum(t.status == TicketStatus.OPEN for t in tickets),
            "in_progress": sum(t.status == TicketStatus.IN_PROGRESS for t in tickets),
            "fixed": len(fixed),
            "overdue": sum(t.status != TicketStatus.FIXED and _aware(t.deadline) < now for t in tickets),
            "escalated": sum(t.escalated_at is not None for t in tickets),
            "fake_fixes_caught": db.query(TicketEvent).filter(TicketEvent.type == "fix_rejected").count(),
            "avg_fix_hours": round(sum(hours) / len(hours), 1) if hours else None,
            "offices": db.query(Office).count(),
        },
        "by_category": sorted(by_cat.values(), key=lambda c: -c["total"]),
        "feed": feed,
        "recent_fixed": [ticket_json(t) for t in recent_fixed],
    }


@router.get("/tickets")
def all_tickets(status: str | None = None, limit: int = 300, db: Session = Depends(get_db)):
    """Every ticket (newest first) for the city map and the officer map."""
    q = db.query(Ticket)
    if status:
        q = q.filter(Ticket.status == status)
    return [ticket_json(t) for t in q.order_by(Ticket.id.desc()).limit(min(limit, 1000)).all()]
