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
    dict(name="LECO - Colombo Branch", type="leco", area_name="Colombo (LECO area)",
         center_lat=6.9271, center_lng=79.8612, radius_km=12,
         supervisor_name="Branch Manager, LECO", supervisor_email="leco@example.lk"),
    dict(name="CEB - Area Electrical Engineer", type="ceb", area_name="Western Province",
         center_lat=6.9271, center_lng=79.8612, radius_km=60,
         supervisor_name="Area Electrical Engineer, CEB", supervisor_email="ceb@example.lk"),
    dict(name="MOH Office - Demo Area (PHI unit)", type="moh", area_name="Demo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=15,
         supervisor_name="Medical Officer of Health", supervisor_email="moh@example.lk"),
    dict(name="Irrigation Department - Colombo Range", type="irrigation", area_name="Colombo District",
         center_lat=6.9271, center_lng=79.8612, radius_km=40,
         supervisor_name="Irrigation Engineer", supervisor_email="irrigation@example.lk"),
    dict(name="Central Environmental Authority - Western Province", type="cea", area_name="Western Province",
         center_lat=6.9271, center_lng=79.8612, radius_km=60,
         supervisor_name="Provincial Director, CEA", supervisor_email="cea@example.lk"),
    dict(name="Disaster Management Centre - District Unit", type="dmc", area_name="Colombo District",
         center_lat=6.9271, center_lng=79.8612, radius_km=60,
         supervisor_name="District Disaster Management Coordinator", supervisor_email="dmc@example.lk"),
    dict(name="Sri Lanka Railways - Colombo Area", type="railways", area_name="Colombo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=60,
         supervisor_name="District Engineer (Way & Works), SLR", supervisor_email="railways@example.lk"),
    dict(name="Traffic Police - Demo Division", type="traffic_police", area_name="Demo area",
         center_lat=6.9271, center_lng=79.8612, radius_km=20,
         supervisor_name="OIC Traffic", supervisor_email="traffic@example.lk"),
]


def seed_offices(db: Session) -> None:
    """Add any demo office that isn't there yet (so older databases get the new departments)."""
    have = {n for (n,) in db.query(Office.name).all()}
    new = [Office(**o) for o in DEMO_OFFICES if o["name"] not in have]
    if new:
        db.add_all(new)
        db.commit()
