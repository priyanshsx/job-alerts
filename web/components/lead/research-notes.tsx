// Research notes: the company's own updates from the last 3 months that matched the event rules.
import { Card } from "@/components/ui/card";
import { ago, niceDate } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";

export function ResearchNotes({ lead }: { lead: LeadDetail }) {
  const run = lead.research_run;
  return (
    <Card title="Research notes">
      <p className="text-sm text-muted">
        {run
          ? `Website read ${ago(run.ran_at)}: ${run.pages_read} recent pages, ${run.status}. Next check ${niceDate(run.next_at)}.`
          : "Filled in when enrichment finds an email: recent news, press and blog posts from the company's own website."}
      </p>
      <ul className="mt-3 flex flex-col gap-3">
        {lead.research.map((n) => (
          <li key={n.url}>
            <div className="flex items-center gap-2 text-sm text-muted">
              {niceDate(n.published_at)} <span className="chip chip-teal">{n.label}</span>
            </div>
            <a href={n.url} target="_blank" rel="noreferrer" className="mt-1 block font-medium">{n.title || n.url}</a>
            {n.snippet && n.snippet !== n.title && <p className="mt-1 text-sm text-muted">{n.snippet}</p>}
          </li>
        ))}
      </ul>
    </Card>
  );
}
