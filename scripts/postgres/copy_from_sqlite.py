#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: scripts/postgres/copy_from_sqlite.py
# Purpose: copies everything from the two SQLite databases into Postgres, then checks it.
#            data/job_alerts.db (job-alerts)       -> schema jobs
#            suggester.db (content-suggester)      -> schema content
#          Then creates the workspace and its campaigns from config/console.yaml
#          (Vizcorn: "EU & US" = vizcorn, "India" = vizcorn_india), so all their leads, people,
#          posts and costs belong to one workspace.
#          Every row keeps its id, so links between tables stay right. The SQLite files are only read.
#          At the end: a table with the row count in SQLite and in Postgres for every table.
# Run:     DATABASE_URL must be set in .env (e.g. postgresql://localhost/gtm)
#          python3 scripts/postgres/copy_from_sqlite.py            (into an empty database)
#          python3 scripts/postgres/copy_from_sqlite.py --fresh    (empties the Postgres tables first)
#--------------------------------------------------------------#

# Imports libraries
import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from job_alerts.core.db import DB_PATH, ROOT, get_conn, suggester_db_path, using_postgres
from job_alerts.core.pg_migrate import migrate
#--------------------------------------------------------------#

# Global variables
SKIP = {("content", "schema_migrations")}
BATCH = 500
#--------------------------------------------------------------#

def _sqlite(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise SystemExit(f"SQLite database not found: {path}")
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)

def _pg_columns(pg, schema: str, table: str) -> dict[str, str]:
    return {r[0]: r[1] for r in pg.execute(
        "SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = %s AND table_name = %s",
        (schema, table)).fetchall()}

def _coerce(value, pg_type: str, where: str, problems: list):
    """SQLite lets any value into any column; Postgres doesn't. Fix the harmless cases, report the rest."""
    if value is None:
        return None
    if pg_type == "bigint":
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        text = str(value).strip()
        if text == "":
            return None
        try:
            return int(float(text))
        except ValueError:
            problems.append(f"{where}: {value!r} isn't a whole number, stored as empty")
            return None
    if pg_type == "double precision":
        try:
            return float(value)
        except (TypeError, ValueError):
            problems.append(f"{where}: {value!r} isn't a number, stored as empty")
            return None
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value if isinstance(value, str) else str(value)
#--------------------------------------------------------------#

def copy_schema(pg, src: sqlite3.Connection, schema: str, problems: list) -> list[tuple]:
    report = []
    tables = [t for (t,) in src.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                         "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for table in tables:
        if (schema, table) in SKIP:
            continue
        pg_cols = _pg_columns(pg, schema, table)
        if not pg_cols:
            problems.append(f"{schema}.{table}: not in Postgres (run make_baseline.py, then migrate)")
            continue
        src_cols = [r[1] for r in src.execute(f"PRAGMA table_info([{table}])")]
        cols = [c for c in src_cols if c in pg_cols]
        missing = [c for c in src_cols if c not in pg_cols]
        if missing:
            problems.append(f"{schema}.{table}: columns not in Postgres, not copied: {missing}")
        sql = f"INSERT INTO {schema}.{table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
        rows = src.execute(f"SELECT {', '.join(cols)} FROM [{table}]").fetchall()
        batch = []
        for n, row in enumerate(rows):
            batch.append(tuple(_coerce(v, pg_cols[c], f"{schema}.{table} row {n + 1} {c}", problems)
                               for c, v in zip(cols, row)))
            if len(batch) >= BATCH:
                pg.cursor().executemany(sql, batch)
                batch = []
        if batch:
            pg.cursor().executemany(sql, batch)
        if "id" in pg_cols:                            # new rows continue after the copied ids
            pg.execute(f"SELECT setval(pg_get_serial_sequence('{schema}.{table}', 'id'), "
                       f"COALESCE((SELECT MAX(id) FROM {schema}.{table}), 1), "
                       f"(SELECT MAX(id) FROM {schema}.{table}) IS NOT NULL)")
        after = pg.execute(f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]
        report.append((f"{schema}.{table}", len(rows), after))
    return report
#--------------------------------------------------------------#

# The workspaces and their campaigns, from config/console.yaml (the API does the same at every start)
def make_workspace(pg) -> str:
    pg.commit()
    from api.services import workspaces
    return "workspaces: " + ("; ".join(workspaces.sync()) or "already up to date")
#--------------------------------------------------------------#

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true", help="empty the Postgres tables first")
    args = parser.parse_args()
    if not using_postgres():
        raise SystemExit("Set DATABASE_URL in .env first (e.g. postgresql://localhost/gtm)")
    migrate()
    conn = get_conn()
    pg = conn.raw                                      # plain psycopg: %s placeholders below

    tables = [f"{s}.{t}" for s, t in pg.execute(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_schema IN ('jobs', 'content') AND table_type = 'BASE TABLE'").fetchall()]
    filled = [t for t in tables if pg.execute(f"SELECT EXISTS (SELECT 1 FROM {t})").fetchone()[0]]
    if filled and not args.fresh:
        raise SystemExit(f"Postgres already has data in {len(filled)} tables (e.g. {filled[0]}). "
                         "Run with --fresh to empty them and copy again.")
    if args.fresh:
        pg.execute("TRUNCATE " + ", ".join(tables + ["app.campaigns", "app.workspaces"]) + " RESTART IDENTITY CASCADE")

    problems, report = [], []
    report += copy_schema(pg, _sqlite(DB_PATH), "jobs", problems)
    report += copy_schema(pg, _sqlite(suggester_db_path()), "content", problems)
    summary = make_workspace(pg)
    pg.commit()
    conn.close()

    width = max(len(t) for t, _, _ in report)
    print(f"\n{'table':<{width}}  {'SQLite':>8}  {'Postgres':>8}")
    bad = 0
    for table, before, after in report:
        flag = "" if before == after else "  <- DIFFERENT"
        bad += bool(flag)
        print(f"{table:<{width}}  {before:>8}  {after:>8}{flag}")
    print(f"\n{summary}")
    for p in problems[:30]:
        print(f"  note: {p}")
    if len(problems) > 30:
        print(f"  … and {len(problems) - 30} more notes")
    print("\nAll tables match." if not bad else f"\n{bad} tables don't match: don't switch yet, send me this output.")


if __name__ == "__main__":
    main()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
