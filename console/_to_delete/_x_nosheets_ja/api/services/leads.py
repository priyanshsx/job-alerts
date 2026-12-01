#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/services/leads.py
# Purpose: leads for the board and table, one lead's page, the contact form and the status log.
#--------------------------------------------------------------#

# Imports libraries
from api.deps import Workspace
from api.services.core import check, data, lead_in
#--------------------------------------------------------------#

# Global variables
CARD_FIELDS = ["id", "company_name", "market", "country", "stage", "latest_signal", "signal_iso", "priority",
               "contact_name", "contact_title", "contact_email", "email_status", "domain", "first_email_on",
               "follow_ups_on", "emails_sent", "next_label", "next_due", "follow_up_due", "order", "client_id",
               "extra_email", "contact_x", "contact_telegram", "auto_send", "outreach_state"]
#--------------------------------------------------------------#

def card(lead: dict, campaigns: dict) -> dict:
    out = {k: lead.get(k) for k in CARD_FIELDS}
    out["campaign"] = campaigns.get(lead["client_id"])
    return out

def list_leads(ws: Workspace, market: str | None = None, stage: str | None = None,
               search: str | None = None, campaign_id: int | None = None) -> list[dict]:
    check(ws)
    campaigns = {c.client_id: c.name for c in ws.campaigns}
    allowed = {c.client_id for c in ws.campaigns if campaign_id in (None, c.id)}
    out = []
    for lead in data.leads():
        if lead["client_id"] not in allowed:
            continue
        if market and market != "All markets" and lead["market"] != market:
            continue
        if stage and lead["stage"] != stage:
            continue
        if not stage and lead["stage"] == "Not a fit":
            continue
        if search:
            s = search.lower()
            if s not in " ".join(str(lead[k] or "") for k in
                                 ("company_name", "latest_signal", "contact_email", "contact_name", "domain",
                                  "contact_title", "extra_email")).lower():
                continue
        out.append(card(lead, campaigns))
    if stage in ("Sent", "Follow-up"):
        out.sort(key=lambda l: (l["order"], l["next_due"] or ""))
    return out

def lead_detail(ws: Workspace, lead_id: int) -> dict:
    check(ws)
    lead_in(ws, lead_id)
    lead = data.lead_detail(lead_id)
    lead.pop("sheet", None)                                   # the old Google Sheet copy isn't shown any more
    lead["drafts"] = data.drafts(lead_id)
    lead["next_step"] = data.next_step(lead)
    lead["campaign"] = next((c.name for c in ws.campaigns if c.client_id == lead["client_id"]), None)
    return lead

def save_contact(ws: Workspace, lead_id: int, name: str, linkedin: str, company: str, title: str, website: str,
                 handles: dict | None = None) -> str:
    check(ws)
    lead_in(ws, lead_id)
    return data.save_contact(lead_id, name, linkedin, company, title, website, handles)

def add_event(ws: Workspace, lead_id: int, event: str, note: str | None, happened_on: str | None) -> None:
    check(ws)
    lead_in(ws, lead_id)
    data.add_event(lead_id, event, note, happened_on)

def undo_event(ws: Workspace, event_id: int) -> None:
    check(ws)
    data.undo_event(event_id)                                 # only deletes events of this workspace's clients

def save_draft(ws: Workspace, lead_id: int, step: str, subject: str, body: str) -> None:
    check(ws)
    lead_in(ws, lead_id)
    data.save_draft(lead_id, step, subject, body)

def auto_email(ws: Workspace, lead_id: int, action: str, body) -> str:
    check(ws)
    lead_in(ws, lead_id)
    if action == "save":
        return data.save_auto_email(lead_id, body.subject, body.body, body.follow_up)
    if action == "approve":
        return data.approve_auto_email(lead_id, body.approved)
    return data.discard_auto_email(lead_id)
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
