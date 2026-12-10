"""Category/road type -> office.

Roads: A/B -> RDA, C/D -> Provincial RDA, others -> local council (also the fallback).
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import Office
from .geo import distance_m

# hours to fix, by severity
DEADLINE_HOURS = {5: 24, 4: 72, 3: 7 * 24, 2: 14 * 24, 1: 30 * 24}

# list = try in order (LECO area first, else CEB)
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
    for office_type in types:
        inside = [o for o in db.query(Office).filter(Office.type == office_type).all() if dist(o) <= o.radius_km * 1000]
        if inside:
            return min(inside, key=dist)
    candidates = (db.query(Office).filter(Office.type.in_(types)).all()
                  or db.query(Office).filter(Office.type == "local_council").all() or db.query(Office).all())
    return min(candidates, key=dist) if candidates else None


def deadline_for(severity: int, start: datetime | None = None) -> datetime:
    start = start or datetime.now(timezone.utc)
    return start + timedelta(hours=DEADLINE_HOURS.get(max(1, min(5, severity)), 7 * 24))
