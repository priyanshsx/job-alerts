"use client";
// Simple tabs: a row of labels, the active one underlined in teal.
export function Tabs<T extends string>({ tabs, active, onChange }:
  { tabs: { key: T; label: string }[]; active: T; onChange: (key: T) => void }) {
  return (
    <div className="mb-4 flex gap-5 border-b border-line text-sm">
      {tabs.map((t) => (
        <button key={t.key} onClick={() => onChange(t.key)}
          className={`-mb-px border-b-2 pb-2 ${t.key === active ? "border-accent text-accent" : "border-transparent text-ink hover:text-accent"}`}>
          {t.label}
        </button>
      ))}
    </div>
  );
}
