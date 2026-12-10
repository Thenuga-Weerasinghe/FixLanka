# FixLanka

**Snap it. We route it. AI proves it's fixed.**

Citizens in Sri Lanka report broken roads, garbage, blocked drains, street lights and water leaks
with a photo and a voice note in **Sinhala, Tamil or English**. Gemini understands the report,
sends it to the right office, and later checks the officer's "after" photo, so a ticket is only
closed when the fix is real. A separate **Integrity mode** lets people report bribery or police
misconduct anonymously, with no photo needed.

Built for **DevFest Sri Lanka 2026 · AI Kasthiram** (Track 1: Government Digitalisation).

<p>
  <img src="docs/screenshots/home.png" width="230" alt="Home" />
  <img src="docs/screenshots/ai-scan.png" width="230" alt="AI scanning a report" />
  <img src="docs/screenshots/ticket.png" width="230" alt="Fixed ticket" />
</p>
<img src="docs/screenshots/home-desktop.png" width="700" alt="Home on a laptop" />
<img src="docs/screenshots/officer-verdict.png" width="700" alt="Officer: AI verifies the fix" />

## Features

| | Feature | How |
| --- | --- | --- |
| 📸 | Report in 3 taps | Photo (live camera in the browser, phone or laptop webcam, or choose a file) → type or speak (Sinhala / Tamil / Singlish / English) → location |
| 🧠 | AI understands it | Category, severity, size estimate, outline box on the photo, summary in 3 languages |
| 🏢 | Routed automatically to 12 departments | Council, RDA, Provincial RDA, NWSDB, LECO/CEB, MOH (dengue), Irrigation, CEA, DMC, Railways, Traffic Police, with a fix deadline |
| 🔁 | No duplicates | Same problem nearby joins the existing ticket ("I saw it too") |
| 🚨 | Emergencies | Dangerous reports show 119 / 110 / 1990 / 117 call buttons |
| 🕶️ | Privacy | Faces and number plates blurred, GPS/EXIF stripped, no account needed |
| ✅ | AI fix verification | Before vs after photo + location check: VERIFIED, NOT FIXED or WRONG PLACE |
| 🔔 | Notifications | Reporters, followers and nearby people are told when it's really fixed |
| 📅 | Officer sets the deadline | The AI suggests one from severity; the officer can change it with a reason that citizens see on the timeline, reporters are notified, and the change is audit-logged and counted on the leaderboard |
| ⏰ | Escalation | Overdue tickets get a formal letter (English + Sinhala), optionally via a **Google ADK** agent |
| 📊 | Transparency | Public dashboard: fix times, fake fixes caught, which office fixes fastest |
| 🛡️ | Safe reports | Anonymous bribery / misconduct complaints → AI interview → letter for CIABOC (1954) or the Police Commission (1960) |
| 💊 | Drug dealing reports | Anonymous tip-offs routed to the Police narcotics line (1997); location blurred to ~100 m; safety advice built in |
| 🤝 | Help, not police | "Someone needs help to quit" goes to the NDDCB treatment helpline 1927, and no case is created |
| 🔥 | AI hotspot detection | Separate drug reports within 300 m become a pattern (2) or hotspot (3+), flagged when near a school |
| 👮 | Badge patterns | The same badge number in separate complaints is flagged for investigators (a lead, never proof) |
| ☰ | Menu + settings | Menu bar on laptops, slide-in menu on phones: Transparency, Staff portal, How it works, language, **Light / Dark / Auto theme**, larger text, less animation, help lines, "Forget me on this device" |
| 🚪 | Quick exit | One tap (or Esc twice) leaves Safe-report mode for a harmless page and removes it from Back history |

<p>
  <img src="docs/screenshots/map.png" width="230" alt="City map" />
  <img src="docs/screenshots/integrity.png" width="230" alt="Integrity mode" />
  <img src="docs/screenshots/transparency.png" width="230" alt="Transparency dashboard" />
</p>

<p>
  <img src="docs/screenshots/safe-report.png" width="230" alt="Safe report topics" />
  <img src="docs/screenshots/quit-help.png" width="230" alt="Help to quit" />
</p>
<img src="docs/screenshots/investigator.png" width="700" alt="Investigator: drug hotspots and badge patterns" />

## Who sees what (staff login)

Citizens never log in, and the citizen app doesn't link to the staff side. Staff open **`/#/staff`** directly
(judges: there's a note on the "How FixLanka works" page).
The server checks the role on every request, not just the screen.

| Account | Role | Can see |
| --- | --- | --- |
| `council`, `rda`, `prda`, `nwsdb`, `leco`, `ceb`, `moh`, `irrigation`, `cea`, `dmc`, `railways`, `traffic` | Officer | **Only their own office's** tickets: start work, upload the after photo, correct the AI |
| `admin` | Admin | Dashboards, escalations, demo data, **audit log**. Can't read anonymous cases |
| `ciaboc` | Investigator | Only bribery complaints + repeat badge numbers |
| `npc` | Investigator | Only police-conduct complaints |
| `narcotics` | Investigator | Only drug reports + the hotspot map |
| (nobody) | Public | `/#/city` transparency dashboard |

Demo password for all: **`fixlanka2026`** (change with `STAFF_DEMO_PASSWORD` in `.env`; `STAFF_DEMO_ACCOUNTS=0`
hides the one-click list). 5 wrong passwords lock an account for 15 minutes. Every sign-in, fix, correction
and **every anonymous case an investigator opens** goes into the audit log (Admin page).

<img src="docs/screenshots/staff-login.png" width="700" alt="Staff login with demo accounts" />

## How to submit a Safe report (bribery or drugs)

1. Tap **Integrity** in the bottom bar, then pick a topic.
2. Choose **Fully anonymous** (or Confidential, to leave a contact only investigators can see).
3. Type or speak what happened. For drugs you can add a rough location; it's blurred to about 100 m.
4. Answer the AI's 1–3 questions, then **Prepare my complaint / report**.
5. Write down the **case code + PIN**, then email, print or call the hotline shown. Track it later with the code + PIN.

### After sending: the whistleblower mailbox

- **Track an existing case** with the code + PIN to see a live stepper: Sent → Received → Investigating → Closed, plus any note from the investigators.
- **Anonymous two-way messages:** investigators can ask a follow-up question; you answer from the same screen. They never learn who you are (no account, no phone, no IP stored).
- Investigators set the status (Received / Investigating / Closed: action taken / Closed: not enough evidence / Referred elsewhere). Every change is audit-logged.
- **Judges demo:** Integrity → Track → code `IC-DEMO1954`, PIN `246810`. Then sign in as `ciaboc` at `#/staff` to answer from the investigator side.

## Departments and what goes where

| Problem type | Goes to | Officer login |
| --- | --- | --- |
| Garbage, drains, street lights, local roads, other | Pradeshiya Sabha / Urban / Municipal Council | `council` |
| National roads (A/B) | RDA | `rda` |
| Provincial roads (C/D) | Provincial RDA | `prda` |
| Water leaks, no water | NWSDB | `nwsdb` |
| Power poles and lines, transformers, power cuts | LECO where it covers the area, otherwise CEB | `leco`, `ceb` |
| 🦟 Dengue breeding sites, food hygiene, dead animals | MOH office (PHI) | `moh` |
| Canals (ela), tanks (wewa), canal flooding | Irrigation Department | `irrigation` |
| Burning, factory smoke or waste, pollution | Central Environmental Authority | `cea` |
| Fallen trees, landslide signs, flood risk | Disaster Management Centre | `dmc` |
| Level crossings, stations, tracks | Sri Lanka Railways | `railways` |
| Broken traffic lights, dangerous junctions | Traffic Police | `traffic` |

Routing is plain rules (`app/services/routing.py`), not AI: Gemini picks the problem type, the code picks the office.
Offices and their areas are in `app/seed.py`; new ones are added automatically on the next start.

## AI tools used

| Tool | Used for |
| --- | --- |
| **Gemini API** (`google-genai`) | Understanding reports (image + audio + text), blurring regions, duplicate check, fix verification, letters, Integrity interview |
| **Google ADK** | Escalation agent with two tools (find overdue tickets, escalate one) |
| **Google Antigravity** | Development environment |
| **Lovable** | Early design exploration (line icons, bento layout) |
| **Claude** (Anthropic) | Coding assistant for code and documentation |

## Tech stack

FastAPI · SQLAlchemy (SQLite, Postgres-ready) · Pillow · React 18 + Vite · Leaflet (OpenStreetMap tiles, no API key)

## Run it

**Easiest (judges):** extract the folder and double-click **`Start FixLanka.bat`** (Windows) or
**`Start FixLanka.command`** (Mac). It creates a Python environment, installs what it needs, and opens Chrome at
`http://127.0.0.1:8000/` with sample data, in mock-AI mode (no key needed). See `OPEN ME FIRST.txt`.

**For development:**

```bash
git clone https://github.com/Thenuga-Weerasinghe/FixLanka.git
cd FixLanka
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env             # Mac/Linux: cp .env.example .env  — then add GEMINI_API_KEY
uvicorn app.main:app --reload
```

| Open | What |
| --- | --- |
| http://localhost:8000/ | Citizen app |
| http://localhost:8000/#/officer | Officer command center |
| http://localhost:8000/#/admin | Admin: escalations, leaderboard, demo data, Integrity cases |
| http://localhost:8000/#/city | Public transparency dashboard |
| http://localhost:8000/docs | Every API endpoint, with "Try it out" |

- The frontend is already built (`frontend/dist`), so **Node.js is not needed** to run it.
  To change the screens: `cd frontend && npm install && npm run dev`, then `npm run build`.
- **No API key?** It runs in **mock mode** (simple rules), shown by the yellow MOCK badge.
  With `GEMINI_API_KEY` the badge turns green and real Gemini is used.
- **Sample data loads by itself** when the database is empty (20 problems across all 12 departments + 7 Safe-report cases,
  all marked "sample data"). Set `DEMO_AUTO_SEED=0` in `.env` to turn that off. Admin → Reset all data wipes everything
  (restart the server to get the samples back, or press **+ Add sample city data**).
- **Phone:** camera, GPS and mic need https. Run `cloudflared tunnel --url http://localhost:8000`
  and open the https link it prints.
- Voice notes need **ffmpeg** (`winget install ffmpeg`). Tests: `pytest -q`.

## What the AI does

| Step | Function (`app/ai/gemini.py`) | Google AI |
| --- | --- | --- |
| Understand a report (photo + voice/text in Sinhala, Tamil, Singlish, English) | `analyze_report` | Gemini, structured JSON |
| Blur faces and number plates | `find_sensitive_regions` + `services/privacy.py` | Gemini object boxes |
| Same problem reported twice? | `compare_same_issue` | Gemini compares 2 photos |
| Is the fix real? | `verify_fix` | Gemini compares before / after |
| Escalation letter (English + Sinhala) | `write_escalation_letter` | Gemini |
| Daily escalation run | `app/ai/agents.py` | **Google ADK** agent with 2 tools |
| Outline the problem + estimate its size | `analyze_report` (`problem_box`, `size_estimate`) | Gemini |
| Safe-report interview (bribery, police, drugs, help-seeking) + letter | `extract_integrity`, `write_complaint` | Gemini |

If Gemini is busy (503) or rate-limited (429), every call retries (1 s, 2 s, 4 s) and then tries the
backup models in `GEMINI_FALLBACK_MODELS`.

All prompts are in `app/ai/prompts.py`. Every Gemini call returns JSON that matches
`app/ai/schemas.py`. If Gemini fails during the demo, report intake falls back to the
mock rules instead of crashing.

## The flow

1. `POST /api/reports` → AI screens it: **rejected** (with where to go instead), **emergency**
   (returns 119 / 110 / 1990 / 117), **merged** into an existing ticket, or **created** and routed.
2. Officer: `GET /api/offices/{id}/tickets` → `POST /api/tickets/{id}/status` (in_progress)
   → `POST /api/tickets/{id}/fix` with the after photo.
3. AI verdict: `fixed` closes the ticket and notifies reporters, me-toos and nearby subscribers;
   `not_fixed`, `wrong_place` (photo taken > 60 m away) or `unclear` keeps it open.
4. Overdue: `POST /api/admin/escalations/run` (add `?use_agent=true` for the ADK agent).

## Endpoints

| Who | Method + path | What |
| --- | --- | --- |
| Citizen | `POST /api/reports` (multipart) | `lat`, `lng`, `text`, `photos` (0–3), `audio`, `reporter_token`, `anonymous`, `contact` |
| Citizen | `GET /api/tickets/{code}` | Ticket + full timeline |
| Citizen | `GET /api/tickets/nearby?lat=&lng=&radius_m=1000` | Open issues near you |
| Citizen | `POST /api/tickets/{id}/metoo` | `{"reporter_token": "..."}` |
| Citizen | `POST /api/tickets/{id}/reopen` | `{"reporter_token": "...", "reason": "..."}` |
| Citizen | `GET /api/my/reports?token=` | My reports |
| Citizen | `POST /api/subscriptions` | Follow a ticket or an area: `{"token", "lat", "lng", "radius_m"}` |
| Citizen | `GET /api/notifications?token=` | Poll every 10 s for the "phone buzzes" moment |
| Officer | `GET /api/offices` | Pick your office (no login in the demo) |
| Officer | `GET /api/offices/{id}/tickets` | Inbox, most urgent first |
| Officer | `POST /api/tickets/{id}/status` | `{"status": "in_progress", "officer": "..."}` |
| Officer | `POST /api/tickets/{id}/fix` (multipart) | `photo`, `lat`, `lng`, `officer`, `note` |
| Officer | `PATCH /api/tickets/{id}` | Correct the AI: category, road_type, severity, office_id |
| Admin | `POST /api/admin/escalations/run?use_agent=false` | Escalate overdue tickets |
| Admin | `GET /api/admin/scoreboard` | Offices ranked by fix rate and speed |
| Demo | `POST /api/admin/demo/age/{id}?days=8` | Make a ticket overdue ("fast-forward 7 days") |
| Public | `GET /api/stats` | Dashboard numbers, per-category counts, live activity feed, latest fixes |
| Public | `GET /api/tickets?status=&limit=` | Every ticket, for the city map |
| Demo | `POST /api/admin/demo/seed` | Add 20 sample problems across all departments (marked "sample data") |
| Demo | `POST /api/admin/demo/reset?confirm=DELETE` | Wipe all tickets, reports and complaints |
| Citizen | `POST /api/integrity/start` (multipart) | Anonymous report: `text`, `audio`, `anonymity`, `contact`, optional `lat`/`lng` (rounded to ~110 m) → case code + PIN + first question, or `status: help` (NDDCB 1927) |
| Citizen | `POST /api/integrity/{code}/answer` (multipart) | `pin`, `text`, `audio` → next question or `ready` |
| Citizen | `POST /api/integrity/{code}/view` | `{"pin"}` → track the case |
| Citizen | `POST /api/integrity/{code}/finalize` | `{"pin"}` → formal complaint (English + Sinhala) |
| Citizen | `POST /api/integrity/{code}/mark-sent` | `{"pin"}` → status sent |
| Citizen | `POST /api/integrity/{code}/messages` | `{"pin","text"}` → anonymous reply to investigators (only after the case is sent) |
| Officer | `POST /api/tickets/{id}/deadline` | `{deadline, reason}`: set a new repair date (reason required, max 90 days, shown to citizens, audit-logged) |
| Staff | `POST /api/auth/login` · `GET /api/auth/me` · `POST /api/auth/logout` | Sign in; send `Authorization: Bearer <token>` on staff calls |
| Admin | `GET /api/admin/audit` | Audit log: who signed in, fixed, corrected, or opened which case |
| Investigator | `GET /api/admin/integrity` | Own agency's cases (summaries only) |
| Investigator | `GET /api/admin/integrity/{code}` | Full case. **Logged** in the audit log |
| Investigator | `POST /api/admin/integrity/{code}/status` | `{"status","note"}`: received / investigating / closed_action / closed_insufficient / referred. Reporter sees it; audit-logged |
| Investigator | `POST /api/admin/integrity/{code}/messages` | `{"text"}` → question to the anonymous reporter |
| Investigator | `GET /api/admin/integrity-patterns` | Drug hotspots (reports within 300 m) / badge numbers in several complaints |

### Calling the API from JavaScript

```js
const API = "http://localhost:8000";
const token = localStorage.getItem("reporter_token");

async function sendReport({ photos, audioBlob, text, lat, lng }) {
  const fd = new FormData();
  fd.append("lat", lat); fd.append("lng", lng); fd.append("text", text || "");
  photos.forEach((f) => fd.append("photos", f));
  if (audioBlob) fd.append("audio", audioBlob, "voice.webm");
  if (token) fd.append("reporter_token", token);
  const res = await (await fetch(`${API}/api/reports`, { method: "POST", body: fd })).json();
  localStorage.setItem("reporter_token", res.reporter_token);
  return res; // res.status: created | merged | rejected | emergency
}
```

Show `res.emergency_numbers` as big call buttons (`tel:119`) when `status === "emergency"`.

## Privacy built in

- Faces and number plates blurred before saving; originals are never written to disk.
- EXIF removed (GPS, phone model); photos resized to 1600 px.
- Reporters are anonymous by default: a random `reporter_token`, no account. Contact details,
  if given, are never in public responses.

## Bonus points checklist

- Claim the Gemini credits (dashboard, last day 7 Dec) and screenshot the proof.
- Open this project in Google Antigravity and screenshot it.
- List every AI tool in the submission: Gemini API, Google ADK, Antigravity, and Claude (used to write code and docs).

## Not built yet (good next steps)

- Login for officers and admins (the demo picks an office from a list).
- Sending complaints and notifications automatically (today: in-app + optional Telegram; complaints are sent by the citizen).
- Live video scanning (today the AI outlines the problem on the uploaded photo).

## Deploy on Railway

The repo has a `Dockerfile` and `railway.json`, so Railway builds it with no extra setup.

1. Railway → **New Project → Deploy from GitHub repo** → pick this repo.
2. **Variables:** add `GEMINI_API_KEY` (and optionally `STAFF_DEMO_PASSWORD`).
3. **Volume:** attach one with mount path `/data` so the database and photos survive redeploys.
4. **Settings → Networking → Generate Domain** to get the public `https://…up.railway.app` link.

Health check: `/api/health` shows `ai_mode: gemini` when the key is picked up.
