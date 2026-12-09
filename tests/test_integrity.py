"""Integrity mode in mock mode."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import integrity

client = TestClient(app)


def login(username: str) -> dict:
    r = client.post("/api/auth/login", json={"username": username, "password": "fixlanka2026"})
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(autouse=True)
def _no_rate_limit():
    integrity._recent.clear()  # each test starts with a fresh per-device limit


def test_integrity_interview_flow():
    r = client.post("/api/integrity/start", data={"text": "A police officer asked me for Rs 2000 bribe today "
                                                         "instead of writing a speeding ticket"}).json()
    assert r["case_code"].startswith("IC-") and len(r["pin"]) == 6
    assert r["body"] == "ciaboc" and r["hotline"] == "1954"
    assert r["status"] == "interviewing" and r["next_question"]
    code, pin = r["case_code"], r["pin"]

    # Wrong PIN never reveals the case
    assert client.post(f"/api/integrity/{code}/view", json={"pin": "000000" if pin != "000000" else "111111"}
                       ).status_code == 404

    r = client.post(f"/api/integrity/{code}/answer",
                    data={"pin": pin, "text": "Badge number 45123, at Kiribathgoda junction road"}).json()
    assert r["facts"]["badge_number"] == "45123"
    assert r["status"] == "ready"

    r = client.post(f"/api/integrity/{code}/finalize", json={"pin": pin}).json()
    assert r["status"] == "prepared" and r["letter"]["body_en"]
    assert client.post(f"/api/integrity/{code}/mark-sent", json={"pin": pin}).json()["status"] == "sent"

    # Second report about the same badge -> investigators see a pattern of 2
    r2 = client.post("/api/integrity/start", data={"text": "Officer badge no 45123 took money from me at the "
                                                          "junction road yesterday"}).json()
    client.post(f"/api/integrity/{r2['case_code']}/finalize", json={"pin": r2["pin"]})
    cases = client.get("/api/admin/integrity", headers=login("ciaboc")).json()
    assert max(c["same_badge_reports"] for c in cases) >= 2
    assert all("pin" not in c for c in cases)


def test_integrity_redirects_non_cases_and_ongoing_is_urgent():
    r = client.post("/api/integrity/start", data={"text": "There is a pothole on my road"}).json()
    assert r["status"] == "redirect"
    r = client.post("/api/integrity/start", data={"text": "Police officer said pay Rs 5000 and come back "
                                                         "tomorrow or he will file a case"}).json()
    assert r["urgent"] is True and "1954" in r["urgent_message"]


def test_drug_reports_location_is_blurred_and_form_hotspots():
    codes = []
    for i, (lat, lng) in enumerate([(6.93123, 79.86541), (6.93180, 79.86560), (6.93090, 79.86480)]):
        r = client.post("/api/integrity/start", data={
            "text": f"People sell heroin near the school lane every evening ({i})", "lat": str(lat), "lng": str(lng)}).json()
        assert r["body"] == "pnb" and r["hotline"] == "1997"
        assert r["facts"]["near_school"] is True and r["safety_note"]
        codes.append(r["case_code"])
    pats = client.get("/api/admin/integrity-patterns", headers=login("narcotics")).json()
    spot = next(h for h in pats["hotspots"] if set(codes) <= set(h["case_codes"]))
    assert spot["reports"] >= 3 and spot["level"] == "hotspot" and spot["near_school"]
    # stored point is rounded to ~110 m, never the exact one sent
    from app.db import SessionLocal
    from app.models import IntegrityCase
    with SessionLocal() as db:
        c = db.query(IntegrityCase).filter(IntegrityCase.code == codes[0]).one()
        assert (c.lat, c.lng) == (6.931, 79.865)


def test_someone_wanting_to_quit_gets_help_not_a_case():
    r = client.post("/api/integrity/start", data={"text": "My son is addicted to ice, how can I help him stop using"}).json()
    assert r["status"] == "help" and r["help"]["hotline"] == "1927"
    assert "case_code" not in r


def test_send_anonymously_through_app():
    r = client.post("/api/integrity/start", data={"text": "Police officer badge 7788 asked Rs 3000 bribe at the main road junction yesterday"}).json()
    code, pin = r["case_code"], r["pin"]
    assert client.post(f"/api/integrity/{code}/submit", json={"pin": pin}).status_code == 409  # not prepared yet
    client.post(f"/api/integrity/{code}/finalize", json={"pin": pin})
    sent = client.post(f"/api/integrity/{code}/submit", json={"pin": pin}).json()
    assert sent["status"] == "sent" and sent["letter"]["delivered"]["via"] == "FixLanka anonymous channel"


def test_investigators_see_only_their_agency_and_opening_is_logged():
    drug = client.post("/api/integrity/start", data={"text": "Men selling heroin near the bus stand every night"}).json()
    assert client.get("/api/admin/integrity").status_code == 401
    narcotics, ciaboc = login("narcotics"), login("ciaboc")
    client.post(f"/api/integrity/{drug['case_code']}/finalize", json={"pin": drug["pin"]})
    mine = [c["case_code"] for c in client.get("/api/admin/integrity", headers=narcotics).json()]
    theirs = [c["case_code"] for c in client.get("/api/admin/integrity", headers=ciaboc).json()]
    assert drug["case_code"] in mine and drug["case_code"] not in theirs
    assert client.get(f"/api/admin/integrity/{drug['case_code']}", headers=ciaboc).status_code == 404
    assert client.get(f"/api/admin/integrity/{drug['case_code']}", headers=narcotics).json()["conversation"]
    admin = login("admin")
    assert client.get("/api/admin/integrity", headers=admin).status_code == 403   # admins can't read cases
    log = client.get("/api/admin/audit", headers=admin).json()
    assert any(a["action"] == "opened anonymous case" and a["target"] == drug["case_code"]
               and a["username"] == "narcotics" for a in log)


def test_whistleblower_mailbox_and_status_tracking():
    r = client.post("/api/integrity/start", data={"text": "Police officer badge 5566 asked Rs 5000 bribe at the town junction yesterday"}).json()
    code, pin = r["case_code"], r["pin"]
    client.post(f"/api/integrity/{code}/finalize", json={"pin": pin})
    assert client.post(f"/api/integrity/{code}/messages", json={"pin": pin, "text": "too early"}).status_code == 409
    client.post(f"/api/integrity/{code}/submit", json={"pin": pin})
    ciaboc = login("ciaboc")
    opened = client.get(f"/api/admin/integrity/{code}", headers=ciaboc).json()
    assert opened["investigation"] == "received"                       # opening it = received
    client.post(f"/api/admin/integrity/{code}/messages", json={"text": "Was the officer in uniform?"}, headers=ciaboc)
    client.post(f"/api/admin/integrity/{code}/status", json={"status": "investigating", "note": "Inquiry started"}, headers=ciaboc)
    seen = client.post(f"/api/integrity/{code}/view", json={"pin": pin}).json()
    assert seen["investigation_label"] == "Under investigation" and seen["public_note"] == "Inquiry started"
    assert any(m["from"] == "investigator" and "uniform" in m["text"] for m in seen["messages"])
    client.post(f"/api/integrity/{code}/messages", json={"pin": pin, "text": "Yes, traffic police uniform"})
    row = next(c for c in client.get("/api/admin/integrity", headers=ciaboc).json() if c["case_code"] == code)
    assert row["new_replies"] == 1 and row["investigation"] == "investigating"
    assert client.post(f"/api/integrity/{code}/messages", json={"pin": "000000", "text": "x"}).status_code == 404
    assert client.post(f"/api/admin/integrity/{code}/status", json={"status": "closed_action"}, headers=login("narcotics")).status_code == 404
    log = client.get("/api/admin/audit", headers=login("admin")).json()
    assert any(a["action"] == "messaged reporter" and a["target"] == code for a in log)
