"""Staff sign-in. Citizens never need an account."""
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..models import AuditLog, StaffUser
from ..services import auth

router = APIRouter(prefix="/api", tags=["staff login"])


class LoginBody(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    """Returns a token. Send it as `Authorization: Bearer <token>` on staff requests.
    5 wrong passwords lock the username for 15 minutes."""
    return auth.login(db, body.username, body.password)


@router.post("/auth/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    auth.logout(db, request)
    return {"ok": True}


@router.get("/auth/me")
def me(user: StaffUser = Depends(auth.current_staff)):
    return auth.user_json(user)


@router.get("/auth/demo-accounts")
def demo_accounts(db: Session = Depends(get_db)):
    """For the login page's one-click demo list (judges). Empty when STAFF_DEMO_ACCOUNTS=0."""
    if not get_settings().staff_demo_accounts:
        return {"password": None, "accounts": []}
    users = db.query(StaffUser).filter(StaffUser.active.is_(True)).order_by(StaffUser.role, StaffUser.id).all()
    return {"password": get_settings().staff_demo_password, "accounts": [auth.user_json(u) for u in users]}


@router.get("/admin/audit", tags=["admin"])
def audit_log(limit: int = 100, db: Session = Depends(get_db), user: StaffUser = Depends(auth.require("admin"))):
    """Latest staff actions: sign-ins, cases opened by investigators, fixes, overrides."""
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 500)).all()
    return [auth.audit_json(a) for a in rows]
