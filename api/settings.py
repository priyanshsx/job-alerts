#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/settings.py
# Purpose: the API's settings, from .env (defaults in brackets):
#            DATABASE_URL         Postgres connection (required: the API runs on Postgres only)
#            HAIM_WORKSPACE       which workspace this Phase 1 API serves (the first one)
#            HAIM_WEB_ORIGIN      the web app's address, allowed to call the API (http://localhost:3000)
#--------------------------------------------------------------#

# Imports libraries
import os
from job_alerts.core.db import DATABASE_URL
#--------------------------------------------------------------#

WORKSPACE = (os.getenv("HAIM_WORKSPACE") or "").strip() or None
WEB_ORIGINS = [o.strip() for o in (os.getenv("HAIM_WEB_ORIGIN") or "http://localhost:3000").split(",") if o.strip()]

if not DATABASE_URL:
    raise RuntimeError("The API needs Postgres: set DATABASE_URL in .env")
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
