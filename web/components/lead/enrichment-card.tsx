// Enrichment: who we found, their email and how sure we are, and what we know about the company, as chips.
// Clients whose leads come from a list (R3PLY): every email on the website with the page it was on,
// and the project's own Telegram / Discord / X links.
import { Card } from "@/components/ui/card";
import { Chip, ChipGrid } from "@/components/ui/chip";
import { ago, shortAgo } from "@/lib/format";
import type { LeadDetail } from "@/lib/types";
import { useWorkspace } from "@/lib/use-workspace";

const SOCIAL_LABEL = { telegram: "Telegram", discord: "Discord", x: "X", linktree: "Linktree" } as const;

function pagePath(url: string | null) {
  if (!url) return "";
  try { const u = new URL(url); return (u.pathname === "/" ? u.hostname : u.pathname).replace(/\/$/, ""); }
  catch { return url; }
}

const METHOD: Record<string, string> = {
  "found on site": "Website", "company format": "Company format", "common format": "Format guess",
  manual: "Added by you", website: "Website", linkedin: "From LinkedIn",
};

function StatusChip({ status }: { status: string | null }) {
  const s = (status || "").toLowerCase();
  if (s === "verified") return <Chip color="green">Verified</Chip>;
  if (s.startsWith("catch")) return <Chip color="amber" title="Not verified: this company's mail server accepts every address">Catch-all</Chip>;
  if (s.startsWith("risky")) return <Chip color="amber" title="Not verified: the email check couldn't confirm it">Risky</Chip>;
  return <Chip color="pink">{status || "Not checked"}</Chip>;
}

function Person({ name, title, email, status, method, linkedin, source }: {
  name: string | null; title: string | null; email: string | null; status: string | null;
  method: string | null; linkedin?: string | null; source?: string | null;
}) {
  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-semibold">{name || "Contact"}</span>
        {title && <Chip color="violet">{title}</Chip>}
      </div>
      {email && <div className="mt-0.5 font-mono text-[15px]">{email}</div>}
      <ChipGrid cols={3}>
        {email && <StatusChip status={status} />}
        {email && method && (
          <Chip color="cyan" href={source?.startsWith("http") ? source : null}>{METHOD[method] || method}</Chip>
        )}
        {linkedin && <Chip color="teal" href={linkedin}>LinkedIn</Chip>}
      </ChipGrid>
    </div>
  );
}

function WebsiteFindings({ lead }: { lead: LeadDetail }) {
  const crawl = lead.crawl;
  if (!lead.domain) return <ChipGrid cols={3}><Chip color="pink">No website yet</Chip></ChipGrid>;
  const socials = Object.entries(crawl?.socials || {}).flatMap(([kind, links]) =>
    (links || []).slice(0, 2).map((l) => ({ kind: kind as keyof typeof SOCIAL_LABEL, ...l })));
  return (
    <>
      <ChipGrid>
        <Chip href={`https://${lead.domain}`}>{lead.domain}</Chip>
        {crawl ? <Chip title={`${crawl.pages || 0} pages read ${ago(crawl.crawled_at)}`}>{crawl.pages || 0} pages · {shortAgo(crawl.crawled_at)}</Chip>
          : <Chip color="amber">Not read yet</Chip>}
      </ChipGrid>
      {crawl && crawl.status && crawl.status !== "ok" && (
        <p className="mt-2 text-sm text-muted">The website {crawl.status === "blocked" ? "blocks readers like ours" : "didn't load"}.</p>
      )}
      {lead.site_emails.length > 0 && (
        <>
          <p className="mt-3 text-sm text-muted">Emails on the website</p>
          <ul className="mt-1 flex flex-col gap-1">
            {lead.site_emails.slice(0, 8).map((e) => (
              <li key={e.email} className="flex items-baseline justify-between gap-3 text-sm">
                <span className="font-mono">{e.email}</span>
                {e.source_url && <a href={e.source_url} target="_blank" rel="noreferrer" className="truncate text-xs text-muted">{pagePath(e.source_url)} ↗</a>}
              </li>
            ))}
          </ul>
        </>
      )}
      {crawl && crawl.status === "ok" && !lead.site_emails.length && <p className="mt-2 text-sm text-muted">No email on the website.</p>}
      {socials.length > 0 && (
        <>
          <p className="mt-3 text-sm text-muted">The project&apos;s own channels</p>
          <ChipGrid>
            {socials.map((l) => <Chip key={l.url} color="cyan" href={l.url} title={`Linked from ${pagePath(l.source_url)}`}>{SOCIAL_LABEL[l.kind] || l.kind}</Chip>)}
          </ChipGrid>
        </>
      )}
    </>
  );
}

export function EnrichmentCard({ lead }: { lead: LeadDetail }) {
  const { ws } = useWorkspace();
  if (ws?.website_emails) {
    const best = lead.contact_email || lead.extra_email;
    return (
      <Card title="Enrichment">
        {best ? (
          <Person name={lead.contact_email ? lead.contact_name : "Team inbox"}
            title={lead.contact_email ? lead.contact_title : lead.extra_title}
            email={best} status={lead.contact_email ? lead.email_status : lead.extra_email_status} method="website" />
        ) : (
          <ChipGrid cols={3}><Chip color="pink">No email yet</Chip></ChipGrid>
        )}
        <div className="mt-4 border-t border-line pt-4"><WebsiteFindings lead={lead} /></div>
      </Card>
    );
  }
  const crawl = lead.crawl;
  const generic = lead.site_emails.filter((e) => e.is_generic).slice(0, 3);
  const named = (crawl?.people || []).filter((p) => p?.name).slice(0, 8);
  return (
    <Card title="Enrichment">
      {lead.contact_name || lead.contact_email ? (
        <Person name={lead.contact_name} title={lead.contact_title} email={lead.contact_email} status={lead.email_status}
          method={lead.email_method || lead.contact_source} linkedin={lead.contact_linkedin} source={lead.email_source} />
      ) : (
        <ChipGrid cols={3}><Chip color="pink">No contact yet</Chip></ChipGrid>
      )}
      {!lead.contact_email && lead.email_status && <p className="mt-2 text-sm text-muted">Last try: {lead.email_status}</p>}
      {lead.extra_email && (
        <div className="mt-4 border-t border-line pt-4">
          <Person name={lead.extra_name} title={lead.extra_title} email={lead.extra_email}
            status={lead.extra_email_status} method="website" />
        </div>
      )}
      {lead.domain && (
        <div className="mt-4 border-t border-line pt-4">
          <ChipGrid>
            <Chip href={`https://${lead.domain}`}>{lead.domain}</Chip>
            {lead.domain_status === "uncertain" && <Chip color="amber">Website uncertain</Chip>}
            {crawl && <Chip title={`${crawl.pages || 0} pages of their website read ${ago(crawl.crawled_at)}`}>
              {crawl.pages || 0} pages · {shortAgo(crawl.crawled_at)}</Chip>}
            {generic.map((e) => <Chip key={e.email}>{e.email}</Chip>)}
          </ChipGrid>
          {named.length > 0 && (
            <>
              <p className="mt-3 text-sm text-muted">Named on their website</p>
              <ChipGrid>
                {named.map((p) => <Chip key={p.name} color="violet" title={p.role || p.name}>{p.name}</Chip>)}
              </ChipGrid>
            </>
          )}
        </div>
      )}
    </Card>
  );
}
