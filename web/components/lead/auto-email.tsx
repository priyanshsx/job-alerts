"use client";
// Automatic email (clients whose emails the engine sends by itself, e.g. Bacon). Replaces the Google Sheet's
// Outreach tab: write the email, edit it, approve it. Once approved, the sender sends it on its own
// (a few a day, in the recipient's working hours) and follows up once if there's no reply.
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";
import { useJob } from "@/lib/use-job";

const REPLY: Record<string, string> = {
  interested: "Interested", question: "Asked a question", not_now: "Not now", not_interested: "Not interested",
  unsubscribe: "Asked not to be emailed", out_of_office: "Out of office", other: "Replied",
};

const box = "rounded-lg border border-line p-3 text-sm leading-relaxed outline-none focus:border-accent";

export function AutoEmail({ lead, refresh }: { lead: LeadDetail; refresh: () => void }) {
  const o = lead.outreach || {};
  const s = lead.auto_settings!;
  const editable = o.status === "drafted" || o.status === "approved";
  const [subject, setSubject] = useState(o.subject || "");
  const [body, setBody] = useState(o.body || "");
  const [followUp, setFollowUp] = useState(o.follow_up_body || "");
  const [msg, setMsg] = useState("");
  const job = useJob(() => refresh());

  useEffect(() => {
    setSubject(o.subject || ""); setBody(o.body || ""); setFollowUp(o.follow_up_body || "");
  }, [o.subject, o.body, o.follow_up_body]);

  const changed = editable && (subject !== (o.subject || "") || body !== (o.body || "") || followUp !== (o.follow_up_body || ""));
  const call = async (fn: () => Promise<unknown>) => {
    try { const r = await fn() as { result: string }; setMsg(r.result); } catch (e) { setMsg(e instanceof Error ? e.message : String(e)); }
    refresh();
  };
  const save = () => call(() => api.put(`/api/leads/${lead.id}/auto-email`, { subject, body, follow_up: followUp }));
  const approve = (approved: boolean) => call(async () => {
    if (approved && changed) await api.put(`/api/leads/${lead.id}/auto-email`, { subject, body, follow_up: followUp });
    return api.post(`/api/leads/${lead.id}/auto-email/approve`, { approved });
  });
  const discard = () => call(() => api.del(`/api/leads/${lead.id}/auto-email`));
  const rules = `Sends by itself: up to ${s.daily_limit} a day, ${s.send_hours[0]}:00–${s.send_hours[1]}:00 their time, `
    + `weekdays. One follow-up ${s.follow_up_after_days} working days later if they don't reply.`;

  // 1. Nothing written yet
  if (!o.status) {
    const ok = !!lead.contact_email && (lead.email_status === "verified" || s.send_to_risky);
    return (
      <Card title="Automatic email">
        <p className="text-sm text-muted">{rules}</p>
        {!lead.contact_email && <p className="mt-3 text-sm">Needs an email first: add the contact, then run enrichment.</p>}
        {lead.contact_email && !ok && <p className="mt-3 text-sm">The email isn&apos;t verified ({lead.email_status || "not checked"}), so it won&apos;t be sent automatically.</p>}
        <Button variant="primary" className="mt-3 w-full" disabled={!ok || job.busy}
          onClick={() => job.start("/api/leads/auto-emails", { lead_ids: [lead.id] })}>
          {job.busy ? job.job?.progress || "Writing…" : `Write email to ${lead.contact_email || "…"}`}
        </Button>
        {job.job?.status === "done" && job.job.result?.map((l) => <p key={l} className="mt-2 text-sm text-muted">{l.split(": ").slice(1).join(": ")}</p>)}
        {job.error && <p className="mt-2 text-sm text-red-700">{job.error}</p>}
      </Card>
    );
  }

  // 2. Written: edit, approve
  if (editable) {
    const approved = o.status === "approved";
    return (
      <Card title="Automatic email">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className={`chip ${approved ? "chip-teal" : "chip-amber"}`}>{approved ? "Approved: queued to send" : "Draft: not approved yet"}</span>
          <span className="text-sm text-muted">To <span className="font-mono text-ink">{o.to_email}</span></span>
        </div>
        {o.error && <p className="mb-3 text-sm text-red-700">Last try failed: {o.error}</p>}
        <div className="flex flex-col gap-3">
          <label className="flex flex-col gap-1 text-sm">Subject
            <input value={subject} onChange={(e) => setSubject(e.target.value)} className={`h-10 ${box}`} />
          </label>
          <label className="flex flex-col gap-1 text-sm">Email
            <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={10} className={box} />
          </label>
          <label className="flex flex-col gap-1 text-sm">Follow-up ({s.follow_up_after_days} working days later, same thread)
            <textarea value={followUp} onChange={(e) => setFollowUp(e.target.value)} rows={4} className={box} />
          </label>
          <p className="text-xs text-muted">Your signature and the opt-out line are added when it&apos;s sent. {rules}</p>
          <div className="grid grid-cols-3 gap-2">
            <Button onClick={save} disabled={!changed}>Save edits</Button>
            {approved
              ? <Button onClick={() => approve(false)}>Hold it back</Button>
              : <Button variant="primary" onClick={() => approve(true)}>{changed ? "Save and approve" : "Approve"}</Button>}
            <Button variant="ghost" onClick={discard} title="Deletes this email; you can write a new one">Discard</Button>
          </div>
        </div>
        {msg && <p className="mt-2 text-sm text-muted">{msg}</p>}
      </Card>
    );
  }

  // 3. Sent (and maybe followed up or replied)
  return (
    <Card title="Automatic email">
      <ul className="flex flex-col gap-1.5 text-sm">
        <li>First email sent {niceDate(o.sent_at)} to <span className="font-mono">{o.to_email}</span>: “{o.subject}”</li>
        {o.follow_up_sent_at
          ? <li>Follow-up sent {niceDate(o.follow_up_sent_at)}</li>
          : o.status === "sent" && o.follow_up_body ? <li className="text-muted">Follow-up goes out by itself about {s.follow_up_after_days} working days after the first email, unless they reply.</li> : null}
        {o.reply_label && <li><span className="chip chip-teal">{REPLY[o.reply_label] || o.reply_label}</span> {o.reply_text ? `“${o.reply_text.slice(0, 220)}”` : ""}</li>}
        {o.status === "skipped" && <li className="text-muted">Not sent: the address is on the do-not-contact list.</li>}
      </ul>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-muted">What was sent</summary>
        <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-soft p-3 font-sans">{o.body}</pre>
        {o.follow_up_body && <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-soft p-3 font-sans">{o.follow_up_body}</pre>}
      </details>
    </Card>
  );
}
