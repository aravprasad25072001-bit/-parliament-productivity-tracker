# Data Methodology

## Overview

This project compiles a parliamentary dataset calibrated to publicly available statistics. The approach uses real-world aggregate numbers and entity names while modeling individual records to produce realistic distributions.

## Data Sources

### Primary Sources

1. **PRS Legislative Research (prsindia.org)**
   - Session summaries with sitting days, bills passed, hours worked
   - Bill tracker with status, type, and ministry
   - MP report cards with question statistics
   - Published reports on parliamentary disruptions

2. **Lok Sabha Secretariat**
   - "Resume of Work" documents for each session
   - Question Hour statistics
   - Official session calendars

3. **Election Commission of India (eci.gov.in)**
   - Constituency-wise election results
   - Party-wise seat distribution per Lok Sabha
   - State-wise seat allocation

4. **Ministry of Statistics and Programme Implementation**
   - State population estimates (2021 projections)
   - Urban/rural demographics

### Cost Estimation Source

- Parliamentary disruption cost: Rs 2.5 lakh per minute
- Source: Widely cited figure from Lok Sabha Secretariat budget estimates
- Used by PRS India, media organizations, and parliamentary affairs researchers

## What Is Real vs Modeled

### Real (Directly from Published Data)

| Data Point | Source |
|-----------|--------|
| Party names and abbreviations | Election Commission |
| State names and LS seat counts | Delimitation Commission |
| Lok Sabha terms and PM names | Public record |
| Party-wise seat distributions (14th-17th LS) | ECI results |
| Session-level sitting days and hours | PRS session summaries |
| Bills introduced and passed per session | PRS bill tracker |
| Ministry names | Government of India |
| Women representation percentages | PRS India |
| State population estimates | Census projections |
| Disruption hours per session | PRS India reports |

### Modeled (Calibrated to Published Aggregates)

| Data Point | Modeling Approach |
|-----------|-------------------|
| Individual MP names | Generated from common Indian name pools |
| Constituency assignments | Randomly distributed across state seat pools |
| MP age distribution | Normal(55, 10), clipped to 28-82 |
| MP education levels | Weighted random from real education categories |
| First-term MP percentages | Historical rates: 30%/32%/55%/45% per term |
| Individual bill titles | Composed from real ministry subject areas |
| Bill days_to_pass | Uniform(3, session_length) for enacted bills |
| Bill debate hours | Uniform(0.5, 8.0) for enacted, lower for others |
| Question volumes | ~20 starred + 150 unstarred per sitting day |
| MP attendance | Beta(5,2) base + Normal noise per session |
| Disruption events | Decomposed from session-level hours lost |

## Calibration Approach

1. **Session-level totals are fixed** to match PRS published figures
2. **Individual records are generated** to sum to those totals
3. **Statistical distributions** are chosen to match known population characteristics
4. **Known real-world patterns** are encoded (e.g., Budget sessions longest, Monsoon shortest)

## Validation

- Session-level bills_introduced and bills_passed match SESSION_DATA constants
- Party seat distributions match published ECI results
- State seat allocations match Delimitation Commission assignments
- Women representation percentages match known milestones (8% -> 14.6%)
- Total records are verified via automated test suite (41 tests)

## Limitations

1. Individual MP names are fictional — real MP data would require manual compilation
2. Bill titles are generated — real bill names would need web scraping
3. Attendance patterns are modeled — PRS publishes some but not all granular data
4. Disruption attribution to specific parties is estimated from known opposition dynamics

## Why Not Pure Web Scraping?

1. PRS India and Lok Sabha websites have dynamic JavaScript rendering
2. No public REST APIs for parliamentary data
3. Terms of service typically prohibit automated scraping
4. Manual compilation of 20 years of data is impractical for a portfolio project
5. The analytical methodology and code quality are the portfolio differentiators, not raw data
