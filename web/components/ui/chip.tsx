// Small coloured labels, and an even grid to lay them out in.
export type ChipColor = "green" | "cyan" | "pink" | "amber" | "violet" | "grey" | "teal";

export function Chip({ color = "grey", href, title, children }:
  { color?: ChipColor; href?: string | null; title?: string; children: React.ReactNode }) {
  const cls = `chip chip-${color}`;
  if (href) {
    return <a className={cls} href={href} target="_blank" rel="noreferrer" title={title}>{children} ↗</a>;
  }
  return <span className={cls} title={title}>{children}</span>;
}

export function ChipGrid({ cols = 2, children }: { cols?: 2 | 3; children: React.ReactNode }) {
  return <div className={`mt-2 grid gap-1.5 ${cols === 3 ? "grid-cols-3" : "grid-cols-2"} [&>*]:w-full`}>{children}</div>;
}
