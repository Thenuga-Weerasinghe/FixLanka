"""Google Agent Development Kit (ADK) agent for escalations.

The agent gets two tools: list overdue tickets, and escalate one ticket.
It decides which to escalate (e.g. skips tickets already marked fixed) and
reports back in plain language. Needs GEMINI_API_KEY (ADK reads GOOGLE_API_KEY).

Run it from the API: POST /api/admin/escalations/run?use_agent=true
"""
from __future__ import annotations

import os

from ..config import get_settings
from ..db import SessionLocal
from ..services import escalation

settings = get_settings()


def list_overdue_tickets() -> list[dict]:
    """List tickets that are past their repair deadline and not yet escalated.

    Returns:
        A list of tickets with id, code, title, severity, office and how many reports they have.
    """
    with SessionLocal() as db:
        return [{"id": t.id, "code": t.code, "title": t.title, "severity": t.severity,
                 "office": t.office.name if t.office else None, "report_count": t.report_count,
                 "status": t.status} for t in escalation.overdue_tickets(db)]


async def escalate_ticket(ticket_id: int) -> dict:
    """Write and send a formal escalation letter for one overdue ticket to its office supervisor.

    Args:
        ticket_id: The numeric id of the ticket to escalate.

    Returns:
        The letter subject and a link to the letter, or an error.
    """
    from ..models import Ticket
    with SessionLocal() as db:
        t = db.get(Ticket, ticket_id)
        if t is None:
            return {"error": f"ticket {ticket_id} not found"}
        if t not in escalation.overdue_tickets(db):
            return {"error": f"ticket {t.code} is not overdue or was already escalated"}
        r = await escalation.escalate(db, t)
        return {"code": r["code"], "subject": r["subject"], "letter_url": r["letter_url"]}


def build_escalation_agent():
    from google.adk.agents import LlmAgent
    return LlmAgent(
        name="escalation_agent",
        model=settings.gemini_model,
        description="Escalates overdue public-problem tickets to office supervisors.",
        instruction=(
            "You keep Sri Lankan public offices accountable. First call list_overdue_tickets. "
            "Escalate every ticket it returns by calling escalate_ticket, most severe first. "
            "Finish with a short summary: how many tickets you escalated, their codes and offices."
        ),
        tools=[list_overdue_tickets, escalate_ticket],
    )


async def run_escalation_agent() -> str:
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    if settings.gemini_api_key:
        os.environ.setdefault("GOOGLE_API_KEY", settings.gemini_api_key)
    runner = InMemoryRunner(agent=build_escalation_agent(), app_name="civic")
    session = await runner.session_service.create_session(app_name="civic", user_id="scheduler")
    final = ""
    async for event in runner.run_async(
            user_id="scheduler", session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text="Run the daily escalation check.")])):
        if event.content and event.content.parts:
            text = "".join(p.text or "" for p in event.content.parts)
            if text.strip():
                final = text
    return final
