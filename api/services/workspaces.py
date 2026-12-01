#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/services/workspaces.py
# Purpose: config/console.yaml is where workspaces are defined; this copies them into Postgres
#          (app.workspaces, app.campaigns) when the API starts, so both always agree:
#            - a workspace per entry under "workspaces:"
#            - a campaign per client, named by client_labels (the engine's client row is created if new)
#            - a client moved to another workspace moves with its campaign
#          Nothing is deleted: a workspace removed from the file just stops showing in the switcher.
#--------------------------------------------------------------#

# Imports libraries
from datetime import datetime, timezone
from api.services.core import data
from job_alerts.core.db import ROOT, get_conn
#--------------------------------------------------------------#

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def sync() -> list[str]:
    """Make Postgres match console.yaml. Returns one line per change."""
    changes = []
    conn = get_conn()
    try:
        for name in data.workspace_names():
            ws = data._merged(name)
            row = conn.execute("SELECT id FROM app.workspaces WHERE name = ?", (name,)).fetchone()
            if not row:
                row = conn.execute("INSERT INTO app.workspaces (name, created_at) VALUES (?, ?) RETURNING id",
                                   (name, _now())).fetchone()
                changes.append(f"workspace {name} created")
            ws_id = row[0]
            content_id = None
            if ws.get("suggester_client"):
                found = conn.execute("SELECT id FROM content.clients WHERE name = ?",
                                     (ws["suggester_client"],)).fetchone()
                content_id = found[0] if found else None
            for client in ws.get("clients") or []:
                if not (ROOT / "config" / "clients" / client / "config.yaml").exists():
                    changes.append(f"{name}: no config for {client}, skipped")
                    continue
                job_client = conn.execute("SELECT id FROM jobs.clients WHERE name = ?", (client,)).fetchone()
                if not job_client:
                    job_client = conn.execute(
                        "INSERT INTO jobs.clients (name, config_path, created_at) VALUES (?, ?, ?) RETURNING id",
                        (client, f"config/clients/{client}/config.yaml", _now())).fetchone()
                    changes.append(f"engine client {client} created")
                label = (ws.get("client_labels") or {}).get(client, client)
                before = conn.execute("SELECT id, workspace_id, name, content_client_id FROM app.campaigns "
                                      "WHERE jobs_client_id = ?", (job_client[0],)).fetchone()
                if before and (before["workspace_id"], before["name"], before["content_client_id"]) == \
                        (ws_id, label, content_id):
                    continue
                same_name = conn.execute("SELECT id FROM app.campaigns WHERE workspace_id = ? AND name = ?",
                                         (ws_id, label)).fetchone()
                if before:                       # this client's campaign: moved, renamed or new posts source
                    if same_name and same_name[0] != before["id"]:
                        conn.execute("UPDATE app.campaigns SET name = name || ' (old)', jobs_client_id = NULL "
                                     "WHERE id = ?", (same_name[0],))
                    conn.execute("UPDATE app.campaigns SET workspace_id = ?, name = ?, content_client_id = ? "
                                 "WHERE id = ?", (ws_id, label, content_id, before["id"]))
                elif same_name:                  # a campaign of that name pointed at another client row
                    conn.execute("UPDATE app.campaigns SET jobs_client_id = ?, content_client_id = ? WHERE id = ?",
                                 (job_client[0], content_id, same_name[0]))
                else:
                    conn.execute("INSERT INTO app.campaigns (workspace_id, name, jobs_client_id, content_client_id, "
                                 "created_at) VALUES (?, ?, ?, ?, ?)", (ws_id, label, job_client[0], content_id, _now()))
                changes.append(f"{name}: campaign {label} ({client}) {'updated' if before or same_name else 'created'}")
        conn.commit()
    finally:
        conn.close()
    return changes
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
