# haim_console API

FastAPI layer over the engine. The web app (web/) talks only to this. Runs on Postgres only.

## Setup (once)
    pip install -e ".[app]"

## Run (two Terminal windows, from job-alerts-repo)
    uvicorn api.main:app --reload --port 8000     # the API; try it at http://localhost:8000/docs
    python3 -m api.worker                          # runs enrichment and drafting jobs

## Layout
- deps.py: which workspace a request sees (Phase 2: logins plug in here)
- routers/: thin HTTP layer (workspace check, then a service)
- services/: the logic, shared with the Streamlit console (console/console_data.py)
- jobs/queue.py + worker.py: background jobs in app.jobs; the page polls GET /api/jobs/{id}
