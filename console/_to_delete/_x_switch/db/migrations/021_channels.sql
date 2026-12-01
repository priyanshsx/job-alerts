-- 021: same as db/postgres/002_channels.sql, for the SQLite backup database
ALTER TABLE leads ADD COLUMN contact_x TEXT;
ALTER TABLE leads ADD COLUMN contact_telegram TEXT;
ALTER TABLE leads ADD COLUMN contact_discord TEXT;
ALTER TABLE leads ADD COLUMN company_x TEXT;
ALTER TABLE leads ADD COLUMN lead_meta TEXT;
ALTER TABLE site_crawls ADD COLUMN socials TEXT;
