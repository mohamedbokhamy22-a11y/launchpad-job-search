# Job Search Pipeline

Scrapes job listings from LinkedIn, Indeed, and Glassdoor, then scores each one against Mohamed's resume using Claude.

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
```

## Run

```bash
# Full pipeline: scrape + score
python pipeline.py

# Faster: skip full descriptions (less accurate scoring)
python pipeline.py --no-desc

# Re-score existing results without re-scraping
python pipeline.py --skip-scrape

# Adjust threshold and display
python pipeline.py --min-score 65 --top 20
```

## Outputs

| File | Contents |
|------|----------|
| `outputs/jobs_raw.csv` | All scraped listings (deduplicated) |
| `outputs/jobs_ranked.csv` | All listings with match scores, sorted best → worst |
| `outputs/jobs_shortlist.csv` | Only listings above `--min-score` threshold |

## Scoring fields

| Field | Meaning |
|-------|---------|
| `match_score` | 0–100 overall fit |
| `priority` | HIGH (≥75) / MEDIUM (60–74) / LOW (45–59) / SKIP (<45) |
| `one_liner` | Why Mohamed is a strong fit for this specific role |
| `gaps` | 1–3 specific missing skills to address |
| `red_flags` | Hard blockers (PhD required, 5+ YOE, clearance, etc.) |

## Edit search targets

Open `config.py` to change:
- `SEARCHES` — search terms, results per site, recency
- `SITES` — which job boards to hit
- `LOCATION` — target geography
