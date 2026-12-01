// One card on the board: company, market, the hiring signal, the contact and what's next.
import Link from "next/link";
import { ago, niceDate } from "@/lib/format";
import type { LeadCard as Lead } from "@/lib/types";

function emailChip(status: string | null) {
  const s = (status || "").toLowerCase();
  if (s === "verified") return <span className="chip chip-green">Verified</span>;
  if (s.startsWith("catch")) return <span className="chip chip-amber">Catch-all</span>;
  if (s.startsWith("risky")) return <span className="chip chip-amber">Risky</span>;
  return <span className="chip chip-grey">{status || "Not checked"}</span>;
}

const AUTO_STATE: Record<string, [string, string]> = {
  drafted: ["Email to approve", "chip-amber"], approved: ["Approved: sends soon", "chip-teal"],
  alerted: ["Approved: sends soon", "chip-teal"],
};

export function LeadCard({ lead }: { lead: Lead }) {
  return (
    <Link href={`/leads/${lead.id}`}
      className="block rounded-xl border border-line bg-white p-3.5 text-ink no-underline shadow-[0_1px_0_rgba(0,0,0,0.02)] hover:border-accent/50">
      <div className="font-semibold leading-snug">{lead.company_name}</div>
      <div className="mt-0.5 text-xs text-muted">
        {lead.country ? `${lead.market} · ${lead.country} · ` : ""}{lead.contact_title ? `${lead.contact_title} · ` : ""}{ago(lead.signal_iso)}
      </div>
      <div className="mt-2 line-clamp-2 text-[13px] text-muted">{(lead.latest_signal || "").replace(/^Hiring: /, "")}</div>
      <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[13px]">
        {lead.contact_email ? (
          <><span className="truncate">{lead.contact_name || lead.contact_email.split("@")[0]}</span>{emailChip(lead.email_status)}</>
        ) : lead.extra_email ? (
          <><span className="truncate">{lead.contact_name || "Team inbox"}</span><span className="chip chip-cyan">Team inbox</span></>
        ) : lead.contact_name && !lead.domain && lead.contact_x ? (
          <><span className="truncate">{lead.contact_name}</span><span className="chip chip-pink">Needs a website</span></>
        ) : lead.contact_name ? (
          <><span className="truncate">{lead.contact_name}</span><span className="chip chip-grey">Ready to enrich</span></>
        ) : lead.stage === "Raw Lead" ? (
          <span className="chip chip-pink">Needs a contact</span>
        ) : null}
      </div>
      {lead.outreach_state && AUTO_STATE[lead.outreach_state] && (
        <div className="mt-2"><span className={`chip ${AUTO_STATE[lead.outreach_state][1]}`}>{AUTO_STATE[lead.outreach_state][0]}</span></div>
      )}
      {(lead.stage === "Sent" || lead.stage === "Follow-up") && (
        <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-muted">
          {lead.emails_sent} of 3 sent
          {lead.next_label && (
            <span className={`chip ${lead.follow_up_due ? "chip-amber" : "chip-grey"}`}>
              {lead.next_label} {lead.follow_up_due ? "due" : `on ${niceDate(lead.next_due)}`}
            </span>
          )}
        </div>
      )}
    </Link>
  );
}
