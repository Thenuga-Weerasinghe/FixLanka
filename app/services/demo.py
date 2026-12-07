"""Sample city data for demos, and a reset.

Sample tickets are clearly marked: every event they create has the actor "sample data".
Use them to show the map, dashboard and feed with life in them; create the tickets you
show in the video live, with real photos.
"""
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import (IntegrityCase, Notification, Office, Report, Subscription, Ticket, TicketEvent,
                      TicketStatus)
from .routing import deadline_for, pick_office

ACTOR = "sample data"
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

# (title, category, road_type, severity, critical, en, si, ta, dlat, dlng, status, age_days, fix_after_days, reports,
#  escalated, fake_fix_caught)
SAMPLES = [
    ("Large pothole on main road", "roads", "national", 4, True,
     "Deep pothole in the left lane that fills with water when it rains.",
     "වම් මංතීරුවේ ගැඹුරු වළක් ඇති අතර වැසි කාලයේ වතුර පිරේ.",
     "இடது பாதையில் ஆழமான குழி உள்ளது; மழையின் போது நீர் நிரம்புகிறது.",
     0.0021, 0.0012, "in_progress", 2, None, 7, False, False),
    ("Garbage dumped near bus halt", "garbage", "not_road", 3, False,
     "Bags of garbage dumped beside the bus halt, attracting dogs and crows.",
     "බස් නැවතුම්පොළ අසල කසළ මලු දමා ඇති අතර බල්ලන් සහ කපුටන් එකතු වේ.",
     "பேருந்து நிறுத்தத்தின் அருகே குப்பைப் பைகள் கொட்டப்பட்டுள்ளன; நாய்களும் காகங்களும் கூடுகின்றன.",
     -0.0034, 0.0041, "open", 1, None, 4, False, False),
    ("Blocked drain floods the lane", "drains", "not_road", 4, False,
     "Roadside drain is blocked with plastic and the lane floods after rain.",
     "පාර අයිනේ කාණුව ප්ලාස්ටික්වලින් අවහිර වී ඇති අතර වැස්සෙන් පසු පටු මාවත යට වේ.",
     "சாலையோர வடிகால் பிளாஸ்டிக்கால் அடைபட்டுள்ளது; மழைக்குப் பின் தெரு நீரில் மூழ்குகிறது.",
     0.0052, -0.0037, "fixed", 6, 2, 5, False, False),
    ("Street light out at junction", "street_lights", "not_road", 3, False,
     "The street light at the junction has been off for a week and the area is very dark at night.",
     "හන්දියේ වීදි පහන සතියක සිට නිවී ඇති අතර රාත්‍රියේ ප්‍රදේශය ඉතා අඳුරුයි.",
     "சந்தியிலுள்ள தெரு விளக்கு ஒரு வாரமாக எரியவில்லை; இரவில் பகுதி மிகவும் இருட்டாக உள்ளது.",
     -0.0061, -0.0022, "open", 9, None, 3, True, False),
    ("Burst water pipe under footpath", "water_leaks", "not_road", 4, False,
     "Water is gushing from a burst pipe under the footpath.",
     "පදික වේදිකාව යට පුපුරා ගිය නළයකින් වතුර ගලා යයි.",
     "நடைபாதைக்குக் கீழே உடைந்த குழாயிலிருந்து நீர் பீறிட்டு வெளியேறுகிறது.",
     0.0013, -0.0068, "fixed", 3, 0.5, 6, False, False),
    ("Broken road edge near temple", "roads", "local", 2, False,
     "The road edge has crumbled near the temple entrance.",
     "පන්සල් දොරටුව අසල පාරේ අයින කැඩී ගොස් ඇත.",
     "கோவில் நுழைவாயிலுக்கு அருகில் சாலையின் ஓரம் உடைந்துள்ளது.",
     0.0079, 0.0031, "open", 4, None, 2, False, False),
    ("Overflowing bins at the market", "garbage", "not_road", 3, False,
     "Public bins at the market are overflowing onto the street.",
     "වෙළඳපොළේ පොදු කසළ බඳුන් පිරී ඉතිරී පාරට වැටී ඇත.",
     "சந்தையிலுள்ள பொதுக் குப்பைத் தொட்டிகள் நிரம்பி சாலையில் வழிகின்றன.",
     -0.0018, 0.0074, "fixed", 5, 1, 3, False, False),
    ("Manhole cover missing on footpath", "drains", "not_road", 5, True,
     "A manhole cover is missing on the footpath, which is dangerous for pedestrians.",
     "පදික වේදිකාවේ මැන්හෝල් පියනක් නැති නිසා පදිකයින්ට අනතුරුදායකයි.",
     "நடைபாதையில் மேன்ஹோல் மூடி இல்லை; பாதசாரிகளுக்கு ஆபத்தானது.",
     0.0036, 0.0058, "in_progress", 0.3, None, 9, False, False),
    ("Bus halt roof is broken", "other", "not_road", 2, False,
     "The bus halt roof is broken and passengers get wet when it rains.",
     "බස් නැවතුම්පොළේ වහලය කැඩී ඇති නිසා වැසි කාලයේ මගීන් තෙමේ.",
     "பேருந்து நிறுத்தத்தின் கூரை உடைந்துள்ளது; மழையில் பயணிகள் நனைகிறார்கள்.",
     -0.0072, 0.0016, "open", 10, None, 2, False, False),
    ("Pothole at the school gate", "roads", "provincial", 4, False,
     "Pothole at the school gate; children walk around it into traffic.",
     "පාසල් දොරටුව අසල වළක් ඇති නිසා දරුවන් වාහන මාර්ගයට පැමිණ ඇවිදිති.",
     "பள்ளி வாயிலில் குழி உள்ளது; குழந்தைகள் அதைச் சுற்றி வாகனப் பாதையில் நடக்கிறார்கள்.",
     -0.0047, -0.0054, "fixed", 8, 3, 8, False, True),
    ("Street lights flickering on lane", "street_lights", "not_road", 2, False,
     "Three street lights on the lane keep flickering at night.",
     "මාවතේ වීදි පහන් තුනක් රාත්‍රියේ නිතර නිවී දැල්වේ.",
     "தெருவிலுள்ள மூன்று தெரு விளக்குகள் இரவில் தொடர்ந்து மின்னுகின்றன.",
     0.0091, -0.0011, "fixed", 4, 1.5, 1, False, False),
    ("Water main leaking all day", "water_leaks", "not_road", 3, False,
     "Slow leak from a water main at the roadside, wasting water all day.",
     "පාර අයිනේ ප්‍රධාන ජල නළයකින් දවස පුරා වතුර කාන්දු වේ.",
     "சாலையோரத்திலுள்ள பிரதான நீர்க் குழாயிலிருந்து நாள் முழுவதும் நீர் கசிகிறது.",
     -0.0029, -0.0081, "in_progress", 1.5, None, 2, False, False),
]


def _code(db: Session) -> str:
    while True:
        code = "LK-" + "".join(secrets.choice(_ALPHABET) for _ in range(5))
        if not db.query(Ticket).filter(Ticket.code == code).first():
            return code


def seed_sample_city(db: Session) -> int:
    """Add the sample tickets around the first local-council office. Returns how many were added."""
    center = db.query(Office).filter(Office.type == "local_council").first() or db.query(Office).first()
    if center is None:
        return 0
    now = datetime.now(timezone.utc)
    added = 0
    for (title, cat, road, sev, crit, en, si, ta, dlat, dlng, status, age, fix_after, n_reports,
         escalated, fake_caught) in SAMPLES:
        lat, lng = center.center_lat + dlat, center.center_lng + dlng
        created = now - timedelta(days=age)
        office = pick_office(db, cat, road, lat, lng)
        t = Ticket(code=_code(db), category=cat, road_type=road, severity=sev, is_critical=crit, lat=lat, lng=lng,
                   title=title, summary_en=en, summary_si=si, summary_ta=ta, ai_confidence=0.9, office=office,
                   report_count=n_reports, status=status, created_at=created, updated_at=created,
                   deadline=deadline_for(sev, created))
        db.add(t)
        events = [("created", created, title), ("assigned", created, office.name if office else "")]
        for i in range(n_reports):
            db.add(Report(ticket=t, kind="new" if i == 0 else "duplicate", reporter_token=secrets.token_urlsafe(16),
                          lat=lat, lng=lng, created_at=created + timedelta(hours=i * 3),
                          ai_json={"sample": True}))
            if i:
                events.append(("merged", created + timedelta(hours=i * 3), "Duplicate report merged"))
        if status in (TicketStatus.IN_PROGRESS, TicketStatus.FIXED):
            events.append(("in_progress", created + timedelta(days=min(age, fix_after or age) * 0.3), ""))
        if escalated:
            t.escalated_at = t.deadline + timedelta(hours=2)
            events.append(("escalated", t.escalated_at, f"Overdue repair: {t.code} - {title}"))
        if status == TicketStatus.FIXED:
            t.fixed_at = created + timedelta(days=fix_after)
            if fake_caught:
                events.append(("fix_rejected", t.fixed_at - timedelta(hours=20),
                               "The after photo shows the pothole is still there."))
            events.append(("verified", t.fixed_at, "The problem is gone in the after photo."))
        for typ, at, note in sorted(events, key=lambda e: e[1]):
            db.add(TicketEvent(ticket=t, type=typ, actor=ACTOR, note=note, created_at=at))
        added += 1
    db.commit()
    return added


def reset_all(db: Session) -> None:
    """Delete every ticket, report, event, notification, subscription and Integrity case. Offices stay."""
    for model in (Notification, Subscription, TicketEvent, Report, Ticket, IntegrityCase):
        db.query(model).delete()
    db.commit()
