# B2B SaaS - Demand Generation SQL Queries Reference

> Companion to `b2b_saas_demand_generation_high_er_document.md`.
> All queries are SQLite 3.x compatible. Reference "today" = `2026-06-01`.
> Database file: `b2b_saas_demand_generation_high.sqlite`

## Overview

This document provides **50 SQL queries** designed to demonstrate the full analytical surface of the Stratosend B2B SaaS demand generation dataset.

Queries are split into two pedagogical categories per the BI Blueprint section of the ER document:

| Category | Count | Style | Purpose |
|----------|-------|-------|---------|
| **Dashboard-style** (D1–D15) | 15 (30%) | Snapshot, aggregation-heavy, fixed metrics | Each query powers a specific L2/L3 dashboard widget |
| **Business-question-style** (B1–B35) | 35 (70%) | Diverse, exploratory, technique-varied | Each query answers a distinct ad-hoc analytical question |

## Query Index

### Dashboard-Style Queries (D1–D15)

| # | Title | Dashboard | Role | Category | Difficulty |
|---|-------|-----------|------|----------|------------|
| D1 | Quarterly Marketing P&L by Channel | CMO Quarterly P&L | CMO | CTE + Aggregation | Intermediate |
| D2 | Open Pipeline by Stage with Coverage Ratio | VP Sales Pipeline Health | VP Sales | Aggregation + Subquery | Intermediate |
| D3 | Blended CAC by Channel + Payback Period | CFO Unit Economics | CFO | CTE + Aggregation | Advanced |
| D4 | Quarterly Lead Cohort Maturity | CRO Cohort | CRO | CTE + Date Bucketing | Advanced |
| D5 | 12-Month Rolling Win Rate Trend | Executive Win Rate | Executive | Window Function | Advanced |
| D6 | Daily Funnel Snapshot (30-day trailing) | Daily Funnel | Demand Gen Manager | Date Bucketing | Basic |
| D7 | SDR 30-Day Productivity Board | SDR Productivity | SDR Manager | Aggregation + Join | Intermediate |
| D8 | AE Open Pipeline Board | AE Pipeline | VP Sales | Aggregation + Join | Intermediate |
| D9 | Active Campaign Plan-vs-Actual Tracker | Active Campaign Tracker | Demand Gen Manager | Multi-Join + Aggregation | Intermediate |
| D10 | Top Content This Week | Content Heatmap | Content Marketing | Aggregation + Date Filter | Basic |
| D11 | ABM Tier-1 7-Day Engagement Pulse | ABM Pulse | ABM Lead | Multi-Join + Date | Intermediate |
| D12 | Stale Opportunity Alert (30+ days) | Stale Opp Alert | VP Sales | Date Difference | Basic |
| D13 | MQL Aging Bucket | MQL Aging | Marketing Ops | Date Bucketing | Basic |
| D14 | Manager Team Rollup (self-FK) | Manager Rollup | VP Sales | Self-Join | Intermediate |
| D15 | Today's Weighted Forecast | Forecast | RevOps | Aggregation | Basic |

### Business-Question-Style Queries (B1–B35)

| # | Title | Subject Area | Role | Category | Difficulty |
|---|-------|--------------|------|----------|------------|
| B1 | Full Funnel: Lead → MQL → SQL → Opp → Won | A Demand | VP Marketing | CTE + Aggregation | Intermediate |
| B2 | MQL Aging by Source | A Demand | Marketing Ops | Date Math + Aggregation | Intermediate |
| B3 | Lead Scoring Decile vs Win Rate | A Demand | Marketing Ops | CTE + NTILE | Advanced |
| B4 | Disqualification Reason × Source Matrix | A Demand | Marketing Ops | Pivot + Aggregation | Intermediate |
| B5 | Persona × Seniority Conversion Matrix | A Demand | Marketing Ops | Pivot + Aggregation | Intermediate |
| B6 | Multi-Visit Lead Behavior Lift | A Demand | Analyst | Window + Filter | Advanced |
| B7 | Lead Source Quality Decay Over Quarters | A Demand | Analyst | CTE + Date Bucketing | Advanced |
| B8 | Top Campaigns by Influenced Pipeline | B Campaign | Demand Gen Manager | Multi-Join + Aggregation | Intermediate |
| B9 | Webinar End-to-End Funnel | B Campaign | Content Marketing | CTE + Multi-Join | Advanced |
| B10 | Campaign Type ROI Comparison | B Campaign | Demand Gen Manager | Aggregation + Join | Intermediate |
| B11 | First-Touch Winning Campaign Analysis | B Campaign | Demand Gen Manager | Multi-Join + Aggregation | Intermediate |
| B12 | Content Asset Influence on Won Pipeline | B Content | Content Marketing | Multi-Join + Aggregation | Advanced |
| B13 | Content Topic × Persona Affinity | B Content | Content Marketing | Pivot + Aggregation | Intermediate |
| B14 | Gated vs Ungated Content Conversion Lift | B Content | Marketing Ops | CTE + Aggregation | Intermediate |
| B15 | Email_Blast Reactivation of Dormant Leads | B Campaign | Demand Gen Manager | Date Difference + Filter | Advanced |
| B16 | Sales Cycle by Tier (Median + p90) | C Pipeline | VP Sales | Aggregation + Percentile | Intermediate |
| B17 | Stage-to-Stage Conversion + Median Days in Stage | C Pipeline | VP Sales | Self-Join + CTE | Advanced |
| B18 | Win/Loss Reason Matrix by Competitor & Industry | C Pipeline | RevOps | Pivot + Aggregation | Intermediate |
| B19 | Stage Regression Detection (Opps Moving Backwards) | C Pipeline | RevOps | Self-Join | Advanced |
| B20 | Forecast Variance — Predicted vs Actual | C Pipeline | RevOps | Date Math + Aggregation | Advanced |
| B21 | Slipped Opportunities — Close Date Pushed 2+ Times | C Pipeline | RevOps | Aggregation on history | Advanced |
| B22 | Open Pipeline Concentration Risk | C Pipeline | VP Sales | Window + Cumulative | Advanced |
| B23 | SDR SLA Compliance — MQL → First Email within 24h | D Productivity | SDR Manager | Date Difference + Self-Join | Advanced |
| B24 | AE Quota Attainment Ranking | D Productivity | VP Sales | Aggregation + Join | Basic |
| B25 | SDR Sequence Step Funnel Decay | D Productivity | SDR Manager | Aggregation by step | Basic |
| B26 | Reply Sentiment Distribution by Rep | D Productivity | SDR Manager | Pivot + Aggregation | Intermediate |
| B27 | Manager Team Rollup (Won ARR via self-FK) | D Productivity | VP Sales | Self-Join + Aggregation | Intermediate |
| B28 | Rep Ramp-Up Analysis (Hire → First Won) | D Productivity | VP Sales | Date Difference + Join | Intermediate |
| B29 | First-Touch vs Last-Touch vs W-Shaped Attribution | E Attribution | RevOps | CTE + Window | Advanced |
| B30 | Source × Tier Win Rate Pivot Matrix | E Attribution | Demand Gen Manager | Pivot + Aggregation | Intermediate |
| B31 | CAC Payback by Channel | E Attribution | CFO | CTE + Aggregation | Advanced |
| B32 | Influenced Pipeline Hidden in W-Shaped Credit | E Attribution | RevOps | Multi-Join + Filter | Advanced |
| B33 | ABM Multi-Stakeholder Coverage Depth | F ABM | ABM Lead | Multi-Join + Aggregation | Intermediate |
| B34 | ABM vs Non-ABM Win Rate Comparison | F ABM | VP Sales | Aggregation + Filter | Basic |
| B35 | Account Expansion — Customers with Multiple Wins | F ABM | RevOps | Aggregation + HAVING | Intermediate |

---

## Attribution Dimension Glossary

The word "channel" is overloaded in marketing analytics. Queries below use four *distinct* dimensions — do **not** join them as if they were the same:

| Dimension | Source column | Cardinality | Example values | Used by |
|-----------|---------------|-------------|----------------|---------|
| `campaign_type`     | `campaign.campaign_type`     | 8 | `Webinar`, `Paid_Search`, `ABM_Sequence`, … | D1 spend & pipeline, B10 |
| `campaign_code`     | `campaign.campaign_code`     | ~80 | `WBR-202505-059`, `ABM-202501-057`, … | B29 (all 3 CTEs), B11 |
| `source_code`       | `lead_source.source_code`    | 10 | `PAID_SEARCH_GOOGLE`, `WEBINAR_HOSTED`, … | D3, B30, B31 |
| `source_category`   | `lead_source.source_category`| 4 | `Inbound`, `Outbound`, `Partner`, `Event` | — (informational only) |

Rule of thumb: pick one dimension per query and stick with it. The earlier draft of D1 mixed `campaign_type` and `source_category` in a `FULL OUTER JOIN`, which produced rows that could never match — the fixed version below stays inside `campaign_type` end-to-end.

---

# Dashboard-Style Queries (D1–D15)

These queries each power a single dashboard widget. They tend to be aggregation-heavy and snapshot-oriented.

---

## D1: Quarterly Marketing P&L by Channel

**Dashboard:** CMO Quarterly P&L

**Business Context:** The CMO reviews marketing spend and resulting pipeline every quarter to decide budget reallocation for the next quarter. The question is: for every dollar spent on a given channel (lead source), how much **influenced pipeline ARR** did it generate? Channels with weak ROI get cut; channels with strong ROI get more budget. This widget on the CMO's dashboard shows the trend over the last 6 quarters.

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** CMO

```sql
-- Channel here = campaign_type. Only lead-sourced wins are attributable to a
-- campaign (direct-outbound opps with source_lead_id IS NULL are excluded — see note).
WITH spend AS (
  SELECT
    STRFTIME('%Y', c.start_date) || '-Q' ||
      ((CAST(STRFTIME('%m', c.start_date) AS INT) - 1) / 3 + 1) AS qtr,
    c.campaign_type AS channel,
    SUM(c.spend_to_date_usd) AS spend_usd
  FROM campaign c
  WHERE c.status = 'COMPLETED'
  GROUP BY qtr, c.campaign_type
),
pipeline AS (
  SELECT
    STRFTIME('%Y', o.actual_close_date) || '-Q' ||
      ((CAST(STRFTIME('%m', o.actual_close_date) AS INT) - 1) / 3 + 1) AS qtr,
    c.campaign_type AS channel,
    SUM(o.amount_usd) AS won_arr_usd
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  JOIN lead l ON l.id = o.source_lead_id
  JOIN campaign c ON c.id = l.source_campaign_id
  WHERE s.is_won = 1
  GROUP BY qtr, c.campaign_type
)
-- Portable equivalent of FULL OUTER JOIN spend ⨝ pipeline
SELECT
  s.qtr AS quarter,
  s.channel,
  ROUND(s.spend_usd, 0) AS spend_usd,
  ROUND(COALESCE(p.won_arr_usd, 0), 0) AS won_arr_usd,
  CASE WHEN s.spend_usd > 0
       THEN ROUND(COALESCE(p.won_arr_usd, 0) / s.spend_usd, 2)
       ELSE NULL END AS roi_ratio
FROM spend s
LEFT JOIN pipeline p ON s.qtr = p.qtr AND s.channel = p.channel
UNION ALL
SELECT
  p.qtr AS quarter,
  p.channel,
  0 AS spend_usd,
  ROUND(p.won_arr_usd, 0) AS won_arr_usd,
  NULL AS roi_ratio
FROM pipeline p
LEFT JOIN spend s ON s.qtr = p.qtr AND s.channel = p.channel
WHERE s.qtr IS NULL
ORDER BY quarter DESC, won_arr_usd DESC;
```

> Note: ~30% of opps are direct-outbound (`source_lead_id IS NULL`) and have no campaign attribution. They are excluded from `pipeline` by design — campaign ROI compares only campaign-influenced wins to campaign spend. To include them, add an "Outbound" bucket using `lead_source.source_category` and union it in, but be aware the channel dimensions are not directly comparable.

> SQLite note: The original wrote this as `FULL OUTER JOIN` (SQLite 3.39+). The version above uses the portable `LEFT JOIN … UNION ALL LEFT JOIN … WHERE … IS NULL` pattern that works on every SQL dialect.

**Expected Result Description:** ~30–50 rows (6 quarters × 5–10 channels). Each row shows the quarterly spend vs Won ARR for a channel, plus a `roi_ratio`. Top winners are usually `Webinar`, `ABM_Sequence`, and `Conference_Event` (1–5x ROI); weak performers tend to be `Paid_Social` and `Content_Syndication`.

---

## D2: Open Pipeline by Stage with Coverage Ratio

**Dashboard:** VP Sales Pipeline Health

**Business Context:** Every Monday the VP of Sales opens this dashboard to assess whether the team has enough open pipeline to hit quota. The classic SaaS heuristic is "3x coverage" — open pipeline should be ≥ 3× remaining quota. If coverage drops below 3x, urgent SDR activity is needed.

**Category:** Aggregation + Subquery
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
WITH pipe AS (
  SELECT
    s.stage_name,
    s.stage_order,
    COUNT(o.id) AS opp_count,
    SUM(o.amount_usd) AS open_arr_usd,
    SUM(o.amount_usd * s.typical_win_probability_pct / 100.0) AS weighted_arr_usd
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_closed = 0
  GROUP BY s.stage_name, s.stage_order
),
quota AS (
  SELECT SUM(quota_usd) AS total_quota_usd
  FROM sales_rep
  WHERE is_active = 1 AND role IN ('AE_SMB','AE_Mid','AE_Enterprise')
)
SELECT
  p.stage_name,
  p.opp_count,
  ROUND(p.open_arr_usd, 0) AS open_arr_usd,
  ROUND(p.weighted_arr_usd, 0) AS weighted_arr_usd,
  ROUND(p.open_arr_usd / NULLIF(q.total_quota_usd, 0), 2) AS stage_coverage_ratio,
  ROUND(SUM(p.open_arr_usd) OVER () / NULLIF(q.total_quota_usd, 0), 2) AS total_coverage_ratio
FROM pipe p, quota q
ORDER BY p.stage_order;
```

**Expected Result Description:** 5 rows (Discovery, Demo, Eval/POC, Proposal, Negotiation). Each shows opp count, open ARR, win-probability-weighted ARR, plus two coverage views: `stage_coverage_ratio` (this stage's open ARR / total team quota — a per-stage breakdown) and `total_coverage_ratio` (the classic "3x coverage" KPI: all open ARR / total team quota — same value on every row). The 3x heuristic targets `total_coverage_ratio`; the per-stage value just shows where pipeline is concentrated. Typically the bulk of pipeline lives in Discovery (60–70% of open opps).

---

## D3: Blended CAC by Channel + Payback Period

**Dashboard:** CFO Unit Economics

**Business Context:** The CFO needs to know what it cost to acquire each customer, broken down by channel. Blended CAC = total channel spend / new logo count. Payback period (in months) = CAC / monthly ARR. A healthy SaaS target is CAC payback < 18 months for SMB and < 24 months for Enterprise.

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business Role:** CFO

```sql
WITH won AS (
  SELECT
    o.id AS opp_id,
    o.amount_usd,
    o.account_id,
    o.source_id,
    ls.source_code,
    ls.source_category
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  JOIN lead_source ls ON ls.id = o.source_id
  WHERE s.is_won = 1
),
channel_spend AS (
  -- Spend allocated to source: use lead_source.typical_cost_per_lead × lead count
  -- as a proxy when actual campaign spend isn't tagged by source.
  SELECT
    ls.source_code,
    ls.source_category,
    ls.typical_cost_per_lead_usd * COUNT(l.id) AS spend_proxy_usd
  FROM lead_source ls
  LEFT JOIN lead l ON l.source_id = ls.id
  GROUP BY ls.id
),
channel_wins AS (
  SELECT source_code, COUNT(DISTINCT account_id) AS new_logos,
         SUM(amount_usd) AS won_arr_usd
  FROM won GROUP BY source_code
)
SELECT
  cs.source_code,
  cs.source_category,
  ROUND(cs.spend_proxy_usd, 0) AS spend_proxy_usd,
  COALESCE(cw.new_logos, 0) AS new_logos,
  ROUND(COALESCE(cw.won_arr_usd, 0), 0) AS won_arr_usd,
  ROUND(cs.spend_proxy_usd / NULLIF(cw.new_logos, 0), 0) AS cac_usd,
  ROUND((cs.spend_proxy_usd / NULLIF(cw.new_logos, 0)) /
        NULLIF(cw.won_arr_usd / NULLIF(cw.new_logos, 0) / 12, 0), 1) AS payback_months
FROM channel_spend cs
LEFT JOIN channel_wins cw ON cw.source_code = cs.source_code
-- Portable "NULLS LAST" for ASC (works on SQLite < 3.30 too)
ORDER BY cac_usd IS NULL, cac_usd ASC;
```

**Expected Result Description:** 10 rows (one per lead source). Lowest CAC is typically `OUTBOUND_SDR` (sunk-cost-only) and `PARTNER_REFERRAL` (essentially free). Highest CAC is `CONFERENCE_EVENT` due to high CPL. Payback period varies widely — channels with high ARR per Won (Enterprise-skewed) pay back faster despite high CAC.

---

## D4: Quarterly Lead Cohort Maturity

**Dashboard:** CRO Cohort

**Business Context:** The CRO wants to see how lead cohorts mature over time — does the Q1 cohort, after 6 months of nurturing, look better than the Q4 cohort after 2 months? This widget shows for each lead-creation quarter: total leads, % that became MQLs, % SQL, % Won — all measured as of TODAY. Older cohorts have had more time to convert.

**Category:** CTE + Date Bucketing
**Difficulty:** Advanced
**Business Role:** CRO

```sql
WITH lead_cohort AS (
  SELECT
    id,
    STRFTIME('%Y', created_at) || '-Q' ||
      ((CAST(STRFTIME('%m', created_at) AS INT) - 1) / 3 + 1) AS cohort_q,
    status,
    mql_date IS NOT NULL AS is_mql,
    sql_date IS NOT NULL AS is_sql,
    status = 'converted_to_contact' AS is_converted
  FROM lead
),
opp_wins AS (
  SELECT DISTINCT o.source_lead_id AS lead_id
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
),
cohort_summary AS (
  SELECT
    lc.cohort_q,
    COUNT(*) AS lead_count,
    SUM(CASE WHEN lc.is_mql THEN 1 ELSE 0 END) AS mql_count,
    SUM(CASE WHEN lc.is_sql THEN 1 ELSE 0 END) AS sql_count,
    SUM(CASE WHEN lc.is_converted THEN 1 ELSE 0 END) AS converted_count,
    SUM(CASE WHEN ow.lead_id IS NOT NULL THEN 1 ELSE 0 END) AS won_count
  FROM lead_cohort lc
  LEFT JOIN opp_wins ow ON ow.lead_id = lc.id
  GROUP BY lc.cohort_q
)
SELECT
  cohort_q,
  lead_count,
  mql_count,
  ROUND(100.0 * mql_count / lead_count, 1) AS pct_mql,
  sql_count,
  ROUND(100.0 * sql_count / lead_count, 1) AS pct_sql,
  converted_count,
  ROUND(100.0 * converted_count / lead_count, 1) AS pct_converted,
  won_count,
  ROUND(100.0 * won_count / lead_count, 2) AS pct_won
FROM cohort_summary
ORDER BY cohort_q;
```

**Expected Result Description:** ~6 rows (one per quarter of the last 18 months). Older cohorts (2024-Q4, 2025-Q1) should have higher % Won than newer ones (2026-Q1, 2026-Q2) because they've had more time to mature. Lead→MQL rate should be roughly consistent across cohorts; Lead→Won lower for recent cohorts.

---

## D5: 12-Month Rolling Win Rate Trend

**Dashboard:** Executive Win Rate

**Business Context:** A single-line trend chart for the executive team showing whether the team's overall win rate is improving or deteriorating. The metric is win rate among closed opportunities, computed on a 90-day rolling window, plotted for the last 12 months.

**Category:** Window Function
**Difficulty:** Advanced
**Business Role:** Executive

```sql
WITH closed AS (
  SELECT
    o.id,
    o.actual_close_date,
    s.is_won
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_closed = 1
    AND o.actual_close_date IS NOT NULL
    AND o.actual_close_date >= DATE('2026-06-01', '-365 days')
),
monthly AS (
  SELECT
    STRFTIME('%Y-%m', actual_close_date) AS yr_month,
    COUNT(*) AS closed_count,
    SUM(CASE WHEN is_won = 1 THEN 1 ELSE 0 END) AS won_count
  FROM closed
  GROUP BY yr_month
)
SELECT
  yr_month,
  closed_count,
  won_count,
  ROUND(100.0 * won_count / closed_count, 1) AS win_rate_pct,
  SUM(closed_count) OVER (ORDER BY yr_month
                          ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3mo_closed,
  SUM(won_count) OVER (ORDER BY yr_month
                       ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3mo_won,
  ROUND(100.0 * SUM(won_count) OVER (ORDER BY yr_month
                                     ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
        / NULLIF(SUM(closed_count) OVER (ORDER BY yr_month
                                         ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0), 1)
    AS rolling_3mo_win_rate_pct
FROM monthly
ORDER BY yr_month;
```

**Expected Result Description:** ~12 rows, one per month. Each row has the raw monthly win rate and the 3-month rolling win rate (smoother). Expect ~18–25% win rate trend; rolling line will be flatter than monthly bars. A gradual improvement or deterioration trend would be visible across the year.

---

## D6: Daily Funnel Snapshot (30-day trailing)

**Dashboard:** Daily Funnel

**Business Context:** Every morning, the Demand Gen Manager checks how many leads / MQLs / SQLs / opportunities came in yesterday vs the trailing 30-day average. If yesterday is dramatically off the trend, it triggers investigation (e.g., paid search outage, broken form).

**Category:** Date Bucketing
**Difficulty:** Basic
**Business Role:** Demand Gen Manager

```sql
WITH leads_per_day AS (
  SELECT DATE(created_at) AS dt, COUNT(*) AS new_leads
  FROM lead
  WHERE DATE(created_at) >= DATE('2026-06-01', '-30 days')
  GROUP BY dt
),
mqls_per_day AS (
  SELECT mql_date AS dt, COUNT(*) AS new_mqls
  FROM lead
  WHERE mql_date IS NOT NULL
    AND mql_date >= DATE('2026-06-01', '-30 days')
  GROUP BY mql_date
),
sqls_per_day AS (
  SELECT sql_date AS dt, COUNT(*) AS new_sqls
  FROM lead
  WHERE sql_date IS NOT NULL
    AND sql_date >= DATE('2026-06-01', '-30 days')
  GROUP BY sql_date
),
opps_per_day AS (
  SELECT DATE(created_at) AS dt, COUNT(*) AS new_opps
  FROM opportunity
  WHERE DATE(created_at) >= DATE('2026-06-01', '-30 days')
  GROUP BY dt
)
SELECT
  COALESCE(l.dt, m.dt, s.dt, o.dt) AS dt,
  COALESCE(l.new_leads, 0) AS new_leads,
  COALESCE(m.new_mqls, 0) AS new_mqls,
  COALESCE(s.new_sqls, 0) AS new_sqls,
  COALESCE(o.new_opps, 0) AS new_opps
FROM leads_per_day l
LEFT JOIN mqls_per_day m ON l.dt = m.dt
LEFT JOIN sqls_per_day s ON l.dt = s.dt
LEFT JOIN opps_per_day o ON l.dt = o.dt
ORDER BY dt DESC;
```

**Expected Result Description:** ~30 rows (one per day of the last month). New leads typically run 10–30/day; new MQLs ~5–10/day; new SQLs ~0–3/day; new opps ~1–4/day. A spike or trough on a particular day signals upstream activity.

---

## D7: SDR 30-Day Productivity Board

**Dashboard:** SDR Productivity

**Business Context:** SDR Manager monitors each SDR's trailing 30-day output. Key metrics per SDR: emails sent, reply rate, MQLs handled, and **SLA compliance** = % of assigned MQLs that received a first SDR email within 24h of becoming MQL. If reply rate drops or SLA degrades, immediate intervention is needed.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** SDR Manager

```sql
WITH sdr_emails AS (
  SELECT
    sender_rep_id,
    COUNT(*) AS emails_sent_30d,
    SUM(CASE WHEN opened = 1 THEN 1 ELSE 0 END) AS opens,
    SUM(CASE WHEN replied = 1 THEN 1 ELSE 0 END) AS replies
  FROM sales_email
  WHERE DATE(sent_at) >= DATE('2026-06-01', '-30 days')
  GROUP BY sender_rep_id
),
sdr_mqls AS (
  SELECT
    l.assigned_sdr_id,
    COUNT(*) AS mqls_assigned,
    -- SLA: first sales_email by the assigned SDR to this lead within 24h
    SUM(CASE WHEN first_touch.first_email_at IS NOT NULL
             AND JULIANDAY(first_touch.first_email_at) - JULIANDAY(l.mql_date) <= 1
             THEN 1 ELSE 0 END) AS mqls_touched_within_24h
  FROM lead l
  LEFT JOIN (
    SELECT recipient_lead_id, sender_rep_id, MIN(sent_at) AS first_email_at
    FROM sales_email
    WHERE recipient_lead_id IS NOT NULL
    GROUP BY recipient_lead_id, sender_rep_id
  ) first_touch
    ON first_touch.recipient_lead_id = l.id
   AND first_touch.sender_rep_id = l.assigned_sdr_id
  WHERE l.mql_date IS NOT NULL
    AND l.mql_date >= DATE('2026-06-01', '-30 days')
    AND l.assigned_sdr_id IS NOT NULL
  GROUP BY l.assigned_sdr_id
)
SELECT
  sr.id,
  sr.first_name || ' ' || sr.last_name AS sdr_name,
  sr.region,
  COALESCE(se.emails_sent_30d, 0) AS emails_sent_30d,
  COALESCE(se.opens, 0) AS opens,
  COALESCE(se.replies, 0) AS replies,
  ROUND(100.0 * COALESCE(se.replies, 0) / NULLIF(se.emails_sent_30d, 0), 1) AS reply_rate_pct,
  COALESCE(sm.mqls_assigned, 0) AS mqls_assigned_30d,
  ROUND(100.0 * COALESCE(sm.mqls_touched_within_24h, 0)
        / NULLIF(sm.mqls_assigned, 0), 1) AS sla_compliance_pct
FROM sales_rep sr
LEFT JOIN sdr_emails se ON se.sender_rep_id = sr.id
LEFT JOIN sdr_mqls sm ON sm.assigned_sdr_id = sr.id
WHERE sr.role = 'SDR' AND sr.is_active = 1
ORDER BY emails_sent_30d DESC;
```

**Expected Result Description:** 12 rows (one per active SDR). Top SDRs may send 1000–2000 emails in 30 days at 2–4% reply rate. In this dataset, `sla_compliance_pct` lands in the 30–55% range across the SDR team (the generator does not specifically inject 24-h MQL-touch signals), so for relative ranking purposes treat **>50% as top quartile** and **<35% as coaching red flag**. A real SaaS would target >80% via SLA-enforced workflow tooling. Bottom performers may also show <500 emails or <1% reply rate — both independent red flags.

---

## D8: AE Open Pipeline Board

**Dashboard:** AE Pipeline

**Business Context:** VP Sales watches each AE's open pipeline: count of opps owned, total open ARR, mix by stage, and how many are "stale" (no transition in 30+ days). Stale opps are at risk of going Lost.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
WITH ae_pipeline AS (
  SELECT
    o.owner_ae_id,
    COUNT(o.id) AS open_opp_count,
    SUM(o.amount_usd) AS open_arr_usd,
    SUM(CASE WHEN s.stage_name IN ('Negotiation','Proposal') THEN 1 ELSE 0 END) AS late_stage_count
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_closed = 0
  GROUP BY o.owner_ae_id
),
ae_stale AS (
  SELECT
    o.owner_ae_id,
    COUNT(DISTINCT o.id) AS stale_count
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  JOIN (
    SELECT opportunity_id, MAX(transitioned_at) AS last_transition_at
    FROM stage_transition GROUP BY opportunity_id
  ) lt ON lt.opportunity_id = o.id
  WHERE s.is_closed = 0
    AND DATE(lt.last_transition_at) < DATE('2026-06-01', '-30 days')
  GROUP BY o.owner_ae_id
)
SELECT
  sr.id AS ae_id,
  sr.first_name || ' ' || sr.last_name AS ae_name,
  sr.role,
  sr.region,
  sr.quota_usd,
  COALESCE(ap.open_opp_count, 0) AS open_opp_count,
  ROUND(COALESCE(ap.open_arr_usd, 0), 0) AS open_arr_usd,
  COALESCE(ap.late_stage_count, 0) AS late_stage_count,
  COALESCE(ast.stale_count, 0) AS stale_count,
  ROUND(100.0 * COALESCE(ast.stale_count, 0)
        / NULLIF(ap.open_opp_count, 0), 1) AS stale_pct
FROM sales_rep sr
LEFT JOIN ae_pipeline ap ON ap.owner_ae_id = sr.id
LEFT JOIN ae_stale ast ON ast.owner_ae_id = sr.id
WHERE sr.role LIKE 'AE_%' AND sr.is_active = 1
ORDER BY open_arr_usd DESC;
```

**Expected Result Description:** ~24 rows (one per active AE). AE_Enterprise reps will dominate by ARR (large deals); AE_SMB will have more opps but smaller. A stale_pct >25% is a strong intervention signal.

---

## D9: Active Campaign Plan-vs-Actual Tracker

**Dashboard:** Active Campaign Tracker

**Business Context:** Demand Gen Manager tracks ACTIVE campaigns to ensure they're pacing toward their plan targets (`target_mql_count`, `target_pipeline_usd`). If a campaign at 50% of its run-time has only 20% of its MQL target, it's underperforming.

> Influenced-pipeline note: this query uses **first-touch attribution** (`lead.source_campaign_id`), which is the right lens for *plan-vs-actual* pacing — only leads the campaign actually originated count toward its own target. For cross-campaign, account-level influence (anyone in the account who touched the campaign at any time), see B8 / B10 / B12 and the ER document §11.2 KPI Dictionary entry "Influenced Pipeline". The two definitions are not interchangeable and will produce different numbers.

**Category:** Multi-Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Demand Gen Manager

```sql
WITH camp_actuals AS (
  SELECT
    c.id AS campaign_id,
    c.campaign_name,
    c.campaign_type,
    c.start_date,
    c.end_date,
    c.target_mql_count,
    c.target_pipeline_usd,
    c.total_budget_usd,
    c.spend_to_date_usd,
    COUNT(DISTINCT cm.id) AS members_count,
    -- Time elapsed %
    100.0 * (JULIANDAY('2026-06-01') - JULIANDAY(c.start_date))
          / NULLIF(JULIANDAY(c.end_date) - JULIANDAY(c.start_date), 0) AS pct_time_elapsed
  FROM campaign c
  LEFT JOIN campaign_member cm ON cm.campaign_id = c.id
  WHERE c.status = 'ACTIVE'
  GROUP BY c.id
),
camp_mqls AS (
  -- Count MQLs reached via either lead-path or contact-path on this campaign.
  -- (The earlier version only counted lead.source_campaign_id, missing the
  -- ~25% of campaign_members that join via contact_id.)
  SELECT
    c.id AS campaign_id,
    COUNT(DISTINCT COALESCE('L'||l.id, 'C'||ct.lead_id)) AS mqls_attributed
  FROM campaign c
  JOIN campaign_member cm ON cm.campaign_id = c.id
  LEFT JOIN lead l    ON l.id = cm.lead_id    AND l.mql_date    IS NOT NULL
  LEFT JOIN contact ct ON ct.id = cm.contact_id AND ct.lead_id   IS NOT NULL
  LEFT JOIN lead l2   ON l2.id = ct.lead_id    AND l2.mql_date  IS NOT NULL
  WHERE c.status = 'ACTIVE'
    AND (l.id IS NOT NULL OR l2.id IS NOT NULL)
  GROUP BY c.id
),
camp_pipeline AS (
  -- Pipeline reached via account: both lead-path and contact-path land at account_id.
  SELECT
    c.id AS campaign_id,
    SUM(o.amount_usd) AS influenced_pipeline_usd
  FROM campaign c
  JOIN campaign_member cm ON cm.campaign_id = c.id
  LEFT JOIN lead l    ON l.id = cm.lead_id
  LEFT JOIN contact ct ON ct.id = cm.contact_id
  JOIN account a ON a.id = COALESCE(l.account_id, ct.account_id)
  JOIN opportunity o ON o.account_id = a.id
                     AND o.created_at >= cm.engaged_at
  WHERE c.status = 'ACTIVE'
  GROUP BY c.id
)
SELECT
  ca.campaign_id,
  ca.campaign_name,
  ca.campaign_type,
  ROUND(ca.pct_time_elapsed, 0) AS pct_time_elapsed,
  ca.members_count,
  ca.target_mql_count,
  COALESCE(cm.mqls_attributed, 0) AS mqls_actual,
  ROUND(100.0 * COALESCE(cm.mqls_attributed, 0)
        / NULLIF(ca.target_mql_count, 0), 0) AS pct_of_mql_target,
  ROUND(ca.target_pipeline_usd, 0) AS target_pipeline_usd,
  ROUND(COALESCE(cp.influenced_pipeline_usd, 0), 0) AS pipeline_actual_usd,
  ROUND(100.0 * COALESCE(cp.influenced_pipeline_usd, 0)
        / NULLIF(ca.target_pipeline_usd, 0), 0) AS pct_of_pipeline_target,
  ROUND(100.0 * ca.spend_to_date_usd / NULLIF(ca.total_budget_usd, 0), 0) AS pct_budget_spent
FROM camp_actuals ca
LEFT JOIN camp_mqls cm ON cm.campaign_id = ca.campaign_id
LEFT JOIN camp_pipeline cp ON cp.campaign_id = ca.campaign_id
ORDER BY ca.pct_time_elapsed DESC;
```

**Expected Result Description:** ~20–25 rows (ACTIVE campaigns). The interesting comparison is `pct_of_mql_target` vs `pct_time_elapsed` — they should be roughly equal for on-track campaigns; campaigns where MQL pace lags by >30 percentage points are underperforming.

---

## D10: Top Content This Week

**Dashboard:** Content Heatmap

**Business Context:** Content Marketing Manager wants to know which assets are getting the most engagement this week — downloads, average dwell time, and which persona is consuming each. This drives next week's content amplification strategy.

**Category:** Aggregation + Date Filter
**Difficulty:** Basic
**Business Role:** Content Marketing

```sql
SELECT
  ca.id,
  ca.asset_name,
  ca.asset_type,
  ca.topic_tag,
  ca.target_persona,
  COUNT(ce.id) AS engagements_7d,
  SUM(CASE WHEN ce.engagement_type = 'download' THEN 1 ELSE 0 END) AS downloads_7d,
  SUM(CASE WHEN ce.engagement_type = 'view' THEN 1 ELSE 0 END) AS views_7d,
  ROUND(AVG(CASE WHEN ce.engagement_type IN ('view','replay')
                 THEN ce.time_on_page_seconds END), 0) AS avg_dwell_seconds
FROM content_asset ca
JOIN content_engagement ce ON ce.content_asset_id = ca.id
WHERE DATE(ce.engaged_at) >= DATE('2026-06-01', '-7 days')
GROUP BY ca.id
ORDER BY engagements_7d DESC
LIMIT 20;
```

**Expected Result Description:** Top 20 assets ranked by 7-day engagement count. Typically dominated by ebooks/whitepapers on hot topics (API Observability, Kubernetes Monitoring). Avg dwell time is usually 200–600 seconds for view-type engagements.

---

## D11: ABM Tier-1 7-Day Engagement Pulse

**Dashboard:** ABM Pulse

**Business Context:** The ABM Lead checks every Monday: among Tier-1 target accounts, who has had touchpoints in the last 7 days, who hasn't been touched in 14+ days. Long no-touch periods on Tier-1 accounts are urgent — outreach must restart.

**Category:** Multi-Join + Date
**Difficulty:** Intermediate
**Business Role:** ABM Lead

```sql
WITH abm_accounts AS (
  SELECT DISTINCT tal.account_id, tal.list_name, tal.tier
  FROM target_account_list tal
  WHERE tal.tier = 'Tier 1'
),
acct_last_touch AS (
  SELECT a.id AS account_id,
    MAX(DATE(touch_dt)) AS last_touch_date
  FROM account a
  LEFT JOIN (
    -- Campaign-member touches (both XOR branches)
    SELECT c.account_id, cm.engaged_at AS touch_dt
    FROM contact c
    JOIN campaign_member cm ON cm.contact_id = c.id
    UNION ALL
    SELECT l.account_id, cm.engaged_at AS touch_dt
    FROM lead l
    JOIN campaign_member cm ON cm.lead_id = l.id
    UNION ALL
    -- Content engagement touches (both XOR branches)
    SELECT c.account_id, ce.engaged_at AS touch_dt
    FROM contact c
    JOIN content_engagement ce ON ce.contact_id = c.id
    UNION ALL
    SELECT l.account_id, ce.engaged_at AS touch_dt
    FROM lead l
    JOIN content_engagement ce ON ce.lead_id = l.id
    UNION ALL
    -- Sales-email touches (both XOR branches)
    SELECT c.account_id, se.sent_at AS touch_dt
    FROM contact c
    JOIN sales_email se ON se.recipient_contact_id = c.id
    UNION ALL
    SELECT l.account_id, se.sent_at AS touch_dt
    FROM lead l
    JOIN sales_email se ON se.recipient_lead_id = l.id
  ) touches ON touches.account_id = a.id
  GROUP BY a.id
)
SELECT
  ab.account_id,
  acc.company_name,
  acc.account_tier,
  acc.industry_id,
  alt.last_touch_date,
  CAST(JULIANDAY('2026-06-01') - JULIANDAY(alt.last_touch_date) AS INT) AS days_since_touch,
  CASE
    WHEN alt.last_touch_date >= DATE('2026-06-01','-7 days') THEN 'HOT (touched <=7d)'
    WHEN alt.last_touch_date >= DATE('2026-06-01','-14 days') THEN 'WARM'
    WHEN alt.last_touch_date IS NULL THEN 'COLD (never touched)'
    ELSE 'COLD (14+d no touch) — ALERT'
  END AS engagement_status
FROM abm_accounts ab
JOIN account acc ON acc.id = ab.account_id
LEFT JOIN acct_last_touch alt ON alt.account_id = ab.account_id
-- Portable "NULLS FIRST" for DESC (works on SQLite < 3.30 too)
ORDER BY days_since_touch IS NOT NULL, days_since_touch DESC
LIMIT 50;
```

**Expected Result Description:** ~50 Tier-1 ABM accounts sorted by `days_since_touch` (worst first). Cold accounts at the top are the urgent action items; the HOT/WARM rows are healthy. Typical breakdown: 60% HOT, 25% WARM, 15% COLD.

---

## D12: Stale Opportunity Alert (30+ days)

**Dashboard:** Stale Opp Alert

**Business Context:** AE Manager / VP Sales run this weekly. Any open opportunity with no stage_transition in 30+ days is at risk. The owning AE needs to either advance it or close it. (SDRs typically hand off at SQL and stop managing stage hygiene afterwards.)

**Category:** Date Difference
**Difficulty:** Basic
**Business Role:** VP Sales

```sql
SELECT
  o.id AS opp_id,
  o.opportunity_name,
  a.company_name,
  s.stage_name,
  o.amount_usd,
  sr.first_name || ' ' || sr.last_name AS ae_name,
  DATE(o.created_at) AS opp_created,
  DATE(MAX(st.transitioned_at)) AS last_transition_date,
  CAST(JULIANDAY('2026-06-01') - JULIANDAY(MAX(st.transitioned_at)) AS INT) AS days_since_transition,
  o.expected_close_date
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
JOIN account a ON a.id = o.account_id
JOIN sales_rep sr ON sr.id = o.owner_ae_id
JOIN stage_transition st ON st.opportunity_id = o.id
WHERE s.is_closed = 0
GROUP BY o.id
HAVING days_since_transition >= 30
ORDER BY days_since_transition DESC;
```

**Expected Result Description:** ~30–60 stale open opps. Higher days_since_transition values (90+) are most urgent. AEs with multiple stale opps in their book often have capacity or motivation issues.

---

## D13: MQL Aging Bucket

**Dashboard:** MQL Aging

**Business Context:** Marketing Ops wants to see the inventory of un-worked MQLs by age. Fresh MQLs (0-7 days) are normal; old MQLs (30+ days) indicate a bottleneck at SDR conversion.

**Category:** Date Bucketing
**Difficulty:** Basic
**Business Role:** Marketing Ops

```sql
SELECT
  CASE
    WHEN CAST(JULIANDAY('2026-06-01') - JULIANDAY(mql_date) AS INT) <= 7   THEN '0-7d (fresh)'
    WHEN CAST(JULIANDAY('2026-06-01') - JULIANDAY(mql_date) AS INT) <= 14  THEN '8-14d'
    WHEN CAST(JULIANDAY('2026-06-01') - JULIANDAY(mql_date) AS INT) <= 30  THEN '15-30d'
    WHEN CAST(JULIANDAY('2026-06-01') - JULIANDAY(mql_date) AS INT) <= 60  THEN '31-60d'
    ELSE '60+d (STALE)'
  END AS age_bucket,
  COUNT(*) AS unworked_mql_count,
  ROUND(AVG(lead_score), 0) AS avg_lead_score
FROM lead
WHERE mql_date IS NOT NULL
  AND status = 'mql'  -- still in MQL state (not yet SQL or disqualified)
GROUP BY age_bucket
ORDER BY
  CASE age_bucket
    WHEN '0-7d (fresh)' THEN 1
    WHEN '8-14d' THEN 2
    WHEN '15-30d' THEN 3
    WHEN '31-60d' THEN 4
    ELSE 5
  END;
```

**Expected Result Description:** 5 buckets. Healthy distribution puts most MQLs in 0-14d. A heavy '60+d STALE' bucket signals SDR capacity issues.

---

## D14: Manager Team Rollup (Won ARR via self-FK)

**Dashboard:** Manager Rollup

**Business Context:** VP Sales reviews each Manager's team-level performance: total Won ARR across their direct reports. This exercises the `sales_rep.manager_id` self-FK.

**Category:** Self-Join
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
-- Aggregate per-AE first to avoid double-join cross product
WITH ae_metrics AS (
  SELECT
    r.manager_id,
    r.id AS rep_id,
    SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END) AS won_arr,
    SUM(CASE WHEN s.is_closed = 0 THEN o.amount_usd ELSE 0 END) AS open_arr,
    SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) AS won_cnt
  FROM sales_rep r
  LEFT JOIN opportunity o ON o.owner_ae_id = r.id
  LEFT JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE r.is_active = 1
  GROUP BY r.id
)
SELECT
  m.id AS manager_id,
  m.first_name || ' ' || m.last_name AS manager_name,
  m.region AS manager_region,
  COUNT(ae.rep_id) AS team_size,
  COALESCE(SUM(ae.won_cnt), 0) AS won_opp_count,
  ROUND(COALESCE(SUM(ae.won_arr), 0), 0) AS team_won_arr_usd,
  ROUND(COALESCE(SUM(ae.open_arr), 0), 0) AS team_open_arr_usd
FROM sales_rep m
LEFT JOIN ae_metrics ae ON ae.manager_id = m.id
WHERE m.role = 'Manager'
GROUP BY m.id
ORDER BY team_won_arr_usd DESC;
```

**Expected Result Description:** 4 rows (one per Manager). Each row shows team size, total Won ARR, and total open ARR for direct reports. The NA-East and NA-West managers usually dominate.

> Note: An earlier version joined `opportunity` twice (once for won, once for open) — that causes a fan-out cross product. The CTE above aggregates per AE first, then rolls up to manager, which is the correct pattern for "two aggregates over the same table".

---

## D15: Today's Weighted Forecast

**Dashboard:** Forecast

**Business Context:** RevOps publishes a daily forecast = Σ (open opportunity ARR × stage win probability). This is the most basic forecasting heuristic, used as a sanity check against more sophisticated models.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** RevOps

```sql
SELECT
  s.stage_name,
  s.stage_order,
  COUNT(o.id) AS opp_count,
  ROUND(SUM(o.amount_usd), 0) AS open_arr_usd,
  s.typical_win_probability_pct,
  ROUND(SUM(o.amount_usd * s.typical_win_probability_pct / 100.0), 0) AS weighted_forecast_usd
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE s.is_closed = 0
GROUP BY s.id
UNION ALL
SELECT
  'TOTAL' AS stage_name,
  99 AS stage_order,
  COUNT(o.id) AS opp_count,
  ROUND(SUM(o.amount_usd), 0) AS open_arr_usd,
  NULL AS typical_win_probability_pct,
  ROUND(SUM(o.amount_usd * s.typical_win_probability_pct / 100.0), 0) AS weighted_forecast_usd
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE s.is_closed = 0
ORDER BY stage_order;
```

**Expected Result Description:** 5 stage rows + 1 total row. Negotiation-stage opps (80% probability) contribute disproportionately to weighted forecast despite being fewest. Total weighted forecast is typically 30–50% of total open ARR.

---

# Business-Question-Style Queries (B1–B35)

These queries answer diverse, ad-hoc analytical questions. They're more varied in technique and explore deeper relationships in the data.

---

## B1: Full Funnel — Lead → MQL → SQL → Opp → Won

**Business Context:** The VP of Marketing wants a single view of where leads die in the funnel. Each stage's drop-off rate identifies the bottleneck.

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** VP Marketing

```sql
WITH funnel AS (
  SELECT
    COUNT(*) AS total_leads,
    SUM(CASE WHEN mql_date IS NOT NULL THEN 1 ELSE 0 END) AS mql_count,
    SUM(CASE WHEN sql_date IS NOT NULL THEN 1 ELSE 0 END) AS sql_count,
    SUM(CASE WHEN status = 'converted_to_contact' THEN 1 ELSE 0 END) AS converted_count
  FROM lead
),
wins AS (
  SELECT COUNT(DISTINCT o.source_lead_id) AS won_lead_count
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
)
SELECT
  'Total Leads' AS stage, f.total_leads AS count, NULL AS conv_pct FROM funnel f
UNION ALL
SELECT 'MQL', f.mql_count, ROUND(100.0 * f.mql_count / f.total_leads, 1) FROM funnel f
UNION ALL
SELECT 'SQL', f.sql_count, ROUND(100.0 * f.sql_count / f.mql_count, 1) FROM funnel f
UNION ALL
SELECT 'Converted', f.converted_count, ROUND(100.0 * f.converted_count / f.sql_count, 1) FROM funnel f
UNION ALL
SELECT 'Won', w.won_lead_count, ROUND(100.0 * w.won_lead_count / f.converted_count, 1)
FROM funnel f, wins w;
```

**Expected Result Description:** 5 rows showing the funnel. Lead→MQL ~35%, MQL→SQL ~20%, SQL→Converted ~75%, Converted→Won ~25%. The biggest single drop is MQL→SQL — the SDR qualification bottleneck.

---

## B2: MQL Aging by Source

**Business Context:** Marketing Ops wants to know whether some lead sources produce MQLs that age faster into SQLs. Sources with fast MQL→SQL conversion are higher quality.

**Category:** Date Math + Aggregation
**Difficulty:** Intermediate
**Business Role:** Marketing Ops

```sql
SELECT
  ls.source_code,
  ls.source_category,
  COUNT(l.id) AS mql_count,
  COUNT(l.sql_date) AS became_sql,
  ROUND(100.0 * COUNT(l.sql_date) / COUNT(l.id), 1) AS mql_to_sql_pct,
  ROUND(AVG(JULIANDAY(l.sql_date) - JULIANDAY(l.mql_date)), 1) AS avg_days_mql_to_sql
FROM lead l
JOIN lead_source ls ON ls.id = l.source_id
WHERE l.mql_date IS NOT NULL
GROUP BY ls.source_code
HAVING mql_count >= 5
ORDER BY mql_to_sql_pct DESC;
```

**Expected Result Description:** Rows for each source (with ≥ 5 MQLs). `INBOUND_DEMO_REQUEST` and `INBOUND_FREE_TRIAL` typically convert fastest (5–10 days, high pct); `CONTENT_SYNDICATION` is slowest with the lowest pct.

---

## B3: Lead Scoring Decile vs Win Rate

**Business Context:** Marketing Ops wants to validate the lead scoring model. If the model works, top-decile-scored leads should win significantly more often than bottom-decile leads. This query computes win rate per scoring decile (NTILE).

**Category:** CTE + NTILE
**Difficulty:** Advanced
**Business Role:** Marketing Ops

```sql
WITH lead_with_won AS (
  SELECT
    l.id,
    l.lead_score,
    CASE WHEN ow.lead_id IS NOT NULL THEN 1 ELSE 0 END AS is_won
  FROM lead l
  LEFT JOIN (
    SELECT DISTINCT o.source_lead_id AS lead_id
    FROM opportunity o
    JOIN opportunity_stage s ON s.id = o.current_stage_id
    WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
  ) ow ON ow.lead_id = l.id
  WHERE l.lead_score > 0
),
deciles AS (
  SELECT
    id,
    lead_score,
    is_won,
    NTILE(10) OVER (ORDER BY lead_score) AS score_decile
  FROM lead_with_won
)
SELECT
  score_decile,
  MIN(lead_score) AS min_score,
  MAX(lead_score) AS max_score,
  COUNT(*) AS lead_count,
  SUM(is_won) AS won_count,
  ROUND(100.0 * SUM(is_won) / COUNT(*), 2) AS win_rate_pct
FROM deciles
GROUP BY score_decile
ORDER BY score_decile DESC;
```

**Expected Result Description:** 10 rows (deciles 1–10). Decile 10 (highest scores) should show the highest win rate (~5–10%), decile 1 the lowest (~0–1%). A monotonically increasing trend validates the scoring model.

---

## B4: Disqualification Reason × Source Matrix

**Business Context:** Marketing Ops uses this to identify which lead sources bring in the wrong type of lead. If "Not ICP" dominates for `CONTENT_SYNDICATION`, that's a targeting problem.

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** Marketing Ops

```sql
SELECT
  ls.source_code,
  COUNT(*) AS total_disqualified,
  SUM(CASE WHEN l.disqualified_reason = 'Not ICP' THEN 1 ELSE 0 END) AS not_icp,
  SUM(CASE WHEN l.disqualified_reason = 'No budget' THEN 1 ELSE 0 END) AS no_budget,
  SUM(CASE WHEN l.disqualified_reason = 'Wrong contact' THEN 1 ELSE 0 END) AS wrong_contact,
  SUM(CASE WHEN l.disqualified_reason = 'Already a customer' THEN 1 ELSE 0 END) AS already_customer,
  SUM(CASE WHEN l.disqualified_reason = 'Company too small' THEN 1 ELSE 0 END) AS too_small,
  SUM(CASE WHEN l.disqualified_reason = 'Competitor incumbent' THEN 1 ELSE 0 END) AS competitor
FROM lead l
JOIN lead_source ls ON ls.id = l.source_id
WHERE l.status = 'disqualified'
GROUP BY ls.source_code
ORDER BY total_disqualified DESC;
```

**Expected Result Description:** ~10 rows. Useful for spotting: e.g., if `PAID_SEARCH_GOOGLE` has high `not_icp`, the SEM keyword strategy needs refinement.

---

## B5: Persona × Seniority Conversion Matrix

**Business Context:** Marketing Ops wants to understand which buyer profiles actually convert. A grid of persona × seniority showing Lead→Won conversion rates reveals our best-fit ICP.

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** Marketing Ops

```sql
WITH lead_outcomes AS (
  SELECT
    l.persona,
    l.seniority,
    l.id AS lead_id,
    CASE WHEN ow.lead_id IS NOT NULL THEN 1 ELSE 0 END AS is_won
  FROM lead l
  LEFT JOIN (
    SELECT DISTINCT o.source_lead_id AS lead_id
    FROM opportunity o
    JOIN opportunity_stage s ON s.id = o.current_stage_id
    WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
  ) ow ON ow.lead_id = l.id
)
SELECT
  persona,
  seniority,
  COUNT(*) AS lead_count,
  SUM(is_won) AS won_count,
  ROUND(100.0 * SUM(is_won) / COUNT(*), 2) AS win_rate_pct
FROM lead_outcomes
GROUP BY persona, seniority
HAVING COUNT(*) >= 20
ORDER BY win_rate_pct DESC;
```

**Expected Result Description:** ~6-9 cells. The full 5×5 matrix has 25 logical combinations, but generator rule §4.7 strongly biases each persona toward one seniority (Champion-Manager, Economic Buyer-Director, Decision Maker-VP, Influencer-IC, Blocker-Director), so off-diagonal cells fall below the `HAVING COUNT(*) >= 20` filter. The visible rows are essentially the diagonal: Champion-Manager, EB-Director, DM-VP, Influencer-IC, Blocker-Director. Blocker rows should have near-0 win rate (they don't drive deals; they block them). To see the full matrix, lower the HAVING threshold to 5.

---

## B6: Multi-Visit Lead Behavior Lift

**Business Context:** Hypothesis: leads with multiple scoring events in a 7-day window convert at a higher rate than single-event leads. This validates the "engagement intensity" signal.

**Category:** Window + Filter
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH multi_visit AS (
  SELECT DISTINCT lead_id
  FROM lead_scoring_event
  WHERE event_type IN ('multiple_visits_7d', 'page_visit_pricing', 'pricing_calc_used')
),
lead_outcomes AS (
  SELECT
    l.id AS lead_id,
    CASE WHEN mv.lead_id IS NOT NULL THEN 'Multi-Visit' ELSE 'Single-Visit' END AS visit_class,
    CASE WHEN ow.lead_id IS NOT NULL THEN 1 ELSE 0 END AS is_won
  FROM lead l
  LEFT JOIN multi_visit mv ON mv.lead_id = l.id
  LEFT JOIN (
    SELECT DISTINCT o.source_lead_id AS lead_id
    FROM opportunity o
    JOIN opportunity_stage s ON s.id = o.current_stage_id
    WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
  ) ow ON ow.lead_id = l.id
)
SELECT
  visit_class,
  COUNT(*) AS lead_count,
  SUM(is_won) AS won_count,
  ROUND(100.0 * SUM(is_won) / COUNT(*), 2) AS win_rate_pct
FROM lead_outcomes
GROUP BY visit_class;
```

**Expected Result Description:** 2 rows. Multi-visit leads should have 3–5x higher win rate than single-visit leads, validating the "engagement intensity matters" hypothesis.

---

## B7: Lead Source Quality Decay Over Quarters

**Business Context:** Hypothesis: source rankings drift over time. Q1's #1 source may be Q4's #4. This query computes per-quarter win rates per source.

**Category:** CTE + Date Bucketing
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH lead_q AS (
  SELECT
    l.id,
    ls.source_code,
    STRFTIME('%Y', l.created_at) || '-Q' ||
      ((CAST(STRFTIME('%m', l.created_at) AS INT) - 1) / 3 + 1) AS cohort_q
  FROM lead l
  JOIN lead_source ls ON ls.id = l.source_id
),
wins AS (
  SELECT DISTINCT o.source_lead_id AS lead_id
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1 AND o.source_lead_id IS NOT NULL
)
SELECT
  lq.cohort_q,
  lq.source_code,
  COUNT(lq.id) AS lead_count,
  SUM(CASE WHEN w.lead_id IS NOT NULL THEN 1 ELSE 0 END) AS won_count,
  ROUND(100.0 * SUM(CASE WHEN w.lead_id IS NOT NULL THEN 1 ELSE 0 END) / COUNT(lq.id), 2) AS win_rate_pct
FROM lead_q lq
LEFT JOIN wins w ON w.lead_id = lq.id
GROUP BY lq.cohort_q, lq.source_code
HAVING lead_count >= 20
ORDER BY lq.cohort_q DESC, win_rate_pct DESC;
```

**Expected Result Description:** ~40–60 rows (6 quarters × ~10 sources, minus low-count cells). Sources that win consistently across quarters are durable; sources that vary wildly are unreliable channels.

---

## B8: Top Campaigns by Influenced Pipeline

**Business Context:** Demand Gen Manager wants to celebrate (and double down on) campaigns that influenced the most Won pipeline. Influenced pipeline = Won ARR for any opp whose account had at least one campaign_member entry on this campaign.

**Category:** Multi-Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Demand Gen Manager

```sql
-- Deduplicate (campaign × opp) FIRST in a CTE, then SUM. Avoid SUM(DISTINCT amount),
-- which silently drops opps that happen to share the same amount.
WITH camp_opp AS (
  SELECT DISTINCT c.id AS campaign_id, o.id AS opp_id, o.amount_usd
  FROM campaign c
  JOIN campaign_member cm ON cm.campaign_id = c.id
  LEFT JOIN lead l    ON l.id = cm.lead_id
  LEFT JOIN contact ct ON ct.id = cm.contact_id
  JOIN account a ON a.id = COALESCE(l.account_id, ct.account_id)
  JOIN opportunity o ON o.account_id = a.id
                     AND o.created_at >= cm.engaged_at        -- influenced requires touch before opp
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1
)
SELECT
  c.id AS campaign_id,
  c.campaign_name,
  c.campaign_type,
  c.start_date,
  COUNT(co.opp_id) AS influenced_won_opps,
  ROUND(COALESCE(SUM(co.amount_usd), 0), 0) AS influenced_won_arr_usd,
  ROUND(c.spend_to_date_usd, 0) AS campaign_spend_usd,
  ROUND(COALESCE(SUM(co.amount_usd), 0) / NULLIF(c.spend_to_date_usd, 0), 1) AS roi_ratio
FROM campaign c
LEFT JOIN camp_opp co ON co.campaign_id = c.id
GROUP BY c.id
HAVING influenced_won_opps > 0
ORDER BY influenced_won_arr_usd DESC
LIMIT 20;
```

**Expected Result Description:** Top 20 campaigns by Won ARR. ABM_Sequence and Conference_Event campaigns tend to lead because they target high-value accounts. Webinar campaigns often appear too due to mid-funnel influence.

---

## B9: Webinar End-to-End Funnel

**Business Context:** Content Marketing wants to measure a specific webinar's full lifecycle: registered → attended → became MQL → became SQL → opp → Won. Each step's drop-off helps tune webinar quality and follow-up sequences.

**Category:** CTE + Multi-Join
**Difficulty:** Advanced
**Business Role:** Content Marketing

```sql
WITH webinars AS (
  SELECT id, campaign_name FROM campaign WHERE campaign_type = 'Webinar'
),
members AS (
  SELECT
    cm.campaign_id,
    COUNT(*) AS registered,
    SUM(CASE WHEN cm.member_role = 'attended' THEN 1 ELSE 0 END) AS attended,
    SUM(CASE WHEN cm.member_role = 'no_show' THEN 1 ELSE 0 END) AS no_show
  FROM campaign_member cm
  JOIN webinars w ON w.id = cm.campaign_id
  GROUP BY cm.campaign_id
),
mqls AS (
  -- Count MQL-equivalent attendees via lead-path OR contact-path (contact already had a lead with mql_date)
  SELECT cm.campaign_id,
         COUNT(DISTINCT COALESCE('L'||l.id, 'C'||ct.id)) AS mql_count
  FROM campaign_member cm
  JOIN webinars w ON w.id = cm.campaign_id
  LEFT JOIN lead l    ON l.id = cm.lead_id    AND l.mql_date IS NOT NULL
  LEFT JOIN contact ct ON ct.id = cm.contact_id
                       AND EXISTS (SELECT 1 FROM lead lx
                                    WHERE lx.id = ct.lead_id
                                      AND lx.mql_date IS NOT NULL)
  WHERE l.id IS NOT NULL OR ct.id IS NOT NULL
  GROUP BY cm.campaign_id
),
opps AS (
  -- Reach opportunities via account_id (lead-path + contact-path both land at account).
  SELECT cm.campaign_id,
         COUNT(DISTINCT o.id) AS opp_count,
         SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END) AS won_arr
  FROM campaign_member cm
  JOIN webinars w ON w.id = cm.campaign_id
  LEFT JOIN lead l    ON l.id = cm.lead_id
  LEFT JOIN contact ct ON ct.id = cm.contact_id
  JOIN account a ON a.id = COALESCE(l.account_id, ct.account_id)
  JOIN opportunity o ON o.account_id = a.id
                     AND o.created_at >= cm.engaged_at
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  GROUP BY cm.campaign_id
)
SELECT
  w.id AS campaign_id, w.campaign_name,
  COALESCE(m.registered, 0) AS registered,
  COALESCE(m.attended, 0) AS attended,
  ROUND(100.0 * COALESCE(m.attended, 0) / NULLIF(m.registered, 0), 1) AS attend_pct,
  COALESCE(mq.mql_count, 0) AS mql_count,
  COALESCE(op.opp_count, 0) AS opp_count,
  ROUND(COALESCE(op.won_arr, 0), 0) AS won_arr_usd
FROM webinars w
LEFT JOIN members m ON m.campaign_id = w.id
LEFT JOIN mqls mq ON mq.campaign_id = w.id
LEFT JOIN opps op ON op.campaign_id = w.id
ORDER BY won_arr_usd DESC;
```

**Expected Result Description:** One row per webinar (~15 rows). Typical webinar funnel: 100 registered → 60% attended → 20% MQL → 5% opp → 1–2% Won. Top webinars convert better at every stage.

---

## B10: Campaign Type ROI Comparison

**Business Context:** Demand Gen Manager wants a head-to-head: Webinar vs Paid Search vs ABM Sequence vs Conference — which type is most efficient at driving Won ARR per dollar spent?

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Demand Gen Manager

```sql
-- Step 1: dedupe (campaign_type × opp) to avoid fan-out across many touches per account.
-- Step 2: aggregate spend separately, then join in the SELECT.
WITH type_opp AS (
  SELECT DISTINCT c.campaign_type, o.id AS opp_id, o.amount_usd
  FROM campaign c
  JOIN campaign_member cm ON cm.campaign_id = c.id
  LEFT JOIN lead l    ON l.id = cm.lead_id
  LEFT JOIN contact ct ON ct.id = cm.contact_id
  JOIN account a ON a.id = COALESCE(l.account_id, ct.account_id)
  JOIN opportunity o ON o.account_id = a.id
                     AND o.created_at >= cm.engaged_at
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE c.status = 'COMPLETED' AND s.is_won = 1
),
type_spend AS (
  SELECT campaign_type,
         COUNT(*) AS campaign_count,
         SUM(spend_to_date_usd) AS total_spend_usd
  FROM campaign WHERE status = 'COMPLETED' GROUP BY campaign_type
)
SELECT
  ts.campaign_type,
  ts.campaign_count,
  ROUND(ts.total_spend_usd, 0) AS total_spend_usd,
  COUNT(tp.opp_id) AS influenced_won_opps,
  ROUND(COALESCE(SUM(tp.amount_usd), 0), 0) AS won_arr_usd,
  ROUND(COALESCE(SUM(tp.amount_usd), 0) / NULLIF(ts.total_spend_usd, 0), 2) AS roi_ratio
FROM type_spend ts
LEFT JOIN type_opp tp ON tp.campaign_type = ts.campaign_type
GROUP BY ts.campaign_type
ORDER BY roi_ratio DESC;
```

**Expected Result Description:** 8 rows (one per campaign type). ABM_Sequence and Webinar usually top the list with ROI 5–10x; Paid_Social and Content_Syndication often have weak ROI 1–2x.

---

## B11: First-Touch Winning Campaign Analysis

**Business Context:** Demand Gen Manager asks: among Won deals, which campaign was the lead's first touch? This is the "first-touch attribution" view — credit goes to the campaign that *introduced* the buyer to Stratosend.

**Category:** Multi-Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Demand Gen Manager

```sql
SELECT
  c.id AS campaign_id,
  c.campaign_name,
  c.campaign_type,
  COUNT(DISTINCT o.id) AS won_opp_count,
  ROUND(SUM(o.amount_usd), 0) AS won_arr_usd,
  ROUND(AVG(o.amount_usd), 0) AS avg_deal_size_usd
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
JOIN lead l ON l.id = o.source_lead_id
JOIN campaign c ON c.id = l.source_campaign_id
WHERE s.is_won = 1
GROUP BY c.id
HAVING won_opp_count >= 1
ORDER BY won_arr_usd DESC
LIMIT 20;
```

**Expected Result Description:** Top 20 first-touch-winning campaigns. Useful counterpoint to B8 (influenced pipeline). First-touch winners are often high-intent inbound campaigns (demo requests, free trials) and effective ABM sequences.

---

## B12: Content Asset Influence on Won Pipeline

**Business Context:** Content Marketing wants to know which content pieces are most consumed by buyers who ultimately win. If certain whitepapers correlate strongly with deals, they should be promoted heavier.

**Category:** Multi-Join + Aggregation
**Difficulty:** Advanced
**Business Role:** Content Marketing

```sql
-- Dedupe (asset × opp) FIRST to avoid SUM(DISTINCT amount) anti-pattern.
WITH asset_opp AS (
  SELECT DISTINCT ca.id AS asset_id, o.id AS opp_id, o.amount_usd
  FROM content_asset ca
  JOIN content_engagement ce ON ce.content_asset_id = ca.id
  LEFT JOIN lead l    ON l.id = ce.lead_id
  LEFT JOIN contact ct ON ct.id = ce.contact_id
  JOIN account a ON a.id = COALESCE(l.account_id, ct.account_id)
  JOIN opportunity o ON o.account_id = a.id
                     AND o.created_at >= ce.engaged_at
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1
)
SELECT
  ca.id, ca.asset_name, ca.asset_type, ca.topic_tag,
  (SELECT COUNT(*) FROM content_engagement ce2 WHERE ce2.content_asset_id = ca.id) AS total_engagements,
  COUNT(ao.opp_id) AS won_opp_engagements,
  ROUND(COALESCE(SUM(ao.amount_usd), 0), 0) AS influenced_won_arr_usd
FROM content_asset ca
LEFT JOIN asset_opp ao ON ao.asset_id = ca.id
GROUP BY ca.id
ORDER BY influenced_won_arr_usd DESC
LIMIT 20;
```

**Expected Result Description:** Top 20 winning content assets. Often dominated by mid-funnel content: case studies, analyst reports, deep-dive ebooks. Less common: blog posts (top-funnel, lower influence).

---

## B13: Content Topic × Persona Affinity

**Business Context:** Content Marketing wants to confirm which topics resonate with which personas. If "Kubernetes Monitoring" engagements are 80% Champions but "Cost Optimization" is 80% CFOs, content distribution can be persona-targeted.

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** Content Marketing

```sql
SELECT
  ca.topic_tag,
  COUNT(ce.id) AS total_engagements,
  SUM(CASE WHEN COALESCE(l.persona, c.persona) = 'Champion' THEN 1 ELSE 0 END) AS champion_count,
  SUM(CASE WHEN COALESCE(l.persona, c.persona) = 'Economic Buyer' THEN 1 ELSE 0 END) AS econ_buyer_count,
  SUM(CASE WHEN COALESCE(l.persona, c.persona) = 'Decision Maker' THEN 1 ELSE 0 END) AS decision_maker_count,
  SUM(CASE WHEN COALESCE(l.persona, c.persona) = 'Influencer' THEN 1 ELSE 0 END) AS influencer_count,
  SUM(CASE WHEN COALESCE(l.persona, c.persona) = 'Blocker' THEN 1 ELSE 0 END) AS blocker_count
FROM content_engagement ce
JOIN content_asset ca ON ca.id = ce.content_asset_id
LEFT JOIN lead l ON l.id = ce.lead_id
LEFT JOIN contact c ON c.id = ce.contact_id
GROUP BY ca.topic_tag
ORDER BY total_engagements DESC;
```

**Expected Result Description:** ~13 rows (one per topic_tag). "API Observability" and "Distributed Tracing" tend to draw Champions/Influencers; "SLO/SLI Practices" draws Economic Buyers.

---

## B14: Gated vs Ungated Content Conversion Lift

**Business Context:** Marketing Ops debates whether gating content (requiring a form) is worth the friction. This query measures: among engaged people, do gated-content engagers become MQL at higher rates than ungated?

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** Marketing Ops

```sql
WITH gated_engagers AS (
  -- Namespace the two id spaces with a string prefix (matches ER doc §5
  -- guidance). Avoid the `id + N` offset trick — it collides as soon as
  -- the smaller id space exceeds N.
  SELECT DISTINCT
    CASE WHEN ca.is_gated = 1 THEN 'gated' ELSE 'ungated' END AS gate_class,
    COALESCE('L' || ce.lead_id, 'C' || ce.contact_id) AS person_key,
    ce.lead_id
  FROM content_engagement ce
  JOIN content_asset ca ON ca.id = ce.content_asset_id
)
SELECT
  ge.gate_class,
  COUNT(DISTINCT ge.person_key) AS unique_engagers,
  COUNT(DISTINCT CASE WHEN l.mql_date IS NOT NULL THEN ge.person_key END) AS mql_count,
  ROUND(100.0 * COUNT(DISTINCT CASE WHEN l.mql_date IS NOT NULL THEN ge.person_key END)
         / NULLIF(COUNT(DISTINCT ge.person_key), 0), 2) AS mql_rate_pct
FROM gated_engagers ge
LEFT JOIN lead l ON l.id = ge.lead_id
GROUP BY ge.gate_class;
```

**Expected Result Description:** 2 rows. Expectation: gated content engagers have higher MQL rate (because the form fill itself creates the lead and demonstrates intent). Trade-off: gating reduces total engagement.

---

## B15: Email_Blast Reactivation of Dormant Leads

**Business Context:** Demand Gen wants to see if email reactivation campaigns work on leads that went silent for 90+ days. Did sending an Email_Blast cause dormant leads to re-engage (score event after dormancy)?

**Category:** Date Difference + Filter
**Difficulty:** Advanced
**Business Role:** Demand Gen Manager

```sql
WITH dormant_then_email AS (
  SELECT
    cm.lead_id,
    cm.engaged_at AS reactivation_touch
  FROM campaign_member cm
  JOIN campaign c ON c.id = cm.campaign_id
  WHERE c.campaign_type = 'Email_Blast'
    AND cm.lead_id IS NOT NULL
),
prior_score_event AS (
  SELECT
    dte.lead_id,
    dte.reactivation_touch,
    MAX(lse.occurred_at) AS last_event_before
  FROM dormant_then_email dte
  LEFT JOIN lead_scoring_event lse ON lse.lead_id = dte.lead_id
    AND lse.occurred_at < dte.reactivation_touch
  GROUP BY dte.lead_id, dte.reactivation_touch
),
post_score_event AS (
  SELECT
    dte.lead_id,
    dte.reactivation_touch,
    MIN(lse.occurred_at) AS first_event_after
  FROM dormant_then_email dte
  JOIN lead_scoring_event lse ON lse.lead_id = dte.lead_id
    AND lse.occurred_at > dte.reactivation_touch
  GROUP BY dte.lead_id, dte.reactivation_touch
)
SELECT
  COUNT(*) AS leads_reactivated,
  COUNT(CASE WHEN JULIANDAY(p.reactivation_touch) - JULIANDAY(pre.last_event_before) > 90
             THEN 1 END) AS dormant_90d_then_blast,
  COUNT(CASE WHEN JULIANDAY(p.reactivation_touch) - JULIANDAY(pre.last_event_before) > 90
                  AND JULIANDAY(post.first_event_after) - JULIANDAY(p.reactivation_touch) < 14
             THEN 1 END) AS reactivated_within_14d,
  ROUND(100.0 * COUNT(CASE WHEN JULIANDAY(p.reactivation_touch) - JULIANDAY(pre.last_event_before) > 90
                  AND JULIANDAY(post.first_event_after) - JULIANDAY(p.reactivation_touch) < 14
             THEN 1 END)
        / NULLIF(COUNT(CASE WHEN JULIANDAY(p.reactivation_touch) - JULIANDAY(pre.last_event_before) > 90 THEN 1 END), 0), 1)
    AS reactivation_rate_pct
FROM dormant_then_email p
LEFT JOIN prior_score_event pre USING (lead_id, reactivation_touch)
LEFT JOIN post_score_event post USING (lead_id, reactivation_touch);
```

**Expected Result Description:** A single summary row showing total dormant-then-blast leads, how many had no events in the prior 90 days, and how many produced an event within 14 days after the blast. Reactivation rates of 10–25% are healthy.

---

## B16: Sales Cycle by Tier (Median + p90)

**Business Context:** VP Sales wants to see the spread of sales cycle lengths by tier. The median tells the typical case; p90 reveals the worst-case (Enterprise outliers can run 12+ months).

**Category:** Aggregation + Percentile
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
WITH won_with_cycle AS (
  SELECT
    a.account_tier,
    CAST(JULIANDAY(o.actual_close_date) - JULIANDAY(DATE(o.created_at)) AS INT) AS cycle_days
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  JOIN account a ON a.id = o.account_id
  WHERE s.is_won = 1 AND o.actual_close_date IS NOT NULL
),
ranked AS (
  SELECT
    account_tier,
    cycle_days,
    ROW_NUMBER() OVER (PARTITION BY account_tier ORDER BY cycle_days) AS rn,
    COUNT(*) OVER (PARTITION BY account_tier) AS n
  FROM won_with_cycle
)
SELECT
  account_tier,
  MAX(n) AS won_count,
  MIN(cycle_days) AS min_days,
  ROUND(AVG(cycle_days), 0) AS avg_days,
  MAX(CASE WHEN rn = (n + 1) / 2 THEN cycle_days END) AS median_days,
  MAX(CASE WHEN rn = (n * 9) / 10 THEN cycle_days END) AS p90_days,
  MAX(cycle_days) AS max_days
FROM ranked
GROUP BY account_tier
ORDER BY avg_days;
```

**Expected Result Description:** 3 rows (SMB, Mid, Enterprise). SMB median ~60–90 days, Mid ~120–160, Enterprise ~200–300. Max should show enormous outliers for Enterprise (year-long deals).

---

## B17: Stage-to-Stage Conversion + Median Days in Stage

**Business Context:** VP Sales wants to find pipeline bottlenecks. Which stage has the worst pass-through? Which stage takes the longest? Combined view = "what stage is killing us?"

**Category:** Self-Join + CTE
**Difficulty:** Advanced
**Business Role:** VP Sales

```sql
WITH stage_visits AS (
  SELECT
    t.opportunity_id,
    s.stage_name,
    s.stage_order,
    t.transitioned_at,
    t.days_in_previous_stage
  FROM stage_transition t
  JOIN opportunity_stage s ON s.id = t.to_stage_id
),
ever_in_stage AS (
  SELECT
    stage_name,
    stage_order,
    COUNT(DISTINCT opportunity_id) AS opp_count_ever,
    AVG(days_in_previous_stage) AS avg_days_in_prev_stage
  FROM stage_visits
  GROUP BY stage_name, stage_order
)
SELECT
  curr.stage_name AS from_stage,
  next.stage_name AS to_stage,
  curr.opp_count_ever AS opps_in_from,
  next.opp_count_ever AS opps_in_to,
  ROUND(100.0 * next.opp_count_ever / NULLIF(curr.opp_count_ever, 0), 1) AS conversion_pct,
  ROUND(next.avg_days_in_prev_stage, 0) AS avg_days_in_from
FROM ever_in_stage curr
JOIN ever_in_stage next ON next.stage_order = curr.stage_order + 1
WHERE curr.stage_order BETWEEN 1 AND 4
ORDER BY curr.stage_order;
```

**Expected Result Description:** 4 rows (Disc→Demo, Demo→Eval, Eval→Proposal, Proposal→Negot). Lowest conversion often Eval→Proposal (technical evaluation fails). Average days highest at Evaluation/POC.

---

## B18: Win/Loss Reason Matrix by Competitor & Industry

**Business Context:** RevOps wants to find patterns. Are we losing more often to Datadog in Fintech? To Honeycomb in Mid-Market? The matrix exposes systemic competitive weakness.

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** RevOps

```sql
SELECT
  ind.industry_name,
  COUNT(*) AS lost_count,
  SUM(CASE WHEN o.won_lost_reason LIKE '%Datadog%' THEN 1 ELSE 0 END) AS lost_to_datadog,
  SUM(CASE WHEN o.won_lost_reason LIKE '%New Relic%' THEN 1 ELSE 0 END) AS lost_to_newrelic,
  SUM(CASE WHEN o.won_lost_reason LIKE '%Honeycomb%' THEN 1 ELSE 0 END) AS lost_to_honeycomb,
  SUM(CASE WHEN o.won_lost_reason = 'Budget Cut' THEN 1 ELSE 0 END) AS lost_to_budget,
  SUM(CASE WHEN o.won_lost_reason = 'Champion Left' THEN 1 ELSE 0 END) AS lost_to_champ_left,
  SUM(CASE WHEN o.won_lost_reason = 'Project Postponed' THEN 1 ELSE 0 END) AS lost_to_postponement,
  SUM(CASE WHEN o.won_lost_reason = 'No Decision' THEN 1 ELSE 0 END) AS lost_to_indecision
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
JOIN account a ON a.id = o.account_id
JOIN industry ind ON ind.id = a.industry_id
WHERE s.stage_name = 'Closed-Lost'
GROUP BY ind.industry_name
ORDER BY lost_count DESC;
```

**Expected Result Description:** ~12 rows (one per industry). Fintech / SaaS / Healthcare Tech typically dominate the loss count. Datadog is the most common competitor across industries.

---

## B19: Stage Regression Detection (Opps Moving Backwards)

**Business Context:** RevOps wants to flag opportunities whose stage moved *backwards* during their lifetime — e.g., from Demo back to Discovery. This is a major risk signal: the deal isn't moving forward despite stage flag changes.

**Category:** Self-Join
**Difficulty:** Advanced
**Business Role:** RevOps

```sql
SELECT
  t1.opportunity_id,
  o.opportunity_name,
  a.company_name,
  sf.stage_name AS from_stage,
  st.stage_name AS to_stage,
  DATE(t1.transitioned_at) AS regression_date,
  o.amount_usd
FROM stage_transition t1
JOIN opportunity_stage sf ON sf.id = t1.from_stage_id
JOIN opportunity_stage st ON st.id = t1.to_stage_id
JOIN opportunity o ON o.id = t1.opportunity_id
JOIN account a ON a.id = o.account_id
WHERE sf.stage_order > st.stage_order  -- went backwards
  AND st.is_closed = 0  -- still open after regression
ORDER BY t1.transitioned_at DESC;
```

**Expected Result Description:** This depends on generation: under the current logic, regressions are rare (only happens if you generate them explicitly). Many production datasets show 5–10% of opps regress at least once. Use this query as a template — substitute with custom regression-generating logic if needed.

---

## B20: Forecast Variance — Predicted vs Actual

**Business Context:** RevOps audits the team's forecasting accuracy. For Closed-Won deals, compare the `expected_close_date` at *creation* (initial transition) vs the `actual_close_date` — how often, and by how much, did predictions slip?

**Category:** Date Math + Aggregation
**Difficulty:** Advanced
**Business Role:** RevOps

```sql
WITH initial_expected_close AS (
  -- The expected_close_date at the very first transition (opportunity creation)
  SELECT
    t.opportunity_id,
    t.expected_close_date_at_transition AS initial_expected_close
  FROM stage_transition t
  WHERE t.from_stage_id IS NULL  -- creation transition
),
won_opps AS (
  SELECT o.id, o.amount_usd, o.actual_close_date
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1
)
SELECT
  COUNT(*) AS won_opp_count,
  ROUND(AVG(JULIANDAY(actual_close_date) - JULIANDAY(initial_expected_close)), 1) AS avg_slip_days,
  SUM(CASE WHEN actual_close_date <= initial_expected_close THEN 1 ELSE 0 END) AS on_or_early,
  SUM(CASE WHEN actual_close_date > initial_expected_close
            AND actual_close_date <= DATE(initial_expected_close, '+30 days')
            THEN 1 ELSE 0 END) AS slipped_30d,
  SUM(CASE WHEN actual_close_date > DATE(initial_expected_close, '+30 days') THEN 1 ELSE 0 END) AS slipped_more_than_30d
FROM won_opps w
JOIN initial_expected_close iec ON iec.opportunity_id = w.id;
```

**Expected Result Description:** Single row. Typically 30–50% of Wons close on or before initial estimate, 30% slip within 30 days, and 20–30% slip by more than a month. Avg slip is usually positive (deals slip more than they accelerate).

---

## B21: Slipped Opportunities — Close Date Pushed 2+ Times

**Business Context:** RevOps wants to flag deals where the `expected_close_date` has been moved multiple times during pipeline progression. These deals are at very high risk of going Lost or stalling.

**Category:** Aggregation on history
**Difficulty:** Advanced
**Business Role:** RevOps

```sql
WITH close_date_changes AS (
  SELECT
    opportunity_id,
    COUNT(DISTINCT expected_close_date_at_transition) AS distinct_close_dates,
    MIN(expected_close_date_at_transition) AS earliest_close_date,
    MAX(expected_close_date_at_transition) AS latest_close_date
  FROM stage_transition
  GROUP BY opportunity_id
  HAVING COUNT(DISTINCT expected_close_date_at_transition) >= 3  -- 3+ distinct values means 2+ slips
)
SELECT
  cdc.opportunity_id,
  o.opportunity_name,
  a.company_name,
  a.account_tier,
  s.stage_name AS current_stage,
  o.amount_usd,
  cdc.distinct_close_dates - 1 AS times_slipped,
  cdc.earliest_close_date AS initial_close_date,
  cdc.latest_close_date AS current_close_date,
  CAST(JULIANDAY(cdc.latest_close_date) - JULIANDAY(cdc.earliest_close_date) AS INT) AS total_slip_days
FROM close_date_changes cdc
JOIN opportunity o ON o.id = cdc.opportunity_id
JOIN account a ON a.id = o.account_id
JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE s.is_closed = 0  -- still open
ORDER BY times_slipped DESC, total_slip_days DESC
LIMIT 50;
```

**Expected Result Description:** Open opps that have slipped close date 2+ times. Enterprise deals tend to dominate (long sales cycles, more chances to slip).

---

## B22: Open Pipeline Concentration Risk

**Business Context:** VP Sales wants to assess pipeline concentration risk. Is open ARR spread across many AEs, or concentrated in 2-3 mega-deals owned by 1 AE? Concentration = risk if those few deals slip.

**Category:** Window + Cumulative
**Difficulty:** Advanced
**Business Role:** VP Sales

```sql
WITH ranked AS (
  SELECT
    o.id AS opp_id,
    a.company_name,
    o.amount_usd,
    s.stage_name,
    sr.first_name || ' ' || sr.last_name AS ae_name,
    RANK() OVER (ORDER BY o.amount_usd DESC) AS rank_in_pipe,
    SUM(o.amount_usd) OVER (ORDER BY o.amount_usd DESC
                            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_arr,
    SUM(o.amount_usd) OVER () AS total_open_arr
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  JOIN account a ON a.id = o.account_id
  JOIN sales_rep sr ON sr.id = o.owner_ae_id
  WHERE s.is_closed = 0
)
SELECT
  opp_id,
  company_name,
  ROUND(amount_usd, 0) AS amount_usd,
  stage_name,
  ae_name,
  rank_in_pipe,
  ROUND(100.0 * cum_arr / total_open_arr, 1) AS cum_pct_of_pipe
FROM ranked
WHERE rank_in_pipe <= 20  -- top 20 opps
ORDER BY rank_in_pipe;
```

**Expected Result Description:** Top 20 opps ranked by amount. `cum_pct_of_pipe` shows what % of total open pipeline is concentrated. If top 5 = 50% of pipeline, that's high risk.

---

## B23: SDR SLA Compliance — MQL → First Email Within 24h

**Business Context:** The SDR team has an SLA: every MQL must receive a first SDR email within 24 hours of becoming MQL. Compliance below 80% triggers SDR Manager intervention.

**Category:** Date Difference + Self-Join
**Difficulty:** Advanced
**Business Role:** SDR Manager

```sql
WITH mql_leads AS (
  SELECT id AS lead_id, mql_date, assigned_sdr_id
  FROM lead
  WHERE mql_date IS NOT NULL
    AND assigned_sdr_id IS NOT NULL
),
first_sdr_email AS (
  SELECT
    se.recipient_lead_id AS lead_id,
    MIN(se.sent_at) AS first_email_at
  FROM sales_email se
  WHERE se.recipient_lead_id IS NOT NULL
  GROUP BY se.recipient_lead_id
)
SELECT
  sr.id AS sdr_id,
  sr.first_name || ' ' || sr.last_name AS sdr_name,
  COUNT(ml.lead_id) AS mqls_assigned,
  SUM(CASE WHEN JULIANDAY(fse.first_email_at) - JULIANDAY(ml.mql_date) <= 1
            THEN 1 ELSE 0 END) AS compliant_within_24h,
  ROUND(100.0 * SUM(CASE WHEN JULIANDAY(fse.first_email_at) - JULIANDAY(ml.mql_date) <= 1
            THEN 1 ELSE 0 END) / COUNT(ml.lead_id), 1) AS sla_compliance_pct
FROM mql_leads ml
LEFT JOIN first_sdr_email fse ON fse.lead_id = ml.lead_id
JOIN sales_rep sr ON sr.id = ml.assigned_sdr_id
WHERE sr.role = 'SDR'
GROUP BY sr.id
HAVING COUNT(ml.lead_id) >= 5
ORDER BY sla_compliance_pct ASC;
```

**Expected Result Description:** ~12 rows (one per SDR with ≥ 5 MQLs). Compliance below 70% is critical; above 90% is excellent. Sorted ascending so bottom performers come first.

---

## B24: AE Quota Attainment Ranking

**Business Context:** VP Sales reviews quarterly: who's hitting quota and who isn't? Quota_attainment = YTD Won ARR / quota. The leaderboard drives bonuses and PIPs.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** VP Sales

```sql
-- Use CASE inside SUM rather than is_won as a JOIN predicate, otherwise
-- LEFT JOIN keeps non-won opps (with NULL stage) and SUM counts them too.
SELECT
  sr.id AS ae_id,
  sr.first_name || ' ' || sr.last_name AS ae_name,
  sr.role,
  sr.region,
  ROUND(sr.quota_usd, 0) AS quota_usd,
  ROUND(COALESCE(SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END), 0), 0) AS won_arr_usd,
  ROUND(100.0 * COALESCE(SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END), 0)
        / NULLIF(sr.quota_usd, 0), 1) AS attainment_pct,
  SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) AS won_count
FROM sales_rep sr
LEFT JOIN opportunity o ON o.owner_ae_id = sr.id
LEFT JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE sr.role LIKE 'AE_%' AND sr.is_active = 1
GROUP BY sr.id
ORDER BY attainment_pct DESC;
```

**Expected Result Description:** ~24 AEs ranked by attainment %. Some will be > 100% (President's Club tier); some < 50% (PIP risk). Enterprise AEs swing widest because a single deal can move them from 0% to 200%.

---

## B25: SDR Sequence Step Funnel Decay

**Business Context:** SDR Manager wants to see at which step in the sequence reply rates collapse. Step 1 reply rate is the baseline; step 4-7 should decay gracefully, not cliff.

**Category:** Aggregation by step
**Difficulty:** Basic
**Business Role:** SDR Manager

```sql
SELECT
  sequence_step,
  COUNT(*) AS emails_at_step,
  SUM(opened) AS opens,
  SUM(clicked) AS clicks,
  SUM(replied) AS replies,
  ROUND(100.0 * SUM(opened) / COUNT(*), 1) AS open_rate_pct,
  ROUND(100.0 * SUM(clicked) / COUNT(*), 1) AS click_rate_pct,
  ROUND(100.0 * SUM(replied) / COUNT(*), 1) AS reply_rate_pct
FROM sales_email
WHERE bounced = 0  -- exclude bounces
GROUP BY sequence_step
ORDER BY sequence_step;
```

**Expected Result Description:** 7 rows (steps 1-7). Open rates should decay smoothly from ~35% to ~15%. Reply rate similar. A cliff at any step suggests sequence content is broken at that step.

---

## B26: Reply Sentiment Distribution by Rep

**Business Context:** Beyond reply *rate*, SDR Manager cares about reply *quality*. A rep with 5% reply rate but 100% `not_interested` is worse than a rep with 2% reply rate and 50% `positive`. This query shows sentiment mix per rep.

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** SDR Manager

```sql
SELECT
  sr.id AS rep_id,
  sr.first_name || ' ' || sr.last_name AS rep_name,
  COUNT(se.id) AS total_emails,
  SUM(CASE WHEN se.replied = 1 THEN 1 ELSE 0 END) AS total_replies,
  SUM(CASE WHEN se.reply_sentiment = 'positive' THEN 1 ELSE 0 END) AS positive,
  SUM(CASE WHEN se.reply_sentiment = 'neutral' THEN 1 ELSE 0 END) AS neutral,
  SUM(CASE WHEN se.reply_sentiment = 'negative' THEN 1 ELSE 0 END) AS negative,
  SUM(CASE WHEN se.reply_sentiment = 'not_interested' THEN 1 ELSE 0 END) AS not_interested,
  SUM(CASE WHEN se.reply_sentiment = 'auto_reply' THEN 1 ELSE 0 END) AS auto_reply,
  ROUND(100.0 * SUM(CASE WHEN se.reply_sentiment = 'positive' THEN 1 ELSE 0 END)
         / NULLIF(SUM(CASE WHEN se.replied = 1 THEN 1 ELSE 0 END), 0), 1) AS pct_positive_of_replies
FROM sales_email se
JOIN sales_rep sr ON sr.id = se.sender_rep_id
WHERE sr.role IN ('SDR','AE_SMB','AE_Mid','AE_Enterprise')
GROUP BY sr.id
HAVING total_emails >= 100
ORDER BY pct_positive_of_replies DESC;
```

**Expected Result Description:** ~30 reps. Top performers have 25%+ positive among replies; bottom have <10% positive (mostly not_interested). Reveals reps whose messaging needs work even if their reply rate is OK.

---

## B27: Manager Team Rollup (Won ARR via Self-FK)

**Business Context:** VP Sales rolls Won ARR up by manager via the `sales_rep.manager_id` self-FK. Also breaks down by role within the team.

**Category:** Self-Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
-- Same pattern as B24: keep is_won in a CASE inside SUM, not as a JOIN predicate.
SELECT
  m.id AS manager_id,
  m.first_name || ' ' || m.last_name AS manager_name,
  m.region,
  r.role AS report_role,
  COUNT(DISTINCT r.id) AS report_count,
  SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) AS won_opp_count,
  ROUND(COALESCE(SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END), 0), 0) AS won_arr_usd
FROM sales_rep m
JOIN sales_rep r ON r.manager_id = m.id
LEFT JOIN opportunity o ON o.owner_ae_id = r.id
LEFT JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE m.role = 'Manager'
GROUP BY m.id, r.role
ORDER BY manager_name, won_arr_usd DESC;
```

**Expected Result Description:** ~16 rows (4 managers × 4 report roles). Shows team composition + revenue contribution by role. AE_Enterprise rows under each manager typically dominate revenue.

---

## B28: Rep Ramp-Up Analysis (Hire → First Won)

**Business Context:** VP Sales wants to know: how long after hire does a new AE close their first deal? Industry benchmark is 90 days for SMB, 180 for Enterprise. Reps significantly above benchmark may need coaching.

**Category:** Date Difference + Join
**Difficulty:** Intermediate
**Business Role:** VP Sales

```sql
WITH first_won AS (
  SELECT
    o.owner_ae_id,
    MIN(o.actual_close_date) AS first_won_date
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1
  GROUP BY o.owner_ae_id
)
SELECT
  sr.id AS ae_id,
  sr.first_name || ' ' || sr.last_name AS ae_name,
  sr.role,
  sr.hire_date,
  fw.first_won_date,
  CAST(JULIANDAY(fw.first_won_date) - JULIANDAY(sr.hire_date) AS INT) AS days_to_first_win
FROM sales_rep sr
LEFT JOIN first_won fw ON fw.owner_ae_id = sr.id
WHERE sr.role LIKE 'AE_%'
  AND sr.is_active = 1
  AND fw.first_won_date IS NOT NULL
ORDER BY days_to_first_win;
```

**Expected Result Description:** ~20 rows (active AEs with at least one Won). Fast rampers (SMB) often <60 days; Enterprise rampers can be 120-300 days. AEs with NULL first_won_date (no wins yet) are excluded — flag separately.

---

## B29: First-Touch vs Last-Touch vs W-Shaped Attribution

**Business Context:** RevOps wants to compare three attribution models for the same set of Won opportunities. Different models will credit different channels — leadership needs this to choose the "official" model.

**Category:** CTE + Window
**Difficulty:** Advanced
**Business Role:** RevOps

```sql
-- All three attribution CTEs are keyed by campaign_code so the comparison
-- is apples-to-apples. (Previously first_touch keyed by lead_source.source_code,
-- last_touch and w_shaped keyed by campaign.campaign_code — a dimension
-- mismatch that produced essentially-independent columns.)
WITH won_opps AS (
  SELECT o.id, o.amount_usd, o.source_lead_id, o.account_id, o.actual_close_date
  FROM opportunity o
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1
),
-- First-touch: campaign tagged on the source lead (NULL if direct-outbound)
first_touch AS (
  SELECT
    c.campaign_code,
    SUM(wo.amount_usd) AS first_touch_arr_usd
  FROM won_opps wo
  JOIN lead l ON l.id = wo.source_lead_id
  JOIN campaign c ON c.id = l.source_campaign_id
  GROUP BY c.campaign_code
),
-- Last-touch: campaign of the latest campaign_member on the account before close
last_touch AS (
  SELECT
    cm_latest.campaign_code,
    SUM(wo.amount_usd) AS last_touch_arr_usd
  FROM won_opps wo
  JOIN (
    SELECT
      COALESCE(l.account_id, c.account_id) AS account_id,
      camp.campaign_code,
      cm.engaged_at,
      ROW_NUMBER() OVER (
        PARTITION BY COALESCE(l.account_id, c.account_id)
        ORDER BY cm.engaged_at DESC
      ) AS rn_desc
    FROM campaign_member cm
    LEFT JOIN lead l ON l.id = cm.lead_id
    LEFT JOIN contact c ON c.id = cm.contact_id
    JOIN campaign camp ON camp.id = cm.campaign_id
  ) cm_latest ON cm_latest.account_id = wo.account_id AND cm_latest.rn_desc = 1
  GROUP BY cm_latest.campaign_code
),
-- W-shaped: per-campaign weighted credit. attribution_credit_pct already encodes
-- the W-shape (30 / 30 / 30 / 10) split per Won-opp path.
w_shaped AS (
  SELECT
    c.campaign_code,
    SUM(cm.attribution_credit_pct / 100.0 * wo.amount_usd) AS w_arr_usd
  FROM won_opps wo
  JOIN account a ON a.id = wo.account_id
  JOIN campaign_member cm
    ON cm.contact_id IN (SELECT id FROM contact WHERE account_id = a.id)
    OR cm.lead_id    IN (SELECT id FROM lead    WHERE account_id = a.id)
  JOIN campaign c ON c.id = cm.campaign_id
  WHERE cm.attribution_credit_pct > 0
  GROUP BY c.campaign_code
)
-- Portable equivalent of triple FULL OUTER JOIN: build the campaign_code
-- universe first, then LEFT JOIN each attribution view.
,all_codes AS (
  SELECT campaign_code FROM first_touch
  UNION SELECT campaign_code FROM last_touch
  UNION SELECT campaign_code FROM w_shaped
)
SELECT
  ac.campaign_code,
  ROUND(COALESCE(ft.first_touch_arr_usd, 0), 0) AS first_touch_arr,
  ROUND(COALESCE(lt.last_touch_arr_usd, 0), 0)  AS last_touch_arr,
  ROUND(COALESCE(ws.w_arr_usd, 0), 0)           AS w_shaped_arr
FROM all_codes ac
LEFT JOIN first_touch ft ON ft.campaign_code = ac.campaign_code
LEFT JOIN last_touch  lt ON lt.campaign_code = ac.campaign_code
LEFT JOIN w_shaped    ws ON ws.campaign_code = ac.campaign_code
ORDER BY first_touch_arr DESC;
```

**Expected Result Description:** Multi-row table comparing 3 attribution models per source. Often dramatic differences: First-touch over-credits sources with high lead volume; Last-touch over-credits demo-request style; W-shaped balances better.

---

## B30: Source × Tier Win Rate Pivot Matrix

**Business Context:** Demand Gen wants to see win rate as a matrix: for each lead source × each account tier, what % of opps win? Identifies the *best combo* (e.g., Partner Referral × Enterprise might be 60%).

**Category:** Pivot + Aggregation
**Difficulty:** Intermediate
**Business Role:** Demand Gen Manager

```sql
SELECT
  ls.source_code,
  COUNT(*) AS opp_count,
  ROUND(100.0 * SUM(CASE WHEN s.is_won=1 AND a.account_tier='SMB' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN a.account_tier='SMB' THEN 1 ELSE 0 END), 0), 1) AS smb_win_rate_pct,
  ROUND(100.0 * SUM(CASE WHEN s.is_won=1 AND a.account_tier='Mid' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN a.account_tier='Mid' THEN 1 ELSE 0 END), 0), 1) AS mid_win_rate_pct,
  ROUND(100.0 * SUM(CASE WHEN s.is_won=1 AND a.account_tier='Enterprise' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN a.account_tier='Enterprise' THEN 1 ELSE 0 END), 0), 1) AS enterprise_win_rate_pct,
  SUM(CASE WHEN a.account_tier='SMB' THEN 1 ELSE 0 END) AS smb_opps,
  SUM(CASE WHEN a.account_tier='Mid' THEN 1 ELSE 0 END) AS mid_opps,
  SUM(CASE WHEN a.account_tier='Enterprise' THEN 1 ELSE 0 END) AS ent_opps
FROM opportunity o
JOIN opportunity_stage s ON s.id = o.current_stage_id
JOIN account a ON a.id = o.account_id
JOIN lead_source ls ON ls.id = o.source_id
GROUP BY ls.source_code
ORDER BY opp_count DESC;
```

**Expected Result Description:** 10 rows (one per source). Useful for spotting hidden gems — a source with low total volume but high Enterprise win rate is a double-down candidate.

---

## B31: CAC Payback by Channel

**Business Context:** CFO wants the most rigorous version of D3 — per-channel CAC, payback period, and how that compares to the SaaS Magic Number heuristic.

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business Role:** CFO

```sql
WITH channel_metrics AS (
  SELECT
    ls.source_code,
    ls.typical_cost_per_lead_usd,
    COUNT(DISTINCT l.id) AS leads,
    COUNT(DISTINCT CASE WHEN l.mql_date IS NOT NULL THEN l.id END) AS mqls,
    COUNT(DISTINCT o.id) AS opps,
    SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) AS wins,
    SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END) AS won_arr_usd
  FROM lead_source ls
  LEFT JOIN lead l ON l.source_id = ls.id
  LEFT JOIN opportunity o ON o.source_lead_id = l.id
  LEFT JOIN opportunity_stage s ON s.id = o.current_stage_id
  GROUP BY ls.source_code, ls.typical_cost_per_lead_usd
)
SELECT
  source_code,
  leads,
  mqls,
  opps,
  wins,
  ROUND(won_arr_usd, 0) AS won_arr_usd,
  ROUND(typical_cost_per_lead_usd * leads, 0) AS implied_spend_usd,
  ROUND(typical_cost_per_lead_usd * leads / NULLIF(wins, 0), 0) AS cac_usd,
  ROUND((typical_cost_per_lead_usd * leads / NULLIF(wins, 0))
         / NULLIF((won_arr_usd / wins) / 12, 0), 1) AS payback_months
FROM channel_metrics
WHERE wins > 0
ORDER BY payback_months ASC;
```

**Expected Result Description:** ~7-9 rows (channels with at least one win). Payback under 12 months is excellent; over 24 months is concerning. Free channels (PARTNER_REFERRAL, OUTBOUND_SDR) have low CAC due to no lead cost.

---

## B32: Influenced Pipeline Hidden in W-Shaped Credit

**Business Context:** RevOps suspects some campaigns get no credit under first-touch attribution but significant credit under W-shaped — these are "hidden influencers" worth more than the raw funnel suggests.

**Category:** Multi-Join + Filter
**Difficulty:** Advanced
**Business Role:** RevOps

```sql
WITH w_credit_by_camp AS (
  SELECT
    c.id AS campaign_id,
    c.campaign_name,
    c.campaign_type,
    SUM(cm.attribution_credit_pct) AS total_credit_pct,
    SUM(cm.attribution_credit_pct / 100.0 * o.amount_usd) AS w_shaped_arr_usd
  FROM campaign c
  JOIN campaign_member cm ON cm.campaign_id = c.id
  JOIN account a ON a.id = COALESCE(
    (SELECT account_id FROM lead WHERE id = cm.lead_id),
    (SELECT account_id FROM contact WHERE id = cm.contact_id)
  )
  JOIN opportunity o ON o.account_id = a.id
  JOIN opportunity_stage s ON s.id = o.current_stage_id
  WHERE s.is_won = 1 AND cm.attribution_credit_pct > 0
  GROUP BY c.id
),
first_touch_count AS (
  SELECT
    c.id AS campaign_id,
    COUNT(DISTINCT o.id) AS first_touch_won_count
  FROM campaign c
  LEFT JOIN lead l ON l.source_campaign_id = c.id
  LEFT JOIN opportunity o ON o.source_lead_id = l.id
  LEFT JOIN opportunity_stage s ON s.id = o.current_stage_id AND s.is_won = 1
  GROUP BY c.id
)
SELECT
  wcb.campaign_id,
  wcb.campaign_name,
  wcb.campaign_type,
  COALESCE(ftc.first_touch_won_count, 0) AS first_touch_wins,
  ROUND(wcb.w_shaped_arr_usd, 0) AS w_shaped_arr_usd
FROM w_credit_by_camp wcb
LEFT JOIN first_touch_count ftc ON ftc.campaign_id = wcb.campaign_id
WHERE COALESCE(ftc.first_touch_won_count, 0) = 0
  AND wcb.w_shaped_arr_usd > 0
ORDER BY w_shaped_arr_usd DESC
LIMIT 20;
```

**Expected Result Description:** Top 20 "hidden influencer" campaigns — they get credit under W-shaped but had no Won-from-first-touch leads. These are the assists in basketball; they help close deals without sourcing them.

---

## B33: ABM Multi-Stakeholder Coverage Depth

**Business Context:** ABM Lead measures how many distinct buying personas have been touched per target account. Best practice: ≥3 personas engaged for Tier-1 accounts.

**Category:** Multi-Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** ABM Lead

```sql
WITH target_account_personas AS (
  SELECT
    tal.account_id,
    tal.tier,
    a.company_name,
    COUNT(DISTINCT c.persona) AS distinct_personas_touched,
    COUNT(DISTINCT c.id) AS distinct_contacts
  FROM target_account_list tal
  JOIN account a ON a.id = tal.account_id
  LEFT JOIN contact c ON c.account_id = tal.account_id
  GROUP BY tal.account_id, tal.tier
)
SELECT
  tier,
  COUNT(*) AS target_account_count,
  ROUND(AVG(distinct_personas_touched), 1) AS avg_distinct_personas,
  ROUND(AVG(distinct_contacts), 1) AS avg_distinct_contacts,
  SUM(CASE WHEN distinct_personas_touched >= 3 THEN 1 ELSE 0 END) AS multi_persona_accounts,
  ROUND(100.0 * SUM(CASE WHEN distinct_personas_touched >= 3 THEN 1 ELSE 0 END) / COUNT(*), 1)
    AS pct_with_3plus_personas
FROM target_account_personas
GROUP BY tier
ORDER BY tier;
```

**Expected Result Description:** 3 rows (Tier 1, 2, 3). Tier-1 accounts should have the deepest coverage (highest avg_distinct_personas and pct_with_3plus_personas). If Tier-1 is below 50% on 3+ personas, ABM strategy needs work.

---

## B34: ABM vs Non-ABM Win Rate Comparison

**Business Context:** VP Sales / ABM Lead wants empirical proof that ABM works. Win rate and average deal size should both be higher for ABM target accounts than for non-target accounts.

**Category:** Aggregation + Filter
**Difficulty:** Basic
**Business Role:** VP Sales

```sql
SELECT
  CASE WHEN a.is_target_account = 1 THEN 'ABM Target' ELSE 'Non-ABM' END AS account_class,
  COUNT(o.id) AS opp_count,
  SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) AS won_count,
  ROUND(100.0 * SUM(CASE WHEN s.is_won = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(o.id), 0), 1) AS win_rate_pct,
  ROUND(AVG(CASE WHEN s.is_won = 1 THEN o.amount_usd END), 0) AS avg_won_deal_usd,
  ROUND(SUM(CASE WHEN s.is_won = 1 THEN o.amount_usd ELSE 0 END), 0) AS total_won_arr_usd
FROM account a
JOIN opportunity o ON o.account_id = a.id
JOIN opportunity_stage s ON s.id = o.current_stage_id
GROUP BY account_class;
```

**Expected Result Description:** 2 rows. ABM Target accounts should show higher win rate AND larger avg deal size (since ABM focuses on Mid/Enterprise). Total ARR comparison shows whether ABM is moving the needle in absolute terms.

---

## B35: Account Expansion — Customers with Multiple Wins

**Business Context:** RevOps wants to find existing customers who have won multiple opportunities — these are expansion / upsell candidates. Even better: identify those whose latest Won opp is recent (renewal window).

**Category:** Aggregation + HAVING
**Difficulty:** Intermediate
**Business Role:** RevOps

```sql
SELECT
  a.id AS account_id,
  a.company_name,
  a.account_tier,
  COUNT(o.id) AS won_opp_count,
  ROUND(SUM(o.amount_usd), 0) AS total_arr_won_usd,
  MIN(o.actual_close_date) AS first_win_date,
  MAX(o.actual_close_date) AS latest_win_date,
  CAST(JULIANDAY('2026-06-01') - JULIANDAY(MAX(o.actual_close_date)) AS INT) AS days_since_last_win
FROM account a
JOIN opportunity o ON o.account_id = a.id
JOIN opportunity_stage s ON s.id = o.current_stage_id
WHERE s.is_won = 1
GROUP BY a.id
HAVING won_opp_count >= 2
ORDER BY won_opp_count DESC, total_arr_won_usd DESC
LIMIT 30;
```

**Expected Result Description:** Multi-win accounts. Smaller subset given the dataset's 18-month timeframe — but enough to demonstrate. Days-since-last-win between 6-12 months marks expansion window.

---

## Query Categories Summary

| Category | Count | Query IDs |
|----------|-------|-----------|
| Aggregation | 12 | D2, D6, D10, D13, D15, B1, B2, B4, B10, B24, B25, B34 |
| Join Operations | 10 | D7, D8, D9, D11, D14, B5, B8, B11, B12, B13 |
| Window Functions | 5 | D5, B6, B19, B22, B29 |
| Date/Time Analysis | 9 | D6, D12, D13, B2, B7, B15, B16, B20, B28 |
| Subqueries / CTEs | 14 | D1, D3, D4, B1, B3, B7, B9, B14, B15, B17, B21, B23, B29, B31 |
| Self-Join | 4 | D14, B17, B19, B27 |
| Pivot | 6 | B4, B5, B13, B18, B26, B30 |
| HAVING / Filter | 6 | B5, B11, B22, B23, B33, B35 |

> Categories overlap — a single query may appear in multiple buckets (e.g., B5 is both Pivot and HAVING/Filter), so the column counts don't need to sum to 50.

## Business Role Coverage

| Role | Count | Query IDs |
|------|-------|-----------|
| CMO | 1 | D1 |
| CFO | 2 | D3, B31 |
| CRO | 1 | D4 |
| Executive | 1 | D5 |
| VP Sales | 11 | D2, D8, D12, D14, B16, B17, B22, B24, B27, B28, B34 |
| VP Marketing | 1 | B1 |
| Demand Gen Manager | 7 | D6, D9, B8, B10, B11, B15, B30 |
| Content Marketing | 4 | D10, B9, B12, B13 |
| SDR Manager | 4 | D7, B23, B25, B26 |
| ABM Lead | 2 | D11, B33 |
| Marketing Ops | 6 | D13, B2, B3, B4, B5, B14 |
| RevOps | 8 | D15, B18, B19, B20, B21, B29, B32, B35 |
| Analyst | 2 | B6, B7 |

## Difficulty Distribution

| Level | Count | Query IDs |
|-------|-------|-----------|
| Basic | 8 | D6, D10, D12, D13, D15, B24, B25, B34 |
| Intermediate | 24 | D1, D2, D7, D8, D9, D11, D14, B1, B2, B4, B5, B8, B10, B11, B13, B14, B16, B18, B26, B27, B28, B30, B33, B35 |
| Advanced | 18 | D3, D4, D5, B3, B6, B7, B9, B12, B15, B17, B19, B20, B21, B22, B23, B29, B31, B32 |

---

## Notes

- All queries are designed for SQLite 3.x. Where SQLite lacks a feature (e.g., native percentile), an idiomatic workaround is used.
- Some queries assume the dataset's reconciled invariants — e.g., that `lead.lead_score` matches the SUM of scoring events. The generator guarantees this.
- For production deployment, queries should be wrapped in materialized views (the ADS layer described in the ER document) rather than re-executed on every dashboard refresh.
- "Today" throughout the queries is hard-coded as `'2026-06-01'` to match the generator's `TODAY` constant. For a live system, replace with `DATE('now')`.

---

End of SQL Queries document.
