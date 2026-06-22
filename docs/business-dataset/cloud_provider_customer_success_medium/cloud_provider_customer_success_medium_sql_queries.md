# Cloud Provider - Customer Success Management — SQL Query Reference

> **Companion document:** `cloud_provider_customer_success_medium_er_document.md`
> **Database file:** `cloud_provider_customer_success_medium.sqlite`
> **All queries are SQLite 3.x compatible.** Reference "today" = `2026-06-20`.
> **Fictional company:** NimbusScale, Inc. (mid-market cloud infrastructure provider; PaaS + AI/ML inference)

---

## Overview

This document provides **20 business-oriented SQL queries** designed for the `cloud_provider_customer_success_medium` dataset. Each query addresses a practical question that a NimbusScale stakeholder (CSM, sales executive, analyst, CFO) might ask, suitable for AI Agent + Text-to-SQL project demos.

The queries are organized in two complementary ways:
- **By 5 business themes** (this document, "Business Theme Map" below) — answers "what can I learn from this dataset?"
- **By 20 sequential queries** (the [Query Index](#query-index) and [Query Details](#query-details) below) — the canonical reference ordering

---

## Business Glossary

Key terms used across the queries. Text-to-SQL Agents should treat these definitions as the canonical mapping between business language and the dataset's columns:

| Term | Definition | Implementation in this dataset |
|------|------------|--------------------------------|
| **CSM** | Customer Success Manager — owns customer health, renewal, and expansion | `csm` table; `customer.csm_id` FK |
| **Tier** | Account level (`Enterprise` / `Business` / `Pro` / `Basic`) | `account_tier` table; `customer.account_tier_id` |
| **Tier specialization** | Which tiers a CSM is qualified to serve | `csm.tier_specialization` ∈ {Enterprise, Mid-Market, SMB} |
| **Active customer** | Has at least one subscription not in {churned, expired} | `customer.is_active = 1` (derived) |
| **Health score** | Composite 0-100 metric; lower = higher churn risk | `health_score.overall_score` = 0.4·usage + 0.3·engagement + 0.3·support |
| **Health baseline** (internal) | Latent per-customer "health propensity" driving tickets and scores | Not persisted; influences `support_tickets_count` and sub-scores |
| **Low health** | Customer needs intervention | `overall_score < 60` |
| **At risk** | Churn-risk flag (composite) | Low health OR low usage trend OR pending renewal — see Q12 |
| **QBR** | Quarterly Business Review (a formal strategic meeting with the customer) | `interaction_log` where `interaction_type.name = 'QBR Meeting'` |
| **Committed spend** | Contractual monthly minimum | `subscription.monthly_committed_spend` |
| **Actual spend** | Real consumption-based spend | `usage_metrics.total_spend` (compute + storage + network + ai_ml) |
| **Overage** | Actual spend exceeds committed | `actual - committed > 0` |
| **Pending renewal** | Contract end date is imminent and the renewal decision is pending | `subscription.status = 'pending_renewal'` |
| **Churn** | Customer terminated subscription early | `subscription.status = 'churned'` |
| **Expansion opportunity** | Healthy customer with sustained usage growth — upsell target | High health + positive growth trend (see Q15 logic) |
| **AI/ML adopter** | Customer consuming AI/ML services in their most recent month | `usage_metrics.ai_ml_spend > 0` in their latest `month_year` |
| **Latest score (per-customer MAX)** | Each customer's most recent health snapshot | Correlated subquery: `score_date = (SELECT MAX(score_date) FROM health_score WHERE customer_id = hs.customer_id)` |

---

## Business Theme Map

The 20 queries cluster into 5 themes that mirror NimbusScale's CSM team activities:

### 🩺 Customer Health Monitoring

Validate the support-ticket ↔ health negative correlation, track AI/ML adoption across the base, and monitor sentiment trends in customer interactions.

| Query | Title | Difficulty |
|-------|-------|------------|
| Q11 | AI/ML service adoption rate | Basic |
| Q14 | Support-ticket vs. health-score correlation | Intermediate |
| Q18 | Customer sentiment trend analysis | Intermediate |

### 🔄 Renewal Risk Management

Identify renewal-risk customers (low health + impending contract end), generate the churn-risk report, surface contracts expiring in 30/60/90 days, and track QBR completion as a renewal-readiness signal.

| Query | Title | Difficulty |
|-------|-------|------------|
| Q3 | Low-health customers up for renewal | Intermediate |
| Q12 | Churn-risk customer identification | Advanced |
| Q17 | Contract expiry reminder | Basic |
| Q19 | Quarterly QBR completion status | Intermediate |

### 📈 Expansion Opportunity

Track per-customer spend trends and surface healthy, growing accounts as upsell candidates.

| Query | Title | Difficulty |
|-------|-------|------------|
| Q4 | Monthly spend trend per customer | Intermediate |
| Q15 | Expansion opportunity identification | Advanced |

### 👥 CSM Team Operations

Operational queries used by ops managers and CSM team leads — task throughput, work queues, workload balancing.

| Query | Title | Difficulty |
|-------|-------|------------|
| Q6 | CSM task completion rate | Basic |
| Q9 | High-priority open tasks | Basic |
| Q16 | CSM workload distribution | Intermediate |

### 📊 Portfolio Analytics & Executive Reporting

C-level / analyst / finance / customer-360 queries. Includes the customer 360 view used by CSMs before customer meetings.

| Query | Title | Difficulty |
|-------|-------|------------|
| Q1 | Customer count distribution by tier | Basic |
| Q2 | Customers with usage drop > 20% | Advanced |
| Q5 | Customer spend ranking by region | Intermediate |
| Q7 | Customers with the largest health-score swings | Advanced |
| Q8 | Enterprise customer average-spend analysis | Intermediate |
| Q10 | Customer interaction frequency analysis | Intermediate |
| Q13 | Industry-wise customer distribution and spend | Basic |
| Q20 | Customer 360 view | Advanced |

---

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | Customer count distribution by tier | Executive | Aggregation | Basic |
| 2 | Customers with usage drop > 20% | CSM Manager | Window function | Advanced |
| 3 | Low-health customers up for renewal | CSM Manager | Join | Intermediate |
| 4 | Monthly spend trend per customer | Analyst | Window function | Intermediate |
| 5 | Customer spend ranking by region | Executive | Aggregation+Join | Intermediate |
| 6 | CSM task completion rate | Operations | Aggregation | Basic |
| 7 | Customers with the largest health-score swings | CSM Manager | Window function | Advanced |
| 8 | Enterprise customer average-spend analysis | Finance | CTE+Aggregation | Intermediate |
| 9 | High-priority open tasks | Operations | Join | Basic |
| 10 | Customer interaction frequency analysis | Analyst | Aggregation+Date | Intermediate |
| 11 | AI/ML service adoption rate | Executive | CTE+Aggregation | Basic |
| 12 | Churn-risk customer identification | CSM Manager | CTE+Join | Advanced |
| 13 | Industry-wise customer distribution and spend | Analyst | Aggregation | Basic |
| 14 | Support-ticket vs. health-score correlation | Analyst | CTE+Aggregation | Intermediate |
| 15 | Expansion opportunity identification | CSM Manager | CTE+Window | Advanced |
| 16 | CSM workload distribution | Operations | CTE+Join | Intermediate |
| 17 | Contract expiry reminder | Operations | Date range | Basic |
| 18 | Customer sentiment trend analysis | Analyst | Aggregation+Date | Intermediate |
| 19 | Quarterly QBR completion status | Operations | Join+Date | Intermediate |
| 20 | Customer 360 view | CSM | CTE+Multi-join | Advanced |

---

## Query Details

### Query 1: Customer count distribution by tier

**Business Context:**
At the quarterly business review, the VP of Sales needs to understand the composition of the current customer portfolio. They want to know the count and proportion of customers across each tier (Enterprise, Business, Pro, Basic), to assess whether acquisition strategy needs adjustment or whether upsell initiatives should be strengthened for a specific tier.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Executive / C-Level

```sql
SELECT
    t.name AS tier_name,
    COUNT(c.id) AS customer_count,
    ROUND(COUNT(c.id) * 100.0 / SUM(COUNT(c.id)) OVER(), 2) AS percentage
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
WHERE c.is_active = 1
GROUP BY t.id, t.name
ORDER BY t.monthly_min_spend DESC;
```

**Expected Result:**
Returns 4 rows, showing the active customer count per tier. Enterprise ~15%, Business ~30%, Pro ~35%, Basic ~20%. A handful of customers whose subscriptions are all churned will be filtered out by `is_active=0`.

---

### Query 2: Customers with usage drop > 20%

**Business Context:**
At the Monday morning standup, the CSM team lead needs to identify customers whose usage dropped significantly last week. A drop in usage is often an early signal of churn. They need a quick list of "customers whose last-month usage dropped more than 20% versus the prior month" so they can route the team's priority follow-ups.

**Category:** Window function
**Difficulty:** Advanced
**Business Role:** CSM Manager

```sql
WITH monthly_changes AS (
    SELECT
        customer_id,
        month_year,
        total_spend,
        LAG(total_spend) OVER (PARTITION BY customer_id ORDER BY month_year) AS prev_month_spend
    FROM usage_metrics
)
SELECT
    c.id AS customer_id,
    c.company_name,
    csm.name AS csm_name,
    t.name AS tier,
    mc.month_year,
    ROUND(mc.prev_month_spend, 2) AS prev_spend,
    ROUND(mc.total_spend, 2) AS current_spend,
    ROUND((mc.total_spend - mc.prev_month_spend) / NULLIF(mc.prev_month_spend, 0) * 100, 2) AS change_pct
FROM monthly_changes mc
JOIN customer c ON mc.customer_id = c.id
JOIN csm ON c.csm_id = csm.id
JOIN account_tier t ON c.account_tier_id = t.id
WHERE mc.prev_month_spend IS NOT NULL
  AND mc.prev_month_spend > 0
  AND (mc.total_spend - mc.prev_month_spend) / NULLIF(mc.prev_month_spend, 0) < -0.20
ORDER BY change_pct ASC
LIMIT 20;
```

**Expected Result:**
Returns the customers with the steepest usage declines, sorted by percent drop. For example, a customer whose previous month was $50,000 and this month is $35,000 (down 30%) needs immediate attention. `NULLIF` prevents divide-by-zero from raising an error.

---

### Query 3: Low-health customers up for renewal

**Business Context:**
Early each month, the Director of Customer Success needs to identify "customers whose contract expires within 90 days and whose health score is below 60". These customers carry the highest renewal risk and require an immediate executive visit or a tailored retention plan.

**Category:** Join
**Difficulty:** Intermediate
**Business Role:** CSM Manager

```sql
SELECT
    c.id AS customer_id,
    c.company_name,
    csm.name AS csm_name,
    t.name AS tier,
    s.contract_end_date,
    JULIANDAY(s.contract_end_date) - JULIANDAY('now') AS days_to_renewal,
    s.monthly_committed_spend,
    hs.overall_score AS health_score,
    hs.notes AS health_notes
FROM customer c
JOIN subscription s ON c.id = s.customer_id
JOIN csm ON c.csm_id = csm.id
JOIN account_tier t ON c.account_tier_id = t.id
JOIN health_score hs ON c.id = hs.customer_id
WHERE s.status = 'pending_renewal'
  AND s.contract_end_date BETWEEN DATE('now') AND DATE('now', '+90 days')
  AND hs.score_date = (SELECT MAX(score_date) FROM health_score WHERE customer_id = c.id)
  AND hs.overall_score < 60
ORDER BY s.contract_end_date ASC, hs.overall_score ASC;
```

**Expected Result:**
Returns high-risk renewal customers. Each customer uses their own latest score (per-customer MAX).

---

### Query 4: Monthly spend trend per customer

**Business Context:**
A finance analyst preparing a quarterly revenue forecast needs to inspect the monthly spend trend for a specific large customer over the past 6 months. They want to see month-over-month spend and growth rate to judge revenue stability or downward risk, and adjust the revenue model accordingly.

**Category:** Window function
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    c.company_name,
    um.month_year,
    ROUND(um.compute_spend, 2) AS compute,
    ROUND(um.storage_spend, 2) AS storage,
    ROUND(um.ai_ml_spend, 2) AS ai_ml,
    ROUND(um.total_spend, 2) AS total,
    ROUND(
        (um.total_spend - LAG(um.total_spend) OVER (PARTITION BY c.id ORDER BY um.month_year))
        / NULLIF(LAG(um.total_spend) OVER (PARTITION BY c.id ORDER BY um.month_year), 0) * 100,
    2) AS mom_growth_pct
FROM usage_metrics um
JOIN customer c ON um.customer_id = c.id
WHERE c.id = 51  -- replace with any customer ID (example: an Enterprise customer)
ORDER BY um.month_year;
```

**Expected Result:**
Returns the customer's spend detail and month-over-month growth rate over 6 months (or fewer, depending on created_at). `NULLIF` protects the first month from divide-by-zero.

---

### Query 5: Customer spend ranking by region

**Business Context:**
When setting next quarter's sales targets, the Regional Sales Director needs to understand the customer count and total spend per AWS region over the trailing 6 months. This helps identify high-growth regions (e.g., APAC) and regions needing reinforcement, so sales resources and marketing budget can be allocated appropriately.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Executive

```sql
SELECT
    r.code AS region_code,
    r.name AS region_name,
    r.continent,
    COUNT(DISTINCT c.id) AS customer_count,
    ROUND(SUM(um.total_spend), 2) AS total_spend_6m,
    ROUND(AVG(um.total_spend), 2) AS avg_monthly_spend_per_record
FROM region r
JOIN customer c ON r.id = c.primary_region_id
JOIN usage_metrics um ON c.id = um.customer_id
WHERE c.is_active = 1
  AND um.month_year >= DATE('now', '-6 months', 'start of month')
GROUP BY r.id, r.code, r.name, r.continent
ORDER BY total_spend_6m DESC;
```

**Expected Result:**
Returns the customer count and spend totals for each region over the trailing 6 months. us-east-1 typically has the most customers; APAC regions may show fast growth.

---

### Query 6: CSM task completion rate

**Business Context:**
The Operations Manager reports CSM team task progress to the VP weekly. They need counts of tasks in each status (open, in_progress, completed, cancelled) and a completion rate, to assess team execution and whether the workload is appropriate.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    status,
    COUNT(*) AS task_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS percentage
FROM csm_task
GROUP BY status
ORDER BY
    CASE status
        WHEN 'completed' THEN 1
        WHEN 'in_progress' THEN 2
        WHEN 'open' THEN 3
        WHEN 'cancelled' THEN 4
    END;
```

**Expected Result:**
Returns 4 rows. Ideally, completed should reach 40%+; an excessive backlog in open/in_progress may signal the need for more headcount.

---

### Query 7: Customers with the largest health-score swings

**Business Context:**
At the weekly recurring meeting, the CSM team identifies customers whose health score has changed the most. Customers whose health has dropped sharply need urgent intervention; those whose health has spiked upward may be expansion candidates.

**Category:** Window function
**Difficulty:** Advanced
**Business Role:** CSM Manager

```sql
WITH score_changes AS (
    SELECT
        customer_id,
        score_date,
        overall_score,
        LAG(overall_score) OVER (PARTITION BY customer_id ORDER BY score_date) AS prev_score
    FROM health_score
)
SELECT
    c.id AS customer_id,
    c.company_name,
    csm.name AS csm_name,
    t.name AS tier,
    sc.score_date,
    sc.prev_score,
    sc.overall_score AS current_score,
    sc.overall_score - sc.prev_score AS score_change
FROM score_changes sc
JOIN customer c ON sc.customer_id = c.id
JOIN csm ON c.csm_id = csm.id
JOIN account_tier t ON c.account_tier_id = t.id
WHERE sc.prev_score IS NOT NULL
ORDER BY ABS(sc.overall_score - sc.prev_score) DESC
LIMIT 15;
```

**Expected Result:**
Returns the customers with the most significant health-score changes.

---

### Query 8: Enterprise customer average-spend analysis

**Business Context:**
When preparing the board update, the CFO needs to compare actual spend vs. committed spend for the Enterprise customer cohort (the highest-value segment).

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** Finance

```sql
WITH usage_summary AS (
    SELECT customer_id,
           AVG(total_spend) AS avg_actual_spend,
           COUNT(*) AS months_data
    FROM usage_metrics
    GROUP BY customer_id
),
active_sub AS (
    -- A customer may hold multiple active subscriptions; SUM gives the total committed across all contracts
    -- (avg_actual_spend comes from usage_metrics which already covers all the customer's services, so the denominator must be SUM, not MAX)
    SELECT customer_id,
           SUM(monthly_committed_spend) AS committed
    FROM subscription
    WHERE status = 'active'
    GROUP BY customer_id
)
SELECT
    c.company_name,
    ROUND(asub.committed, 2) AS committed,
    ROUND(us.avg_actual_spend, 2) AS avg_actual_spend,
    ROUND(us.avg_actual_spend - asub.committed, 2) AS overage,
    ROUND((us.avg_actual_spend / NULLIF(asub.committed, 0) - 1) * 100, 2) AS overage_pct,
    us.months_data
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
JOIN usage_summary us ON c.id = us.customer_id
JOIN active_sub asub ON c.id = asub.customer_id
WHERE t.name = 'Enterprise'
  AND c.is_active = 1
ORDER BY avg_actual_spend DESC;
```

**Expected Result:**
One row per Enterprise customer (the subscription × usage_metrics fan-out is avoided by pre-aggregating each side in its own CTE); a positive `overage_pct` indicates actual spend exceeded the commitment.

---

### Query 9: High-priority open tasks

**Business Context:**
Every morning, the CSM team lead checks which high or critical priority tasks remain open. These tasks typically involve urgent matters for important customers; delays can lead to churn or escalations.

**Category:** Join
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    task.id AS task_id,
    c.company_name,
    csm.name AS csm_name,
    task.task_type,
    task.title,
    task.priority,
    task.status,
    task.due_date,
    JULIANDAY(task.due_date) - JULIANDAY('now') AS days_until_due
FROM csm_task task
JOIN customer c ON task.customer_id = c.id
JOIN csm ON c.csm_id = csm.id
WHERE task.priority IN ('high', 'critical')
  AND task.status IN ('open', 'in_progress')
ORDER BY
    CASE task.priority WHEN 'critical' THEN 1 ELSE 2 END,
    task.due_date ASC;
```

**Expected Result:**
Returns all high/critical priority open tasks, ordered by urgency and due date. A negative `days_until_due` indicates the task is overdue.

---

### Query 10: Customer interaction frequency analysis

**Business Context:**
A CS Operations Analyst evaluating team efficiency needs to understand the interaction frequency per customer. Too few interactions can make customers feel ignored; too many may indicate the customer has unresolved issues.

**Category:** Aggregation + Date
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    c.company_name,
    t.name AS tier,
    COUNT(il.id) AS interaction_count,
    ROUND(COUNT(il.id) * 30.0 / 90, 2) AS monthly_avg,
    SUM(CASE WHEN il.sentiment = 'positive' THEN 1 ELSE 0 END) AS positive_count,
    SUM(CASE WHEN il.sentiment = 'negative' THEN 1 ELSE 0 END) AS negative_count,
    MAX(il.interaction_date) AS last_interaction
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
LEFT JOIN interaction_log il ON c.id = il.customer_id
    AND il.interaction_date >= DATE('now', '-90 days')
WHERE c.is_active = 1
GROUP BY c.id, c.company_name, t.name
ORDER BY interaction_count DESC;
```

**Expected Result:**
Returns the trailing-90-day interaction stats for each active customer. Enterprise customers typically average 3-5 interactions per month.

---

### Query 11: AI/ML service adoption rate

**Business Context:**
The VP of Product wants to understand AI/ML adoption across the customer base, to gauge the AI portfolio's market reception and identify customers not yet using AI services as potential targets.

**Category:** CTE + Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
WITH latest_usage AS (
    -- per-customer MAX: take each customer's own latest usage month
    SELECT
        um.customer_id,
        um.total_spend,
        um.ai_ml_spend,
        CASE WHEN um.ai_ml_spend > 0 THEN 'AI/ML Adopter' ELSE 'Non-AI/ML' END AS segment
    FROM usage_metrics um
    WHERE um.month_year = (
        SELECT MAX(month_year) FROM usage_metrics WHERE customer_id = um.customer_id
    )
)
SELECT
    segment,
    COUNT(DISTINCT customer_id) AS customer_count,
    ROUND(AVG(total_spend), 2) AS avg_total_spend,
    ROUND(AVG(ai_ml_spend), 2) AS avg_ai_ml_spend
FROM latest_usage
GROUP BY segment
ORDER BY customer_count DESC;
```

**Expected Result:**
Returns 2 rows: "AI/ML Adopter" and "Non-AI/ML". The former is ~60% (per generator config), and its `avg_total_spend` is typically higher, confirming the cross-sell value.

---

### Query 12: Churn-risk customer identification

**Business Context:**
At month-end, the Director of Customer Success produces the "churn risk report". The report combines several signals — low health, declining usage, many support tickets, upcoming renewal — to surface the customers most likely to churn.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** CSM Manager

```sql
WITH latest_health AS (
    -- per-customer latest score (correlated subquery against the same customer's history)
    SELECT hs.customer_id, hs.overall_score
    FROM health_score hs
    WHERE hs.score_date = (
        SELECT MAX(score_date) FROM health_score WHERE customer_id = hs.customer_id
    )
),
usage_trend AS (
    SELECT
        customer_id,
        SUM(total_spend) AS recent_spend,
        AVG(support_tickets_count) AS avg_tickets
    FROM usage_metrics
    WHERE month_year >= DATE('now', '-3 months', 'start of month')
    GROUP BY customer_id
),
pending_renewals AS (
    SELECT customer_id, MIN(contract_end_date) AS renewal_date
    FROM subscription
    WHERE status = 'pending_renewal'
    GROUP BY customer_id
)
SELECT
    c.id AS customer_id,
    c.company_name,
    t.name AS tier,
    csm.name AS csm_name,
    lh.overall_score AS health_score,
    ROUND(ut.recent_spend, 2) AS recent_3m_spend,
    ROUND(ut.avg_tickets, 1) AS avg_monthly_tickets,
    pr.renewal_date,
    CASE
        WHEN lh.overall_score < 50 AND ut.avg_tickets > 5 AND pr.renewal_date IS NOT NULL THEN 'Critical'
        WHEN lh.overall_score < 60 AND (ut.avg_tickets > 3 OR pr.renewal_date IS NOT NULL) THEN 'High'
        WHEN lh.overall_score < 70 THEN 'Medium'
        ELSE 'Low'
    END AS risk_level
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
JOIN csm ON c.csm_id = csm.id
LEFT JOIN latest_health lh ON c.id = lh.customer_id
LEFT JOIN usage_trend ut ON c.id = ut.customer_id
LEFT JOIN pending_renewals pr ON c.id = pr.customer_id
WHERE c.is_active = 1
  AND (lh.overall_score < 70 OR pr.renewal_date IS NOT NULL)
ORDER BY
    CASE
        WHEN lh.overall_score < 50 AND ut.avg_tickets > 5 AND pr.renewal_date IS NOT NULL THEN 1
        WHEN lh.overall_score < 60 THEN 2
        ELSE 3
    END,
    lh.overall_score ASC;
```

**Expected Result:**
All active churn-risk customers, ordered by risk level. "Critical" → immediate visit, "High" → follow up this week.

---

### Query 13: Industry-wise customer distribution and spend

**Business Context:**
While preparing the annual market report, a Market Strategy Analyst needs the customer breakdown by industry. Which industries have the most customers? Which industries have the highest spend?

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    c.industry,
    COUNT(DISTINCT c.id) AS customer_count,
    ROUND(SUM(um.total_spend), 2) AS total_spend_6m,
    ROUND(AVG(um.total_spend), 2) AS avg_monthly_spend_per_record,
    ROUND(SUM(um.ai_ml_spend) / NULLIF(SUM(um.total_spend), 0) * 100, 2) AS ai_ml_pct
FROM customer c
JOIN usage_metrics um ON c.id = um.customer_id
WHERE c.is_active = 1
  AND um.month_year >= DATE('now', '-6 months', 'start of month')
GROUP BY c.industry
ORDER BY total_spend_6m DESC;
```

**Expected Result:**
Returns the customer count and spend totals per industry over the trailing 6 months. Technology / Financial Services typically lead in spend.

---

### Query 14: Support-ticket vs. health-score correlation

**Business Context:**
The Support Operations Manager wants to validate the hypothesis: is ticket volume inversely correlated with customer health? If the correlation is strong, ticket count can be incorporated into the health model.

**Category:** CTE + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH recent_metrics AS (
    SELECT
        customer_id,
        AVG(support_tickets_count) AS avg_tickets
    FROM usage_metrics
    WHERE month_year >= DATE('now', '-3 months', 'start of month')
    GROUP BY customer_id
),
latest_health AS (
    SELECT hs.customer_id, hs.overall_score
    FROM health_score hs
    WHERE hs.score_date = (
        SELECT MAX(score_date) FROM health_score WHERE customer_id = hs.customer_id
    )
)
SELECT
    CASE
        WHEN rm.avg_tickets < 2 THEN '0-2 tickets'
        WHEN rm.avg_tickets < 5 THEN '2-5 tickets'
        ELSE '5+ tickets'
    END AS ticket_range,
    COUNT(*) AS customer_count,
    ROUND(AVG(lh.overall_score), 1) AS avg_health_score,
    MIN(lh.overall_score) AS min_health_score,
    MAX(lh.overall_score) AS max_health_score
FROM recent_metrics rm
JOIN latest_health lh ON rm.customer_id = lh.customer_id
GROUP BY ticket_range
ORDER BY avg_health_score DESC;
```

**Expected Result:**
The "0-2 tickets" bucket averages ~85+ health, while "5+ tickets" averages ~55-60, validating the hypothesis. The generator drives `support_tickets_count` inversely from each customer's latent health baseline, so the correlation shows up as a real data signal rather than coincidence.

---

### Query 15: Expansion opportunity identification

**Business Context:**
Each quarter the Sales Director needs to identify customers with expansion potential: sustained usage growth, high health, broad service adoption, and recent positive interactions.

**Category:** CTE + Window function
**Difficulty:** Advanced
**Business Role:** CSM Manager

```sql
WITH usage_growth AS (
    SELECT
        customer_id,
        total_spend,
        LAG(total_spend) OVER (PARTITION BY customer_id ORDER BY month_year) AS prev_spend,
        month_year
    FROM usage_metrics
),
growth_rate AS (
    SELECT
        customer_id,
        AVG((total_spend - prev_spend) / NULLIF(prev_spend, 0)) AS avg_growth_rate
    FROM usage_growth
    WHERE prev_spend IS NOT NULL AND prev_spend > 0
    GROUP BY customer_id
),
latest_health AS (
    SELECT hs.customer_id, hs.overall_score
    FROM health_score hs
    WHERE hs.score_date = (
        SELECT MAX(score_date) FROM health_score WHERE customer_id = hs.customer_id
    )
),
latest_metrics AS (
    SELECT um.customer_id, um.active_services_count, um.ai_ml_spend
    FROM usage_metrics um
    WHERE um.month_year = (
        SELECT MAX(month_year) FROM usage_metrics WHERE customer_id = um.customer_id
    )
)
SELECT
    c.id AS customer_id,
    c.company_name,
    t.name AS tier,
    csm.name AS csm_name,
    lh.overall_score AS health_score,
    ROUND(gr.avg_growth_rate * 100, 2) AS avg_growth_pct,
    lm.active_services_count,
    ROUND(lm.ai_ml_spend, 2) AS ai_ml_spend,
    CASE
        WHEN lh.overall_score >= 80 AND gr.avg_growth_rate > 0.1 THEN 'Hot'
        WHEN lh.overall_score >= 70 AND gr.avg_growth_rate > 0.05 THEN 'Warm'
        ELSE 'Potential'
    END AS opportunity_tier
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
JOIN csm ON c.csm_id = csm.id
JOIN growth_rate gr ON c.id = gr.customer_id
JOIN latest_health lh ON c.id = lh.customer_id
JOIN latest_metrics lm ON c.id = lm.customer_id
WHERE c.is_active = 1
  AND gr.avg_growth_rate > 0
  AND lh.overall_score >= 65
ORDER BY
    CASE
        WHEN lh.overall_score >= 80 AND gr.avg_growth_rate > 0.1 THEN 1
        WHEN lh.overall_score >= 70 AND gr.avg_growth_rate > 0.05 THEN 2
        ELSE 3
    END,
    gr.avg_growth_rate DESC
LIMIT 20;
```

**Expected Result:**
Returns the customers with the highest expansion potential, ranked by opportunity heat. `NULLIF` handles first-month nulls; `per-customer MAX` handles customer-level latest data.

---

### Query 16: CSM workload distribution

**Business Context:**
When planning headcount, the Director of Operations needs to understand each CSM's customer count, portfolio quality, and workload. Each CSM has a `tier_specialization`, which can be used to assess whether specialization load is balanced.

**Category:** CTE + Join
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
WITH portfolio AS (
    SELECT customer_id, SUM(total_spend) AS portfolio_spend
    FROM usage_metrics
    WHERE month_year >= DATE('now', '-6 months', 'start of month')
    GROUP BY customer_id
),
task_summary AS (
    SELECT customer_id, COUNT(*) AS open_tasks
    FROM csm_task
    WHERE status IN ('open', 'in_progress')
    GROUP BY customer_id
)
SELECT
    csm.name AS csm_name,
    csm.tier_specialization,
    COUNT(DISTINCT c.id) AS customer_count,
    SUM(CASE WHEN t.name = 'Enterprise' THEN 1 ELSE 0 END) AS enterprise_count,
    SUM(CASE WHEN t.name = 'Business' THEN 1 ELSE 0 END) AS business_count,
    SUM(CASE WHEN t.name = 'Pro' THEN 1 ELSE 0 END) AS pro_count,
    SUM(CASE WHEN t.name = 'Basic' THEN 1 ELSE 0 END) AS basic_count,
    ROUND(COALESCE(SUM(p.portfolio_spend), 0), 2) AS total_portfolio_spend_6m,
    COALESCE(SUM(ts.open_tasks), 0) AS open_tasks
FROM csm
LEFT JOIN customer c ON c.csm_id = csm.id AND c.is_active = 1
LEFT JOIN account_tier t ON c.account_tier_id = t.id
LEFT JOIN portfolio p ON c.id = p.customer_id
LEFT JOIN task_summary ts ON c.id = ts.customer_id
WHERE csm.is_active = 1
GROUP BY csm.id, csm.name, csm.tier_specialization
ORDER BY csm.tier_specialization, total_portfolio_spend_6m DESC;
```

**Expected Result:**
Outputs each CSM's portfolio composition, 6-month portfolio spend, and currently open tasks. Enterprise CSMs typically handle 4-7 high-value customers; SMB CSMs handle 10-13 Pro/Basic customers. Pre-aggregating each side (`portfolio`, `task_summary`) in its own CTE prevents the usage × csm_task fan-out that would otherwise inflate `portfolio_spend` by the task count.

---

### Query 17: Contract expiry reminder

**Business Context:**
Each week, Finance and Legal need to know which contracts expire in the next 30/60/90 days so they can prepare renewal documents and legal review.

**Category:** Date range
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    c.company_name,
    t.name AS tier,
    csm.name AS csm_name,
    s.contract_end_date,
    JULIANDAY(s.contract_end_date) - JULIANDAY('now') AS days_remaining,
    CASE
        WHEN JULIANDAY(s.contract_end_date) - JULIANDAY('now') <= 30 THEN 'Within 30 days'
        WHEN JULIANDAY(s.contract_end_date) - JULIANDAY('now') <= 60 THEN '30-60 days'
        ELSE '60-90 days'
    END AS urgency,
    s.monthly_committed_spend,
    s.auto_renewal
FROM subscription s
JOIN customer c ON s.customer_id = c.id
JOIN csm ON c.csm_id = csm.id
JOIN account_tier t ON c.account_tier_id = t.id
WHERE s.contract_end_date BETWEEN DATE('now') AND DATE('now', '+90 days')
  AND s.status NOT IN ('churned', 'expired')
ORDER BY s.contract_end_date ASC;
```

**Expected Result:**
Returns contracts expiring within 90 days, bucketed by urgency. Those with `auto_renewal = FALSE` need extra attention.

---

### Query 18: Customer sentiment trend analysis

**Business Context:**
The Customer Experience Manager wants to track overall sentiment trends. By analyzing sentiment labels (positive/neutral/negative) in interaction records, satisfaction shifts can be assessed.

**Category:** Aggregation + Date
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    strftime('%Y-%m', il.interaction_date) AS month,
    COUNT(*) AS total_interactions,
    SUM(CASE WHEN il.sentiment = 'positive' THEN 1 ELSE 0 END) AS positive,
    SUM(CASE WHEN il.sentiment = 'neutral' THEN 1 ELSE 0 END) AS neutral,
    SUM(CASE WHEN il.sentiment = 'negative' THEN 1 ELSE 0 END) AS negative,
    ROUND(SUM(CASE WHEN il.sentiment = 'positive' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS positive_pct,
    ROUND(SUM(CASE WHEN il.sentiment = 'negative' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS negative_pct
FROM interaction_log il
GROUP BY strftime('%Y-%m', il.interaction_date)
ORDER BY month DESC
LIMIT 6;
```

**Expected Result:**
Returns sentiment distribution over the last 6 months. `positive_pct` 40%+ is healthy.

---

### Query 19: Quarterly QBR completion status

**Business Context:**
The VP of Customer Success requires that every Enterprise and Business customer have at least one QBR (Quarterly Business Review) per quarter. Operations needs to check QBR completion over the trailing 90 days.

**Category:** Join + Date
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
-- Note: "trailing 90 days" is used as a simple approximation for "this quarter"
-- (SQLite quarter-boundary math is awkward; this simplification is acceptable for the demo)
WITH recent_qbrs AS (
    SELECT
        il.customer_id,
        COUNT(*) AS qbr_count,
        MAX(il.interaction_date) AS last_qbr_date
    FROM interaction_log il
    JOIN interaction_type it ON il.interaction_type_id = it.id
    WHERE it.name = 'QBR Meeting'
      AND il.interaction_date >= DATE('now', '-90 days')
    GROUP BY il.customer_id
)
SELECT
    c.company_name,
    t.name AS tier,
    csm.name AS csm_name,
    COALESCE(q.qbr_count, 0) AS qbr_last_90d,
    q.last_qbr_date,
    CASE
        WHEN q.qbr_count > 0 THEN 'Completed'
        ELSE 'Not Scheduled'
    END AS qbr_status
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
JOIN csm ON c.csm_id = csm.id
LEFT JOIN recent_qbrs q ON c.id = q.customer_id
WHERE c.is_active = 1
  AND t.name IN ('Enterprise', 'Business')
ORDER BY
    CASE WHEN q.qbr_count > 0 THEN 1 ELSE 0 END,
    t.monthly_min_spend DESC;
```

**Expected Result:**
Returns all active Enterprise/Business customers requiring a QBR and their completion status. "Not Scheduled" entries need to be scheduled immediately.

---

### Query 20: Customer 360 view

**Business Context:**
Before meeting with a customer, a CSM needs a quick overview of the account: basic info, spend trends, health, recent interactions, open tasks — a "one-page" customer profile.

**Category:** CTE + Multi-join
**Difficulty:** Advanced
**Business Role:** CSM

```sql
WITH latest_usage AS (
    SELECT um.customer_id, um.total_spend AS latest_spend, um.compute_spend, um.storage_spend, um.ai_ml_spend, um.active_services_count
    FROM usage_metrics um
    WHERE um.month_year = (
        SELECT MAX(month_year) FROM usage_metrics WHERE customer_id = um.customer_id
    )
),
usage_trend AS (
    SELECT customer_id,
           AVG(total_spend) AS avg_6m_spend,
           SUM(total_spend) AS total_6m_spend
    FROM usage_metrics
    WHERE month_year >= DATE('now', '-6 months', 'start of month')
    GROUP BY customer_id
),
latest_health AS (
    SELECT hs.customer_id, hs.overall_score, hs.usage_score, hs.engagement_score, hs.support_score, hs.notes
    FROM health_score hs
    WHERE hs.score_date = (
        SELECT MAX(score_date) FROM health_score WHERE customer_id = hs.customer_id
    )
),
recent_interactions AS (
    SELECT customer_id, COUNT(*) AS interaction_count_90d, MAX(interaction_date) AS last_interaction
    FROM interaction_log
    WHERE interaction_date >= DATE('now', '-90 days')
    GROUP BY customer_id
),
open_tasks AS (
    SELECT customer_id, COUNT(*) AS open_task_count, MIN(due_date) AS nearest_due_date
    FROM csm_task
    WHERE status IN ('open', 'in_progress')
    GROUP BY customer_id
),
active_sub AS (
    -- Aggregate all of the customer's active subscriptions: SUM monthly committed spend, MIN contract end date (prioritize earliest expiry)
    SELECT customer_id,
           SUM(monthly_committed_spend) AS monthly_committed_spend,
           MIN(contract_end_date) AS contract_end_date,
           MAX(status) AS status
    FROM subscription
    WHERE status = 'active'
    GROUP BY customer_id
)
SELECT
    c.id AS customer_id,
    c.company_name,
    c.industry,
    c.employee_count,
    t.name AS tier,
    r.name AS primary_region,
    csm.name AS csm_name,
    c.created_at AS customer_since,
    asub.contract_end_date,
    asub.monthly_committed_spend,
    asub.status AS subscription_status,
    ROUND(lu.latest_spend, 2) AS latest_month_spend,
    ROUND(ut.avg_6m_spend, 2) AS avg_monthly_spend_6m,
    lu.active_services_count,
    ROUND(lu.ai_ml_spend, 2) AS ai_ml_spend,
    lh.overall_score AS health_score,
    lh.usage_score,
    lh.engagement_score,
    lh.support_score,
    lh.notes AS health_notes,
    COALESCE(ri.interaction_count_90d, 0) AS interactions_90d,
    ri.last_interaction,
    COALESCE(ot.open_task_count, 0) AS open_tasks,
    ot.nearest_due_date AS next_task_due
FROM customer c
JOIN account_tier t ON c.account_tier_id = t.id
JOIN region r ON c.primary_region_id = r.id
JOIN csm ON c.csm_id = csm.id
LEFT JOIN active_sub asub ON c.id = asub.customer_id
LEFT JOIN latest_usage lu ON c.id = lu.customer_id
LEFT JOIN usage_trend ut ON c.id = ut.customer_id
LEFT JOIN latest_health lh ON c.id = lh.customer_id
LEFT JOIN recent_interactions ri ON c.id = ri.customer_id
LEFT JOIN open_tasks ot ON c.id = ot.customer_id
WHERE c.id = 51  -- replace with target customer ID (example: an Enterprise customer)
LIMIT 1;
```

**Expected Result:**
Returns the full profile of the specified customer (a single row, since `active_sub` has been aggregated via subquery). A CSM can absorb the full picture in 30 seconds.

---

## Query Category Summary

| Category | Count | Query IDs |
|----------|-------|-----------|
| Aggregation | 5 | 1, 6, 11, 13, 14 |
| Joins | 5 | 3, 5, 9, 17, 19 |
| Window functions | 4 | 2, 4, 7, 15 |
| Date/time analysis | 3 | 10, 17, 18 |
| CTE composite queries | 7 | 8, 11, 12, 14, 15, 16, 20 |

## Business Role Coverage

| Role | Count | Query IDs |
|------|-------|-----------|
| Executive / C-Level | 3 | 1, 5, 11 |
| CSM Manager | 5 | 2, 3, 7, 12, 15 |
| Analyst | 5 | 4, 10, 13, 14, 18 |
| Operations | 5 | 6, 9, 16, 17, 19 |
| Finance | 1 | 8 |
| CSM | 1 | 20 |

## Difficulty Distribution

| Difficulty | Count | Query IDs |
|------------|-------|-----------|
| Basic | 6 | 1, 6, 9, 11, 13, 17 |
| Intermediate | 9 | 3, 4, 5, 8, 10, 14, 16, 18, 19 |
| Advanced | 5 | 2, 7, 12, 15, 20 |

---

## Notes

- All queries use SQLite 3.x syntax
- Date functions (JULIANDAY, strftime) are SQLite-specific; other databases require replacements
- Customer IDs in Queries 4 / 20 can be replaced with real targets
- Query 11 uses a CTE to label rows up front so the outer GROUP BY can split into two segments cleanly
- Queries 8 / 16 / 20 use CTEs to pre-aggregate each side of the join, avoiding subscription/csm_task fan-out
- Queries 3 / 12 / 14 / 15 / 20 uniformly use per-customer MAX (correlated subquery) for the latest score, so customers whose latest score date differs from the global max are not dropped
