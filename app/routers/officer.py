"""Endpoints for the officer dashboard and the supervisor/admin.

Staff sign in at POST /api/auth/login. Officers only see and work on their own office's tickets;
admins see every office. The office list and the scoreboard stay public (transparency).
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.schemas import Category, RoadType
from ..db import get_db
from ..models import Office, StaffUser, Ticket, TicketEvent, TicketStatus
from ..services import auth
from ..services import demo, escalation, pipeline
from ..services.routing import deadline_for
from ..services.notify import notify_ticket
from ..services.serialize import ticket_json

MAX_DEADLINE_DAYS = 90

router = APIRouter(prefix="/api", tags=["officer"])


def _ticket(db: Session, ticket_id: int) -> Ticket:
    t = db.get(Ticket, ticket_id)
    if not t:
        raise HTTPException(404, "Ticket not found.")
    return t


@router.get("/offices")
def offices(db: Session = Depends(get_db)):
    return [{"id": o.id, "name": o.name, "type": o.type, "area": o.area_name} for o in db.query(Office).all()]


@router.get("/offices/{office_id}/tickets")
def office_tickets(office_id: int, status: str | None = None, db: Session = Depends(get_db),
                   user: StaffUser = Depends(auth.require("officer", "admin"))):
    """Inbox for one office, most urgent first. Officers: their own office only."""
    auth.check_office(user, office_id)
    q = db.query(Ticket).filter(Ticket.office_id == office_id)
    if status:
        q = q.filter(Ticket.status == status)
    tickets = sorted(q.all(), key=lambda t: (t.status == TicketStatus.FIXED, -t.priority, t.deadline))
    return [ticket_json(t) for t in tickets]


class StatusBody(BaseModel):
    status: str  # "in_progress" (fixed is only reachable through /fix)
    officer: str = "Officer"
    note: str = ""


@router.post("/tickets/{ticket_id}/status")
def set_status(ticket_id: int, body: StatusBody, db: Session = Depends(get_db),
               user: StaffUser = Depends(auth.require("officer", "admin"))):
    t = _ticket(db, ticket_id)
    auth.check_ticket(user, t)
    if body.status != TicketStatus.IN_PROGRESS:
        raise HTTPException(422, "Only 'in_progress' can be set here. Use /fix with a photo to close a ticket.")
    if t.status == TicketStatus.FIXED:
        raise HTTPException(409, "Ticket is already fixed.")
    t.status = TicketStatus.IN_PROGRESS
    db.add(TicketEvent(ticket=t, type="in_progress", actor=user.display_name, note=body.note))
    auth.audit(db, user, "started work", t.code)
    db.commit()
    return ticket_json(t, with_events=True)


@router.post("/tickets/{ticket_id}/fix")
async def submit_fix(ticket_id: int, photo: UploadFile = File(...), lat: float | None = Form(None),
                     lng: float | None = Form(None), note: str = Form(""),
                     db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("officer", "admin"))):
    """Officer uploads the AFTER photo. The AI compares it with the BEFORE photo.
    verdict: fixed -> ticket closed and everyone notified; otherwise it stays open."""
    t = _ticket(db, ticket_id)
    auth.check_ticket(user, t)
    out = await pipeline.submit_fix(db, t, photo=await photo.read(), lat=lat, lng=lng,
                                    officer=user.display_name, note=note)
    auth.audit(db, user, "submitted fix photo", t.code, str(out["verdict"].get("verdict", "")))
    db.commit()
    return out


class OverrideBody(BaseModel):
    category: Category | None = None
    road_type: RoadType | None = None
    severity: int | None = None
    office_id: int | None = None
    officer: str = "Officer"
    note: str = ""


@router.patch("/tickets/{ticket_id}")
def override(ticket_id: int, body: OverrideBody, db: Session = Depends(get_db),
             user: StaffUser = Depends(auth.require("officer", "admin"))):
    """Human in the loop: correct what the AI decided. Every change is logged."""
    t = _ticket(db, ticket_id)
    auth.check_ticket(user, t)
    changes = {}
    for field in ("category", "road_type", "severity", "office_id"):
        value = getattr(body, field)
        if value is None:
            continue
        value = value.value if hasattr(value, "value") else value
        if field == "office_id" and not db.get(Office, value):
            raise HTTPException(404, "Office not found.")
        changes[field] = {"from": getattr(t, field), "to": value}
        setattr(t, field, value)
    if "severity" in changes:
        t.deadline = deadline_for(t.severity, t.created_at)
    db.add(TicketEvent(ticket=t, type="ai_override", actor=user.display_name, note=body.note, ai_json=changes))
    auth.audit(db, user, "corrected AI", t.code, ", ".join(changes))
    db.commit()
    return ticket_json(t, with_events=True)


# ---------------------------------------------------------------- admin / supervisor

class DeadlineBody(BaseModel):
    deadline: datetime
    reason: str


@router.post("/tickets/{ticket_id}/deadline", tags=["officer"])
def set_deadline(ticket_id: int, body: DeadlineBody, db: Session = Depends(get_db),
                 user: StaffUser = Depends(auth.require("officer", "admin"))):
    """The officer sets the repair deadline (the AI only suggests one from severity).
    A reason is required, the change is shown on the public timeline, the reporters are told,
    and it is written to the audit log, so deadlines can't be pushed back quietly."""
    t = _ticket(db, ticket_id)
    auth.check_ticket(user, t)
    if t.status == TicketStatus.FIXED:
        raise HTTPException(409, "This ticket is already fixed.")
    reason = (body.reason or "").strip()
    if len(reason) < 5:
        raise HTTPException(422, "Give a short reason (at least 5 characters). Citizens will see it.")
    now = datetime.now(timezone.utc)
    # Store in UTC (SQLite keeps no time zone): 5 pm Colombo time must not become 5 pm UTC.
    new = (body.deadline if body.deadline.tzinfo else body.deadline.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    created = escalation._aware(t.created_at)
    if new <= now + timedelta(hours=1):
        raise HTTPException(422, "The new deadline must be at least an hour from now.")
    if new > created + timedelta(days=MAX_DEADLINE_DAYS):
        raise HTTPException(422, f"A deadline can be at most {MAX_DEADLINE_DAYS} days after the report.")
    old = escalation._aware(t.deadline)
    t.deadline = new
    t.deadline_changes = (t.deadline_changes or 0) + 1
    later = new > old
    note = f"{'Extended' if later else 'Brought forward'}: {old:%d %b} → {new:%d %b %Y}. Reason: {reason}"
    db.add(TicketEvent(ticket=t, type="deadline_changed", actor=user.display_name, note=note))
    auth.audit(db, user, "changed deadline", t.code, note)
    notify_ticket(db, t, f"New repair date for {t.code}",
                  f"The office set a new deadline: {new:%d %b %Y}. Reason: {reason}")
    db.commit()
    return ticket_json(t, with_events=True)


@router.post("/admin/escalations/run", tags=["admin"])
async def run_escalations(use_agent: bool = False, db: Session = Depends(get_db),
                          user: StaffUser = Depends(auth.require("admin"))):
    """Escalate every overdue ticket. use_agent=true runs the Google ADK agent (needs GEMINI_API_KEY)."""
    if use_agent:
        from ..ai.agents import run_escalation_agent
        return {"mode": "adk_agent", "summary": await run_escalation_agent()}
    return {"mode": "direct", "escalated": await escalation.run_escalations(db)}


@router.post("/admin/demo/age/{ticket_id}", tags=["admin"])
def demo_age(ticket_id: int, days: int = 8, db: Session = Depends(get_db),
             user: StaffUser = Depends(auth.require("officer", "admin"))):
    """DEMO ONLY: move a ticket's dates back so it is overdue (the 'fast-forward 7 days' moment)."""
    t = _ticket(db, ticket_id)
    auth.check_ticket(user, t)
    shift = timedelta(days=days)
    t.created_at -= shift
    t.deadline = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    return ticket_json(t)


@router.post("/admin/demo/seed", tags=["admin"])
def demo_seed(db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("admin"))):
    """DEMO ONLY: add 20 sample tickets across all 12 departments, plus 7 sample Integrity cases (bribery, police,
    drug reports forming a hotspot), so the map and dashboards aren't empty. All marked as sample data."""
    return {"added": demo.seed_sample_city(db)}


@router.post("/admin/demo/reset", tags=["admin"])
def demo_reset(confirm: str = "", db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("admin"))):
    """DEMO ONLY: delete all tickets, reports, notifications and Integrity cases. Offices stay.
    Pass confirm=DELETE to run it."""
    if confirm != "DELETE":
        raise HTTPException(400, "Add ?confirm=DELETE to really delete everything.")
    demo.reset_all(db)
    return {"ok": True}


@router.get("/admin/scoreboard", tags=["admin"])
def scoreboard(db: Session = Depends(get_db)):
    """Offices ranked by verified-fix rate, then average days to fix."""
    rows = []
    for o in db.query(Office).all():
        ts = o.tickets
        fixed = [t for t in ts if t.status == TicketStatus.FIXED and t.fixed_at]
        days = [(escalation._aware(t.fixed_at) - escalation._aware(t.created_at)).total_seconds() / 86400
                for t in fixed]
        rows.append({"office": o.name, "total": len(ts), "fixed": len(fixed),
                     "open": len(ts) - len(fixed),
                     "escalated": sum(1 for t in ts if t.escalated_at),
                     "deadline_changes": sum(t.deadline_changes or 0 for t in ts),
                     "fix_rate": round(len(fixed) / len(ts), 2) if ts else None,
                     "avg_days_to_fix": round(sum(days) / len(days), 1) if days else None})
    return sorted(rows, key=lambda r: (-(r["fix_rate"] or 0), r["avg_days_to_fix"] or 1e9))
