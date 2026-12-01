// The table view: one row per lead, click a row to open it.
import { useRouter } from "next/navigation";
import { niceDate } from "@/lib/format";
import type { LeadCard as Lead } from "@/lib/types";

export function LeadTable({ leads }: { leads: Lead[] }) {
  const router = useRouter();
  if (!leads.length) return <p className="text-muted">No leads match.</p>;
  return (
    <div className="overflow-x-auto rounded-xl border border-line bg-white">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
          <tr>
            {["Company", "Market", "Stage", "Signal", "Signal date", "Contact", "Email", "First email", "Next"].map((h) => (
              <th key={h} className="whitespace-nowrap px-3 py-2.5 font-medium">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-soft">
          {leads.map((l) => (
            <tr key={l.id} onClick={() => router.push(`/leads/${l.id}`)} className="cursor-pointer hover:bg-soft/60">
              <td className="px-3 py-2 font-medium">{l.company_name}</td>
              <td className="px-3 py-2">{l.market}</td>
              <td className="whitespace-nowrap px-3 py-2">{l.stage}</td>
              <td className="max-w-[280px] truncate px-3 py-2 text-muted">{(l.latest_signal || "").replace(/^Hiring: /, "")}</td>
              <td className="whitespace-nowrap px-3 py-2">{niceDate(l.signal_iso)}</td>
              <td className="px-3 py-2">{l.contact_name}</td>
              <td className="px-3 py-2 font-mono text-[13px]">{l.contact_email}</td>
              <td className="whitespace-nowrap px-3 py-2">{niceDate(l.first_email_on)}</td>
              <td className="whitespace-nowrap px-3 py-2">{l.next_label ? `${l.next_label} ${l.follow_up_due ? "due" : niceDate(l.next_due)}` : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
