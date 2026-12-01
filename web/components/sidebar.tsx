"use client";
// Sidebar: the client switcher (Vizcorn, R3PLY, Haim…) and the five sections, the current one highlighted.
// Switching reloads the app on that client's data: nothing from the last one stays on screen.
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { fetcher, switchWorkspace } from "@/lib/api";
import { useWorkspace } from "@/lib/use-workspace";

const NAV = [
  { href: "/", label: "Dashboard" },
  { href: "/leads", label: "Leads" },
  { href: "/people", label: "People" },
  { href: "/engage", label: "Engage" },
  { href: "/costs", label: "Costs" },
];

function initials(name: string) {
  return name.replace(/[^A-Za-z0-9]/g, "").slice(0, 1).toUpperCase() || "+";
}

function Switcher() {
  const { ws } = useWorkspace();
  const { data: all } = useSWR<{ name: string }[]>("/api/workspaces", fetcher);
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const close = (e: MouseEvent) => { if (box.current && !box.current.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);
  const name = ws?.name || "…";
  return (
    <div ref={box} className="relative">
      <button type="button" onClick={() => setOpen(!open)} aria-haspopup="listbox" aria-expanded={open}
        className="flex w-full items-center gap-2.5 rounded-lg px-1.5 py-1.5 text-left text-white hover:bg-side-hover/60">
        <span className="grid h-7 w-7 shrink-0 place-items-center rounded-md bg-accent text-sm font-bold">{initials(name)}</span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[16px] font-bold leading-tight">{name}</span>
          <span className="block text-xs text-side-ink">Switch client</span>
        </span>
        <span className="text-side-ink" aria-hidden>{open ? "▴" : "▾"}</span>
      </button>
      {open && (
        <ul role="listbox" className="absolute left-0 right-0 top-full z-20 mt-1.5 overflow-hidden rounded-lg border border-white/10 bg-side py-1 shadow-xl">
          {(all || []).map((w) => (
            <li key={w.name}>
              <button type="button" role="option" aria-selected={w.name === ws?.name}
                onClick={() => { setOpen(false); if (w.name !== ws?.name) switchWorkspace(w.name); }}
                className={`flex h-10 w-full items-center gap-2.5 px-3 text-left text-sm ${
                  w.name === ws?.name ? "bg-side-hover text-white" : "text-side-ink hover:bg-side-hover/60"}`}>
                <span className="grid h-6 w-6 place-items-center rounded-md bg-white/10 text-xs font-bold text-white">{initials(w.name)}</span>
                <span className="flex-1">{w.name}</span>
                {w.name === ws?.name && <span aria-hidden>✓</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function Sidebar() {
  const path = usePathname();
  return (
    <aside className="sticky top-0 flex h-screen w-56 shrink-0 flex-col gap-6 bg-side px-3.5 py-5 text-side-ink">
      <Switcher />
      <nav className="flex flex-col gap-0.5 text-sm">
        {NAV.map((item) => {
          const active = item.href === "/" ? path === "/" : path.startsWith(item.href);
          return (
            <Link key={item.href} href={item.href}
              className={`flex h-10 items-center rounded-lg px-2.5 no-underline ${
                active ? "bg-side-hover text-white" : "text-side-ink hover:bg-side-hover/60"}`}>
              {item.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
