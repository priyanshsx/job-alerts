#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/deps.py
# Purpose: who is asking, and which workspace they see. Every endpoint depends on current_workspace(),
#          so this is the one place logins plug in. The web app sends the workspace picked in the sidebar
#          switcher as the X-Workspace header (no header: HAIM_WORKSPACE, else the first one).
#          Logins come next: current_user() then checks the session and which workspaces that user may open.
#--------------------------------------------------------------#

# Imports libraries
from dataclasses import dataclass, field
from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from api import settings
from job_alerts.core.db import get_conn
#--------------------------------------------------------------#

@dataclass
class Campaign:
    id: int
    name: str
    client_id: int | None              # the engine's client (jobs.clients)
    client_name: str | None
    content_client_id: int | None      # posts to engage with (content.clients)

@dataclass
class Workspace:
    id: int
    name: str
    campaigns: list[Campaign] = field(default_factory=list)

    @property
    def client_ids(self) -> list[int]:
        return [c.client_id for c in self.campaigns if c.client_id]

    @property
    def client_names(self) -> list[str]:
        return [c.client_name for c in self.campaigns if c.client_name]
#--------------------------------------------------------------#

def load_workspace(name: str | None = None) -> Workspace:
    conn = get_conn()
    try:
        if name:
            row = conn.execute("SELECT id, name FROM app.workspaces WHERE name = ?", (name,)).fetchone()
        else:
            row = conn.execute("SELECT id, name FROM app.workspaces ORDER BY id LIMIT 1").fetchone()
        if not row:
            raise HTTPException(503, "No workspace yet: run scripts/postgres/copy_from_sqlite.py")
        campaigns = [Campaign(r["id"], r["name"], r["jobs_client_id"], r["client_name"], r["content_client_id"])
                     for r in conn.execute(
                         """SELECT c.id, c.name, c.jobs_client_id, c.content_client_id, j.name AS client_name
                            FROM app.campaigns c LEFT JOIN jobs.clients j ON j.id = c.jobs_client_id
                            WHERE c.workspace_id = ? ORDER BY c.id""", (row["id"],))]
        return Workspace(row["id"], row["name"], campaigns)
    finally:
        conn.close()

def current_user() -> dict:
    return {"id": "local", "name": "Local user"}          # Phase 2: the logged-in user

def allowed_workspaces(user: dict) -> list[str]:
    """Workspaces this user may open, in the switcher's order (one account for now: all of them)."""
    from api.services.core import data
    return data.workspace_names()

# async on purpose: the workspace chosen here (data.use) then holds for the whole request,
# including the endpoint, which FastAPI runs in a worker thread with a copy of this context.
async def current_workspace(request: Request) -> Workspace:
    from api.services.core import data
    names = allowed_workspaces(current_user())
    name = request.headers.get("x-workspace") or settings.WORKSPACE or names[0]
    if name not in names:
        raise HTTPException(404, f"No workspace '{name}'")
    ws = await run_in_threadpool(load_workspace, name)
    data.use(ws.name)
    return ws
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
