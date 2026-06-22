# Search Ads 360 Intelligent Analytics Agent - SQL Query Reference

This document provides reference query examples for a Text-to-SQL Agent, covering common business scenarios.

---

## 1. Basic Queries

### 1.1 List all advertisers

```sql
-- Natural language: "List basic information for all advertisers"
SELECT
    a.advertiser_code,
    a.company_name,
    i.name AS industry,
    a.company_size,
    a.monthly_spend_tier,
    a.primary_goal,
    a.account_status
FROM advertiser a
JOIN industry i ON a.industry_id = i.id
ORDER BY a.id;
```

### 1.2 List the clients managed by an agency

```sql
-- Natural language: "Which clients are managed by Gold-tier agencies?"
SELECT
    ag.agency_name,
    ag.tier_level,
    a.company_name AS client_name,
    i.name AS industry,
    ac.fee_percentage,
    ac.contract_start
FROM agency ag
JOIN agency_client ac ON ag.id = ac.agency_id
JOIN advertiser a ON ac.advertiser_id = a.id
JOIN industry i ON a.industry_id = i.id
WHERE ag.tier_level = 'Gold'
    AND ac.is_active = 1
ORDER BY ag.agency_name, a.company_name;
```

### 1.3 Campaign hierarchy

```sql
-- Natural language: "Show campaigns along with their ad group counts"
SELECT
    c.campaign_code,
    c.campaign_name,
    c.campaign_type,
    c.status,
    COUNT(ag.id) AS ad_group_count
FROM campaign c
LEFT JOIN ad_group ag ON c.id = ag.campaign_id
GROUP BY c.id, c.campaign_code, c.campaign_name, c.campaign_type, c.status
ORDER BY ad_group_count DESC
LIMIT 20;
```

---

## 2. Performance Analysis Queries

### 2.1 Campaign performance summary

```sql
-- Natural language: "Which 5 campaigns spent the most last week?"
SELECT
    c.campaign_name,
    a.company_name AS advertiser,
    SUM(ds.impressions) AS total_impressions,
    SUM(ds.clicks) AS total_clicks,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY total_cost DESC
LIMIT 5;
```

### 2.2 Performance breakdown by device type

```sql
-- Natural language: "How large is the cost-per-conversion gap between mobile and desktop?"
SELECT
    d.name AS device,
    SUM(ds.impressions) AS impressions,
    SUM(ds.clicks) AS clicks,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM daily_stats ds
JOIN device d ON ds.device_id = d.id
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY d.id, d.name
ORDER BY cost DESC;
```

### 2.3 Ad performance by industry

```sql
-- Natural language: "What is the average CPA per industry?"
SELECT
    i.name AS industry,
    COUNT(DISTINCT a.id) AS advertiser_count,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS avg_cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS avg_roas
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
JOIN industry i ON a.industry_id = i.id
WHERE ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY i.id, i.name
ORDER BY total_cost DESC;
```

### 2.4 Performance trend analysis

```sql
-- Natural language: "Daily spend and conversion trend over the past two weeks"
SELECT
    ds.report_date,
    SUM(ds.impressions) AS impressions,
    SUM(ds.clicks) AS clicks,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY ds.report_date
ORDER BY ds.report_date;
```

---

## 3. Bid Strategy Analysis

### 3.1 Performance comparison across bid strategies

```sql
-- Natural language: "How do different bid strategies compare on conversion performance?"
SELECT
    bst.name AS strategy_type,
    bst.is_automated,
    COUNT(DISTINCT c.id) AS campaign_count,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS avg_cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS avg_roas
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
JOIN bid_strategy_type bst ON bs.strategy_type_id = bst.id
WHERE ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY bst.id, bst.name, bst.is_automated
ORDER BY total_cost DESC;
```

### 3.2 Target CPA attainment analysis

```sql
-- Natural language: "Which campaigns have a CPA above their target?"
WITH campaign_performance AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        bs.target_cpa,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversions), 2) AS total_conversions,
        ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS actual_cpa
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE bs.target_cpa IS NOT NULL
        AND ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, bs.target_cpa
)
SELECT
    company_name,
    campaign_name,
    target_cpa,
    actual_cpa,
    ROUND((actual_cpa - target_cpa) / target_cpa * 100, 1) AS over_target_pct,
    total_cost,
    total_conversions
FROM campaign_performance
WHERE actual_cpa > target_cpa
ORDER BY over_target_pct DESC
LIMIT 20;
```

### 3.3 Target ROAS attainment analysis

```sql
-- Natural language: "Which campaigns have a ROAS below their target?"
WITH campaign_roas AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        bs.target_roas,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversion_value), 2) AS total_value,
        ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS actual_roas
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE bs.target_roas IS NOT NULL
        AND ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, bs.target_roas
)
SELECT
    company_name,
    campaign_name,
    target_roas,
    actual_roas,
    ROUND((target_roas - actual_roas) / target_roas * 100, 1) AS below_target_pct,
    total_cost,
    total_value
FROM campaign_roas
WHERE actual_roas < target_roas
ORDER BY below_target_pct DESC
LIMIT 20;
```

---

## 4. Impression Share Analysis

### 4.1 Impression share lost to budget

```sql
-- Natural language: "Which campaigns lost more than 20% of impression share due to budget constraints?"
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(ds.impression_share), 1) AS avg_impr_share,
    ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_budget,
    ROUND(AVG(ds.lost_is_rank), 1) AS avg_lost_rank,
    ROUND(SUM(ds.cost), 2) AS total_cost
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
HAVING AVG(ds.lost_is_budget) > 20
ORDER BY avg_lost_budget DESC
LIMIT 20;
```

### 4.2 Top-of-page impression share analysis

```sql
-- Natural language: "Campaigns with the highest top-of-page impression share"
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(ds.search_abs_top_is), 1) AS avg_abs_top_is,
    ROUND(AVG(ds.search_top_is), 1) AS avg_top_is,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY avg_abs_top_is DESC
LIMIT 20;
```

---

## 5. Keyword Analysis

### 5.1 Quality score distribution

```sql
-- Natural language: "How many keywords have a quality score below 6?"
SELECT
    k.quality_score,
    COUNT(*) AS keyword_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM keyword WHERE status = 'Enabled'), 2) AS percentage
FROM keyword k
WHERE k.status = 'Enabled'
GROUP BY k.quality_score
ORDER BY k.quality_score;
```

### 5.2 High-spend, low-quality keywords

```sql
-- Natural language: "Which keywords have a low quality score but high spend?"
-- Note: daily_stats currently stores Campaign-level data only; this query is illustrative
SELECT
    k.keyword_text,
    mt.name AS match_type,
    k.quality_score,
    k.expected_ctr,
    k.ad_relevance,
    k.landing_page_exp,
    k.max_cpc
FROM keyword k
JOIN match_type mt ON k.match_type_id = mt.id
WHERE k.status = 'Enabled'
    AND k.quality_score < 6
    AND k.max_cpc > 5
ORDER BY k.max_cpc DESC
LIMIT 30;
```

### 5.3 Match type distribution

```sql
-- Natural language: "Keyword count distribution by match type"
SELECT
    mt.name AS match_type,
    COUNT(*) AS keyword_count,
    ROUND(AVG(k.quality_score), 1) AS avg_quality_score,
    ROUND(AVG(k.max_cpc), 2) AS avg_max_cpc
FROM keyword k
JOIN match_type mt ON k.match_type_id = mt.id
WHERE k.status = 'Enabled'
GROUP BY mt.id, mt.name
ORDER BY keyword_count DESC;
```

---

## 6. Search Term Analysis

### 6.1 High-converting search terms

```sql
-- Natural language: "Which search terms have the highest conversion rate?"
SELECT
    str.search_term,
    k.keyword_text AS matched_keyword,
    str.match_type_used,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost,
    ROUND(SUM(str.conversions), 2) AS conversions,
    ROUND(SUM(str.conversions) * 100.0 / NULLIF(SUM(str.clicks), 0), 2) AS conv_rate_pct
FROM search_term_report str
JOIN keyword k ON str.keyword_id = k.id
WHERE str.report_date >= DATE('2026-06-01', '-7 days')
    AND str.clicks > 0
GROUP BY str.search_term, k.keyword_text, str.match_type_used
HAVING SUM(str.conversions) > 0
ORDER BY conv_rate_pct DESC
LIMIT 30;
```

### 6.2 High-spend, zero-conversion search terms

```sql
-- Natural language: "Which search terms have high spend but no conversions? Candidates for negative keywords"
-- Only look at search terms that have not yet been actioned (added_excluded='None'),
-- to avoid re-recommending ones that have already been handled
SELECT
    str.search_term,
    k.keyword_text AS matched_keyword,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost
FROM search_term_report str
JOIN keyword k ON str.keyword_id = k.id
WHERE str.report_date >= DATE('2026-06-01', '-14 days')
    AND str.added_excluded = 'None'
GROUP BY str.search_term, k.keyword_text
HAVING SUM(str.conversions) = 0 AND SUM(str.cost) > 50
ORDER BY cost DESC
LIMIT 30;
```

### 6.3 Search-term-to-keyword match analysis

```sql
-- Natural language: "How well do broad-match-triggered search terms perform?"
SELECT
    str.match_type_used,
    COUNT(DISTINCT str.search_term) AS unique_terms,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost,
    ROUND(SUM(str.conversions), 2) AS conversions,
    ROUND(SUM(str.cost) / NULLIF(SUM(str.conversions), 0), 2) AS cpa
FROM search_term_report str
WHERE str.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY str.match_type_used
ORDER BY cost DESC;
```

---

## 7. Attribution Analysis

### 7.1 Channel value under different attribution models

```sql
-- Natural language: "Analyze the value of each channel under different attribution models (credit × conversion value)"
-- Value = attribution credit × conversion.conversion_value (per the KPI §11.6 definition)
SELECT
    ch.name AS channel,
    ROUND(SUM(ap.last_click_credit * c.conversion_value), 2) AS last_click,
    ROUND(SUM(ap.first_click_credit * c.conversion_value), 2) AS first_click,
    ROUND(SUM(ap.linear_credit * c.conversion_value), 2) AS linear,
    ROUND(SUM(ap.time_decay_credit * c.conversion_value), 2) AS time_decay,
    ROUND(SUM(ap.position_credit * c.conversion_value), 2) AS position,
    ROUND(SUM(ap.data_driven_credit * c.conversion_value), 2) AS data_driven
FROM attribution_path ap
JOIN conversion c ON ap.conversion_id = c.id
JOIN channel ch ON ap.channel_id = ch.id
GROUP BY ch.id, ch.name
ORDER BY last_click DESC;
```

### 7.2 Conversion path length analysis

```sql
-- Natural language: "How many touchpoints on average does a user need before converting?"
SELECT
    path_length,
    COUNT(*) AS conversion_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS percentage
FROM (
    SELECT
        conversion_id,
        MAX(touchpoint_order) AS path_length
    FROM attribution_path
    GROUP BY conversion_id
) path_lengths
GROUP BY path_length
ORDER BY path_length;
```

### 7.3 First-touch vs last-touch channel analysis

```sql
-- Natural language: "How does the channel distribution differ between first touch and last touch?"
WITH first_touch AS (
    SELECT
        conversion_id,
        channel_id
    FROM attribution_path
    WHERE touchpoint_order = 1
),
last_touch AS (
    SELECT
        ap.conversion_id,
        ap.channel_id
    FROM attribution_path ap
    INNER JOIN (
        SELECT conversion_id, MAX(touchpoint_order) AS max_order
        FROM attribution_path
        GROUP BY conversion_id
    ) max_touch ON ap.conversion_id = max_touch.conversion_id
        AND ap.touchpoint_order = max_touch.max_order
)
SELECT
    ch.name AS channel,
    COUNT(DISTINCT ft.conversion_id) AS first_touch_count,
    COUNT(DISTINCT lt.conversion_id) AS last_touch_count,
    ROUND(COUNT(DISTINCT ft.conversion_id) * 100.0 /
        (SELECT COUNT(DISTINCT conversion_id) FROM first_touch), 2) AS first_touch_pct,
    ROUND(COUNT(DISTINCT lt.conversion_id) * 100.0 /
        (SELECT COUNT(DISTINCT conversion_id) FROM last_touch), 2) AS last_touch_pct
FROM channel ch
LEFT JOIN first_touch ft ON ch.id = ft.channel_id
LEFT JOIN last_touch lt ON ch.id = lt.channel_id
GROUP BY ch.id, ch.name
ORDER BY first_touch_count DESC;
```

### 7.4 Average time to conversion

```sql
-- Natural language: "How long on average between a user's first touch and conversion?"
SELECT
    ch.name AS first_touch_channel,
    ROUND(AVG(ap.hours_before_conv), 1) AS avg_hours_to_conversion,
    ROUND(AVG(ap.days_before_conv), 1) AS avg_days_to_conversion,
    COUNT(DISTINCT ap.conversion_id) AS conversion_count
FROM attribution_path ap
JOIN channel ch ON ap.channel_id = ch.id
WHERE ap.touchpoint_order = 1
GROUP BY ch.id, ch.name
ORDER BY avg_hours_to_conversion DESC;
```

---

## 8. Budget Analysis

### 8.1 Budget utilization

```sql
-- Natural language: "What is the budget utilization rate for each campaign?"
WITH budget_usage AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        cb.daily_budget,
        ROUND(SUM(ds.cost) / COUNT(DISTINCT ds.report_date), 2) AS avg_daily_spend
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    -- Pick the budget row in effect on the reference date (historicized range match),
    -- to avoid a one-to-many fan-out
    JOIN campaign_budget cb ON c.id = cb.campaign_id
        AND cb.effective_date_start <= DATE('2026-06-01')
        AND (cb.effective_date_end IS NULL OR cb.effective_date_end > DATE('2026-06-01'))
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, cb.daily_budget
)
SELECT
    campaign_name,
    company_name,
    daily_budget,
    avg_daily_spend,
    ROUND(avg_daily_spend / daily_budget * 100, 1) AS budget_usage_pct
FROM budget_usage
ORDER BY budget_usage_pct DESC
LIMIT 20;
```

### 8.2 Budget-constrained campaigns

```sql
-- Natural language: "Which campaigns may be under-budgeted?"
SELECT
    c.campaign_name,
    a.company_name,
    cb.daily_budget,
    ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_is_budget,
    ROUND(SUM(ds.cost) / COUNT(DISTINCT ds.report_date), 2) AS avg_daily_spend
FROM campaign c
JOIN advertiser a ON c.advertiser_id = a.id
-- Pick the budget row in effect on the reference date (historicized range match),
-- to avoid a one-to-many fan-out
JOIN campaign_budget cb ON c.id = cb.campaign_id
    AND cb.effective_date_start <= DATE('2026-06-01')
    AND (cb.effective_date_end IS NULL OR cb.effective_date_end > DATE('2026-06-01'))
JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    AND c.status = 'Enabled'
GROUP BY c.id, c.campaign_name, a.company_name, cb.daily_budget
HAVING AVG(ds.lost_is_budget) > 20
ORDER BY avg_lost_is_budget DESC
LIMIT 20;
```

---

## 9. Holistic Diagnostic Queries

### 9.1 Advertiser health check

```sql
-- Natural language: "Give me a comprehensive health report for advertisers"
WITH advertiser_metrics AS (
    SELECT
        a.id AS advertiser_id,
        a.company_name,
        i.name AS industry,
        COUNT(DISTINCT c.id) AS campaign_count,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversions), 2) AS total_conversions,
        ROUND(SUM(ds.conversion_value), 2) AS total_value,
        ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
        ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas,
        ROUND(AVG(ds.impression_share), 1) AS avg_impr_share,
        ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_budget
    FROM advertiser a
    JOIN industry i ON a.industry_id = i.id
    JOIN campaign c ON a.id = c.advertiser_id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
        AND a.account_status = 'Active'
    GROUP BY a.id, a.company_name, i.name
)
SELECT
    company_name,
    industry,
    campaign_count,
    total_cost,
    total_conversions,
    cpa,
    roas,
    avg_impr_share,
    avg_lost_budget,
    CASE
        WHEN roas >= 4 AND avg_lost_budget < 10 THEN 'Healthy'
        WHEN roas >= 2 AND avg_lost_budget < 30 THEN 'Moderate'
        ELSE 'Needs Attention'
    END AS health_status
FROM advertiser_metrics
ORDER BY total_cost DESC
LIMIT 20;
```

### 9.2 Optimization opportunity identification

```sql
-- Natural language: "Identify campaigns that need optimization"
SELECT
    c.campaign_name,
    a.company_name,
    c.status,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
    ROUND(AVG(ds.lost_is_budget), 1) AS lost_budget,
    ROUND(AVG(ds.lost_is_rank), 1) AS lost_rank,
    CASE
        WHEN AVG(ds.lost_is_budget) > 20 THEN 'Increase Budget'
        WHEN AVG(ds.lost_is_rank) > 30 THEN 'Improve Bids/Quality'
        WHEN SUM(ds.conversions) = 0 AND SUM(ds.cost) > 100 THEN 'Review Targeting'
        WHEN SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0) > 200 THEN 'Optimize CPA'
        ELSE 'Monitor'
    END AS recommendation
FROM campaign c
JOIN advertiser a ON c.advertiser_id = a.id
JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    AND c.status = 'Enabled'
GROUP BY c.id, c.campaign_name, a.company_name, c.status
HAVING cost > 100
ORDER BY cost DESC
LIMIT 30;
```

---

## 10. Agent Scenario Queries

### 10.1 Diagnose the cause of a CPA increase

```sql
-- Natural language: "Why did my cost per conversion jump so much last week?"
-- Step 1: Confirm the change in CPA
WITH weekly_cpa AS (
    SELECT
        CASE
            WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN 'This Week'
            ELSE 'Last Week'
        END AS period,
        SUM(ds.cost) AS cost,
        SUM(ds.conversions) AS conversions,
        SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0) AS cpa
    FROM daily_stats ds
    WHERE ds.entity_type = 'Campaign'
        AND ds.report_date >= DATE('2026-06-01', '-14 days')
    GROUP BY period
)
SELECT
    period,
    ROUND(cost, 2) AS cost,
    ROUND(conversions, 2) AS conversions,
    ROUND(cpa, 2) AS cpa
FROM weekly_cpa
ORDER BY period DESC;

-- Step 2: Analyze CPC changes
SELECT
    CASE
        WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN 'This Week'
        ELSE 'Last Week'
    END AS period,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.clicks), 0), 2) AS avg_cpc,
    ROUND(SUM(ds.clicks) / NULLIF(SUM(ds.impressions), 0) * 100, 2) AS ctr_pct,
    ROUND(SUM(ds.conversions) / NULLIF(SUM(ds.clicks), 0) * 100, 2) AS conv_rate_pct
FROM daily_stats ds
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY period
ORDER BY period DESC;

-- Step 3: Identify the campaigns with the largest CPA increase
SELECT
    c.campaign_name,
    ROUND(SUM(CASE WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN ds.cost ELSE 0 END) /
        NULLIF(SUM(CASE WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN ds.conversions ELSE 0 END), 0), 2) AS this_week_cpa,
    ROUND(SUM(CASE WHEN ds.report_date < DATE('2026-06-01', '-7 days') THEN ds.cost ELSE 0 END) /
        NULLIF(SUM(CASE WHEN ds.report_date < DATE('2026-06-01', '-7 days') THEN ds.conversions ELSE 0 END), 0), 2) AS last_week_cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY c.id, c.campaign_name
HAVING this_week_cpa > last_week_cpa * 1.2
ORDER BY (this_week_cpa - last_week_cpa) DESC
LIMIT 10;
```

### 10.2 Attribution model comparison

```sql
-- Natural language: "Help me analyze channel value under different attribution models"
SELECT
    ch.name AS channel,
    ROUND(SUM(ap.last_click_credit * c.conversion_value), 2) AS last_click_value,
    ROUND(SUM(ap.first_click_credit * c.conversion_value), 2) AS first_click_value,
    ROUND(SUM(ap.linear_credit * c.conversion_value), 2) AS linear_value,
    ROUND(SUM(ap.data_driven_credit * c.conversion_value), 2) AS data_driven_value,
    ROUND((SUM(ap.first_click_credit * c.conversion_value) -
           SUM(ap.last_click_credit * c.conversion_value)) /
        NULLIF(SUM(ap.last_click_credit * c.conversion_value), 0) * 100, 1) AS first_vs_last_diff_pct
FROM attribution_path ap
JOIN conversion c ON ap.conversion_id = c.id
JOIN channel ch ON ap.channel_id = ch.id
GROUP BY ch.id, ch.name
ORDER BY data_driven_value DESC;

-- Insight: when first-click value is much higher than last-click value, the channel plays
-- an important role early in the user's decision journey
```

---

## 11. Usage Notes

### 11.1 Database connection

```python
import sqlite3
import pandas as pd

# Connect to the database
conn = sqlite3.connect('search_ads_360_agent_large.sqlite')

# Run a query
df = pd.read_sql_query("SELECT * FROM advertiser LIMIT 10", conn)
print(df)

conn.close()
```

### 11.2 Text-to-SQL example

User input: "Which campaign spent the most last week?"

SQL produced by the Agent:
```sql
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(SUM(ds.cost), 2) AS total_cost
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY total_cost DESC
LIMIT 5;
```

---

## 12. Caveats

1. **Fixed reference date (important)**: this dataset is a **frozen snapshot** with a last data date = `2026-06-01` (the maximum date in `daily_stats` / `search_term_report` / `conversion`). All time-based filters **must be anchored on `DATE('2026-06-01', ...)`** and **must NOT use `DATE('now', ...)`** — the real current date is later than the last data date, so `'now'` would push the entire time window past the data and return empty results.
2. **NULL handling**: use `NULLIF()` to avoid divide-by-zero errors.
3. **Performance**: for large queries, add appropriate WHERE clauses to limit the time range.
4. **Entity type**: the `daily_stats` table uses the `entity_type` field to distinguish data at different levels of the hierarchy; JOINs must explicitly include `entity_type='Campaign'`.
5. **Historicized budgets**: `campaign_budget` is SCD2, so JOINs must use a range match `effective_date_start <= reference_date AND (effective_date_end IS NULL OR effective_date_end > reference_date)`, otherwise you will get a one-to-many fan-out.
6. **Search-term action flag**: `search_term_report.added_excluded` takes values `'None'` (not yet actioned) / `'Added'` / `'Excluded'`; "not yet actioned" is the literal string `'None'`, not SQL NULL.
