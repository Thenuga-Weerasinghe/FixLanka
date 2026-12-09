"""Turn DB rows into JSON for the apps. Public views never include reporter identity."""
from datetime import datetime, timezone

from ..models import Ticket, TicketEvent
from .privacy import photo_url

EMERGENCY_NUMBERS = [
    {"name": "Police", "number": "119"},
    {"name": "Fire and rescue", "number": "110"},
    {"name": "Suwa Seriya ambulance", "number": "1990"},
    {"name": "Disaster Management Centre", "number": "117"},
]

REDIRECTS = {
    "crime": "Police 119, or the Tell IGP portal on police.lk",
    "traffic_offence": "Sri Lanka Police e-Traffic app",
    "bribery": "Bribery Commission (CIABOC) hotline 1954",
    "service_request": "Government Information Centre 1919",
}


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def event_json(e: TicketEvent) -> dict:
    return {"type": e.type, "actor": e.actor, "note": e.note, "photo_url": photo_url(e.photo_path),
            "ai": e.ai_json or None, "at": iso(e.created_at)}


def _outline(t: Ticket) -> dict | None:
    """The AI's box around the problem in the BEFORE photo, plus its size estimate."""
    first = next((r for r in t.reports if r.kind == "new"), None)
    ai = (first.ai_json or {}) if first else {}
    box = ai.get("problem_box") or []
    if len(box) != 4 and not ai.get("size_estimate"):
        return None
    return {"box_2d": box if len(box) == 4 else None, "size_estimate": ai.get("size_estimate", "")}


def ticket_json(t: Ticket, with_events: bool = False) -> dict:
    deadline = t.deadline if t.deadline.tzinfo else t.deadline.replace(tzinfo=timezone.utc)
    data = {
        "id": t.id,
        "code": t.code,
        "status": t.status,
        "category": t.category,
        "road_type": t.road_type,
        "severity": t.severity,
        "is_critical": t.is_critical,
        "priority": t.priority,
        "title": t.title,
        "summary": {"en": t.summary_en, "si": t.summary_si, "ta": t.summary_ta},
        "lat": t.lat,
        "lng": t.lng,
        "report_count": t.report_count,
        "office": {"id": t.office.id, "name": t.office.name, "type": t.office.type} if t.office else None,
        "before_photo_url": photo_url(t.before_photo),
        "after_photo_url": photo_url(t.after_photo),
        "deadline": iso(t.deadline),
        "deadline_changes": t.deadline_changes or 0,
        "overdue": t.status != "fixed" and deadline < datetime.now(timezone.utc),
        "escalated": t.escalated_at is not None,
        "created_at": iso(t.created_at),
        "fixed_at": iso(t.fixed_at),
        "ai_confidence": t.ai_confidence,
        "ai_outline": _outline(t),
    }
    if with_events:
        data["timeline"] = [event_json(e) for e in t.events]
    return data
