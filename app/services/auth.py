"""Staff login: accounts, sessions, role checks and the audit log.

Citizens never log in. Staff send `Authorization: Bearer <token>` with every request.
- officer: sees and works only on tickets of their own office
- admin: dashboards, escalations, demo data, audit log, every office
- investigator: only the anonymous cases of their own agency (ciaboc / npc / pnb); every case they open is logged
"""
import hashlib
import hmac
import secrets
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import AuditLog, Office, StaffSession, StaffUser, Ticket

ROLES = ("officer", "admin", "investigator")
AGENCY_NAMES = {"ciaboc": "Bribery Commission (CIABOC)", "npc": "National Police Commission",
                "pnb": "Police narcotics unit"}
_OFFICE_USERNAMES = {"local_council": "council", "rda": "rda", "provincial_rda": "prda", "nwsdb": "nwsdb",
                     "leco": "leco", "ceb": "ceb", "moh": "moh", "irrigation": "irrigation", "cea": "cea",
                     "dmc": "dmc", "railways": "railways", "traffic_police": "traffic"}
_failed: dict[str, list[datetime]] = defaultdict(list)
MAX_FAILED, LOCK_MINUTES = 5, 15


def _hash_pw(salt: str, password: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def create_user(db: Session, username: str, password: str, display_name: str, role: str,
                office_id: int | None = None, agency: str | None = None) -> StaffUser:
    salt = secrets.token_hex(16)
    u = StaffUser(username=username, display_name=display_name, role=role, office_id=office_id, agency=agency,
                  pw_salt=salt, pw_hash=_hash_pw(salt, password))
    db.add(u)
    return u


def seed_staff(db: Session) -> None:
    """Demo accounts: one officer per office, one admin, one investigator per agency. Idempotent:
    an office added later gets its officer account on the next start."""
    pw = get_settings().staff_demo_password
    taken = {u for (u,) in db.query(StaffUser.username).all()}

    def add(username, *args, **kw):
        if username not in taken:
            create_user(db, username, pw, *args, **kw)
            taken.add(username)

    add("admin", "District Secretariat (admin)", "admin")
    for agency, name in AGENCY_NAMES.items():
        add("narcotics" if agency == "pnb" else agency, f"Investigator, {name}", "investigator", agency=agency)
    has_officer = {oid for (oid,) in db.query(StaffUser.office_id).filter(StaffUser.office_id.isnot(None)).all()}
    for o in db.query(Office).order_by(Office.id).all():
        if o.id in has_officer:
            continue
        base = _OFFICE_USERNAMES.get(o.type, o.type.replace("_", ""))
        name = base if base not in taken else f"{base}{o.id}"
        add(name, f"Officer, {o.name}", "officer", office_id=o.id)
    db.commit()


def user_json(u: StaffUser) -> dict:
    return {"username": u.username, "name": u.display_name, "role": u.role, "office_id": u.office_id,
            "office": u.office.name if u.office else None, "agency": u.agency,
            "agency_name": AGENCY_NAMES.get(u.agency or "")}


def login(db: Session, username: str, password: str) -> dict:
    key = username.strip().lower()
    recent = [t for t in _failed[key] if _now() - t < timedelta(minutes=LOCK_MINUTES)]
    _failed[key] = recent
    if len(recent) >= MAX_FAILED:
        raise HTTPException(429, f"Too many wrong passwords. Try again in {LOCK_MINUTES} minutes.")
    u = db.query(StaffUser).filter(StaffUser.username == key, StaffUser.active.is_(True)).first()
    if not u or not hmac.compare_digest(u.pw_hash, _hash_pw(u.pw_salt, password)):
        _failed[key].append(_now())
        raise HTTPException(401, "Wrong username or password.")
    _failed.pop(key, None)
    token = secrets.token_urlsafe(32)
    db.add(StaffSession(token_hash=hashlib.sha256(token.encode()).hexdigest(), user_id=u.id,
                        expires_at=_now() + timedelta(hours=get_settings().staff_session_hours)))
    audit(db, u, "signed in")
    db.commit()
    return {"token": token, "user": user_json(u)}


def logout(db: Session, request: Request) -> None:
    token = _bearer(request)
    if token:
        db.query(StaffSession).filter(StaffSession.token_hash == hashlib.sha256(token.encode()).hexdigest()).delete()
        db.commit()


def _bearer(request: Request) -> str:
    h = request.headers.get("authorization", "")
    return h[7:].strip() if h.lower().startswith("bearer ") else ""


def current_staff(request: Request, db: Session = Depends(get_db)) -> StaffUser:
    token = _bearer(request)
    if not token:
        raise HTTPException(401, "Staff sign-in required.")
    s = db.query(StaffSession).filter(StaffSession.token_hash == hashlib.sha256(token.encode()).hexdigest()).first()
    if not s or _aware(s.expires_at) < _now() or not s.user.active:
        raise HTTPException(401, "Your session has ended. Please sign in again.")
    return s.user


def require(*roles: str):
    def dep(user: StaffUser = Depends(current_staff)) -> StaffUser:
        if user.role not in roles:
            raise HTTPException(403, "Your account can't open this page.")
        return user
    return dep


def check_office(user: StaffUser, office_id: int | None) -> None:
    """Officers may only touch their own office's tickets. Admins may touch any."""
    if user.role == "officer" and user.office_id != office_id:
        raise HTTPException(403, "This ticket belongs to another office.")


def check_ticket(user: StaffUser, t: Ticket) -> None:
    check_office(user, t.office_id)


def audit(db: Session, user: StaffUser, action: str, target: str = "", detail: str = "") -> None:
    db.add(AuditLog(username=user.username, role=user.role, action=action, target=target, detail=detail[:500]))


def audit_json(a: AuditLog) -> dict:
    from .serialize import iso
    return {"at": iso(a.at), "username": a.username, "role": a.role, "action": a.action,
            "target": a.target, "detail": a.detail}
