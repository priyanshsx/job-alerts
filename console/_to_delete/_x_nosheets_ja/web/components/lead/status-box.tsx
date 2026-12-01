"use client";
// Status: what was sent when, what's next, and buttons to log the next email, a reply, or "not a fit".
// Workspaces with more channels than email (R3PLY): pick the channel too; it goes in the note ("via Telegram").
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api";
import { niceDate, today } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";
import { useWorkspace } from "@/lib/use-workspace";

export function StatusBox({ lead, refresh }: { lead: LeadDetail; refresh: () => void }) {
  const [when, setWhen] = useState(today());
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const { ws } = useWorkspace();
  const channels = ws?.channels || ["Email"];
  const [channel, setChannel] = useState(channels[0]);
  const many = channels.length > 1;
  const word = many ? "message" : "email";
  const log = async (event: string) => {
    setBusy(true);
    try {
      const via = many && ["sent", "follow_up", "replied"].includes(event) ? `via ${channel}` : "";
      const full = [via, note.trim()].filter(Boolean).join(": ") || null;
      await api.post(`/api/leads/${lead.id}/events`, { event, note: full, happened_on: when });
      setNote("");
      refresh();
    } finally { setBusy(false); }
  };
  const sendEvent = lead.first_email_on ? "follow_up" : "sent";
  // the automatic sender sends the first email and follow-up itself; the later check-in is yours
  const autoSends = lead.auto_send && lead.next_label !== "Check-in";
  const sendLabel = lead.first_email_on ? `${lead.next_label || "Follow-up"} sent` : `First ${word} sent`;
  const closed = lead.stage === "Replied" || lead.stage === "Not a fit";
  const history = lead.first_email_on
    ? [`First ${word} ${niceDate(lead.first_email_on)}`,
       ...lead.follow_ups_on.map((d, i) => `${i < 2 ? `Follow-up ${i + 1}` : "Check-in"} ${niceDate(d)}`)].join(" · ")
    : null;

  return (
    <Card title="Status">
      {history ? (
        <p className="mb-1 text-[15px]">{history}</p>
      ) : (
        <p className="mb-1 text-sm text-muted">{autoSends
          ? "The email and its follow-up go out by themselves (approve it above). Replies are picked up from your inbox."
          : many
          ? "You send every message yourself, so log each one here with the channel and the day it went out."
          : "You send from your mailbox, so log each email here with the day it went out."}</p>
      )}
      {lead.next_label && (
        <span className={`chip ${lead.follow_up_due ? "chip-amber" : "chip-grey"}`}>
          {lead.next_label} {lead.follow_up_due ? "due" : `on ${niceDate(lead.next_due)}`}
        </span>
      )}
      {many && (
        <div className="mt-4 flex flex-wrap gap-1.5" role="radiogroup" aria-label="Channel">
          {channels.map((c) => (
            <button key={c} type="button" role="radio" aria-checked={c === channel} onClick={() => setChannel(c)}
              className={`chip ${c === channel ? "chip-teal" : "chip-grey"} cursor-pointer`}>{c}</button>
          ))}
        </div>
      )}
      <div className="mt-4 grid grid-cols-[1fr_2fr] gap-3">
        <label className="flex flex-col gap-1 text-sm">Date
          <input type="date" value={when} max={today()} onChange={(e) => setWhen(e.target.value)}
            className="h-10 rounded-lg border border-line px-3 outline-none focus:border-accent" />
        </label>
        <label className="flex flex-col gap-1 text-sm">Note (optional)
          <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. what they replied"
            className="h-10 rounded-lg border border-line px-3 outline-none focus:border-accent" />
        </label>
      </div>
      <div className={`mt-3 grid ${autoSends ? "grid-cols-2" : "grid-cols-3"} gap-2`}>
        {!autoSends && <Button variant="primary" disabled={busy || closed} onClick={() => log(sendEvent)}>{sendLabel}</Button>}
        <Button disabled={busy} onClick={() => log("replied")}>Log a reply</Button>
        {lead.stage === "Not a fit"
          ? <Button disabled={busy} onClick={() => log("reopened")}>Reopen</Button>
          : <Button disabled={busy} onClick={() => log("not_fit")}>Not a fit</Button>}
      </div>
    </Card>
  );
}
