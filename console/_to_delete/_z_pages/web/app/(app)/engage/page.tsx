"use client";
// Engage: posts worth a comment this week, as a board. To do → Done (you commented) or Skipped.
// "Mark done" and "Skip" move the card at once; "Undo" moves it back to To do.
import { Suspense, useState } from "react";
import useSWR from "swr";
import { Button, LinkButton } from "@/components/ui/button";
import { api, fetcher } from "@/lib/api";
import { niceDate } from "@/lib/format";
import type { Post } from "@/lib/types-pages";

const PLATFORMS: Record<string, string> = { linkedin: "LinkedIn", sap_community: "SAP Community", reddit: "Reddit", x: "X" };
type Filter = "all" | "Question" | "Pain point";
const PER_COLUMN = 15;

function PostCard({ p, onMark }: { p: Post; onMark: (action: Post["action"]) => void }) {
  const [more, setMore] = useState(false);
  const text = (p.text || "").trim();
  const short = text.length > 260 && !more;
  return (
    <div className={`rounded-xl border bg-white p-3.5 ${p.action === "done" ? "border-[#bef264]" : "border-line"}`}>
      <div className="flex flex-wrap items-center gap-1.5 text-[13px]">
        <span className="font-semibold">{p.author_name || p.author_handle || "Unknown author"}</span>
        <span className="text-muted">· {PLATFORMS[p.platform] || p.platform} · {niceDate(p.posted_at || p.created_at)}</span>
        {p.kind && <span className={`chip ${p.kind === "Question" ? "chip-cyan" : "chip-violet"}`}>{p.kind}</span>}
      </div>
      <p className="mt-2 whitespace-pre-line text-[13.5px] leading-relaxed">
        {short ? `${text.slice(0, 260)}…` : text}
        {text.length > 260 && (
          <button onClick={() => setMore(!more)} className="ml-1 text-accent">{more ? "less" : "more"}</button>
        )}
      </p>
      {p.comment_angle && !p.action && (
        <p className="mt-2.5 rounded-lg bg-accent-soft px-3 py-2 text-[13px]"><span className="font-semibold text-accent">Angle: </span>{p.comment_angle}</p>
      )}
      <div className={`mt-3 grid gap-2 ${p.action ? "grid-cols-2" : "grid-cols-3"}`}>
        <LinkButton href={p.url}>Open post</LinkButton>
        {p.action ? (
          <Button onClick={() => onMark(null)}>Undo</Button>
        ) : (
          <>
            <Button variant="primary" onClick={() => onMark("done")}>Mark done</Button>
            <Button onClick={() => onMark("skipped")}>Skip</Button>
          </>
        )}
      </div>
    </div>
  );
}

function Column({ title, rule, posts, onMark }:
  { title: string; rule: string; posts: Post[]; onMark: (p: Post, a: Post["action"]) => void }) {
  const [limit, setLimit] = useState(PER_COLUMN);
  return (
    <div className="flex min-w-0 flex-col gap-2.5">
      <div>
        <div className="font-semibold">{title} <span className="font-normal text-muted">· {posts.length}</span></div>
        <p className="mt-0.5 text-xs text-muted">{rule}</p>
      </div>
      {posts.slice(0, limit).map((p) => <PostCard key={p.item_id} p={p} onMark={(a) => onMark(p, a)} />)}
      {!posts.length && <p className="rounded-xl border border-dashed border-line p-4 text-center text-sm text-muted">Nothing here yet.</p>}
      {posts.length > limit && <Button onClick={() => setLimit(limit + PER_COLUMN)}>Show {Math.min(PER_COLUMN, posts.length - limit)} more</Button>}
    </div>
  );
}

function Engage() {
  const [filter, setFilter] = useState<Filter>("all");
  const { data, error, mutate } = useSWR<Post[]>("/api/engage", fetcher);
  if (error) return <p className="text-muted">Couldn&apos;t reach the API: {error.message}. Is it running on port 8000?</p>;
  if (!data) return <p className="text-muted">Loading…</p>;

  // move the card straight away, then save; if saving fails, reload the real state
  const mark = async (post: Post, action: Post["action"]) => {
    const moved = data.map((p) => (p.item_id === post.item_id ? { ...p, action } : p));
    mutate(moved, { revalidate: false });
    try { await api.post(`/api/engage/${post.item_id}`, { action }); } catch { mutate(); }
  };
  const shown = data.filter((p) => filter === "all" || p.kind === filter);
  const count = (k: Filter) => data.filter((p) => !p.action && (k === "all" || p.kind === k)).length;

  return (
    <div className="mx-auto max-w-[1500px]">
      <h1 className="text-3xl font-bold">Engage</h1>
      <p className="mt-1 text-sm text-muted">Posts worth a comment this week. Comment by hand on the platform, then mark them done.</p>
      <div className="mt-5 flex flex-wrap gap-1.5">
        {([["all", "All posts"], ["Question", "Questions"], ["Pain point", "Pain points"]] as [Filter, string][]).map(([k, label]) => (
          <button key={k} onClick={() => setFilter(k)}
            className={`h-8 rounded-full border px-3.5 text-sm ${filter === k ? "border-accent bg-accent-soft font-medium text-accent" : "border-line bg-white hover:bg-soft"}`}>
            {label} <span className="text-muted">({count(k)})</span>
          </button>
        ))}
      </div>
      <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-[2fr_1fr_1fr]">
        <Column title="To do" rule="Open the post, leave a comment, then mark it done." onMark={mark}
          posts={shown.filter((p) => !p.action)} />
        <Column title="Done" rule="You commented on these." onMark={mark}
          posts={shown.filter((p) => p.action === "done")} />
        <Column title="Skipped" rule="Not worth a comment." onMark={mark}
          posts={shown.filter((p) => p.action === "skipped")} />
      </div>
    </div>
  );
}

export default function EngagePage() {
  return <Suspense fallback={<p className="text-muted">Loading…</p>}><Engage /></Suspense>;
}
