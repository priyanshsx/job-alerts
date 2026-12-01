// What the People, Engage and Costs endpoints return.

export type PersonStatus = "to connect" | "requested" | "connected" | "conversation" | "skip";

export interface Person {
  id: number;
  full_name: string | null;
  title: string | null;
  company_name: string | null;
  location: string | null;
  linkedin_url: string | null;
  reason: string | null;
  source: string | null;
  connection_status: PersonStatus | null;
  note: string | null;
  email: string | null;
  email_status: string | null;
  created_at: string | null;
}

export interface Post {
  item_id: number;
  week: string;
  platform: string;
  url: string;
  author_name: string | null;
  author_handle: string | null;
  text: string | null;
  posted_at: string | null;
  created_at: string | null;
  pillar: string | null;
  comment_angle: string | null;
  action: "done" | "skipped" | null;
  kind: "Question" | "Pain point" | null;
}

export interface Credit {
  key: string; label: string; total: number; used: number; left: number; share: number; since: string; resets: boolean;
}

export interface Costs {
  total_inr: number;
  this_month_inr: number;
  since: string | null;
  leads: number;
  per_lead: { avg: number; max: number; min: number; max_lead: string | null; min_lead: string | null };
  by_month: ({ month: string } & Record<string, number | string>)[];
  by_what: { what: string; inr: number }[];
  credits: Credit[];
}
