#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/website_emails.py
# Purpose: the light enrichment, for clients whose leads come from a list (enrich.mode: website_emails).
#          No domain search, no people search, no paid finders. For each lead that has a website:
#            1. read the website: home, contact, legal, privacy/terms, partner and docs pages
#               (pages and words: website_emails in the client's config)
#            2. keep every email on it, with the page it was on (site_emails), plus the project's own
#               Telegram / Discord / X links (site_crawls.socials)
#            3. pick the best one for the lead: an address that looks like the contact's own first,
#               else the team inbox highest in email_order (partnerships@ before hello@ before info@)
#            4. check that one with MillionVerifier while the client's check_budget lasts
#          Only addresses the project published itself are used, each with its source page (GDPR).
# Run:     python3 -m job_alerts site-emails --client r3ply        (every lead with a website, not done yet)
#          or the Enrich button in the app
#--------------------------------------------------------------#

# Imports libraries
import re
from datetime import datetime, timezone
from urllib.parse import urlparse
from job_alerts.core.db import get_client_id, get_conn
from job_alerts.crawler import finder, site, web
from job_alerts.crawler.finder import OutOfCredits
#--------------------------------------------------------------#

# Global variables
DONE = "9999-12-31"
MAX_CHECKS = 2                             # email checks per lead at most
DEFAULT_ORDER = ["partnerships", "partners", "partner", "bd", "business", "biz", "marketing", "growth",
                 "collab", "collabs", "hello", "contact", "team", "info", "gm", "press", "media"]
DEFAULT_SKIP = ["privacy", "legal", "dpo", "support", "help", "security", "careers", "jobs", "hr", "noreply",
                "no-reply", "abuse", "compliance", "bugs", "bounty", "unsubscribe", "billing", "invoice"]
NOT_REAL = ("example.com", "domain.com", "email.com", "yourdomain", "sentry.io", "wixpress.com", "sentry-next",
            "cloudflare.com", "godaddy.com", "w3.org", "schema.org")
#--------------------------------------------------------------#

def _now() -> datetime:
    return datetime.now(timezone.utc)

def settings(cfg) -> dict:
    s = dict(getattr(cfg, "website_emails", None) or {})
    s.setdefault("email_order", DEFAULT_ORDER)
    s.setdefault("skip_emails", DEFAULT_SKIP)
    s.setdefault("check_budget", 0)
    s.setdefault("socials", True)
    return s

def is_on(cfg) -> bool:
    return (getattr(cfg, "enrich", None) or {}).get("mode") == "website_emails"
#--------------------------------------------------------------#

# Checks left for this client: its check_budget minus every check it has used (not monthly)
def make_verifier(conn, cfg, client_id: int) -> finder.Verifier:
    used = conn.execute("SELECT COALESCE(SUM(credits), 0) FROM email_lookups WHERE client_id = ?",
                        (client_id,)).fetchone()[0]
    return finder.Verifier(conn, client_id, int(settings(cfg)["check_budget"]) - int(used))

def _handle(text: str | None) -> str:
    """'@0xMGB' or 'https://x.com/0xMGB' -> '0xmgb'"""
    t = (text or "").strip().lower().rstrip("/")
    t = t.rsplit("/", 1)[-1] if "/" in t else t
    return t.lstrip("@")

# Usable emails, best first: (email, why)
def ranked(emails: list[dict], site_domain: str, lead, s: dict) -> list[tuple[dict, str]]:
    order, skip = [o.lower() for o in s["email_order"]], [k.lower() for k in s["skip_emails"]]
    names = {n for n in (_handle(lead["contact_x"]), _handle(lead["contact_name"]),
                         *(lead["contact_name"] or "").lower().split()) if len(n) >= 3}
    out = []
    for e in emails:
        email = e["email"].lower()
        local, dom = email.split("@", 1)
        if any(bad in dom for bad in NOT_REAL) or any(local.startswith(k) for k in skip):
            continue
        own_site = web.registrable(dom) == site_domain
        if not e["is_generic"] and any(n in local or local in n for n in names):
            out.append(((0, 0), e, "looks like the contact's own address"))
            continue
        rank = next((i for i, o in enumerate(order) if local == o or local.startswith(o)), len(order))
        why = "team inbox" if rank < len(order) else "address on the website"
        out.append(((1 if own_site else 2, rank), e, why))
    out.sort(key=lambda x: x[0])
    return [(e, why) for _, e, why in out]
#--------------------------------------------------------------#

def _save(conn, lead_id: int, fields: dict) -> None:
    fields = {**fields, "enriched_at": _now().isoformat(), "updated_at": _now().isoformat()}
    conn.execute(f"UPDATE leads SET {', '.join(f'{k} = ?' for k in fields)} WHERE id = ?", (*fields.values(), lead_id))
    conn.commit()

def _path(url: str | None) -> str:
    p = urlparse(url or "")
    return (p.netloc + p.path).rstrip("/") or "the website"

# One lead. Returns the plain line the app shows (and logs on the lead's timeline).
def enrich_lead(conn, cfg, client_id: int, lead_id: int, verifier: finder.Verifier | None = None,
                fresh: bool = False) -> str:
    s = settings(cfg)
    lead = conn.execute("SELECT * FROM leads WHERE id = ? AND client_id = ?", (lead_id, client_id)).fetchone()
    if not lead:
        return "lead not found"
    domain = (lead["domain"] or "").strip().lower()
    if not domain:
        return "No website yet. Add it on the lead, then run Enrich again."
    info = site.crawl(conn, domain, [], extra=s, fresh=fresh)
    attempts = (lead["enrich_attempts"] or 0) + 1
    if info["status"] != "ok":                   # an email found earlier keeps its status
        fields = {"enrich_attempts": attempts, "enrich_next_at": None}
        if not (lead["contact_email"] or lead["extra_email"]):
            fields["email_status"] = f"website {info['status']}"
        _save(conn, lead_id, fields)
        why = "blocks readers like ours" if info["status"] == "blocked" else "didn't load"
        return f"The website {why} ({domain}). Check the address, or look for an email by hand."

    site_domain = web.registrable(urlparse(info.get("home_url") or f"https://{domain}").netloc) or domain
    picks = ranked(info["emails"], site_domain, lead, s)
    socials = info.get("socials") or {}
    found_links = [k.capitalize() if k != "x" else "X" for k in ("telegram", "discord", "x") if socials.get(k)]
    joined = ", ".join(found_links[:-1]) + " and " + found_links[-1] if len(found_links) > 1 else "".join(found_links)
    links_line = f" {joined} link{'s' if len(found_links) > 1 else ''} found." if found_links else ""
    if not picks:
        _save(conn, lead_id, {"email_status": "no email on website", "enrich_attempts": attempts,
                              "enrich_next_at": DONE})
        pages = info.get("pages") or 0
        return f"Website read ({pages} page{'s' if pages != 1 else ''}): no email on it.{links_line}"
    #--------------------------------------------------------------#

    verifier = verifier or make_verifier(conn, cfg, client_id)
    for best, why in picks[:MAX_CHECKS]:         # an invalid address: try the next one (2 checks at most)
        try:
            status = verifier.check(best["email"], None)
            status = {"catch_all": "catch-all"}.get(status, status)
        except OutOfCredits:
            status = "unchecked (check budget used up)"
        except Exception as e:                   # MillionVerifier down: keep the email, check later
            status = f"unchecked ({type(e).__name__})"
        if status != "invalid":
            break
    if status == "invalid":
        best, why = picks[0]
    own = why == "looks like the contact's own address"
    fields = {"enrich_attempts": attempts, "enrich_next_at": DONE, "email_source": "website",
              "email_method": "website", "contact_checked_at": _now().isoformat()}
    if own:
        fields.update(contact_email=best["email"], email_status=status)
    else:
        fields.update(extra_name="Team inbox", extra_title=why, extra_email=best["email"],
                      extra_email_status=status, email_status=lead["email_status"] if lead["contact_email"] else status)
    _save(conn, lead_id, fields)
    more = len(picks) - 1
    line = f"Website read: {best['email']} ({why}, from {_path(best['source_url'])}, {status})."
    if more:
        line += f" {more} more on the lead page."
    return line + links_line
#--------------------------------------------------------------#

# The command: every lead of the client with a website that hasn't been read yet
def run(client: str, limit: int | None = None, again: bool = False) -> None:
    from job_alerts.core import usage
    from job_alerts.core.config import load_config
    cfg = load_config(client)
    conn = get_conn()
    client_id = get_client_id(conn, client)
    usage.set_context(client, "enrich")
    rows = conn.execute("SELECT id, company_name FROM leads WHERE client_id = ? AND COALESCE(domain, '') != '' "
                        + ("" if again else f"AND COALESCE(enrich_next_at, '') != '{DONE}' ")
                        + "AND COALESCE(status, '') != 'not a fit' ORDER BY priority, id", (client_id,)).fetchall()
    rows = rows[:limit] if limit else rows
    verifier = make_verifier(conn, cfg, client_id)
    print(f"[{client}] {len(rows)} leads with a website to read ({max(verifier.left, 0)} email checks left)")
    for r in rows:
        try:
            line = enrich_lead(conn, cfg, client_id, r["id"], verifier)
        except Exception as e:                   # one bad site never stops the run
            conn.rollback()
            line = f"error: {type(e).__name__}: {str(e)[:150]}"
        conn.execute("INSERT INTO lead_events (client_id, lead_id, event, note, created_at) "
                     "VALUES (?, ?, 'enriched', ?, ?)", (client_id, r["id"], line, _now().isoformat()))
        conn.commit()
        print(f"  {r['company_name']}: {line}")
    conn.close()
#--------------------------------------------------------------#

# Same address for leads of the same project: a website typed on one lead goes to its teammates too
def share_domain(conn, client_id: int, lead_id: int, domain: str) -> int:
    lead = conn.execute("SELECT company_name, company_x FROM leads WHERE id = ?", (lead_id,)).fetchone()
    if not lead or not (lead["company_x"] or lead["company_name"]):
        return 0
    rows = conn.execute("SELECT id FROM leads WHERE client_id = ? AND id != ? AND COALESCE(domain, '') = '' AND "
                        "(LOWER(company_x) = LOWER(?) OR LOWER(company_name) = LOWER(?))",
                        (client_id, lead_id, lead["company_x"] or "", lead["company_name"] or "")).fetchall()
    for r in rows:
        conn.execute("UPDATE leads SET domain = ?, domain_status = 'manual', domain_source = 'manual', "
                     "enrich_next_at = NULL WHERE id = ?", (domain, r["id"]))
    return len(rows)
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
