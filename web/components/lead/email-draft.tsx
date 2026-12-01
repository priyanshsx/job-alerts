"use client";
// Email Draft: the four emails written from enrichment, next one first. Edit, copy, open in your mail app,
// mark as sent. "Write draft" and "Write a new version" run as background jobs.
import { useEffect, useState } from "react";
import { Button, LinkButton } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Tabs } from "@/components/ui/tabs";
import { api } from "@/lib/api";
import { mailto, today } from "@/lib/format";
import type { LeadDetail, Step } from "@/lib/types";
import { useJob } from "@/lib/use-job";

export const STEP_LABELS: Record<Step, string> = {
  first: "First email", follow_up_1: "Follow-up 1", follow_up_2: "Follow-up 2", check_in: "Check-in",
};
const STEPS: Step[] = ["first", "follow_up_1", "follow_up_2", "check_in"];

export function EmailDraft({ lead, refresh }: { lead: LeadDetail; refresh: () => void }) {
  const next = lead.next_step;
  const order = next ? [next, ...STEPS.filter((s) => s !== next)] : STEPS;
  const [step, setStep] = useState<Step>(order[0]);
  const draft = lead.drafts[step];
  const thread = step === "follow_up_1" || step === "follow_up_2";
  const [subject, setSubject] = useState(draft?.subject || "");
  const [body, setBody] = useState(draft?.body || "");
  const [copied, setCopied] = useState(false);
  const job = useJob(() => refresh());

  useEffect(() => {
    setSubject(lead.drafts[step]?.subject || "");
    setBody(lead.drafts[step]?.body || "");
  }, [lead.drafts, step]);

  if (!lead.contact_email) {
    return <Card title="Email Draft"><p className="text-sm text-muted">Written automatically once enrichment finds an email.</p></Card>;
  }

  const changed = !!draft && (body !== draft.body || (!thread && subject !== (draft.subject || "")));
  const to = lead.contact_email || draft?.to_email || "";
  const firstSubject = lead.drafts.first?.subject || "";
  const mailSubject = thread ? `Re: ${firstSubject}` : subject;

  const save = async () => { await api.put(`/api/leads/${lead.id}/drafts/${step}`, { subject, body }); refresh(); };
  const markSent = async () => {
    await api.post(`/api/leads/${lead.id}/events`, { event: step === "first" ? "sent" : "follow_up", happened_on: today() });
    refresh();
  };
  const copy = async () => {
    await navigator.clipboard.writeText(thread ? body : `${subject}\n\n${body}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <Card title="Email Draft">
      <Tabs tabs={order.map((s) => ({ key: s, label: STEP_LABELS[s] + (s === next ? " (next)" : "") }))}
        active={step} onChange={setStep} />
      {!draft ? (
        <div className="flex flex-col gap-2">
          <p className="text-sm text-muted">No draft yet.</p>
          <Button onClick={() => job.start(`/api/leads/${lead.id}/drafts`)} disabled={job.busy}>
            {job.busy ? job.job?.progress || "Writing…" : "Write draft"}
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-muted">
            To: <span className="font-mono text-ink">{to}</span>{thread && " · reply in the same thread"}
          </p>
          {!thread && (
            <label className="flex flex-col gap-1 text-sm">Subject
              <input value={subject} onChange={(e) => setSubject(e.target.value)}
                className="h-10 rounded-lg border border-line px-3 outline-none focus:border-accent" />
            </label>
          )}
          <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={11}
            className="rounded-lg border border-line p-3 text-sm leading-relaxed outline-none focus:border-accent" />
          <div className="grid grid-cols-4 gap-2">
            <Button onClick={save} disabled={!changed}>Save edits</Button>
            <Button onClick={copy}>{copied ? "Copied" : "Copy"}</Button>
            <LinkButton href={mailto(to, mailSubject, body)}>Open in mail app</LinkButton>
            {step === next
              ? <Button variant="primary" onClick={markSent}>Mark as sent</Button>
              : <span />}
          </div>
          <div className="flex items-center justify-between text-sm text-muted">
            <span>{draft.edited ? "Edited by you." : ""}</span>
            <Button variant="ghost" disabled={job.busy} title="Rewrites all four emails, including ones you edited."
              onClick={() => job.start(`/api/leads/${lead.id}/drafts?new_version=true`)}>
              {job.busy ? job.job?.progress || "Writing…" : "Write a new version"}
            </Button>
          </div>
        </div>
      )}
      {job.error && <p className="mt-2 text-sm text-red-700">{job.error}</p>}
    </Card>
  );
}
