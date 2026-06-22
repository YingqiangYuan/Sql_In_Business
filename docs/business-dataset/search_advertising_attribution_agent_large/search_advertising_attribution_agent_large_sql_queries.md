# Search Advertising — Attribution Agent (Large) — SQL Queries Reference

## Overview

This document provides **20 business-oriented SQL queries** for the
`search_advertising_attribution_agent_large` dataset. Each query is paired
with the business question it answers, the role most likely to ask it, the
SQL technique it exercises, and a description of how to read the result.

## Conventions used throughout

These conventions are applied consistently in every query below; they are
stated once here so the queries can omit re-explaining them.

1. **Reference date / "recent" window.** All time-windowed filters anchor on
   the `v_reference_date` view, which exposes `MAX(daily_stats.report_date)`
   (see ER doc §5.2). Queries do not use `DATE('now')` directly. The
   project-standard "recent" windows are:
   - `"last 7 days"` ⇒ `report_date >= DATE((SELECT reference_date FROM v_reference_date), '-7 days')`
   - `"last 14 days"` ⇒ `… '-14 days'`
   - `"last 30 days"` ⇒ `… '-30 days'`
2. **"Active" entity.** A campaign / ad / keyword is "active" when
   `status = 'Enabled'`. An advertiser is "active" when
   `account_status = 'Active'`. An agency_client relationship is "active"
   when `is_active = 1`. **Queries that aggregate keyword / ad_group rows
   for "active" advertisers also filter the parent campaign and ad_group
   to `status = 'Enabled'`** so that paused or removed parents do not
   contribute to the aggregate.
3. **CPA / ROAS.** `CPA = SUM(cost) / NULLIF(SUM(conversions), 0)`;
   `ROAS = SUM(conversion_value) / NULLIF(SUM(cost), 0)`.
4. **`campaign_budget` in-effect resolution.** To find the budget in effect
   on a given `report_date`, take the row with the latest `effective_date`
   that is ≤ `report_date`. Queries that join `campaign_budget` to
   `daily_stats` **must** use this pattern (correlated subquery shown in
   queries 4 and 15) to avoid double-counting when a campaign has multiple
   budget versions.
5. **Three sources of "conversion" data.** This dataset has three places
   where the word "conversion" surfaces, at three different grains and
   scales. They are not directly comparable; pick one per query and stick
   with it.
   - **`daily_stats.conversions`** — engine-reported daily aggregate per
     (campaign, day, device). The 90-day total is on the order of millions.
     Used by Queries **1, 2, 3, 5, 6, 7, 9, 17, 19**.
   - **`conversion` table (5,000 rows)** — Floodlight event log: one row
     per real event, with an explicit `conversion_value` and timestamp.
     Used by Queries **12, 13, 14, 18** (path-length, attribution credit,
     time-to-convert).
   - **`search_term_report.conversions`** — engine-reported daily
     aggregate per (search term, day) — same metric as `daily_stats` but
     at the search-term grain. Used by Query **10** for negative-keyword
     candidates.
   - Queries **4, 8, 11, 15, 16, 20** do not aggregate any conversion
     column.
6. **Non-Search campaigns and `search_*_is`.** `search_impr_share`,
   `search_top_is`, and `search_abs_top_is` are NULL for Display / Video /
   Performance Max / Shopping rows of `daily_stats`. Query 16 filters
   `campaign_type = 'Search'`; queries that aggregate `impression_share`
   include all campaign types.

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|---|---|---|---|
| 1 | Top advertisers by 30-day spend | Executive | Join + Aggregation | Basic |
| 2 | Industry portfolio overview | Executive | Join + Aggregation | Basic |
| 3 | Day-over-day spend trend | Manager | Window Function | Intermediate |
| 4 | Campaign spend vs. budget (fan-out safe) | Manager | CTE + Subquery | Advanced |
| 5 | Campaigns overshooting Target CPA goal | Analyst | CTE + Join | Intermediate |
| 6 | Device-level CTR and CPA | Analyst | Aggregation + Join | Basic |
| 7 | Engine performance comparison | Analyst | Aggregation + Join | Basic |
| 8 | Quality Score distribution by industry | Analyst | Aggregation + Join | Intermediate |
| 9 | Low-Quality-Score keywords in high-spend campaigns | Analyst | Cross-level Join | Advanced |
| 10 | High-cost no-conversion search terms | Operations | LEFT JOIN + Aggregation | Basic |
| 11 | Broad-match overflow share | Analyst | NULL handling + Aggregation | Intermediate |
| 12 | First-touch vs last-touch channel mix | Analyst | CTE + Aggregation | Advanced |
| 13 | Conversion path length distribution | Analyst | Subquery + Aggregation | Intermediate |
| 14 | Channel value under each attribution model | Executive | Aggregation + Join | Intermediate |
| 15 | Budget-constrained campaigns | Manager | CTE + Subquery | Advanced |
| 16 | Top page-position campaigns (Search only, impression-weighted) | Manager | Weighted Aggregation | Intermediate |
| 17 | Agency portfolio performance by tier | Executive | Join + Aggregation | Intermediate |
| 18 | Time-to-conversion by first-touch channel | Analyst | CTE + Join | Intermediate |
| 19 | Week-over-week CPA diagnostic | Manager | CTE + CASE + Date Math | Advanced |
| 20 | Keyword coverage in search-term report | Operations | LEFT JOIN + Aggregation | Basic |

---

## Queries

### Query 1: Top advertisers by 30-day spend

**Business Context:**
An executive starting the weekly stakeholder review wants the headline
numbers: who are our top-spending advertisers in the last 30 days, what
industry are they in, and how is that spend converting? This is the first
slide of almost every business review and is used to allocate attention
between accounts.

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
-- Top 10 advertisers by spend in the last 30 days, with CPA and ROAS.
SELECT
    a.company_name,
    i.name AS industry,
    ROUND(SUM(ds.cost), 2)                                          AS total_spend,
    ROUND(SUM(ds.conversions), 2)                                   AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2)         AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2)    AS roas
FROM advertiser a
JOIN industry i  ON i.id = a.industry_id
JOIN campaign  c ON c.advertiser_id = a.id
JOIN daily_stats ds ON ds.campaign_id = c.id
WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY a.id, a.company_name, i.name
ORDER BY total_spend DESC
LIMIT 10;
```

**Expected Result Description:**
10 rows, one per advertiser, ranked by spend. Spend will range roughly
from a few hundred thousand USD at the top to mid-five-figures at #10.
CPA / ROAS should look plausible (CPA $50–$300, ROAS 1.0–8.0) and vary
across industries.

---

### Query 2: Industry portfolio overview

**Business Context:**
The CMO of an agency wants a one-pager on industry mix: which IAB
verticals are we delivering the most spend in, how many advertisers and
campaigns are active per vertical, and which verticals are pulling the
strongest ROAS? This drives talent allocation and which industries get
case-study marketing investment.

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
SELECT
    i.name                                                       AS industry,
    COUNT(DISTINCT a.id)                                         AS advertiser_count,
    COUNT(DISTINCT c.id)                                         AS campaign_count,
    ROUND(SUM(ds.cost), 2)                                       AS total_spend,
    ROUND(SUM(ds.conversions), 2)                                AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2)      AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM industry i
JOIN advertiser a   ON a.industry_id = i.id
JOIN campaign  c    ON c.advertiser_id = a.id
JOIN daily_stats ds ON ds.campaign_id = c.id
WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY i.id, i.name
ORDER BY total_spend DESC;
```

**Expected Result Description:**
10 rows — one per IAB industry. `advertiser_count` and `campaign_count`
count only entities that delivered impressions in the window. Conversion
value is sampled from per-industry ranges, so Real Estate / Financial
Services / Insurance / Auto post the highest average conversion values
and ROAS, while Restaurants / Retail post the lowest. CPA is mostly
driven by competition (auction CPC + conversion rate) rather than
ticket size, so its ranking does not match the value ranking exactly —
a useful teaching point.

---

### Query 3: Day-over-day spend trend

**Business Context:**
A campaign manager noticed yesterday's spend dashboard showed an anomaly
and wants to see the last two weeks of daily spend with day-over-day
deltas, to confirm whether the spike was a one-day event or a trend
break.

**Category:** Window Function (LAG)
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
WITH daily AS (
    SELECT
        ds.report_date,
        ROUND(SUM(ds.cost), 2)        AS daily_spend,
        ROUND(SUM(ds.conversions), 2) AS daily_conversions
    FROM daily_stats ds
    WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-14 days')
    GROUP BY ds.report_date
)
SELECT
    report_date,
    daily_spend,
    daily_conversions,
    ROUND(daily_spend - LAG(daily_spend) OVER (ORDER BY report_date), 2)
        AS spend_delta,
    ROUND(
        (daily_spend - LAG(daily_spend) OVER (ORDER BY report_date))
        / NULLIF(LAG(daily_spend) OVER (ORDER BY report_date), 0) * 100, 1
    ) AS spend_delta_pct
FROM daily
ORDER BY report_date;
```

**Expected Result Description:**
14 rows in date order. `spend_delta` and `spend_delta_pct` are NULL for
the first row. Day-of-week seasonality will show as a soft weekly pattern;
single-day pct moves of ±15-30% are normal; anything beyond is anomalous.

---

### Query 4: Campaign spend vs. budget (fan-out safe)

**Business Context:**
A campaign manager wants to know which campaigns are spending the most
relative to their daily budget — both to find overspending (pacing
failures) and underspending (wasted runway). This query was a known
fan-out bug in the retired dataset: campaigns with multiple
`campaign_budget` rows would double-count spend when joined directly.

**Category:** CTE + Correlated Subquery
**Difficulty:** Advanced
**Business Role:** Manager

```sql
-- The correlated subquery resolves "the budget in effect on this report_date"
-- by selecting the most recent effective_date <= report_date. Without this,
-- joining campaign_budget to daily_stats double-counts spend for any
-- campaign that has more than one budget row.
WITH effective_budget AS (
    SELECT
        ds.campaign_id,
        ds.report_date,
        ds.cost,
        (
            SELECT cb.daily_budget
            FROM   campaign_budget cb
            WHERE  cb.campaign_id = ds.campaign_id
              AND  cb.effective_date <= ds.report_date
            ORDER BY cb.effective_date DESC
            LIMIT 1
        ) AS daily_budget
    FROM daily_stats ds
    WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-7 days')
),
per_campaign_day AS (
    SELECT
        campaign_id,
        report_date,
        SUM(cost)       AS day_cost,
        MAX(daily_budget) AS daily_budget
    FROM effective_budget
    WHERE daily_budget IS NOT NULL
    GROUP BY campaign_id, report_date
)
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(pc.daily_budget), 2)                                          AS daily_budget,
    ROUND(AVG(pc.day_cost), 2)                                              AS avg_daily_spend,
    ROUND(AVG(pc.day_cost) / NULLIF(AVG(pc.daily_budget), 0) * 100, 1)      AS pacing_pct
FROM per_campaign_day pc
JOIN campaign   c ON c.id = pc.campaign_id
JOIN advertiser a ON a.id = c.advertiser_id
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY pacing_pct DESC
LIMIT 20;
```

**Expected Result Description:**
20 campaigns ranked by `pacing_pct` (≈ average daily spend divided by
average daily budget × 100). Values >100% indicate overspending against
plan; <50% indicates a budget-constrained capacity gap. The
`per_campaign_day` CTE aggregates device-level rows to a campaign-day
grain before averaging, which is what makes the per-campaign average
meaningful.

---

### Query 5: Campaigns overshooting Target CPA goal

**Business Context:**
A paid-search analyst is auditing Smart Bidding performance: the
advertiser asked for `Target CPA`, but the actuals tell a different
story. The analyst needs to know which campaigns are running a Target CPA
strategy and what their actual CPA looks like relative to the target.

**Category:** CTE + Join
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH campaign_actuals AS (
    SELECT
        c.id            AS campaign_id,
        c.campaign_name,
        a.company_name,
        bs.target_cpa,
        ROUND(SUM(ds.cost), 2)                                  AS total_cost,
        ROUND(SUM(ds.conversions), 2)                           AS total_conv,
        ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS actual_cpa
    FROM campaign c
    JOIN advertiser   a   ON a.id = c.advertiser_id
    JOIN bid_strategy bs  ON bs.id = c.bid_strategy_id
    JOIN daily_stats  ds  ON ds.campaign_id = c.id
    WHERE bs.target_cpa IS NOT NULL
      AND ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, bs.target_cpa
)
SELECT
    company_name,
    campaign_name,
    target_cpa,
    actual_cpa,
    ROUND((actual_cpa - target_cpa) / target_cpa * 100, 1) AS over_target_pct,
    total_cost,
    total_conv
FROM campaign_actuals
WHERE actual_cpa > target_cpa
ORDER BY over_target_pct DESC
LIMIT 20;
```

**Expected Result Description:**
Up to 20 campaigns where `actual_cpa > target_cpa`. `over_target_pct` is
the percentage overshoot; values above 30% indicate Smart Bidding is
unable to honor the target and the campaign warrants intervention
(target relaxation, audience widening, or a bid-strategy switch).

---

### Query 6: Device-level CTR and CPA

**Business Context:**
A media analyst is reviewing whether mobile or desktop is more efficient
for the portfolio. The simplest cut is to compare CTR, CPA, and ROAS by
device across the last 30 days.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    d.name                                                       AS device,
    SUM(ds.impressions)                                          AS impressions,
    SUM(ds.clicks)                                               AS clicks,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(ds.cost), 2)                                       AS cost,
    ROUND(SUM(ds.conversions), 2)                                AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2)      AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM daily_stats ds
JOIN device d ON d.id = ds.device_id
WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY d.id, d.name
ORDER BY cost DESC;
```

**Expected Result Description:**
3 rows (Mobile, Desktop, Tablet). The generator applies device
multipliers so the distribution matches industry norms: Mobile carries
~60% of impression volume, Desktop converts at roughly 2× the rate of
Mobile so CPA is the lowest on Desktop, and Tablet is a distant third
at <10% of volume.

---

### Query 7: Engine performance comparison

**Business Context:**
A paid-search analyst at a multi-engine agency wants to compare the two
NA engines (Google Ads, Microsoft Advertising) on click cost and
conversion volume. The portfolio is dominated by Google, but the question
is whether Microsoft is delivering a competitive CPA.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    ea.engine_type,
    COUNT(DISTINCT c.id)                                         AS active_campaigns,
    SUM(ds.impressions)                                          AS impressions,
    SUM(ds.clicks)                                               AS clicks,
    ROUND(SUM(ds.cost), 2)                                       AS cost,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.clicks), 0), 2)           AS avg_cpc,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2)      AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM engine_account ea
JOIN campaign    c  ON c.engine_account_id = ea.id
JOIN daily_stats ds ON ds.campaign_id = c.id
WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY ea.engine_type
ORDER BY cost DESC;
```

**Expected Result Description:**
2 rows. Google Ads will carry ~75% of impressions and spend; Microsoft
Advertising ~25%. Microsoft Advertising shows a meaningfully lower
average CPC (~80% of Google's) but also a ~12% lower conversion rate,
so CPA ends up similar between the two engines. ROAS likewise tracks
close — the engines differ on cost dynamics, not on close-rate quality.

---

### Query 8: Quality Score distribution by industry

**Business Context:**
A search analyst wants to know whether keyword Quality Score quality
varies by industry — high-competition verticals (insurance, financial
services) often have more keywords with QS < 6. This guides where to
invest QS-improvement work first.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    i.name AS industry,
    COUNT(*) AS keyword_count,
    ROUND(AVG(k.quality_score), 2) AS avg_qs,
    SUM(CASE WHEN k.quality_score <  5 THEN 1 ELSE 0 END) AS qs_below_5,
    SUM(CASE WHEN k.quality_score BETWEEN 5 AND 7 THEN 1 ELSE 0 END) AS qs_5_to_7,
    SUM(CASE WHEN k.quality_score >  7 THEN 1 ELSE 0 END) AS qs_above_7,
    ROUND(SUM(CASE WHEN k.quality_score < 5 THEN 1 ELSE 0 END) * 100.0
          / COUNT(*), 1) AS pct_below_5
FROM keyword  k
JOIN ad_group ag ON ag.id = k.ad_group_id
JOIN campaign c  ON c.id  = ag.campaign_id
JOIN advertiser a ON a.id = c.advertiser_id
JOIN industry  i  ON i.id = a.industry_id
WHERE k.status  = 'Enabled'
  AND ag.status = 'Enabled'
  AND c.status  = 'Enabled'
GROUP BY i.id, i.name
ORDER BY pct_below_5 DESC;
```

**Expected Result Description:**
10 rows — one per industry — sorted by share of low-QS keywords. Only
Enabled keywords in Enabled ad groups under Enabled campaigns are
counted (per the "active" convention). The generator biases QS by
industry competitiveness: Insurance / Financial Services / Real Estate
draw from a left-shifted distribution (avg QS ~6.1, ~35-37% below 6),
while low-competition niches like B2B SaaS / Education / Restaurants
draw from a right-shifted distribution (avg QS ~7.5, ~10% below 6).
Other industries sit in the middle (~6.9 avg, ~18% below 6).

---

### Query 9: Low-Quality-Score keywords in high-spend campaigns

**Business Context:**
A senior analyst is hunting for the worst-offending keywords: low-QS
keywords that sit inside campaigns spending real money. **Important
caveat:** `daily_stats` is campaign-grained, not keyword-grained, so
this query cannot compute *keyword*-level spend; it surfaces low-QS
keywords whose *host campaign* spent more than $5,000 in the last
30 days. The actionable read is "campaigns with this much money at
stake contain these low-QS keywords — fix the landing pages or
ad-relevance signals on them first."

**Category:** Cross-level Join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
SELECT
    k.keyword_text,
    mt.name                                              AS match_type,
    k.quality_score,
    k.expected_ctr,
    k.ad_relevance,
    k.landing_page_exp,
    ROUND(SUM(ds.cost), 2)                               AS host_campaign_spend_30d,
    ROUND(SUM(ds.conversions), 2)                        AS host_campaign_conv_30d
FROM keyword k
JOIN match_type mt ON mt.id = k.match_type_id
JOIN ad_group   ag ON ag.id = k.ad_group_id
JOIN campaign   c  ON c.id  = ag.campaign_id
JOIN daily_stats ds ON ds.campaign_id = c.id
WHERE k.status  = 'Enabled'
  AND ag.status = 'Enabled'
  AND c.status  = 'Enabled'
  AND k.quality_score < 6
  AND ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY k.id, k.keyword_text, mt.name, k.quality_score,
         k.expected_ctr, k.ad_relevance, k.landing_page_exp
HAVING SUM(ds.cost) > 5000
ORDER BY host_campaign_spend_30d DESC
LIMIT 30;
```

**Expected Result Description:**
Up to 30 low-QS keywords whose containing campaign has spent more than
$5,000 in the last 30 days. The column is called `host_campaign_spend_30d`
(not "keyword_spend_30d") because `daily_stats` is campaign-grained —
the dollars are the campaign-level spend that the keyword belongs to, not
keyword-level. Used as a triage list for quality-improvement work.

---

### Query 10: High-cost no-conversion search terms

**Business Context:**
A campaign operations specialist runs a weekly "negative keyword review":
search terms that drained budget without producing conversions. These
become candidates for negative-keyword exclusion lists, recovering spend
for the converting terms.

**Category:** LEFT JOIN + Aggregation
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    str.search_term,
    k.keyword_text                                       AS matched_keyword,
    str.match_type_used,
    SUM(str.impressions)                                 AS impressions,
    SUM(str.clicks)                                      AS clicks,
    ROUND(SUM(str.cost), 2)                              AS cost,
    str.added_excluded
FROM search_term_report str
LEFT JOIN keyword k ON k.id = str.keyword_id
WHERE str.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-14 days')
GROUP BY str.search_term, k.keyword_text, str.match_type_used, str.added_excluded
HAVING SUM(str.conversions) = 0
   AND SUM(str.cost) > 50
ORDER BY cost DESC
LIMIT 30;
```

**Expected Result Description:**
Up to 30 search terms that spent > $50 over 14 days with zero conversions.
`matched_keyword` may be NULL — that means the term was broad-match
overflow (no stored keyword matched it directly), which is itself a
useful signal: pure broad-match leaks tend to dominate this list.

---

### Query 11: Broad-match overflow share

**Business Context:**
A paid-search analyst wants to know how much of search-term impressions
are coming through broad-match overflow versus matching a stored keyword.
A high overflow share by ad group is a sign the match-type strategy is
too permissive.

**Category:** NULL handling + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

> **Note (portability):** the `HAVING overflow_pct > 20` clause references
> a `SELECT` alias, which works in SQLite but not in strict ANSI SQL.
> See the Notes section at the bottom for the portable rewrite.

```sql
SELECT
    c.campaign_name,
    ag.ad_group_name,
    COUNT(*)                                                    AS total_term_rows,
    SUM(CASE WHEN str.keyword_id IS NULL THEN 1 ELSE 0 END)     AS overflow_rows,
    ROUND(
        SUM(CASE WHEN str.keyword_id IS NULL THEN 1 ELSE 0 END) * 100.0
        / COUNT(*), 1
    )                                                           AS overflow_pct,
    ROUND(SUM(str.cost), 2)                                     AS cost_30d,
    ROUND(
        SUM(CASE WHEN str.keyword_id IS NULL THEN str.cost ELSE 0 END), 2
    )                                                           AS overflow_cost_30d
FROM search_term_report str
JOIN ad_group ag ON ag.id = str.ad_group_id
JOIN campaign c  ON c.id = str.campaign_id
WHERE str.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY c.id, ag.id, c.campaign_name, ag.ad_group_name
HAVING overflow_pct > 20
ORDER BY overflow_cost_30d DESC
LIMIT 20;
```

**Expected Result Description:**
Ad groups where more than 20% of search-term rows are broad-match
overflow. `overflow_cost_30d` shows the actual dollars going to
non-keyword-matched queries. The generator yields ~15% overflow on
average, so this list will skew toward ad groups with elevated overflow.

---

### Query 12: First-touch vs last-touch channel mix

**Business Context:**
The CMO wants to know whether the brand's last-touch credit obscures
upper-funnel channels that initiate the journey. The classic answer is
a side-by-side: for each channel, what share of conversions had it as
the first touch vs the last touch?

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
-- Single-CTE pattern that resolves both the first and the last touchpoint
-- of every conversion. Avoids the LEFT-JOIN-of-two-CTEs pattern that
-- would silently produce a Cartesian per channel.
WITH conversion_bounds AS (
    SELECT
        conversion_id,
        MIN(touchpoint_order) AS first_order,
        MAX(touchpoint_order) AS last_order
    FROM attribution_path
    GROUP BY conversion_id
),
labeled AS (
    SELECT
        ap.conversion_id,
        ap.channel_id,
        CASE
            WHEN ap.touchpoint_order = cb.first_order AND ap.touchpoint_order = cb.last_order
                 THEN 'single'
            WHEN ap.touchpoint_order = cb.first_order THEN 'first'
            WHEN ap.touchpoint_order = cb.last_order  THEN 'last'
        END AS position
    FROM attribution_path ap
    JOIN conversion_bounds cb ON cb.conversion_id = ap.conversion_id
    WHERE ap.touchpoint_order IN (cb.first_order, cb.last_order)
)
SELECT
    ch.name AS channel,
    SUM(CASE WHEN position IN ('first', 'single') THEN 1 ELSE 0 END) AS first_touches,
    SUM(CASE WHEN position IN ('last',  'single') THEN 1 ELSE 0 END) AS last_touches,
    ROUND(
        SUM(CASE WHEN position IN ('first', 'single') THEN 1 ELSE 0 END) * 100.0
        / (SELECT COUNT(DISTINCT conversion_id) FROM attribution_path), 1
    ) AS first_touch_pct,
    ROUND(
        SUM(CASE WHEN position IN ('last',  'single') THEN 1 ELSE 0 END) * 100.0
        / (SELECT COUNT(DISTINCT conversion_id) FROM attribution_path), 1
    ) AS last_touch_pct
FROM labeled
JOIN channel ch ON ch.id = labeled.channel_id
GROUP BY ch.id, ch.name
ORDER BY first_touches DESC;
```

**Expected Result Description:**
6 rows (one per channel). The percentages will sum close to 100% across
channels for each column. Display and Paid Social typically show larger
first-touch share than last-touch (upper-funnel role); Paid Search and
Direct typically show the inverse.

---

### Query 13: Conversion path length distribution

**Business Context:**
A marketing analyst wants the distribution of touchpoint counts: how many
conversions are "single-touch" vs "multi-touch", and what's the typical
path length? This guides whether multi-touch attribution is worth
operationalizing.

**Category:** Subquery + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    path_length,
    COUNT(*)                                                   AS conversion_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1)         AS pct_of_conversions
FROM (
    SELECT conversion_id, MAX(touchpoint_order) AS path_length
    FROM attribution_path
    GROUP BY conversion_id
) per_conversion
GROUP BY path_length
ORDER BY path_length;
```

**Expected Result Description:**
5 rows for path lengths 2 through 6 (the generator never emits path = 1).
The generator samples from a truncated-geometric distribution with
weights `[40, 30, 15, 10, 5]`, so 2-touch dominates (~40%) and 6-touch
is rare (~5%) — close to real-world attribution where most conversions
are short paths.

---

### Query 14: Channel value under each attribution model

**Business Context:**
An executive wants to see how channel valuation changes by attribution
model: paid search's last-click share is almost always inflated relative
to its data-driven share, and the executive wants to quantify that gap.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Executive

```sql
SELECT
    ch.name AS channel,
    ROUND(SUM(ap.last_click_credit  * c.conversion_value), 2) AS last_click_value,
    ROUND(SUM(ap.first_click_credit * c.conversion_value), 2) AS first_click_value,
    ROUND(SUM(ap.linear_credit      * c.conversion_value), 2) AS linear_value,
    ROUND(SUM(ap.time_decay_credit  * c.conversion_value), 2) AS time_decay_value,
    ROUND(SUM(ap.position_credit    * c.conversion_value), 2) AS position_value,
    ROUND(SUM(ap.data_driven_credit * c.conversion_value), 2) AS data_driven_value
FROM attribution_path ap
JOIN conversion c  ON c.id  = ap.conversion_id
JOIN channel    ch ON ch.id = ap.channel_id
GROUP BY ch.id, ch.name
ORDER BY data_driven_value DESC;
```

**Expected Result Description:**
6 rows (one per channel). The six value columns are dollar-weighted
credit sums. Because this dataset's channel mix is biased by touchpoint
position (Display / Paid Social skew first-touch, Paid Search / Direct
skew last-touch), last-click clearly over-credits Paid Search and Direct,
while first-click clearly over-credits Display and Paid Social — the
classic "lower-funnel bias" of last-click reporting is observable.

> **Note on `data_driven_value`.** In this dataset `data_driven_credit`
> is a normalized random per touchpoint, not the output of a real DDA
> model. The column is included so learners can write 6-model comparison
> queries; do not interpret the absolute `data_driven_value` numbers as
> "what a data-driven model would say."

---

### Query 15: Budget-constrained campaigns

**Business Context:**
A campaign manager wants to identify campaigns that are leaving
impression share on the table due to budget — the ones where increasing
budget would directly buy more impressions. This is the "easy money"
list for the weekly optimization meeting.

**Category:** CTE + Correlated Subquery
**Difficulty:** Advanced
**Business Role:** Manager

```sql
WITH effective_budget AS (
    SELECT
        ds.campaign_id,
        ds.report_date,
        ds.cost,
        ds.lost_is_budget,
        (
            SELECT cb.daily_budget
            FROM   campaign_budget cb
            WHERE  cb.campaign_id = ds.campaign_id
              AND  cb.effective_date <= ds.report_date
            ORDER BY cb.effective_date DESC
            LIMIT 1
        ) AS daily_budget
    FROM daily_stats ds
    WHERE ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-7 days')
),
per_campaign_day AS (
    SELECT campaign_id, report_date,
           SUM(cost)                AS day_cost,
           AVG(lost_is_budget)      AS day_lost_budget,
           MAX(daily_budget)        AS daily_budget
    FROM effective_budget
    WHERE daily_budget IS NOT NULL
    GROUP BY campaign_id, report_date
)
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(pc.daily_budget), 2)                                    AS daily_budget,
    ROUND(AVG(pc.day_cost), 2)                                        AS avg_daily_spend,
    ROUND(AVG(pc.day_lost_budget), 1)                                 AS avg_lost_is_budget,
    ROUND(AVG(pc.day_cost) / NULLIF(AVG(pc.daily_budget), 0) * 100, 1) AS pacing_pct
FROM per_campaign_day pc
JOIN campaign   c ON c.id = pc.campaign_id
JOIN advertiser a ON a.id = c.advertiser_id
WHERE c.status = 'Enabled'
GROUP BY c.id, c.campaign_name, a.company_name
HAVING avg_lost_is_budget > 15
ORDER BY avg_lost_is_budget DESC
LIMIT 20;
```

**Expected Result Description:**
Up to 20 Enabled campaigns where average `lost_is_budget` over the last
7 days exceeds 15. The generator biases `lost_is_budget` upward when
spend approaches the in-effect budget, so the list naturally surfaces
campaigns that are running into their daily cap.

---

### Query 16: Top page-position campaigns (Search only, impression-weighted)

**Business Context:**
A campaign manager wants to know which Search campaigns dominate the
search results page (high `search_top_is`) — these are healthy "premium
real estate" campaigns whose budget and bids are working. The opposite
list (low share) is the next slide.

**Category:** Aggregation + Join + Weighted Average
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
-- Impression share is a per-impression metric; SUM(IS × impressions) /
-- SUM(impressions) is the impression-weighted average, which is the
-- correct cross-day / cross-device aggregation. A plain AVG(IS) would
-- treat a low-volume desktop slice the same as a high-volume mobile day.
-- search_*_is is NULL on non-Search rows, so the campaign_type filter is
-- required.
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(
        SUM(ds.search_abs_top_is * ds.impressions) * 1.0
        / NULLIF(SUM(ds.impressions), 0), 1
    )                                                                  AS avg_abs_top_is,
    ROUND(
        SUM(ds.search_top_is * ds.impressions) * 1.0
        / NULLIF(SUM(ds.impressions), 0), 1
    )                                                                  AS avg_top_is,
    ROUND(
        SUM(ds.impression_share * ds.impressions) * 1.0
        / NULLIF(SUM(ds.impressions), 0), 1
    )                                                                  AS avg_impr_share,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2)  AS ctr_pct
FROM daily_stats ds
JOIN campaign   c ON c.id = ds.campaign_id
JOIN advertiser a ON a.id = c.advertiser_id
WHERE c.campaign_type = 'Search'
  AND ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
HAVING SUM(ds.impressions) > 10000
ORDER BY avg_abs_top_is DESC
LIMIT 20;
```

**Expected Result Description:**
20 Search campaigns with strong absolute-top impression share. The three
position metrics are impression-weighted (so a high-volume mobile day
matters more than a near-zero desktop day). By construction
`abs_top_is ≤ top_is ≤ impression_share`, so the three columns are
ordered.

---

### Query 17: Agency portfolio performance by tier

**Business Context:**
An agency executive wants to look at performance by agency tier — are
Platinum agencies delivering better ROAS than Standard ones? This is a
KPI question for the agency parent's quarterly review.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Executive

```sql
SELECT
    ag.tier_level,
    COUNT(DISTINCT ag.id)                                       AS agency_count,
    COUNT(DISTINCT ac.advertiser_id)                            AS advertiser_count,
    ROUND(SUM(ds.cost), 2)                                       AS total_spend,
    ROUND(SUM(ds.conversions), 2)                                AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2)      AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM agency ag
JOIN agency_client ac ON ac.agency_id     = ag.id
JOIN campaign      c  ON c.advertiser_id  = ac.advertiser_id
JOIN daily_stats   ds ON ds.campaign_id   = c.id
WHERE ac.is_active = 1
  AND c.status     = 'Enabled'
  AND ds.report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
GROUP BY ag.tier_level
ORDER BY total_spend DESC;

-- Note: this query attributes spend to the *current* agency on record
-- (where ac.is_active = 1). It does not bound the spend window by the
-- agency_client contract dates. In a real audit, a campaign that switched
-- agencies mid-window would have its earlier spend credited to the prior
-- agency; here it is credited to the current one.
```

**Expected Result Description:**
4 rows (Platinum / Gold / Silver / Standard). Platinum and Gold agencies
manage more Enterprise / Mid-Market advertisers (the generator biases the
agency → advertiser assignment by `tier_level × company_size`), so they
post the largest `total_spend`. CPA / ROAS still vary by industry mix
inside each tier; the tier ranking on `total_spend` is monotonic but the
ranking on ROAS is not — a useful teaching point that "the biggest
agency tier is not automatically the most efficient."

---

### Query 18: Time-to-conversion by first-touch channel

**Business Context:**
A marketing analyst wants to understand how long users take to convert
after their first touch by channel. Long lags are a sign the channel
plays an upper-funnel role; short lags a sign it plays a closer role.

**Category:** CTE + Join
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH first_touch AS (
    SELECT
        ap.conversion_id,
        ap.channel_id,
        ap.hours_before_conv,
        ap.days_before_conv
    FROM attribution_path ap
    JOIN (
        SELECT conversion_id, MIN(touchpoint_order) AS first_order
        FROM attribution_path
        GROUP BY conversion_id
    ) fo ON fo.conversion_id = ap.conversion_id AND ap.touchpoint_order = fo.first_order
)
SELECT
    ch.name                                AS first_touch_channel,
    COUNT(*)                               AS conversion_count,
    ROUND(AVG(ft.hours_before_conv), 1)    AS avg_hours_to_conv,
    ROUND(AVG(ft.days_before_conv), 2)     AS avg_days_to_conv,
    MAX(ft.days_before_conv)               AS max_days_to_conv
FROM first_touch ft
JOIN channel ch ON ch.id = ft.channel_id
GROUP BY ch.id, ch.name
ORDER BY avg_hours_to_conv DESC;
```

**Expected Result Description:**
6 rows. By construction `hours_before_conv` is bounded by the
conversion's tag's `lookback_window`, so `max_days_to_conv` is at most
90. Channels that more often serve as first touch will have higher
average hours-to-conversion (top of the list).

---

### Query 19: Week-over-week CPA diagnostic

**Business Context:**
The agency manager noticed last week's CPA looked higher than the
preceding week and wants the breakdown: was it driven by CPC inflation,
CTR softness, or conversion-rate collapse? This is the canonical "why
did CPA move?" diagnostic.

**Category:** CTE + CASE + Date Math
**Difficulty:** Advanced
**Business Role:** Manager

```sql
WITH base AS (
    SELECT
        CASE
            WHEN ds.report_date > DATE((SELECT reference_date FROM v_reference_date), '-7 days')
                THEN 'this_week'
            WHEN ds.report_date > DATE((SELECT reference_date FROM v_reference_date), '-14 days')
                THEN 'last_week'
        END AS period,
        ds.cost,
        ds.clicks,
        ds.impressions,
        ds.conversions
    FROM daily_stats ds
    WHERE ds.report_date > DATE((SELECT reference_date FROM v_reference_date), '-14 days')
),
agg AS (
    SELECT
        period,
        ROUND(SUM(cost), 2)                                       AS spend,
        ROUND(SUM(cost) / NULLIF(SUM(clicks), 0), 2)              AS avg_cpc,
        ROUND(SUM(clicks) * 100.0 / NULLIF(SUM(impressions), 0), 2) AS ctr_pct,
        ROUND(SUM(conversions) * 100.0 / NULLIF(SUM(clicks), 0), 2) AS conv_rate_pct,
        ROUND(SUM(cost) / NULLIF(SUM(conversions), 0), 2)         AS cpa
    FROM base
    WHERE period IS NOT NULL
    GROUP BY period
)
SELECT
    MAX(CASE WHEN period = 'this_week' THEN spend END)         AS this_week_spend,
    MAX(CASE WHEN period = 'last_week' THEN spend END)         AS last_week_spend,
    MAX(CASE WHEN period = 'this_week' THEN cpa END)           AS this_week_cpa,
    MAX(CASE WHEN period = 'last_week' THEN cpa END)           AS last_week_cpa,
    MAX(CASE WHEN period = 'this_week' THEN avg_cpc END)       AS this_week_cpc,
    MAX(CASE WHEN period = 'last_week' THEN avg_cpc END)       AS last_week_cpc,
    MAX(CASE WHEN period = 'this_week' THEN ctr_pct END)       AS this_week_ctr,
    MAX(CASE WHEN period = 'last_week' THEN ctr_pct END)       AS last_week_ctr,
    MAX(CASE WHEN period = 'this_week' THEN conv_rate_pct END) AS this_week_conv_rate,
    MAX(CASE WHEN period = 'last_week' THEN conv_rate_pct END) AS last_week_conv_rate
FROM agg;
```

**Expected Result Description:**
A single row with this-week and last-week values for spend, CPA, CPC,
CTR, and conversion rate. The decomposition lets the analyst attribute
CPA movement: e.g. if CPC rose 10% and conv-rate fell 5%, CPA will
mechanically rise ≈ 15%. If only CPA moved without CPC/CTR/conv-rate
moving, the cause is mix shift between higher- and lower-CPA campaigns
within the portfolio.

---

### Query 20: Keyword coverage in search-term report

**Business Context:**
A search-ops specialist wants to know what fraction of enabled keywords
actually had any search-term data in the last 30 days. Keywords with no
search-term rows are either freshly added, paused at the engine level,
or in low-volume verticals — all worth flagging.

**Category:** LEFT JOIN + Aggregation
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    i.name                                                      AS industry,
    COUNT(*)                                                    AS enabled_keywords,
    SUM(CASE WHEN str_counts.row_count > 0 THEN 1 ELSE 0 END)   AS keywords_with_terms,
    ROUND(
        SUM(CASE WHEN str_counts.row_count > 0 THEN 1 ELSE 0 END) * 100.0
        / COUNT(*), 1
    )                                                           AS coverage_pct
FROM keyword k
JOIN ad_group ag  ON ag.id = k.ad_group_id
JOIN campaign  c  ON c.id  = ag.campaign_id
JOIN advertiser a ON a.id  = c.advertiser_id
JOIN industry  i  ON i.id  = a.industry_id
LEFT JOIN (
    SELECT keyword_id, COUNT(*) AS row_count
    FROM search_term_report
    WHERE keyword_id IS NOT NULL
      AND report_date >= DATE((SELECT reference_date FROM v_reference_date), '-30 days')
    GROUP BY keyword_id
) str_counts ON str_counts.keyword_id = k.id
WHERE k.status  = 'Enabled'
  AND ag.status = 'Enabled'
  AND c.status  = 'Enabled'
GROUP BY i.id, i.name
ORDER BY coverage_pct;
```

**Expected Result Description:**
10 rows (one per industry). `coverage_pct` is the share of Enabled
keywords that had at least one matching `search_term_report` row (with
non-NULL `keyword_id`) in the last 30 days. The stratified sampler
emits ~5 days × 1–2 search-term rows per keyword, and ~15% of those
individual rows have NULL `keyword_id` (broad-match overflow). The
probability that **all** of a keyword's ~7 sampled rows happen to be
broad-match overflow is `0.15^7 ≈ 1.7e-6`, so `coverage_pct` should
sit in the high-99% range across industries. A materially lower
coverage_pct here would indicate a real gap in search-term tracking,
not the per-row broad-match overflow share.

---

## Query Category Summary

Each query is counted once, under its primary technique.

| Category | Count | Query Numbers |
|---|---:|---|
| Aggregation + simple Join     | 6 | 1, 2, 6, 7, 14, 17 |
| Window Function               | 1 | 3 |
| CTE / Correlated Subquery     | 6 | 4, 5, 12, 15, 18, 19 |
| Cross-level / Multi-table Join | 2 | 8, 9 |
| LEFT JOIN + Aggregation       | 2 | 10, 20 |
| NULL handling + Aggregation   | 1 | 11 |
| Subquery + Aggregation        | 1 | 13 |
| Weighted Aggregation          | 1 | 16 |
| Total                         | **20** | |

## Business Role Coverage

| Role | Count | Queries |
|---|---:|---|
| Executive  | 4 | 1, 2, 14, 17 |
| Manager    | 5 | 3, 4, 15, 16, 19 |
| Analyst    | 9 | 5, 6, 7, 8, 9, 11, 12, 13, 18 |
| Operations | 2 | 10, 20 |
| **Total**  | **20** | |

## Difficulty Distribution

| Difficulty | Count | Queries |
|---|---:|---|
| Basic        | 6 | 1, 2, 6, 7, 10, 20 |
| Intermediate | 9 | 3, 5, 8, 11, 13, 14, 16, 17, 18 |
| Advanced     | 5 | 4, 9, 12, 15, 19 |
| **Total**    | **20** | |

---

## Notes

- All queries are written for SQLite 3.x.
- All time-windowed queries reference `v_reference_date`. If you regenerate
  the dataset, the view automatically re-anchors to the new max date —
  queries do not need to be rewritten.
- Boolean columns (`is_active`, `is_automated`) can be compared with `= 1`
  or `= 0`. The loader normalizes both `0/1` and `true/false` TSV
  representations to SQLite integer storage.
- Queries that aggregate `search_*_is` columns (only Query 16 does) must
  filter `campaign_type = 'Search'` — the column is NULL on Display /
  Video / Performance Max / Shopping rows.
- `keyword` is a reserved word in PostgreSQL / Oracle / SQL Server. SQLite
  accepts it unquoted; if you port these queries to another dialect,
  quote it as `"keyword"` (or use `keyword AS k` and reference `k`).
- **`HAVING` cannot reference `SELECT` aliases in strict SQL.** Query 11
  has `HAVING overflow_pct > 20`, which works in SQLite because it
  evaluates `SELECT` aliases before `HAVING`. PostgreSQL and Oracle do
  not — when porting, repeat the expression
  (`HAVING SUM(CASE WHEN keyword_id IS NULL THEN 1 ELSE 0 END) * 100.0 /
  COUNT(*) > 20`) or wrap the inner aggregation in a CTE and apply the
  filter in the outer `WHERE`.
