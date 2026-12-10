"""Sample city data for demos, and a reset.

Sample tickets are clearly marked: every event they create has the actor "sample data".
Use them to show the map, dashboard and feed with life in them; create the tickets you
show in the video live, with real photos.
"""
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from ..models import (IntegrityCase, Notification, Office, Report, Subscription, Ticket, TicketEvent,
                      TicketStatus)
from .privacy import save_photo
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
    ("Old tyres breeding dengue mosquitoes", "public_health", "not_road", 4, True,
     "Old tyres dumped on empty land are full of rainwater and mosquito larvae; a dengue risk for the houses nearby.",
     "හිස් ඉඩමක දමා ඇති පැරණි ටයර්වල වැසි ජලය පිරී මදුරු කීටයන් ඇත; අවට නිවාසවලට ඩෙංගු අවදානමක්.",
     "வெற்று நிலத்தில் கொட்டப்பட்ட பழைய டயர்களில் மழைநீர் தேங்கி நுளம்புக் குடம்பிகள் உள்ளன; அருகிலுள்ள வீடுகளுக்கு டெங்கு ஆபத்து.",
     0.0044, -0.0063, "in_progress", 1, None, 6, False, False),
    ("Blocked school roof gutter holds water", "public_health", "not_road", 3, False,
     "The school's roof gutter is blocked and holding water where mosquitoes breed.",
     "පාසලේ වහලයේ පීලි අවහිර වී ජලය රැඳී ඇති අතර එහි මදුරුවන් බෝ වේ.",
     "பாடசாலைக் கூரையின் நீர்க்குழாய் அடைபட்டு நீர் தேங்கியுள்ளது; அங்கு நுளம்புகள் பெருகுகின்றன.",
     -0.0055, 0.0029, "fixed", 5, 1, 3, False, False),
    ("Leaning power pole with low wires", "electricity", "not_road", 4, True,
     "A power pole is leaning towards the road and the wires are hanging low over the lane.",
     "විදුලි කණුවක් පාර දෙසට ඇල වී ඇති අතර රැහැන් මාවතට ඉතා පහළින් එල්ලී ඇත.",
     "ஒரு மின் கம்பம் சாலையை நோக்கிச் சாய்ந்துள்ளது; கம்பிகள் தெருவுக்கு மேல் மிகத் தாழ்வாகத் தொங்குகின்றன.",
     0.0067, 0.0049, "open", 0.5, None, 5, False, False),
    ("Canal choked with water hyacinth", "canals", "not_road", 3, False,
     "The irrigation canal is choked with water hyacinth and garbage, so water overflows into paddy fields and houses.",
     "වාරි ඇළ ජපන් ජබර සහ කසළවලින් අවහිර වී ඇති නිසා ජලය කුඹුරුවලට සහ නිවාසවලට උතුරා යයි.",
     "நீர்ப்பாசன வாய்க்கால் ஆகாயத் தாமரையாலும் குப்பையாலும் அடைபட்டுள்ளது; நீர் வயல்களுக்குள்ளும் வீடுகளுக்குள்ளும் வழிகிறது.",
     -0.0083, -0.0039, "in_progress", 3, None, 4, False, False),
    ("Plastic burnt on empty land every evening", "pollution", "not_road", 3, False,
     "Someone burns plastic waste on the empty land every evening and the smoke fills nearby homes.",
     "සෑම සවසකම හිස් ඉඩමේ ප්ලාස්ටික් අපද්‍රව්‍ය පුළුස්සන අතර දුම අවට නිවාසවලට පිරේ.",
     "ஒவ்வொரு மாலையும் வெற்று நிலத்தில் பிளாஸ்டிக் கழிவுகள் எரிக்கப்படுகின்றன; புகை அருகிலுள்ள வீடுகளில் நிரம்புகிறது.",
     0.0026, 0.0088, "open", 2, None, 4, False, False),
    ("Fallen tree blocks half the road", "disaster", "not_road", 4, True,
     "A large tree fell in last night's storm and blocks half of the road.",
     "ඊයේ රාත්‍රියේ කුණාටුවෙන් විශාල ගසක් පෙරළී පාරෙන් අඩක් අවහිර කර ඇත.",
     "நேற்றிரவு புயலில் ஒரு பெரிய மரம் விழுந்து சாலையின் பாதியை மறைத்துள்ளது.",
     -0.0011, -0.0047, "fixed", 1, 0.4, 11, False, False),
    ("Level crossing gate not closing", "railway", "not_road", 5, True,
     "The gate at the level crossing does not close fully when trains pass.",
     "දුම්රිය හරස් මාර්ගයේ ගේට්ටුව දුම්රිය ගමන් කරන විට සම්පූර්ණයෙන් වැසෙන්නේ නැත.",
     "ரயில் கடவையின் வாயில் ரயில் கடக்கும்போது முழுமையாக மூடுவதில்லை.",
     0.0097, 0.0064, "open", 2, None, 8, True, False),
    ("Traffic lights dead at main junction", "traffic", "not_road", 4, False,
     "The traffic lights at the main junction have not worked since yesterday, causing near-accidents.",
     "ප්‍රධාන හන්දියේ රථවාහන සංඥා ලාම්පු ඊයේ සිට ක්‍රියා නොකරන නිසා අනතුරු සිදුවීමට ආසන්න වේ.",
     "பிரதான சந்தியிலுள்ள போக்குவரத்து விளக்குகள் நேற்று முதல் இயங்கவில்லை; விபத்துகள் நிகழும் நிலை உள்ளது.",
     -0.0064, 0.0067, "in_progress", 1, None, 3, False, False),
]


PHOTO_DIR = Path(__file__).resolve().parent.parent / "sample_photos"
SAMPLE_PHOTOS = {
    "Large pothole on main road": "pothole-main-road",
    "Garbage dumped near bus halt": "garbage-bus-halt",
    "Blocked drain floods the lane": "blocked-drain",
    "Street light out at junction": "street-light-junction",
    "Burst water pipe under footpath": "burst-pipe-footpath",
    "Broken road edge near temple": "road-edge-temple",
    "Overflowing bins at the market": "market-bins",
    "Manhole cover missing on footpath": "manhole-cover",
    "Pothole at the school gate": "pothole-school-gate",
    "Street lights flickering on lane": "street-lights-lane",
    "Water main leaking all day": "water-main-leak",
    "Old tyres breeding dengue mosquitoes": "tyres-dengue",
    "Blocked school roof gutter holds water": "roof-gutter",
    "Leaning power pole with low wires": "leaning-power-pole",
    "Canal choked with water hyacinth": "canal-hyacinth",
    "Plastic burnt on empty land every evening": "plastic-burning",
    "Fallen tree blocks half the road": "fallen-tree",
    "Level crossing gate not closing": "level-crossing",
    "Traffic lights dead at main junction": "traffic-lights",
}


def _attach_photo(t: Ticket) -> bool:
    name = SAMPLE_PHOTOS.get(t.title)
    if not name:
        return False
    changed = False
    before, after = PHOTO_DIR / f"{name}.jpg", PHOTO_DIR / f"{name}-after.jpg"
    if not t.before_photo and before.exists():
        t.before_photo = save_photo(before.read_bytes())
        for r in t.reports:
            if r.kind == "new":
                r.photo_paths = [t.before_photo]
        changed = True
    if not t.after_photo and t.status == TicketStatus.FIXED and after.exists():
        t.after_photo = save_photo(after.read_bytes())
        changed = True
    return changed


def attach_sample_photos(db: Session) -> int:
    """Give photos to sample tickets created before the photos existed."""
    n = 0
    for t in db.query(Ticket).filter(Ticket.title.in_(SAMPLE_PHOTOS)).all():
        if any((r.ai_json or {}).get("sample") for r in t.reports) and _attach_photo(t):
            n += 1
    if n:
        db.commit()
    return n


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
        # Other people's reports arrive in the first part of the ticket's life: before work starts and
        # never after the fix or in the future.
        end = created + timedelta(days=fix_after) if status == TicketStatus.FIXED else now
        window = (end - created) * 0.5
        for i in range(n_reports):
            at = created + window * (i / max(1, n_reports - 1)) if i else created
            db.add(Report(ticket=t, kind="new" if i == 0 else "duplicate", reporter_token=secrets.token_urlsafe(16),
                          lat=lat, lng=lng, created_at=at, ai_json={"sample": True}))
            if i:
                events.append(("merged", at, "Another person reported this"))
        if status in (TicketStatus.IN_PROGRESS, TicketStatus.FIXED):
            events.append(("in_progress", created + (end - created) * 0.55, ""))
        if escalated:
            t.escalated_at = t.deadline + timedelta(hours=2)
            events.append(("escalated", t.escalated_at, f"Overdue repair: {t.code} - {title}"))
        if status == TicketStatus.FIXED:
            t.fixed_at = created + timedelta(days=fix_after)
            if fake_caught:
                events.append(("fix_rejected", t.fixed_at - timedelta(hours=20),
                               "The after photo shows the pothole is still there."))
            events.append(("verified", t.fixed_at, "The problem is gone in the after photo."))
        db.flush()
        _attach_photo(t)
        for typ, at, note in sorted(events, key=lambda e: e[1]):
            db.add(TicketEvent(ticket=t, type=typ, actor=ACTOR, note=note, created_at=at))
        added += 1
    db.commit()
    seed_sample_integrity(db, center)
    return added


# (kind/body, offset lat, offset lng, days ago, status, first message, facts)
_DRUG_SPOT = (0.0041, 0.0032)
SAMPLE_INTEGRITY = [
    ("pnb", _DRUG_SPOT[0], _DRUG_SPOT[1], 9, "sent",
     "[sample data] Two men sell packets near the lane behind the school every evening around 7 pm.",
     {"kind": "drug_activity", "drug_activity": "selling", "drug_types": "heroin", "time_pattern": "evenings around 7 pm",
      "near_school": True, "place": "Lane behind the school", "people_description": "two men in their 20s on a scooter",
      "what_happened_en": "Two men are allegedly seen handing small packets to young people near the lane behind the school most evenings."}),
    ("pnb", _DRUG_SPOT[0] + 0.0009, _DRUG_SPOT[1] - 0.0006, 4, "prepared",
     "[sample data] Students buying something from a man at the bus halt near the school after classes.",
     {"kind": "drug_activity", "drug_activity": "selling", "drug_types": "ice", "time_pattern": "weekdays after 2 pm",
      "near_school": True, "place": "Bus halt near the school", "people_description": "a man called 'Chooti'",
      "what_happened_en": "A man is allegedly selling to students at the bus halt after classes."}),
    ("pnb", _DRUG_SPOT[0] - 0.0007, _DRUG_SPOT[1] + 0.0010, 1, "ready",
     "[sample data] Same scooter comes to the playground at night and people queue near it.",
     {"kind": "drug_activity", "drug_activity": "selling", "drug_types": "heroin, ice", "time_pattern": "nights, mostly weekends",
      "near_school": True, "place": "Playground next to the school", "people_description": "scooter, rider in a black helmet",
      "what_happened_en": "A scooter allegedly stops at the playground at night and several people approach it."}),
    ("pnb", -0.0065, -0.0048, 6, "sent",
     "[sample data] Cannabis being grown in the abandoned land near the paddy field.",
     {"kind": "drug_activity", "drug_activity": "cultivation", "drug_types": "cannabis", "time_pattern": "",
      "near_school": False, "place": "Abandoned land near the paddy field",
      "what_happened_en": "Cannabis plants are allegedly being grown on abandoned land near the paddy field."}),
    ("ciaboc", 0.0012, -0.0021, 12, "sent",
     "[sample data] Traffic officer badge PC 12345 asked Rs 2000 to not write a ticket at the clock tower junction.",
     {"kind": "bribery", "official_type": "police", "badge_number": "PC12345", "station_or_office": "Town traffic police",
      "place": "Clock tower junction", "amount_lkr": "2000", "bribe_paid": "no",
      "what_happened_en": "A traffic officer allegedly asked for Rs 2,000 not to issue a ticket."}),
    ("ciaboc", 0.0015, -0.0019, 3, "prepared",
     "[sample data] Officer PC 12345 took Rs 1000 from my three-wheeler driver at the junction.",
     {"kind": "bribery", "official_type": "police", "badge_number": "PC12345", "station_or_office": "Town traffic police",
      "place": "Clock tower junction", "amount_lkr": "1000", "bribe_paid": "yes",
      "what_happened_en": "The same officer allegedly accepted Rs 1,000 from a three-wheeler driver."}),
    ("npc", -0.0020, 0.0040, 2, "ready",
     "[sample data] The police station refused to record my complaint about a stolen bicycle.",
     {"kind": "refusal_to_act", "official_type": "police", "station_or_office": "Town police station",
      "place": "Town police station", "what_happened_en": "Officers allegedly refused to record a theft complaint."}),
]


# Investigator follow-up on some samples, so tracking and the anonymous mailbox have something to show.
# index in SAMPLE_INTEGRITY -> (investigation status, public note, [(sender, text, hours after creation)])
SAMPLE_FOLLOW_UP = {
    0: ("investigating", "Shared with the area's narcotics unit.",
        [("investigator", "Thank you. Does the scooter also come on weekends?", 30),
         ("reporter", "Yes, mostly on Saturday evenings after 7.", 40)]),
    3: ("received", "", []),
    4: ("investigating", "Officer identified from the badge number. Inquiry started.",
        [("investigator", "Do you remember roughly what time this happened?", 50)]),
}
# fixed demo case for the tracker
DEMO_TRACK_CODE, DEMO_TRACK_PIN = "IC-DEMO1954", "246810"


def seed_sample_integrity(db: Session, center: Office) -> int:
    from ..models import IntegrityMessage
    from .integrity import INVESTIGATION, _approx, _badge_key, _hash
    now = datetime.now(timezone.utc)
    have_demo = db.query(IntegrityCase).filter(IntegrityCase.code == DEMO_TRACK_CODE).first() is not None
    for i, (body, dlat, dlng, age, status, msg, facts) in enumerate(SAMPLE_INTEGRITY):
        salt = secrets.token_hex(8)
        demo = i == 4 and not have_demo
        code = DEMO_TRACK_CODE if demo else "IC-" + secrets.token_hex(4).upper()
        pin = DEMO_TRACK_PIN if demo else secrets.token_hex(6)
        created = now - timedelta(days=age)
        c = IntegrityCase(code=code, pin_salt=salt, pin_hash=_hash(salt, pin), status=status,
                          body=body, badge_key=_badge_key(facts.get("badge_number", "")),
                          conversation=[{"role": "citizen", "text": msg}], facts=facts | {"sample": True},
                          lat=_approx(center.center_lat + dlat), lng=_approx(center.center_lng + dlng),
                          created_at=created, updated_at=created)
        db.add(c)
        if i in SAMPLE_FOLLOW_UP:
            inv, note, msgs = SAMPLE_FOLLOW_UP[i]
            c.investigation, c.public_note = inv, note or None
            db.flush()
            db.add(IntegrityMessage(case_id=c.id, sender="system", text=INVESTIGATION[inv] + (f": {note}" if note else ""),
                                    created_at=created + timedelta(hours=20)))
            for sender, text, hours in msgs:
                db.add(IntegrityMessage(case_id=c.id, sender=sender, text=text, created_at=created + timedelta(hours=hours)))
    db.commit()
    return len(SAMPLE_INTEGRITY)


def reset_all(db: Session) -> None:
    """Delete every ticket, report, event, notification, subscription and Integrity case. Offices stay."""
    from ..models import IntegrityMessage
    for model in (Notification, Subscription, TicketEvent, Report, Ticket, IntegrityMessage, IntegrityCase):
        db.query(model).delete()
    db.commit()
