import os
import tempfile

# Every test run gets its own empty database, mock AI and no auto sample data.
_tmp = tempfile.mkdtemp()
os.environ.setdefault("AI_MOCK", "1")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("STORAGE_DIR", f"{_tmp}/storage")
os.environ.setdefault("GEMINI_API_KEY", "")
os.environ["DEMO_AUTO_SEED"] = "0"
