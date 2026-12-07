"""Endpoints the citizen web app calls."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.gemini import Media
from ..config import get_settings
from ..db import get_db
from ..models import Notification, Report, Subscription, Ticket, TicketStatus
from ..services import pipeline
from ..services.geo import distance_m
from ..services.serialize import iso, ticket_json

router = APIRouter(prefix="/api", tags=["citizen"])
settings = get_settings()


async def _read(upload: UploadFile, kind: str) -> bytes:
    data = await upload.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"{kind} is larger than {settings.max_upload_mb} MB.")
    return data


def _blank(value: str | None) -> str | None:
    """Swagger's 'Try it out' sends the placeholder word 'string' for empty fields. Treat it as empty."""
    return None if value is None or value.strip() in ("", "string") else value


@router.post("/reports")
async def create_report(
    lat: float = Form(..., ge=-90, le=90, description="Latitude, e.g. 6.9271"),
    lng: float = Form(..., ge=-180, le=180, description="Longitude, e.g. 79.8612"),
    text: str = Form(""),
    photos: list[UploadFile | str] = File(default=[]),
    audio: UploadFile | str | None = File(default=None),
    reporter_token: str | None = Form(None),
    anonymous: bool = Form(True),
    contact: str | None = Form(None),
    db: Session = Depends(get_db),
):
    """Submit a problem: up to 3 photos, an optional voice note, optional text, and GPS.

    Returns status: created | merged | rejected | emergency. Save `reporter_token` in the
    browser (localStorage) and send it with every later call; it is the user's anonymous identity.
    """
    photos = [p for p in photos if not isinstance(p, str)]      # skip empty Swagger fields
    audio = None if isinstance(audio, str) else audio
    reporter_token, contact = _blank(reporter_token), _blank(contact)
    text = _blank(text) or ""
    if len(photos) > settings.max_photos:
        raise HTTPException(422, f"At most {settings.max_photos} photos.")
    photo_bytes = []
    for p in photos:
        if p.content_type and not p.content_type.startswith("image/"):
            raise HTTPException(415, "Photos must be images.")
        photo_bytes.append(await _read(p, "Photo"))
    voice = Media(await _read(audio, "Voice note"), audio.content_type or "audio/webm") if audio else None
    return await pipeline.submit_report(db, text=text, photos=photo_bytes, audio=voice, lat=lat, lng=lng,
                                        token=reporter_token, anonymous=anonymous, contact=contact)


@router.get("/tickets/nearby")
def nearby(lat: float, lng: float, radius_m: float = 1000, include_fixed: bool = False,
           db: Session = Depends(get_db)):
    q = db.query(Ticket)
    if not include_fixed:
        q = q.filter(Ticket.status.in_(TicketStatus.ACTIVE))
    out = []
    for t in q.all():
        d = distance_m(lat, lng, t.lat, t.lng)
        if d <= radius_m:
            out.append(ticket_json(t) | {"distance_m": round(d)})
    return sorted(out, key=lambda x: x["distance_m"])


@router.get("/tickets/{code}")
def get_ticket(code: str, db: Session = Depends(get_db)):
    t = db.query(Ticket).filter(Ticket.code == code.upper()).first() or \
        (db.get(Ticket, int(code)) if code.isdigit() else None)
    if not t:
        raise HTTPException(404, "Ticket not found.")
    return ticket_json(t, with_events=True)


class TokenBody(BaseModel):
    reporter_token: str | None = None
    reason: str = ""


def _ticket(db: Session, ticket_id: int) -> Ticket:
    t = db.get(Ticket, ticket_id)
    if not t:
        raise HTTPException(404, "Ticket not found.")
    return t


@router.post("/tickets/{ticket_id}/metoo")
def metoo(ticket_id: int, body: TokenBody, db: Session = Depends(get_db)):
    """'Me too': back an existing report instead of filing a new one."""
    return pipeline.add_metoo(db, _ticket(db, ticket_id), body.reporter_token)


@router.post("/tickets/{ticket_id}/reopen")
def reopen(ticket_id: int, body: TokenBody, db: Session = Depends(get_db)):
    if not body.reporter_token:
        raise HTTPException(422, "reporter_token is required.")
    return pipeline.reopen(db, _ticket(db, ticket_id), body.reporter_token, body.reason)


@router.get("/my/reports")
def my_reports(token: str, db: Session = Depends(get_db)):
    reports = db.query(Report).filter(Report.reporter_token == token).order_by(Report.id.desc()).all()
    return [{"kind": r.kind, "created_at": iso(r.created_at), "text": r.text,
             "ticket": ticket_json(r.ticket) if r.ticket else None,
             "reject_reason": (r.ai_json or {}).get("reject_reason") if r.kind == "rejected" else None}
            for r in reports]


class SubscriptionBody(BaseModel):
    token: str
    ticket_id: int | None = None
    lat: float | None = None
    lng: float | None = None
    radius_m: float = 500
    telegram_chat_id: str | None = None


@router.post("/subscriptions")
def subscribe(body: SubscriptionBody, db: Session = Depends(get_db)):
    """Follow a ticket, or every fix within radius_m of a point (e.g. your home)."""
    if body.ticket_id is None and (body.lat is None or body.lng is None):
        raise HTTPException(422, "Give a ticket_id, or lat and lng.")
    s = Subscription(**body.model_dump())
    db.add(s)
    db.commit()
    return {"id": s.id}


@router.get("/notifications")
def notifications(token: str, unread_only: bool = False, db: Session = Depends(get_db)):
    q = db.query(Notification).filter(Notification.token == token)
    if unread_only:
        q = q.filter(Notification.read.is_(False))
    items = q.order_by(Notification.id.desc()).limit(50).all()
    out = [{"id": n.id, "title": n.title, "body": n.body, "ticket_id": n.ticket_id, "read": n.read,
            "at": iso(n.created_at)} for n in items]
    for n in items:
        n.read = True
    db.commit()
    return out
