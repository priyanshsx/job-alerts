# haim_console web app

Next.js front end. Talks only to the API (job-alerts-repo/api).

## Setup (once)
    cd web
    npm install
    cp .env.example .env.local        # API address, default http://localhost:8000

## Run (three Terminal windows, from job-alerts-repo)
    uvicorn api.main:app --reload --port 8000     # the API
    python3 -m api.worker                          # background jobs: enrichment, drafts
    cd web && npm run dev                          # the app: http://localhost:3000

## Layout
- app/(app)/: one folder per page (Dashboard, Leads, lead page, People, Engage, Costs)
- components/lead/: the lead page's cards; components/ui/: buttons, cards, chips, tabs
- lib/api.ts: every call to the API; lib/types.ts: what the API returns; lib/use-job.ts: background jobs
