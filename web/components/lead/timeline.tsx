"use client";
// Timeline: everything that happened to the lead, newest first, with an undo for the last thing you logged.
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";

const LABELS: Record<string, string> = {
  sent: "First email sent", follow_up: "Follow-up sent", replied: "Reply logged", not_fit: "Marked not a fit",
  reopened: "Reopened", contact: "Contact added", enriched: "Enrichment",
};

export function Timeline({ lead, refresh }: { lead: LeadDetail; refresh: () => void }) {
  // order: by day (newest first), then by when it was logged; undo = the last thing you logged
  const rows: { at: string; text: string; id?: number; seq: number }[] = [{ at: lead.created_at, text: "Lead created", seq: 0 }];
  const o = lead.outreach || {};
  const how = o.message_id ? "automatically" : "(before the console)";   // message_id: the engine sent it
  if (o.sent_at) rows.push({ at: o.sent_at, text: `First email sent ${how}`, seq: 1 });
  if (o.follow_up_sent_at) rows.push({ at: o.follow_up_sent_at, text: `Follow-up sent ${how}`, seq: 2 });
  if (o.replied_at) rows.push({ at: o.replied_at, text: `Reply received${o.reply_label ? ` (${o.reply_label.replace(/_/g, " ")})` : ""}`, seq: 3 });
  for (const e of lead.events) {
    const at = e.happened_on || e.created_at;
    if (e.event === "enriched") {
      const known = /^(Enrichment|Website read|No website|The website)/.test(e.note || "");
      rows.push({ at, text: known ? e.note! : "Enrichment run", seq: 10 + e.id });
    } else {
      const label = e.event === "sent" && (e.note || "").startsWith("via ") ? "First message sent" : LABELS[e.event] || e.event;
      const note = e.note ? (e.note.startsWith("via ") ? ` ${e.note}` : `: ${e.note}`) : "";   // "… sent via Telegram: …"
      rows.push({ at, text: label + note, id: e.id, seq: 10 + e.id });
    }
  }
  rows.sort((a, b) => (b.at || "").slice(0, 10).localeCompare((a.at || "").slice(0, 10)) || b.seq - a.seq);
  const last = rows.filter((r) => r.id).sort((a, b) => b.seq - a.seq)[0];

  return (
    <Card title="Timeline">
      <ul className="divide-y divide-soft text-[15px]">
        {rows.map((r, i) => (
          <li key={i} className="py-2">
            <span className="text-sm text-muted">{niceDate(r.at)}</span> · {r.text}
          </li>
        ))}
      </ul>
      {last && (
        <button className="mt-2 text-sm text-muted hover:text-ink"
          onClick={async () => { await api.del(`/api/events/${last.id}`); refresh(); }}>
          Undo: {last.text.slice(0, 60)}
        </button>
      )}
    </Card>
  );
}
