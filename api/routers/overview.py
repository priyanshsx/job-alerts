#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/routers/overview.py
# Purpose: Dashboard, People, Engage and Costs, plus the workspace itself (name, campaigns, markets).
#--------------------------------------------------------------#

# Imports libraries
from fastapi import APIRouter, Depends, HTTPException
from api.deps import Workspace, allowed_workspaces, current_user, current_workspace
from api.schemas import EngageIn, PersonIn
from api.services import overview as svc
from api.services.core import data
#--------------------------------------------------------------#

router = APIRouter(prefix="/api", tags=["overview"])
#--------------------------------------------------------------#

@router.get("/workspaces")
def workspaces():
    """The switcher's list."""
    return [{"name": n} for n in allowed_workspaces(current_user())]

@router.get("/workspace")
def workspace(ws: Workspace = Depends(current_workspace)):
    return {"id": ws.id, "name": ws.name, "markets": data.markets(), "stages": data.STAGES,
            "stage_columns": {s: data.STAGE_COLUMNS.get(s, s) for s in data.STAGES},
            "campaigns": [{"id": c.id, "name": c.name} for c in ws.campaigns],
            "channels": data.cfg().get("channels") or ["Email"], "follow_ups": data.schedule(),
            "website_emails": data.website_mode()}

@router.get("/dashboard")
def dashboard(market: str | None = None, ws: Workspace = Depends(current_workspace)):
    return svc.dashboard(ws, market)

@router.get("/people")
def people(ws: Workspace = Depends(current_workspace)):
    return svc.people(ws)

@router.patch("/people/{person_id}")
def update_person(person_id: int, body: PersonIn, ws: Workspace = Depends(current_workspace)):
    if not svc.update_person(ws, person_id, body.status, body.note):
        raise HTTPException(404, "Person not found")
    return {"result": "saved"}

@router.get("/engage")
def engage(ws: Workspace = Depends(current_workspace)):
    return svc.engage(ws)

@router.post("/engage/{item_id}")
def mark_post(item_id: int, body: EngageIn, ws: Workspace = Depends(current_workspace)):
    svc.mark_post(ws, item_id, body.action)
    return {"result": body.action or "undone"}

@router.get("/costs")
def costs(ws: Workspace = Depends(current_workspace)):
    return svc.costs(ws)
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
