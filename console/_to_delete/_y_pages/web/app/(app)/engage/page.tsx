"use client";
// Engage: posts worth a comment this week, each with a suggested angle. Comment by hand on the platform,
// then mark the post done (or skip it). Done and skipped posts can be undone.
import { Suspense, useState } from "react";
import useSWR from "swr";
import { Button, LinkButton } from "@/components/ui/button";
import { Tabs } from "@/components/ui/tabs";
import { api, fetcher } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { Post } from "@/lib/types-pages";

const PLATFORMS: Record<string, string> = { linkedin: "LinkedIn", sap_community: "SAP Community", reddit: "Reddit", x: "X" };
type Tab = "todo" | "questions" | "pain" | "done" | "skipped";
const SHOW = 40;

function PostCard({ p, onChange }: { p: Post; onChange: () => void }) {
  const [busy, setBusy] = useState(false);
  const mark = async (action: "done" | "skipped" | null) => {
    setBusy(true);
    try { await api.post(`/api/engage/${p.item_id}`, { action }); onChange(); } finally { setBusy(false); }
  };
  const text = (p.text || "").trim();
  return (
    <div className="flex flex-col rounded-xl border border-line bg-white p-4">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-semibold">{p.author_name || p.author_handle || "Unknown author"}</span>
        <span className="text-muted">· {PLATFORMS[p.platform] || p.platform} · {niceDate(p.posted_at || p.created_at)}</span>
        {p.kind && <span className={`chip ${p.kind === "Question" ? "chip-cyan" : "chip-violet"}`}>{p.kind}</span>}
      </div>
      <p className="mt-2 whitespace-pre-line text-sm leading-relaxed">{text.length > 420 ? `${text.slice(0, 420)}…` : text}</p>
      {p.comment_angle && (
        <p className="mt-3 rounded-lg bg-accent-soft px-3 py-2 text-sm"><span className="font-semibold text-accent">Angle: </span>{p.comment_angle}</p>
      )}
      <div className="mt-auto grid grid-cols-3 gap-2 pt-3">
        <LinkButton href={p.url}>Open post</LinkButton>
        {p.action ? (
          <Button disabled={busy} onClick={() => mark(null)}>Undo</Button>
        ) : (
          <>
            <Button variant="primary" disabled={busy} onClick={() => mark("done")}>Mark done</Button>
            <Button disabled={busy} onClick={() => mark("skipped")}>Skip</Button>
          </>
        )}
      </div>
    </div>
  );
}

function Engage() {
  const [tab, setTab] = useState<Tab>("todo");
  const { data, error, mutate } = useSWR<Post[]>("/api/engage", fetcher);
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  const posts = data || [];
  const todo = posts.filter((p) => !p.action);
  const groups: Record<Tab, Post[]> = {
    todo, questions: todo.filter((p) => p.kind === "Question"), pain: todo.filter((p) => p.kind === "Pain point"),
    done: posts.filter((p) => p.action === "done"), skipped: posts.filter((p) => p.action === "skipped"),
  };
  const shown = groups[tab];
  return (
    <div className="mx-auto max-w-[1300px]">
      <h1 className="text-3xl font-bold">Engage</h1>
      <p className="mt-1 text-sm text-muted">Posts worth a comment this week. Comment by hand, then mark them done.</p>
      <div className="mt-5">
        <Tabs<Tab> active={tab} onChange={setTab} tabs={[
          { key: "todo", label: `To do (${todo.length})` }, { key: "questions", label: `Questions (${groups.questions.length})` },
          { key: "pain", label: `Pain points (${groups.pain.length})` }, { key: "done", label: `Done (${groups.done.length})` },
          { key: "skipped", label: `Skipped (${groups.skipped.length})` }]} />
      </div>
      {!data ? <p className="text-muted">Loading…</p> : !shown.length ? <p className="text-muted">Nothing here.</p> : (
        <>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {shown.slice(0, SHOW).map((p) => <PostCard key={p.item_id} p={p} onChange={() => mutate()} />)}
          </div>
          {shown.length > SHOW && <p className="mt-3 text-sm text-muted">Showing {SHOW} of {shown.length}.</p>}
        </>
      )}
    </div>
  );
}

export default function EngagePage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><Engage /></Suspense>;
}
