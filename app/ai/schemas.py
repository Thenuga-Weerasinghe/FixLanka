"""Structured outputs Gemini must return. Passed as `response_schema`,
so the backend always gets valid JSON, never free text."""
from enum import Enum

from pydantic import BaseModel, Field


class Category(str, Enum):
    roads = "roads"
    garbage = "garbage"
    drains = "drains"
    street_lights = "street_lights"
    water_leaks = "water_leaks"
    electricity = "electricity"        # CEB / LECO
    public_health = "public_health"    # MOH / PHI: dengue breeding, food hygiene
    canals = "canals"                  # Irrigation Department
    pollution = "pollution"            # Central Environmental Authority
    disaster = "disaster"              # Disaster Management Centre
    railway = "railway"                # Sri Lanka Railways
    traffic = "traffic"                # Police traffic division
    other = "other"


class RoadType(str, Enum):
    national = "national"
    provincial = "provincial"
    local = "local"
    unknown = "unknown"
    not_road = "not_road"


class ReportAnalysis(BaseModel):
    is_public_issue: bool = Field(description="True only for a physical, public, non-emergency problem a public body should fix.")
    is_emergency: bool = Field(description="True if life is at immediate risk: fire, injury accident, sparking live wire, someone trapped, flood with people in danger.")
    reject_reason: str = Field(description="Short reason in English when is_public_issue is false, else empty string.")
    category: Category
    road_type: RoadType = Field(description="Only for roads. Guess from road width, markings, signs; 'unknown' if unsure; 'not_road' for other categories.")
    severity: int = Field(description="1 = cosmetic, 3 = inconvenient, 5 = dangerous now.")
    is_critical: bool = Field(description="Dangerous but not an emergency, e.g. open manhole, fallen power line, deep pothole on a main road.")
    confidence: float = Field(description="0 to 1: how sure you are about category and severity.")
    title: str = Field(description="Max 8 words, English, e.g. 'Large pothole on main road'.")
    summary_en: str = Field(description="One or two plain sentences for the officer, in English.")
    summary_si: str = Field(description="Same summary in natural Sinhala (Sinhala script).")
    summary_ta: str = Field(description="Same summary in natural Tamil (Tamil script).")
    detected_language: str = Field(description="Language of the citizen's text or voice: si, ta, en, singlish, tanglish or none.")
    transcript: str = Field(description="Word-for-word transcript of the voice note in its original language, or empty string.")
    follow_up_question: str = Field(description="One short question in the citizen's language if a key detail is missing, else empty string.")
    problem_box: list[int] = Field(description="Box around the main problem in the FIRST photo as [ymin, xmin, ymax, xmax] normalised to 0-1000, or [] if there is no photo or it is not visible.")
    size_estimate: str = Field(description="Rough size and repair need in plain English, e.g. 'About 60 cm wide and 10 cm deep; roughly one bag of cold asphalt'. Use any reference object in the photo (slipper, bottle, kerb, tyre). Empty string if it cannot be judged.")


class Region(BaseModel):
    label: str = Field(description="'face' or 'plate'")
    box_2d: list[int] = Field(description="[ymin, xmin, ymax, xmax] normalised to 0-1000.")


class SensitiveRegions(BaseModel):
    regions: list[Region]


class DuplicateCheck(BaseModel):
    same_issue: bool
    confidence: float
    reason: str


class FixVerdictKind(str, Enum):
    fixed = "fixed"
    not_fixed = "not_fixed"
    wrong_place = "wrong_place"
    unclear = "unclear"


class FixVerdict(BaseModel):
    verdict: FixVerdictKind
    confidence: float
    reason_en: str = Field(description="One sentence explaining the verdict, in English.")
    reason_si: str = Field(description="The same sentence in Sinhala.")


class EscalationLetter(BaseModel):
    subject: str
    body_en: str
    body_si: str


# ---------------------------------------------------------------- Integrity mode

class IntegrityBody(str, Enum):
    ciaboc = "ciaboc"   # bribery or corruption by any public official
    npc = "npc"         # other police misconduct (abuse, assault, refusing to act)
    pnb = "pnb"         # information about drug dealing / trafficking (Police narcotics line 1997)
    none = "none"       # not an integrity complaint


class IntegrityExtraction(BaseModel):
    is_integrity_case: bool = Field(description="True for bribery, corruption or misconduct by a public official or police officer, OR information about illegal drug selling, trafficking, manufacture or cultivation.")
    seeking_help: bool = Field(description="True if the citizen wants help for themselves or a family member/friend to stop using drugs (treatment, counselling), rather than reporting a dealer.")
    redirect: str = Field(description="If not an integrity case, one sentence in English saying where to go instead, else empty string.")
    body: IntegrityBody = Field(description="ciaboc for bribery/corruption (asking for or taking money or favours) by any official, including police protecting drug dealers for money; npc for other police misconduct; pnb for drug dealing information; none otherwise.")
    kind: str = Field(description="One of: bribery, extortion, abuse_of_power, assault, refusal_to_act, drug_activity, other.")
    official_type: str = Field(description="police, or the kind of official (e.g. 'RMV clerk'), or 'unknown'.")
    badge_number: str = Field(description="Badge / service number exactly as given, or empty string.")
    rank_or_role: str
    official_name: str
    station_or_office: str
    date: str = Field(description="Date as the citizen said it, or empty string.")
    time: str
    place: str = Field(description="Road, junction, town or office.")
    amount_lkr: str = Field(description="Money asked for or paid, digits only if known, else empty string.")
    what_happened_en: str = Field(description="Two or three factual sentences in English. Neutral wording: 'the officer allegedly asked for'. No opinions.")
    vehicle_numbers: str = Field(description="Police vehicle and/or the citizen's vehicle number if given, else empty string.")
    witnesses: str
    drug_activity: str = Field(description="For drug reports: selling, trafficking, manufacturing, cultivation, public_use or other. Empty string otherwise.")
    drug_types: str = Field(description="Drugs named (e.g. heroin, ice, cannabis), or empty string.")
    time_pattern: str = Field(description="When it usually happens (e.g. 'evenings after 7 pm', 'weekends'), or empty string.")
    near_school: bool = Field(description="True if the activity is near a school, tuition class, playground or targets children.")
    people_description: str = Field(description="Neutral descriptions or nicknames of the people involved exactly as given; never guess identities. Empty string if none.")
    still_ongoing: bool = Field(description="True if the official asked the citizen to come back or pay later, i.e. the bribe has NOT been paid yet.")
    bribe_paid: str = Field(description="yes, no or unknown")
    missing_fields: list[str] = Field(description="Most important missing details. Officials: badge_number, station_or_office, date, time, place, what_happened, amount_lkr. Drugs: place, time_pattern, what_happened, people_description.")
    next_question: str = Field(description="ONE short, kind question in the citizen's language asking for the most important missing detail. Empty string if nothing important is missing.")
    detected_language: str = Field(description="si, ta, en, singlish or tanglish")
    transcript: str = Field(description="Word-for-word transcript of any voice note, or empty string.")


class ComplaintLetter(BaseModel):
    subject: str
    body_en: str
    body_si: str
