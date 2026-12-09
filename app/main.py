import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .db import Base, SessionLocal, add_missing_columns, engine
from .routers import auth as auth_router
from .routers import citizen, integrity, officer, public
from .models import Ticket
from .services.auth import seed_staff
from .services.demo import seed_sample_city
from .seed import seed_offices

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
settings = get_settings()

Base.metadata.create_all(engine)
add_missing_columns()
with SessionLocal() as _db:
    seed_offices(_db)
    seed_staff(_db)
    if settings.demo_auto_seed and not _db.query(Ticket).count():
        seed_sample_city(_db)  # an empty app looks broken in a demo; samples are labelled "sample data"

app = FastAPI(title="FixLanka API",
              description="Snap it. We route it. AI proves it's fixed.", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/media", StaticFiles(directory=settings.storage_dir), name="media")
app.include_router(auth_router.router)
app.include_router(citizen.router)
app.include_router(officer.router)
app.include_router(integrity.router)
app.include_router(public.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"ok": True, "ai_mode": "mock" if settings.use_mock else "gemini", "model": settings.gemini_model}


# The React app (frontend/dist, built with `npm run build`) is served at http://localhost:8000/
# so the whole thing runs with one command. Must be mounted last: /api, /media and /docs win.
FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
