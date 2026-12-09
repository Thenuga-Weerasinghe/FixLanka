"""Integrity mode endpoints: anonymous complaints about bribery or misconduct by officials."""
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.gemini import Media
from ..db import get_db
from ..models import IntegrityCase
from ..models import StaffUser
from ..services import auth, integrity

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
                lat: str | None = Form(None), lng: str | None = Form(None),
                db: Session = Depends(get_db)):
    """Start an anonymous report: bribery / police misconduct, or drug dealing in your area.
    Text and/or a voice note, no photo needed. Optional lat/lng (drug reports) is rounded to ~110 m.
    Returns a case_code and a 6-digit pin (shown ONCE), plus the AI's first follow-up question.
    status: interviewing (answer next_question) | ready (call finalize) | redirect (not a case)
    | help (someone wants to quit drugs: NDDCB 1927, no case is created)."""
    integrity.check_rate_limit(request.client.host if request.client else "unknown")
    return await integrity.start(db, text=_clean(text) or "", audio=await _audio(audio),
                                 anonymity=anonymity, contact=_clean(contact),
                                 lat=_num(lat, -90, 90), lng=_num(lng, -180, 180))


@router.post("/integrity/{code}/answer")
async def answer(code: str, pin: str = Form(...), text: str = Form(""),
                 audio: UploadFile | str | None = File(default=None), db: Session = Depends(get_db)):
    """Answer the AI's question. Returns the updated case and the next question (or status ready)."""
    c = integrity.get_case(db, code, pin)
    return await integrity.answer(db, c, text=_clean(text) or "", audio=await _audio(audio))


def _num(v: str | None, lo: float, hi: float) -> float | None:
    try:
        x = float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return x if lo <= x <= hi else None


class PinBody(BaseModel):
    pin: str


@router.post("/integrity/{code}/view")
def view(code: str, body: PinBody, db: Session = Depends(get_db)):
    """Track a case with its code + PIN (POST so the PIN never appears in a URL)."""
    return integrity.case_json(db, integrity.get_case(db, code, body.pin))


class ReplyBody(BaseModel):
    pin: str
    text: str


@router.post("/integrity/{code}/messages")
def reply(code: str, body: ReplyBody, db: Session = Depends(get_db)):
    """The anonymous reporter answers an investigator's question. Only the code + PIN prove who may write."""
    return integrity.reporter_reply(db, integrity.get_case(db, code, body.pin), body.text)


@router.post("/integrity/{code}/finalize")
async def finalize(code: str, body: PinBody, db: Session = Depends(get_db)):
    """AI writes the formal complaint (English + Sinhala) addressed to CIABOC or the NPC."""
    return await integrity.finalize(db, integrity.get_case(db, code, body.pin))


@router.post("/integrity/{code}/submit")
def submit(code: str, body: PinBody, db: Session = Depends(get_db)):
    """Send the prepared report anonymously through FixLanka: the agency receives it from FixLanka, never
    from the citizen's own email or phone. It appears at once in the investigators' inbox."""
    return integrity.submit_anonymously(db, integrity.get_case(db, code, body.pin))


@router.post("/integrity/{code}/mark-sent")
def mark_sent(code: str, body: PinBody, db: Session = Depends(get_db)):
    """The citizen confirms they sent it themselves (by post, hotline or their own email)."""
    return integrity.mark_sent(db, integrity.get_case(db, code, body.pin))


@router.get("/admin/integrity", tags=["admin"])
def investigator_list(db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("investigator"))):
    """Investigators' inbox: only their own agency's cases (CIABOC: bribery, NPC: police conduct,
    narcotics: drug reports). Summaries only; opening a case is logged."""
    return integrity.investigator_list(db, user.agency)


@router.get("/admin/integrity/{code}", tags=["admin"])
def investigator_open(code: str, db: Session = Depends(get_db),
                      user: StaffUser = Depends(auth.require("investigator"))):
    """Full case. Writes an audit-log line: who opened which case, when."""
    return integrity.investigator_open(db, user, code)


@router.get("/admin/integrity-patterns", tags=["admin"])
def patterns(db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("investigator"))):
    """Drug-report hotspots (narcotics) and badge numbers in several complaints (CIABOC / NPC).
    Patterns are leads to look into, never proof."""
    return integrity.hotspots(db, user.agency)


class StatusBody(BaseModel):
    status: str
    note: str = ""


class MessageBody(BaseModel):
    text: str


@router.post("/admin/integrity/{code}/status", tags=["admin"])
def set_status(code: str, body: StatusBody, db: Session = Depends(get_db),
               user: StaffUser = Depends(auth.require("investigator"))):
    """received | investigating | closed_action | closed_insufficient | referred. The reporter sees it with
    their code + PIN, with the note. Audit-logged."""
    return integrity.set_investigation(db, user, code, body.status, body.note)


@router.post("/admin/integrity/{code}/messages", tags=["admin"])
def ask_reporter(code: str, body: MessageBody, db: Session = Depends(get_db),
                 user: StaffUser = Depends(auth.require("investigator"))):
    """Ask the anonymous reporter a question. They see it next time they open the case. Audit-logged."""
    return integrity.investigator_message(db, user, code, body.text)
