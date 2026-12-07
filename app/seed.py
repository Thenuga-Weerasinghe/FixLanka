"""Demo offices for one area.

CHANGE THESE to your real demo area before recording: put each office's
centre near where you'll film, and use the real office names.
Coordinates below are placeholders around Colombo.
"""
from sqlalchemy.orm import Session

from .models import Office

DEMO_OFFICES = [
    dict(name="Demo Pradeshiya Sabha", type="local_council", area_name="Demo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=8,
         supervisor_name="Secretary, Demo Pradeshiya Sabha", supervisor_email="secretary@example.lk"),
    dict(name="RDA - Demo Divisional Office", type="rda", area_name="Demo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=25,
         supervisor_name="Divisional Engineer, RDA", supervisor_email="de@example.lk"),
    dict(name="Provincial RDA - Western Province", type="provincial_rda", area_name="Western Province",
         center_lat=6.9271, center_lng=79.8612, radius_km=60,
         supervisor_name="Chief Engineer, Provincial RDA", supervisor_email="ce@example.lk"),
    dict(name="NWSDB - Demo Area Office", type="nwsdb", area_name="Demo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=25,
         supervisor_name="Area Engineer, NWSDB", supervisor_email="ae@example.lk"),
]


def seed_offices(db: Session) -> None:
    if db.query(Office).count():
        return
    db.add_all(Office(**o) for o in DEMO_OFFICES)
    db.commit()
