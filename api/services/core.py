#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/services/core.py
# Purpose: the logic the Streamlit console runs on (console/console_data.py), used by the API too, so both
#          always agree. deps.current_workspace() picks the workspace for each request (data.use), so
#          console_data reads that workspace's clients from config/console.yaml; check() makes sure they're
#          the same clients Postgres has for it (api/services/workspaces.py keeps the two in step).
#--------------------------------------------------------------#

# Imports libraries
import sys
from pathlib import Path
from fastapi import HTTPException
from api.deps import Workspace
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "console"))
import console_data as data                                   # noqa: E402
#--------------------------------------------------------------#

def check(ws: Workspace) -> None:
    configured = set(data.cfg()["clients"])
    if configured != set(ws.client_names):
        raise HTTPException(500, f"Workspace '{ws.name}' has clients {sorted(ws.client_names)}, but "
                                 f"config/console.yaml lists {sorted(configured)}. Restart the API to copy the file over.")

def lead_in(ws: Workspace, lead_id: int) -> None:
    """404 unless the lead belongs to this workspace."""
    conn = data._conn()
    try:
        ok = conn.execute(f"SELECT 1 FROM leads WHERE id = ? AND client_id IN {data._in(ws.client_ids)}",
                          (lead_id,)).fetchone()
    finally:
        conn.close()
    if not ok:
        raise HTTPException(404, "Lead not found")
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
