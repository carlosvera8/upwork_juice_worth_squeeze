from __future__ import annotations
from typing import Optional
from pydantic import BaseModel


class Job(BaseModel):
    id: str
    title: str
    description: str
    url: str
    budget: Optional[str] = None       # e.g. "$500-$1000" or "$75/hr"
    job_type: str = "unknown"          # "fixed" or "hourly"
    skills: list[str] = []
    client_rating: Optional[float] = None
    client_reviews: Optional[int] = None
    client_country: Optional[str] = None
    posted_at: Optional[str] = None


class Proposal(BaseModel):
    job: Job
    score: int
    score_reasoning: str
    cover_letter: str
    bid_amount: Optional[float] = None
    status: str = "pending"            # pending | approved | submitted | skipped
