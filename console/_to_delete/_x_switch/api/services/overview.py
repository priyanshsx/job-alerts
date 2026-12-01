#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/services/overview.py
# Purpose: the Dashboard, People, Engage and Costs pages.
#--------------------------------------------------------------#

# Imports libraries
from datetime import datetime, timezone
from api.deps import Workspace
from api.services.core import check, data
#--------------------------------------------------------------#

def dashboard(ws: Workspace, market: str | None = None) -> dict:
    check(ws)
    leads = [l for l in data.leads() if not market or market == "All markets" or l["market"] == market]
    posts = data.engage_posts()
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    plans = data.today_plan()
    return {
        "markets": data.markets(),
        "last_run": data.last_runs(),
        "pending": {
            "ready_to_email": sum(l["stage"] == "Enriched Lead" for l in leads),
            "follow_ups_due": sum(bool(l["follow_up_due"]) for l in leads),
            "replies": sum(l["stage"] == "Replied" for l in leads),
            "need_contact": sum(l["stage"] == "Raw Lead" and not l["contact_name"] for l in leads),
            "need_website": sum(l["stage"] == "Raw Lead" and not l["domain"] for l in leads),
            "leads_total": len(leads),
            "posts_to_engage": sum(not p["action"] for p in posts),
        },
        "sent_today": [{"campaign": p["label"], "sent": len(p["sent_today"]), "target": p["target"]} for p in plans],
        "by_stage": [{"stage": s, "label": data.STAGE_COLUMNS.get(s, s), "leads": sum(l["stage"] == s for l in leads)}
                     for s in data.STAGES],
        "this_month": {
            "new_leads": sum((l["created_at"] or "").startswith(month) for l in leads),
            "emails_found": sum(bool(l["contact_email"]) and (l["enriched_at"] or l["contact_checked_at"] or "").startswith(month)
                                for l in leads),
            "emails_sent": sum((l["sent_at"] or "").startswith(month) for l in leads),
            "spent_inr": round(sum(e["inr"] for e in data.cost_events() if (e["at"] or "").startswith(month))),
        },
    }

def people(ws: Workspace) -> list[dict]:
    check(ws)
    return data.people()

PERSON_STATUSES = ("to connect", "requested", "connected", "conversation", "skip")

def update_person(ws: Workspace, person_id: int, status: str | None, note: str | None) -> bool:
    """Connection status and note for one person (the People tab of the old Sheet did this)."""
    check(ws)
    from datetime import date
    conn = data._conn()
    try:
        row = conn.execute(f"SELECT id FROM people WHERE id = ? AND client_id IN {data._in(ws.client_ids)}",
                           (person_id,)).fetchone()
        if not row:
            return False
        fields = {"last_updated": date.today().isoformat()}
        if status is not None:
            fields["connection_status"] = status
        if note is not None:
            fields["note"] = note.strip() or None
        conn.execute(f"UPDATE people SET {', '.join(f'{k} = ?' for k in fields)} WHERE id = ?",
                     (*fields.values(), person_id))
        conn.commit()
        return True
    finally:
        conn.close()

def engage(ws: Workspace) -> list[dict]:
    check(ws)
    return data.engage_posts()

def mark_post(ws: Workspace, item_id: int, action: str | None) -> None:
    check(ws)
    data.mark_post(item_id, action)

def costs(ws: Workspace) -> dict:
    check(ws)
    events = data.cost_events()
    leads = data.leads()
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    by_month, by_what = {}, {}
    for e in events:
        if e["at"]:
            by_month.setdefault(e["at"][:7], {}).setdefault(e["what"], 0)
            by_month[e["at"][:7]][e["what"]] += e["inr"]
        by_what[e["what"]] = by_what.get(e["what"], 0) + e["inr"]
    return {
        "total_inr": round(sum(e["inr"] for e in events)),
        "this_month_inr": round(sum(e["inr"] for e in events if (e["at"] or "").startswith(month))),
        "since": min((e["at"] for e in events if e["at"]), default=None),
        "per_lead": data.cost_per_lead(leads, events),
        "leads": len(leads),
        "by_month": [{"month": m, **{k: round(v) for k, v in parts.items()}} for m, parts in sorted(by_month.items())],
        "by_what": [{"what": k, "inr": round(v)} for k, v in sorted(by_what.items(), key=lambda kv: -kv[1])],
        "credits": data.credits_left(),
    }
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
