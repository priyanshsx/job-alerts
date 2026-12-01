"use client";
// Market filter: All markets, then each market from the workspace (DACH, EU, US, IN, APAC).
export function MarketChips({ markets, value, onChange }:
  { markets: string[]; value: string; onChange: (market: string) => void }) {
  if (!markets.length) return null;                 // a workspace without markets (e.g. a client's list)
  const options = ["All markets", ...markets];
  const current = value || "All markets";
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map((m) => (
        <button key={m} onClick={() => onChange(m === "All markets" ? "" : m)}
          className={`h-8 rounded-full border px-3.5 text-sm ${m === current
            ? "border-accent bg-accent-soft font-medium text-accent" : "border-line bg-white text-ink hover:bg-soft"}`}>
          {m}
        </button>
      ))}
    </div>
  );
}
