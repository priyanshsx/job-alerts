#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/core/pg_migrate.py
# Purpose: applies db/postgres/*.sql in order, once each (remembered in app.schema_migrations).
#          Both repos' tables live in the one Postgres database (schemas jobs, content, app).
# Run:     python3 -m job_alerts.core.pg_migrate
#--------------------------------------------------------------#

# Imports libraries
from datetime import datetime, timezone
from job_alerts.core.db import ROOT, get_conn, using_postgres
#--------------------------------------------------------------#

# Global variables
FOLDER = ROOT / "db" / "postgres"
#--------------------------------------------------------------#

def migrate() -> list[str]:
    if not using_postgres():
        raise SystemExit("DATABASE_URL isn't set in .env: nothing to migrate in Postgres")
    conn = get_conn()
    conn.executescript("CREATE SCHEMA IF NOT EXISTS app; CREATE TABLE IF NOT EXISTS app.schema_migrations "
                       "(filename TEXT PRIMARY KEY, applied_at TEXT NOT NULL);")
    conn.commit()
    done = {r["filename"] for r in conn.execute("SELECT filename FROM app.schema_migrations")}
    applied = []
    for f in sorted(FOLDER.glob("*.sql")):
        if f.name in done:
            continue
        conn.executescript(f.read_text())
        conn.execute("INSERT INTO app.schema_migrations (filename, applied_at) VALUES (?, ?)",
                     (f.name, datetime.now(timezone.utc).isoformat()))
        conn.commit()
        applied.append(f.name)
        print(f"applied {f.name}")
    conn.close()
    if not applied:
        print("Postgres is up to date")
    return applied


if __name__ == "__main__":
    migrate()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
