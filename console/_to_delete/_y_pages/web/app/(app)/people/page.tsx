"use client";
// People: decision-makers at hiring companies worth a LinkedIn connection. You connect by hand, then set
// the status here (to connect → requested → connected → conversation, or skip).
import { Suspense, useState } from "react";
import useSWR from "swr";
import { api, fetcher } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { Person, PersonStatus } from "@/lib/types-pages";
import { useFilters } from "@/lib/use-filters";

const STATUSES: PersonStatus[] = ["to connect", "requested", "connected", "conversation", "skip"];
const STATUS_CHIP: Record<PersonStatus, string> = {
  "to connect": "chip-grey", requested: "chip-amber", connected: "chip-green", conversation: "chip-teal", skip: "chip-pink",
};

function PersonRow({ p, onSaved }: { p: Person; onSaved: () => void }) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState(p.note || "");
  const status = (p.connection_status || "to connect") as PersonStatus;
  const save = async (changes: { status?: PersonStatus; note?: string }) => {
    await api.patch(`/api/people/${p.id}`, changes);
    onSaved();
  };
  return (
    <>
      <tr onClick={() => setOpen(!open)} className="cursor-pointer hover:bg-soft/60">
        <td className="px-3 py-2.5 font-medium">{p.full_name || "—"}</td>
        <td className="max-w-[260px] truncate px-3 py-2.5">{p.title}</td>
        <td className="px-3 py-2.5">{p.company_name}</td>
        <td className="px-3 py-2.5 text-muted">{p.location}</td>
        <td className="px-3 py-2.5"><span className={`chip ${STATUS_CHIP[status]}`}>{status}</span></td>
        <td className="px-3 py-2.5" onClick={(e) => e.stopPropagation()}>
          {p.linkedin_url && <a href={p.linkedin_url} target="_blank" rel="noreferrer" className="chip chip-teal">LinkedIn ↗</a>}
        </td>
        <td className="whitespace-nowrap px-3 py-2.5 text-muted">{niceDate(p.created_at)}</td>
      </tr>
      {open && (
        <tr className="bg-soft/40">
          <td colSpan={7} className="px-3 py-3">
            <p className="text-sm"><span className="text-muted">Why connect: </span>{p.reason || "—"}</p>
            {p.email && <p className="mt-1 text-sm"><span className="text-muted">Email: </span><span className="font-mono">{p.email}</span> ({p.email_status})</p>}
            <div className="mt-3 flex flex-wrap items-center gap-1.5">
              <span className="mr-1 text-sm text-muted">Status:</span>
              {STATUSES.map((s) => (
                <button key={s} onClick={() => save({ status: s })}
                  className={`h-8 rounded-full border px-3 text-sm ${s === status ? "border-accent bg-accent-soft text-accent" : "border-line bg-white hover:bg-soft"}`}>
                  {s}
                </button>
              ))}
            </div>
            <div className="mt-3 flex gap-2">
              <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note (e.g. met at an event)"
                className="h-9 flex-1 rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-accent" />
              <button onClick={() => save({ note })} disabled={note === (p.note || "")}
                className="h-9 rounded-lg border border-line bg-white px-3.5 text-sm hover:bg-soft disabled:opacity-50">Save note</button>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function People() {
  const f = useFilters();
  const q = f.get("q").toLowerCase(), status = f.get("status");
  const { data, error, mutate } = useSWR<Person[]>("/api/people", fetcher);
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  const people = (data || []).filter((p) =>
    (!status || (p.connection_status || "to connect") === status) &&
    (!q || [p.full_name, p.title, p.company_name].join(" ").toLowerCase().includes(q)));

  return (
    <div className="mx-auto max-w-[1300px]">
      <h1 className="text-3xl font-bold">People</h1>
      <p className="mt-1 text-sm text-muted">People at hiring companies worth a LinkedIn connection. You connect by hand; click a row to set the status.</p>
      <div className="mt-5 flex flex-wrap items-center gap-2">
        <input defaultValue={f.get("q")} onChange={(e) => f.set({ q: e.target.value })} placeholder="Search name, title or company"
          className="h-9 w-72 rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-accent" />
        <select value={status} onChange={(e) => f.set({ status: e.target.value })}
          className="h-9 rounded-lg border border-line bg-white px-2.5 text-sm outline-none">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <span className="text-sm text-muted">{data ? `${people.length} people` : ""}</span>
      </div>
      {!data ? <p className="mt-5 text-muted">Loading…</p> : (
        <div className="mt-5 overflow-x-auto rounded-xl border border-line bg-white">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
              <tr>{["Name", "Title", "Company", "Location", "Status", "", "Found on"].map((h, i) => (
                <th key={i} className="px-3 py-2.5 font-medium">{h}</th>))}</tr>
            </thead>
            <tbody className="divide-y divide-soft">
              {people.map((p) => <PersonRow key={p.id} p={p} onSaved={() => mutate()} />)}
            </tbody>
          </table>
          {!people.length && <p className="p-4 text-muted">No people match.</p>}
        </div>
      )}
    </div>
  );
}

export default function PeoplePage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><People /></Suspense>;
}
