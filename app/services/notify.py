"""Notifications: always stored in-app (the web app polls them), plus Telegram if configured."""
import logging

import httpx
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import Notification, Subscription, Ticket
from .geo import distance_m

log = logging.getLogger("civic.notify")
settings = get_settings()


def _telegram(chat_id: str, text: str) -> None:
    if not settings.telegram_bot_token:
        return
    try:
        httpx.post(f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                   json={"chat_id": chat_id, "text": text}, timeout=5)
    except Exception as e:
        log.warning("telegram send failed: %s", e)


def notify(db: Session, token: str, title: str, body: str, ticket: Ticket | None = None,
           telegram_chat_id: str | None = None) -> None:
    db.add(Notification(token=token, title=title, body=body, ticket_id=ticket.id if ticket else None))
    if telegram_chat_id:
        _telegram(telegram_chat_id, f"{title}\n{body}")
    log.info("notify %s: %s", token[:6], title)


def ticket_audience(db: Session, ticket: Ticket) -> dict[str, str | None]:
    """Everyone who should hear about this ticket: reporters, me-toos, ticket and area subscribers.
    Returns {token: telegram_chat_id or None}."""
    audience: dict[str, str | None] = {r.reporter_token: None for r in ticket.reports if r.kind != "rejected"}
    for s in db.query(Subscription).all():
        hit = s.ticket_id == ticket.id or (
            s.lat is not None and s.lng is not None
            and distance_m(s.lat, s.lng, ticket.lat, ticket.lng) <= s.radius_m)
        if hit:
            audience[s.token] = s.telegram_chat_id or audience.get(s.token)
    return audience


def notify_ticket(db: Session, ticket: Ticket, title: str, body: str) -> int:
    audience = ticket_audience(db, ticket)
    for token, chat in audience.items():
        notify(db, token, title, body, ticket, chat)
    return len(audience)
