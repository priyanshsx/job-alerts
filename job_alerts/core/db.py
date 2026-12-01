#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/core/db.py
# Purpose: every database connection goes through here.
#          DATABASE_URL set in .env (e.g. postgresql://localhost/gtm) -> Postgres (schema "jobs")
#          DATABASE_URL empty                                        -> the SQLite file data/job_alerts.db
#          get_suggester_conn() opens content-suggester's data (schema "content", or its SQLite file).
#          DBError: catch this instead of sqlite3.OperationalError, so the code works on both.
#--------------------------------------------------------------#

# Imports libraries
import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv
#--------------------------------------------------------------#

def _find_root() -> Path:
    for folder in Path(__file__).resolve().parents:
        if (folder / "pyproject.toml").exists():
            return folder
    raise RuntimeError("Couldn't find the repo root (no pyproject.toml) found above db.")
#--------------------------------------------------------------#

ROOT = _find_root()
load_dotenv(ROOT / ".env")
DB_PATH = Path(os.getenv("JOB_ALERTS_DB_PATH") or ROOT / "data" / "job_alerts.db")
DATABASE_URL = (os.getenv("DATABASE_URL") or "").strip()
DEFAULT_SUGGESTER_DB = ROOT.parent.parent / "content-suggester" / "content-suggester-repo" / "data" / "suggester.db"

try:
    import psycopg
    DBError = (sqlite3.Error, psycopg.Error)
except ImportError:                                    # Postgres driver not installed: SQLite only
    DBError = (sqlite3.Error,)
#--------------------------------------------------------------#

def using_postgres() -> bool:
    return bool(DATABASE_URL)

# Connects to the database
def get_conn():
    if DATABASE_URL:
        from job_alerts.core.pg import Connection
        return Connection(DATABASE_URL, "jobs")
    conn = sqlite3.connect(DB_PATH, timeout=10)        # wait up to 10 s if another program is writing
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")            # readers and one writer at the same time
    return conn
#--------------------------------------------------------------#

def suggester_db_path() -> Path:
    return Path(os.getenv("CONTENT_SUGGESTER_DB", str(DEFAULT_SUGGESTER_DB)))

# Content-suggester's data (posts to engage with, requests, hiring posts), read-only. None if not found.
def get_suggester_conn():
    if DATABASE_URL:
        from job_alerts.core.pg import Connection
        return Connection(DATABASE_URL, "content")
    path = suggester_db_path()
    if not path.exists():
        return None
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn
#--------------------------------------------------------------#

# gets client id
def get_client_id(conn, client: str) -> int:
    row = conn.execute("SELECT id FROM clients WHERE name = ?", (client,)).fetchone()
    if row is None:
        raise ValueError(
            f"Client '{client}' not found in the database."
            f"Run: python3 scripts/new_client.py {client}"
        )
    return row["id"]
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
