"""End-to-end demo flow in mock mode. Run: pytest -q"""
import io
import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ.update(AI_MOCK="1", DATABASE_URL=f"sqlite:///{tmp}/test.db", STORAGE_DIR=f"{tmp}/storage",
                  GEMINI_API_KEY="", DEMO_AUTO_SEED="0")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)
LAT, LNG = 6.9271, 79.8612


def login(username: str) -> dict:
    r = client.post("/api/auth/login", json={"username": username, "password": "fixlanka2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


ADMIN = login("admin")


def img(color, shape=True) -> bytes:
    im = Image.new("RGB", (640, 480), color)
    if shape:
        ImageDraw.Draw(im).ellipse((200, 150, 440, 330), fill=(40, 40, 40))  # "pothole"
    buf = io.BytesIO()
    im.save(buf, "JPEG")
    return buf.getvalue()


POTHOLE = img((150, 150, 150))
REPAIRED = img((90, 90, 95), shape=False)


def report(text, photo=POTHOLE, lat=LAT, lng=LNG, token=None):
    files = [("photos", ("p.jpg", photo, "image/jpeg"))] if photo else []
    data = {"text": text, "lat": lat, "lng": lng}
    if token:
        data["reporter_token"] = token
    r = client.post("/api/reports", data=data, files=files)
    assert r.status_code == 200, r.text
    return r.json()


def test_full_demo_flow():
    assert client.get("/api/health").json()["ai_mode"] == "mock"

    # 1. New pothole report -> ticket routed to the local council (road type unknown)
    a = report("Big pothole on the main road near the school")
    assert a["status"] == "created"
    t = a["ticket"]
    assert t["category"] == "roads" and t["office"]["type"] == "local_council"
    citizen = a["reporter_token"]

    # 2. Second person, 20 m away -> merged, priority up
    b = report("pothole here", lat=LAT + 0.00018)
    assert b["status"] == "merged" and b["ticket"]["id"] == t["id"]
    assert b["ticket"]["report_count"] == 2

    # 3. Me too
    c = client.post(f"/api/tickets/{t['id']}/metoo", json={}).json()
    assert c["ticket"]["report_count"] == 3

    # 4. Neighbour subscribes to fixes near home
    client.post("/api/subscriptions", json={"token": "neighbour", "lat": LAT + 0.001, "lng": LNG, "radius_m": 500})

    # 5. Officer inbox
    inbox = client.get(f"/api/offices/{t['office']['id']}/tickets", headers=ADMIN).json()
    assert inbox[0]["id"] == t["id"]
    client.post(f"/api/tickets/{t['id']}/status", json={"status": "in_progress"}, headers=ADMIN)

    # 6. Overdue -> escalation letter
    client.post(f"/api/admin/demo/age/{t['id']}", headers=ADMIN)
    esc = client.post("/api/admin/escalations/run", headers=ADMIN).json()
    assert esc["escalated"] and esc["escalated"][0]["code"] == t["code"]

    # 7. Fake fix (same photo) -> rejected
    fake = client.post(f"/api/tickets/{t['id']}/fix", data={"lat": LAT, "lng": LNG}, headers=ADMIN,
                       files={"photo": ("a.jpg", POTHOLE, "image/jpeg")}).json()
    assert fake["verdict"]["verdict"] == "not_fixed"
    assert fake["ticket"]["status"] == "in_progress"

    # 8. Photo from the wrong place -> rejected without even asking the AI
    far = client.post(f"/api/tickets/{t['id']}/fix", data={"lat": LAT + 0.01, "lng": LNG}, headers=ADMIN,
                      files={"photo": ("a.jpg", REPAIRED, "image/jpeg")}).json()
    assert far["verdict"]["verdict"] == "wrong_place"

    # 9. Real fix -> verified, everyone notified
    real = client.post(f"/api/tickets/{t['id']}/fix", data={"lat": LAT, "lng": LNG}, headers=ADMIN,
                       files={"photo": ("b.jpg", REPAIRED, "image/jpeg")}).json()
    assert real["verdict"]["verdict"] == "fixed" and real["ticket"]["status"] == "fixed"
    assert real["verdict"]["notified"] >= 3
    notes = client.get("/api/notifications", params={"token": citizen}).json()
    assert any("Fixed and verified" in n["title"] for n in notes)
    assert any("Fixed and verified" in n["title"]
               for n in client.get("/api/notifications", params={"token": "neighbour"}).json())

    # 10. Timeline has the whole story
    timeline = [e["type"] for e in client.get(f"/api/tickets/{t['code']}").json()["timeline"]]
    for step in ["created", "assigned", "merged", "metoo", "in_progress", "escalated", "fix_rejected", "verified"]:
        assert step in timeline, step

    # 11. Citizen reopens
    re = client.post(f"/api/tickets/{t['id']}/reopen", json={"reporter_token": citizen, "reason": "Broke again"})
    assert re.json()["status"] == "in_progress"

    # 12. Scoreboard works
    assert client.get("/api/admin/scoreboard").json()


def test_emergency_and_rejections():
    e = report("Live wire sparking and fire on the road", photo=None, lat=LAT + 0.05)
    assert e["status"] in ("emergency", "created") and e["emergency"] is True
    assert any(n["number"] == "119" for n in e["emergency_numbers"])

    r = report("A police officer took a bribe from me", photo=None)
    assert r["status"] == "rejected" and "bribery" in r["redirects"]

    assert client.post("/api/reports", data={"text": "", "lat": LAT, "lng": LNG}).status_code == 422


def test_water_leak_routes_to_water_board():
    w = report("Water pipe burst and leaking on the road", lat=LAT + 0.02)
    assert w["ticket"]["office"]["type"] == "nwsdb"


def test_photo_is_stripped_of_exif():
    im = Image.new("RGB", (100, 100), "white")
    exif = Image.Exif()
    exif[0x010F] = "SecretPhoneMaker"
    buf = io.BytesIO()
    im.save(buf, "JPEG", exif=exif)
    res = report("garbage dumped here", photo=buf.getvalue(), lat=LAT + 0.03)
    url = res["ticket"]["before_photo_url"]
    stored = client.get(url.replace("http://localhost:8000", "")).content
    assert b"SecretPhoneMaker" not in stored


def test_stats_and_sample_data():
    added = client.post("/api/admin/demo/seed", headers=ADMIN).json()["added"]
    assert added == 20
    s = client.get("/api/stats").json()
    assert s["totals"]["tickets"] >= 12 and s["totals"]["fixed"] >= 5
    assert s["totals"]["fake_fixes_caught"] >= 1 and s["totals"]["avg_fix_hours"]
    assert s["feed"] and s["recent_fixed"] and s["by_category"]
    assert len(client.get("/api/tickets").json()) >= 12
    assert client.post("/api/admin/demo/reset", headers=ADMIN).status_code == 400
    assert client.post("/api/admin/demo/reset?confirm=DELETE", headers=ADMIN).json()["ok"]
    assert client.get("/api/stats").json()["totals"]["tickets"] == 0


def test_staff_login_and_office_rules():
    assert client.post("/api/admin/demo/seed").status_code == 401           # no sign-in
    bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401
    officer = login("nwsdb")
    me = client.get("/api/auth/me", headers=officer).json()
    assert me["role"] == "officer" and me["office"].startswith("NWSDB")
    assert client.post("/api/admin/demo/seed", headers=officer).status_code == 403   # officers aren't admins
    offices = {o["type"]: o["id"] for o in client.get("/api/offices").json()}
    assert client.get(f"/api/offices/{offices['nwsdb']}/tickets", headers=officer).status_code == 200
    assert client.get(f"/api/offices/{offices['rda']}/tickets", headers=officer).status_code == 403
    client.post("/api/auth/logout", headers=officer)
    assert client.get("/api/auth/me", headers=officer).status_code == 401
    log = client.get("/api/admin/audit", headers=ADMIN).json()
    assert any(a["action"] == "signed in" and a["username"] == "nwsdb" for a in log)


def test_new_departments_route_correctly():
    cases = {
        "Mosquito larvae in water inside old tyres, dengue risk": "moh",
        "Electric pole leaning and power line hanging low": "leco",
        "Canal ela is blocked and overflowing": "irrigation",
        "Factory smoke and burning plastic every night": "cea",
        "A fallen tree is blocking the road": "dmc",
        "Railway level crossing gate is broken": "railways",
        "Traffic light at the junction is not working": "traffic_police",
    }
    for text, office_type in cases.items():
        r = client.post("/api/reports", data={"lat": LAT, "lng": LNG, "text": text}).json()
        assert r["status"] in ("created", "merged"), (text, r)
        assert r["ticket"]["office"]["type"] == office_type, (text, r["ticket"]["office"])
    accounts = {a["username"] for a in client.get("/api/auth/demo-accounts").json()["accounts"]}
    assert {"moh", "leco", "ceb", "irrigation", "cea", "dmc", "railways", "traffic"} <= accounts


def test_officer_sets_deadline_with_reason():
    from datetime import datetime, timedelta, timezone
    t = client.post("/api/reports", data={"lat": LAT + 0.02, "lng": LNG, "text": "Garbage dumped near the temple"}).json()["ticket"]
    officer = login("council") if t["office"]["type"] == "local_council" else ADMIN
    new = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat()
    assert client.post(f"/api/tickets/{t['id']}/deadline", json={"deadline": new, "reason": ""}, headers=officer).status_code == 422
    too_far = (datetime.now(timezone.utc) + timedelta(days=200)).isoformat()
    assert client.post(f"/api/tickets/{t['id']}/deadline", json={"deadline": too_far, "reason": "Need a contractor"}, headers=officer).status_code == 422
    r = client.post(f"/api/tickets/{t['id']}/deadline", json={"deadline": new, "reason": "Waiting for the garbage truck repair"}, headers=officer)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["deadline_changes"] == 1
    assert any(e["type"] == "deadline_changed" and "garbage truck" in e["note"] for e in body["timeline"])
    rda = login("rda")
    assert client.post(f"/api/tickets/{t['id']}/deadline", json={"deadline": new, "reason": "Not my office"}, headers=rda).status_code == 403
