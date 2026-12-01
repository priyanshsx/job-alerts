#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/request_leads.py
# Purpose: turn requests (posts where someone asks for help the client offers) into leads.
#          Reads the requests content-suggester found straight from its database (content schema):
#          the Google Sheet's Requests tab is gone (30 Nov 2026).
#          Each request becomes a priority 1 lead with the poster as its contact (also added to
#          People). Requests marked "not relevant" are skipped; none is imported twice.
#--------------------------------------------------------------#

# Imports libraries
import re
from datetime import datetime, timezone
from job_alerts.core.config import load_config
from job_alerts.core.db import get_conn, get_client_id
from job_alerts.core.names import normalize_name
from job_alerts.core.db import get_suggester_conn
#--------------------------------------------------------------#

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _add_source(sources: str | None, source: str) -> str:
    items = [s.strip() for s in (sources or "").split(",") if s.strip()]
    if source not in items:
        items.append(source)
    return ", ".join(items)
#--------------------------------------------------------------#

# The requests content-suggester found for this client, in the shape the old Requests tab had
REDDIT_USER = re.compile(r"\bu/([A-Za-z0-9_-]{3,20})\b")

def _poster_profile(platform: str, handle: str | None, kind: str | None, text: str | None) -> str:
    if platform == "linkedin" and handle:
        if kind == "person":
            return f"https://www.linkedin.com/in/{handle}"
        if kind == "company":
            return f"https://www.linkedin.com/company/{handle}"
        return ""                                    # can't tell person from company page
    if platform == "reddit":
        m = REDDIT_USER.search(text or "")
        return f"https://www.reddit.com/user/{m.group(1)}" if m else ""
    return ""

def read_requests(client: str) -> list[dict]:
    src = get_suggester_conn()
    if src is None:
        return []
    try:
        row = src.execute("SELECT id FROM clients WHERE name = ?", (client,)).fetchone()
        if not row:
            return []
        rows = src.execute(
            "SELECT i.id, i.platform, i.url, i.author_handle, i.text, i.first_seen_at, "
            "       COALESCE(i.author_name, i.author_handle, '') AS poster, c.requester_company, "
            "       c.request_summary, c.region, c.poster_kind, c.request_status "
            "FROM items i JOIN classifications c ON c.item_id = i.id "
            "WHERE i.client_id = ? AND c.is_request = 1 ORDER BY i.first_seen_at DESC", (row[0],)).fetchall()
    finally:
        src.close()
    return [{"Request ID": str(r["id"]), "Found on": (r["first_seen_at"] or "")[:10], "Platform": r["platform"],
             "Poster": r["poster"] or "", "Company": r["requester_company"] or "",
             "Poster profile": _poster_profile(r["platform"], r["author_handle"], r["poster_kind"], r["text"]),
             "What they need": r["request_summary"] or "", "Post link": r["url"] or "",
             "Region": r["region"] or "", "Status": r["request_status"] or ""} for r in rows]
#--------------------------------------------------------------#

# Add the poster to People (once), so outreach is tracked there too
def _save_poster(conn, client_id: int, req: dict, company: str) -> int | None:
    profile = req.get("Poster profile", "")
    if "linkedin.com/in/" not in profile:              # only real personal profiles become People rows
        return None
    conn.execute(
        """INSERT INTO people (client_id, full_name, company_name, linkedin_url, source, reason,
           priority, status, created_at)
           VALUES (?, ?, ?, ?, 'requester', ?, 1, 'sent', ?)
           ON CONFLICT (client_id, linkedin_url) DO NOTHING""",
        (client_id, req.get("Poster") or None, company or None, profile,
         f"Asked for help: {req.get('What they need', '')}", _now()))
    return conn.execute("SELECT id FROM people WHERE client_id = ? AND linkedin_url = ?",
                        (client_id, profile)).fetchone()["id"]
#--------------------------------------------------------------#

# Import new requests as leads
def import_requests(client: str) -> None:
    cfg = load_config(client)
    sheets_cfg = getattr(cfg, "sheets", None) or {}
    if sheets_cfg.get("requests_to_leads", True) is False:
        return                                         # e.g. Quartermaster: requests are reply suggestions only
    try:
        requests = read_requests(client)
    except Exception as e:                             # content-suggester's tables missing: never stop the run
        print(f"[{client}] requests: couldn't read content-suggester's requests ({e}), skipping")
        return

    conn = get_conn()
    client_id = get_client_id(conn, client)
    new = updated = skipped = 0
    for req in requests:
        request_id = int(req["Request ID"])
        if req.get("Status", "").lower() == "not relevant":
            skipped += 1
            continue
        if conn.execute("SELECT 1 FROM leads WHERE client_id = ? AND request_id = ?",
                        (client_id, request_id)).fetchone():
            continue                                   # already imported

        company = req.get("Company", "")
        poster = req.get("Poster", "")
        if poster.startswith("r/"):                    # Reddit: the "poster" is the subreddit, not a person
            community, poster = poster, ""
        else:
            community = ""
        key = normalize_name(company) or f"request {request_id}"
        if company:
            display_company = company
        elif community:
            display_company = f"Reddit request in {community}"
        else:
            display_company = f"{poster} (no company stated)" if poster else f"Request {request_id}"
        signal = f"Asked for help: {req.get('What they need', '')}".strip()
        person_id = _save_poster(conn, client_id, req, company)
        profile = req.get("Poster profile", "") or None
        lead = conn.execute("SELECT * FROM leads WHERE client_id = ? AND name_normalized = ?",
                            (client_id, key)).fetchone()
        #--------------------------------------------------------------#

        if lead is None:
            conn.execute(
                """INSERT INTO leads (client_id, company_name, name_normalized, country, sources,
                   latest_signal, latest_signal_at, priority, links, request_id, contact_person_id,
                   contact_name, contact_linkedin, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 'request', ?, ?, 1, ?, ?, ?, ?, ?, ?, ?)""",
                (client_id, display_company, key, req.get("Region") or None, signal,
                 req.get("Found on") or None, req.get("Post link") or None, request_id, person_id,
                 poster or None, profile, _now(), _now()))
            new += 1
        else:
            # Company already a lead (e.g. from job alerts): add the request as its newest signal,
            # keep any contact the team already has
            conn.execute(
                """UPDATE leads SET sources = ?, priority = 1, latest_signal = ?, latest_signal_at = ?,
                   links = ?, request_id = ?,
                   contact_person_id = ?, contact_name = ?, contact_linkedin = ?,
                   updated_at = ? WHERE id = ?""",
                (_add_source(lead["sources"], "request"), signal, req.get("Found on") or None,
                 req.get("Post link") or lead["links"], request_id,
                 *((lead["contact_person_id"], lead["contact_name"], lead["contact_linkedin"])
                   if (lead["contact_name"] or lead["contact_linkedin"])        # keep the team's contact
                   else (person_id, poster or None, profile)),
                 _now(), lead["id"]))
            updated += 1
        conn.commit()

    conn.close()
    print(f"[{client}] requests: {new} new leads, {updated} existing leads updated, "
          f"{skipped} marked not relevant")
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
