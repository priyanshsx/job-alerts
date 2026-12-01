#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/routers/leads.py
# Purpose: lead list, lead page, contact, status log and email drafts. Thin: workspace check, then the service.
#--------------------------------------------------------------#

# Imports libraries
from fastapi import APIRouter, Depends, HTTPException
from api.deps import Workspace, current_workspace
from api.jobs import queue
from api.schemas import ApproveIn, AutoEmailIn, ContactIn, DraftIn, EventIn, LeadIds
from api.services import leads as svc
from api.services.core import lead_in
#--------------------------------------------------------------#

router = APIRouter(prefix="/api", tags=["leads"])
STEPS = ("first", "follow_up_1", "follow_up_2", "check_in")
#--------------------------------------------------------------#

@router.get("/leads")
def list_leads(market: str | None = None, stage: str | None = None, q: str | None = None,
               campaign: int | None = None, ws: Workspace = Depends(current_workspace)):
    return svc.list_leads(ws, market=market, stage=stage, search=q, campaign_id=campaign)

@router.get("/leads/{lead_id}")
def lead_page(lead_id: int, ws: Workspace = Depends(current_workspace)):
    return svc.lead_detail(ws, lead_id)

@router.patch("/leads/{lead_id}/contact")
def save_contact(lead_id: int, body: ContactIn, ws: Workspace = Depends(current_workspace)):
    handles = body.model_dump(include={"contact_x", "contact_telegram", "contact_discord", "company_x"})
    return {"result": svc.save_contact(ws, lead_id, body.name, body.linkedin, body.company, body.title, body.website,
                                       handles)}

@router.post("/leads/{lead_id}/events", status_code=201)
def add_event(lead_id: int, body: EventIn, ws: Workspace = Depends(current_workspace)):
    svc.add_event(ws, lead_id, body.event, body.note, body.happened_on.isoformat() if body.happened_on else None)
    return {"result": "logged"}

@router.delete("/events/{event_id}")
def undo_event(event_id: int, ws: Workspace = Depends(current_workspace)):
    svc.undo_event(ws, event_id)
    return {"result": "undone"}

@router.put("/leads/{lead_id}/drafts/{step}")
def save_draft(lead_id: int, step: str, body: DraftIn, ws: Workspace = Depends(current_workspace)):
    if step not in STEPS:
        raise HTTPException(404, "No such email step")
    svc.save_draft(ws, lead_id, step, body.subject, body.body)
    return {"result": "saved"}
#--------------------------------------------------------------#

# Background work: answers at once with a job id; GET /api/jobs/{id} shows progress
@router.post("/leads/enrich", status_code=202)
def enrich(body: LeadIds, ws: Workspace = Depends(current_workspace)):
    for lead_id in body.lead_ids:
        lead_in(ws, lead_id)
    return {"job_id": queue.add(ws.id, "enrich", {"lead_ids": body.lead_ids})}

@router.post("/leads/{lead_id}/drafts", status_code=202)
def write_drafts(lead_id: int, new_version: bool = False, ws: Workspace = Depends(current_workspace)):
    lead_in(ws, lead_id)
    return {"job_id": queue.add(ws.id, "redraft" if new_version else "draft", {"lead_ids": [lead_id]})}

# The automatic sender (e.g. Bacon): write the email, edit it, approve it (it then sends by itself)
@router.post("/leads/auto-emails", status_code=202)
def write_auto_emails(body: LeadIds, ws: Workspace = Depends(current_workspace)):
    for lead_id in body.lead_ids:
        lead_in(ws, lead_id)
    return {"job_id": queue.add(ws.id, "auto_emails", {"lead_ids": body.lead_ids})}

@router.put("/leads/{lead_id}/auto-email")
def save_auto_email(lead_id: int, body: AutoEmailIn, ws: Workspace = Depends(current_workspace)):
    return {"result": svc.auto_email(ws, lead_id, "save", body)}

@router.post("/leads/{lead_id}/auto-email/approve")
def approve_auto_email(lead_id: int, body: ApproveIn, ws: Workspace = Depends(current_workspace)):
    return {"result": svc.auto_email(ws, lead_id, "approve", body)}

@router.delete("/leads/{lead_id}/auto-email")
def discard_auto_email(lead_id: int, ws: Workspace = Depends(current_workspace)):
    return {"result": svc.auto_email(ws, lead_id, "discard", None)}

@router.get("/jobs/{job_id}")
def job_status(job_id: int, ws: Workspace = Depends(current_workspace)):
    job = queue.get(ws.id, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
