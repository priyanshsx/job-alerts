-- 002: channels beyond email, for clients whose outreach runs on Telegram, X and Discord too (R3PLY).
--   leads.contact_x / contact_telegram / contact_discord: the person's handles (typed in the app or imported)
--   leads.company_x: the project's own X account
--   leads.lead_meta: anything else an import brought (JSON), e.g. batch, fit, the person's followers
--   site_crawls.socials: the project's own Telegram / Discord / X links found on its website (JSON)
ALTER TABLE jobs.leads ADD COLUMN IF NOT EXISTS contact_x TEXT;
ALTER TABLE jobs.leads ADD COLUMN IF NOT EXISTS contact_telegram TEXT;
ALTER TABLE jobs.leads ADD COLUMN IF NOT EXISTS contact_discord TEXT;
ALTER TABLE jobs.leads ADD COLUMN IF NOT EXISTS company_x TEXT;
ALTER TABLE jobs.leads ADD COLUMN IF NOT EXISTS lead_meta TEXT;
ALTER TABLE jobs.site_crawls ADD COLUMN IF NOT EXISTS socials TEXT;
