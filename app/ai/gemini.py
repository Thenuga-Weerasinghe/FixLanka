"""Every Gemini call in the app lives here.

Each function has a REAL path (Gemini API) and a MOCK path (simple rules),
so the frontend can be built and the demo rehearsed without an API key.
Set GEMINI_API_KEY in .env to switch to the real thing.
"""
from __future__ import annotations

import hashlib
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from ..config import get_settings
from . import prompts
from .schemas import (
    Category,
    ComplaintLetter,
    IntegrityBody,
    IntegrityExtraction,
    DuplicateCheck,
    EscalationLetter,
    FixVerdict,
    FixVerdictKind,
    ReportAnalysis,
    RoadType,
    SensitiveRegions,
)

log = logging.getLogger("civic.ai")
settings = get_settings()
T = TypeVar("T", bound=BaseModel)

# Audio formats Gemini accepts directly. Browser recordings (audio/webm) get converted to WAV.
GEMINI_AUDIO = {"audio/wav", "audio/x-wav", "audio/mp3", "audio/mpeg", "audio/aiff", "audio/aac",
                "audio/ogg", "audio/flac"}


@dataclass
class Media:
    data: bytes
    mime: str


# ---------------------------------------------------------------- client

_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


RETRYABLE = {429, 500, 502, 503, 504}  # busy / rate-limited / temporary server errors


class AIUnavailable(Exception):
    """Every model and every retry failed. The caller decides what to show the user."""


def _models() -> list[str]:
    extra = [m.strip() for m in settings.gemini_fallback_models.split(",") if m.strip()]
    return list(dict.fromkeys([settings.gemini_model, *extra]))


async def _generate(schema: type[T], parts: list, system: str | None = None, temperature: float = 0.2) -> T:
    """Call Gemini with retries. On 503/429 it waits (1 s, 2 s, 4 s) and retries, then tries
    the fallback models. Raises AIUnavailable if nothing works."""
    import asyncio

    from google.genai import types

    contents = []
    for p in parts:
        if isinstance(p, Media):
            contents.append(types.Part.from_bytes(data=p.data, mime_type=p.mime))
        else:
            contents.append(p)
    config = types.GenerateContentConfig(
        system_instruction=system,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=schema,
    )
    last_error: Exception | None = None
    for model in _models():
        for attempt in range(max(1, settings.gemini_retries)):
            try:
                resp = await _get_client().aio.models.generate_content(model=model, contents=contents, config=config)
                if model != settings.gemini_model:
                    log.warning("answered by fallback model %s", model)
                if getattr(resp, "parsed", None) is not None:
                    return resp.parsed
                return schema.model_validate_json(resp.text)
            except Exception as e:
                last_error = e
                code = getattr(e, "code", None)
                if code == 404:  # model name not available for this key: try the next one
                    log.warning("model %s not found, skipping", model)
                    break
                if code not in RETRYABLE:
                    raise
                wait = 2 ** attempt
                log.warning("Gemini %s busy (%s), retry %d in %ds", model, code, attempt + 1, wait)
                await asyncio.sleep(wait)
    raise AIUnavailable(f"Gemini is busy right now: {last_error}")


def prepare_audio(audio: Media | None) -> Media | None:
    """Convert browser recordings (webm/opus, mp4) to 16 kHz mono WAV with ffmpeg if needed."""
    if audio is None or audio.mime.split(";")[0] in GEMINI_AUDIO:
        return audio
    if not shutil.which("ffmpeg"):
        log.warning("ffmpeg not found; sending %s audio as-is", audio.mime)
        return audio
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp) / "in", Path(tmp) / "out.wav"
        src.write_bytes(audio.data)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", "16000", str(dst)],
                       check=True)
        return Media(dst.read_bytes(), "audio/wav")


# ---------------------------------------------------------------- 1. understand a report

async def analyze_report(text: str, photos: list[Media], audio: Media | None,
                         lat: float | None, lng: float | None) -> ReportAnalysis:
    if settings.use_mock:
        return _mock_analyze(text, photos, audio)
    user = prompts.ANALYZE_USER.format(text=text or "(none)", lat=lat, lng=lng,
                                       n_photos=len(photos), has_audio=bool(audio))
    parts: list = [user, *photos]
    audio = prepare_audio(audio)
    if audio:
        parts.append(audio)
    return await _generate(ReportAnalysis, parts, system=prompts.ANALYZE_SYSTEM)


# ---------------------------------------------------------------- 2. find faces and plates to blur

async def find_sensitive_regions(photo: Media) -> SensitiveRegions:
    if settings.use_mock:
        return SensitiveRegions(regions=[])
    return await _generate(SensitiveRegions, [photo, prompts.SENSITIVE_PROMPT], temperature=0)


# ---------------------------------------------------------------- 3. same problem?

async def compare_same_issue(existing: Media | None, new: Media | None, category: str, distance_m: float,
                             existing_summary: str, new_summary: str) -> DuplicateCheck:
    if settings.use_mock or existing is None or new is None:
        # Without two photos, rely on distance: very close + same category = same problem.
        same = distance_m <= min(settings.duplicate_radius_m, 25)
        if settings.use_mock and existing is not None and new is not None:
            same = distance_m <= settings.duplicate_radius_m
        return DuplicateCheck(same_issue=same, confidence=0.6, reason=f"{distance_m:.0f} m apart, same category")
    prompt = prompts.DUPLICATE_PROMPT.format(category=category, distance_m=distance_m,
                                             existing_summary=existing_summary, new_summary=new_summary)
    return await _generate(DuplicateCheck, [prompt, existing, new], temperature=0)


# ---------------------------------------------------------------- 4. is it really fixed?

async def verify_fix(before: Media | None, after: Media, category: str, summary: str,
                     distance_m: float | None) -> FixVerdict:
    if settings.use_mock or before is None:
        return _mock_verify(before, after)
    distance_text = f"{distance_m:.0f} m" if distance_m is not None else "an unknown distance"
    prompt = prompts.VERIFY_PROMPT.format(category=category, summary=summary, distance_text=distance_text)
    return await _generate(FixVerdict, [prompt, before, after], temperature=0)


# ---------------------------------------------------------------- 5. escalation letter

async def write_escalation_letter(**ticket_info) -> EscalationLetter:
    if not settings.use_mock:
        try:
            return await _generate(EscalationLetter, [prompts.ESCALATION_PROMPT.format(**ticket_info)],
                                   temperature=0.4)
        except Exception as e:  # a template letter is better than no escalation
            log.warning("escalation letter AI failed, using template: %s", e)
    t = ticket_info
    body = (f"Dear {t['supervisor']},\n\nTicket {t['code']} ({t['title']}) reported at {t['lat']}, {t['lng']} "
            f"by {t['report_count']} citizen(s) on {t['created']} passed its repair deadline ({t['deadline']}) "
            f"and is now {t['overdue_days']} day(s) overdue. Current status: {t['status']}.\n\n"
            f"Summary: {t['summary']}\n\nPlease schedule the repair and update the status in the app.\n\n"
            f"Thank you,\nCitizen Reporting Platform")
    return EscalationLetter(subject=f"Overdue repair: {t['code']} - {t['title']}", body_en=body,
                            body_si="(Sinhala letter is generated when GEMINI_API_KEY is set.)")

# ---------------------------------------------------------------- 6. Integrity mode

async def extract_integrity(conversation: str, audio: Media | None) -> IntegrityExtraction:
    if settings.use_mock:
        return _mock_integrity(conversation, audio)
    parts: list = [prompts.INTEGRITY_USER.format(conversation=conversation)]
    audio = prepare_audio(audio)
    if audio:
        parts.append(audio)
    try:
        return await _generate(IntegrityExtraction, parts, system=prompts.INTEGRITY_SYSTEM, temperature=0.1)
    except AIUnavailable as e:
        log.warning("integrity AI unavailable, using mock fallback: %s", e)
        return _mock_integrity(conversation, audio)


async def write_complaint(body_name: str, code: str, facts: dict) -> ComplaintLetter:
    import json
    if not settings.use_mock:
        try:
            return await _generate(ComplaintLetter, [prompts.COMPLAINT_PROMPT.format(
                body_name=body_name, code=code, facts=json.dumps(facts, ensure_ascii=False))], temperature=0.3)
        except Exception as e:
            log.warning("complaint letter AI failed, using template: %s", e)
    lines = [f"{k.replace('_', ' ').capitalize()}: {v}" for k, v in facts.items() if v]
    body = (f"To {body_name},\n\nI wish to report the following incident (reference {code}).\n\n"
            + "\n".join(lines) + "\n\nI request that this be investigated.\n\nA member of the public")
    subject = (f"Information {code}: suspected drug activity" if facts.get("kind") == "drug_activity"
               else f"Complaint {code}: alleged {facts.get('kind', 'misconduct')}")
    return ComplaintLetter(subject=subject, body_en=body,
                           body_si="(Sinhala version is generated when GEMINI_API_KEY is set.)")


# ---------------------------------------------------------------- mock rules

_KEYWORDS = {  # most specific first: "water pipe leaking on the road" is a water leak, not a road
    Category.public_health: ["mosquito", "dengue", "stagnant", "food stall", "dead dog", "dead animal", "ඩෙංගු", "මදුරු",
                             "டெங்கு", "நுளம்பு"],
    Category.traffic: ["traffic light", "traffic signal", "signal not", "dangerous junction", "zebra crossing",
                       "සංඥා", "சமிக்ஞை"],
    Category.railway: ["railway", "level crossing", "train", "rail gate", "දුම්රිය", "ரயில்"],
    Category.disaster: ["fallen tree", "tree fell", "tree has fallen", "landslide", "earth slip", "නායයෑම", "ගසක් වැටී",
                        "மண்சரிவு", "மரம் விழுந்"],
    Category.pollution: ["smoke", "burning", "factory", "pollution", "chemical", "දුම", "புகை", "மாசு"],
    Category.canals: ["canal", "ela ", "tank bund", "wewa", "ඇළ", "වැව", "வாய்க்கால்", "குளம்"],
    Category.electricity: ["power line", "power pole", "electric pole", "transformer", "power cut", "wires hanging",
                           "විදුලි කණුව", "විදුලිය", "மின் கம்பம்", "மின்சாரம்"],
    Category.water_leaks: ["leak", "pipe", "burst", "no water", "වතුර කාන්දු", "நீர் கசிவு"],
    Category.street_lights: ["street light", "lamp", "light", "විදුලි පහන", "පහන", "விளக்கு"],
    Category.drains: ["drain", "flood", "water logging", "කානු", "ගංවතුර", "வடிகால்", "kanu"],
    Category.garbage: ["garbage", "rubbish", "waste", "dump", "කුණු", "குப்பை", "kunu"],
    Category.roads: ["pothole", "road", "වළ", "පාර", "මාර්ග", "குழி", "சாலை", "wala", "para"],
}
_EMERGENCY = ["fire", "injured", "accident", "sparking", "live wire", "trapped", "ගින්න", "අනතුර", "தீ", "விபத்து"]
_REJECT = ["selfie", "meme", "police took", "bribe", "neighbour", "neighbor", "nic", "passport"]


def _mock_analyze(text: str, photos: list[Media], audio: Media | None) -> ReportAnalysis:
    t = (text or "").lower()
    category = next((c for c, words in _KEYWORDS.items() if any(w in t for w in words)), Category.other)
    emergency = any(w in t for w in _EMERGENCY)
    rejected = any(w in t for w in _REJECT) or (not t and not photos and not audio)
    severity = 5 if emergency else 4 if any(w in t for w in ["big", "deep", "large", "danger", "loku"]) else 3
    title = {Category.roads: "Pothole on road", Category.garbage: "Garbage dumped by road",
             Category.drains: "Blocked drain", Category.street_lights: "Street light not working",
             Category.water_leaks: "Water pipe leak", Category.electricity: "Damaged power line or pole",
             Category.public_health: "Dengue mosquito breeding site", Category.canals: "Canal or tank problem",
             Category.pollution: "Pollution reported", Category.disaster: "Fallen tree or landslide risk",
             Category.railway: "Railway crossing problem", Category.traffic: "Traffic light not working",
             Category.other: "Public facility problem"}[category]
    return ReportAnalysis(
        is_public_issue=not rejected,
        is_emergency=emergency,
        reject_reason="Not a public infrastructure problem (mock rule)." if rejected else "",
        category=category,
        road_type=RoadType.unknown if category == Category.roads else RoadType.not_road,
        severity=severity,
        is_critical=severity >= 5,
        confidence=0.5,
        title=title,
        summary_en=f"{title}. Citizen says: {text[:200]}" if text else f"{title} (from photo).",
        summary_si="[MOCK] සිංහල සාරාංශය GEMINI_API_KEY සැකසූ විට ලැබේ.",
        summary_ta="[MOCK] GEMINI_API_KEY அமைத்தவுடன் தமிழ் சுருக்கம் கிடைக்கும்.",
        detected_language="en",
        transcript="[mock transcript]" if audio else "",
        follow_up_question="" if text else "Is it blocking the road?",
        problem_box=[300, 300, 700, 700] if photos else [],
        size_estimate="Approximately 50 cm wide (mock estimate)." if photos and category == Category.roads else "",
    )


def _pixel_diff(a: bytes, b: bytes) -> float:
    """Average grey-level difference (0-255) between two photos shrunk to 32x32."""
    import io

    from PIL import Image, ImageChops, ImageStat
    small = lambda d: Image.open(io.BytesIO(d)).convert("L").resize((32, 32))  # noqa: E731
    return ImageStat.Stat(ImageChops.difference(small(a), small(b))).mean[0]


def _mock_verify(before: Media | None, after: Media) -> FixVerdict:
    """Mock rule: an 'after' photo that looks (almost) the same as the 'before' photo is a fake fix."""
    same = False
    if before is not None:
        try:
            same = _pixel_diff(before.data, after.data) < 2.0
        except Exception:
            same = hashlib.sha256(before.data).digest() == hashlib.sha256(after.data).digest()
    if same:
        return FixVerdict(verdict=FixVerdictKind.not_fixed, confidence=0.9,
                          reason_en="The after photo is the same as the before photo.",
                          reason_si="පසු ඡායාරූපය පෙර ඡායාරූපයට සමානයි.")
    return FixVerdict(verdict=FixVerdictKind.fixed, confidence=0.7,
                      reason_en="The problem no longer appears in the after photo (mock rule).",
                      reason_si="ගැටලුව තවදුරටත් නොපෙනේ (mock).")


_DRUG_WORDS = ["drug", "ganja", "cannabis", "heroin", "ice ", "crystal meth", "cocaine", "kudu", "dealer",
               "කුඩු", "මත්ද්‍රව්‍ය", "මත්ද්රව්ය", "ගංජා", "අයිස්", "போதை", "கஞ்சா", "ஹெரோயின்"]
_HELP_WORDS = ["addicted", "addiction", "quit", "stop using", "help him stop", "help her stop", "rehab",
               "treatment", "counsel", "ඇබ්බැහි", "அடிமை"]


def _mock_integrity(conversation: str, audio: Media | None) -> IntegrityExtraction:
    import re
    t = conversation.lower() + " "
    official = any(w in t for w in ["police", "officer", "constable", "sergeant", "official", "clerk",
                                    "පොලිස්", "නිලධාරි", "காவல்", "அதிகாரி"])
    money = any(w in t for w in ["bribe", "money", "rs", "rupees", "paid", "pay", "අල්ලස්", "සල්ලි", "லஞ்சம்"])
    drugs = any(w in t for w in _DRUG_WORDS) or bool(re.search(r"\bice\b", t))
    help_wanted = drugs and any(w in t for w in _HELP_WORDS)
    badge = re.search(r"(?:badge|service)\s*(?:no\.?|number|#)?\s*[:\-]?\s*([a-z]{0,2}\s?\d{3,6})", t)
    amount = re.search(r"(?:rs\.?|lkr|rupees)\s*([\d,]+)", t)
    misconduct = official and (money or any(w in t for w in ["hit", "assault", "refused", "threat"]))
    drug_case = drugs and not help_wanted and not misconduct
    is_case = (misconduct or drug_case) and not help_wanted
    place_known = any(w in t for w in ["junction", "road", "lane", "near", "behind", "school", "bus", "mawatha", "town"])
    if drug_case:
        when_known = any(w in t for w in ["evening", "night", "morning", "pm", "am", "weekend", "every", "daily"])
        missing = [f for f, ok in [("place", place_known), ("time_pattern", when_known)] if not ok]
        questions = {"place": "Roughly where does this happen? (a road, a landmark or near a school)",
                     "time_pattern": "When does it usually happen? (time of day, which days)"}
    else:
        missing = [f for f, ok in [("badge_number", bool(badge)), ("place", place_known),
                                   ("date", any(w in t for w in ["today", "yesterday", "ago", "202"]))] if not ok]
        questions = {"badge_number": "Did you see the officer's badge number or name?",
                     "place": "Where did this happen? (road, junction or town)",
                     "date": "When did this happen? (date and approximate time)"}
    if help_wanted:
        redirect = ("It sounds like someone needs help to stop using drugs. Call the NDDCB helpline 1927: "
                    "free, confidential treatment and counselling.")
    elif is_case:
        redirect = ""
    else:
        redirect = ("This doesn't look like misconduct by an official or drug dealing. Report public problems "
                    "with 'Report a problem', or call Police 119 for crimes.")
    body = (IntegrityBody.ciaboc if misconduct and money else IntegrityBody.npc if misconduct
            else IntegrityBody.pnb if drug_case else IntegrityBody.none)
    drug_types = ", ".join(n for n, ws in [("heroin", ["heroin", "kudu", "කුඩු"]), ("ice", [" ice", "crystal", "අයිස්"]),
                                         ("cannabis", ["ganja", "cannabis", "ගංජා", "கஞ்சா"])] if any(w in t for w in ws))
    return IntegrityExtraction(
        is_integrity_case=is_case, seeking_help=help_wanted, redirect=redirect, body=body,
        kind="drug_activity" if drug_case else "bribery" if money else "other",
        official_type="police" if "police" in t and not drug_case else "unknown" if not drug_case else "",
        badge_number=badge.group(1).upper().replace(" ", "") if badge and not drug_case else "", rank_or_role="",
        official_name="", station_or_office="", date="", time="", place="",
        amount_lkr=amount.group(1).replace(",", "") if amount and not drug_case else "",
        what_happened_en=conversation.strip().split("\n")[0].removeprefix("Citizen: ")[:300], vehicle_numbers="",
        witnesses="", drug_activity="selling" if drug_case else "", drug_types=drug_types,
        time_pattern="", near_school=drug_case and any(w in t for w in ["school", "tuition", "students", "පාසල", "பாடசாலை"]),
        people_description="",
        still_ongoing=not drug_case and any(w in t for w in ["come back", "tomorrow", "later", "heta"]),
        bribe_paid="" if drug_case else "yes" if "paid" in t else "unknown", missing_fields=missing if is_case else [],
        next_question=questions[missing[0]] if is_case and missing else "",
        detected_language="en", transcript="[mock transcript]" if audio else "")
