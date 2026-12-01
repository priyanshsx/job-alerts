#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: console/views/leads.py
# Purpose: every lead from every market, as a board (five stages) or a table, plus one lead's page.
#          Cards move by themselves:
#            Raw leads -> Enrichment   when "Run enrichment" (or the scheduled crawler) finds an email
#            -> Sent / Follow-up       when the team logs the first email and the follow-ups (with dates)
#            -> Replied                when a reply is logged
#          Follow-ups: 7 days after the first email, 5 days after follow-up 1, then a check-in every
#          25 days (config/console.yaml, follow_ups).
#--------------------------------------------------------------#

# Imports libraries
from datetime import date
import pandas as pd
import streamlit as st
import console_data as data
from views._ui import market_filter, in_market, email_tag
from views._emails import email_editor
from job_alerts.drafts import STEPS, STEP_LABELS
#--------------------------------------------------------------#

# Global variables
CARDS_PER_COLUMN = 25
#--------------------------------------------------------------#

def open_lead(lead_id: int) -> None:
    st.query_params["lead"] = str(lead_id)

def close_lead() -> None:
    st.query_params.pop("lead", None)

def nice(day: str | None) -> str:
    """'2026-11-26' -> '26 Nov 2026'."""
    try:
        return date.fromisoformat(day[:10]).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""

def next_step_tag(lead: dict) -> str:
    if not lead["next_label"]:
        return ""
    if lead["follow_up_due"]:
        return f"<span class='tag warn'>{lead['next_label']} due</span>"
    return f"<span class='tag grey'>{lead['next_label']} on {nice(lead['next_due'])}</span>"
#--------------------------------------------------------------#

def card(lead: dict) -> None:
    with st.container(border=True):
        st.markdown(f"**{lead['company_name']}**  \n"
                    f"<span class='small'>{lead['market']} · {lead['country'] or '?'} · "
                    f"{data.ago(lead['signal_iso'])}</span>", unsafe_allow_html=True)
        st.markdown(f"<span class='small'>{(lead['latest_signal'] or '').removeprefix('Hiring: ')[:90]}</span>",
                    unsafe_allow_html=True)
        if lead["contact_email"]:
            who = lead["contact_name"] or lead["contact_email"].split("@")[0]
            st.markdown(f"<span class='small'>{who}</span> {email_tag(lead['email_status'])}", unsafe_allow_html=True)
        elif lead["contact_name"]:
            st.markdown(f"<span class='small'>{lead['contact_name']}</span> <span class='tag grey'>ready to enrich</span>",
                        unsafe_allow_html=True)
        elif lead["stage"] == "Raw Lead":
            st.markdown("<span class='tag grey'>needs a contact</span>", unsafe_allow_html=True)
        if lead["stage"] in ("Sent", "Follow-up"):
            st.markdown(f"<span class='small'>{lead['emails_sent']} of 3 emails sent</span> {next_step_tag(lead)}",
                        unsafe_allow_html=True)
        st.button("Open", key=f"open_{lead['id']}", on_click=open_lead, args=(lead["id"],), width="stretch")

def column_order(stage: str, leads: list[dict]) -> list[dict]:
    if stage in ("Sent", "Follow-up"):                     # due first (oldest due on top), all-3-sent at the end
        return sorted(leads, key=lambda l: (l["order"], l["next_due"] or ""))
    return leads

def board(leads: list[dict]) -> None:
    cols = st.columns(len(data.STAGES))
    days = data.schedule()
    ready = [l["id"] for l in leads if l["stage"] == "Raw Lead" and l["contact_name"]]
    for col, stage in zip(cols, data.STAGES):
        in_stage = column_order(stage, [l for l in leads if l["stage"] == stage])
        with col:
            st.markdown(f"**{data.STAGE_COLUMNS.get(stage, stage)}** · {len(in_stage)}")
            st.caption(data.STAGE_RULES[stage].format(**days))
            if stage == "Raw Lead" and ready:
                if st.button(f"Enrich {len(ready)} with a contact", key="enrich_all", type="primary", width="stretch"):
                    run_enrichment(ready)
            limit = st.session_state.get(f"more_{stage}", CARDS_PER_COLUMN)
            for lead in in_stage[:limit]:
                card(lead)
            if len(in_stage) > limit:
                if st.button(f"Show {min(CARDS_PER_COLUMN, len(in_stage) - limit)} more", key=f"more_btn_{stage}"):
                    st.session_state[f"more_{stage}"] = limit + CARDS_PER_COLUMN
                    st.rerun()

def table(leads: list[dict]) -> None:
    df = pd.DataFrame([{
        "id": l["id"], "Company": l["company_name"], "Market": l["market"], "Country": l["country"],
        "Stage": l["stage"], "Signal": (l["latest_signal"] or "").removeprefix("Hiring: "),
        "Signal date": l["signal_iso"][:10], "Priority": l["priority"],
        "Contact": l["contact_name"], "Email": l["contact_email"], "Email status": l["email_status"],
        "First email": l["first_email_on"], "Emails sent": l["emails_sent"] or None,
        "Next": f"{l['next_label']} {'due' if l['follow_up_due'] else 'on'} {l['next_due']}" if l["next_label"] else None,
        "Domain": l["domain"], "Notes": l["notes"],
    } for l in leads])
    if df.empty:
        st.info("No leads match.")
        return
    event = st.dataframe(df.drop(columns=["id"]), hide_index=True, width="stretch", height=620,
                         on_select="rerun", selection_mode="single-row")
    rows = event.selection.rows if event else []
    if rows:
        open_lead(int(df.iloc[rows[0]]["id"]))
        st.rerun()
#--------------------------------------------------------------#

def run_enrichment(lead_ids: list[int]) -> None:
    bar = st.progress(0.0, text="Starting enrichment…")
    def progress(n, total, company):
        bar.progress((n - 1) / total, text=f"{n} of {total}: {company} (reading the website, checking emails)")
    lines = data.enrich_now(lead_ids, progress)
    bar.progress(1.0, text="Done")
    st.session_state["enrich_result"] = lines
    st.rerun()

def show_enrich_result() -> None:
    lines = st.session_state.pop("enrich_result", None)
    if lines:
        with st.container(border=True):
            st.markdown("**Enrichment finished**")
            for line in lines:
                st.caption(line)
#--------------------------------------------------------------#

def contact_box(lead: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Contact")
        st.caption("Paste the person from LinkedIn, check the company name, then run enrichment to find their email.")
        with st.form(f"contact_{lead['id']}", border=False):
            name = st.text_input("Name", value=lead["contact_name"] or "")
            linkedin = st.text_input("LinkedIn profile", value=lead["contact_linkedin"] or "",
                                     placeholder="https://www.linkedin.com/in/…")
            company = st.text_input("Company name", value=lead["company_name"] or "",
                                    help="Filled in by the engine. Correct it if it's wrong.")
            c1, c2 = st.columns(2)
            title = c1.text_input("Title (optional)", value=lead["contact_title"] or "")
            domain = c2.text_input("Website (optional)", value=lead["domain"] or "",
                                   help="Only if the engine has the wrong website. Yours always wins.")
            if st.form_submit_button("Save contact", width="stretch"):
                result = data.save_contact(lead["id"], name, linkedin, company, title, domain)
                st.toast(f"Contact {result}")
                st.rerun()
        label = "Run enrichment again" if lead["contact_email"] else "Run enrichment"
        if st.button(label, key=f"enrich_{lead['id']}", type="primary", width="stretch",
                     help="Finds the website and the email, checks it, then reads recent company news. About a minute."):
            run_enrichment([lead["id"]])

def emails_box(lead: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Email Draft")
        found = data.drafts(lead["id"])
        if not lead["contact_email"]:
            st.caption("Written automatically once enrichment finds an email.")
            return
        nxt = data.next_step(lead)
        order = ([nxt] if nxt else []) + [s for s in STEPS if s != nxt]
        tabs = st.tabs([STEP_LABELS[s] + (" (next)" if s == nxt else "") for s in order])
        for tab, step in zip(tabs, order):
            with tab:
                email_editor(lead, step, found.get(step), key=f"l_{step}_{lead['id']}", show_sent=step == nxt)
        if found and st.button("Write a new version", key=f"redraft_{lead['id']}",
                               help="Rewrites all four emails, including ones you edited."):
            with st.spinner("Writing…"):
                data.write_drafts([lead["id"]], new_version=True)
            st.rerun()

def status_box(lead: dict) -> None:
    lead_id = lead["id"]
    with st.container(border=True):
        st.markdown("#### Status")
        if lead["first_email_on"]:
            done = [f"First email {nice(lead['first_email_on'])}"] + \
                   [f"Follow-up {i} {nice(d)}" if i <= 2 else f"Check-in {nice(d)}"
                    for i, d in enumerate(lead["follow_ups_on"], start=1)]
            st.markdown(" · ".join(done) + (f"  \n{next_step_tag(lead)}" if lead["next_label"] else ""),
                        unsafe_allow_html=True)
        else:
            st.caption("You send from Outlook, so log each email here with the day it went out. The card moves by itself.")
        c1, c2 = st.columns([2, 3])
        when = c1.date_input("Date", value=date.today(), max_value=date.today(), key=f"when_{lead_id}",
                             format="DD/MM/YYYY")
        note = c2.text_input("Note (optional)", key=f"note_{lead_id}", placeholder="e.g. what they replied")
        if not lead["first_email_on"]:
            send_event, send_label = "sent", "First email sent"
        else:
            send_event, send_label = "follow_up", (lead["next_label"] or "Follow-up") + " sent"
        b = st.columns(3)
        if b[0].button(send_label, key=f"ev_send_{lead_id}", type="primary", width="stretch",
                       disabled=lead["stage"] in ("Replied", "Not a fit")):
            data.add_event(lead_id, send_event, note, when)
            st.rerun()
        if b[1].button("Log a reply", key=f"ev_reply_{lead_id}", width="stretch"):
            data.add_event(lead_id, "replied", note, when)
            st.rerun()
        fit_event = "reopened" if lead["stage"] == "Not a fit" else "not_fit"
        if b[2].button("Reopen" if fit_event == "reopened" else "Not a fit", key=f"ev_fit_{lead_id}", width="stretch"):
            data.add_event(lead_id, fit_event, note, when)
            st.rerun()

def timeline_box(lead: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Timeline")
        items = [(lead["created_at"], "Lead created", None)]
        o = lead["outreach"]
        for key, label in (("sent_at", "First email sent (before the console)"),
                           ("follow_up_sent_at", "Follow-up sent (before the console)"), ("replied_at", "Reply received")):
            if o.get(key):
                items.append((o[key], label, None))
        for e in lead["events"]:
            when = e.get("happened_on") or e["created_at"]
            if e["event"] == "enriched":                       # older runs stored the raw log line
                text = e["note"] if (e["note"] or "").startswith("Enrichment") else "Enrichment run"
            else:
                text = data.EVENTS.get(e["event"], e["event"]) + (f": {e['note']}" if e["note"] else "")
            items.append((when, text, e["id"] if e["event"] != "enriched" else None))
        rows = sorted((i for i in items if i[0]), key=lambda i: str(i[0]), reverse=True)
        st.markdown("".join(f"<div class='tl'><span class='small'>{nice(str(at))}</span>&nbsp;·&nbsp;{text}</div>"
                            for at, text, _ in rows), unsafe_allow_html=True)
        last = next((i for i in rows if i[2]), None)          # the newest thing the team logged
        if last and st.button(f"Undo: {last[1][:60]}", key=f"undo_{last[2]}", type="tertiary"):
            data.undo_event(last[2])
            st.rerun()
#--------------------------------------------------------------#

METHOD_LABELS = {"found on site": "Website", "company format": "Company format",
                 "common format": "Format guess", "manual": "Added by you", "website": "Website",
                 "linkedin": "From LinkedIn"}

def chip(text: str, color: str = "grey", href: str | None = None, hint: str | None = None) -> str:
    tip = f" title='{hint or text}'"
    if href:
        return f"<a class='chip {color}' href='{href}' target='_blank'{tip}>{text} ↗</a>"
    return f"<span class='chip {color}'{tip}>{text}</span>"

def short_ago(text) -> str:
    """'10 days ago' -> '10d ago'."""
    a = data.ago(text)
    for long, short in ((" days", "d"), (" day", "d"), (" hours", "h"), (" hour", "h"), (" minutes", "m"), (" minute", "m")):
        a = a.replace(long, short)
    return a

def status_chip(status: str | None) -> str:
    s = (status or "").lower()
    if s == "verified":
        return chip("Verified", "green")
    if s.startswith("catch"):
        return chip("Catch-all", "amber", hint="Not verified: this company's mail server accepts every address")
    if s.startswith("risky"):
        return chip("Risky", "amber", hint="Not verified: the email check couldn't confirm it")
    return chip(status or "Not checked", "pink")

def chip_grid(chips: list[str], cols: int = 2) -> str:
    """Chips in an even grid, each the same width."""
    if not chips:
        return ""
    return f"<div class='chipgrid' style='grid-template-columns:repeat({cols},minmax(0,1fr))'>" + "".join(chips) + "</div>"

def person_block(name, title, email, status, method, linkedin=None, source=None) -> str:
    html = "<div class='person'><div class='who'><b>" + (name or "Contact") + "</b>" + \
           (chip(title, "violet") if title else "") + "</div>"
    if email:
        html += f"<div class='mono'>{email}</div>"
    chips = []
    if email:
        chips.append(status_chip(status))
        if method:
            chips.append(chip(METHOD_LABELS.get(method, method.capitalize()), "cyan",
                              source if (source or "").startswith("http") else None))
    if linkedin:
        chips.append(chip("LinkedIn", "teal", linkedin))
    return html + chip_grid(chips, 3) + "</div>"

def enrichment_box(lead: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Enrichment")
        html = ""
        if lead["contact_name"] or lead["contact_email"]:
            html += person_block(lead["contact_name"], lead["contact_title"], lead["contact_email"], lead["email_status"],
                                 lead["email_method"] or lead["contact_source"], lead["contact_linkedin"], lead["email_source"])
        else:
            html += chip_grid([chip("No contact yet", "pink")], 3)
        if not lead["contact_email"] and lead["email_status"]:
            html += f"<div class='small' style='margin-top:6px'>Last try: {lead['email_status']}</div>"
        if lead["extra_email"]:
            html += "<hr class='thin'>" + person_block(lead["extra_name"], lead["extra_title"], lead["extra_email"],
                                                      lead["extra_email_status"], "website")
        if lead["domain"]:
            crawl = lead["crawl"]
            chips = [chip(lead["domain"], "grey", f"https://{lead['domain']}")]
            if lead["domain_status"] == "uncertain":
                chips.append(chip("Website uncertain", "amber"))
            if crawl:
                chips.append(chip(f"{crawl['pages'] or 0} pages · {short_ago(crawl['crawled_at'])}", "grey",
                                  hint=f"{crawl['pages'] or 0} pages of their website read {data.ago(crawl['crawled_at'])}"))
            chips += [chip(e["email"], "grey") for e in [e for e in lead["site_emails"] if e["is_generic"]][:3]]
            html += "<hr class='thin'>" + chip_grid(chips)
            named = [p for p in (crawl or {}).get("people", []) if isinstance(p, dict) and p.get("name")]
            if named:
                html += "<div class='small' style='margin:8px 0 4px'>Named on their website</div>" + chip_grid(
                    [chip(p["name"], "violet", hint=(p.get("role") or p["name"])) for p in named[:8]])
        st.markdown(html, unsafe_allow_html=True)

def research_box(lead: dict) -> None:
    with st.container(border=True):
        st.markdown("#### Research notes")
        run = lead["research_run"]
        if not run:
            st.caption("Filled in when enrichment finds an email: the engine reads the company's own news, press "
                       "and blog pages from the last 3 months and keeps the updates that matter (new plant, "
                       "acquisition, SAP project, new IT head…).")
        else:
            st.caption(f"Website read {data.ago(run['ran_at'])}: {run['pages_read']} recent pages, "
                       f"{run['status']}. Next check {nice(run['next_at'])}.")
        for n in lead["research"]:
            st.markdown(f"<span class='small'>{nice(n['published_at'])}</span> <span class='tag'>{n['label']}</span>",
                        unsafe_allow_html=True)
            st.markdown(f"[{n['title'] or n['url'][:70]}]({n['url']})")
            if n["snippet"] and n["snippet"] != n["title"]:
                st.caption(n["snippet"])
#--------------------------------------------------------------#

def detail(lead_id: int) -> None:
    lead = data.lead_detail(lead_id)
    st.button("← All leads", on_click=close_lead)
    if not lead:
        st.warning("This lead isn't in the console.")
        return
    show_enrich_result()
    st.title(lead["company_name"])
    st.markdown(f"<span class='tag'>{lead['stage']}</span> <span class='tag grey'>{lead['market']} · "
                f"{lead['country'] or '?'}</span> <span class='tag grey'>priority {lead['priority'] or '?'}</span>",
                unsafe_allow_html=True)
    left, right = st.columns([3, 2])
    with left:
        with st.container(border=True):
            st.markdown("#### Why now")
            st.write(lead["latest_signal"] or "")
            for p in lead["postings"]:
                st.markdown(f"**[{p['title']}]({p['url']})** · {p['location'] or ''} · {nice(p['posted_at'])}")
                if p["reason"]:
                    st.caption(p["reason"])
            if not lead["postings"]:
                for link in data._split_links(lead["links"]):
                    st.markdown(f"[{link[:80]}]({link})")
        emails_box(lead)
        status_box(lead)
        timeline_box(lead)
    with right:
        contact_box(lead)
        enrichment_box(lead)
        research_box(lead)
#--------------------------------------------------------------#

# Page
lead_param = st.query_params.get("lead")
if lead_param and lead_param.isdigit():
    detail(int(lead_param))
    st.stop()

st.title("Leads")
st.caption("Every company hiring for the roles we watch, in every market.")
show_enrich_result()
market = market_filter("leads_market")
c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
search = c1.text_input("Search", placeholder="Company, role or email", label_visibility="collapsed")
view = c2.segmented_control("View", ["Board", "Table"], default="Board", label_visibility="collapsed") or "Board"
options = ["All stages"] + data.STAGES + ["Not a fit"]
stage_filter = c3.selectbox("Stage", options, label_visibility="collapsed",
                            index=options.index(st.session_state.pop("stage_filter", "All stages")))

leads = [l for l in data.leads() if in_market(l, market)]
if search:
    s = search.lower()
    leads = [l for l in leads if s in " ".join(str(l[k] or "") for k in
             ("company_name", "latest_signal", "contact_email", "contact_name", "domain")).lower()]
if stage_filter != "All stages":
    leads = column_order(stage_filter, [l for l in leads if l["stage"] == stage_filter])
else:
    leads = [l for l in leads if l["stage"] != "Not a fit"]
c4.caption(f"{len(leads)} leads")

if view == "Table" or stage_filter != "All stages":
    table(leads)
else:
    board(leads)
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
