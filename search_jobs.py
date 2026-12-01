"""
Job scraper — pulls listings from LinkedIn, Indeed, Glassdoor using JobSpy.
Deduplicates by URL, filters junk, saves to outputs/jobs_raw.csv.

Run:  python search_jobs.py
      python search_jobs.py --no-desc     (skip full description fetch; faster)
      python search_jobs.py --hours 48    (override recency filter)
"""

import argparse, time
from pathlib import Path
import pandas as pd

try:
    from jobspy import scrape_jobs
except ImportError:
    raise ImportError("Run: pip install python-jobspy")

from config import SEARCHES, SITES, LOCATION, FETCH_DESC, HOURS_OLD

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(exist_ok=True)


def scrape_all(fetch_desc: bool, hours_old: int) -> pd.DataFrame:
    frames = []
    total_searches = len(SEARCHES)

    for i, (term, n, _) in enumerate(SEARCHES, 1):
        print(f"  [{i}/{total_searches}] '{term}' — {SITES} …", end=" ", flush=True)
        try:
            df = scrape_jobs(
                site_name=SITES,
                search_term=term,
                location=LOCATION,
                results_wanted=n,
                hours_old=hours_old,
                fetch_description=fetch_desc,
                country_indeed="USA",
                linkedin_fetch_description=fetch_desc,
            )
            print(f"{len(df)} results")
            if not df.empty:
                df["search_term"] = term
                frames.append(df)
        except Exception as e:
            print(f"ERROR: {e}")
        time.sleep(2)   # polite delay between searches

    if not frames:
        print("  No results returned.")
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)
    return combined


def clean(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    before = len(df)

    # Deduplicate by job_url first, then by (title + company) for missing URLs
    df = df.drop_duplicates(subset=["job_url"], keep="first")
    df = df.drop_duplicates(subset=["title", "company"], keep="first")

    # Drop rows with no title or company
    df = df[df["title"].notna() & df["company"].notna()]

    # Normalise key columns
    df["title"]   = df["title"].str.strip()
    df["company"] = df["company"].str.strip()

    # Flag remote
    if "is_remote" not in df.columns:
        df["is_remote"] = df["title"].str.lower().str.contains("remote", na=False)

    # Salary string for display
    def salary_str(row):
        lo = row.get("min_amount")
        hi = row.get("max_amount")
        intv = row.get("interval", "")
        if pd.notna(lo) and pd.notna(hi):
            return f"${lo:,.0f}–${hi:,.0f} {intv}"
        if pd.notna(lo):
            return f"${lo:,.0f}+ {intv}"
        return ""

    df["salary_display"] = df.apply(salary_str, axis=1)

    after = len(df)
    print(f"  Deduplication: {before} → {after} unique listings")
    return df.reset_index(drop=True)


def main(fetch_desc: bool, hours_old: int) -> pd.DataFrame:
    print(f"\n── Scraping jobs ─────────────────────────────────────────────────────")
    print(f"   Location: {LOCATION}  |  Sites: {SITES}  |  Hours old: {hours_old}")
    print(f"   Fetching full descriptions: {fetch_desc}\n")

    df = scrape_all(fetch_desc, hours_old)
    if df.empty:
        print("No jobs found.")
        return df

    df = clean(df)

    out_path = OUT / "jobs_raw.csv"
    df.to_csv(out_path, index=False)
    print(f"\n  Saved {len(df)} listings → outputs/jobs_raw.csv")
    print(f"  Run  python match_jobs.py  to score and rank them.")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-desc",  action="store_true", help="Skip full description fetch")
    parser.add_argument("--hours",    type=int, default=HOURS_OLD, help="Max hours old")
    args = parser.parse_args()
    main(fetch_desc=not args.no_desc, hours_old=args.hours)
