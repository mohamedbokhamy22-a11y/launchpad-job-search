"""
Job Search Dashboard — Entry Level / New Grad Edition
Run:  streamlit run app.py
"""

import re, time, io, random
from collections import Counter
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:
    import pdfplumber
    _PDF = True
except ImportError:
    _PDF = False

try:
    from docx import Document as DocxDocument
    _DOCX = True
except ImportError:
    _DOCX = False

try:
    from jobspy import scrape_jobs
except ImportError:
    st.error("Run: pip install python-jobspy"); st.stop()

ROOT = Path(__file__).resolve().parent
OUT  = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="LaunchPad — Job Search for New Grads", page_icon="🚀", layout="wide")

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Fonts & base ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Background ── */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    min-height: 100vh;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.05) !important;
    backdrop-filter: blur(20px);
    border-right: 1px solid rgba(255,255,255,0.1);
}
[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}
[data-testid="stSidebar"] .stSlider > div > div > div {
    background: linear-gradient(90deg, #7c3aed, #06b6d4) !important;
}

/* ── Hero section ── */
.hero-box {
    background: linear-gradient(135deg, rgba(124,58,237,0.3), rgba(6,182,212,0.2));
    border: 1px solid rgba(124,58,237,0.4);
    border-radius: 20px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    backdrop-filter: blur(10px);
}
.hero-title {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(90deg, #a78bfa, #67e8f9, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0 0 0.5rem 0;
    line-height: 1.2;
}
.hero-sub {
    color: #94a3b8;
    font-size: 1rem;
    margin: 0;
}

/* ── Stat cards ── */
.stat-row {
    display: flex;
    gap: 1rem;
    margin: 1.5rem 0;
}
.stat-card {
    flex: 1;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 1.2rem 1rem;
    text-align: center;
    backdrop-filter: blur(8px);
}
.stat-number {
    font-size: 2rem;
    font-weight: 800;
    color: #a78bfa;
}
.stat-label {
    font-size: 0.75rem;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 0.3rem;
}

/* ── Job cards ── */
.job-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 20px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    backdrop-filter: blur(12px);
    transition: border-color 0.2s;
    position: relative;
    overflow: hidden;
}
.job-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    border-radius: 20px 20px 0 0;
}
.job-card.strong::before { background: linear-gradient(90deg, #34d399, #06b6d4); }
.job-card.good::before   { background: linear-gradient(90deg, #fbbf24, #f59e0b); }
.job-card.weak::before   { background: linear-gradient(90deg, #f97316, #ef4444); }
.job-card.skip::before   { background: #334155; }

.job-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #f1f5f9;
    margin: 0 0 0.25rem 0;
}
.job-company {
    font-size: 1rem;
    font-weight: 600;
    color: #a78bfa;
    margin: 0 0 0.5rem 0;
}
.job-meta {
    font-size: 0.8rem;
    color: #64748b;
    margin-bottom: 0.8rem;
}
.job-meta span {
    margin-right: 1rem;
}

/* ── Score badge ── */
.score-badge {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}
.score-strong { background: rgba(52,211,153,0.15); color: #34d399; border: 1px solid rgba(52,211,153,0.3); }
.score-good   { background: rgba(251,191,36,0.15);  color: #fbbf24; border: 1px solid rgba(251,191,36,0.3); }
.score-weak   { background: rgba(249,115,22,0.15);  color: #f97316; border: 1px solid rgba(249,115,22,0.3); }
.score-skip   { background: rgba(100,116,139,0.15); color: #64748b; border: 1px solid rgba(100,116,139,0.3); }

/* ── Skill pills ── */
.skill-pill {
    display: inline-block;
    background: rgba(167,139,250,0.15);
    color: #c4b5fd;
    border: 1px solid rgba(167,139,250,0.3);
    border-radius: 999px;
    padding: 0.15rem 0.6rem;
    font-size: 0.72rem;
    font-weight: 500;
    margin: 0.15rem 0.1rem;
}
.blocker-pill {
    display: inline-block;
    background: rgba(239,68,68,0.15);
    color: #f87171;
    border: 1px solid rgba(239,68,68,0.3);
    border-radius: 999px;
    padding: 0.15rem 0.6rem;
    font-size: 0.72rem;
    font-weight: 500;
    margin: 0.15rem 0.1rem;
}

/* ── Score bar ── */
.score-bar-wrap {
    background: rgba(255,255,255,0.08);
    border-radius: 999px;
    height: 6px;
    width: 100%;
    margin: 0.3rem 0;
    overflow: hidden;
}
.score-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.6s ease;
}

/* ── Apply button override ── */
.stLinkButton > a {
    background: linear-gradient(135deg, #7c3aed, #06b6d4) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    padding: 0.6rem 1.5rem !important;
    width: 100% !important;
    text-align: center !important;
    display: block !important;
    transition: opacity 0.2s !important;
}
.stLinkButton > a:hover { opacity: 0.85 !important; }

/* ── Primary button override ── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #7c3aed, #06b6d4) !important;
    border: none !important;
    border-radius: 12px !important;
    color: white !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    padding: 0.6rem 1rem !important;
    transition: opacity 0.2s !important;
}
.stButton > button[kind="primary"]:hover { opacity: 0.85 !important; }

/* ── Secondary button ── */
.stButton > button {
    background: rgba(255,255,255,0.06) !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
    font-weight: 600 !important;
}

/* ── Dividers ── */
hr { border-color: rgba(255,255,255,0.08) !important; }

/* ── Filter chips ── */
.stMultiSelect [data-baseweb="tag"] {
    background: rgba(124,58,237,0.3) !important;
    border: none !important;
}

/* ── Motivation banner ── */
.vibe-banner {
    background: linear-gradient(135deg, rgba(124,58,237,0.2), rgba(6,182,212,0.15));
    border: 1px solid rgba(124,58,237,0.3);
    border-radius: 14px;
    padding: 1rem 1.5rem;
    color: #c4b5fd;
    font-size: 0.95rem;
    margin-bottom: 1rem;
    text-align: center;
}

/* ── Progress indicator text ── */
.stProgress > div > div > div { background: linear-gradient(90deg, #7c3aed, #06b6d4) !important; }

/* ── Entry-level badge ── */
.entry-badge {
    display: inline-block;
    background: rgba(52,211,153,0.15);
    color: #34d399;
    border: 1px solid rgba(52,211,153,0.3);
    border-radius: 999px;
    padding: 0.1rem 0.5rem;
    font-size: 0.7rem;
    font-weight: 600;
    margin-left: 0.4rem;
}

/* ── Section headers ── */
h3 { color: #e2e8f0 !important; }
.stMetric label { color: #94a3b8 !important; }
.stMetric [data-testid="stMetricValue"] { color: #f1f5f9 !important; font-weight: 800 !important; }

/* hide streamlit default header chrome */
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Default resume ─────────────────────────────────────────────────────────────
DEFAULT_RESUME = """Mohamed Bokhamy — AI Agent Monitoring, Evaluation, Data Engineering, Risk Analytics
Skills: Python, SQL, Claude API, LLM evaluation, agent monitoring, failure analysis,
MCP orchestration, RAG, LangChain, dbt, Snowflake, Airflow, Kafka, Docker,
scikit-learn, SciPy, Monte Carlo, Power BI, Tableau, React, FastAPI, Flask,
TypeScript, PostgreSQL, AWS, Azure, Databricks, A/B testing, statistical modeling,
risk analysis, financial analysis, variance analysis, quantitative analysis,
adversarial evaluation, threat model framing, control protocols, prompt engineering.
Experience: Data Engineer Intern (Claude API pipeline, MCP orchestration, dbt/Snowflake),
Revenue Analyst (forecasting, Power BI), Financial & Data Analytics Intern (SQL, 18% forecast improvement),
e-commerce founder (10K+ monthly transactions), Financial Analyst ($320K cost variance find).
Education: BA Business Intelligence STEM, Augustana College, GPA 3.3, May 2026.
"""

ROLE_PRESETS = {
    "🛡️ AI Safety / Evaluation":   ["AI safety", "LLM evaluation", "AI red team", "alignment"],
    "🤖 AI / Agent Engineering":    ["AI engineer", "LLM engineer", "machine learning engineer", "AI agent"],
    "🔧 Data Engineering":          ["data engineer", "analytics engineer", "data pipeline"],
    "📊 Data Science / Analytics":  ["data scientist", "data analyst", "business analyst"],
    "💻 Software Engineering":      ["software engineer", "backend engineer", "full stack engineer"],
    "📈 Risk / Quant / Finance":    ["quantitative analyst", "risk analyst", "financial analyst"],
    "🎯 Product Management":        ["product manager", "product analyst"],
}

INTERN_PATTERNS = re.compile(
    r"\b(intern|internship|co-op|coop|co op|fellowship|trainee|apprentice)\b",
    re.IGNORECASE,
)

BLOCKERS = [
    r"\b(phd|ph\.d|doctorate)\b",
    r"\b(5\+|7\+|8\+|10\+)\s*years?\b",
    r"\bfive\s+or\s+more\s+years\b",
    r"\bseven\s+or\s+more\s+years\b",
    r"\bsecurity\s+clearance\b",
    r"\bactive\s+clearance\b",
]

ENTRY_SIGNALS = [
    r"\b(new\s+grad|new\s+graduate|recent\s+grad|recent\s+graduate)\b",
    r"\b(entry[\s\-]level|entry\s+level)\b",
    r"\b0[\s\-]?[–-][\s\-]?2\s+years?\b",
    r"\b(bachelor'?s?|bs|ba)\s+(degree|required|preferred)\b",
    r"\bno\s+prior\s+experience\s+(required|needed)\b",
    r"\b(early\s+career|early\s+talent|campus\s+hire)\b",
]

STOPWORDS = {
    "and","the","for","with","have","that","from","this","are","our","your",
    "you","will","work","team","role","join","about","also","all","we","us",
    "in","of","to","a","an","be","is","at","as","by","on","or","not","but",
    "if","it","its","was","has","had","been","can","may","more","their","they",
    "them","use","help","time","what","who","how","than","when","into","out",
    "up","do","so","which","would","could","should","other","one","two","first",
    "next","these","those","most","some","any","each","both","own","per","via",
    "key","strong","great","good","experience","skills","ability","looking",
    "seeking","opportunity","responsibilities","requirements","qualifications",
    "position","company","candidate","candidates","job","working","environment",
    "across","within","while","well","highly","including","related","relevant",
    "ensure","support","build","develop","drive","create","manage","lead",
    "provide","new","using","used","make","like","just","very","only","also",
}

MOTIVATIONAL_QUOTES = [
    "The job market is brutal right now — but every rejection is just bad luck, not a verdict on you. 💜",
    "2024-2025 is the hardest job market in a decade. You are not failing. The system is broken. Keep going. 🔥",
    "Every 'we went with another candidate' email is one step closer to the one that says yes. 🎯",
    "You have skills. You have drive. The right company just hasn't seen your application yet. 🚀",
    "Hiring is broken. Ghosting is rude. 500 applicants per role is insane. None of this is your fault. 💪",
    "The goal isn't to avoid rejection — it's to outlast it. You got this. ⚡",
]

SEARCH_QUIPS = [
    "Hunting through the listings so you don't have to stare at a blank search bar...",
    "Filtering out the 'rockstar ninja guru' job descriptions for you...",
    "Removing every '5 years experience required, $15/hr' scam post...",
    "Finding the rare companies that actually want new grads...",
    "Scraping the web so you can go touch grass for a minute...",
]

# ── Hero section ───────────────────────────────────────────────────────────────
st.markdown(f"""
<div class="hero-box">
  <p class="hero-title">🚀 LaunchPad</p>
  <p style="font-size:1.1rem;font-weight:600;color:#c4b5fd;margin:0 0 0.5rem 0;">
    Job Search Built for New Grads in a Brutal Market
  </p>
  <p class="hero-sub">
    Finds entry-level & new grad roles · Filters out internships automatically ·
    Scores every listing with an ATS engine · Shows only real matches ≥ 85/100
  </p>
</div>
<div class="vibe-banner">
  💬 &nbsp; {random.choice(MOTIVATIONAL_QUOTES)}
</div>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configure Your Search")

    new_grad_mode = st.toggle("🎓 New Grad Mode", value=True,
        help="ON = appends 'entry level' + 'new grad' to searches and auto-removes internships")
    if new_grad_mode:
        st.success("✅ Entry-level only · Internships blocked")
    else:
        st.info("Showing all seniority levels")

    st.markdown("---")
    st.markdown("**What roles are you after?**")

    selected_presets = []
    for preset_name, terms in ROLE_PRESETS.items():
        default_on = "AI Safety" in preset_name or "AI / Agent" in preset_name or "Data Eng" in preset_name
        if st.checkbox(preset_name, value=default_on):
            selected_presets.extend(terms)

    custom_raw = st.text_input("✏️ Add your own roles (comma-separated)", "",
                                placeholder="e.g. product manager, UX researcher")
    if custom_raw.strip():
        selected_presets += [t.strip() for t in custom_raw.split(",") if t.strip()]

    if selected_presets:
        st.caption(f"🎯 {len(selected_presets)} role type(s) selected")
    else:
        st.warning("Pick at least one role above ☝️")

    st.markdown("---")
    st.markdown("**📍 Location**")
    location       = st.text_input("City / State", "San Francisco, CA")
    include_remote = st.checkbox("🌐 Include remote roles", value=True)

    st.markdown("---")
    st.markdown("**🔍 Search depth**")
    hours_old        = st.slider("Posted within (hours)", 24, 336, 168, step=24,
                                  help="168 h = 7 days. Shorter = fresher but fewer results.")
    results_per_site = st.slider("Results per site per search", 5, 30, 15)

    st.markdown("---")
    st.markdown("**🗂️ Job boards**")
    col_a, col_b, col_c = st.columns(3)
    use_linkedin  = col_a.checkbox("LinkedIn",  value=True)
    use_indeed    = col_b.checkbox("Indeed",    value=True)
    use_glassdoor = col_c.checkbox("Glassdoor", value=True)
    sites = [s for s, on in [("linkedin", use_linkedin),
                               ("indeed",   use_indeed),
                               ("glassdoor",use_glassdoor)] if on]

    st.markdown("---")
    st.markdown("**🎚️ Score filter**")
    min_score = st.slider("Show jobs with ATS score ≥", 10, 95, 85)
    st.caption("85 = strong match only. Drop to 60 to see more options.")

    st.markdown("---")
    st.markdown("**📄 Your Resume**")
    st.caption("Upload your resume — the ATS engine reads it to score jobs.")
    uploaded = st.file_uploader("PDF or DOCX", type=["pdf","docx"], label_visibility="collapsed")
    parsed_resume = ""
    if uploaded is not None:
        raw_bytes = uploaded.read()
        name = uploaded.name.lower()
        if name.endswith(".pdf"):
            if _PDF:
                with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
                    parsed_resume = "\n".join(p.extract_text() or "" for p in pdf.pages)
                st.success("✅ Resume loaded from PDF")
            else:
                st.warning("Run: pip install pdfplumber")
        elif name.endswith(".docx"):
            if _DOCX:
                doc = DocxDocument(io.BytesIO(raw_bytes))
                parsed_resume = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
                st.success("✅ Resume loaded from DOCX")
            else:
                st.warning("Run: pip install python-docx")

    resume_text = st.text_area(
        "Or paste / edit your resume here:",
        value=parsed_resume if parsed_resume else DEFAULT_RESUME,
        height=200,
        label_visibility="collapsed",
    )
    st.caption("💡 The more detail here, the better the ATS matching.")

# ── Scoring engine ─────────────────────────────────────────────────────────────

def clean(text: str) -> str:
    text = str(text or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s\+#/]", " ", text)).strip()

def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z][a-z0-9\+#/\.]{1,}", text.lower())
    uni   = [w for w in words if w not in STOPWORDS and len(w) > 2]
    bi    = [f"{uni[i]} {uni[i+1]}" for i in range(len(uni)-1)]
    return uni + bi

def extract_skills(text: str, top_n: int = 80) -> list[str]:
    return [t for t, _ in Counter(tokenize(clean(text))).most_common(top_n)]

def has_blocker(text: str):
    found = []
    for pat in BLOCKERS:
        m = re.search(pat, text, re.IGNORECASE)
        if m: found.append(m.group(0))
    return bool(found), found

def entry_level_count(text: str) -> int:
    return sum(1 for p in ENTRY_SIGNALS if re.search(p, text, re.IGNORECASE))

def is_internship(title: str) -> bool:
    return bool(INTERN_PATTERNS.search(title or ""))

def ats_score(resume_skills, job_text, job_sim, title, search_term):
    jl = job_text.lower()

    job_tokens   = set(tokenize(clean(job_text)))
    matched      = [s for s in resume_skills if s in jl]
    skill_rate   = len(matched) / max(len(job_tokens) * 0.15, 1)
    skill_score  = min(skill_rate, 1.0)

    n_signals    = entry_level_count(jl)
    level_score  = min(n_signals / 3, 1.0)

    raw    = 0.45 * skill_score + 0.35 * float(job_sim) + 0.20 * level_score
    scaled = min(int(raw * 185), 100)

    title_words  = set(re.findall(r"[a-z]+", (title or "").lower()))
    search_words = set(re.findall(r"[a-z]+", (search_term or "").lower())) - STOPWORDS
    title_bonus  = 8 if len(title_words & search_words) >= 2 else (4 if len(title_words & search_words) == 1 else 0)
    entry_bonus  = min(n_signals * 8, 20)

    final = min(scaled + title_bonus + entry_bonus, 100)

    blocked, blockers = has_blocker(jl)
    if blocked:
        final = min(final, 30)

    if   final >= 85: label, css = "🟢 STRONG MATCH", "strong"
    elif final >= 70: label, css = "🟡 GOOD MATCH",   "good"
    elif final >= 50: label, css = "🟠 WEAK MATCH",   "weak"
    else:             label, css = "🔴 SKIP",          "skip"

    return {
        "match_score":    final,
        "priority":       label,
        "priority_css":   css,
        "matched_skills": ", ".join(matched[:12]),
        "blockers":       ", ".join(blockers[:3]) if blockers else "",
        "entry_signals":  n_signals,
        "_skill_pct":     round(skill_score * 100),
        "_tfidf_pct":     round(float(job_sim) * 100),
        "_level_pct":     round(level_score * 100),
    }

def score_all(df: pd.DataFrame, resume: str) -> pd.DataFrame:
    if df.empty:
        return df
    resume_clean  = clean(resume)
    resume_skills = extract_skills(resume_clean, 80)
    job_texts     = df["description"].fillna("").apply(clean).tolist()
    corpus        = [resume_clean] + job_texts
    vec           = TfidfVectorizer(ngram_range=(1,2), max_features=12000, min_df=1)
    mat           = vec.fit_transform(corpus)
    sims          = cosine_similarity(mat[0:1], mat[1:]).flatten()

    rows = []
    for i, (_, row) in enumerate(df.iterrows()):
        job_text = " ".join([str(row.get(c,"") or "") for c in ["description","title","company"]])
        rows.append(ats_score(resume_skills, job_text, sims[i],
                               str(row.get("title","")), str(row.get("search_term",""))))

    return pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)

def safe_url(val) -> str:
    s = str(val or "").strip()
    return "" if s.lower() in ("nan","none","") else s

def fmt_salary(row) -> str:
    lo, hi = row.get("min_amount"), row.get("max_amount")
    intv   = str(row.get("interval","") or "")
    try:
        if pd.notna(lo) and pd.notna(hi):   return f"${float(lo):,.0f}–${float(hi):,.0f} {intv}".strip()
        if pd.notna(lo):                     return f"${float(lo):,.0f}+ {intv}".strip()
    except Exception: pass
    return ""

def build_terms(presets, new_grad):
    if not new_grad: return presets
    out = []
    for t in presets:
        out.append(f"entry level {t}")
        out.append(f"new grad {t}")
    return out

def score_bar_html(pct: int, color: str = "#7c3aed") -> str:
    return f"""
    <div class="score-bar-wrap">
      <div class="score-bar-fill" style="width:{pct}%;background:{color};"></div>
    </div>"""

def skill_pills_html(skills_str: str) -> str:
    if not skills_str or skills_str == "nan": return ""
    pills = "".join(f'<span class="skill-pill">{s.strip()}</span>'
                    for s in skills_str.split(",") if s.strip())
    return f'<div style="margin:0.4rem 0">{pills}</div>'

def blocker_pills_html(blockers_str: str) -> str:
    if not blockers_str or blockers_str == "nan": return ""
    pills = "".join(f'<span class="blocker-pill">🚫 {b.strip()}</span>'
                    for b in blockers_str.split(",") if b.strip())
    return f'<div style="margin:0.4rem 0">{pills}</div>'

# ── Score circle helper ────────────────────────────────────────────────────────
def score_circle(score: int, css_class: str) -> str:
    if   css_class == "strong": color = "#34d399"
    elif css_class == "good":   color = "#fbbf24"
    elif css_class == "weak":   color = "#f97316"
    else:                       color = "#64748b"
    circ = 2 * 3.14159 * 20
    dash = circ * score / 100
    return f"""
    <svg width="60" height="60" viewBox="0 0 60 60">
      <circle cx="30" cy="30" r="20" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="5"/>
      <circle cx="30" cy="30" r="20" fill="none" stroke="{color}" stroke-width="5"
              stroke-dasharray="{dash:.1f} {circ:.1f}"
              stroke-dashoffset="{circ/4:.1f}" stroke-linecap="round"/>
      <text x="30" y="35" text-anchor="middle" fill="{color}"
            font-size="13" font-weight="800" font-family="Inter">{score}</text>
    </svg>"""

# ── Main search ────────────────────────────────────────────────────────────────
raw_path = OUT / "jobs_raw.csv"

btn_col1, btn_col2 = st.columns([3, 1])
run_search  = btn_col1.button("🚀  Search & Score Jobs", type="primary", use_container_width=True)
load_cached = btn_col2.button("📂  Load Last Results",              use_container_width=True)

if run_search:
    if not selected_presets:
        st.warning("☝️ Select at least one role type (or add your own) in the sidebar.")
        st.stop()
    if not sites:
        st.warning("Select at least one job board in the sidebar.")
        st.stop()

    terms = build_terms(selected_presets, new_grad_mode)
    frames, errors = [], []
    progress = st.progress(0)
    status   = st.empty()
    total    = len(terms)

    for i, term in enumerate(terms):
        quip = random.choice(SEARCH_QUIPS)
        status.markdown(f"""
        <div style="background:rgba(124,58,237,0.15);border:1px solid rgba(124,58,237,0.3);
                    border-radius:12px;padding:0.75rem 1.2rem;color:#c4b5fd;font-size:0.9rem;">
          🔍 &nbsp; <strong>{term}</strong> &nbsp;·&nbsp; {i+1}/{total} &nbsp;·&nbsp; <em>{quip}</em>
        </div>""", unsafe_allow_html=True)
        progress.progress((i + 1) / total)
        try:
            df_t = scrape_jobs(
                site_name=sites, search_term=term, location=location,
                results_wanted=results_per_site, hours_old=hours_old,
                fetch_description=True, country_indeed="USA",
            )
            if df_t is not None and not df_t.empty:
                df_t["search_term"] = term
                frames.append(df_t)
        except Exception as e:
            errors.append(f"'{term}' — {e}")
        time.sleep(1.5)

    progress.empty(); status.empty()

    if errors:
        with st.expander(f"⚠️ {len(errors)} search hiccup(s) — click to see"):
            for e in errors: st.write(f"- {e}")

    if not frames:
        st.markdown("""
        <div style="text-align:center;padding:3rem;color:#64748b;">
          <div style="font-size:3rem">😔</div>
          <div style="font-size:1.1rem;font-weight:600;color:#94a3b8;margin-top:1rem">
            Nothing came back. The job boards might be rate-limiting right now.
          </div>
          <div style="font-size:0.85rem;margin-top:0.5rem">
            Try: a broader location, longer time window, or just wait a few minutes and retry.
          </div>
        </div>""", unsafe_allow_html=True)
        st.stop()

    raw = pd.concat(frames, ignore_index=True)
    raw = raw[raw["title"].notna() & raw["company"].notna()]
    before = len(raw)

    if new_grad_mode:
        raw = raw[~raw["title"].apply(is_internship)]
        removed = before - len(raw)
        if removed:
            st.info(f"🚫 Filtered out {removed} internship / co-op listings.")

    has_url = raw["job_url"].notna() & (~raw["job_url"].astype(str).str.strip().isin(["","nan"]))
    raw = pd.concat([
        raw[has_url].drop_duplicates(subset=["job_url"], keep="first"),
        raw[~has_url].drop_duplicates(subset=["title","company"], keep="first"),
    ], ignore_index=True).drop_duplicates(subset=["title","company"], keep="first")

    raw["salary_display"] = raw.apply(fmt_salary, axis=1)
    raw.to_csv(raw_path, index=False)

    with st.spinner(f"Running ATS engine on {len(raw)} listings…"):
        scored = score_all(raw, resume_text)

    scored.to_csv(OUT / "jobs_ranked.csv", index=False)
    st.session_state["jobs"] = scored
    strong = len(scored[scored["match_score"] >= 85])
    st.markdown(f"""
    <div style="background:rgba(52,211,153,0.1);border:1px solid rgba(52,211,153,0.3);
                border-radius:14px;padding:1rem 1.5rem;color:#34d399;font-weight:600;">
      ✅ &nbsp; Scored <strong>{len(scored)}</strong> jobs —
      <strong>{strong}</strong> are strong matches (≥ 85) 🎯
    </div>""", unsafe_allow_html=True)

elif load_cached:
    ranked = OUT / "jobs_ranked.csv"
    if ranked.exists():
        st.session_state["jobs"] = pd.read_csv(ranked)
        st.success(f"Loaded {len(st.session_state['jobs'])} cached jobs.")
    elif raw_path.exists():
        with st.spinner("Scoring saved jobs…"):
            raw    = pd.read_csv(raw_path)
            scored = score_all(raw, resume_text)
            scored.to_csv(OUT / "jobs_ranked.csv", index=False)
            st.session_state["jobs"] = scored
        st.success(f"Scored {len(scored)} cached jobs.")
    else:
        st.markdown("""
        <div style="text-align:center;padding:2rem;color:#64748b;">
          <div style="font-size:2.5rem">🗂️</div>
          <div style="color:#94a3b8;margin-top:0.5rem">No saved results yet — run a search first!</div>
        </div>""", unsafe_allow_html=True)

# ── Results ────────────────────────────────────────────────────────────────────
if "jobs" in st.session_state:
    df = st.session_state["jobs"].copy()

    df = df[df["match_score"] >= min_score]
    if not include_remote and "is_remote" in df.columns:
        df = df[df["is_remote"].astype(str).str.lower() != "true"]
    df = df.sort_values("match_score", ascending=False).reset_index(drop=True)

    # Stats row
    total_jobs = len(df)
    strong_ct  = len(df[df["match_score"] >= 85])
    good_ct    = len(df[(df["match_score"] >= 70) & (df["match_score"] < 85)])
    avg_score  = round(df["match_score"].mean()) if total_jobs else 0

    st.markdown(f"""
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-number">{total_jobs}</div>
        <div class="stat-label">Jobs Found</div>
      </div>
      <div class="stat-card">
        <div class="stat-number" style="color:#34d399">{strong_ct}</div>
        <div class="stat-label">Strong Matches</div>
      </div>
      <div class="stat-card">
        <div class="stat-number" style="color:#fbbf24">{good_ct}</div>
        <div class="stat-label">Good Matches</div>
      </div>
      <div class="stat-card">
        <div class="stat-number">{avg_score}/100</div>
        <div class="stat-label">Avg ATS Score</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # Filter row
    fc1, fc2, fc3 = st.columns(3)
    filter_priority = fc1.multiselect(
        "Filter by match level",
        ["🟢 STRONG MATCH","🟡 GOOD MATCH","🟠 WEAK MATCH","🔴 SKIP"],
        default=[],
        placeholder="All levels",
    )
    filter_site = fc2.multiselect(
        "Job board",
        sorted(df["site"].dropna().unique().tolist()) if "site" in df.columns else [],
        default=[],
        placeholder="All boards",
    )
    filter_kw = fc3.text_input("🔎 Search by title or company", "", placeholder="e.g. Google, data engineer…")

    if filter_priority: df = df[df["priority"].isin(filter_priority)]
    if filter_site:     df = df[df["site"].isin(filter_site)]
    if filter_kw:
        kw = filter_kw.lower()
        df = df[
            df["title"].fillna("").str.lower().str.contains(kw, regex=False) |
            df["company"].fillna("").str.lower().str.contains(kw, regex=False)
        ]

    if df.empty:
        st.markdown(f"""
        <div style="text-align:center;padding:3rem;">
          <div style="font-size:3rem">🧐</div>
          <div style="font-size:1.1rem;font-weight:600;color:#94a3b8;margin-top:1rem">
            No jobs pass ATS ≥ {min_score} with these filters.
          </div>
          <div style="font-size:0.85rem;color:#64748b;margin-top:0.5rem">
            Slide the min score down in the sidebar, or try different role types.
          </div>
        </div>""", unsafe_allow_html=True)
        st.stop()

    st.markdown(f"<p style='color:#64748b;font-size:0.85rem'><strong style='color:#e2e8f0'>{len(df)}</strong> jobs match your filters</p>",
                unsafe_allow_html=True)

    # Job cards
    for _, row in df.iterrows():
        css      = str(row.get("priority_css","skip"))
        score    = int(row.get("match_score", 0))
        priority = str(row.get("priority",""))
        sal      = str(row.get("salary_display","") or "")
        remote   = str(row.get("is_remote","")).lower() == "true"
        signals  = int(row.get("entry_signals", 0) or 0)
        matched  = str(row.get("matched_skills","") or "")
        blockers = str(row.get("blockers","") or "")
        sk_pct   = int(row.get("_skill_pct",  0) or 0)
        tf_pct   = int(row.get("_tfidf_pct",  0) or 0)
        lv_pct   = int(row.get("_level_pct",  0) or 0)
        desc     = str(row.get("description","") or "")
        url      = safe_url(row.get("job_url",""))

        entry_badge = '<span class="entry-badge">🎓 Entry-friendly</span>' if signals >= 1 else ""
        remote_tag  = '<span class="entry-badge" style="background:rgba(6,182,212,0.15);color:#67e8f9;border-color:rgba(6,182,212,0.3)">🌐 Remote</span>' if remote else ""
        sal_tag     = f'<span style="color:#94a3b8">💰 {sal}</span>' if sal else ""
        site_tag    = f'<span style="color:#64748b">via {row.get("site","")}</span>'
        search_tag  = f'<span style="color:#475569">· {row.get("search_term","")}</span>'

        sc_badge_cls = "score-" + css
        circle_svg   = score_circle(score, css)

        st.markdown(f"""
        <div class="job-card {css}">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem">
            <div style="flex:1">
              <div class="job-title">{row.get('title','')} {entry_badge}{remote_tag}</div>
              <div class="job-company">{row.get('company','')}</div>
              <div class="job-meta">
                <span>📍 {row.get('location','')}</span>
                {sal_tag}
                {site_tag} {search_tag}
              </div>

              <div style="display:flex;gap:2rem;margin:0.6rem 0 0.3rem">
                <div>
                  <div style="font-size:0.68rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em">Skill Match</div>
                  {score_bar_html(sk_pct, "#a78bfa")}
                  <div style="font-size:0.75rem;color:#a78bfa;font-weight:600">{sk_pct}%</div>
                </div>
                <div>
                  <div style="font-size:0.68rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em">Semantic Fit</div>
                  {score_bar_html(tf_pct, "#67e8f9")}
                  <div style="font-size:0.75rem;color:#67e8f9;font-weight:600">{tf_pct}%</div>
                </div>
                <div>
                  <div style="font-size:0.68rem;color:#64748b;text-transform:uppercase;letter-spacing:0.06em">Level Fit</div>
                  {score_bar_html(lv_pct, "#34d399")}
                  <div style="font-size:0.75rem;color:#34d399;font-weight:600">{lv_pct}%</div>
                </div>
              </div>

              {skill_pills_html(matched)}
              {blocker_pills_html(blockers)}
            </div>
            <div style="text-align:center;min-width:60px">
              {circle_svg}
              <div style="margin-top:0.3rem">
                <span class="score-badge {sc_badge_cls}">{priority.split()[1] if len(priority.split()) > 1 else priority}</span>
              </div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # Description expander + Apply button (Streamlit native — can't put link_button in html)
        col_desc, col_apply = st.columns([3, 1])
        with col_desc:
            if desc and desc not in ("nan","") and len(desc) > 30:
                with st.expander("📄 Show job description"):
                    st.write(desc[:4000] + ("…" if len(desc) > 4000 else ""))
        with col_apply:
            if url:
                st.link_button("🔗  Apply Now  →", url, use_container_width=True, type="primary")
            else:
                st.caption("_(search company website)_")

        st.markdown("<div style='height:0.25rem'></div>", unsafe_allow_html=True)

    st.markdown("---")
    csv_bytes = df.to_csv(index=False).encode()
    st.download_button(
        "⬇️  Download all results as CSV",
        csv_bytes, "launchpad_jobs.csv", "text/csv",
        use_container_width=True,
    )
