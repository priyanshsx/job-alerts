#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: console/views/today.py
# Purpose: today's emails, for each side: the first emails up to the daily target (best leads first),
#          then follow-ups and check-ins that are due. Every email is already written from the lead's
#          enrichment details: check it, send it from your mailbox, press "Mark as sent".
#--------------------------------------------------------------#

# Imports libraries
import streamlit as st
import console_data as data
from job_alerts.drafts import STEP_LABELS
from views._emails import email_editor
from views._ui import go
#--------------------------------------------------------------#

def lead_header(lead: dict, extra: str = "") -> str:
    who = lead["contact_name"] or lead["contact_email"]
    title = f", {lead['contact_title']}" if lead["contact_title"] else ""
    return f"**{lead['company_name']}** · {who}{title} · {lead['market']} {extra}"

def plan_section(plan: dict) -> None:
    sent = len(plan["sent_today"])
    st.subheader(f"{plan['label']}: {sent} of {plan['target']} first emails sent today")
    st.progress(min(1.0, sent / plan["target"]) if plan["target"] else 1.0)
    missing = plan["target"] - sent - len(plan["queue"])
    if missing > 0:
        st.warning(
            f"Only {len(plan['queue'])} more leads are ready today, {missing} short of the target. "
            f"{len(plan['named_waiting'])} have a contact and are waiting for enrichment, "
            f"{len(plan['need_contact'])} still need a contact"
            + (f", {len(plan['unchecked'])} have an unchecked email" if plan["unchecked"] else "") + ".")
        c1, c2 = st.columns(2)
        if plan["named_waiting"] and c1.button(f"Enrich the {len(plan['named_waiting'])} with a contact",
                                               key=f"enrich_{plan['client']}", width="stretch"):
            bar = st.progress(0.0, text="Starting…")
            lines = data.enrich_now([l["id"] for l in plan["named_waiting"]],
                                    lambda n, t, c: bar.progress((n - 1) / t, text=f"{n} of {t}: {c}"))
            st.session_state["enrich_result"] = lines
            st.rerun()
        if plan["need_contact"] and c2.button("Add contacts", key=f"contacts_{plan['client']}", width="stretch"):
            go("leads", stage_filter="Raw leads")

    no_draft = [l["id"] for l in plan["queue"] if not data.drafts(l["id"])]
    if no_draft and st.button(f"Write the {len(no_draft)} missing emails", key=f"write_all_{plan['client']}",
                              type="primary"):
        bar = st.progress(0.0, text="Writing…")
        data.write_drafts(no_draft, progress=lambda n, t, c: bar.progress((n - 1) / t, text=f"{n} of {t}: {c}"))
        st.rerun()

    for i, lead in enumerate(plan["queue"], start=1):
        with st.expander(f"{sent + i}. {lead['company_name']} · {lead['contact_name'] or lead['contact_email']}"):
            st.markdown(lead_header(lead) + f"  \n<span class='small'>{(lead['latest_signal'] or '')[:120]}</span>",
                        unsafe_allow_html=True)
            email_editor(lead, "first", data.drafts(lead["id"]).get("first"), key=f"t_first_{lead['id']}")
            if st.button("Open lead", key=f"open_{lead['id']}"):
                go("leads", query={"lead": str(lead["id"])})

    due = plan["follow_ups_due"]
    st.markdown(f"#### Follow-ups due ({len(due)})" + (f" · {len(plan['follow_ups_sent_today'])} sent today"
                                                       if plan["follow_ups_sent_today"] else ""))
    if not due:
        st.caption("None due today.")
    for lead in due:
        step = data.next_step(lead)
        with st.expander(f"{STEP_LABELS.get(step, step)} · {lead['company_name']} · due {lead['next_due']}"):
            st.markdown(lead_header(lead, f"· {lead['emails_sent']} of 3 emails sent"))
            email_editor(lead, step, data.drafts(lead["id"]).get(step), key=f"t_{step}_{lead['id']}")
    if plan["sent_today"]:
        with st.expander(f"Sent today ({len(plan['sent_today'])})"):
            for lead in plan["sent_today"]:
                st.markdown(lead_header(lead))
#--------------------------------------------------------------#

# Page
st.title("Today")
st.caption("Each email is written from the job post, the contact and the company's recent news. "
           "Check it, send it from your mailbox, then press Mark as sent.")
result = st.session_state.pop("enrich_result", None)
if result:
    with st.container(border=True):
        st.markdown("**Enrichment finished**")
        for line in result:
            st.caption(line)
plans = data.today_plan()
tabs = st.tabs([f"{p['label']} ({len(p['sent_today'])}/{p['target']})" for p in plans])
for tab, plan in zip(tabs, plans):
    with tab:
        plan_section(plan)
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
