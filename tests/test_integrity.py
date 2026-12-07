"""Integrity mode in mock mode."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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
    cases = client.get("/api/admin/integrity").json()
    assert max(c["same_badge_reports"] for c in cases) >= 2
    assert all("pin" not in c for c in cases)


def test_integrity_redirects_non_cases_and_ongoing_is_urgent():
    r = client.post("/api/integrity/start", data={"text": "There is a pothole on my road"}).json()
    assert r["status"] == "redirect"
    r = client.post("/api/integrity/start", data={"text": "Police officer said pay Rs 5000 and come back "
                                                         "tomorrow or he will file a case"}).json()
    assert r["urgent"] is True and "1954" in r["urgent_message"]
