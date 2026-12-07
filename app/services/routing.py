"""Decide which office owns a problem. Plain rules, no AI: routing must be exact.

Road ownership in Sri Lanka (simplified): national A/B roads -> RDA,
provincial C/D roads -> Provincial RDA, local roads -> local council.
Gemini only guesses the road type from the photo; when unsure we fall back
to the local council, which can reassign it.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import Office
from .geo import distance_m

# Hours to fix, by severity (5 = most urgent). Tune per office if needed.
DEADLINE_HOURS = {5: 24, 4: 72, 3: 7 * 24, 2: 14 * 24, 1: 30 * 24}

CATEGORY_OFFICE_TYPE = {
    "garbage": "local_council",
    "drains": "local_council",
    "street_lights": "local_council",
    "water_leaks": "nwsdb",
    "other": "local_council",
}
ROAD_OFFICE_TYPE = {"national": "rda", "provincial": "provincial_rda", "local": "local_council"}


def office_type_for(category: str, road_type: str) -> str:
    if category == "roads":
        return ROAD_OFFICE_TYPE.get(road_type, "local_council")
    return CATEGORY_OFFICE_TYPE.get(category, "local_council")


def pick_office(db: Session, category: str, road_type: str, lat: float, lng: float) -> Office | None:
    wanted = office_type_for(category, road_type)
    candidates = db.query(Office).filter(Office.type == wanted).all() or db.query(Office).all()
    if not candidates:
        return None

    def dist(o: Office) -> float:
        return distance_m(lat, lng, o.center_lat, o.center_lng)

    inside = [o for o in candidates if dist(o) <= o.radius_km * 1000]
    return min(inside or candidates, key=dist)


def deadline_for(severity: int, start: datetime | None = None) -> datetime:
    start = start or datetime.now(timezone.utc)
    return start + timedelta(hours=DEADLINE_HOURS.get(max(1, min(5, severity)), 7 * 24))
