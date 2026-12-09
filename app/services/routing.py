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

# Which kind of office owns each category. A list = try in order (LECO first where it covers
# the area, otherwise CEB).
CATEGORY_OFFICE_TYPE = {
    "garbage": "local_council",
    "drains": "local_council",
    "street_lights": "local_council",
    "water_leaks": "nwsdb",
    "electricity": ["leco", "ceb"],
    "public_health": "moh",
    "canals": "irrigation",
    "pollution": "cea",
    "disaster": "dmc",
    "railway": "railways",
    "traffic": "traffic_police",
    "other": "local_council",
}
ROAD_OFFICE_TYPE = {"national": "rda", "provincial": "provincial_rda", "local": "local_council"}


def office_types_for(category: str, road_type: str) -> list[str]:
    if category == "roads":
        return [ROAD_OFFICE_TYPE.get(road_type, "local_council")]
    wanted = CATEGORY_OFFICE_TYPE.get(category, "local_council")
    return wanted if isinstance(wanted, list) else [wanted]


def pick_office(db: Session, category: str, road_type: str, lat: float, lng: float) -> Office | None:
    def dist(o: Office) -> float:
        return distance_m(lat, lng, o.center_lat, o.center_lng)

    types = office_types_for(category, road_type)
    for office_type in types:  # first type whose office covers this spot wins (e.g. LECO before CEB)
        inside = [o for o in db.query(Office).filter(Office.type == office_type).all() if dist(o) <= o.radius_km * 1000]
        if inside:
            return min(inside, key=dist)
    candidates = (db.query(Office).filter(Office.type.in_(types)).all()
                  or db.query(Office).filter(Office.type == "local_council").all() or db.query(Office).all())
    return min(candidates, key=dist) if candidates else None


def deadline_for(severity: int, start: datetime | None = None) -> datetime:
    start = start or datetime.now(timezone.utc)
    return start + timedelta(hours=DEADLINE_HOURS.get(max(1, min(5, severity)), 7 * 24))
