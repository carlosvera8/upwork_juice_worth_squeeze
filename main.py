"""
Upwork Autonomous Proposal Pipeline — CLI entry point

Usage:
    python main.py search            # Run pipeline, then open review dashboard
    python main.py search --dry-run  # Fetch + score + generate, but don't save or submit
    python main.py dashboard         # Open review dashboard only (use existing proposals)
"""
import argparse
import subprocess
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent


def load_config():
    profile = yaml.safe_load((ROOT / "config" / "profile.yaml").read_text())
    settings = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text())
    return profile, settings


def cmd_search(dry_run: bool = False):
    from src.upwork.client import UpworkClient
    from src.pipeline.scorer import filter_jobs
    from src.pipeline.proposal import generate_proposal
    import json

    profile, settings = load_config()
    search_cfg = settings["search"]
    score_cfg = settings["scoring"]

    print("Connecting to Upwork API...")
    client = UpworkClient(settings)

    print(f"Searching for jobs: {', '.join(search_cfg['keywords'][:3])}...")
    jobs = client.search_jobs(
        keywords=search_cfg["keywords"],
        budget_min=search_cfg.get("budget_min"),
        n_results=search_cfg.get("n_results", 20),
    )
    print(f"Found {len(jobs)} jobs.\n")

    print("Scoring job fit with Claude...")
    scored = filter_jobs(
        jobs,
        profile,
        min_score=score_cfg.get("min_score", 60),
        model=score_cfg.get("model", "claude-sonnet-4-6"),
    )
    print(f"\n{len(scored)} jobs passed the threshold.\n")

    if not scored:
        print("No suitable jobs found this run.")
        return

    max_props = search_cfg.get("max_proposals_per_run", 5)
    scored = scored[:max_props]

    state_file = ROOT / "output" / "pipeline_state.json"
    existing = json.loads(state_file.read_text()) if state_file.exists() else []
    existing_ids = {p["job"]["id"] for p in existing}

    new_proposals = []
    for job, score, reasoning in scored:
        if job.id in existing_ids:
            print(f"  [skip] Already queued: {job.title[:50]}")
            continue
        print(f"  Generating proposal for: {job.title[:60]}...")
        proposal = generate_proposal(job, score, reasoning, profile, settings)
        new_proposals.append(proposal.model_dump())

    print(f"\nGenerated {len(new_proposals)} new proposals.")

    if not dry_run:
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(existing + new_proposals, indent=2))
        print(f"Saved to {state_file}")
    else:
        print("[dry-run] State not saved.")

    print("\nLaunching review dashboard...")
    cmd_dashboard()


def cmd_dashboard():
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "src/review/app.py"],
        cwd=ROOT,
    )


def main():
    parser = argparse.ArgumentParser(description="Upwork Autonomous Proposal Pipeline")
    subparsers = parser.add_subparsers(dest="command")

    search_parser = subparsers.add_parser("search", help="Run job search and proposal pipeline")
    search_parser.add_argument(
        "--dry-run", action="store_true", help="Run pipeline without saving or submitting"
    )

    subparsers.add_parser("dashboard", help="Open the review dashboard only")

    args = parser.parse_args()

    if args.command == "search":
        cmd_search(dry_run=args.dry_run)
    elif args.command == "dashboard":
        cmd_dashboard()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
