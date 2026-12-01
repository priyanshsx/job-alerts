"use client";
// The board: one column per stage. Cards move by themselves (enrichment, and what you log on a lead).
// Raw Leads has a button to enrich every lead you've added a contact to.
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { LeadCard } from "@/components/leads/lead-card";
import type { LeadCard as Lead, Stage } from "@/lib/types";
import { useJob } from "@/lib/use-job";
import { useWorkspace } from "@/lib/use-workspace";

function rules(list: boolean, first: number): Record<string, string> {
  return list ? {
    "Raw Lead": "No email yet. Add the website, then read it.",
    "Enriched Lead": "Email found on their website. Ready for the opener.",
    "Sent": `First message sent. Follow-up 1 is due ${first} days later.`,
    "Follow-up": "Due follow-ups first. Leads that had all 3 messages wait at the end.",
    "Replied": "They wrote back.",
  } : {
    "Raw Lead": "No email yet. Add a contact, then run enrichment.",
    "Enriched Lead": "Email found and a draft ready to send.",
    "Sent": `First email sent. Follow-up 1 is due ${first} days later.`,
    "Follow-up": "Due follow-ups first. Leads that had all 3 emails wait at the end.",
    "Replied": "They wrote back.",
  };
}
const PER_COLUMN = 25;

function order(stage: Stage, leads: Lead[]) {
  if (stage !== "Sent" && stage !== "Follow-up") return leads;
  const rank = (l: Lead) => (l.follow_up_due ? 0 : l.follow_ups_on.length < 2 ? 1 : 2);
  return [...leads].sort((a, b) => rank(a) - rank(b) || (a.next_due || "").localeCompare(b.next_due || ""));
}

export function Board({ leads, stages, columns, refresh }:
  { leads: Lead[]; stages: Stage[]; columns: Record<string, string>; refresh: () => void }) {
  const [shown, setShown] = useState<Record<string, number>>({});
  const job = useJob(() => refresh());
  const auto = useJob(() => refresh());
  const { ws } = useWorkspace();
  const list = !!ws?.website_emails;
  const RULES = rules(list, ws?.follow_ups.first ?? 7);
  // list clients: leads with a website not read yet; others: leads you added a contact to
  // clients whose emails go out by themselves (Bacon): leads with a verified email and nothing written yet
  const autoReady = leads.filter((l) => l.stage === "Enriched Lead" && l.auto_send && !l.outreach_state
    && !!l.contact_email && l.email_status === "verified").map((l) => l.id);
  const ready = leads.filter((l) => l.stage === "Raw Lead" && (list ? !!l.domain : !!l.contact_name)).map((l) => l.id);

  return (
    <div className="grid grid-cols-5 gap-3">
      {stages.map((stage) => {
        const inStage = order(stage, leads.filter((l) => l.stage === stage));
        const limit = shown[stage] || PER_COLUMN;
        return (
          <div key={stage} className="flex min-w-0 flex-col gap-2.5">
            <div>
              <div className="font-semibold">{columns[stage] || stage} <span className="font-normal text-muted">· {inStage.length}</span></div>
              <p className="mt-0.5 text-xs text-muted">{RULES[stage]}</p>
            </div>
            {stage === "Raw Lead" && ready.length > 0 && (
              <Button variant="primary" disabled={job.busy}
                onClick={() => job.start("/api/leads/enrich", { lead_ids: ready })}>
                {job.busy ? job.job?.progress || "Enriching…"
                  : list ? `Read ${ready.length} website${ready.length > 1 ? "s" : ""}` : `Enrich ${ready.length} with a contact`}
              </Button>
            )}
            {stage === "Enriched Lead" && autoReady.length > 0 && (
              <Button variant="primary" disabled={auto.busy}
                title="Writes the automatic emails; you still approve each one on the lead"
                onClick={() => auto.start("/api/leads/auto-emails", { lead_ids: autoReady })}>
                {auto.busy ? auto.job?.progress || "Writing…" : `Write ${autoReady.length} email${autoReady.length > 1 ? "s" : ""}`}
              </Button>
            )}
            {stage === "Enriched Lead" && auto.job?.status === "done" && (
              <p className="text-xs text-muted">Written: open each lead to read and approve it.</p>
            )}
            {stage === "Raw Lead" && job.job?.status === "done" && (
              <p className="text-xs text-muted">Enrichment finished: {job.job.result?.length || 0} leads. Cards with an email moved on.</p>
            )}
            {inStage.slice(0, limit).map((l) => <LeadCard key={l.id} lead={l} />)}
            {inStage.length > limit && (
              <Button onClick={() => setShown({ ...shown, [stage]: limit + PER_COLUMN })}>
                Show {Math.min(PER_COLUMN, inStage.length - limit)} more
              </Button>
            )}
          </div>
        );
      })}
    </div>
  );
}
