"""Database tables.

A Report is one citizen's submission. A Ticket is the real-world problem.
Several reports (duplicates, "me too") can point at one ticket.
"""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


class TicketStatus:
    OPEN = "open"                # routed, waiting for the office
    IN_PROGRESS = "in_progress"  # officer is working on it (also after a rejected fix or a reopen)
    FIXED = "fixed"              # AI verified the fix
    ALL = (OPEN, IN_PROGRESS, FIXED)
    ACTIVE = (OPEN, IN_PROGRESS)


class Office(Base):
    __tablename__ = "offices"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    # rda | provincial_rda | local_council | nwsdb | electricity
    type: Mapped[str] = mapped_column(String(40), index=True)
    area_name: Mapped[str] = mapped_column(String(200), default="")
    center_lat: Mapped[float] = mapped_column(Float)
    center_lng: Mapped[float] = mapped_column(Float)
    radius_km: Mapped[float] = mapped_column(Float, default=10.0)
    supervisor_name: Mapped[str] = mapped_column(String(200), default="")
    supervisor_email: Mapped[str] = mapped_column(String(200), default="")

    tickets: Mapped[list["Ticket"]] = relationship(back_populates="office")


class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(40), index=True)
    road_type: Mapped[str] = mapped_column(String(20), default="unknown")
    severity: Mapped[int] = mapped_column(Integer, default=3)
    is_critical: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(20), default=TicketStatus.OPEN, index=True)
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    title: Mapped[str] = mapped_column(String(200), default="")
    summary_en: Mapped[str] = mapped_column(Text, default="")
    summary_si: Mapped[str] = mapped_column(Text, default="")
    summary_ta: Mapped[str] = mapped_column(Text, default="")
    before_photo: Mapped[str | None] = mapped_column(String(300), nullable=True)
    after_photo: Mapped[str | None] = mapped_column(String(300), nullable=True)
    report_count: Mapped[int] = mapped_column(Integer, default=1)
    ai_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    office_id: Mapped[int | None] = mapped_column(ForeignKey("offices.id"), nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # AI suggests it; the officer can change it
    deadline_changes: Mapped[int | None] = mapped_column(Integer, nullable=True, default=0)
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fixed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)

    office: Mapped[Office | None] = relationship(back_populates="tickets")
    reports: Mapped[list["Report"]] = relationship(back_populates="ticket")
    events: Mapped[list["TicketEvent"]] = relationship(back_populates="ticket", order_by="TicketEvent.id")

    @property
    def priority(self) -> int:
        """Higher = more urgent. Severity matters most; extra reports push it up."""
        return self.severity * 10 + min(self.report_count - 1, 10) * 3 + (50 if self.is_critical else 0)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(20), default="new")  # new | duplicate | metoo | rejected | emergency
    reporter_token: Mapped[str] = mapped_column(String(64), index=True)
    anonymous: Mapped[bool] = mapped_column(Boolean, default=True)
    contact: Mapped[str | None] = mapped_column(String(200), nullable=True)  # only shown to the office, never public
    text: Mapped[str] = mapped_column(Text, default="")
    transcript: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(20), default="")
    photo_paths: Mapped[list] = mapped_column(JSON, default=list)  # blurred copies only
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    ticket: Mapped[Ticket | None] = relationship(back_populates="reports")


class TicketEvent(Base):
    __tablename__ = "ticket_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(ForeignKey("tickets.id"), index=True)
    # created | merged | metoo | assigned | in_progress | fix_submitted | fix_rejected | verified
    # | reopened | escalated | ai_override
    type: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(100), default="system")
    note: Mapped[str] = mapped_column(Text, default="")
    photo_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    ai_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

    ticket: Mapped[Ticket] = relationship(back_populates="events")


class Subscription(Base):
    """Who wants to hear about fixes: a ticket, or an area around a point."""
    __tablename__ = "subscriptions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(64), index=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    radius_m: Mapped[float] = mapped_column(Float, default=500.0)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Notification(Base):
    """In-app notifications. The web app polls GET /api/notifications?token=..."""
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    token: Mapped[str] = mapped_column(String(64), index=True)
    ticket_id: Mapped[int | None] = mapped_column(ForeignKey("tickets.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class IntegrityCase(Base):
    """Anonymous complaint about a public official (Integrity mode).

    No reporter token, no IP address, no device data is stored. The citizen tracks the case
    with its code + a PIN; only a salted hash of the PIN is kept.
    """
    __tablename__ = "integrity_cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    pin_salt: Mapped[str] = mapped_column(String(32))
    pin_hash: Mapped[str] = mapped_column(String(64))
    anonymity: Mapped[str] = mapped_column(String(20), default="anonymous")  # anonymous | confidential
    contact: Mapped[str | None] = mapped_column(String(200), nullable=True)  # confidential only; investigators only
    status: Mapped[str] = mapped_column(String(20), default="interviewing")  # interviewing | ready | prepared | sent
    body: Mapped[str] = mapped_column(String(10), default="ciaboc")
    badge_key: Mapped[str] = mapped_column(String(40), default="", index=True)  # normalised badge no. for pattern flag
    # Approximate place, rounded to ~110 m before saving so a report can't pinpoint the citizen's home.
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    # What the investigators are doing with it (the reporter sees this with code + PIN):
    # received | investigating | closed_action | closed_insufficient | referred
    investigation: Mapped[str | None] = mapped_column(String(30), nullable=True)
    public_note: Mapped[str | None] = mapped_column(Text, nullable=True)  # short note the reporter can read
    conversation: Mapped[list] = mapped_column(JSON, default=list)  # [{"role": "citizen"|"ai", "text": ...}]
    facts: Mapped[dict] = mapped_column(JSON, default=dict)
    letter: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class StaffUser(Base):
    """Staff account. Citizens never log in.
    role: officer (bound to one office) | admin | investigator (bound to one agency: ciaboc / npc / pnb)."""
    __tablename__ = "staff_users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(20))
    office_id: Mapped[int | None] = mapped_column(ForeignKey("offices.id"), nullable=True)
    agency: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pw_salt: Mapped[str] = mapped_column(String(64))
    pw_hash: Mapped[str] = mapped_column(String(128))
    active: Mapped[bool] = mapped_column(default=True)
    office: Mapped["Office | None"] = relationship()


class StaffSession(Base):
    __tablename__ = "staff_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # only the hash is stored
    user_id: Mapped[int] = mapped_column(ForeignKey("staff_users.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    user: Mapped[StaffUser] = relationship()


class AuditLog(Base):
    """Who did what. Every time staff open an anonymous case, it is written here."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    username: Mapped[str] = mapped_column(String(60))
    role: Mapped[str] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(60))
    target: Mapped[str] = mapped_column(String(60), default="")
    detail: Mapped[str] = mapped_column(Text, default="")


class IntegrityMessage(Base):
    """Anonymous two-way mailbox between investigators and the reporter.
    The reporter reads and replies only with the case code + PIN; nobody learns who the other side is."""
    __tablename__ = "integrity_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("integrity_cases.id"), index=True)
    sender: Mapped[str] = mapped_column(String(20))  # investigator | reporter | system
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
