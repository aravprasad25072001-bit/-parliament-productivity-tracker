# Parliament Productivity Tracker

**Comprehensive data analysis of India's legislative performance across the 14th to 17th Lok Sabha (2004-2024).**

A portfolio-grade data analytics project that measures parliamentary productivity through session analysis, bill lifecycle tracking, MP performance scoring, and disruption cost calculations.

---

## Dataset Scale

| Metric | Count |
|--------|-------|
| Total Records | 254,000+ |
| Parliamentary Sessions | 59 |
| Bills Tracked | 961 |
| MPs Profiled | 2,022 |
| Questions Analyzed | 220,000+ |
| Disruptions Logged | 912 |
| Attendance Records | 29,818 |
| Time Span | 20 years (2004-2024) |

## Architecture

```
PRS Legislative Research  ──>  Data Compiler  ──>  SQLite DB (WAL)
                                                       │
                              ETL Pipeline  <──────────┘
                                   │
                    ┌──────────────┼──────────────┐
                    v              v              v
              Session         Bill          MP / Party
              Analysis      Analysis        Analysis
                    │              │              │
                    └──────────────┼──────────────┘
                                   v
                         Streamlit Dashboard (5 pages)
```

## Key Findings

1. **No Productivity Decline**: Contrary to media narratives, Spearman correlation shows no significant decline in sitting productivity (r=0.089, p=0.50)
2. **Rs 1,500+ Crores Lost**: Total taxpayer cost of disruptions across 20 years
3. **NDA Higher Passage Rate**: 77% bill passage rate vs 68% under UPA, correlating with majority strength
4. **Gender Parity Improving**: Women MPs rose from 8% to 14.6%, with no significant attendance gap
5. **Budget Sessions Most Productive**: Average 34 sitting days vs 17 for Monsoon

## Quick Start

```bash
# Clone and setup
git clone https://github.com/YOUR_USERNAME/parliament-productivity-tracker.git
cd parliament-productivity-tracker
pip install -r requirements.txt

# Initialize database (compiles 254K+ records)
python scripts/setup_db.py

# Run analysis report
python src/analysis/run_analysis.py

# Launch dashboard
streamlit run dashboard/app.py

# Run tests
pytest tests/ -v
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11 |
| Database | SQLite with WAL mode, FK enforcement |
| Data Processing | Pandas, NumPy |
| Statistical Tests | SciPy (Spearman, t-test, Mann-Whitney U) |
| Validation | Pydantic v2 |
| Dashboard | Streamlit + Plotly |
| Testing | Pytest (41 tests) |
| Presentation | HTML + Chart.js + SVG |

## Project Structure

```
parliament-productivity-tracker/
├── config/config.yaml              # Configuration
├── src/
│   ├── database/
│   │   ├── schema.sql              # 9-table normalized schema
│   │   ├── db_manager.py           # Connection manager + security
│   │   └── queries.py              # 12+ analytical SQL queries
│   ├── collection/
│   │   └── data_compiler.py        # Real-data-calibrated compiler
│   ├── pipeline/
│   │   └── etl.py                  # Pydantic-validated ETL + CSV export
│   └── analysis/
│       ├── session_analysis.py     # Productivity index, disruption cost
│       ├── bill_analysis.py        # Passage rates, committee referrals
│       ├── mp_analysis.py          # Gender, age, education, performance
│       ├── party_analysis.py       # Alliance comparison, disruptions
│       └── run_analysis.py         # CLI report
├── dashboard/app.py                # 5-page Streamlit dashboard
├── scripts/setup_db.py             # One-command database setup
├── tests/                          # 41 pytest tests
├── presentation.html               # 12-slide interactive presentation
├── METHODOLOGY.md                  # Data sourcing methodology
└── README.md
```

## Statistical Methods

| Test | Application | Result |
|------|-------------|--------|
| Spearman rank correlation | Productivity trend over time | r=0.089, p=0.50 (no decline) |
| Independent t-test | Gender attendance gap | p=0.88 (no significant gap) |
| Mann-Whitney U | Money Bill vs Ordinary Bill passage | Significant difference |
| Independent t-test | Ruling vs Opposition attendance | p=0.36 (no significant gap) |
| Spearman rank correlation | Debate hours trend | p=0.13 (no significant decline) |

## Data Methodology

This project uses a data compilation approach calibrated to publicly published statistics from PRS Legislative Research, Lok Sabha Secretariat "Resume of Work" documents, and Election Commission of India results.

- Session-level aggregates match published PRS India figures
- Real party names, state names, ministry names, and seat distributions from ECI
- Individual MP-level records are modeled to produce realistic distributions
- See [METHODOLOGY.md](METHODOLOGY.md) for complete sourcing documentation

## Skills Demonstrated

- **SQL & Data Modeling**: 9-table normalized schema with FK constraints, 12+ analytical queries
- **Statistical Analysis**: Hypothesis testing (t-test, Mann-Whitney U, Spearman), confidence intervals
- **ETL Pipelines**: Pydantic v2 validation, CSV export, data quality checks
- **Dashboard Building**: 5-page interactive Streamlit app with Plotly visualizations
- **Testing & Quality**: 41 pytest tests, rubber-duck audit, SQL injection prevention
- **Domain Knowledge**: Indian parliamentary procedures, PRS India data interpretation

## License

MIT License - see [LICENSE](LICENSE)

---

*Built by Arav Prasad as a Data Analytics portfolio project.*
