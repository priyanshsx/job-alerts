"use client";
// Costs: everything the engine has spent (AI, searches, email checks), in rupees, and the credits left.
import useSWR from "swr";
import { Card } from "@/components/ui/card";
import { fetcher } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { Costs } from "@/lib/types-pages";

const COLORS = ["#0b5d63", "#5b9aa0", "#b45309", "#9aa3ae", "#1f4e8c", "#7c3aed"];
const inr = (n: number) => `₹${Math.round(n).toLocaleString("en-IN")}`;
const monthLabel = (m: string) => new Date(`${m}-01T00:00:00`).toLocaleDateString("en-GB", { month: "short", year: "numeric" });

function Kpi({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="rounded-xl border border-line bg-white p-4">
      <div className="text-sm text-muted">{label}</div>
      <div className="mt-1 text-[26px] font-bold leading-tight">{value}</div>
      {note && <div className="mt-1 text-xs text-muted">{note}</div>}
    </div>
  );
}

export default function CostsPage() {
  const { data: c, error } = useSWR<Costs>("/api/costs", fetcher);
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  if (!c) return <p className="text-muted">Loading…</p>;
  const kinds = c.by_what.map((w) => w.what);
  const color = (k: string) => COLORS[kinds.indexOf(k) % COLORS.length];
  const monthTotal = (m: Record<string, number | string>) => kinds.reduce((s, k) => s + (Number(m[k]) || 0), 0);
  const maxMonth = Math.max(1, ...c.by_month.map(monthTotal));
  const maxWhat = Math.max(1, ...c.by_what.map((w) => w.inr));

  return (
    <div className="mx-auto max-w-[1300px]">
      <h1 className="text-3xl font-bold">Costs</h1>
      <p className="mt-1 text-sm text-muted">Everything the engine has spent on searches, AI and email checks, in rupees.</p>
      <div className="mt-5 grid grid-cols-5 gap-3">
        <Kpi label="Spent so far" value={inr(c.total_inr)} note={c.since ? `Since ${niceDate(c.since)}` : undefined} />
        <Kpi label="This month" value={inr(c.this_month_inr)} />
        <Kpi label="Average per lead" value={`₹${c.per_lead.avg.toFixed(1)}`} note={`${c.leads} leads`} />
        <Kpi label="Most for one lead" value={`₹${c.per_lead.max.toFixed(1)}`} note={c.per_lead.max_lead ? `Estimate: ${c.per_lead.max_lead}` : undefined} />
        <Kpi label="Least for one lead" value={`₹${c.per_lead.min.toFixed(1)}`} note={c.per_lead.min_lead ? `Estimate: ${c.per_lead.min_lead}` : undefined} />
      </div>
      <p className="mt-2 text-xs text-muted">Average = all lead spend ÷ leads. Most and least are estimates: job posts behind the lead × cost to classify one, plus a share of enrichment.</p>

      <div className="mt-5 grid grid-cols-[3fr_2fr] gap-4">
        <div className="flex flex-col gap-4">
          <Card title="Spend by month">
            <div className="flex h-52 items-end gap-4">
              {c.by_month.map((m) => (
                <div key={m.month} className="flex flex-1 flex-col items-center gap-1.5">
                  <span className="text-sm font-semibold">{inr(monthTotal(m))}</span>
                  <div className="flex w-full max-w-16 flex-col-reverse overflow-hidden rounded-t-md" style={{ height: `${(monthTotal(m) / maxMonth) * 150}px` }}>
                    {kinds.map((k) => Number(m[k]) > 0 && (
                      <div key={k} title={`${k}: ${inr(Number(m[k]))}`} style={{ height: `${(Number(m[k]) / monthTotal(m)) * 100}%`, background: color(k) }} />
                    ))}
                  </div>
                  <span className="text-xs text-muted">{monthLabel(m.month)}</span>
                </div>
              ))}
            </div>
            <div className="mt-3 flex flex-wrap gap-3 text-xs text-muted">
              {kinds.map((k) => <span key={k} className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: color(k) }} />{k}</span>)}
            </div>
          </Card>
          <Card title="Where it goes">
            <div className="flex flex-col gap-2.5">
              {c.by_what.map((w) => (
                <div key={w.what} className="grid grid-cols-[150px_1fr_80px] items-center gap-3 text-sm">
                  <span>{w.what}</span>
                  <span className="h-2.5 rounded-full bg-soft"><span className="block h-2.5 rounded-full" style={{ width: `${(w.inr / maxWhat) * 100}%`, background: color(w.what) }} /></span>
                  <span className="text-right font-semibold">{inr(w.inr)}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>
        <Card title="Credits left">
          <div className="flex flex-col gap-4">
            {c.credits.map((cr) => {
              const money = /INR|USD/.test(cr.label);
              const fmt = (v: number) => money ? v.toLocaleString("en-IN", { maximumFractionDigits: 2 }) : Math.round(v).toLocaleString("en-IN");
              return (
                <div key={cr.key}>
                  <div className="flex justify-between text-sm"><span className="font-semibold">{cr.label}</span><span>{fmt(cr.left)} of {fmt(cr.total)}</span></div>
                  <div className="mt-1.5 h-2 rounded-full bg-soft">
                    <div className={`h-2 rounded-full ${cr.share < 0.25 ? "bg-amber-600" : "bg-accent"}`} style={{ width: `${Math.min(100, cr.share * 100)}%` }} />
                  </div>
                  <div className="mt-1 text-xs text-muted">{cr.resets ? "Resets on the 1st. " : ""}Counted since {niceDate(cr.since)}.</div>
                </div>
              );
            })}
            <p className="text-xs text-muted">Starting balances are set in config/console.yaml (credits). Update them when you top up.</p>
          </div>
        </Card>
      </div>
    </div>
  );
}
