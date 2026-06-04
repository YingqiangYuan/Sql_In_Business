# E-commerce Retail - Subscription Growth Marketing SQL Queries Reference

## Overview

This document provides **20 business-oriented SQL queries** designed for the
`ecommerce_subscription_growth_marketing_high` dataset. Each query addresses a
real-world question that VerdantBox's Growth Marketing, Analytics, Operations,
Finance, and Executive teams might ask while running an ongoing campaign
portfolio across acquisition, membership conversion, and reactivation
objectives.

All queries are designed for **SQLite 3.25+** (window functions supported).

> ⚠️ **The table name `order` is a SQL reserved word.** Every raw query that
> references it must quote the identifier (`"order"` in SQLite / PostgreSQL,
> `` `order` `` in MySQL). SQLAlchemy emits the quoted form automatically,
> but hand-written SQL will fail without it.

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | Campaign Portfolio P&L by Objective | Executive | CTE + Aggregation | Basic |
| 2 | Channel ROAS Leaderboard | Manager | CTE + Join + Aggregation | Intermediate |
| 3 | Full Marketing Funnel Conversion Rates | Analyst | CTE + Aggregation | Intermediate |
| 4 | Member vs Non-Member Order Economics | Finance | Aggregation | Basic |
| 5 | Monthly Acquisition Cohort Retention | Analyst | CTE + Date Math | Advanced |
| 6 | Top 20 Customers by Lifetime Spend | Analyst | Join + Aggregation | Basic |
| 7 | Active Campaigns Real-Time Dashboard | Operations | CTE + Join | Basic |
| 8 | Promo Code Redemption Efficiency | Manager | Aggregation | Basic |
| 9 | Top Products by Member-Driven Revenue | Manager | Multi-Join | Intermediate |
| 10 | Reactivation Targeting: Dormant High-Value Candidates | Manager | Subquery + Join | Intermediate |
| 11 | Day-of-Week × Channel Performance | Analyst | Date Function + Aggregation | Intermediate |
| 12 | Acquisition Cost per Customer by Campaign | Finance | CTE + Join | Advanced |
| 13 | Audience Segment Overlap Matrix | Analyst | Self-Join + CTE | Advanced |
| 14 | Time-to-First-Order by Acquisition Channel | Analyst | Date Difference | Intermediate |
| 15 | Trial-to-Paid Conversion by Signup Cohort | Analyst | CTE + Join | Advanced |
| 16 | Touchpoint Frequency Cap Audit | Operations | Self-Join + CTE | Intermediate |
| 17 | Campaigns Pacing Over Budget | Operations | CTE + Filter | Basic |
| 18 | Creative Asset Click-Through Leaderboard | Manager | Join + Aggregation | Intermediate |
| 19 | Geographic Revenue Heatmap | Executive | Aggregation | Basic |
| 20 | Segment AOV Ranking with Member Penetration | Analyst | CTE + Window Function | Intermediate |

---

## Queries

### Query 1: Campaign Portfolio P&L by Objective

**Business Context:**
The CMO reviews the marketing portfolio at the monthly business review.
She needs a one-glance breakdown of how much each campaign objective
(Acquisition, Membership Conversion, Reactivation) has spent versus the
attributed gross revenue it has driven. This frames every other conversation
about budget rebalancing for the next quarter.

**Category:** CTE + Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
WITH spend_per_campaign AS (
    SELECT campaign_id, SUM(spend_to_date_usd) AS spend,
           SUM(channel_budget_usd) AS budget
    FROM campaign_channel
    GROUP BY campaign_id
),
revenue_per_campaign AS (
    SELECT attributed_campaign_id AS campaign_id, SUM(total_usd) AS revenue
    FROM "order"
    WHERE attributed_campaign_id IS NOT NULL
    GROUP BY attributed_campaign_id
)
SELECT
    c.objective,
    COUNT(DISTINCT c.id)                              AS campaign_count,
    ROUND(SUM(spc.budget), 2)                         AS total_budget,
    ROUND(SUM(spc.spend), 2)                          AS total_spend,
    ROUND(SUM(COALESCE(rpc.revenue, 0)), 2)           AS attributed_revenue,
    ROUND(SUM(COALESCE(rpc.revenue, 0))
        / NULLIF(SUM(spc.spend), 0), 3)               AS roas
FROM campaign c
LEFT JOIN spend_per_campaign spc ON spc.campaign_id = c.id
LEFT JOIN revenue_per_campaign rpc ON rpc.campaign_id = c.id
GROUP BY c.objective
ORDER BY total_spend DESC;
```

**Expected Result Description:**
Three rows (one per objective) showing total budget, spend, attributed revenue,
and the resulting ROAS. Typically ACQUISITION shows lower ROAS than
REACTIVATION (it's harder to convert net-new customers), while
MEMBERSHIP_CONVERSION sits in between.

---

### Query 2: Channel ROAS Leaderboard

**Business Context:**
The Performance Marketing Manager wants to know which paid channels are
returning the most revenue per dollar spent across the entire portfolio.
This drives the next budget reallocation decision: scale up winners,
pause underperformers.

Caveat: `order.attributed_campaign_id` is a **campaign-level** last-touch,
not a channel-level attribution. When a campaign spans multiple channels
(e.g., Meta + Google), the same campaign's revenue is shared by every
channel that was part of it. We weight each channel's share of campaign
revenue by its share of campaign spend, which is the standard "spend-share"
approximation.

**Category:** CTE + Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
WITH spend_per_campaign AS (
    SELECT campaign_id, SUM(spend_to_date_usd) AS campaign_spend
    FROM campaign_channel
    GROUP BY campaign_id
),
revenue_per_campaign AS (
    SELECT attributed_campaign_id AS campaign_id, SUM(total_usd) AS rev,
           COUNT(*) AS attributed_orders
    FROM "order"
    WHERE attributed_campaign_id IS NOT NULL
    GROUP BY attributed_campaign_id
),
channel_share AS (
    SELECT
        cc.channel_id,
        cc.campaign_id,
        cc.spend_to_date_usd                                          AS ch_spend,
        cc.spend_to_date_usd / NULLIF(spc.campaign_spend, 0)          AS spend_share,
        COALESCE(rpc.rev, 0)                                          AS campaign_rev,
        COALESCE(rpc.attributed_orders, 0)                            AS campaign_orders
    FROM campaign_channel cc
    JOIN spend_per_campaign spc       ON spc.campaign_id = cc.campaign_id
    LEFT JOIN revenue_per_campaign rpc ON rpc.campaign_id = cc.campaign_id
)
SELECT
    ct.channel_name,
    ct.channel_category,
    ROUND(SUM(cs.ch_spend), 2)                                        AS total_spend,
    ROUND(SUM(cs.campaign_rev * cs.spend_share), 2)                   AS attributed_revenue,
    ROUND(SUM(cs.campaign_rev * cs.spend_share)
        / NULLIF(SUM(cs.ch_spend), 0), 2)                             AS roas,
    ROUND(SUM(cs.campaign_orders * cs.spend_share), 1)                AS attributed_orders_share
FROM channel_share cs
JOIN channel_type ct ON ct.id = cs.channel_id
GROUP BY ct.id, ct.channel_name, ct.channel_category
HAVING SUM(cs.ch_spend) > 0
ORDER BY roas DESC;
```

**Expected Result Description:**
Channels ranked by ROAS. Owned channels (email, push) typically dominate due
to near-zero variable cost. Among paid channels, expect TikTok and Meta near
the top for acquisition, Google Ads for high-intent search.

---

### Query 3: Full Marketing Funnel Conversion Rates

**Business Context:**
The Growth Analyst is preparing a quarterly funnel review. She needs the
classic email/push funnel: sent → delivered → engaged → clicked → converted,
with the conversion rate at each stage. Drop-off points are where future
optimization investments should go.

Note: in this schema, `response_type` is the **terminal state** of a
touchpoint — `convert` implies the user clicked first, and `click` implies
the user opened first. Engagement levels are computed as "this state or
higher".

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH funnel AS (
    SELECT
        COUNT(*) AS sent,
        SUM(CASE WHEN delivery_status = 'delivered' THEN 1 ELSE 0 END) AS delivered
    FROM marketing_touchpoint
),
responses AS (
    -- Filter to responses whose touchpoint actually delivered, so the
    -- numerator and denominator share the same population.
    SELECT
        SUM(CASE WHEN tr.response_type IN ('open','click','convert') THEN 1 ELSE 0 END) AS engaged,
        SUM(CASE WHEN tr.response_type IN ('click','convert')        THEN 1 ELSE 0 END) AS clicked,
        SUM(CASE WHEN tr.response_type = 'convert'                   THEN 1 ELSE 0 END) AS converted
    FROM touchpoint_response tr
    JOIN marketing_touchpoint mt ON mt.id = tr.touchpoint_id
    WHERE mt.delivery_status = 'delivered'
)
SELECT
    f.sent,
    f.delivered,
    r.engaged,
    r.clicked,
    r.converted,
    ROUND(100.0 * f.delivered  / NULLIF(f.sent, 0), 2)        AS delivery_rate_pct,
    ROUND(100.0 * r.engaged    / NULLIF(f.delivered, 0), 2)   AS engagement_rate_pct,
    ROUND(100.0 * r.clicked    / NULLIF(f.delivered, 0), 2)   AS click_through_rate_pct,
    ROUND(100.0 * r.converted  / NULLIF(f.delivered, 0), 2)   AS conversion_rate_pct
FROM funnel f CROSS JOIN responses r;
```

**Expected Result Description:**
A single row exposing the entire funnel and the step-by-step conversion rates.
Use this as a baseline to set goals for the next campaign.

---

### Query 4: Member vs Non-Member Order Economics

**Business Context:**
The Finance team wants to quantify the value of a VerdantBox+ member. By
comparing AOV, order frequency proxy, and total revenue contribution between
members and non-members, they can justify the budget for the membership
conversion campaigns to the CFO.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Finance

```sql
SELECT
    CASE WHEN is_member_at_purchase THEN 'Member' ELSE 'Non-Member' END AS buyer_type,
    COUNT(*)                                              AS order_count,
    COUNT(DISTINCT customer_id)                           AS unique_buyers,
    ROUND(AVG(total_usd), 2)                              AS avg_order_value,
    ROUND(SUM(total_usd), 2)                              AS gross_revenue,
    ROUND(SUM(total_usd) / COUNT(DISTINCT customer_id), 2) AS revenue_per_buyer
FROM "order"
WHERE order_status IN ('delivered', 'shipped')
GROUP BY is_member_at_purchase
ORDER BY buyer_type;
```

**Expected Result Description:**
Two rows. Members should show ~20–30% higher AOV and noticeably higher
revenue-per-buyer, validating the membership conversion investment.

---

### Query 5: Monthly Acquisition Cohort Retention

**Business Context:**
The Retention Analyst builds the canonical cohort retention curve: of customers
acquired in each month, what fraction came back to place an order in each
SUBSEQUENT month. This is the single most important diagnostic for product-led
growth health.

Important: in retention analysis, **month 0** (the signup month itself) is
*activation*, not retention. This query restricts to `month_diff >= 1` so the
output represents only true retention (orders in months strictly after signup).

**Category:** CTE + Date Math
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH cohorts AS (
    SELECT
        c.id AS customer_id,
        strftime('%Y-%m', c.signup_date) AS signup_month
    FROM customer c
),
order_months AS (
    SELECT
        o.customer_id,
        strftime('%Y-%m', o.order_date) AS order_month
    FROM "order" o
    WHERE o.order_status IN ('delivered', 'shipped')
),
cohort_orders AS (
    SELECT
        c.signup_month,
        om.order_month,
        -- month_diff in calendar months between signup_month and order_month
        (CAST(substr(om.order_month, 1, 4) AS INT) - CAST(substr(c.signup_month, 1, 4) AS INT)) * 12
        + (CAST(substr(om.order_month, 6, 2) AS INT) - CAST(substr(c.signup_month, 6, 2) AS INT)) AS month_diff,
        COUNT(DISTINCT c.customer_id) AS active_customers
    FROM cohorts c
    JOIN order_months om ON om.customer_id = c.customer_id
    GROUP BY c.signup_month, om.order_month
)
SELECT
    co.signup_month,
    co.month_diff,
    co.order_month,
    co.active_customers,
    cs.cohort_size,
    ROUND(100.0 * co.active_customers / cs.cohort_size, 2) AS retention_pct
FROM cohort_orders co
JOIN (
    SELECT signup_month, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY signup_month
) cs ON cs.signup_month = co.signup_month
WHERE co.month_diff >= 1
ORDER BY co.signup_month, co.month_diff;
```

**Expected Result Description:**
A rectangular cohort-by-month grid (months 1+). Read it as a triangle: each row
is a signup cohort, and the columns to the right show the retention rate in
subsequent calendar months. Look for which cohorts retain better — those
campaigns are the recipe to replicate. If you also want the activation rate
(month 0), remove the `month_diff >= 1` filter and label it separately.

---

### Query 6: Top 20 Customers by Lifetime Spend

**Business Context:**
The CRM Analyst is preparing a VIP outreach list. Top spenders need
white-glove handling — early access to drops, dedicated CS line, surprise
gifts. The list is filtered to customers who actually completed orders
(not just cancelled).

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    c.id            AS customer_id,
    c.first_name || ' ' || c.last_name AS full_name,
    c.country,
    c.state_or_province,
    c.lifecycle_stage,
    COUNT(o.id)     AS total_orders,
    ROUND(SUM(o.total_usd), 2) AS lifetime_spend_usd,
    ROUND(AVG(o.total_usd), 2) AS avg_order_value
FROM customer c
JOIN "order" o ON o.customer_id = c.id
WHERE o.order_status IN ('delivered', 'shipped')
GROUP BY c.id, c.first_name, c.last_name, c.country, c.state_or_province, c.lifecycle_stage
ORDER BY lifetime_spend_usd DESC
LIMIT 20;
```

**Expected Result Description:**
Top 20 customers ranked by lifetime spend, with order count and AOV. Expect a
heavy skew — the top 20 will likely represent a disproportionate share of
total revenue (the long-tail Pareto pattern).

---

### Query 7: Active Campaigns Real-Time Dashboard

**Business Context:**
Each morning the Campaign Operations team checks all currently running
campaigns: how much of the budget has been spent, how many days remain, and
how many touchpoints have been delivered so far. This is the daily standup
view.

**Category:** CTE + Join
**Difficulty:** Basic
**Business Role:** Operations

```sql
WITH cc_agg AS (
    SELECT campaign_id, SUM(spend_to_date_usd) AS spend
    FROM campaign_channel
    GROUP BY campaign_id
),
tp_agg AS (
    SELECT cc.campaign_id, COUNT(*) AS touchpoints_sent
    FROM marketing_touchpoint mt
    JOIN campaign_channel cc ON cc.id = mt.campaign_channel_id
    GROUP BY cc.campaign_id
)
SELECT
    c.campaign_code,
    c.campaign_name,
    c.objective,
    c.owner_name,
    c.start_date,
    c.end_date,
    CAST(julianday(c.end_date) - julianday('2026-06-01') AS INT) AS days_remaining,
    ROUND(c.total_budget_usd, 2)                                   AS budget,
    ROUND(COALESCE(cc_agg.spend, 0), 2)                            AS spend_to_date,
    ROUND(100.0 * COALESCE(cc_agg.spend, 0)
        / NULLIF(c.total_budget_usd, 0), 1)                        AS budget_consumed_pct,
    COALESCE(tp_agg.touchpoints_sent, 0)                           AS touchpoints_sent
FROM campaign c
LEFT JOIN cc_agg ON cc_agg.campaign_id = c.id
LEFT JOIN tp_agg ON tp_agg.campaign_id = c.id
WHERE c.status = 'ACTIVE'
ORDER BY days_remaining ASC;
```

**Expected Result Description:**
One row per currently-active campaign, ordered by urgency (days remaining
ascending). Use this to spot campaigns that have spent too fast or too slow
relative to elapsed time.

---

### Query 8: Promo Code Redemption Efficiency

**Business Context:**
The Promotions Manager evaluates which campaign-promo combinations actually
move the needle. Each promo has a max_redemptions cap; if redemption_count is
near the cap, the promo is working. If it's near zero, the offer was either
too restrictive or poorly distributed.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Manager

```sql
SELECT
    pc.code,
    c.campaign_name,
    c.objective,
    pc.discount_type,
    pc.discount_value,
    pc.max_redemptions,
    pc.redemption_count,
    ROUND(100.0 * pc.redemption_count / NULLIF(pc.max_redemptions, 0), 1) AS redemption_pct,
    ROUND(SUM(pr.discount_applied_usd), 2) AS actual_discount_given
FROM promo_code pc
JOIN campaign c ON c.id = pc.campaign_id
LEFT JOIN promo_redemption pr ON pr.promo_code_id = pc.id
GROUP BY pc.id, pc.code, c.campaign_name, c.objective, pc.discount_type,
         pc.discount_value, pc.max_redemptions, pc.redemption_count
ORDER BY redemption_pct DESC;
```

**Expected Result Description:**
A leaderboard of promo codes by redemption rate. Pair this with the
campaign objective to spot which kinds of offers (percent off, fixed dollar,
free shipping) work for which campaign types.

---

### Query 9: Top Products by Member-Driven Revenue

**Business Context:**
The Category Manager wants to understand which SKUs members are most attached
to. Member-driven revenue tells merchandising which products to feature in
the next member-exclusive drop and which to keep in stock during peak
member shopping windows.

**Category:** Multi-Join
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    p.sku,
    p.product_name,
    p.brand,
    pc.category_name,
    SUM(oi.quantity)                           AS units_sold_to_members,
    ROUND(SUM(oi.line_total_usd), 2)           AS member_revenue,
    ROUND(AVG(oi.unit_price_usd), 2)           AS avg_member_price,
    COUNT(DISTINCT o.customer_id)              AS unique_member_buyers
FROM product p
JOIN product_category pc ON pc.id = p.category_id
JOIN order_item oi ON oi.product_id = p.id
JOIN "order" o ON o.id = oi.order_id
WHERE o.is_member_at_purchase = 1
  AND o.order_status IN ('delivered', 'shipped')
GROUP BY p.id, p.sku, p.product_name, p.brand, pc.category_name
ORDER BY member_revenue DESC
LIMIT 15;
```

**Expected Result Description:**
Top 15 SKUs by member-attributed revenue. Pair this list with `is_winner = 1`
creative assets to design the next member-exclusive drop campaign.

---

### Query 10: Reactivation Targeting — Dormant High-Value Candidates

**Business Context:**
The Lifecycle Marketing Manager is building the audience for the next
reactivation campaign. The right targets are customers who are currently
dormant or at_risk but historically had above-average lifetime spend
(>$200) — they're worth a deeper discount to win back.

**Category:** Subquery + Join
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    c.id,
    c.first_name || ' ' || c.last_name AS full_name,
    c.email,
    c.lifecycle_stage,
    ROUND(spend.lifetime_spend, 2) AS lifetime_spend,
    spend.last_order_date,
    CAST(julianday('2026-06-01') - julianday(spend.last_order_date) AS INT) AS days_since_last_order,
    c.email_subscribed,
    c.sms_subscribed
FROM customer c
JOIN (
    SELECT
        customer_id,
        SUM(total_usd)                AS lifetime_spend,
        MAX(DATE(order_date))         AS last_order_date
    FROM "order"
    WHERE order_status IN ('delivered', 'shipped')
    GROUP BY customer_id
    HAVING SUM(total_usd) > 200
) spend ON spend.customer_id = c.id
WHERE c.lifecycle_stage IN ('dormant', 'at_risk')
ORDER BY lifetime_spend DESC
LIMIT 50;
```

**Expected Result Description:**
A targetable list of up to 50 dormant/at_risk customers with >$200 lifetime
spend, sorted by spend descending. Drop this into the next REACTIVATION
campaign's `target_segment`.

---

### Query 11: Day-of-Week × Channel Performance

**Business Context:**
The Channel Analyst is tuning send-time strategy. By looking at touchpoint
delivery × response by day-of-week × channel, she can find the sweet spot
for each owned channel (e.g., push notifications get more opens on Sundays).

**Category:** Date Function + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
-- Uses the same "click = IN('click','convert')" convention as Query 3 / Query 18
SELECT
    ct.channel_name,
    CASE strftime('%w', mt.sent_at)
        WHEN '0' THEN 'Sun'
        WHEN '1' THEN 'Mon'
        WHEN '2' THEN 'Tue'
        WHEN '3' THEN 'Wed'
        WHEN '4' THEN 'Thu'
        WHEN '5' THEN 'Fri'
        WHEN '6' THEN 'Sat'
    END                                              AS day_of_week,
    COUNT(mt.id)                                     AS sends,
    SUM(CASE WHEN tr.response_type IN ('open','click','convert') THEN 1 ELSE 0 END) AS engagements,
    SUM(CASE WHEN tr.response_type IN ('click','convert') THEN 1 ELSE 0 END)        AS clicks,
    ROUND(100.0 * SUM(CASE WHEN tr.response_type IN ('open','click','convert') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(mt.id), 0), 2)                AS engagement_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN tr.response_type IN ('click','convert') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(mt.id), 0), 2)                AS click_rate_pct
FROM marketing_touchpoint mt
JOIN campaign_channel cc ON cc.id = mt.campaign_channel_id
JOIN channel_type ct ON ct.id = cc.channel_id
LEFT JOIN touchpoint_response tr ON tr.touchpoint_id = mt.id
WHERE mt.delivery_status = 'delivered'
GROUP BY ct.channel_name, day_of_week
ORDER BY ct.channel_name, day_of_week;
```

**Expected Result Description:**
A heatmap-ready table: each row is a (channel, weekday) combination with
engagement rate. Use this to lock in optimal send windows in the campaign
calendar.

---

### Query 12: Acquisition Cost per Customer by Campaign

**Business Context:**
The FP&A team needs the unit economics of each acquisition campaign.
For each campaign, compute Spend / (number of net-new customers acquired
during the campaign window) = effective CAC. Compare against the LTV
benchmark to see which campaigns are paying back.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Finance

```sql
WITH campaign_spend AS (
    SELECT
        campaign_id,
        SUM(spend_to_date_usd) AS spend
    FROM campaign_channel
    GROUP BY campaign_id
),
campaign_acquisitions AS (
    SELECT
        acquisition_campaign_id AS campaign_id,
        COUNT(*) AS new_customers
    FROM customer
    WHERE acquisition_campaign_id IS NOT NULL
    GROUP BY acquisition_campaign_id
),
first_order_revenue AS (
    SELECT
        c.acquisition_campaign_id AS campaign_id,
        SUM(o.total_usd) AS first_order_revenue
    FROM customer c
    JOIN "order" o ON o.customer_id = c.id AND o.is_first_order = 1
    WHERE c.acquisition_campaign_id IS NOT NULL
    GROUP BY c.acquisition_campaign_id
)
SELECT
    c.campaign_code,
    c.campaign_name,
    c.objective,
    ROUND(cs.spend, 2)                                       AS spend,
    ca.new_customers                                         AS new_customers,
    ROUND(cs.spend / NULLIF(ca.new_customers, 0), 2)         AS cac,
    ROUND(COALESCE(fr.first_order_revenue, 0), 2)            AS first_order_revenue,
    ROUND(COALESCE(fr.first_order_revenue, 0)
        / NULLIF(cs.spend, 0), 2)                            AS first_order_roas
FROM campaign c
JOIN campaign_spend cs ON cs.campaign_id = c.id
JOIN campaign_acquisitions ca ON ca.campaign_id = c.id
LEFT JOIN first_order_revenue fr ON fr.campaign_id = c.id
WHERE c.objective = 'ACQUISITION'
  AND ca.new_customers > 0
  AND cs.spend > 0
ORDER BY cac ASC;
```

**Expected Result Description:**
Acquisition campaigns sorted by CAC (lowest = most efficient). Campaigns
where first_order_roas ≥ 0.5 are typically considered viable since the
remaining payback comes from repeat orders within the LTV horizon.

---

### Query 13: Audience Segment Overlap Matrix

**Business Context:**
The Audience Strategy Analyst is consolidating segments before the Q3 plan.
She suspects many segments overlap heavily — running campaigns against
overlapping segments wastes budget and creates user fatigue. The query
produces a pairwise overlap count for the top-10 largest segments.

**Category:** Self-Join + CTE
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH top_segments AS (
    SELECT segment_id, COUNT(*) AS members
    FROM customer_segment_membership
    GROUP BY segment_id
    ORDER BY members DESC
    LIMIT 10
)
SELECT
    s1.segment_name AS segment_a,
    s2.segment_name AS segment_b,
    COUNT(DISTINCT m1.customer_id) AS overlap_customers
FROM top_segments t1
JOIN audience_segment s1 ON s1.id = t1.segment_id
JOIN customer_segment_membership m1 ON m1.segment_id = t1.segment_id
JOIN customer_segment_membership m2 ON m2.customer_id = m1.customer_id
JOIN top_segments t2 ON t2.segment_id = m2.segment_id AND t2.segment_id > t1.segment_id
JOIN audience_segment s2 ON s2.id = t2.segment_id
GROUP BY s1.segment_name, s2.segment_name
ORDER BY overlap_customers DESC
LIMIT 25;
```

**Expected Result Description:**
Top 25 segment pairs with the most overlap. Use this to merge or de-duplicate
segments — e.g., "Email Engaged Non-Members" + "Push Opted-In" may overlap
by 60%+ and should not be targeted separately in the same campaign.

---

### Query 14: Time-to-First-Order by Acquisition Channel

**Business Context:**
The Lifecycle Analyst studies how fast new customers convert from signup to
first order, broken down by acquisition channel. Channels with shorter
time-to-first-order are higher quality (intent already exists at acquisition).

**Category:** Date Difference
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    ct.channel_name,
    COUNT(DISTINCT c.id) AS acquired_customers,
    ROUND(AVG(julianday(DATE(o.order_date)) - julianday(c.signup_date)), 1) AS avg_days_to_first_order,
    ROUND(MIN(julianday(DATE(o.order_date)) - julianday(c.signup_date)), 1) AS min_days,
    ROUND(MAX(julianday(DATE(o.order_date)) - julianday(c.signup_date)), 1) AS max_days
FROM customer c
JOIN channel_type ct ON ct.id = c.acquisition_channel_id
JOIN "order" o ON o.customer_id = c.id AND o.is_first_order = 1
GROUP BY ct.channel_name
HAVING COUNT(DISTINCT c.id) >= 10
ORDER BY avg_days_to_first_order ASC;
```

**Expected Result Description:**
Channels ranked by average days-to-first-order. Search/Google ads typically
sit at the top (high intent), while social discovery channels lag.

---

### Query 15: Trial-to-Paid Conversion by Signup Cohort

**Business Context:**
The Membership Lead wants to know whether trial-to-paid conversion is
improving or eroding over time. Bucketing trial starts by quarter and
comparing conversion rate exposes secular trends — e.g., a Q4 program tweak
that increased conversion 8 points.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH cohorts AS (
    SELECT
        id,
        customer_id,
        trial_start_date,
        activation_date,
        status,
        strftime('%Y', trial_start_date) || '-Q' ||
            CAST((CAST(strftime('%m', trial_start_date) AS INT) + 2) / 3 AS TEXT) AS cohort_quarter
    FROM membership_subscription
)
SELECT
    cohort_quarter,
    COUNT(*)                                                          AS trials_started,
    SUM(CASE WHEN activation_date IS NOT NULL THEN 1 ELSE 0 END)      AS converted_to_paid,
    SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END)                AS still_active,
    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END)             AS later_cancelled,
    ROUND(100.0 * SUM(CASE WHEN activation_date IS NOT NULL THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0), 2)                                     AS trial_to_paid_pct
FROM cohorts
GROUP BY cohort_quarter
ORDER BY cohort_quarter;
```

**Expected Result Description:**
One row per quarter showing trial volume, conversion count, retention into
"active" status, and the conversion rate. Look for trends — is the rate
trending up? Down? Flat?

---

### Query 16: Touchpoint Frequency Cap Audit

**Business Context:**
The Compliance/Ops team enforces a frequency cap: no customer should receive
more than 5 touchpoints from the same campaign within 14 days, to prevent
fatigue and unsubscribes. This query lists violators.

**Category:** Self-Join + CTE
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
-- SQLite does not support `INTERVAL` inside RANGE. We compute the rolling
-- 14-day count via a self-join, then aggregate violators.
WITH tp_with_campaign AS (
    SELECT mt.id, mt.customer_id, cc.campaign_id, mt.sent_at
    FROM marketing_touchpoint mt
    JOIN campaign_channel cc ON cc.id = mt.campaign_channel_id
),
rolling_counts AS (
    SELECT
        t1.id          AS tp_id,
        t1.customer_id,
        t1.campaign_id,
        t1.sent_at,
        COUNT(t2.id)   AS sends_in_prior_14d
    FROM tp_with_campaign t1
    JOIN tp_with_campaign t2
      ON t2.customer_id = t1.customer_id
     AND t2.campaign_id = t1.campaign_id
     AND t2.sent_at <= t1.sent_at
     AND julianday(t1.sent_at) - julianday(t2.sent_at) <= 14
    GROUP BY t1.id, t1.customer_id, t1.campaign_id, t1.sent_at
)
SELECT
    rc.customer_id,
    c.campaign_code,
    c.campaign_name,
    MAX(rc.sends_in_prior_14d) AS max_14d_window_sends
FROM rolling_counts rc
JOIN campaign c ON c.id = rc.campaign_id
WHERE rc.sends_in_prior_14d > 5
GROUP BY rc.customer_id, c.campaign_code, c.campaign_name
ORDER BY max_14d_window_sends DESC
LIMIT 30;
```

**Expected Result Description:**
Top 30 customer–campaign pairs that violated the 5-touchpoint guideline.
Push these to the Lifecycle Ops queue for review.

---

### Query 17: Campaigns Pacing Over Budget

**Business Context:**
Campaign Operations needs to spot campaigns that are burning budget faster
than expected — defined as campaigns whose elapsed time-share is less than
their spend-share. These need either a budget top-up or a daily-cap.

**Category:** CTE + Filter
**Difficulty:** Basic
**Business Role:** Operations

```sql
-- pct_elapsed is clamped to [0, 100] in case an ACTIVE campaign's start_date
-- is in the future or its end_date has already passed. The pacing CTE
-- computes both percentages once so the outer WHERE can filter cleanly.
WITH cc_agg AS (
    SELECT campaign_id, SUM(spend_to_date_usd) AS spend
    FROM campaign_channel
    GROUP BY campaign_id
),
pacing AS (
    SELECT
        c.id, c.campaign_code, c.campaign_name, c.objective, c.status,
        c.start_date, c.end_date, c.total_budget_usd,
        COALESCE(cc_agg.spend, 0)                                          AS spend,
        ROUND(100.0 * COALESCE(cc_agg.spend, 0) / c.total_budget_usd, 1)   AS pct_spent,
        MAX(0.0, MIN(100.0, ROUND(100.0 *
            (julianday('2026-06-01') - julianday(c.start_date))
            / NULLIF(julianday(c.end_date) - julianday(c.start_date), 0), 1))) AS pct_elapsed
    FROM campaign c
    LEFT JOIN cc_agg ON cc_agg.campaign_id = c.id
    WHERE c.status = 'ACTIVE'
)
SELECT
    campaign_code,
    campaign_name,
    objective,
    status,
    start_date,
    end_date,
    ROUND(total_budget_usd, 2) AS total_budget,
    ROUND(spend, 2)            AS spend,
    pct_spent,
    pct_elapsed
FROM pacing
WHERE pct_spent > pct_elapsed + 10
ORDER BY (pct_spent - pct_elapsed) DESC;
```

**Expected Result Description:**
Active campaigns where the spend pace exceeds the time pace by more than
10 percentage points. These need an urgent operational decision before they
exhaust budget mid-flight.

---

### Query 18: Creative Asset Click-Through Leaderboard

**Business Context:**
The Creative Lead reviews which creatives drive the best clicks-per-send.
This informs A/B test conclusions and selection of winning creatives for
broader rollout.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
-- "click" is defined as IN ('click','convert') to match Query 3 / Query 11 —
-- a 'convert' touchpoint implies the user clicked first.
SELECT
    ca.id                                          AS asset_id,
    ca.asset_name,
    ca.asset_type,
    ca.target_emotion,
    ca.cta_text,
    ca.is_winner,
    COUNT(mt.id)                                   AS sends,
    SUM(CASE WHEN tr.response_type IN ('click','convert') THEN 1 ELSE 0 END) AS clicks,
    ROUND(100.0 * SUM(CASE WHEN tr.response_type IN ('click','convert') THEN 1 ELSE 0 END)
        / NULLIF(COUNT(mt.id), 0), 2)              AS ctr_pct
FROM creative_asset ca
LEFT JOIN marketing_touchpoint mt ON mt.creative_asset_id = ca.id
    AND mt.delivery_status = 'delivered'
LEFT JOIN touchpoint_response tr ON tr.touchpoint_id = mt.id
GROUP BY ca.id, ca.asset_name, ca.asset_type, ca.target_emotion,
         ca.cta_text, ca.is_winner
HAVING COUNT(mt.id) >= 5
ORDER BY ctr_pct DESC
LIMIT 20;
```

**Expected Result Description:**
Top 20 creatives by click-through rate. Cross-reference `is_winner` with high
CTRs — a mismatch means the A/B test labeled the wrong creative as winner
(possibly due to other metrics like conversion rate).

---

### Query 19: Geographic Revenue Heatmap

**Business Context:**
The Regional GM wants a quick snapshot of revenue distribution across US
states and Canadian provinces. This informs regional marketing budget
allocation and operational fulfillment-center planning.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
SELECT
    c.country,
    c.state_or_province AS region,
    COUNT(DISTINCT c.id)            AS customer_count,
    COUNT(DISTINCT o.id)            AS order_count,
    ROUND(SUM(o.total_usd), 2)      AS gross_revenue,
    ROUND(AVG(o.total_usd), 2)      AS avg_order_value,
    ROUND(SUM(o.total_usd) / COUNT(DISTINCT c.id), 2) AS revenue_per_customer
FROM customer c
LEFT JOIN "order" o ON o.customer_id = c.id
    AND o.order_status IN ('delivered', 'shipped')
GROUP BY c.country, c.state_or_province
ORDER BY gross_revenue DESC;
```

**Expected Result Description:**
Regions ranked by gross revenue. Expect CA, NY, TX, WA, MA, FL to dominate
in the US. Canadian provinces will rank lower since they're 12% of the base.

---

### Query 20: Segment AOV Ranking with Member Penetration

**Business Context:**
The Senior Audience Analyst pitches the next campaign plan and needs to
defend segment selection. The strongest segments combine high AOV with
high member penetration — those are the segments where premium offers
will resonate. Window functions rank segments within each segment_type.

**Category:** CTE + Window Function
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
-- Pre-aggregate at the customer level (one row per customer) BEFORE rolling
-- up to segment level. This avoids the join fan-out where one customer with
-- N orders would otherwise count N times toward 'active members'.
WITH customer_metrics AS (
    SELECT
        c.id AS customer_id,
        COALESCE(SUM(CASE WHEN o.order_status IN ('delivered','shipped')
                          THEN o.total_usd END), 0) AS lifetime_spend,
        COUNT(CASE WHEN o.order_status IN ('delivered','shipped')
                   THEN o.id END) AS order_count,
        MAX(CASE WHEN ms.status = 'active' THEN 1 ELSE 0 END) AS is_active_member
    FROM customer c
    LEFT JOIN "order" o ON o.customer_id = c.id
    LEFT JOIN membership_subscription ms ON ms.customer_id = c.id
    GROUP BY c.id
),
seg_metrics AS (
    SELECT
        s.id                                       AS segment_id,
        s.segment_name,
        s.segment_type,
        COUNT(DISTINCT csm.customer_id)            AS segment_size,
        SUM(cm.order_count)                        AS order_count,
        ROUND(SUM(cm.lifetime_spend)
            / NULLIF(SUM(cm.order_count), 0), 2)   AS avg_order_value,
        ROUND(SUM(cm.lifetime_spend), 2)           AS total_revenue,
        ROUND(100.0 * SUM(cm.is_active_member)
            / NULLIF(COUNT(DISTINCT csm.customer_id), 0), 1) AS pct_active_members
    FROM audience_segment s
    JOIN customer_segment_membership csm ON csm.segment_id = s.id
    JOIN customer_metrics cm ON cm.customer_id = csm.customer_id
    GROUP BY s.id, s.segment_name, s.segment_type
)
SELECT
    segment_type,
    segment_name,
    segment_size,
    order_count,
    avg_order_value,
    total_revenue,
    pct_active_members,
    RANK() OVER (PARTITION BY segment_type ORDER BY avg_order_value DESC) AS rank_within_type
FROM seg_metrics
WHERE segment_size >= 10
ORDER BY segment_type, rank_within_type
LIMIT 50;
```

**Expected Result Description:**
Segments ranked within their type by AOV. Combine with `pct_active_members`
to spot segments that are both lucrative and over-indexed on members — these
are prime targets for upsell campaigns.

---

## Query Categories Summary

Queries can fall under multiple categories — the count column is the number of
queries that prominently use that pattern.

| Category | Count | Query Numbers |
|----------|-------|---------------|
| Aggregation | 5 | 1, 4, 8, 11, 19 |
| Join Operations | 5 | 6, 9, 10, 14, 18 |
| Window Functions | 1 | 20 |
| Date/Time Analysis | 4 | 5, 11, 14, 17 |
| Subqueries/CTEs | 9 | 1, 2, 3, 5, 7, 12, 13, 15, 17, 20 |
| Self-Join | 2 | 13, 16 |
| Multi-table Joins (≥3) | 4 | 9, 13, 18, 20 |

## Business Role Coverage

| Role | Count | Query Numbers |
|------|-------|---------------|
| Executive/C-Level | 2 | 1, 19 |
| Manager | 5 | 2, 8, 9, 10, 18 |
| Analyst | 7 | 3, 5, 6, 11, 13, 14, 15, 20 |
| Operations | 3 | 7, 16, 17 |
| Finance | 2 | 4, 12 |

## Difficulty Distribution

| Difficulty | Count | Query Numbers |
|------------|-------|---------------|
| Basic | 7 | 1, 4, 6, 7, 8, 17, 19 |
| Intermediate | 9 | 2, 3, 9, 10, 11, 14, 16, 18, 20 |
| Advanced | 4 | 5, 12, 13, 15 |

---

## Notes

- All queries use SQLite 3.25+ syntax (window functions required for Q20).
- `"order"` is quoted in raw SQL because it is a SQL reserved word. SQLAlchemy
  emits the quoted form automatically; hand-written SQL must quote it.
- Queries adapt to other databases (PostgreSQL, MySQL) with minor edits —
  reserved-word quoting differs: `"order"` (SQLite/PostgreSQL) vs
  `` `order` `` (MySQL).
- "Today" in date arithmetic queries is hardcoded as `2026-06-01` (matches the
  generator's `TODAY` constant) for reproducibility — replace with `date('now')`
  in a production environment.
- Query 16 implements the rolling 14-day frequency-cap audit via a correlated
  self-join (since SQLite does not accept `INTERVAL` inside `RANGE`). The
  `julianday(t1) - julianday(t2) <= 14` filter IS the real production form —
  it is not a placeholder.
- Click definition is consistent across Q3, Q11, and Q18:
  `click = response_type IN ('click', 'convert')`. A `convert` response
  implies the customer clicked first (terminal-state response model).
- Q2 (Channel ROAS) uses spend-share weighting because `attributed_campaign_id`
  is at campaign granularity. True per-channel attribution would require a
  touchpoint-level last-touch chain.
