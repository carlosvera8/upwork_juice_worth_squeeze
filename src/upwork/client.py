"""
Upwork REST API client.

Wraps job search and proposal submission endpoints.
All requests use the authenticated OAuth1Session from auth.py.

Upwork API docs: https://developers.upwork.com/
"""
import os
from typing import Optional

import yaml
from dotenv import load_dotenv

from .auth import get_session
from .models import Job

load_dotenv()

UPWORK_API_BASE = "https://www.upwork.com/api"


class UpworkClient:
    def __init__(self, settings: dict):
        client_id = os.environ["UPWORK_CLIENT_ID"]
        client_secret = os.environ["UPWORK_CLIENT_SECRET"]
        token_path = settings.get("upwork_token_path", ".upwork_token.json")
        self.session = get_session(client_id, client_secret, token_path)
        self.settings = settings

    def search_jobs(
        self,
        keywords: Optional[list[str]] = None,
        budget_min: Optional[int] = None,
        n_results: int = 20,
    ) -> list[Job]:
        """Search Upwork for jobs matching keywords. Returns a list of Job objects."""
        keywords = keywords or self.settings["search"]["keywords"]
        budget_min = budget_min or self.settings["search"].get("budget_min", 0)

        query = " OR ".join(f'"{kw}"' for kw in keywords)
        params = {
            "q": query,
            "job_type": "hourly,fixed",
            "duration_v3": "week,month,semester,ongoing",
            "paging": f"0;{n_results}",
            "sort": "recency",
        }
        if budget_min:
            params["budget"] = f"{budget_min};"

        url = f"{UPWORK_API_BASE}/profiles/v2/search/jobs.json"
        response = self.session.get(url, params=params)
        response.raise_for_status()
        data = response.json()

        jobs = []
        for item in data.get("jobs", {}).get("job", []):
            jobs.append(_parse_job(item))
        return jobs

    def submit_proposal(
        self,
        job_id: str,
        cover_letter: str,
        bid_amount: Optional[float] = None,
    ) -> dict:
        """Submit a proposal to a job. Returns the API response dict."""
        url = f"{UPWORK_API_BASE}/hr/v4/contractors/applications.json"
        payload = {
            "job_ref_number": job_id,
            "cover_letter": cover_letter,
        }
        if bid_amount is not None:
            payload["charge_rate"] = str(bid_amount)

        response = self.session.post(url, data=payload)
        response.raise_for_status()
        return response.json()


def _parse_job(item: dict) -> Job:
    """Map a raw Upwork API job dict to a Job model."""
    budget_parts = []
    if item.get("budget"):
        budget_parts.append(f"${item['budget']}")
    if item.get("hourly_charge_rate_min"):
        budget_parts.append(
            f"${item['hourly_charge_rate_min']}-${item['hourly_charge_rate_max']}/hr"
        )
    budget = budget_parts[0] if budget_parts else None

    skills = [s.get("skill", "") for s in item.get("skills", {}).get("skill", [])]

    client = item.get("client", {})

    return Job(
        id=item.get("id", ""),
        title=item.get("title", ""),
        description=item.get("snippet", "") or item.get("description", ""),
        url=f"https://www.upwork.com/jobs/~{item.get('id', '')}",
        budget=budget,
        job_type=item.get("job_type", "unknown"),
        skills=skills,
        client_rating=float(client.get("feedback_score", 0)) or None,
        client_reviews=int(client.get("reviews_count", 0)) or None,
        client_country=client.get("country", None),
        posted_at=item.get("date_created", None),
    )
