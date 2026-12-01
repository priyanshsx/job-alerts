// What GET /api/dashboard returns.
export interface Dashboard {
  markets: string[];
  last_run: { job_search: string | null; new_postings_7d: number; enrichment: string | null; enrich_waiting: number;
              people: string | null; posts: string | null };
  pending: { ready_to_email: number; follow_ups_due: number; replies: number; need_contact: number; posts_to_engage: number;
             need_website: number; leads_total: number };
  sent_today: { campaign: string; sent: number; target: number }[];
  by_stage: { stage: string; label: string; leads: number }[];
  this_month: { new_leads: number; emails_found: number; emails_sent: number; spent_inr: number };
}
