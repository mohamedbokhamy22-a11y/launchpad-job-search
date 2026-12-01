"""
Full pipeline: scrape → score → ranked shortlist in one command.

Run:  python pipeline.py
      python pipeline.py --no-desc --min-score 65 --top 20
      python pipeline.py --skip-scrape   (re-score existing jobs_raw.csv)
"""

import argparse
from pathlib import Path
from search_jobs import main as scrape
from match_jobs  import run   as score
from config import HOURS_OLD

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-desc",     action="store_true")
    parser.add_argument("--hours",       type=int, default=HOURS_OLD)
    parser.add_argument("--skip-scrape", action="store_true",
                        help="Skip scraping, re-score existing jobs_raw.csv")
    parser.add_argument("--min-score",   type=int, default=60)
    parser.add_argument("--top",         type=int, default=25)
    args = parser.parse_args()

    if not args.skip_scrape:
        scrape(fetch_desc=not args.no_desc, hours_old=args.hours)

    score(
        input_path=ROOT / "outputs" / "jobs_raw.csv",
        min_score=args.min_score,
        top_n=args.top,
    )
