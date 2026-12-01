-- 020: email drafts written from each lead's enrichment details (job post, contact, research notes)
-- One row per lead and step: first, follow_up_1, follow_up_2, check_in. The team edits them in the
-- console, sends from their own mailbox and marks them sent there.
CREATE TABLE IF NOT EXISTS email_drafts (
  id INTEGER PRIMARY KEY,
  client_id INTEGER NOT NULL REFERENCES clients(id),
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  step TEXT NOT NULL,              -- first, follow_up_1, follow_up_2, check_in
  to_email TEXT,
  subject TEXT,                    -- empty for follow-ups: they go in the same thread
  body TEXT NOT NULL,              -- greeting to signature, ready to paste
  edited INTEGER DEFAULT 0,        -- 1 = changed by hand (a new draft never overwrites it)
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  UNIQUE (lead_id, step)
);
CREATE INDEX IF NOT EXISTS idx_email_drafts_lead ON email_drafts(lead_id);
