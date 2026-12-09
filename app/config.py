"""App settings, read from environment variables or a .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Google AI ---
    gemini_api_key: str = ""
    # Any current Gemini model id works. Check https://ai.google.dev/gemini-api/docs/models
    gemini_model: str = "gemini-3.5-flash"
    # Tried in order when the main model is overloaded (503) or rate-limited (429).
    # Unknown model names are skipped automatically.
    gemini_fallback_models: str = "gemini-3.5-flash-lite,gemini-flash-lite-latest,gemini-2.5-flash"
    gemini_retries: int = 3  # attempts per model, with 1 s, 2 s, 4 s waits
    # "auto" = mock when no API key is set, real Gemini when it is. "1" = always mock, "0" = always real.
    ai_mock: str = "auto"

    # --- Storage ---
    database_url: str = "sqlite:///./civic.db"  # e.g. postgresql+psycopg://user:pass@localhost:5432/civic
    storage_dir: Path = Path("storage")
    public_base_url: str = ""  # empty = relative links (/media/...), works from phones on your Wi-Fi too
    cors_origins: str = "*"  # comma-separated, e.g. http://localhost:5173

    # --- Rules ---
    duplicate_radius_m: float = 50.0     # reports closer than this (same category) are checked as duplicates
    fix_max_distance_m: float = 60.0     # officer's "after" photo must be taken this close to the problem
    nearby_notify_radius_m: float = 500.0
    max_photos: int = 3
    max_upload_mb: int = 8

    # --- Demo ---
    # Fill an empty database with the sample city (20 problems + 7 Safe-report cases) on start.
    # Set DEMO_AUTO_SEED=0 for a real deployment.
    demo_auto_seed: bool = True

    # --- Staff login ---
    # Demo accounts are created on first start with this password. Change it, or set
    # STAFF_DEMO_ACCOUNTS=0 to hide the one-click demo list on the login page.
    staff_demo_password: str = "fixlanka2026"
    staff_demo_accounts: bool = True
    staff_session_hours: int = 12

    # --- Notifications (optional) ---
    telegram_bot_token: str = ""

    @property
    def use_mock(self) -> bool:
        if self.ai_mock == "1":
            return True
        if self.ai_mock == "0":
            return False
        return not self.gemini_api_key


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    (s.storage_dir / "photos").mkdir(parents=True, exist_ok=True)
    (s.storage_dir / "letters").mkdir(parents=True, exist_ok=True)
    return s
