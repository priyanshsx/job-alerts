// Why now: the hiring signal, the job post and the one-line summary.
import { Card } from "@/components/ui/card";
import { niceDate } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";

export function WhyNow({ lead }: { lead: LeadDetail }) {
  const links = (lead.links || "").split(/[\s,;]+/).filter((l) => l.startsWith("http"));
  return (
    <Card title="Why now">
      <p className="text-[15px]">{lead.latest_signal}</p>
      {lead.meta && Object.keys(lead.meta).length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {Object.entries(lead.meta).filter(([k]) => !["sheet_row", "batch"].includes(k)).map(([k, v]) => (
            <span key={k} className="chip chip-grey">{k.replace(/_/g, " ")}: {v}</span>
          ))}
        </div>
      )}
      {lead.postings.map((p) => (
        <div key={p.url} className="mt-3">
          <a href={p.url} target="_blank" rel="noreferrer" className="font-semibold">{p.title}</a>
          <span className="text-sm text-muted"> · {[p.location, niceDate(p.posted_at)].filter(Boolean).join(" · ")}</span>
          {p.reason && <p className="mt-1.5 text-sm text-muted">{p.reason}</p>}
        </div>
      ))}
      {!lead.postings.length && links.map((l) => (
        <a key={l} href={l} target="_blank" rel="noreferrer" className="mt-2 block truncate text-sm">{l}</a>
      ))}
    </Card>
  );
}
