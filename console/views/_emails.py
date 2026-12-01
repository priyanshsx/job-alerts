#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: console/views/_emails.py
# Purpose: one email, ready to send: subject and text you can edit, copy, or open in your mail app,
#          plus "Mark as sent". Used on the Today page and on each lead's page.
#--------------------------------------------------------------#

# Imports libraries
from datetime import date
import streamlit as st
import console_data as data
from job_alerts.drafts import STEP_LABELS
#--------------------------------------------------------------#

def email_editor(lead: dict, step: str, draft: dict | None, key: str, show_sent: bool = True) -> None:
    lead_id = lead["id"]
    if not draft:
        st.caption("No draft yet.")
        if st.button("Write draft", key=f"write_{key}", width="stretch"):
            with st.spinner("Writing from the job post, the contact and the company's news…"):
                lines = data.write_drafts([lead_id])
            st.toast(lines[0] if lines else "Nothing to write")
            st.rerun()
        return
    to = lead["contact_email"] or draft["to_email"] or ""
    thread = step in ("follow_up_1", "follow_up_2")
    st.markdown(f"<span class='small'>To:</span> `{to}`" + (" · reply in the same thread" if thread else ""),
                unsafe_allow_html=True)
    subject = draft["subject"] or ""
    if not thread:
        subject = st.text_input("Subject", value=subject, key=f"subj_{key}")
    body = st.text_area("Email", value=draft["body"], height=260, key=f"body_{key}", label_visibility="collapsed")
    changed = body != draft["body"] or (not thread and subject != (draft["subject"] or ""))
    c1, c2, c3 = st.columns(3)
    if c1.button("Save edits", key=f"save_{key}", disabled=not changed, width="stretch"):
        data.save_draft(lead_id, step, subject, body)
        st.toast("Saved")
        st.rerun()
    c2.link_button("Open in mail app", data.mailto(to, ("Re: " + (data.drafts(lead_id).get("first") or {}).get("subject", ""))
                                                   if thread else subject, body), width="stretch")
    if show_sent:
        label = "Mark as sent" if step == "first" else f"Mark {STEP_LABELS[step].lower()} as sent"
        if c3.button(label, key=f"sent_{key}", type="primary", width="stretch"):
            data.add_event(lead_id, "sent" if step == "first" else "follow_up", None, date.today())
            st.rerun()
    with st.expander("Copy"):
        if not thread:
            st.code(subject, language=None)
        st.code(body, language=None, wrap_lines=True)
    if draft["edited"]:
        st.caption("Edited by you.")
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
