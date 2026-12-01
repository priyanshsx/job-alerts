"use client";
// People: decision-makers at hiring companies worth a LinkedIn connection, as cards.
// Status tabs across the top (to connect → requested → connected → conversation, plus skipped);
// each card has the next step as one button. You connect by hand on LinkedIn.
import { Suspense, useState } from "react";
import useSWR from "swr";
import { Button } from "@/components/ui/button";
import { api, fetcher } from "@/lib/api";
import { ago } from "@/lib/format";
import type { Person, PersonStatus } from "@/lib/types-pages";
import { useFilters } from "@/lib/use-filters";

const STAGES: { key: PersonStatus; label: string; next?: { to: PersonStatus; label: string } }[] = [
  { key: "to connect", label: "To connect", next: { to: "requested", label: "I sent a request" } },
  { key: "requested", label: "Requested", next: { to: "connected", label: "They accepted" } },
  { key: "connected", label: "Connected", next: { to: "conversation", label: "We're talking" } },
  { key: "conversation", label: "Conversation" },
  { key: "skip", label: "Skipped" },
];
const SOURCES: Record<string, string> = {
  title_search: "Role search", job_alerts_company: "Hiring company", lead_contact: "Contact for a lead",
  requester: "Asked for help", manual_lookup: "Added by you",
};
const AVATAR = ["#0b5d63", "#1f4e8c", "#7c3aed", "#b45309", "#0f766e", "#be185d"];

function initials(name: string | null) {
  const parts = (name || "?").replace(/[^\p{L}\s-]/gu, "").trim().split(/\s+/);
  return ((parts[0]?.[0] || "?") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

function PersonCard({ p, onSave }: { p: Person; onSave: (changes: { status?: PersonStatus; note?: string }) => void }) {
  const [noteOpen, setNoteOpen] = useState(false);
  const [note, setNote] = useState(p.note || "");
  const status = (p.connection_status || "to connect") as PersonStatus;
  const stage = STAGES.find((s) => s.key === status)!;
  const color = AVATAR[(p.id || 0) % AVATAR.length];
  return (
    <div className="flex flex-col rounded-xl border border-line bg-white p-4">
      <div className="flex items-start gap-3">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full text-sm font-semibold text-white" style={{ background: color }}>
          {initials(p.full_name)}
        </span>
        <div className="min-w-0 flex-1">
          <div className="truncate font-semibold">{p.full_name || "Name not shown"}</div>
          <div className="line-clamp-2 text-[13px] text-ink">{p.title}</div>
          <div className="mt-0.5 truncate text-[13px] text-muted">{[p.company_name, p.location].filter(Boolean).join(" · ")}</div>
        </div>
        {p.linkedin_url && (
          <a href={p.linkedin_url} target="_blank" rel="noreferrer" className="chip chip-teal shrink-0">LinkedIn ↗</a>
        )}
      </div>
      {p.reason && <p className="mt-3 line-clamp-3 text-[13px] text-muted">{p.reason}</p>}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {p.source && <span className="chip chip-grey">{SOURCES[p.source] || p.source}</span>}
        {p.email && <span className={`chip ${p.email_status === "verified" ? "chip-green" : "chip-amber"}`}>Email {p.email_status === "verified" ? "verified" : "found"}</span>}
        <span className="chip chip-grey">Found {ago(p.created_at)}</span>
      </div>
      {p.note && !noteOpen && <p className="mt-2 rounded-lg bg-soft px-3 py-2 text-[13px]">{p.note}</p>}
      {noteOpen && (
        <div className="mt-2 flex gap-2">
          <input autoFocus value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. met at a trade fair"
            className="h-9 flex-1 rounded-lg border border-line px-3 text-sm outline-none focus:border-accent" />
          <Button onClick={() => { onSave({ note }); setNoteOpen(false); }}>Save</Button>
        </div>
      )}
      <div className="mt-auto flex items-center gap-2 pt-3">
        {stage.next
          ? <Button variant="primary" className="flex-1" onClick={() => onSave({ status: stage.next!.to })}>{stage.next.label}</Button>
          : <span className="flex-1 text-sm text-muted">{status === "skip" ? "Skipped" : "In conversation"}</span>}
        <Button variant="ghost" onClick={() => setNoteOpen(!noteOpen)}>{p.note ? "Edit note" : "Add note"}</Button>
        {status === "skip"
          ? <Button variant="ghost" onClick={() => onSave({ status: "to connect" })}>Restore</Button>
          : <Button variant="ghost" onClick={() => onSave({ status: "skip" })}>Skip</Button>}
      </div>
    </div>
  );
}

function People() {
  const f = useFilters();
  const tab = (f.get("status") || "to connect") as PersonStatus;
  const q = f.get("q").toLowerCase();
  const { data, error, mutate } = useSWR<Person[]>("/api/people", fetcher);
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  if (!data) return <p className="text-muted">Loading…</p>;

  const statusOf = (p: Person) => (p.connection_status || "to connect") as PersonStatus;
  const save = async (p: Person, changes: { status?: PersonStatus; note?: string }) => {
    mutate(data.map((x) => (x.id === p.id ? { ...x, ...(changes.status && { connection_status: changes.status }),
      ...(changes.note !== undefined && { note: changes.note }) } : x)), { revalidate: false });
    try { await api.patch(`/api/people/${p.id}`, changes); } catch { mutate(); }
  };
  const shown = data.filter((p) => statusOf(p) === tab &&
    (!q || [p.full_name, p.title, p.company_name, p.location].join(" ").toLowerCase().includes(q)));

  return (
    <div className="mx-auto max-w-[1400px]">
      <h1 className="text-3xl font-bold">People</h1>
      <p className="mt-1 text-sm text-muted">Decision-makers at hiring companies worth a LinkedIn connection. You connect by hand, then move them along here.</p>

      <div className="mt-5 grid grid-cols-5 overflow-hidden rounded-xl border border-line bg-white">
        {STAGES.map((s, i) => {
          const n = data.filter((p) => statusOf(p) === s.key).length;
          const active = s.key === tab;
          return (
            <button key={s.key} onClick={() => f.set({ status: s.key === "to connect" ? null : s.key })}
              className={`flex flex-col items-start px-4 py-3 text-left ${i ? "border-l border-line" : ""} ${active ? "bg-accent-soft" : "hover:bg-soft"}`}>
              <span className={`text-sm ${active ? "font-semibold text-accent" : "text-muted"}`}>{s.label}</span>
              <span className={`text-2xl font-bold ${active ? "text-accent" : ""}`}>{n}</span>
            </button>
          );
        })}
      </div>

      <div className="mt-4 flex items-center gap-2">
        <input defaultValue={f.get("q")} onChange={(e) => f.set({ q: e.target.value })} placeholder="Search name, title, company or place"
          className="h-9 w-80 rounded-lg border border-line bg-white px-3 text-sm outline-none focus:border-accent" />
        <span className="text-sm text-muted">{shown.length} shown</span>
      </div>

      {!shown.length ? <p className="mt-6 text-muted">Nobody here.</p> : (
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {shown.map((p) => <PersonCard key={p.id} p={p} onSave={(c) => save(p, c)} />)}
        </div>
      )}
    </div>
  );
}

export default function PeoplePage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><People /></Suspense>;
}
