"use client";
// Contact: the person from LinkedIn, the company name (filled in by the engine, correct it if wrong),
// and "Run enrichment" (website, email, check, company news, drafts), which runs in the background.
// Clients whose leads come from a list (R3PLY): the person's handles on each channel, and the website,
// which "Read website" goes through for emails.
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Field } from "@/components/ui/field";
import { api } from "@/lib/api";
import type { LeadDetail } from "@/lib/types";
import { useJob } from "@/lib/use-job";
import { useWorkspace } from "@/lib/use-workspace";

export function ContactBox({ lead, refresh }: { lead: LeadDetail; refresh: () => void }) {
  const initial = () => ({
    name: lead.contact_name || "", linkedin: lead.contact_linkedin || "", company: lead.company_name || "",
    title: lead.contact_title || "", website: lead.domain || "",
    contact_x: lead.contact_x || "", contact_telegram: lead.contact_telegram || "",
    contact_discord: lead.contact_discord || "", company_x: lead.company_x || "",
  });
  const { ws } = useWorkspace();
  const [form, setForm] = useState(initial);
  const [saved, setSaved] = useState<string | null>(null);
  const job = useJob(() => refresh());
  useEffect(() => setForm(initial()), [lead.id, lead.contact_name, lead.company_name, lead.domain, // eslint-disable-line
    lead.contact_x, lead.contact_telegram, lead.contact_discord, lead.company_x]);

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [key]: e.target.value });
  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    const { result } = await api.patch<{ result: string }>(`/api/leads/${lead.id}/contact`, form);
    setSaved(result === "saved" ? "Contact saved." : result === "nothing changed" ? "Nothing changed." : result);
    refresh();
  };

  const result = (
    <>
      {saved && !job.job && <p className="mt-2 text-sm text-muted">{saved}</p>}
      {job.job?.status === "done" && job.job.result?.map((line) => (
        <p key={line} className="mt-2 text-sm text-muted">{line.split(": ").slice(1).join(": ") || line}</p>
      ))}
      {job.job?.status === "failed" && <p className="mt-2 text-sm text-red-700">Enrichment stopped: {job.job.error}</p>}
      {job.error && <p className="mt-2 text-sm text-red-700">{job.error}</p>}
    </>
  );

  if (ws?.website_emails) {
    const unsavedSite = form.website.trim() !== (lead.domain || "");
    return (
      <Card title="Contact">
        <p className="mb-3 text-sm text-muted">Add the website, save, then read it for emails. Handles you find on X or with Grok go here too.</p>
        <form onSubmit={save} className="flex flex-col gap-3">
          <Field label="Website" value={form.website} onChange={set("website")} placeholder="e.g. definitive.fi"
            hint="The project's own site. Others from the same project on the list get it too." />
          <div className="grid grid-cols-2 gap-3">
            <Field label="Person" value={form.name} onChange={set("name")} placeholder="@handle or name" />
            <Field label="Role" value={form.title} onChange={set("title")} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Telegram" value={form.contact_telegram} onChange={set("contact_telegram")} placeholder="@handle" />
            <Field label="Discord" value={form.contact_discord} onChange={set("contact_discord")} placeholder="username" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="X profile" value={form.contact_x} onChange={set("contact_x")} placeholder="https://x.com/…" />
            <Field label="LinkedIn (optional)" value={form.linkedin} onChange={set("linkedin")} placeholder="https://www.linkedin.com/in/…" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Project" value={form.company} onChange={set("company")} />
            <Field label="Project X" value={form.company_x} onChange={set("company_x")} placeholder="https://x.com/…" />
          </div>
          <Button type="submit">Save</Button>
        </form>
        <Button variant="primary" className="mt-2 w-full" disabled={job.busy || !lead.domain || unsavedSite}
          title={!lead.domain ? "Add the website and save first" : unsavedSite ? "Save the new website first" : undefined}
          onClick={() => job.start("/api/leads/enrich", { lead_ids: [lead.id] })}>
          {job.busy ? job.job?.progress || "Reading the website…"
            : lead.crawl ? "Read website again" : "Read website for emails"}
        </Button>
        {result}
      </Card>
    );
  }

  return (
    <Card title="Contact">
      <p className="mb-3 text-sm text-muted">Paste the person from LinkedIn, check the company name, then run enrichment to find their email.</p>
      <form onSubmit={save} className="flex flex-col gap-3">
        <Field label="Name" value={form.name} onChange={set("name")} />
        <Field label="LinkedIn profile" value={form.linkedin} onChange={set("linkedin")} placeholder="https://www.linkedin.com/in/…" />
        <Field label="Company name" value={form.company} onChange={set("company")} hint="Filled in by the engine. Correct it if it's wrong." />
        <div className="grid grid-cols-2 gap-3">
          <Field label="Title (optional)" value={form.title} onChange={set("title")} />
          <Field label="Website (optional)" value={form.website} onChange={set("website")} hint="Only if the engine has the wrong website." />
        </div>
        <Button type="submit">Save contact</Button>
      </form>
      <Button variant="primary" className="mt-2 w-full" disabled={job.busy}
        onClick={() => job.start("/api/leads/enrich", { lead_ids: [lead.id] })}>
        {job.busy ? job.job?.progress || "Enriching…" : lead.contact_email ? "Run enrichment again" : "Run enrichment"}
      </Button>
      {result}
    </Card>
  );
}
