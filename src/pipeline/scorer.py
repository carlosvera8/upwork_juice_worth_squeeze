"""
Job fit scorer using Claude.

Given a Job and the freelancer profile, asks Claude to rate the fit 0-100
and provide a two-sentence reasoning. Jobs below the configured threshold
are filtered out before proposal generation.
"""
import json
import re

import anthropic

from ..upwork.models import Job

_client = anthropic.Anthropic()

SCORE_PROMPT = """\
You are evaluating job fit for a freelance data scientist.

## Freelancer Profile
Name: {name}
Skills: {skills}
Bio: {bio}

## Job Posting
Title: {title}
Description:
{description}

Budget: {budget}
Skills required: {skills_required}

## Task
Score this job's fit for the freelancer from 0 to 100, where:
- 90-100: Perfect match, highly relevant skills and scope
- 70-89: Good match, mostly relevant
- 50-69: Partial match, some skills align
- Below 50: Poor fit, out of scope or too specialized in an unrelated area

Respond in JSON only, no other text:
{{"score": <integer 0-100>, "reasoning": "<two sentences explaining the score>"}}
"""


def score_job(job: Job, profile: dict, model: str = "claude-sonnet-4-6") -> tuple[int, str]:
    """Return (score, reasoning) for how well the job fits the freelancer profile."""
    prompt = SCORE_PROMPT.format(
        name=profile["name"],
        skills=", ".join(profile["skills"]),
        bio=profile["bio"].strip(),
        title=job.title,
        description=job.description[:3000],  # cap to avoid token waste
        budget=job.budget or "Not specified",
        skills_required=", ".join(job.skills) if job.skills else "Not specified",
    )

    message = _client.messages.create(
        model=model,
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Strip markdown code fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    result = json.loads(raw)
    return int(result["score"]), result["reasoning"]


def filter_jobs(
    jobs: list[Job],
    profile: dict,
    min_score: int = 60,
    model: str = "claude-sonnet-4-6",
) -> list[tuple[Job, int, str]]:
    """Score all jobs and return those above min_score as (job, score, reasoning) tuples."""
    results = []
    for job in jobs:
        score, reasoning = score_job(job, profile, model=model)
        print(f"  [{score:3d}] {job.title[:60]}")
        if score >= min_score:
            results.append((job, score, reasoning))

    results.sort(key=lambda x: x[1], reverse=True)
    return results
