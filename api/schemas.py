#---------------------beginning-of-code------------------------#
#--------------------------------------------------------------#

# File: api/schemas.py
# Purpose: what the web app sends to the API (checked on arrival).
#--------------------------------------------------------------#

# Imports libraries
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field
#--------------------------------------------------------------#

class ContactIn(BaseModel):
    name: str = ""
    linkedin: str = ""
    company: str = ""
    title: str = ""
    website: str = ""
    contact_x: str | None = None                     # None = leave as it is
    contact_telegram: str | None = None
    contact_discord: str | None = None
    company_x: str | None = None

class EventIn(BaseModel):
    event: Literal["sent", "follow_up", "replied", "not_fit", "reopened"]
    note: str | None = None
    happened_on: date | None = None                  # the day it really happened; today if empty

class DraftIn(BaseModel):
    subject: str = ""
    body: str = Field(min_length=1)

class LeadIds(BaseModel):
    lead_ids: list[int] = Field(min_length=1, max_length=200)

class PersonIn(BaseModel):
    status: Literal["to connect", "requested", "connected", "conversation", "skip"] | None = None
    note: str | None = None

class EngageIn(BaseModel):
    action: Literal["done", "skipped"] | None = None   # None = undo
class AutoEmailIn(BaseModel):                        # the automatic sender's email (e.g. Bacon)
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)
    follow_up: str = ""

class ApproveIn(BaseModel):
    approved: bool
#--------------------------------------------------------------#
#---------------------end-of-code------------------------------#
