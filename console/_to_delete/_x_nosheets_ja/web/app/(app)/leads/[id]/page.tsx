"use client";
// One lead: why now, the email drafts, status and timeline on the left; contact, enrichment and research on the right.
import Link from "next/link";
import { useParams } from "next/navigation";
import useSWR from "swr";
import { ContactBox } from "@/components/lead/contact-box";
import { AutoEmail } from "@/components/lead/auto-email";
import { EmailDraft } from "@/components/lead/email-draft";
import { EnrichmentCard } from "@/components/lead/enrichment-card";
import { ResearchNotes } from "@/components/lead/research-notes";
import { StatusBox } from "@/components/lead/status-box";
import { Timeline } from "@/components/lead/timeline";
import { WhyNow } from "@/components/lead/why-now";
import { fetcher } from "@/lib/api";
import type { LeadDetail } from "@/lib/types";
import { useWorkspace } from "@/lib/use-workspace";

export default function LeadPage() {
  const { id } = useParams<{ id: string }>();
  const { data: lead, error, mutate } = useSWR<LeadDetail>(`/api/leads/${id}`, fetcher);
  const refresh = () => { mutate(); };
  const { ws } = useWorkspace();
  const listMode = !!ws?.website_emails;

  if (error) return <p className="text-muted">{error.message === "Lead not found" ? "This lead isn't in your workspace." : `Couldn't load the lead: ${error.message}`}</p>;
  if (!lead) return <p className="text-muted">Loading…</p>;

  return (
    <div className="mx-auto max-w-[1200px]">
      <Link href="/leads" className="inline-flex h-9 items-center rounded-lg border border-line bg-white px-3 text-sm text-ink no-underline hover:bg-soft">
        ← All leads
      </Link>
      <h1 className="mt-5 text-4xl font-bold tracking-tight">{lead.company_name}</h1>
      <div className="mt-2 flex flex-wrap gap-1.5">
        <span className="chip chip-teal">{lead.stage}</span>
        {(ws?.markets.length ?? 0) > 0 && <span className="chip chip-grey">{lead.market} · {lead.country || "?"}</span>}
        {lead.meta?.batch ? <span className="chip chip-grey">batch {lead.meta.batch}</span>
          : <span className="chip chip-grey">priority {lead.priority ?? "?"}</span>}
        {lead.campaign && <span className="chip chip-grey">{lead.campaign}</span>}
      </div>
      <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-[3fr_2fr]">
        <div className="flex min-w-0 flex-col gap-4">
          <WhyNow lead={lead} />
          {lead.auto_settings ? <AutoEmail lead={lead} refresh={refresh} />
            : !listMode && <EmailDraft lead={lead} refresh={refresh} />}
          <StatusBox lead={lead} refresh={refresh} />
          <Timeline lead={lead} refresh={refresh} />
        </div>
        <div className="flex min-w-0 flex-col gap-4">
          <ContactBox lead={lead} refresh={refresh} />
          <EnrichmentCard lead={lead} />
          {!listMode && <ResearchNotes lead={lead} />}
        </div>
      </div>
    </div>
  );
}
