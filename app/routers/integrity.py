"""Integrity mode endpoints: anonymous complaints about bribery or misconduct by officials."""
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.gemini import Media
from ..db import get_db
from ..models import IntegrityCase
from ..services import integrity

router = APIRouter(prefix="/api", tags=["integrity"])


async def _audio(audio) -> Media | None:
    if audio is None or isinstance(audio, str):
        return None
    return Media(await audio.read(), audio.content_type or "audio/webm")


def _clean(v: str | None) -> str | None:
    return None if v is None or v.strip() in ("", "string") else v


@router.post("/integrity/start")
async def start(request: Request, text: str = Form(""), audio: UploadFile | str | None = File(default=None),
                anonymity: str = Form("anonymous"), contact: str | None = Form(None),
                db: Session = Depends(get_db)):
    """Start an anonymous complaint. Text and/or a voice note, no photo needed.
    Returns a case_code and a 6-digit pin (shown ONCE), plus the AI's first follow-up question.
    status: interviewing (answer next_question) | ready (call finalize) | redirect (not an integrity case)."""
    integrity.check_rate_limit(request.client.host if request.client else "unknown")
    return await integrity.start(db, text=_clean(text) or "", audio=await _audio(audio),
                                 anonymity=anonymity, contact=_clean(contact))


@router.post("/integrity/{code}/answer")
async def answer(code: str, pin: str = Form(...), text: str = Form(""),
                 audio: UploadFile | str | None = File(default=None), db: Session = Depends(get_db)):
    """Answer the AI's question. Returns the updated case and the next question (or status ready)."""
    c = integrity.get_case(db, code, pin)
    return await integrity.answer(db, c, text=_clean(text) or "", audio=await _audio(audio))


class PinBody(BaseModel):
    pin: str


@router.post("/integrity/{code}/view")
def view(code: str, body: PinBody, db: Session = Depends(get_db)):
    """Track a case with its code + PIN (POST so the PIN never appears in a URL)."""
    return integrity.case_json(db, integrity.get_case(db, code, body.pin))


@router.post("/integrity/{code}/finalize")
async def finalize(code: str, body: PinBody, db: Session = Depends(get_db)):
    """AI writes the formal complaint (English + Sinhala) addressed to CIABOC or the NPC."""
    return await integrity.finalize(db, integrity.get_case(db, code, body.pin))


@router.post("/integrity/{code}/mark-sent")
def mark_sent(code: str, body: PinBody, db: Session = Depends(get_db)):
    """The citizen confirms they sent it (by email, hotline or post)."""
    return integrity.mark_sent(db, integrity.get_case(db, code, body.pin))


@router.get("/admin/integrity", tags=["admin"])
def investigator_list(db: Session = Depends(get_db)):
    """Investigator view (demo: no login). Never public. Shows how many separate reports name the
    same badge number: a pattern to look into, never proof."""
    cases = db.query(IntegrityCase).filter(IntegrityCase.status.in_(("prepared", "sent", "ready"))) \
        .order_by(IntegrityCase.id.desc()).all()
    return [integrity.case_json(db, c, for_investigator=True) for c in cases]
