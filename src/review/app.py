"""
Upwork Proposal Review Dashboard

Run with:
    streamlit run src/review/app.py

This dashboard lets you:
  1. Trigger a full job search + scoring + proposal generation run
  2. Review each proposal (edit the cover letter if needed)
  3. Approve & Submit, or Skip

State is persisted in output/pipeline_state.json between runs.
"""
import json
import os
import sys
from pathlib import Path

import streamlit as st
import yaml
from dotenv import load_dotenv

# Allow importing from src/ when running via streamlit
ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

STATE_FILE = ROOT / "output" / "pipeline_state.json"
CONFIG_DIR = ROOT / "config"

st.set_page_config(page_title="Upwork Pipeline", page_icon="🎯", layout="wide")


# ── Helpers ──────────────────────────────────────────────────────────────────

def load_state() -> list[dict]:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return []


def save_state(proposals: list[dict]):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(proposals, indent=2))


def load_config():
    profile = yaml.safe_load((CONFIG_DIR / "profile.yaml").read_text())
    settings = yaml.safe_load((CONFIG_DIR / "settings.yaml").read_text())
    return profile, settings


def run_pipeline(dry_run: bool = False):
    """Fetch jobs, score them, generate proposals, save to state."""
    from src.upwork.client import UpworkClient
    from src.pipeline.scorer import filter_jobs
    from src.pipeline.proposal import generate_proposal

    profile, settings = load_config()
    search_cfg = settings["search"]
    score_cfg = settings["scoring"]

    with st.spinner("Connecting to Upwork API..."):
        client = UpworkClient(settings)

    with st.spinner(f"Searching for jobs..."):
        jobs = client.search_jobs(
            keywords=search_cfg["keywords"],
            budget_min=search_cfg.get("budget_min"),
            n_results=search_cfg.get("n_results", 20),
        )
    st.info(f"Found {len(jobs)} jobs. Scoring fit...")

    scored = filter_jobs(
        jobs,
        profile,
        min_score=score_cfg.get("min_score", 60),
        model=score_cfg.get("model", "claude-sonnet-4-6"),
    )
    st.info(f"{len(scored)} jobs passed the score threshold. Generating proposals...")

    max_props = settings["search"].get("max_proposals_per_run", 5)
    scored = scored[:max_props]

    existing_state = load_state()
    existing_ids = {p["job"]["id"] for p in existing_state}

    new_proposals = []
    for job, score, reasoning in scored:
        if job.id in existing_ids:
            continue
        proposal = generate_proposal(job, score, reasoning, profile, settings)
        new_proposals.append(proposal.model_dump())

    combined = existing_state + new_proposals
    if not dry_run:
        save_state(combined)

    return len(new_proposals)


def submit_proposal(proposal_dict: dict) -> bool:
    """Submit a single approved proposal via the Upwork API."""
    from src.upwork.client import UpworkClient
    _, settings = load_config()
    client = UpworkClient(settings)
    try:
        client.submit_proposal(
            job_id=proposal_dict["job"]["id"],
            cover_letter=proposal_dict["cover_letter"],
            bid_amount=proposal_dict.get("bid_amount"),
        )
        return True
    except Exception as e:
        st.error(f"Submission failed: {e}")
        return False


# ── UI ───────────────────────────────────────────────────────────────────────

st.title("🎯 Upwork Proposal Pipeline")

with st.sidebar:
    st.header("Controls")

    dry_run = st.checkbox("Dry run (don't save state)", value=False)

    if st.button("🔍 Run Job Search", use_container_width=True):
        try:
            count = run_pipeline(dry_run=dry_run)
            st.success(f"Added {count} new proposals to review.")
            st.rerun()
        except Exception as e:
            st.error(f"Pipeline error: {e}")
            st.exception(e)

    st.divider()
    st.caption("Proposals are saved to output/pipeline_state.json")

proposals = load_state()
pending = [p for p in proposals if p["status"] == "pending"]
submitted = [p for p in proposals if p["status"] == "submitted"]
skipped = [p for p in proposals if p["status"] == "skipped"]

st.metric("Pending review", len(pending))
col1, col2 = st.columns(2)
col1.metric("Submitted", len(submitted))
col2.metric("Skipped", len(skipped))

st.divider()

if not pending:
    st.info("No proposals pending review. Run a job search to populate the queue.")

for i, proposal in enumerate(pending):
    job = proposal["job"]
    score = proposal["score"]

    score_color = "green" if score >= 80 else ("orange" if score >= 65 else "red")

    with st.expander(
        f"[{score}/100] {job['title']} — {job.get('budget', 'Budget N/A')} | {job.get('client_country', '')}",
        expanded=(i == 0),
    ):
        col_left, col_right = st.columns([2, 1])

        with col_left:
            st.markdown(f"**Job URL:** [{job['url']}]({job['url']})")
            st.markdown(f"**Fit score:** :{score_color}[{score}/100]")
            st.markdown(f"**Why:** {proposal['score_reasoning']}")

            if job.get("skills"):
                st.markdown("**Required skills:** " + ", ".join(f"`{s}`" for s in job["skills"]))

        with col_right:
            st.markdown("**Client info**")
            if job.get("client_rating"):
                st.write(f"Rating: {job['client_rating']:.1f} ⭐")
            if job.get("client_reviews"):
                st.write(f"Reviews: {job['client_reviews']}")
            st.write(f"Country: {job.get('client_country', 'N/A')}")

        st.markdown("---")
        st.markdown("**Job description**")
        st.text_area(
            "Description",
            value=job["description"],
            height=120,
            disabled=True,
            key=f"desc_{i}",
            label_visibility="collapsed",
        )

        st.markdown("**Cover letter** (edit before submitting)")
        edited_letter = st.text_area(
            "Cover letter",
            value=proposal["cover_letter"],
            height=280,
            key=f"letter_{i}",
            label_visibility="collapsed",
        )

        btn_col1, btn_col2, btn_col3 = st.columns(3)

        with btn_col1:
            if st.button("✅ Approve & Submit", key=f"approve_{i}", use_container_width=True):
                proposal["cover_letter"] = edited_letter
                with st.spinner("Submitting to Upwork..."):
                    ok = submit_proposal(proposal)
                if ok:
                    proposal["status"] = "submitted"
                    save_state(proposals)
                    st.success("Submitted!")
                    st.rerun()

        with btn_col2:
            if st.button("⏭ Skip", key=f"skip_{i}", use_container_width=True):
                proposal["status"] = "skipped"
                save_state(proposals)
                st.rerun()

        with btn_col3:
            if st.button("💾 Save edits", key=f"save_{i}", use_container_width=True):
                proposal["cover_letter"] = edited_letter
                save_state(proposals)
                st.success("Saved.")

if submitted:
    with st.expander(f"Submitted proposals ({len(submitted)})"):
        for p in submitted:
            st.markdown(f"- [{p['job']['title']}]({p['job']['url']})")

if skipped:
    with st.expander(f"Skipped proposals ({len(skipped)})"):
        for p in skipped:
            st.markdown(f"- {p['job']['title']}")
