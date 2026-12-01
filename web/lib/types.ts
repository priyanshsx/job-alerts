// The shapes the API returns (see http://localhost:8000/docs).

export type Stage = "Raw Lead" | "Enriched Lead" | "Sent" | "Follow-up" | "Replied" | "Not a fit";
export type Step = "first" | "follow_up_1" | "follow_up_2" | "check_in";

export interface WorkspaceInfo {
  id: number;
  name: string;
  markets: string[];
  stages: Stage[];
  stage_columns: Record<string, string>;
  campaigns: { id: number; name: string }[];
  channels: string[];                              // e.g. Email, Telegram, X, Discord
  follow_ups: { first: number; second: number; check_in: number };
  website_emails: boolean;                         // leads from a list: enrichment only reads the website
}

export interface LeadCard {
  id: number;
  company_name: string;
  market: string;
  country: string | null;
  stage: Stage;
  latest_signal: string | null;
  signal_iso: string;
  priority: number | null;
  contact_name: string | null;
  contact_title: string | null;
  contact_email: string | null;
  email_status: string | null;
  domain: string | null;
  first_email_on: string | null;
  follow_ups_on: string[];
  emails_sent: number;
  next_label: string | null;
  next_due: string | null;
  follow_up_due: boolean;
  campaign: string | null;
  extra_email: string | null;
  contact_x: string | null;
  contact_telegram: string | null;
  auto_send: boolean;
  outreach_state: string | null;                   // automatic sender: drafted, approved, sent, followed_up, replied
}

export interface AutoSend {
  sender: string; daily_limit: number; send_hours: [number, number]; follow_up_after_days: number;
  send_to_risky: boolean;
}

export interface LeadEvent {
  id: number;
  event: string;
  note: string | null;
  created_at: string;
  happened_on: string | null;
}

export interface Draft {
  step: Step;
  to_email: string | null;
  subject: string | null;
  body: string;
  edited: number;
}

export interface Posting {
  title: string;
  location: string | null;
  posted_at: string | null;
  url: string;
  reason: string | null;
}

export interface SitePerson { name: string; role?: string | null; source_url?: string | null; kind?: string }

export interface ResearchNote {
  event: string;
  label: string;
  points: number;
  snippet: string | null;
  url: string;
  title: string | null;
  published_at: string;
}

export interface LeadDetail extends LeadCard {
  links: string | null;
  contact_linkedin: string | null;
  contact_source: string | null;
  email_method: string | null;
  email_source: string | null;
  domain_status: string | null;
  extra_name: string | null;
  extra_title: string | null;
  extra_email_status: string | null;
  contact_discord: string | null;
  company_x: string | null;
  meta: Record<string, string>;
  enrich_attempts: number | null;
  created_at: string;
  events: LeadEvent[];
  outreach: Record<string, string | null>;
  auto_settings: AutoSend | null;                  // the engine sends this client's emails (e.g. Bacon)
  postings: Posting[];
  crawl: {
    pages: number | null; crawled_at: string | null; status: string | null; people: SitePerson[];
    socials: Partial<Record<"telegram" | "discord" | "x" | "linktree", { url: string; source_url: string }[]>>;
  } | null;
  site_emails: { email: string; name: string | null; is_generic: number; source_url: string | null }[];
  research: ResearchNote[];
  research_run: { status: string; pages_read: number; ran_at: string; next_at: string } | null;
  drafts: Partial<Record<Step, Draft>>;
  next_step: Step | null;
}

export interface Job {
  id: number;
  kind: string;
  status: "queued" | "running" | "done" | "failed";
  progress: string | null;
  result: string[] | null;
  error: string | null;
}
