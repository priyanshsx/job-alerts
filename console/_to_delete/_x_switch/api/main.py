#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/main.py
# Purpose: the haim_console API. The web app (web/) talks only to this.
# Run:     uvicorn api.main:app --reload --port 8000
#          http://localhost:8000/docs lists every endpoint and lets you try them.
#--------------------------------------------------------------#

# Imports libraries
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api import settings
from api.routers import leads, overview
#--------------------------------------------------------------#

@asynccontextmanager
async def lifespan(_app):
    from api.services import workspaces
    for line in workspaces.sync():                         # config/console.yaml -> app.workspaces
        print(f"workspaces: {line}")
    yield

app = FastAPI(title="haim_console API", version="0.2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.WEB_ORIGINS, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["*"])
app.include_router(overview.router)
app.include_router(leads.router)

@app.get("/api/health")
def health():
    return {"ok": True}
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
