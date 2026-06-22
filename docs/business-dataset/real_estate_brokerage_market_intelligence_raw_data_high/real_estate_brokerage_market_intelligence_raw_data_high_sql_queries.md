# Real Estate Brokerage — Market Intelligence Raw Data: SQL Queries Reference (R4)

## Overview

This document provides **20 business-oriented SQL queries** designed for the `real_estate_brokerage_market_intelligence_raw_data_high` dataset (R3 schema — 23 tables, ~328K rows). Each query addresses a real-world question that a Crestline Realty stakeholder — executive, manager, analyst, agent, or operations — would actually ask. All queries run against the SQLite database directly and double as **acceptance tests** for the dataset's analytical fidelity.

**R4 changes (doc-only):** Q3 expected explicitly notes the **trailing 12-month** window vs Q15's **cumulative all-time** window (clarifies why dollar magnitudes differ ~3-4×). Q3 and Q15 expected values now expressed as **tolerance bands** rather than single seed=42 datapoints, so generator tweaks don't immediately invalidate the description.
**R3 changes:** Q3 expected description updated for tenure-weighted Pareto; Q15 expected updated with monotonic progression; Q18/Q19 expected refined for clarity.
**R2 changes:** All date references now use `'2026-06-05'` literal instead of `date('now')`. Q9 strftime quarter-formatting fix. `NULLS LAST` removed.

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | Monthly Sold Volume by Market | Executive | Aggregation | Basic |
| 2 | Median Sale Price by ZIP × Property Type | Analyst | Window Function | Intermediate |
| 3 | Top 10 Agents by Gross Commission Income | Manager | Join + Aggregation | Basic |
| 4 | Days-on-Market Distribution by Market Temperature | Analyst | Aggregation | Basic |
| 5 | Stale Active Listings Requiring Attention | Operations | Filter + Date | Intermediate |
| 6 | Year-over-Year Sales Volume Change | Executive | Window Function | Intermediate |
| 7 | Agent Activity to Close-Rate Funnel | Manager | CTE + Join | Advanced |
| 8 | Buyer-Listing Match Candidates | Operations | Join + Filter | Intermediate |
| 9 | Sale-to-List Ratio Trend by Market | Analyst | Date Aggregation | Intermediate |
| 10 | Office Performance Scorecard | Manager | Multi-Join Aggregation | Intermediate |
| 11 | Listings with the Most Price Reductions | Analyst | Subquery | Intermediate |
| 12 | Mortgage Rate vs Sales Volume Correlation | Analyst | Cross-Domain Join | Advanced |
| 13 | Pipeline Velocity by Stage | Manager | Aggregation | Basic |
| 14 | Lost-Opportunity Reason Analysis | Manager | Aggregation + Filter | Basic |
| 15 | Agent Tenure vs Commission Earnings | Analyst | CTE + Date Math | Advanced |
| 16 | Duplicate Contact Detection | Operations | Self-Join + GROUP BY | Intermediate |
| 17 | Properties Closed Above Zillow ZHVI | Analyst | Cross-Domain Join | Advanced |
| 18 | Commission Payout Forecast (Next 30 Days) | Finance | Filter + Aggregation | Basic |
| 19 | Buyer-Demand Pressure on Active Listings | Operations | Join + Aggregation | Intermediate |
| 20 | Crestline Market Share Trend by Zip | Executive | Window Function | Advanced |

---

## Queries

### Query 1: Monthly Sold Volume by Market

**Business Context:**
Sarah Mitchell (VP of Operations) opens every weekly leadership meeting with the same chart: how many homes did Crestline-tracked MLS markets close in each of the last 12 months, broken down by market? The narrative of "2024 down 28% vs 2023" comes directly from this query, and it's the very first thing the new Market Pulse dashboard must display correctly. If this number is wrong, no other analytics matter.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
SELECT
    m.market_code,
    strftime('%Y-%m', s.CLOSE_DT) AS year_month,
    COUNT(*) AS sold_count,
    ROUND(SUM(s.SALE_PRICE) / 1e6, 1) AS gtv_millions
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN geo_city ci ON z.city_id = ci.city_id
JOIN geo_county co ON ci.county_id = co.county_id
JOIN geo_market m ON co.market_id = m.market_id
WHERE s.CLOSE_DT >= date('2025-07-01')
GROUP BY m.market_code, year_month
ORDER BY year_month, m.market_code;
```

**Expected Result Description:**
~36 rows (12 months × 3 markets). Bay Area has the highest GTV per row, PNW the lowest. Volume should show a slight uptick into 2025-26 vs the 2024 dip. Use this to power the executive header KPI.

---

### Query 2: Median Sale Price by ZIP × Property Type

**Business Context:**
"What's the median price for a 3-bedroom condo in 94102 this quarter?" — this is the single most-asked agent question. Emily Zhang's analyst team currently answers it via ad-hoc notebooks. The Market Pulse dashboard's drill-down view needs to compute this for every ZIP × property-type cell, and the NL Query layer must produce equivalent SQL when an agent types the natural-language version.

**Category:** Window Function
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH ranked AS (
    SELECT
        z.zip5,
        p.PROPERTY_TYPE,
        s.SALE_PRICE,
        ROW_NUMBER() OVER (PARTITION BY z.zip5, p.PROPERTY_TYPE ORDER BY s.SALE_PRICE) AS rn,
        COUNT(*) OVER (PARTITION BY z.zip5, p.PROPERTY_TYPE) AS cnt
    FROM mls_sold_transaction s
    JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE s.CLOSE_DT >= date('2026-01-01')
      AND s.CLOSE_DT <  date('2026-07-01')
)
SELECT zip5, PROPERTY_TYPE, SALE_PRICE AS median_price, cnt AS n_sold
FROM ranked
WHERE rn = (cnt + 1) / 2
ORDER BY zip5, PROPERTY_TYPE;
```

**Expected Result Description:**
~180 rows (60 zips × ~3 property types with sufficient data). Each cell shows the median sale price plus the count it's based on. Cells with `n_sold < 5` should be flagged in dashboards as low-confidence.

---

### Query 3: Top 10 Agents by Gross Commission Income (Trailing 12 Months)

**Business Context:**
Rachel Torres (Regional Manager, Bay Area) runs a quarterly President's Club ranking. The Agent Scorecard dashboard must surface the top earners over the trailing 12 months — Crestline pays a bonus to the top 10 across the company, and this list directly drives compensation. The query is also embedded in the automated weekly report sent to all managers.

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Manager

```sql
SELECT
    a.Id              AS agent_id,
    a.First_Name__c || ' ' || a.Last_Name__c AS agent_name,
    a.Tier__c,
    o.Name            AS office,
    COUNT(DISTINCT cs.Transaction_Id__c) AS deal_count,
    ROUND(SUM(cs.Agent_Take__c), 0)      AS gci_usd
FROM crm_commission_split cs
JOIN crm_agent a ON cs.Agent_Id__c = a.Id
JOIN crm_office o ON a.Office_Id__c = o.Id
WHERE cs.Payout_Date__c >= date('2026-06-05', '-12 months')
GROUP BY a.Id
ORDER BY gci_usd DESC
LIMIT 10;
```

**Expected Result Description:**
10 rows, all (or nearly all) SENIOR-tier with hire dates in 2018-2020 (R3: tenure-weighted Pareto). Approximate ranges: single top earner $1.4M-$2.2M; the rest $250K-$900K. The query relies on `crm_commission_split` (with `Agent_Id__c` set to each transaction's opportunity owner) joined to `crm_agent` and `crm_office`. Note: **this filters to trailing 12 months**; for cumulative all-time GCI per agent, see Query 15 (values there are ~3-4× higher because the window covers 3.4 years).

---

### Query 4: Days-on-Market Distribution by Market Temperature

**Business Context:**
The competitive-positioning AI agent (Module 4) needs a calibrated DOM baseline per market temperature to flag stale listings. This query gives John Doe the distribution that the AI agent's "stale listing" threshold (DOM > median × 1.5) is computed against. It's also a data-quality smoke test: HOT zips must have shorter DOM than COOL zips.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    z.temperature,
    COUNT(*)                       AS n_sold,
    ROUND(AVG(l.DOM), 1)           AS avg_dom,
    MIN(l.DOM)                     AS min_dom,
    MAX(l.DOM)                     AS max_dom
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
WHERE l.STATUS_CD = 'SLD'
GROUP BY z.temperature
ORDER BY avg_dom;
```

**Expected Result Description:**
3 rows. HOT zips show avg DOM ~13 days, STABLE ~41, COOL ~87. If the order is wrong, the data generator has drifted.

---

### Query 5: Stale Active Listings Requiring Attention

**Business Context:**
Rachel Torres asks every morning: "Which of my agents' active listings have been on the market too long?" The Market Pulse dashboard's "Stale Listings" widget displays this list, sorted by how badly each listing is overdue vs. its zip's median DOM. Agents whose listings appear here are nudged via Slack to consider a price reduction or re-marketing.

**Category:** Filter + Date Arithmetic
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
WITH zip_median_dom AS (
    SELECT
        z.zip_id,
        ROUND(AVG(l.DOM), 0) AS median_dom_proxy
    FROM mls_listing l
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE l.STATUS_CD = 'SLD'
    GROUP BY z.zip_id
)
SELECT
    l.MLS_NUMBER,
    p.STREET_NUM || ' ' || p.STREET_NAME AS address,
    p.CITY,
    z.zip5,
    l.LIST_PRICE,
    CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) AS days_active,
    zmd.median_dom_proxy
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN zip_median_dom zmd ON z.zip_id = zmd.zip_id
WHERE l.STATUS_CD = 'ACT'
  AND CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) > zmd.median_dom_proxy * 1.5
ORDER BY days_active DESC
LIMIT 25;
```

**Expected Result Description:**
~10-30 stale listings concentrated in COOL zips. Agents whose names appear here repeatedly are flagged for coaching.

---

### Query 6: Year-over-Year Sales Volume Change

**Business Context:**
The Board's quarterly investor deck always opens with this chart: how is each market trending YoY? This query computes the chart's underlying numbers. The Crestline narrative — 2024 down 22-28% then recovering — needs to be reproducible from this exact query so leadership and investors see the same numbers.

**Category:** Window Function
**Difficulty:** Intermediate
**Business Role:** Executive

```sql
WITH yearly AS (
    SELECT
        m.market_code,
        CAST(strftime('%Y', s.CLOSE_DT) AS INTEGER) AS year,
        COUNT(*) AS sold_count,
        ROUND(SUM(s.SALE_PRICE) / 1e6, 1) AS gtv_millions
    FROM mls_sold_transaction s
    JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    JOIN geo_city ci ON z.city_id = ci.city_id
    JOIN geo_county co ON ci.county_id = co.county_id
    JOIN geo_market m ON co.market_id = m.market_id
    GROUP BY m.market_code, year
)
SELECT
    market_code,
    year,
    sold_count,
    LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year) AS prior_year,
    ROUND(100.0 * (sold_count - LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year))
          / LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year), 1) AS yoy_pct
FROM yearly
ORDER BY market_code, year;
```

**Expected Result Description:**
12 rows (3 markets × 4 years). 2024 should show -22% to -28% across all markets. 2025 should show a partial recovery.

---

### Query 7: Agent Activity to Close-Rate Funnel

**Business Context:**
Marcus Rivera (Tech Lead) suspects that some senior agents close more deals not because they're better closers but because they make 5x more outbound calls. This query computes a per-agent funnel: activities → opportunities → closed wons, allowing managers to see whether an agent's productivity problem is at the top of the funnel (activity volume) or the bottom (conversion rate). Used in 1:1s.

**Category:** CTE + Multi-Join
**Difficulty:** Advanced
**Business Role:** Manager

```sql
WITH activity_stats AS (
    SELECT Agent_Id__c, COUNT(*) AS n_activities
    FROM crm_agent_activity
    WHERE Activity_Date__c >= date('2026-06-05', '-12 months')
    GROUP BY Agent_Id__c
),
opp_stats AS (
    SELECT Owner_Agent_Id__c AS agent_id,
           COUNT(*) AS n_opps,
           SUM(CASE WHEN StageName = 'Closed Won' THEN 1 ELSE 0 END) AS n_won
    FROM crm_opportunity
    WHERE CreatedDate >= date('2026-06-05', '-12 months')
    GROUP BY Owner_Agent_Id__c
)
SELECT
    a.First_Name__c || ' ' || a.Last_Name__c AS agent_name,
    a.Tier__c,
    COALESCE(act.n_activities, 0) AS activities_12m,
    COALESCE(o.n_opps, 0)         AS opportunities_12m,
    COALESCE(o.n_won, 0)          AS closed_won_12m,
    CASE WHEN o.n_opps > 0
         THEN ROUND(100.0 * o.n_won / o.n_opps, 1)
         ELSE NULL END AS close_rate_pct
FROM crm_agent a
LEFT JOIN activity_stats act ON a.Id = act.Agent_Id__c
LEFT JOIN opp_stats o ON a.Id = o.agent_id
WHERE a.IsActive__c = 1
ORDER BY closed_won_12m IS NULL, closed_won_12m DESC
LIMIT 20;
```

**Expected Result Description:**
20 active agents with their full funnel. Top performers should show both high activity volume AND high close rates; mid-tier agents typically have decent volume but lower close rate.

---

### Query 8: Buyer-Listing Match Candidates

**Business Context:**
The Property-Customer Matching feature (Module 3 REQ-12) needs a fast SQL-only baseline before the embedding-based recommender is built. For each active buyer with stated preferences, find listings that fit: price range, bed count, and preferred ZIP. This query also becomes the test fixture for the Streamlit recommender — its results are the "obviously correct" matches the embedding model must reproduce.

**Category:** Join + Filter
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    c.Id              AS contact_id,
    c.FirstName || ' ' || c.LastName AS buyer_name,
    c.Preferred_Min_Price__c,
    c.Preferred_Max_Price__c,
    c.Preferred_Bed_Count__c,
    c.Preferred_Zip__c,
    l.MLS_NUMBER,
    l.LIST_PRICE,
    p.BED_COUNT,
    p.ZIP
FROM crm_contact c
JOIN mls_property p
  ON p.ZIP = c.Preferred_Zip__c
 AND p.BED_COUNT = c.Preferred_Bed_Count__c
JOIN mls_listing l
  ON l.PROPERTY_ID = p.PROPERTY_ID
 AND l.STATUS_CD = 'ACT'
 AND l.LIST_PRICE BETWEEN c.Preferred_Min_Price__c AND c.Preferred_Max_Price__c
WHERE c.Contact_Type__c IN ('Buyer', 'Both')
  AND c.Preferred_Min_Price__c IS NOT NULL
ORDER BY c.Id, l.LIST_PRICE
LIMIT 50;
```

**Expected Result Description:**
A list of buyer-listing pairs where every criterion matches. Most buyers will get 0-3 matches; a few will get many. The recommender will use these as a "must include" set.

---

### Query 9: Sale-to-List Ratio Trend by Market (Quarterly)

**Business Context:**
SLR is the single best leading indicator of market heating/cooling. When SLR climbs above 1.0, bidding wars are happening; when it drops below 0.97, sellers are conceding. The competitive-positioning AI agent uses this trend per market as one of its key inputs. The query also feeds the "Market Temperature" gauge on the Market Pulse dashboard.

**Category:** Date Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    m.market_code,
    strftime('%Y', s.CLOSE_DT) || '-Q' || ((CAST(strftime('%m', s.CLOSE_DT) AS INTEGER) + 2) / 3) AS quarter,
    COUNT(*) AS n_sold,
    ROUND(AVG(s.LIST_TO_SALE_RATIO), 4) AS avg_slr
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN geo_city ci ON z.city_id = ci.city_id
JOIN geo_county co ON ci.county_id = co.county_id
JOIN geo_market m ON co.market_id = m.market_id
GROUP BY m.market_code, quarter
ORDER BY m.market_code, quarter;
```

**Expected Result Description:**
~42 rows (3 markets × 14 quarters). Bay Area should consistently show the highest SLR (most competitive). All markets should hover near 1.00 with small (~3-4 cent) variation by quarter.

---

### Query 10: Office Performance Scorecard

**Business Context:**
Every month-end, Sarah Mitchell asks for an office-by-office scorecard: agent count, deal count, GCI, and average deal size per office. This drives expansion decisions (do we open another office in Bellevue?) and head-count planning. Currently produced manually by Emily; this query is the source of truth that replaces her Excel.

**Category:** Multi-Join Aggregation
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    o.Name AS office,
    COUNT(DISTINCT a.Id) AS agent_count,
    COUNT(DISTINCT cs.Transaction_Id__c) AS deal_count,
    ROUND(SUM(cs.Agent_Take__c + cs.Company_Take__c) / 1e6, 2) AS gross_commission_millions,
    ROUND(AVG(t.Sale_Price__c) / 1000, 0) AS avg_sale_price_k
FROM crm_office o
LEFT JOIN crm_agent a ON a.Office_Id__c = o.Id AND a.IsActive__c = 1
LEFT JOIN crm_commission_split cs ON cs.Agent_Id__c = a.Id
    AND cs.Payout_Date__c >= date('2026-06-05', '-12 months')
LEFT JOIN crm_transaction t ON cs.Transaction_Id__c = t.Id
GROUP BY o.Id
ORDER BY gross_commission_millions IS NULL, gross_commission_millions DESC;
```

**Expected Result Description:**
8 rows (one per office). Bay Area offices typically lead in commission due to higher price points. The query exposes which offices are punching above their weight relative to agent count.

---

### Query 11: Listings with the Most Price Reductions

**Business Context:**
Listings with 3+ price reductions are a strong signal of mispricing at original list. Emily wants to know which Crestline-listed properties are repeat offenders, so she can review the underlying pricing methodology. This also feeds the AI agent's overpriced-listing detector (Module 4 REQ-13).

**Category:** Subquery
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    l.MLS_NUMBER,
    l.LIST_PRICE AS original_price,
    (SELECT COUNT(*) FROM mls_listing_event_history h
     WHERE h.LISTING_ID = l.LISTING_ID AND h.EVENT_TYPE = 'PRICE_CHANGE') AS n_reductions,
    l.STATUS_CD,
    l.DOM
FROM mls_listing l
WHERE (SELECT COUNT(*) FROM mls_listing_event_history h
       WHERE h.LISTING_ID = l.LISTING_ID AND h.EVENT_TYPE = 'PRICE_CHANGE') >= 3
ORDER BY n_reductions DESC, l.DOM DESC
LIMIT 20;
```

**Expected Result Description:**
~20 listings with 3 price reductions (the max in the generator). Most should also have high DOM, confirming the correlation between repeated reductions and slow sales.

---

### Query 12: Mortgage Rate vs Sales Volume Correlation

**Business Context:**
The CEO claim that "high rates killed transactions in 2024" needs evidence. This query joins Freddie Mac mortgage data with sold volume by month, letting analysts visually inspect the inverse relationship. It also serves as a cross-domain integrity check that the macro narrative built into the data generator is actually reflected in the data.

**Category:** Cross-Domain Join + CTE
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH monthly_sold AS (
    SELECT
        strftime('%Y-%m', CLOSE_DT) AS year_month,
        COUNT(*) AS sold_count
    FROM mls_sold_transaction
    GROUP BY year_month
),
monthly_rate AS (
    SELECT
        strftime('%Y-%m', Week_End_Date) AS year_month,
        AVG(Rate_30Y_Fixed) AS avg_rate
    FROM ext_freddie_mac_mortgage_rate
    GROUP BY year_month
)
SELECT
    s.year_month,
    s.sold_count,
    ROUND(r.avg_rate, 3) AS avg_30y_rate
FROM monthly_sold s
JOIN monthly_rate r ON s.year_month = r.year_month
ORDER BY s.year_month;
```

**Expected Result Description:**
~42 monthly rows. Visualize as dual-axis line chart: rates rising into late 2023, sold count dipping in 2024.

---

### Query 13: Pipeline Velocity by Stage

**Business Context:**
Rachel Torres wants to know where opportunities get stuck. Counting how many opps are in each pipeline stage right now reveals bottlenecks — e.g. too many "Under Contract" but few closing means deals are getting blown up by inspection issues, prompting manager intervention. Displayed as a funnel chart on the Agent Scorecard.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Manager

```sql
SELECT
    StageName,
    COUNT(*)                  AS opp_count,
    ROUND(AVG(Amount) / 1000, 0) AS avg_amount_k,
    ROUND(SUM(Amount) / 1e6, 1)  AS total_pipeline_millions
FROM crm_opportunity
WHERE CreatedDate >= date('2026-06-05', '-6 months')
GROUP BY StageName
ORDER BY
    CASE StageName
        WHEN 'Lead' THEN 1 WHEN 'Qualified' THEN 2 WHEN 'Showing' THEN 3
        WHEN 'Offer' THEN 4 WHEN 'Under Contract' THEN 5
        WHEN 'Closed Won' THEN 6 WHEN 'Closed Lost' THEN 7
    END;
```

**Expected Result Description:**
7 rows in pipeline order. Funnel narrows as expected from Lead → Closed Won.

---

### Query 14: Lost-Opportunity Reason Analysis

**Business Context:**
Why are we losing deals? Sarah wants the top reasons for lost opportunities so the company can systematically address each one (e.g. if "Lost to competitor" dominates, that's a market-positioning problem; if "Financing fell through" dominates, that's a partner-bank problem).

**Category:** Aggregation + Filter
**Difficulty:** Basic
**Business Role:** Manager

```sql
SELECT
    Lost_Reason__c,
    COUNT(*) AS lost_count,
    ROUND(AVG(Amount) / 1000, 0) AS avg_lost_amount_k
FROM crm_opportunity
WHERE StageName = 'Closed Lost'
  AND Lost_Reason__c IS NOT NULL
GROUP BY Lost_Reason__c
ORDER BY lost_count DESC;
```

**Expected Result Description:**
~6 rows showing reasons sorted by frequency. Useful for root-cause action planning.

---

### Query 15: Agent Tenure vs Commission Earnings

**Business Context:**
HR wants to validate the assumption that "more tenured agents earn more" before approving the new tier-based commission structure. This query bins active agents by years of tenure and computes their average GCI, showing the relationship empirically. Drives compensation policy.

**Category:** CTE + Date Math
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH agent_gci AS (
    SELECT
        a.Id,
        CAST((julianday('2026-06-05') - julianday(a.Hire_Date__c)) / 365.25 AS INTEGER) AS tenure_years,
        a.Tier__c,
        COALESCE(SUM(cs.Agent_Take__c), 0) AS gci
    FROM crm_agent a
    LEFT JOIN crm_commission_split cs ON cs.Agent_Id__c = a.Id
    WHERE a.IsActive__c = 1
    GROUP BY a.Id
)
SELECT
    CASE
        WHEN tenure_years < 2 THEN '0-1 yr'
        WHEN tenure_years < 4 THEN '2-3 yr'
        WHEN tenure_years < 6 THEN '4-5 yr'
        ELSE '6+ yr'
    END AS tenure_bucket,
    COUNT(*) AS agent_count,
    ROUND(AVG(gci), 0) AS avg_gci,
    ROUND(MAX(gci), 0) AS max_gci
FROM agent_gci
GROUP BY tenure_bucket
ORDER BY MIN(tenure_years);
```

**Expected Result Description:**
4 tenure buckets — this is **cumulative all-time GCI per agent** (not 12-month like Query 3), so absolute dollar figures are ~3-4× larger than what Q3 reports. Approximate bands with seed=42 generation:

| Bucket | Avg GCI | Max GCI |
|---|---|---|
| 0-1 yr | ~$150-200K | ~$300-450K |
| 2-3 yr | ~$220-280K | ~$350-450K |
| 4-5 yr | ~$250-330K | ~$500-650K |
| 6+ yr | **~$550-700K** | **~$3M-$4M** |

Pattern: monotonically rising means + dramatic separation in `max GCI` (6+ yr max is ~8-10× the 0-1 yr max). This is driven by two compounding effects — (a) tenure-weighted opportunity Pareto gives senior agents more deals; (b) tier-stepped `Commission_Split_Pct__c` gives them a bigger cut of each deal. Combined, they empirically validate the tier compensation structure.

---

### Query 16: Duplicate Contact Detection

**Business Context:**
Crestline's CRM has accumulated dupes over years — the same buyer captured by two different agents at different open houses. The dbt staging layer must deduplicate before the Customer Intelligence Mart is built. This query identifies probable dupes (same email + different Id) so they can be merged.

**Category:** Self-Join / GROUP BY
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    Email,
    COUNT(*) AS occurrences,
    GROUP_CONCAT(Id, '; ') AS contact_ids,
    GROUP_CONCAT(FirstName || ' ' || LastName, ' | ') AS name_variants
FROM crm_contact
WHERE Email IS NOT NULL
GROUP BY Email
HAVING COUNT(*) > 1
ORDER BY occurrences DESC, Email
LIMIT 25;
```

**Expected Result Description:**
~100-150 emails appear in multiple contact records. The `name_variants` column shows slightly-different spellings — exactly what the deduplication logic must handle.

---

### Query 17: Properties Closed Above Zillow ZHVI

**Business Context:**
The competitive-positioning AI uses Zillow ZHVI as a market-level fair-value baseline. This query identifies properties that closed materially above the prevailing ZHVI for their zip in the close month — these are "above market" sales that may indicate either a hot micro-market or special property features. The AI agent uses this list as positive training examples of pricing power.

**Category:** Cross-Domain Join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
SELECT
    z.zip5,
    s.CLOSE_DT,
    s.SALE_PRICE,
    zh.ZHVI                                  AS zillow_zhvi,
    ROUND(100.0 * (s.SALE_PRICE - zh.ZHVI) / zh.ZHVI, 1) AS pct_above_zhvi
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN ext_zillow_home_value_index zh
  ON zh.zip_id = z.zip_id
 AND zh.Date = date(s.CLOSE_DT, 'start of month')
WHERE s.SALE_PRICE > zh.ZHVI * 1.15
ORDER BY pct_above_zhvi DESC
LIMIT 25;
```

**Expected Result Description:**
~25 outlier sales 15%+ above ZHVI. Disproportionately from HOT zips (94301, 90210, etc.).

---

### Query 18: Commission Payout Forecast (Next 30 Days)

**Business Context:**
Finance needs to project cash outflows: how much commission is scheduled to be paid out in the next 30 days, and to whom? Treasury uses this to plan working capital. Run weekly by the controller, joined with `crm_agent` to build the payroll preview.

**Category:** Filter + Aggregation
**Difficulty:** Basic
**Business Role:** Finance

```sql
SELECT
    cs.Payout_Date__c,
    COUNT(*) AS payout_count,
    ROUND(SUM(cs.Agent_Take__c), 0) AS total_to_agents,
    ROUND(SUM(cs.Company_Take__c), 0) AS total_to_company
FROM crm_commission_split cs
WHERE cs.Payout_Date__c BETWEEN date('2026-06-05') AND date('2026-06-05', '+30 days')
GROUP BY cs.Payout_Date__c
ORDER BY cs.Payout_Date__c;
```

**Expected Result Description:**
Daily payout schedule for the next 30 days. Used by the finance team to confirm bank-account funding levels. Note: the dataset's effective date is 2026-06-05, so this 30-day forward window will show only payouts from deals that closed in late May / early June — usually a sparse window of 10-20 rows. Periods with more closings (e.g. a forecast run in early September) would naturally show denser payout schedules.

---

### Query 19: Buyer-Demand Pressure on Active Listings

**Business Context:**
Module 4 step 6-8 (Opportunity Identification, REQ-15) needs a per-listing **buyer demand pressure score** so the AI agent can flag "high-demand stale-priced listings" (lots of showings but no offers — suggests price is just barely too high) vs "weak-demand listings" (few showings — needs marketing intervention). This query computes the per-active-listing demand snapshot using the new `mls_listing_showing` table, joined with `ext_zillow_market_temperature` for context.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    l.MLS_NUMBER,
    p.STREET_NUM || ' ' || p.STREET_NAME AS address,
    z.zip5,
    z.temperature                    AS zip_temperature,
    l.LIST_PRICE,
    CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) AS days_on_market,
    COUNT(s.SHOWING_ID)              AS total_showings,
    SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) AS offers_received,
    CASE
        WHEN COUNT(s.SHOWING_ID) >= 5 AND SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) = 0
            THEN 'HIGH_INTEREST_NO_OFFER (price slightly high?)'
        WHEN COUNT(s.SHOWING_ID) < 2
            THEN 'LOW_DEMAND (needs marketing intervention)'
        WHEN SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) > 0
            THEN 'OFFERS_RECEIVED'
        ELSE 'NORMAL_FUNNEL'
    END AS demand_signal
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
LEFT JOIN mls_listing_showing s ON s.LISTING_ID = l.LISTING_ID
WHERE l.STATUS_CD = 'ACT'
GROUP BY l.LISTING_ID
HAVING days_on_market > 7
ORDER BY days_on_market DESC, total_showings DESC
LIMIT 30;
```

**Expected Result Description:**
Up to 30 rows (LIMIT-capped) — active listings sorted by days-on-market descending with their per-listing demand snapshot. The `demand_signal` column directly feeds the AI agent's recommendation engine: `HIGH_INTEREST_NO_OFFER` listings are price-cut candidates; `LOW_DEMAND` listings need marketing changes. Remove the LIMIT to see the full universe (typically 400-800 active listings).

---

### Query 20: Crestline Market Share Trend by Zip (YoY)

**Business Context:**
The CEO's board narrative ("we are gaining share in HOT submarkets") is currently anecdotal — nobody has computed Crestline's actual share of MLS-listed inventory by zip across years. This query produces the cohort: for each (zip × year), what fraction of all listings were Crestline-branded, and how did that share change YoY? Drives strategic decisions about office expansion and agent recruiting.

**Category:** Window Function
**Difficulty:** Advanced
**Business Role:** Executive

```sql
WITH zip_year AS (
    SELECT
        z.zip5,
        z.temperature,
        CAST(strftime('%Y', l.LIST_DT) AS INTEGER) AS year,
        COUNT(*) AS total_listings,
        SUM(CASE WHEN l.IS_CRESTLINE_LISTING = 1 THEN 1 ELSE 0 END) AS crestline_listings
    FROM mls_listing l
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE l.LIST_DT >= '2023-01-01'
    GROUP BY z.zip5, z.temperature, year
)
SELECT
    zip5,
    temperature,
    year,
    total_listings,
    crestline_listings,
    ROUND(100.0 * crestline_listings / total_listings, 1) AS crestline_share_pct,
    ROUND(100.0 * crestline_listings / total_listings, 1)
      - LAG(ROUND(100.0 * crestline_listings / total_listings, 1))
          OVER (PARTITION BY zip5 ORDER BY year) AS share_change_pts
FROM zip_year
ORDER BY zip5, year;
```

**Expected Result Description:**
~240 rows (60 zips × 4 years). The `share_change_pts` column shows year-over-year change in Crestline's listing share. Look for HOT zips where Crestline is consistently gaining share (positive trend) vs COOL zips where competitors are taking ground.

---

## Query Categories Summary

| Category | Count | Query Numbers |
|----------|-------|---------------|
| Aggregation | 7 | 1, 3, 4, 13, 14, 18, 19 |
| Join Operations | 3 | 8, 10, 19 |
| Window Functions | 3 | 2, 6, 20 |
| Date/Time Analysis | 3 | 5, 9, 12 |
| Subqueries/CTEs | 4 | 7, 11, 15, 17 |
| Pattern/Text Matching | 1 | 16 |

(Note: queries may appear in multiple categories — e.g. Q19 is both Join and Aggregation. Counts above sum to >20.)

## Business Role Coverage

| Role | Count | Query Numbers |
|------|-------|---------------|
| Executive/C-Level | 3 | 1, 6, 20 |
| Manager | 5 | 3, 7, 10, 13, 14 |
| Analyst | 7 | 2, 4, 9, 11, 12, 15, 17 |
| Operations | 4 | 5, 8, 16, 19 |
| Finance | 1 | 18 |

## Difficulty Distribution

| Difficulty | Count | Query Numbers |
|------------|-------|---------------|
| Basic | 6 | 1, 3, 4, 13, 14, 18 |
| Intermediate | 9 | 2, 5, 6, 8, 9, 10, 11, 16, 19 |
| Advanced | 5 | 7, 12, 15, 17, 20 |

---

## Notes

- All queries are written for **SQLite 3.x syntax** and tested against the generated `.sqlite` file. Most run unchanged on PostgreSQL / Redshift; the `date('2026-06-05', '-12 months')` pattern translates to `current_date - interval '12 months'`.
- Query numbers in TSV file names indicate **table load order** (topological sort) — they are NOT the same as query numbers here.
- The dataset's effective `CURRENT_DATE = 2026-06-05`. All time-window queries reference this date explicitly so results remain reproducible.
- All `JOIN` paths preserve referential integrity. If a query returns 0 rows when you expect data, check the date filter — most of the dataset's activity is in 2023-2026, not "now".
