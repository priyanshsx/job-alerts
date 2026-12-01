#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/worker.py
# Purpose: runs the web app's background jobs, one at a time:
#            enrich   find the website and email, check it, read company news, write the drafts
#            draft    write the email drafts (first, follow-ups, check-in)
#            redraft  write a new version of the drafts
#            auto_emails  write the emails the automatic sender sends once you approve them (e.g. Bacon)
# Run:     python3 -m api.worker          (leave it running next to the API)
#          python3 -m api.worker --once   (run what's queued, then stop)
#--------------------------------------------------------------#

# Imports libraries
import argparse
import json
import time
import traceback
from api.deps import load_workspace
from api.jobs import queue
from api.services.core import check, data
#--------------------------------------------------------------#

# Global variables
IDLE_SECONDS = 2
#--------------------------------------------------------------#

def run_job(job: dict) -> list[str]:
    payload = json.loads(job["payload"] or "{}")
    ids = [int(i) for i in payload.get("lead_ids", [])]
    conn = data._conn()                                       # only this workspace's leads
    try:
        ws_name = conn.execute("SELECT name FROM app.workspaces WHERE id = ?", (job["workspace_id"],)).fetchone()[0]
    finally:
        conn.close()
    ws = load_workspace(ws_name)
    data.use(ws.name)                                         # console_data reads this workspace's clients
    check(ws)
    conn = data._conn()
    try:
        ids = [r[0] for r in conn.execute(
            f"SELECT id FROM leads WHERE id IN ({','.join('?' * len(ids)) or 'NULL'}) AND client_id IN {data._in(ws.client_ids)}",
            ids)]
    finally:
        conn.close()
    step = lambda n, total, company: queue.progress(job["id"], f"{n} of {total}: {company}")
    if job["kind"] == "enrich":
        return data.enrich_now(ids, step)
    if job["kind"] == "draft":
        return data.write_drafts(ids, progress=step)
    if job["kind"] == "redraft":
        return data.write_drafts(ids, new_version=True, progress=step)
    if job["kind"] == "auto_emails":
        return data.write_auto_emails(ids, progress=step)
    raise ValueError(f"unknown job kind {job['kind']}")

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="run what's queued, then stop")
    args = parser.parse_args()
    print("worker: waiting for jobs (Ctrl+C to stop)")
    while True:
        job = queue.claim()
        if not job:
            if args.once:
                return
            time.sleep(IDLE_SECONDS)
            continue
        print(f"worker: job {job['id']} ({job['kind']}) started")
        try:
            lines = run_job(job)
            queue.finish(job["id"], result=lines)
            print(f"worker: job {job['id']} done: {len(lines)} lines")
        except Exception as e:
            traceback.print_exc()
            queue.finish(job["id"], error=f"{type(e).__name__}: {str(e)[:300]}")


if __name__ == "__main__":
    main()
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
