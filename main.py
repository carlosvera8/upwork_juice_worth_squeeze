"""
Upwork Job Fetcher — CLI entry point

Usage:
    python main.py search            # Fetch jobs and save to output/jobs.json
    python main.py search --dry-run  # Fetch jobs and print count, don't save
"""
import argparse
import json
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).parent


def load_settings():
    return yaml.safe_load((ROOT / "config" / "settings.yaml").read_text())


def cmd_search(dry_run: bool = False):
    from src.upwork.client import UpworkClient

    settings = load_settings()
    search_cfg = settings["search"]

    print("Connecting to Upwork API...")
    client = UpworkClient(settings)

    keywords = search_cfg["keywords"]
    print(f"Searching: {', '.join(keywords[:3])}...")
    jobs = client.search_jobs(
        keywords=keywords,
        budget_min=search_cfg.get("budget_min"),
        n_results=search_cfg.get("n_results", 20),
    )
    print(f"Found {len(jobs)} jobs.")

    if dry_run:
        print("[dry-run] Not saving.")
        return

    out_file = ROOT / "output" / "jobs.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps([j.model_dump() for j in jobs], indent=2))
    print(f"Saved to {out_file}")


def main():
    parser = argparse.ArgumentParser(description="Upwork Job Fetcher")
    subparsers = parser.add_subparsers(dest="command")

    search_parser = subparsers.add_parser("search", help="Fetch jobs from Upwork")
    search_parser.add_argument(
        "--dry-run", action="store_true", help="Fetch jobs without saving"
    )

    args = parser.parse_args()

    if args.command == "search":
        cmd_search(dry_run=args.dry_run)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
