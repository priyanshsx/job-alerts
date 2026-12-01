#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/jobs/queue.py
# Purpose: background work the web app asks for (enrichment, email drafts). A page never waits for it:
#          the API adds a job and answers at once; the worker (python3 -m api.worker) runs it and writes
#          progress; the page asks GET /api/jobs/{id} until it's done.
#          Postgres hands each job to exactly one worker (FOR UPDATE SKIP LOCKED), so several can run.
#--------------------------------------------------------------#

# Imports libraries
import json
from datetime import datetime, timezone
from job_alerts.core.db import get_conn
#--------------------------------------------------------------#

# Global variables
KINDS = {"enrich", "draft", "redraft", "auto_emails"}
#--------------------------------------------------------------#

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def add(workspace_id: int, kind: str, payload: dict) -> int:
    if kind not in KINDS:
        raise ValueError(kind)
    conn = get_conn()
    try:
        job_id = conn.execute("INSERT INTO app.jobs (workspace_id, kind, payload, status, created_at) "
                              "VALUES (?, ?, ?, 'queued', ?) RETURNING id",
                              (workspace_id, kind, json.dumps(payload), _now())).fetchone()[0]
        conn.commit()
        return job_id
    finally:
        conn.close()

def get(workspace_id: int, job_id: int) -> dict | None:
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM app.jobs WHERE id = ? AND workspace_id = ?", (job_id, workspace_id)).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    job = dict(row)
    for key in ("payload", "result"):
        if job.get(key):
            try:
                job[key] = json.loads(job[key])
            except ValueError:
                pass
    return job

def claim() -> dict | None:
    """The oldest queued job, marked running (None if there's nothing to do)."""
    conn = get_conn()
    try:
        row = conn.execute(
            """UPDATE app.jobs SET status = 'running', started_at = ?
               WHERE id = (SELECT id FROM app.jobs WHERE status = 'queued' ORDER BY id
                           FOR UPDATE SKIP LOCKED LIMIT 1)
               RETURNING *""", (_now(),)).fetchone()
        conn.commit()
        return dict(row) if row else None
    finally:
        conn.close()

def progress(job_id: int, text: str) -> None:
    conn = get_conn()
    try:
        conn.execute("UPDATE app.jobs SET progress = ? WHERE id = ?", (text, job_id))
        conn.commit()
    finally:
        conn.close()

def finish(job_id: int, result=None, error: str | None = None) -> None:
    conn = get_conn()
    try:
        conn.execute("UPDATE app.jobs SET status = ?, result = ?, error = ?, finished_at = ? WHERE id = ?",
                     ("failed" if error else "done", json.dumps(result) if result is not None else None,
                      error, _now(), job_id))
        conn.commit()
    finally:
        conn.close()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
