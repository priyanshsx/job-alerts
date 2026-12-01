"use client";
// Leads: every company hiring for the roles we watch, in every market, as a board or a table.
import { Suspense } from "react";
import useSWR from "swr";
import { Board } from "@/components/leads/board";
import { LeadTable } from "@/components/leads/table";
import { MarketChips } from "@/components/ui/market-chips";
import { fetcher } from "@/lib/api";
import type { LeadCard, WorkspaceInfo } from "@/lib/types";
import { useFilters } from "@/lib/use-filters";

function Leads() {
  const f = useFilters();
  const market = f.get("market"), stage = f.get("stage"), q = f.get("q"), view = f.get("view") || "board";
  const { data: ws } = useSWR<WorkspaceInfo>("/api/workspace", fetcher);
  const qs = new URLSearchParams({ ...(market && { market }), ...(stage && { stage }), ...(q && { q }) }).toString();
  const { data: leads, error, mutate } = useSWR<LeadCard[]>(`/api/leads${qs ? `?${qs}` : ""}`, fetcher, { keepPreviousData: true });
  const stages = ws?.stages || [];

  return (
    <div className="mx-auto max-w-[1500px]">
      <h1 className="text-3xl font-bold">Leads</h1>
      <p className="mt-1 text-sm text-muted">{ws?.website_emails
        ? "Everyone on the client's list. Add each project's website, then read it for emails."
        : "Every company hiring for the roles we watch, in every market."}</p>
      <div className="mt-5 flex flex-col gap-3">
        <MarketChips markets={ws?.markets || []} value={market} onChange={(m) => f.set({ market: m })} />
        <div className="flex flex-wrap items-center gap-2">
          <input defaultValue={q} placeholder="Search company, role or email"
            onChange={(e) => f.set({ q: e.target.value })}
            className="h-9 w-72 rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-accent" />
          <div className="flex overflow-hidden rounded-lg border border-line bg-white text-sm">
            {["board", "table"].map((v) => (
              <button key={v} onClick={() => f.set({ view: v === "board" ? null : v })}
                className={`h-9 px-3.5 capitalize ${view === v ? "bg-accent-soft font-medium text-accent" : "text-ink hover:bg-soft"}`}>
                {v}
              </button>
            ))}
          </div>
          <select value={stage} onChange={(e) => f.set({ stage: e.target.value })}
            className="h-9 rounded-lg border border-line bg-white px-2.5 text-sm outline-none">
            <option value="">All stages</option>
            {stages.map((s) => <option key={s} value={s}>{ws?.stage_columns[s] || s}</option>)}
            <option value="Not a fit">Not a fit</option>
          </select>
          <span className="text-sm text-muted">{leads ? `${leads.length} leads` : ""}</span>
        </div>
      </div>
      <div className="mt-5">
        {error ? <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>
          : !leads || !ws ? <p className="text-muted">Loading…</p>
          : view === "table" || stage ? <LeadTable leads={leads} />
          : <Board leads={leads} stages={stages} columns={ws.stage_columns} refresh={() => mutate()} />}
      </div>
    </div>
  );
}

export default function LeadsPage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><Leads /></Suspense>;
}
