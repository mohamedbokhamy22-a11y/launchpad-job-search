"""
Resume-job matcher — scores every listing in jobs_raw.csv against Mohamed's
resume using TF-IDF cosine similarity + keyword boosting. No API key needed.

Scoring:
  tfidf_score     cosine similarity between resume and job description
  keyword_score   how many of Mohamed's key skills appear in the job
  match_score     weighted blend (0–100)
  priority        HIGH (≥75) / MEDIUM (60–74) / LOW (45–59) / SKIP (<45)
  gaps            key skills mentioned in the job but absent from the resume
  matched_skills  resume skills found in the job description

Run:  python match_jobs.py
      python match_jobs.py --top 20
      python match_jobs.py --min-score 65
"""

import argparse, json, re
from pathlib import Path
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from config import RESUME

ROOT = Path(__file__).resolve().parent
OUT  = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

# ── Mohamed's key skills for keyword boosting ─────────────────────────────────
RESUME_SKILLS = [
    # AI safety / evaluation
    "ai safety", "agent monitoring", "llm evaluation", "failure analysis",
    "red team", "alignment", "control evaluation", "adversarial",
    # Agents / LLM
    "claude", "anthropic", "openai", "llm", "language model", "agent",
    "mcp", "rag", "langchain", "prompt engineering", "structured output",
    # Data engineering
    "python", "sql", "pandas", "numpy", "scikit-learn", "dbt", "snowflake",
    "airflow", "kafka", "docker", "spark", "pyspark",
    # Cloud / infra
    "aws", "azure", "databricks",
    # BI / analytics
    "power bi", "tableau", "excel", "vba",
    # ML / stats
    "machine learning", "statistical modeling", "monte carlo", "scipy",
    "a/b testing", "forecasting",
    # Web / backend
    "react", "fastapi", "flask", "typescript", "javascript",
    "rest api", "postgresql", "node",
    # Finance / risk
    "risk analysis", "financial analysis", "variance analysis",
    "quantitative", "capital", "stress testing",
]

# Skills that might appear in jobs but are gaps for Mohamed
POTENTIAL_GAPS = [
    "phd", "doctorate", "5+ years", "7+ years", "10+ years",
    "security clearance", "java", "c++", "rust", "go", "kubernetes",
    "terraform", "pytorch", "tensorflow", "cuda", "gpu",
    "reinforcement learning", "rlhf", "fine-tuning", "pretraining",
    "research publications", "published papers",
]


def clean_text(text: str) -> str:
    text = str(text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def keyword_score(job_text: str) -> tuple[float, list[str], list[str]]:
    """Return (score 0-1, matched_skills, gaps)."""
    text = job_text.lower()
    matched = [s for s in RESUME_SKILLS if s in text]
    gaps    = [g for g in POTENTIAL_GAPS if g in text]
    score   = min(len(matched) / max(len(RESUME_SKILLS) * 0.3, 1), 1.0)
    return score, matched, gaps


def priority_label(score: int) -> str:
    if score >= 75: return "HIGH"
    if score >= 60: return "MEDIUM"
    if score >= 45: return "LOW"
    return "SKIP"


def run(input_path: Path, min_score: int, top_n: int) -> pd.DataFrame:
    if not input_path.exists():
        print(f"  ! {input_path} not found — run python search_jobs.py first")
        return pd.DataFrame()

    df = pd.read_csv(input_path)
    print(f"\n── Scoring {len(df)} jobs against resume (TF-IDF + keyword) ──────────")

    # Build corpus: resume + all job descriptions
    resume_clean  = clean_text(RESUME)
    job_texts     = df["description"].fillna("").apply(clean_text).tolist()

    # TF-IDF cosine similarity
    corpus        = [resume_clean] + job_texts
    vectorizer    = TfidfVectorizer(ngram_range=(1, 2), max_features=8000, min_df=1)
    tfidf_matrix  = vectorizer.fit_transform(corpus)
    resume_vec    = tfidf_matrix[0]
    job_vecs      = tfidf_matrix[1:]
    tfidf_scores  = cosine_similarity(resume_vec, job_vecs).flatten()

    # Score each job
    results = []
    for i, (_, row) in enumerate(df.iterrows()):
        job_text   = str(row.get("description", "") or "") + " " + \
                     str(row.get("title", "")) + " " + str(row.get("company", ""))
        kw_score, matched, gaps = keyword_score(job_text)
        tfidf      = float(tfidf_scores[i])

        # Blend: 50% TF-IDF, 50% keyword — both normalised to 0-1
        raw        = 0.50 * tfidf + 0.50 * kw_score
        # Scale to 0-100 (tfidf rarely exceeds 0.6; keyword max ~0.3 → raw max ~0.45)
        scaled     = min(int(raw * 220), 100)

        # Title boost: roles explicitly matching Mohamed's targets score higher
        title = str(row.get("title", "")).lower()
        boost = 0
        if any(t in title for t in ["safety", "evaluation", "eval", "agent", "alignment"]):
            boost = 10
        elif any(t in title for t in ["machine learning", "ml engineer", "ai engineer", "llm"]):
            boost = 7
        elif any(t in title for t in ["data engineer", "data scientist"]):
            boost = 4

        match_score = min(scaled + boost, 100)

        results.append({
            "match_score":    match_score,
            "tfidf_raw":      round(tfidf, 4),
            "priority":       priority_label(match_score),
            "matched_skills": ", ".join(matched[:8]),
            "gaps":           ", ".join(gaps[:4]),
        })

    score_df = pd.DataFrame(results)
    out = pd.concat([df.reset_index(drop=True), score_df], axis=1)
    out = out.sort_values("match_score", ascending=False).reset_index(drop=True)
    filtered = out[out["match_score"] >= min_score].copy()

    keep_cols = ["match_score", "priority", "title", "company", "location",
                 "is_remote", "salary_display", "job_url", "site",
                 "matched_skills", "gaps", "tfidf_raw", "search_term"]
    keep_cols = [c for c in keep_cols if c in out.columns]

    out[keep_cols].to_csv(OUT / "jobs_ranked.csv", index=False)
    filtered[keep_cols].to_csv(OUT / "jobs_shortlist.csv", index=False)

    print(f"  Saved {len(out)} ranked    → outputs/jobs_ranked.csv")
    print(f"  Saved {len(filtered)} shortlisted → outputs/jobs_shortlist.csv  (score ≥ {min_score})")

    print_summary(filtered, top_n)
    return out


def print_summary(df: pd.DataFrame, top_n: int) -> None:
    if df.empty:
        print("\n  No jobs above score threshold.")
        return

    priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "SKIP": 3}
    df = df.copy()
    df["_pord"] = df["priority"].map(priority_order).fillna(4)
    df = df.sort_values(["_pord", "match_score"], ascending=[True, False])

    # Count by priority
    counts = df["priority"].value_counts()
    print(f"\n  Priority breakdown: ", end="")
    for p in ["HIGH", "MEDIUM", "LOW"]:
        print(f"  {p}: {counts.get(p, 0)}", end="")
    print()

    print(f"\n{'─'*78}")
    print(f"  TOP {min(top_n, len(df))} MATCHES")
    print(f"{'─'*78}")

    for _, r in df.head(top_n).iterrows():
        salary = r.get("salary_display", "") or ""
        remote = " [REMOTE]" if str(r.get("is_remote", "")).lower() == "true" else ""
        print(f"\n  [{r['priority']:6}] {r['match_score']:3}/100 — {r['title']} @ {r['company']}")
        print(f"           {r.get('location', '')}{remote}  {salary}")
        matched = r.get("matched_skills", "")
        if matched and str(matched) != "nan":
            print(f"           Skills: {matched}")
        gaps = r.get("gaps", "")
        if gaps and str(gaps) != "nan":
            print(f"           Gaps:   {gaps}")
        url = r.get("job_url", "")
        if url and str(url) != "nan":
            print(f"           {url}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input",     default="outputs/jobs_raw.csv")
    parser.add_argument("--min-score", type=int, default=60)
    parser.add_argument("--top",       type=int, default=25)
    args = parser.parse_args()
    run(input_path=ROOT / args.input, min_score=args.min_score, top_n=args.top)
