#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: job_alerts/drafts.py
# Purpose: write a lead's whole email sequence in one go, from what enrichment found:
#            first email, follow-up 1 (+7 days), follow-up 2 (+5 days) and a later check-in (+25 days).
#          Uses the job post (title, location, what the role is about), the contact's name and title,
#          the company's recent news (research notes), and the client's offer, proof points and voice
#          (config: outreach). The team sends from their own mailbox; nothing here sends anything.
#          A draft edited by hand is never overwritten. Settings (config: outreach):
#            console_drafts: true       write drafts (default true)
#            email_language: {DE: German, AT: German, CH: German}   default English for every country
#--------------------------------------------------------------#

# Imports libraries
import re
from datetime import datetime, timezone
from pydantic import BaseModel
from job_alerts.core.llm import call_llm
from job_alerts.outreach import KIND_GUIDANCE, _settings
#--------------------------------------------------------------#

# Global variables
STEPS = ["first", "follow_up_1", "follow_up_2", "check_in"]
STEP_LABELS = {"first": "First email", "follow_up_1": "Follow-up 1", "follow_up_2": "Follow-up 2",
               "check_in": "Check-in"}
SENDABLE = ("verified",)               # only drafts for checked emails (send_to_risky: true adds catch-all and risky)
DESCRIPTION_CHARS = 900
#--------------------------------------------------------------#

class Sequence(BaseModel):
    subject: str
    first: str
    follow_up_1: str
    follow_up_2: str
    check_in_subject: str
    check_in: str

PROMPT = """Write a cold email sequence from {sender} to {recipient}{title} at {company} ({country}).
Language: {language}.

About the sender: {offer_line}
Proof points (use only these; never invent numbers, clients or results):
{proof_points}

Why now (the signal): {signal}
The job post: {posting}
{research}
How to open: {guidance}

Write it the way the sender writes. Example of an email of theirs that worked:
---
{voice_sample}
---

Rules for every email:
- Plain text. No links, no emojis, no signature and no opt-out line (both are added automatically).
- Never use: {avoid}.
- Greeting: "Hi {first_name}," (or "Hello {company} team," if there is no name).
- Concrete and specific to this company. Nothing that could be sent to anyone.

subject: 3 to 6 words, specific and plain, no "Re:".
first (under 130 words): the first sentence names the signal concretely (the role they're hiring for).
  One sentence on what the sender would do for them, fitted to the job post. If a recent company update
  above fits naturally, use it in one short clause; otherwise leave it out. Then 2 to 4 bullet points
  ("- ") picked from the proof points that fit best. End with one simple ask: a 15-minute call this week
  or next, or a one-line reply.
follow_up_1 (2 or 3 sentences, sent 7 days later in the same thread): one new, useful point not in the
  first email (another proof point, or the company update). No guilt ("just bumping this").
follow_up_2 (2 sentences, 5 days after that, same thread): make it easy: offer a smaller first step or
  ask who the right person is. Polite and short.
check_in_subject and check_in (under 80 words, a new email about 25 days later): a fresh, light reason
  to get in touch (their hiring, a company update, or the season's planning). No reference to being ignored.
"""
#--------------------------------------------------------------#

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _name(lead) -> str:
    name = (lead["contact_name"] or "").strip()
    if name and " " not in name and ("-" in name or name.islower()):   # a LinkedIn handle, e.g. "john-doe"
        name = " ".join(w.capitalize() for w in name.split("-") if w.isalpha())
    return name

def _links(lead) -> list[str]:
    return [l for l in re.split(r"[\s,;]+", lead["links"] or "") if l.startswith("http")]

def sendable(lead, settings: dict) -> bool:
    status = (lead["email_status"] or "").lower()
    return bool(lead["contact_email"]) and (status in SENDABLE or
                                           (settings.get("send_to_risky") and status.startswith(("catch", "risky"))))
#--------------------------------------------------------------#

# Everything enrichment knows about the lead, as prompt text
def context(conn, lead) -> dict:
    links = _links(lead)
    posting = None
    if links:
        posting = conn.execute(
            f"SELECT title, location, posted_at, reason, description FROM job_postings WHERE client_id = ? "
            f"AND url IN ({','.join('?' * len(links))}) ORDER BY posted_at DESC LIMIT 1",
            (lead["client_id"], *links)).fetchone()
    if posting:
        desc = re.sub(r"\s+", " ", posting["description"] or "")[:DESCRIPTION_CHARS]
        posting_text = (f"{posting['title']} in {posting['location'] or 'an unstated location'}, posted "
                        f"{(posting['posted_at'] or '')[:10]}. Start of the description: {desc}")
        # (the classifier's own reason is an internal note, so it never goes into an email)
    else:
        posting_text = lead["latest_signal"] or "-"
    notes = []
    try:
        notes = conn.execute(
            """SELECT p.published_at, p.title, n.snippet, n.event FROM research_notes n
               JOIN research_pages p ON p.id = n.page_id WHERE n.lead_id = ?
               ORDER BY n.points DESC LIMIT 3""", (lead["id"],)).fetchall()
    except Exception:                                  # migration 018 not run
        pass
    research = ""
    if notes:
        research = "Recent company updates (from their own website):\n" + "\n".join(
            f"- {n['published_at'][:10]}: {n['title']}. {n['snippet'] or ''}".strip() for n in notes)
    return {"posting": posting_text, "research": research}
#--------------------------------------------------------------#

def _footer(settings: dict, opt_out: bool) -> str:
    signature = (settings.get("signature") or "").strip()
    parts = [p for p in (signature, settings.get("opt_out_line") if opt_out else None) if p]
    return ("\n\n" + "\n\n".join(parts)) if parts else ""

# Write (or rewrite) the drafts for one lead. variant > 0 asks for a different version.
# Returns "drafted", or why not.
def draft_lead(conn, cfg, client_id: int, lead_id: int, variant: int = 0, any_email: bool = False) -> str:
    # any_email: you asked for it from the console, so an unverified email is fine too
    settings = _settings(cfg)
    if settings.get("console_drafts", True) is False:
        return "drafts are off (outreach.console_drafts)"
    lead = conn.execute("SELECT * FROM leads WHERE id = ? AND client_id = ?", (lead_id, client_id)).fetchone()
    if not lead:
        return "lead not found"
    if not (sendable(lead, settings) or (any_email and lead["contact_email"])):
        return f"no checked email yet ({lead['email_status'] or 'none'})"
    name = _name(lead)
    signal = lead["latest_signal"] or ""
    kind = "request" if signal.lower().startswith("asked for help") else "lead"
    languages = settings.get("email_language") or {}
    ctx = context(conn, lead)
    prompt = PROMPT.format(
        sender=settings.get("sender_name", cfg.display_name), recipient=name or f"the team at {lead['company_name']}",
        title=f", {lead['contact_title']}" if lead["contact_title"] else "", company=lead["company_name"],
        country=lead["country"] or "country unknown", language=languages.get((lead["country"] or "").upper(), "English"),
        offer_line=" ".join(settings.get("offer_line", cfg.offer).split()),
        proof_points="\n".join(f"- {p}" for p in settings.get("proof_points", [])),
        signal=signal, posting=ctx["posting"], research=ctx["research"],
        guidance=(settings.get("guidance") or {}).get(kind) or KIND_GUIDANCE[kind],
        voice_sample=(settings.get("voice_sample") or "").strip() or "(none yet)",
        first_name=name.split()[0] if name else "", avoid=", ".join(settings.get("avoid_phrases", [])) or "none")
    if variant:
        prompt += f"\n(Version {variant + 1}: write a clearly different version from earlier ones.)\n"
    seq = call_llm(f"console_draft_{kind}", prompt, Sequence, client_id, max_tokens=1400)

    rows = {"first": (seq.subject, seq.first.strip() + _footer(settings, True)),
            "follow_up_1": ("", seq.follow_up_1.strip() + _footer(settings, False)),
            "follow_up_2": ("", seq.follow_up_2.strip() + _footer(settings, False)),
            "check_in": (seq.check_in_subject, seq.check_in.strip() + _footer(settings, True))}
    for step, (subject, body) in rows.items():
        conn.execute(
            """INSERT INTO email_drafts (client_id, lead_id, step, to_email, subject, body, edited, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
               ON CONFLICT (lead_id, step) DO UPDATE SET to_email = excluded.to_email, subject = excluded.subject,
                 body = excluded.body, edited = 0, updated_at = excluded.updated_at
               WHERE email_drafts.edited = 0 OR ? = 1""",                 # "Write a new version" replaces edits too
            (client_id, lead_id, step, lead["contact_email"], subject, body, _now(), _now(), int(variant > 0)))
    conn.commit()
    return "drafted"
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
