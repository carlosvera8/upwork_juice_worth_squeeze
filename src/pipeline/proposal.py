"""
Proposal generator using Claude.

Takes a scored job and the freelancer profile and produces a tailored
Upwork cover letter (~250 words). Uses per-specialization prompt templates
so the tone and emphasis shift depending on whether the job is ML, NLP, or EDA.
"""
import anthropic

from ..upwork.models import Job, Proposal

_client = anthropic.Anthropic()

# Base prompt — specialization context is injected below
BASE_PROMPT = """\
You are writing a winning Upwork proposal on behalf of a data science freelancer.

## Freelancer
Name: {name}
Hourly Rate: ${hourly_rate}/hr
Skills: {skills}
Bio:
{bio}

## Relevant Past Work
{portfolio}

## Job Posting
Title: {title}
Description:
{description}
Budget: {budget}

## Scoring Context
The job was scored {score}/100 for fit. Reason: {reasoning}

## Instructions
Write a compelling Upwork cover letter for this job. Keep it under 280 words.
- Open with a hook that directly addresses the client's problem (don't start with "I")
- Mention 1-2 specific past projects from the portfolio that are most relevant
- Be concrete about your approach — not just "I can do this" but briefly HOW
- End with a clear call to action
- Do NOT use bullet points — write in paragraphs
- Sound human, confident, and direct. Avoid buzzwords and filler.

Output only the cover letter text, nothing else.
"""

PORTFOLIO_TEMPLATE = "- {title}: {description}"


def _format_portfolio(portfolio: list[dict], job_skills: list[str]) -> str:
    """Return 1-2 portfolio items most relevant to the job's skills."""
    if not portfolio:
        return "No portfolio items specified."

    job_skill_lower = {s.lower() for s in job_skills}

    def relevance(item: dict) -> int:
        return sum(1 for tag in item.get("tags", []) if tag.lower() in job_skill_lower)

    ranked = sorted(portfolio, key=relevance, reverse=True)
    top = ranked[:2]
    return "\n".join(PORTFOLIO_TEMPLATE.format(**item) for item in top)


def generate_proposal(
    job: Job,
    score: int,
    reasoning: str,
    profile: dict,
    settings: dict,
) -> Proposal:
    """Generate a Proposal (with cover letter) for the given job."""
    portfolio_text = _format_portfolio(profile.get("portfolio", []), job.skills)

    prompt = BASE_PROMPT.format(
        name=profile["name"],
        hourly_rate=profile["hourly_rate"],
        skills=", ".join(profile["skills"]),
        bio=profile["bio"].strip(),
        portfolio=portfolio_text,
        title=job.title,
        description=job.description[:3000],
        budget=job.budget or "Not specified",
        score=score,
        reasoning=reasoning,
    )

    model = settings.get("proposal", {}).get("model", "claude-sonnet-4-6")
    max_tokens = settings.get("proposal", {}).get("max_tokens", 600)

    message = _client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )

    cover_letter = message.content[0].text.strip()

    return Proposal(
        job=job,
        score=score,
        score_reasoning=reasoning,
        cover_letter=cover_letter,
        bid_amount=float(profile.get("hourly_rate", 75)),
        status="pending",
    )
