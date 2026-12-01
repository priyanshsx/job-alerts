"use client";
// Dashboard: when the engine last ran, what's waiting for the team, and leads by stage.
import Link from "next/link";
import { Suspense } from "react";
import useSWR from "swr";
import { Card } from "@/components/ui/card";
import { MarketChips } from "@/components/ui/market-chips";
import { useWorkspace } from "@/lib/use-workspace";
import { fetcher } from "@/lib/api";
import { ago } from "@/lib/format";
import type { Dashboard as Data } from "@/lib/types-dashboard";
import { useFilters } from "@/lib/use-filters";

function Stat({ label, value, note, href }: { label: string; value: string | number; note: string; href?: string }) {
  return (
    <div className="flex flex-col rounded-xl border border-line bg-white p-4">
      <span className="text-sm text-muted">{label}</span>
      <span className="mt-1 text-[26px] font-bold leading-tight">{value}</span>
      <span className="mt-1 flex-1 text-xs text-muted">{note}</span>
      {href && (
        <Link href={href} className="mt-3 inline-flex h-8 items-center justify-center rounded-lg border border-line text-sm text-ink no-underline hover:bg-soft">
          Open
        </Link>
      )}
    </div>
  );
}

function DashboardView() {
  const f = useFilters();
  const market = f.get("market");
  const { data: d, error } = useSWR<Data>(`/api/dashboard${market ? `?market=${market}` : ""}`, fetcher, { keepPreviousData: true });
  const { ws } = useWorkspace();
  const list = !!ws?.website_emails;                 // leads from a client's list (R3PLY): no hiring signals
  const msg = (ws?.channels.length ?? 1) > 1 ? "message" : "email";
  const leadsLink = (stage: string) => `/leads?stage=${encodeURIComponent(stage)}${market ? `&market=${market}` : ""}`;
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  if (!d) return <p className="text-muted">Loading…</p>;
  const maxStage = Math.max(1, ...d.by_stage.map((s) => s.leads));
  const today = d.sent_today.map((s) => `${s.campaign} ${s.sent}/${s.target}`).join(" · ");

  return (
    <div className="mx-auto max-w-[1300px]">
      <h1 className="text-3xl font-bold">Dashboard</h1>
      <div className="mt-4"><MarketChips markets={d.markets} value={market} onChange={(m) => f.set({ market: m })} /></div>

      <h2 className="mt-7 text-lg font-semibold">Last run</h2>
      <div className="mt-3 grid grid-cols-4 gap-3">
        {list
          ? <Stat label="Leads on the list" value={d.pending.leads_total} note="From the client's own list" />
          : <Stat label="New leads fetched" value={ago(d.last_run.job_search)} note={`${d.last_run.new_postings_7d} new hiring signals in the last 7 days`} />}
        <Stat label={list ? "Websites read" : "Enrichment"} value={ago(d.last_run.enrichment)}
          note={list ? `${d.pending.need_website} leads still need a website` : `${d.last_run.enrich_waiting} raw leads still being looked up`} />
        <Stat label="Posts to engage" value={ago(d.last_run.posts)} note={`${d.pending.posts_to_engage} posts waiting`} />
        <Stat label="People search" value={ago(d.last_run.people)} note="LinkedIn people to connect with" />
      </div>

      <h2 className="mt-7 text-lg font-semibold">Pending tasks</h2>
      <div className="mt-3 grid grid-cols-5 gap-3">
        <Stat label={`Ready to ${msg}`} value={d.pending.ready_to_email} note={`First ${msg}s sent today: ${today}`} href={leadsLink("Enriched Lead")} />
        <Stat label="Follow-ups due" value={d.pending.follow_ups_due} note={list ? "Send them on a second channel" : "Drafts are ready on each lead"} href={leadsLink("Follow-up")} />
        <Stat label="Replies" value={d.pending.replies} note="They wrote back" href={leadsLink("Replied")} />
        {list
          ? <Stat label="Need a website" value={d.pending.need_website} note="Add it on the lead, then read it for emails" href={leadsLink("Raw Lead")} />
          : <Stat label="Need a contact" value={d.pending.need_contact} note="Add a name from LinkedIn" href={leadsLink("Raw Lead")} />}
        <Stat label="Posts to engage with" value={d.pending.posts_to_engage} note="Comment or reply this week" href="/engage" />
      </div>

      <div className="mt-7 grid grid-cols-[3fr_2fr] gap-4">
        <Card title="Leads by stage">
          <div className="flex flex-col gap-2.5">
            {d.by_stage.map((s) => (
              <Link key={s.stage} href={leadsLink(s.stage)} className="grid grid-cols-[130px_1fr_40px] items-center gap-3 text-sm text-ink no-underline">
                <span>{s.label}</span>
                <span className="h-2.5 rounded-full bg-soft">
                  <span className="block h-2.5 rounded-full bg-accent" style={{ width: `${(s.leads / maxStage) * 100}%` }} />
                </span>
                <span className="text-right font-semibold">{s.leads}</span>
              </Link>
            ))}
          </div>
        </Card>
        <Card title="This month">
          <div className="grid grid-cols-2 gap-4">
            {[["New leads", d.this_month.new_leads], ["Emails found", d.this_month.emails_found],
              [list ? "First messages sent" : "Emails sent", d.this_month.emails_sent], ["Spent", `₹${d.this_month.spent_inr.toLocaleString("en-IN")}`]].map(([k, v]) => (
              <div key={k as string}>
                <div className="text-sm text-muted">{k}</div>
                <div className="text-2xl font-bold">{v}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><DashboardView /></Suspense>;
}
