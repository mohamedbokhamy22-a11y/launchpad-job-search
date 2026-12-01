"""
Job search configuration — edit this file to change targets, filters, and resume.
"""

# ── Search targets ─────────────────────────────────────────────────────────────
# Each entry: (search_term, results_per_site, hours_old)
SEARCHES = [
    # AI Safety / Evaluation
    ("AI safety researcher",           15, 168),
    ("AI evaluation engineer",         15, 168),
    ("AI agent engineer",              15, 168),
    ("LLM evaluation",                 10, 168),
    ("AI red team",                    10, 168),
    # Data / ML Engineering
    ("data engineer AI",               15, 168),
    ("machine learning engineer",      15, 168),
    ("AI engineer",                    15, 168),
    # Risk / Quant / Analytics
    ("quantitative analyst",           10, 168),
    ("risk analyst data",              10, 168),
    ("financial data analyst",         10, 168),
]

SITES        = ["linkedin", "indeed", "glassdoor"]
LOCATION     = "San Francisco, CA"
REMOTE_ALSO  = True          # include remote roles
HOURS_OLD    = 168           # 7 days
FETCH_DESC   = True          # fetch full job descriptions (slower but needed for matching)

# ── Scoring weights ────────────────────────────────────────────────────────────
# Used by match_jobs.py to weight the LLM's sub-scores
WEIGHT_SKILLS   = 0.35   # technical skill overlap
WEIGHT_ROLE_FIT = 0.30   # role type match (researcher vs engineer vs analyst)
WEIGHT_GROWTH   = 0.20   # learning / career growth potential
WEIGHT_LOCATION = 0.15   # location / remote fit

# ── Resume summary (what the LLM uses to score fit) ───────────────────────────
RESUME = """
Name: Mohamed Bokhamy
Role target: AI Safety Researcher, AI Agent Engineer, AI Evaluation Engineer,
             Data Engineer (AI/ML), Risk Analyst, Quantitative Analyst

Education: BA Business Intelligence (STEM), Augustana College, May 2026, GPA 3.3
Concentrations: Finance & Marketing
Coursework: Statistical Methods, Econometrics, Machine Learning Fundamentals,
            Database Systems, Business Analytics
Available: immediately | Location: open to San Francisco on-site; open to remote

Core strengths:
- AI agent monitoring & evaluation: built multi-dataset eval (OOD, adversarial,
  novel failure) for an agent trace monitoring case study; designed LLM-as-judge
  monitor (Claude Haiku) with structured rubric; failure taxonomy design; threat
  model framing (Greenblatt AI Control, Anthropic Sabotage Evals, METR)
- Production Claude API: pipeline with automated validation catching 35% of
  malformed outputs before delivery; daily/hourly failure review loop
- MCP orchestration: multi-service prototype (Box, Slack, GitHub, Jira) with
  tool routing, OAuth handling, retry logic, event logging
- Autonomous agents: variance detection agent flagging $1.28B anomaly in $70B
  NYC budget dataset; capital stress testing with 10,000-path Monte Carlo (SciPy)
- Data engineering: dbt/Snowflake, Python (Pandas, NumPy, SciPy, Scikit-learn),
  SQL, Kafka, Airflow, Docker, Power BI, Tableau
- Risk & quant: reverse stress testing, Monte Carlo simulation, sensitivity
  tornado analysis, Basel III capital ratio monitoring

Work history:
- Data Engineer Intern, Spiralogics (Sep 2025–present): Claude API pipeline,
  MCP orchestration, dbt/Snowflake, security audit log analysis
- Revenue Analyst, MidAmerican Energy (Jul 2026–present): forecasting, Power BI,
  billing error investigation
- Financial & Data Analytics Intern, Kitea $500M retail (Feb–Aug 2025): SQL,
  Power BI, 18% forecast accuracy improvement
- Founder & Operator, AZAGS Enterprises (2019–2025): e-commerce, 10K+ monthly
  transactions, SQL backend, VBA automation
- Financial Analyst, LEONI Wiring Systems (2021–2022): $320K cost variance find

Languages: English (fluent), French (fluent), Arabic (native)

GitHub: github.com/mohamedbokhamy22-a11y
LinkedIn: linkedin.com/in/mohamedbokhamy
"""
