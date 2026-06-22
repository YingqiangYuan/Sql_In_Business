# Property & Casualty — Commercial Underwriting SQL Query Reference

> Companion document: `property_casualty_commercial_underwriting_high_er_document.md`
> All queries are compatible with SQLite 3.x. Reference "today" = `2026-06-21`
> Database file: `property_casualty_commercial_underwriting_high.sqlite`

## Overview

This document provides **50 SQL queries** that comprehensively cover the data needs of the InsightUnderwriter AI Agent across scenarios such as renewal decisions, claims analysis, and risk identification.

Every query is paired with a **Business Context** section explaining **who would ask this question, under what circumstances, and what decision they are trying to make**. Even readers without an insurance background can use this context to understand the core operating logic of the business.

Following the BI blueprint in Section 15 of the ER document, queries are split into two categories:

| Category | Count | Style | Purpose |
|----------|-------|-------|---------|
| **Dashboard-style** (D1–D15) | 15 (30%) | Snapshot-oriented, aggregation-heavy, fixed metrics | Each query backs one L2/L3 dashboard widget |
| **Business-question style** (B1–B35) | 35 (70%) | Diverse, exploratory | Each query answers one independent ad-hoc analytical question |

## Query Index

### Dashboard-style (D1–D15)

| # | Title | Dashboard | Role | Category | Difficulty |
|---|-------|-----------|------|----------|------------|
| D1 | Monthly company-level Loss Ratio trend | CFO quarterly P&L | CFO/CEO | CTE + time bucketing | Intermediate |
| D2 | Renewal retention & attrition analysis | Renewal health | VP Underwriting | Pivot aggregation | Intermediate |
| D3 | Broker channel contribution analysis | Channel contribution | Director of Distribution | Multi-table JOIN + aggregation | Intermediate |
| D4 | Renewal-expiration calendar (next 60 days) | Renewal pipeline | Underwriting Manager | Date filter | Basic |
| D5 | High-risk claim alert (repeated reserve hikes) | Claims alert | Claims Manager | Aggregation + HAVING | Intermediate |
| D6 | Underwriter monthly quota attainment | Underwriter productivity | Underwriting Manager | Aggregation + JOIN | Intermediate |
| D7 | Past-due customer alert | Finance alert | Finance Manager | Aggregation + JOIN | Intermediate |
| D8 | Inspection remediation overdue list | Loss-control tracking | Risk-Control Manager | Date arithmetic | Basic |
| D9 | Fraud-signal heatmap (per company) | Anti-fraud monitoring | Anti-fraud Analyst | RAG aggregation | Intermediate |
| D10 | Comprehensive renewal decision helper (single company 360°) | Renewal decision helper | Underwriter | CTE multi-table JOIN | Advanced |
| D11 | Industry benchmark comparison dashboard | Industry benchmarking | Underwriting Manager | JOIN + aggregation | Intermediate |
| D12 | Regulatory penalty distribution (by agency + year) | Compliance monitoring | Director of Compliance | Pivot aggregation | Intermediate |
| D13 | Tracking of credit-downgrade companies | Credit-rating monitoring | Director of Finance | Window function | Advanced |
| D14 | Premium-swing alert (≥ 3 endorsements in 12 months) | Premium monitoring | Underwriting Manager | Aggregation + HAVING | Intermediate |
| D15 | Adjuster open caseload | Claims productivity | Claims Manager | Aggregation + JOIN | Basic |

### Business-question style (B1–B35)

| # | Title | Subject Area | Role | Category | Difficulty |
|---|-------|-------------|------|----------|------------|
| B1 | Customer profile + premises overview | A Customer Profile | Underwriter | JOIN | Basic |
| B2 | Annual financial-health trend (YoY via LAG) | A Customer Profile | Financial Analyst | Window function | Intermediate |
| B3 | Credit-rating change timeline | A Customer Profile | Financial Analyst | Window function | Intermediate |
| B4 | High-leverage companies list (Top 50) | A Customer Profile | Risk-Control Manager | Aggregation + sorting | Basic |
| B5 | Companies with dual signal (deteriorating finance + high loss ratio) | A Customer Profile | Underwriting Manager | CTE + multi-table | Advanced |
| B6 | Top premium accounts ranking (Top 25) | B Policy Underwriting | CEO/CRO | Aggregation + sorting | Basic |
| B7 | Premium share by line of business | B Policy Underwriting | VP Underwriting | Aggregation | Basic |
| B8 | Policy endorsement frequency distribution | B Policy Underwriting | Underwriting Manager | Aggregation + bucketing | Basic |
| B9 | Full premium history trace for a single policy | B Policy Underwriting | Underwriter | Window function | Intermediate |
| B10 | Renewal-decision accuracy (decision vs. subsequent loss ratio) | B Policy Underwriting | Underwriting Manager | CTE + multi-table | Advanced |
| B11 | Correlation between risk score and actual loss ratio | B Policy Underwriting | Actuary / Analyst | CTE + bucketing | Advanced |
| B12 | Direct vs. brokered channel quality comparison | B Policy Underwriting | Director of Distribution | Aggregation + comparison | Intermediate |
| B13 | Three-year cumulative loss ratio per company | C Claims | Underwriter | Aggregation + JOIN | Basic |
| B14 | Average days-to-close (by claim type) | C Claims | Claims Manager | Date arithmetic + aggregation | Intermediate |
| B15 | Top 30 large losses | C Claims | Director of Claims | Sorting + JOIN | Basic |
| B16 | Incident-to-report delay analysis (moral-hazard signal) | C Claims | Anti-fraud Analyst | Date arithmetic + bucketing | Intermediate |
| B17 | Dangerous claims with repeated reserve increases | C Claims | Claims Manager | Aggregation + window | Advanced |
| B18 | Claim status distribution (per company) | C Claims | Underwriter | Pivot aggregation | Intermediate |
| B19 | Denied-claim analysis | C Claims | Director of Claims | Aggregation + JOIN | Intermediate |
| B20 | Cross-year loss-ratio trend per company (Window) | C Claims | Underwriting Manager | Window function | Advanced |
| B21 | Fraud-signal statistics per company (RAG) | D Unstructured | Anti-fraud Analyst | Aggregation + JOIN | Intermediate |
| B22 | Loss-amount comparison for claims with attorney involvement | D Unstructured | Legal | Subquery + comparison | Intermediate |
| B23 | signal_tag × claim_type matrix | D Unstructured | Risk Analyst | Pivot | Intermediate |
| B24 | Hazard remediation overdue list | D Unstructured | Risk-Control Manager | Date arithmetic + CASE | Intermediate |
| B25 | Communication-author activity (XOR pattern) | D Unstructured | Data Analyst | XOR + aggregation | Intermediate |
| B26 | Customer payment-behavior grade bucketing | E Payment | Finance Manager | CASE + aggregation | Intermediate |
| B27 | Seriously overdue customer list + active premium | E Payment | Credit Risk | JOIN + aggregation | Intermediate |
| B28 | Accounts-receivable aging analysis | E Payment | Finance Manager | Date bucketing | Intermediate |
| B29 | Correlation between payment behavior and loss ratio | E Payment | RevOps | CTE + aggregation | Advanced |
| B30 | Industry risk tier vs. average loss ratio | F External | Actuary | JOIN | Basic |
| B31 | Regulatory penalty density ranking (per company) | F External | Compliance Manager | Aggregation + sorting | Basic |
| B32 | Subsequent loss ratio of credit-downgrade companies | F External | RevOps | CTE + multi-table | Advanced |
| B33 | Policy portfolio of heavily fined companies | F External | Compliance Manager | JOIN + aggregation | Intermediate |
| B34 | Top N companies by largest industry-benchmark deviation | F External | VP Underwriting | JOIN + sorting | Intermediate |
| B35 | Multi-dimension composite risk-score ranking | F External | Underwriting Manager | Large composite CTE | Advanced |

---

## Dimension Glossary

The word "risk" is used repeatedly in the insurance business. In the queries below, **four distinct dimensions** of risk are distinguished:

| Dimension | Source field | Cardinality | Meaning |
|-----------|--------------|-------------|---------|
| `company.risk_tier` | company table | 4 (low / medium / high / extreme) | Coarse company-level classification based on industry and size |
| `company_location.location_risk_level` | location table | 3 (low / medium / high) | Physical risk grade of a single premises |
| `risk_assessment.risk_score` | assessment table | 0–100 | Underwriter's granular score for a single policy |
| `industry_benchmark.avg_loss_ratio` | benchmark table | industry × year | Industry-average loss ratio, used for benchmarking |

Rule of thumb: each query focuses on a single dimension to avoid confusion.

---

# Dashboard-style Queries (D1–D15)

Each query powers a dashboard widget — aggregation-heavy and snapshot-oriented.

---

## D1: Monthly Company-Level Loss Ratio Trend

**Dashboard:** CFO quarterly P&L

**Business Context:** The CFO/CEO checks once a month "is the company's underwriting business making money?" The most critical metric is **Loss Ratio (losses ÷ premium)**. Once this ratio exceeds 70% for 3 consecutive months, alarms should sound (since adding 30% operating expense pushes the Combined Ratio above the 100% break-even line). This query outputs Loss Ratio aggregated by month so inflection points can be identified.

**Category:** CTE + time bucketing
**Difficulty:** Intermediate
**Role:** CFO / CEO

```sql
WITH monthly_premium AS (
  SELECT STRFTIME('%Y-%m', invoice_date) AS month,
         SUM(amount_due_cny) AS premium_billed
  FROM invoice
  WHERE invoice_date >= '2024-06-01'   -- Data-window start (HISTORY_START = TODAY-730 = 2024-06-21)
  GROUP BY 1
),
monthly_loss AS (
  SELECT STRFTIME('%Y-%m', incident_date) AS month,
         SUM(paid_amount_cny) AS losses_paid,
         COUNT(*) AS claim_count
  FROM claim
  WHERE incident_date >= '2024-06-01' AND paid_amount_cny > 0
  GROUP BY 1
)
SELECT mp.month,
       ROUND(mp.premium_billed, 0) AS premium_billed_cny,
       ROUND(COALESCE(ml.losses_paid, 0), 0) AS losses_paid_cny,
       COALESCE(ml.claim_count, 0) AS claim_count,
       ROUND(COALESCE(ml.losses_paid, 0) * 1.0 / NULLIF(mp.premium_billed, 0), 3) AS loss_ratio
FROM monthly_premium mp
LEFT JOIN monthly_loss ml ON ml.month = mp.month
ORDER BY mp.month;
```

**Expected Result:** ~25 rows (covering 2024-06 through 2026-06; data starts 2024-06-21, so fewer than a full 30 months). Most monthly loss_ratio values fluctuate between 0.2 and 0.7 (the book is broadly healthy); if a month spikes to 0.85+, drill down to see which industry or which large customers are driving losses.

---

## D2: Renewal Retention & Attrition Analysis

**Dashboard:** Renewal health

**Business Context:** Renewal season (every June / December) is the most stressful time for the VP of Underwriting. **A renewal rate < 60% means brokers are moving customers to competitors**, which shrinks next year's premium base. This query outputs the distribution of renewal decisions over the past 12 months — renew / conditional renew / decline — along with the average premium-change magnitude, reflecting the underwriting department's retention health.

**Category:** Pivot aggregation
**Difficulty:** Intermediate
**Role:** VP Underwriting

```sql
SELECT decision,
       COUNT(*) AS decision_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct,
       ROUND(AVG(premium_change_pct), 2) AS avg_premium_change_pct,
       ROUND(MIN(premium_change_pct), 2) AS min_change,
       ROUND(MAX(premium_change_pct), 2) AS max_change
FROM renewal_decision
WHERE decision_date >= DATE('2026-06-21', '-12 months')
GROUP BY decision
ORDER BY decision_count DESC;
```

**Expected Result:** 3 rows. Design target: renew ~65% / conditional renew ~25% / decline ~10%. "Renew" averages a 5–10% rate increase; "conditional renew" typically sees 20–30%. If "decline" exceeds 15%, raise an alarm (overall customer quality is dropping).

---

## D3: Broker Channel Contribution Analysis

**Dashboard:** Channel contribution

**Business Context:** 80% of commercial insurance is placed through brokers. The Director of Distribution needs to know **which brokers send us many high-quality deals** and which send only "junk" (high-loss-ratio business). This query aggregates active premium per broker alongside the actual loss ratio of business introduced by that broker — used for the annual broker grading / commission adjustment.

**Category:** Multi-table JOIN + aggregation
**Difficulty:** Intermediate
**Role:** Director of Distribution

```sql
WITH broker_premium AS (   -- First aggregate premium per broker, counting each policy once
  SELECT p.broker_id,
         COUNT(DISTINCT p.policy_id) AS policy_count,
         SUM(p.current_annual_premium_cny) AS total_premium_cny
  FROM policy p
  WHERE p.broker_id IS NOT NULL
  GROUP BY p.broker_id
),
broker_claims AS (         -- Independently aggregate paid losses per broker to avoid premium being inflated by claim rows
  SELECT p.broker_id,
         SUM(cl.paid_amount_cny) AS total_paid_claims_cny
  FROM policy p
  JOIN claim cl ON cl.policy_id = p.policy_id
  WHERE p.broker_id IS NOT NULL
  GROUP BY p.broker_id
)
SELECT b.broker_id, b.broker_firm, b.tier,
       bp.policy_count,
       ROUND(bp.total_premium_cny, 0) AS total_premium_cny,
       ROUND(COALESCE(bc.total_paid_claims_cny, 0), 0) AS total_paid_claims_cny,
       ROUND(COALESCE(bc.total_paid_claims_cny, 0) * 1.0
             / NULLIF(bp.total_premium_cny, 0), 3) AS broker_loss_ratio,
       b.commission_rate,
       ROUND(bp.total_premium_cny * b.commission_rate, 0) AS commission_payout_cny
FROM broker b
JOIN broker_premium bp ON bp.broker_id = b.broker_id
LEFT JOIN broker_claims bc ON bc.broker_id = b.broker_id
WHERE b.is_active = 1
ORDER BY broker_loss_ratio DESC;
```

> **Fan-out fix:** The original style of `broker LEFT JOIN policy LEFT JOIN claim` followed by `SUM(p.current_annual_premium_cny)`
> would **double-count premium N times** for policies with N claims (premium inflation ~56% in testing), inflating the loss-ratio denominator and systematically understating it.
> Here we first aggregate premium per policy in a subquery, then independently aggregate losses in another subquery, eliminating duplicate counting entirely.

**Expected Result:** ~55 rows. Sorted by broker_loss_ratio descending, the top of the list is the "junk-deal" brokers (highest loss ratios on business they bring in). Combined with commission spend, look at ROI: brokers with high commission + high loss ratio are draining money.

---

## D4: Renewal-Expiration Calendar (Next 60 Days)

**Dashboard:** Renewal pipeline

**Business Context:** Underwriting Managers need **30–60 days advance notice** of upcoming policy expirations to assign team members for pre-review. Missing a single large-policy renewal can hand the customer to a competitor. This query lists every in-force policy expiring within 60 days, sorted by expiration date ascending, with customer name, premium size, and current underwriter.

**Category:** Date filter
**Difficulty:** Basic
**Role:** Underwriting Manager

```sql
SELECT p.policy_id, p.policy_number,
       c.company_name, c.industry, c.risk_tier,
       p.policy_type,
       p.expiration_date,
       JULIANDAY(p.expiration_date) - JULIANDAY('2026-06-21') AS days_to_expire,
       ROUND(p.current_annual_premium_cny, 0) AS annual_premium_cny,
       u.full_name AS underwriter_name,
       u.role AS underwriter_role
FROM policy p
JOIN company c ON c.company_id = p.company_id
JOIN underwriter u ON u.underwriter_id = p.underwriter_id
WHERE p.status = '有效'
  AND p.expiration_date BETWEEN '2026-06-21' AND DATE('2026-06-21', '+60 days')
ORDER BY p.expiration_date ASC;
```

**Expected Result:** ~250–350 rows (policies expiring within 60 days). Focus on high-premium policies with days_to_expire < 14 (annual_premium > 300K CNY). These are the deals the renewal manager must "personally watch."

---

## D5: High-Risk Claim Alert (Repeated Reserve Hikes)

**Dashboard:** Claims alert

**Business Context:** Repeated reserve increases are **the strongest signal of deteriorating cases** — the more we investigate, the worse it gets, the other side escalates litigation, medical costs explode. The Claims Manager checks this dashboard daily, pulls out cases where the reserve has been adjusted ≥ 3 times for manual review, and decides whether to trigger reinsurance, file suit early, or proactively settle.

**Category:** Aggregation + HAVING
**Difficulty:** Intermediate
**Role:** Claims Manager

```sql
SELECT cl.claim_id, cl.claim_number,
       c.company_name, cl.claim_type, cl.status,
       cl.incident_date,
       COUNT(cr.reserve_id) AS reserve_adjustment_count,
       ROUND(MIN(cr.reserve_amount_cny), 0) AS initial_reserve_cny,
       ROUND(MAX(cr.reserve_amount_cny), 0) AS current_reserve_cny,
       ROUND(MAX(cr.reserve_amount_cny) - MIN(cr.reserve_amount_cny), 0) AS reserve_growth_cny,
       a.full_name AS adjuster_name
FROM claim cl
JOIN policy p ON p.policy_id = cl.policy_id
JOIN company c ON c.company_id = p.company_id
JOIN claim_adjuster a ON a.adjuster_id = cl.adjuster_id
JOIN claim_reserve cr ON cr.claim_id = cl.claim_id
WHERE cl.status IN ('已立案', '调查中', '定损中')   -- Unified "open / in-progress" definition (see KPI dictionary 16.3); paid ≈ awaiting close, no further reserve needed, so excluded
GROUP BY cl.claim_id, cl.claim_number, c.company_name, cl.claim_type,
         cl.status, cl.incident_date, a.full_name
HAVING reserve_adjustment_count >= 3
ORDER BY reserve_growth_cny DESC
LIMIT 30;
```

> **Definition note:** `reserve_adjustment_count = COUNT(cr.reserve_id)` is the **number of reserve-adjustment rows for the claim (including the initial estimate)**,
> so the threshold `>= 3` is equivalent to "at least 2 adjustments after the initial estimate" (consistent with ER 15.2). It counts adjustments rather than strictly "upward" revisions;
> for a view of monetary growth trajectory only, see B17 (`latest/initial > 1.5`).

**Expected Result:** Usually 20–30 rows. Cases with reserve_growth_cny > 500K CNY are **must-have manual intervention** red flags (reserve has grown by 500K+, meaning the initial loss estimate was off by at least 500K).

---

## D6: Underwriter Monthly Quota Attainment

**Dashboard:** Underwriter productivity

**Business Context:** Underwriting Managers review once a month: **of my 35 underwriters, who hit their quota and who fell badly short?** Lagging may be due to being off form, or to having to handle tough large deals (needing more time). End-of-month attainment < 80% requires a conversation or task reassignment.

**Category:** Aggregation + JOIN
**Difficulty:** Intermediate
**Role:** Underwriting Manager

```sql
SELECT u.underwriter_id, u.full_name, u.role, u.region,
       u.monthly_quota_policies,
       COUNT(p.policy_id) AS bound_policy_count_this_month,
       ROUND(100.0 * COUNT(p.policy_id) /
             NULLIF(u.monthly_quota_policies, 0), 1) AS quota_attainment_pct,
       ROUND(SUM(p.current_annual_premium_cny), 0) AS premium_bound_this_month_cny
FROM underwriter u
LEFT JOIN policy p ON p.underwriter_id = u.underwriter_id
                  AND STRFTIME('%Y-%m', p.bound_at) =
                      (SELECT STRFTIME('%Y-%m', MAX(bound_at)) FROM policy)
WHERE u.is_active = 1 AND u.role <> '核保经理'
GROUP BY u.underwriter_id, u.full_name, u.role, u.region, u.monthly_quota_policies
ORDER BY quota_attainment_pct IS NULL, quota_attainment_pct DESC;
```

> **On the "current month" value:** The original hard-coded `'2026-06'`, but every policy has `bound_at = effective_date - 7~30 days`,
> and `effective_date ≤ TODAY-30`, so the most recent binding month is **2026-05**; hard-coding 2026-06 would make the dashboard **show all zeros**.
> The fix uses a subquery `MAX(bound_at)` to automatically take "the most recent complete month with bindings," staying valid as data evolves.
> The sort uses `col IS NULL, col DESC` to simulate `NULLS LAST` (consistent with the dialect notes at the end of this document; works on older SQLite).

**Expected Result:** 35 rows (excluding 5 managers). Attainment > 100% is excellent, 80–100% is normal, < 80% needs attention. The "Senior Underwriter" quota is 8 policies/month and "Junior Underwriter" is 3 policies/month, so attainment percentages are comparable. Mid-month snapshots (today being day 21 of the following month) typically run low — that is normal.

---

## D7: Past-Due Customer Alert

**Dashboard:** Finance alert

**Business Context:** Customers more than 30 days past due **have a higher probability of eventual default**. The Finance Manager needs to review the "key past-due list" daily and pursue targeted collections. These customers also affect renewal decisions (the underwriter checks this list at renewal time).

**Category:** Aggregation + JOIN
**Difficulty:** Intermediate
**Role:** Finance Manager

```sql
SELECT c.company_id, c.company_name, c.industry, c.risk_tier,
       COUNT(i.invoice_id) AS overdue_invoice_count,
       ROUND(SUM(i.amount_due_cny), 0) AS overdue_amount_cny,
       MAX(JULIANDAY('2026-06-21') - JULIANDAY(i.due_date)) AS max_days_overdue,
       ROUND(AVG(JULIANDAY('2026-06-21') - JULIANDAY(i.due_date)), 1) AS avg_days_overdue
FROM company c
JOIN policy p ON p.company_id = c.company_id
JOIN invoice i ON i.policy_id = p.policy_id
WHERE i.status = '逾期'
  AND i.due_date < '2026-06-21'
GROUP BY c.company_id, c.company_name, c.industry, c.risk_tier
HAVING max_days_overdue > 30
ORDER BY overdue_amount_cny DESC
LIMIT 50;
```

**Expected Result:** Usually 30–50 rows. Customers with max_days_overdue > 90 basically move into the legal-collection process. Combined with the `c.risk_tier='高风险'` tag, escalate priority one notch higher.

---

## D8: Inspection Remediation Overdue List

**Dashboard:** Loss-control tracking

**Business Context:** After a site inspection identifies hazards, the customer must remediate within the agreed window (typically 60–90 days). **Premises that fail to remediate within the deadline are usually given conditions or declined at renewal**. This query identifies premises that are "not started" on remediation more than 90 days after the hazard was found.

**Category:** Date arithmetic
**Difficulty:** Basic
**Role:** Risk-Control Manager

```sql
SELECT c.company_name, cl.location_name, cl.city, cl.province,
       si.inspection_date,
       si.hazards_identified,
       si.remediation_status,
       JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) AS days_since_inspection,
       CASE
         WHEN si.remediation_status = '未开始'
              AND JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) > 90
              THEN 'Critical: not remediated for 90+ days'
         WHEN si.remediation_status = '进行中'
              AND JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) > 180
              THEN 'Warning: remediation progressing too slowly'
         ELSE 'Normal'
       END AS urgency_level
FROM site_inspection si
JOIN company_location cl ON cl.location_id = si.location_id
JOIN company c ON c.company_id = cl.company_id
WHERE si.hazards_identified IS NOT NULL
  AND si.remediation_status IN ('未开始', '进行中')
ORDER BY days_since_inspection DESC
LIMIT 50;
```

**Expected Result:** 30–50 rows. "Critical" premises are priority remediation targets — notify the broker to push the customer. "Warning" premises should be scheduled for a re-inspection.

---

## D9: Fraud-Signal Heatmap (per Company)

**Dashboard:** Anti-fraud monitoring

**Business Context:** After the RAG Agent is trained, the Anti-fraud Analyst scans daily for **the frequency of recent `fraud_signal` or `attorney_involvement` communications across companies**. Companies with abnormally high frequency go onto the watchlist, and their subsequent claims handling becomes stricter.

**Category:** RAG aggregation
**Difficulty:** Intermediate
**Role:** Anti-fraud Analyst

```sql
SELECT c.company_id, c.company_name, c.industry,
       COUNT(DISTINCT cl.claim_id) AS total_claims,
       SUM(CASE WHEN cc.signal_tag = 'fraud_signal' THEN 1 ELSE 0 END) AS fraud_signals,
       SUM(CASE WHEN cc.signal_tag = 'attorney_involvement' THEN 1 ELSE 0 END) AS attorney_signals,
       SUM(CASE WHEN cc.signal_tag = 'dispute_escalation' THEN 1 ELSE 0 END) AS dispute_signals,
       ROUND(100.0 * SUM(CASE WHEN cc.signal_tag = 'fraud_signal' THEN 1 ELSE 0 END)
             / NULLIF(COUNT(cc.comm_id), 0), 2) AS fraud_signal_pct
FROM company c
JOIN policy p ON p.company_id = c.company_id
JOIN claim cl ON cl.policy_id = p.policy_id
JOIN claim_communication cc ON cc.claim_id = cl.claim_id
WHERE cc.comm_date >= DATE('2026-06-21', '-12 months')
GROUP BY c.company_id, c.company_name, c.industry
HAVING fraud_signals + attorney_signals >= 3
ORDER BY (fraud_signals + attorney_signals * 2) DESC
LIMIT 30;
```

**Expected Result:** Usually 20–30 rows. `fraud_signals + attorney_signals * 2` is a weighted sort (attorney involvement is more serious than a generic fraud signal). The top 10 companies should be escalated to the anti-fraud committee.

---

## D10: Comprehensive Renewal Decision Helper (Single Company 360°)

**Dashboard:** Renewal decision helper ⭐ Core query

**Business Context:** This is the **core SQL of the InsightUnderwriter AI Agent** — it pulls every dimension needed for a renewal decision on a single company and produces a recommendation. Underwriters use this as a decision draft, which they manually review before making the final call.

**Category:** CTE multi-table JOIN
**Difficulty:** Advanced
**Role:** Underwriter

```sql
WITH company_profile AS (
  SELECT company_id, company_name, industry, risk_tier,
         employee_count, founded_year,
         total_active_premium_cny, total_paid_claims_cny
  FROM company WHERE company_id = 1
),
fin_latest AS (
  SELECT company_id, MAX(fiscal_year) AS latest_year,
         (SELECT revenue_cny FROM company_financial
          WHERE company_id = 1 ORDER BY fiscal_year DESC LIMIT 1) AS latest_revenue,
         (SELECT debt_to_equity_ratio FROM company_financial
          WHERE company_id = 1 ORDER BY fiscal_year DESC LIMIT 1) AS latest_debt_ratio
  FROM company_financial WHERE company_id = 1
  GROUP BY company_id
),
loss_3y AS (
  SELECT company_id,
         SUM(total_premium_cny) AS prem_3y,
         SUM(total_losses_cny)  AS loss_3y,
         ROUND(SUM(total_losses_cny) * 1.0 / NULLIF(SUM(total_premium_cny), 0), 3) AS lr_3y
  FROM loss_run WHERE company_id = 1 AND year >= 2023
  GROUP BY company_id
),
risk_signals AS (
  SELECT p.company_id,
         COUNT(DISTINCT CASE WHEN cl.status = '已拒赔' THEN cl.claim_id END) AS rejected_count,
         COUNT(DISTINCT CASE WHEN cc.signal_tag IN ('fraud_signal','attorney_involvement')
                             THEN cc.comm_id END) AS hi_risk_signals
  FROM policy p
  LEFT JOIN claim cl ON cl.policy_id = p.policy_id
  LEFT JOIN claim_communication cc ON cc.claim_id = cl.claim_id
  WHERE p.company_id = 1
  GROUP BY p.company_id
),
pay_behavior AS (
  SELECT p.company_id,
         ROUND(AVG(pm.days_late), 1) AS avg_days_late,
         SUM(CASE WHEN pm.days_late > 30 THEN 1 ELSE 0 END) AS severe_late_count
  FROM policy p
  JOIN invoice i ON i.policy_id = p.policy_id
  JOIN payment pm ON pm.invoice_id = i.invoice_id
  WHERE p.company_id = 1
  GROUP BY p.company_id
),
reg_summary AS (
  SELECT company_id,
         COUNT(*) AS reg_violations,
         SUM(fine_amount_cny) AS total_fines_cny
  FROM regulatory_filing
  WHERE company_id = 1 AND filing_date >= DATE('2026-06-21', '-3 years')
  GROUP BY company_id
),
credit_latest AS (
  SELECT company_id, credit_rating, rating_change, report_date
  FROM third_party_report
  WHERE company_id = 1
  ORDER BY report_date DESC LIMIT 1
)
SELECT cp.company_name, cp.industry, cp.risk_tier,
       fl.latest_revenue, fl.latest_debt_ratio,
       lo.lr_3y AS loss_ratio_3y, lo.prem_3y, lo.loss_3y,
       rs.rejected_count, rs.hi_risk_signals,
       pb.avg_days_late, pb.severe_late_count,
       COALESCE(rg.reg_violations, 0) AS reg_violations,
       COALESCE(rg.total_fines_cny, 0) AS total_fines_cny,
       cr.credit_rating, cr.rating_change,
       CASE
         WHEN lo.lr_3y > 1.0 OR rs.hi_risk_signals > 5
              OR cr.credit_rating IN ('BB','B','CCC') THEN 'Recommend decline'
         WHEN lo.lr_3y > 0.85 OR pb.severe_late_count > 2
              OR COALESCE(rg.reg_violations, 0) > 3 THEN 'Recommend conditional renewal'
         WHEN lo.lr_3y > 0.70 THEN 'Recommend renew + 15–25% rate increase'
         WHEN lo.lr_3y > 0.55 THEN 'Recommend renew + 5–10% rate increase'
         ELSE 'Recommend renew + hold rate (preferred account)'
       END AS ai_recommendation
FROM company_profile cp
LEFT JOIN fin_latest fl ON fl.company_id = cp.company_id
LEFT JOIN loss_3y lo ON lo.company_id = cp.company_id
LEFT JOIN risk_signals rs ON rs.company_id = cp.company_id
LEFT JOIN pay_behavior pb ON pb.company_id = cp.company_id
LEFT JOIN reg_summary rg ON rg.company_id = cp.company_id
LEFT JOIN credit_latest cr ON cr.company_id = cp.company_id;
```

**Expected Result:** 1 row. LEFT JOIN merges the results of 6 CTEs into a complete 360° profile of the company + AI recommendation. In production, change `WHERE company_id = 1` to a parameter and recommendations can be generated in bulk for every expiring policy.

---

## D11: Industry Benchmark Comparison Dashboard

**Dashboard:** Industry benchmarking

**Business Context:** Is a 75% loss ratio for one company high or low in isolation? **You must compare it to the industry benchmark.** 75% in construction is below average and excellent; 75% in financial services is well above average and dangerous. This query outputs in bulk each company's actual LR and its deviation from the industry average.

**Category:** JOIN + aggregation
**Difficulty:** Intermediate
**Role:** Underwriting Manager

```sql
SELECT c.company_name, c.industry, lr.year, lr.policy_type,
       lr.loss_ratio AS company_lr,
       ib.avg_loss_ratio AS industry_avg_lr,
       ROUND((lr.loss_ratio - ib.avg_loss_ratio) * 100, 2) AS variance_pct,
       CASE
         WHEN lr.loss_ratio > ib.avg_loss_ratio * 1.30 THEN 'Severely above industry'
         WHEN lr.loss_ratio > ib.avg_loss_ratio * 1.10 THEN 'Slightly above industry'
         WHEN lr.loss_ratio < ib.avg_loss_ratio * 0.80 THEN 'Outperforms industry'
         ELSE 'In line with industry'
       END AS classification
FROM loss_run lr
JOIN company c ON c.company_id = lr.company_id
LEFT JOIN industry_benchmark ib ON ib.industry = c.industry AND ib.year = lr.year
WHERE lr.year = 2025
ORDER BY variance_pct DESC
LIMIT 50;
```

**Expected Result:** 50 rows. The top 10 companies by variance are **must rate-up or decline** targets (loss ratio is far above industry). The bottom 10 are **must-retain preferred accounts**.

---

## D12: Regulatory Penalty Distribution (by Agency + Year)

**Dashboard:** Compliance monitoring

**Business Context:** The Director of Compliance needs to know **which regulators our customer base is repeatedly running into trouble with**. If 70% of penalties come from the Ministry of Emergency Management, our insureds are concentrated in high-hazard industries and the risk-control strategy should reinforce "production safety" re-inspections.

**Category:** Pivot aggregation
**Difficulty:** Intermediate
**Role:** Director of Compliance

```sql
SELECT agency,
       STRFTIME('%Y', filing_date) AS year,
       COUNT(*) AS violation_count,
       COUNT(DISTINCT company_id) AS company_count,
       ROUND(SUM(fine_amount_cny), 0) AS total_fines_cny,
       ROUND(AVG(fine_amount_cny), 0) AS avg_fine_cny,
       SUM(CASE WHEN resolution_status = '进行中' THEN 1 ELSE 0 END) AS unresolved_count
FROM regulatory_filing
WHERE filing_date >= '2024-01-01'
GROUP BY agency, year
ORDER BY year DESC, total_fines_cny DESC;
```

**Expected Result:** ~20–25 rows (7 agencies × 3 years). Focus on agencies with a high proportion of unresolved_count (our customers are not cooperating with remediation) and those with the highest average fine (a single heavy fine implies a severe violation).

---

## D13: Tracking of Credit-Downgrade Companies

**Dashboard:** Credit-rating monitoring

**Business Context:** A credit-rating downgrade usually **precedes a financial blow-up by 3–6 months**. The Director of Finance should focus on customers whose ratings have been downgraded: can the receivables on existing policies still be collected? Should we immediately invoke clauses and suspend new underwriting?

**Category:** Window function
**Difficulty:** Advanced
**Role:** Director of Finance

```sql
WITH ranked AS (
  SELECT tpr.company_id, tpr.report_date, tpr.credit_rating, tpr.rating_change,
         LAG(tpr.credit_rating, 1) OVER (
           PARTITION BY tpr.company_id ORDER BY tpr.report_date
         ) AS prev_rating,
         ROW_NUMBER() OVER (
           PARTITION BY tpr.company_id ORDER BY tpr.report_date DESC
         ) AS rn
  FROM third_party_report tpr
)
SELECT c.company_name, c.industry, c.risk_tier,
       r.report_date AS latest_report_date,
       r.prev_rating AS previous_rating,
       r.credit_rating AS current_rating,
       r.rating_change,
       ROUND(c.total_active_premium_cny, 0) AS at_risk_premium_cny,
       ROUND(c.total_paid_claims_cny, 0) AS historic_claims_paid_cny
FROM ranked r
JOIN company c ON c.company_id = r.company_id
WHERE r.rn = 1
  AND r.rating_change = '下调'
  AND r.credit_rating IN ('BBB', 'BB', 'B', 'CCC')
ORDER BY c.total_active_premium_cny DESC
LIMIT 30;
```

**Expected Result:** Usually 20–30 rows. Companies with high at_risk_premium (active premium > 500K CNY) are top priorities — if the customer collapses, that premium may become a bad debt, and the customer may not have cash to pay deductibles on future claims.

---

## D14: Premium-Swing Alert (≥ 3 Endorsements in 12 Months)

**Dashboard:** Premium monitoring

**Business Context:** "Premium swing" is a signal designed specifically for InsightUnderwriter — a policy that is endorsed repeatedly over a short period indicates either **inaccurate initial risk assessment** or **drastic changes in the customer's business**. Both situations call for a complete re-underwrite at renewal (analogous to a "stage_transition slip" signal in B2B SaaS).

**Category:** Aggregation + HAVING
**Difficulty:** Intermediate
**Role:** Underwriting Manager

```sql
SELECT pph.policy_id, p.policy_number, c.company_name, p.policy_type,
       COUNT(*) FILTER (WHERE pph.change_event_type = '批改') AS endorsement_count,
       ROUND(MIN(pph.new_premium_cny), 0) AS min_premium_cny,
       ROUND(MAX(pph.new_premium_cny), 0) AS max_premium_cny,
       ROUND(MAX(pph.new_premium_cny) - MIN(pph.new_premium_cny), 0) AS premium_swing_cny,
       ROUND((MAX(pph.new_premium_cny) - MIN(pph.new_premium_cny))
             * 100.0 / NULLIF(MIN(pph.new_premium_cny), 0), 1) AS swing_pct
FROM policy_premium_history pph
JOIN policy p ON p.policy_id = pph.policy_id
JOIN company c ON c.company_id = p.company_id
WHERE pph.changed_at >= DATE('2026-06-21', '-12 months')
GROUP BY pph.policy_id, p.policy_number, c.company_name, p.policy_type
HAVING endorsement_count >= 3
ORDER BY swing_pct DESC
LIMIT 30;
```

**Expected Result:** Usually 15–30 rows. Policies with swing_pct > 30% are **must-full-re-underwrite** targets at renewal. The underwriters on these policies should also be reviewed (are they routinely under- or over-pricing at initial bind).

---

## D15: Adjuster Open Caseload

**Dashboard:** Claims productivity

**Business Context:** Every adjuster has a case_load_capacity ceiling (15–35 cases). The Claims Manager checks this dashboard daily; anyone whose **open cases > 80% of capacity** cannot be assigned more, otherwise case-handling quality drops and mis-payments rise.

**Category:** Aggregation + JOIN
**Difficulty:** Basic
**Role:** Claims Manager

```sql
SELECT a.adjuster_id, a.full_name, a.specialty_claim_type, a.region,
       a.case_load_capacity,
       COUNT(cl.claim_id) AS active_case_count,
       ROUND(100.0 * COUNT(cl.claim_id) / a.case_load_capacity, 1) AS utilization_pct,
       CASE
         WHEN COUNT(cl.claim_id) >= a.case_load_capacity THEN 'At capacity'
         WHEN COUNT(cl.claim_id) >= a.case_load_capacity * 0.8 THEN 'Near capacity'
         ELSE 'Normal'
       END AS workload_status
FROM claim_adjuster a
LEFT JOIN claim cl ON cl.adjuster_id = a.adjuster_id
                  AND cl.status IN ('已立案', '调查中', '定损中')   -- Unified "open / in-progress" definition (see KPI dictionary 16.3)
GROUP BY a.adjuster_id, a.full_name, a.specialty_claim_type,
         a.region, a.case_load_capacity
ORDER BY utilization_pct DESC;
```

**Expected Result:** 25 rows. Prioritize handling adjusters at "at capacity" or "near capacity" — divert new cases to those in "normal" status. Adjusters chronically "at capacity" need to be evaluated for training gaps or specialty mismatch.

---

# Business-Question Style Queries (B1–B35)

Each query solves one ad-hoc analytical question, with more exploratory intent.

---

## B1: Customer Profile + Premises Overview

**Subject Area:** A Customer Profile

**Business Context:** When an underwriter receives a renewal submission, the first task is to understand "who is this customer." This query pulls the company's basic information + all operating premises + property value and risk level for each premises. When deciding, the underwriter must have a clear picture — is this a single-office company or a multi-province conglomerate?

**Category:** JOIN
**Difficulty:** Basic
**Role:** Underwriter

```sql
SELECT c.company_id, c.company_name, c.industry, c.risk_tier,
       c.employee_count, c.founded_year,
       COUNT(cl.location_id) AS location_count,
       ROUND(SUM(cl.property_value_cny), 0) AS total_property_value_cny,
       GROUP_CONCAT(DISTINCT cl.province) AS provinces_covered,
       SUM(CASE WHEN cl.location_risk_level = '高' THEN 1 ELSE 0 END) AS high_risk_locations
FROM company c
LEFT JOIN company_location cl ON cl.company_id = c.company_id
WHERE c.company_id = 1
GROUP BY c.company_id;
```

**Expected Result:** 1 row. total_property_value reflects the scale of property exposure the underwriter must assess. high_risk_locations > 0 calls for targeted clauses on the policy.

---

## B2: Annual Financial-Health Trend (YoY via LAG)

**Subject Area:** A Customer Profile

**Business Context:** Financial deterioration often precedes a surge in claims. This query outputs year-over-year changes for a company's financials over the past 5 years: revenue up/down, leverage up/down, net profit up/down. Companies showing **two consecutive negative years** require extra scrutiny at renewal.

**Category:** Window function
**Difficulty:** Intermediate
**Role:** Financial Analyst

```sql
SELECT fiscal_year,
       ROUND(revenue_cny, 0) AS revenue,
       LAG(revenue_cny) OVER (ORDER BY fiscal_year) AS prev_revenue,
       ROUND((revenue_cny - LAG(revenue_cny) OVER (ORDER BY fiscal_year))
             * 100.0 / NULLIF(LAG(revenue_cny) OVER (ORDER BY fiscal_year), 0), 2) AS revenue_growth_pct,
       ROUND(debt_to_equity_ratio, 3) AS debt_ratio,
       ROUND(net_profit_cny, 0) AS net_profit,
       ROUND(net_profit_cny * 100.0 / NULLIF(revenue_cny, 0), 2) AS profit_margin_pct
FROM company_financial
WHERE company_id = 1
ORDER BY fiscal_year DESC;
```

**Expected Result:** 3–5 rows. A healthy company has revenue_growth_pct > 5% and profit_margin_pct > 5%. Consecutive negative profit_margin years = high risk.

---

## B3: Credit-Rating Change Timeline

**Subject Area:** A Customer Profile

**Business Context:** Looking at "current rating BBB" alone is uninformative — you need the **rating trajectory**: A → BBB is deteriorating, BB → BBB is improving. The window function pulls each rating alongside the prior rating on the same row to make changes easy to read.

**Category:** Window function
**Difficulty:** Intermediate
**Role:** Financial Analyst

```sql
SELECT report_date, credit_rating, rating_change, report_source,
       LAG(credit_rating, 1) OVER (ORDER BY report_date) AS previous_rating,
       LAG(report_date, 1) OVER (ORDER BY report_date) AS previous_date,
       JULIANDAY(report_date) - JULIANDAY(LAG(report_date, 1) OVER (ORDER BY report_date)) AS days_between
FROM third_party_report
WHERE company_id = 1
ORDER BY report_date;
```

**Expected Result:** Usually 2–4 rows. Frequent rating changes (intervals < 90 days) reflect the rating agency's uncertainty about the company and are themselves a risk signal.

---

## B4: High-Leverage Companies List (Top 50)

**Subject Area:** A Customer Profile

**Business Context:** Companies with debt-to-equity ratio > 1.5 are considered "financially stretched" in insurance; their payment ability must be scrutinized at policy renewal. This query outputs the 50 most at-risk companies.

**Category:** Aggregation + sorting
**Difficulty:** Basic
**Role:** Risk-Control Manager

```sql
SELECT c.company_id, c.company_name, c.industry, c.risk_tier,
       cf.fiscal_year, cf.debt_to_equity_ratio,
       ROUND(cf.revenue_cny, 0) AS revenue,
       ROUND(cf.total_liabilities_cny, 0) AS total_liab,
       ROUND(c.total_active_premium_cny, 0) AS active_premium
FROM company c
JOIN company_financial cf ON cf.company_id = c.company_id
  AND cf.fiscal_year = (
    SELECT MAX(fiscal_year) FROM company_financial WHERE company_id = c.company_id
  )
WHERE cf.debt_to_equity_ratio > 1.5
ORDER BY cf.debt_to_equity_ratio DESC
LIMIT 50;
```

**Expected Result:** 50 rows (sorted from most at-risk). Companies with active_premium > 500K CNY should be reported to the risk committee immediately.

---

## B5: Companies with Dual Signal (Deteriorating Finance + High Loss Ratio)

**Subject Area:** A Customer Profile

**Business Context:** **Two independent signals appearing together = severe red alert.** A company whose finances are deteriorating (rising leverage / falling net profit) and whose loss ratio is already high — this is the classic precursor to "customer disputes claims / runs out the door." This CTE query filters on both dimensions simultaneously.

**Category:** CTE + multi-table
**Difficulty:** Advanced
**Role:** Underwriting Manager

```sql
WITH latest_fin AS (
  SELECT company_id, debt_to_equity_ratio, net_profit_cny
  FROM company_financial cf
  WHERE fiscal_year = (
    SELECT MAX(fiscal_year) FROM company_financial WHERE company_id = cf.company_id
  )
),
loss_summary AS (
  SELECT company_id,
         ROUND(SUM(total_losses_cny) * 1.0 / NULLIF(SUM(total_premium_cny), 0), 3) AS lr_avg
  FROM loss_run WHERE year >= 2024
  GROUP BY company_id
)
SELECT c.company_id, c.company_name, c.industry,
       lf.debt_to_equity_ratio, lf.net_profit_cny,
       ls.lr_avg,
       ROUND(c.total_active_premium_cny, 0) AS active_premium
FROM company c
JOIN latest_fin lf ON lf.company_id = c.company_id
JOIN loss_summary ls ON ls.company_id = c.company_id
WHERE lf.debt_to_equity_ratio > 1.2
  AND lf.net_profit_cny < 0
  AND ls.lr_avg > 0.80
ORDER BY ls.lr_avg DESC, lf.debt_to_equity_ratio DESC
LIMIT 30;
```

**Expected Result:** Usually 5–15 rows (dual filter, so few accounts). These are the underwriting committee's "must-discuss" list.

---

## B6: Top Premium Accounts Ranking (Top 25)

**Subject Area:** B Policy Underwriting

**Business Context:** At the CEO's monthly meeting, the question is **who are the company's whales**. **The share of premium contributed by the top 10 accounts** reflects "customer-concentration risk" — too much concentration (top 10 > 30%) means losing any one large customer hurts deeply.

**Category:** Aggregation + sorting
**Difficulty:** Basic
**Role:** CEO / CRO

```sql
SELECT c.company_id, c.company_name, c.industry, c.risk_tier,
       COUNT(DISTINCT p.policy_id) AS active_policy_count,
       ROUND(c.total_active_premium_cny, 0) AS total_active_premium_cny,
       ROUND(100.0 * c.total_active_premium_cny
             / SUM(c.total_active_premium_cny) OVER (), 2) AS pct_of_book
FROM company c
LEFT JOIN policy p ON p.company_id = c.company_id AND p.status = '有效'
WHERE c.total_active_premium_cny > 0
GROUP BY c.company_id, c.company_name, c.industry, c.risk_tier,
         c.total_active_premium_cny
ORDER BY c.total_active_premium_cny DESC
LIMIT 25;
```

**Expected Result:** 25 rows. Check cumulative pct_of_book: top 10 cumulative > 30% is the concentration warning line; top 25 cumulative > 50% is the danger line.

---

## B7: Premium Share by Line of Business

**Subject Area:** B Policy Underwriting

**Business Context:** Corporate strategy requires a view of the product mix. **Commercial Property 60% / Liability 30% / other 10%** is a typical "property-heavy, liability-light" mix. The VP Underwriting decides whether to push harder on the liability product line next year.

**Category:** Aggregation
**Difficulty:** Basic
**Role:** VP Underwriting

```sql
SELECT policy_type,
       COUNT(*) AS policy_count,
       ROUND(SUM(current_annual_premium_cny), 0) AS total_premium_cny,
       ROUND(100.0 * SUM(current_annual_premium_cny)
             / SUM(SUM(current_annual_premium_cny)) OVER (), 2) AS pct_of_total,
       ROUND(AVG(current_annual_premium_cny), 0) AS avg_premium_per_policy
FROM policy
WHERE status = '有效'
GROUP BY policy_type
ORDER BY total_premium_cny DESC;
```

**Expected Result:** 8 rows (8 lines of business). pct_of_total reflects the product mix; avg_premium reflects deal size (property is typically the largest).

---

## B8: Policy Endorsement Frequency Distribution

**Subject Area:** B Policy Underwriting

**Business Context:** Endorsement frequency is a reverse indicator of underwriter work quality — a policy that is repeatedly endorsed mid-term typically means initial risk assessment was incomplete. This query outputs the count distribution of policies with "0 / 1 / 2 / 3+ endorsements."

**Category:** Aggregation + bucketing
**Difficulty:** Basic
**Role:** Underwriting Manager

```sql
SELECT bucket,
       COUNT(*) AS policy_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM (
  SELECT p.policy_id,
         CASE
           WHEN endorsement_count = 0 THEN '0 (no endorsements)'
           WHEN endorsement_count = 1 THEN '1 endorsement'
           WHEN endorsement_count = 2 THEN '2 endorsements'
           ELSE '3+ endorsements (abnormal)'
         END AS bucket
  FROM policy p
  LEFT JOIN (
    SELECT policy_id, COUNT(*) AS endorsement_count
    FROM policy_endorsement GROUP BY policy_id
  ) pe ON pe.policy_id = p.policy_id
)
GROUP BY bucket
ORDER BY bucket;
```

**Expected Result:** 4 rows. The "3+ endorsements (abnormal)" share should be < 10%; otherwise the underwriting workflow needs to be revised.

---

## B9: Full Premium History Trace for a Single Policy

**Subject Area:** B Policy Underwriting

**Business Context:** When renewing a particular policy, underwriters are often asked "why did this policy go up 30% last year?" This query pulls the complete premium_history from initial bind through the most recent change, using a window function to display the cumulative change at each step.

**Category:** Window function
**Difficulty:** Intermediate
**Role:** Underwriter

```sql
SELECT change_event_type, changed_at,
       ROUND(previous_premium_cny, 0) AS prev,
       ROUND(new_premium_cny, 0) AS new,
       ROUND(change_amount_cny, 0) AS delta,
       change_pct,
       change_reason,
       ROUND(SUM(change_amount_cny) OVER (
         ORDER BY changed_at ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ), 0) AS cumulative_change_cny
FROM policy_premium_history
WHERE policy_id = 1
ORDER BY changed_at;
```

**Expected Result:** Usually 2–5 rows (1 initial bind + 0–4 endorsements). cumulative_change_cny shows the total change from inception to today.

---

## B10: Renewal-Decision Accuracy (Decision vs. Subsequent Loss Ratio)

**Subject Area:** B Policy Underwriting

**Business Context:** **Was the renewal decision correct?** Did customers we "renewed + rate-increased" actually see their loss ratio fall? Did customers we declined and went to competitors actually loss more often? This CTE analysis helps the underwriting department back-test the decision model.

**Category:** CTE + multi-table
**Difficulty:** Advanced
**Role:** Underwriting Manager

```sql
WITH dec AS (   -- De-dupe to (company, decision): each company-decision counted once to prevent loss_run doubling
  SELECT DISTINCT p.company_id, rd.decision
  FROM renewal_decision rd
  JOIN policy p ON p.policy_id = rd.policy_id
  WHERE rd.decision_date BETWEEN '2025-01-01' AND '2025-12-31'   -- Decision year (earliest renewal decision in this dataset is 2025-05)
),
lr_next AS (    -- Subsequent (following-year) losses: aggregate loss_run to a single row per company, then JOIN to the decision set without doubling by decision count
  SELECT company_id,
         SUM(total_losses_cny) AS post_loss,
         SUM(total_premium_cny) AS post_prem
  FROM loss_run
  WHERE year = 2026                                              -- Underwriting year after the decision
  GROUP BY company_id
)
SELECT d.decision,
       COUNT(DISTINCT d.company_id) AS company_count,
       ROUND(SUM(lr.post_prem), 0) AS subsequent_premium_cny,
       ROUND(SUM(lr.post_loss), 0) AS subsequent_losses_cny,
       ROUND(SUM(lr.post_loss) * 1.0 / NULLIF(SUM(lr.post_prem), 0), 3) AS subsequent_loss_ratio
FROM dec d
JOIN lr_next lr ON lr.company_id = d.company_id
GROUP BY d.decision
ORDER BY subsequent_loss_ratio DESC;
```

> **Date window (important):** In this dataset, policy `effective_date ≥ 2024-06-21` with a 365-day term, so the earliest expiration is 2025-06,
> meaning **renewal decisions first appear in 2025** (no 2024 decisions). The decision window therefore uses **2025** and subsequent losses come from underwriting year **2026**,
> giving the semantics "2025 renewal decisions → 2026 subsequent loss ratio"; otherwise the query silently returns empty.
> **Fan-out fix:** `dec` de-dupes to (company, decision); `loss_run` is aggregated to one row per company before joining, so values never inflate by decision count.

**Expected Result:** 3 rows (3 decision outcomes). Ideal case: the "renew" bucket should have a lower subsequent LR (preferred customers); "conditional renew" sits in between (the conditions worked); the "decline" bucket has a small sample — note that decisions are at the policy level, so if a company had only some policies declined while others stayed in force, the company can still have a 2026 loss_run, so the "decline" group is not necessarily empty.

---

## B11: Correlation Between Risk Score and Actual Loss Ratio

**Subject Area:** B Policy Underwriting

**Business Context:** **Are the underwriter's risk scores accurate?** If high-score (risky) policies do go on to have high losses and low-score (safe) policies low losses — the scoring model works. If there's no correlation, scoring is essentially arbitrary.

**Category:** CTE + bucketing
**Difficulty:** Advanced
**Role:** Actuary / Data Analyst

```sql
WITH policy_risk AS (
  SELECT p.policy_id, p.current_annual_premium_cny,
         ROUND(AVG(ra.risk_score), 0) AS avg_risk_score
  FROM policy p
  JOIN risk_assessment ra ON ra.policy_id = p.policy_id
  GROUP BY p.policy_id, p.current_annual_premium_cny
),
policy_loss AS (
  SELECT p.policy_id, COALESCE(SUM(cl.paid_amount_cny), 0) AS total_paid
  FROM policy p
  LEFT JOIN claim cl ON cl.policy_id = p.policy_id
  GROUP BY p.policy_id
)
SELECT
  CASE
    WHEN pr.avg_risk_score < 40 THEN 'Low risk (0–39)'
    WHEN pr.avg_risk_score < 60 THEN 'Medium-low (40–59)'
    WHEN pr.avg_risk_score < 75 THEN 'Medium-high (60–74)'
    ELSE 'High risk (75–100)'
  END AS risk_band,
  COUNT(*) AS policy_count,
  ROUND(AVG(pr.avg_risk_score), 1) AS avg_score,
  ROUND(AVG(pl.total_paid * 1.0 / NULLIF(pr.current_annual_premium_cny, 0)), 3) AS avg_loss_ratio
FROM policy_risk pr
JOIN policy_loss pl ON pl.policy_id = pr.policy_id
GROUP BY risk_band
ORDER BY avg_score;
```

**Expected Result:** 4 rows. Ideal: avg_loss_ratio rises monotonically with risk_band (low 0.3 → medium-low 0.5 → medium-high 0.7 → high 0.9). If LR is similar across bands (all around 0.6), the scoring system has failed and needs to be retrained.

---

## B12: Direct vs. Brokered Channel Quality Comparison

**Subject Area:** B Policy Underwriting

**Business Context:** About 15% of policies are direct (broker_id IS NULL); the rest come through brokers. **Direct customers are typically higher-quality** (those reaching out on their own often have clear, well-defined needs), but volume is small. This query quantitatively compares loss ratio and renewal rate between the two channels.

**Category:** Aggregation + comparison
**Difficulty:** Intermediate
**Role:** Director of Distribution

```sql
WITH pol AS (   -- One row per policy (with its summed paid losses) to avoid policy×claim fan-out
  SELECT p.policy_id,
         CASE WHEN p.broker_id IS NULL THEN 'Direct' ELSE 'Brokered' END AS channel,
         p.current_annual_premium_cny,
         (SELECT COALESCE(SUM(cl.paid_amount_cny), 0)
          FROM claim cl WHERE cl.policy_id = p.policy_id) AS paid_cny
  FROM policy p
  WHERE p.status IN ('有效', '已到期')
)
SELECT channel,
       COUNT(*) AS policy_count,
       ROUND(SUM(current_annual_premium_cny), 0) AS total_premium_cny,
       ROUND(SUM(paid_cny), 0) AS total_paid_cny,
       ROUND(SUM(paid_cny) * 1.0
             / NULLIF(SUM(current_annual_premium_cny), 0), 3) AS channel_loss_ratio,
       ROUND(AVG(current_annual_premium_cny), 0) AS avg_premium_per_policy
FROM pol
GROUP BY channel;
```

> **Fan-out fix:** The original `policy LEFT JOIN claim` followed by `SUM/AVG(p.current_annual_premium_cny)` would be inflated by claim rows,
> making `channel_loss_ratio`'s denominator too large and `avg_premium_per_policy` distorted. Here we use a correlated subquery to aggregate paid losses to policy-level inside `pol`, so each policy's premium is counted exactly once.

**Expected Result:** 2 rows. Typical: Direct LR ~0.55, Brokered LR ~0.70. If Direct LR is also high = even self-sourced customers are low quality, possibly because pricing is too loose.

---

## B13: Three-Year Cumulative Loss Ratio per Company

**Subject Area:** C Claims

**Business Context:** Core data for renewal decisions. **A 3-year cumulative LR > 80% almost always leads to decline.** This query outputs each company's total premium, total losses, and cumulative LR over the past 3 years — one of the most frequently run queries by underwriters.

**Category:** Aggregation + JOIN
**Difficulty:** Basic
**Role:** Underwriter

```sql
SELECT c.company_id, c.company_name, c.industry, c.risk_tier,
       SUM(lr.total_premium_cny) AS prem_3y,
       SUM(lr.total_losses_cny)  AS loss_3y,
       ROUND(SUM(lr.total_losses_cny) * 1.0
             / NULLIF(SUM(lr.total_premium_cny), 0), 3) AS loss_ratio_3y,
       SUM(lr.claim_frequency) AS claim_count_3y
FROM company c
JOIN loss_run lr ON lr.company_id = c.company_id
WHERE lr.year >= 2023
GROUP BY c.company_id, c.company_name, c.industry, c.risk_tier
HAVING loss_ratio_3y > 0
ORDER BY loss_ratio_3y DESC
LIMIT 30;
```

**Expected Result:** 30 rows (sorted worst first). loss_ratio_3y > 1.0 = the 3-year losses already exceed premium income, almost certain decline.

---

## B14: Average Days-to-Close (by Claim Type)

**Subject Area:** C Claims

**Business Context:** **Different claim types have different difficulties.** A simple property loss (a burnt machine replaced) closes in 30 days; a bodily injury (employee injured) can take 6 months because of long medical cycles. The Claims Manager uses this view to see which claim types are slow to close and whether staffing is appropriate.

**Category:** Date arithmetic + aggregation
**Difficulty:** Intermediate
**Role:** Claims Manager

```sql
WITH closed_claims AS (
  SELECT cl.claim_id, cl.claim_type, cl.reported_date,
         MAX(ce.event_date) AS closed_at
  FROM claim cl
  JOIN claim_event ce ON ce.claim_id = cl.claim_id
  WHERE cl.status = '已结案' AND ce.event_type = '结案归档'
  GROUP BY cl.claim_id, cl.claim_type, cl.reported_date
)
SELECT claim_type,
       COUNT(*) AS closed_count,
       ROUND(AVG(JULIANDAY(closed_at) - JULIANDAY(reported_date)), 1) AS avg_days_to_close,
       ROUND(MIN(JULIANDAY(closed_at) - JULIANDAY(reported_date)), 1) AS min_days,
       ROUND(MAX(JULIANDAY(closed_at) - JULIANDAY(reported_date)), 1) AS max_days
FROM closed_claims
GROUP BY claim_type
ORDER BY avg_days_to_close DESC;
```

**Expected Result:** ~9 rows (9 claim types). Consider adding dedicated adjusters for claim types with avg_days_to_close > 150.

---

## B15: Top 30 Large Losses

**Subject Area:** C Claims

**Business Context:** **Large losses (paid > 1M CNY)** are events that executives must follow up on — could it have been prevented? Should reinsurance be used to absorb the impact? This query pulls the 30 largest claims for annual CEO post-mortem materials.

**Category:** Sorting + JOIN
**Difficulty:** Basic
**Role:** Director of Claims

```sql
SELECT cl.claim_id, cl.claim_number, c.company_name, c.industry,
       cl.claim_type, cl.incident_date, cl.status,
       ROUND(cl.loss_amount_cny, 0) AS loss_amount,
       ROUND(cl.paid_amount_cny, 0) AS paid_amount,
       ROUND(cl.paid_amount_cny * 100.0 / NULLIF(cl.loss_amount_cny, 0), 1) AS pay_ratio_pct,
       a.full_name AS adjuster_name
FROM claim cl
JOIN policy p ON p.policy_id = cl.policy_id
JOIN company c ON c.company_id = p.company_id
JOIN claim_adjuster a ON a.adjuster_id = cl.adjuster_id
WHERE cl.paid_amount_cny > 1000000
ORDER BY cl.paid_amount_cny DESC
LIMIT 30;
```

**Expected Result:** 30 rows. pay_ratio_pct close to 100% means near-full payment (no haircut during loss adjustment); < 70% indicates substantial cut-backs (possibly partial denials).

---

## B16: Incident-to-Report Delay Analysis (Moral-Hazard Signal)

**Subject Area:** C Claims

**Business Context:** **Reporting delays > 7 days carry moral hazard** — the customer may be assembling evidence, coordinating with witnesses, or even self-handling before reporting. This query outputs the distribution of reporting delays to identify anomalous cases.

**Category:** Date arithmetic + bucketing
**Difficulty:** Intermediate
**Role:** Anti-fraud Analyst

```sql
SELECT
  CASE
    WHEN JULIANDAY(reported_date) - JULIANDAY(incident_date) = 0 THEN 'Same-day reporting'
    WHEN JULIANDAY(reported_date) - JULIANDAY(incident_date) <= 1 THEN 'Within 1 day'
    WHEN JULIANDAY(reported_date) - JULIANDAY(incident_date) <= 3 THEN '2–3 days'
    WHEN JULIANDAY(reported_date) - JULIANDAY(incident_date) <= 7 THEN '4–7 days'
    WHEN JULIANDAY(reported_date) - JULIANDAY(incident_date) <= 14 THEN '8–14 days (warning)'
    ELSE '> 14 days (high risk)'
  END AS reporting_lag,
  COUNT(*) AS claim_count,
  ROUND(AVG(loss_amount_cny), 0) AS avg_loss,
  ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM claim
GROUP BY reporting_lag
ORDER BY MIN(JULIANDAY(reported_date) - JULIANDAY(incident_date));
```

**Expected Result:** 6 rows. The "> 14 days" bucket should typically be < 5%; if abnormally high, investigate whether there's a systemic reporting barrier (for example, slow internal claims intake).

---

## B17: Dangerous Claims with Repeated Reserve Increases

**Subject Area:** C Claims

**Business Context:** Similar to D5, but focused on "magnitude of growth" rather than count. **A reserve that grows from 100K to 1M (10×)** is much more serious than one that grows "from 800K to 1M (25%)." A window function displays the growth trajectory.

**Category:** Aggregation + window
**Difficulty:** Advanced
**Role:** Claims Manager

```sql
WITH reserve_journey AS (
  SELECT cr.claim_id, cr.reserve_date, cr.reserve_amount_cny,
         FIRST_VALUE(cr.reserve_amount_cny) OVER (
           PARTITION BY cr.claim_id ORDER BY cr.reserve_date
         ) AS initial_reserve,
         LAST_VALUE(cr.reserve_amount_cny) OVER (
           PARTITION BY cr.claim_id ORDER BY cr.reserve_date
           ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
         ) AS latest_reserve,
         COUNT(*) OVER (PARTITION BY cr.claim_id) AS adjustment_count
  FROM claim_reserve cr
)
SELECT DISTINCT rj.claim_id, cl.claim_number, c.company_name,
       cl.status,
       ROUND(rj.initial_reserve, 0) AS initial_reserve,
       ROUND(rj.latest_reserve, 0) AS latest_reserve,
       ROUND(rj.latest_reserve / NULLIF(rj.initial_reserve, 0), 2) AS multiplier,
       rj.adjustment_count
FROM reserve_journey rj
JOIN claim cl ON cl.claim_id = rj.claim_id
JOIN policy p ON p.policy_id = cl.policy_id
JOIN company c ON c.company_id = p.company_id
WHERE rj.adjustment_count >= 2
  AND rj.latest_reserve / NULLIF(rj.initial_reserve, 0) > 1.5
ORDER BY multiplier DESC
LIMIT 25;
```

**Expected Result:** 25 rows. multiplier > 3 are severe cases, typically signaling case loss of control (litigation expanding or medical costs exploding).

---

## B18: Claim Status Distribution (per Company)

**Subject Area:** C Claims

**Business Context:** A company's share of "open claims" reflects claims health. **Open > 30%** indicates a processing backlog or contentious cases. At renewal, the underwriter must consider not only historical paid amounts but also the potential payouts of open claims.

**Category:** Pivot aggregation
**Difficulty:** Intermediate
**Role:** Underwriter

```sql
SELECT c.company_name, c.industry,
       COUNT(*) AS total_claims,
       SUM(CASE WHEN cl.status = '已结案' THEN 1 ELSE 0 END) AS closed,
       SUM(CASE WHEN cl.status = '已支付' THEN 1 ELSE 0 END) AS paid,
       SUM(CASE WHEN cl.status IN ('调查中','定损中','已立案') THEN 1 ELSE 0 END) AS open,
       SUM(CASE WHEN cl.status = '已拒赔' THEN 1 ELSE 0 END) AS rejected,
       ROUND(100.0 * SUM(CASE WHEN cl.status IN ('调查中','定损中','已立案') THEN 1 ELSE 0 END)
             / COUNT(*), 1) AS open_pct
FROM company c
JOIN policy p ON p.company_id = c.company_id
JOIN claim cl ON cl.policy_id = p.policy_id
GROUP BY c.company_id, c.company_name, c.industry
HAVING total_claims >= 5
ORDER BY open_pct DESC
LIMIT 30;
```

**Expected Result:** 30 rows (sorted by open share). Companies with open_pct > 40% must factor "potential payouts on open claims" into the renewal decision model.

---

## B19: Denied-Claim Analysis

**Subject Area:** C Claims

**Business Context:** A denied claim is an outcome no one wants — the customer is unhappy and the insurer may end up in litigation. **Why was it denied? Which claim types have the highest denial rate?** Use this query to back-test denial patterns, refine policy wording, and avoid unnecessary disputes.

**Category:** Aggregation + JOIN
**Difficulty:** Intermediate
**Role:** Director of Claims

```sql
SELECT cl.claim_type, p.policy_type,
       COUNT(*) AS rejected_count,
       ROUND(AVG(cl.loss_amount_cny), 0) AS avg_loss_amount,
       ROUND(SUM(cl.loss_amount_cny), 0) AS total_avoided_payout
FROM claim cl
JOIN policy p ON p.policy_id = cl.policy_id
WHERE cl.status = '已拒赔'
GROUP BY cl.claim_type, p.policy_type
ORDER BY rejected_count DESC
LIMIT 25;
```

**Expected Result:** 25 rows. total_avoided_payout is the money "saved" by denials, but it must be balanced — heavy denial volume suggests strict terms and may give the market a reputation for being "hard to collect on," leading to attrition.

---

## B20: Cross-Year Loss-Ratio Trend per Company (Window)

**Subject Area:** C Claims

**Business Context:** Looking at 2024 LR 80% alone isn't the worst case, but if the trajectory was 2022 50% → 2023 65% → 2024 80% — that is **a deteriorating trend**, more dangerous than a single high point. Window functions show year-over-year change.

**Category:** Window function
**Difficulty:** Advanced
**Role:** Underwriting Manager

```sql
WITH yearly AS (
  SELECT company_id, year,
         ROUND(SUM(total_losses_cny) * 1.0 / NULLIF(SUM(total_premium_cny), 0), 3) AS lr
  FROM loss_run
  GROUP BY company_id, year
)
SELECT c.company_name, c.industry,
       y.year, y.lr,
       LAG(y.lr) OVER (PARTITION BY y.company_id ORDER BY y.year) AS prev_lr,
       ROUND(y.lr - LAG(y.lr) OVER (PARTITION BY y.company_id ORDER BY y.year), 3) AS yoy_change
FROM yearly y
JOIN company c ON c.company_id = y.company_id
WHERE y.company_id = 1
ORDER BY y.year;
```

**Expected Result:** Usually 3–5 rows (a single company's annual LR trajectory). Two consecutive years of yoy_change > 0.15 is a "must-rate-up or decline" signal at renewal.

---

## B21: Fraud-Signal Statistics per Company (RAG)

**Subject Area:** D Unstructured

**Business Context:** This query is the core training-label source for the RAG Agent. **It counts the historical frequency of fraud_signal communications per company** and the most common sub-tag — later, this becomes the "abnormal vs. normal account" ground truth for LLM fine-tuning.

**Category:** Aggregation + JOIN
**Difficulty:** Intermediate
**Role:** Anti-fraud Analyst

```sql
SELECT c.company_id, c.company_name, c.industry,
       COUNT(cc.comm_id) AS fraud_comm_count,
       COUNT(DISTINCT cc.claim_id) AS affected_claim_count,
       GROUP_CONCAT(DISTINCT cc.sub_tag) AS sub_tags_seen
FROM company c
JOIN policy p ON p.company_id = c.company_id
JOIN claim cl ON cl.policy_id = p.policy_id
JOIN claim_communication cc ON cc.claim_id = cl.claim_id
WHERE cc.signal_tag = 'fraud_signal'
GROUP BY c.company_id, c.company_name, c.industry
HAVING fraud_comm_count >= 2
ORDER BY fraud_comm_count DESC
LIMIT 30;
```

**Expected Result:** Usually 25–30 rows. Focus on companies with affected_claim_count > 3 (multiple cases displaying fraud signals, indicating a systemic issue).

---

## B22: Loss-Amount Comparison for Claims with Attorney Involvement

**Subject Area:** D Unstructured

**Business Context:** **How much higher is the average payout on claims with attorney involvement versus ordinary claims?** This data is extremely important for the legal department's estimate of "litigation cost vs. settlement cost." If attorney cases pay 50% more, proactive settlement is usually the better choice.

**Category:** Subquery + comparison
**Difficulty:** Intermediate
**Role:** Legal

```sql
SELECT category,
       COUNT(*) AS claim_count,
       ROUND(AVG(paid_amount_cny), 0) AS avg_paid,
       ROUND(AVG(loss_amount_cny), 0) AS avg_loss_reported,
       ROUND(AVG(paid_amount_cny) * 100.0 / NULLIF(AVG(loss_amount_cny), 0), 1) AS pay_rate_pct
FROM (
  SELECT cl.claim_id, cl.paid_amount_cny, cl.loss_amount_cny,
    CASE WHEN EXISTS (
      SELECT 1 FROM claim_communication cc
      WHERE cc.claim_id = cl.claim_id AND cc.signal_tag = 'attorney_involvement'
    ) THEN 'With attorney involvement' ELSE 'No attorney involvement' END AS category
  FROM claim cl
  WHERE cl.status IN ('已结案', '已支付', '已拒赔')
)
GROUP BY category;
```

**Expected Result:** 2 rows. Expect "with attorney involvement" avg_paid to be 30–50% higher, with a higher pay_rate_pct (since insurers are reluctant to push back on adjusted losses in attorney cases).

---

## B23: signal_tag × claim_type Matrix

**Subject Area:** D Unstructured

**Business Context:** **Which lines are most prone to fraud?** Property losses tend toward "loss inflation"; bodily injury tends toward "exaggerated medical bills." This matrix helps the risk analyst aim anti-fraud resources precisely.

**Category:** Pivot
**Difficulty:** Intermediate
**Role:** Risk Analyst

```sql
SELECT cl.claim_type,
       SUM(CASE WHEN cc.signal_tag = 'fraud_signal' THEN 1 ELSE 0 END) AS fraud,
       SUM(CASE WHEN cc.signal_tag = 'dispute_escalation' THEN 1 ELSE 0 END) AS dispute,
       SUM(CASE WHEN cc.signal_tag = 'attorney_involvement' THEN 1 ELSE 0 END) AS attorney,
       SUM(CASE WHEN cc.signal_tag = 'settlement_negotiation' THEN 1 ELSE 0 END) AS settlement,
       SUM(CASE WHEN cc.signal_tag = 'investigation_note' THEN 1 ELSE 0 END) AS investigation,
       SUM(CASE WHEN cc.signal_tag = 'normal_cooperative' THEN 1 ELSE 0 END) AS normal,
       COUNT(*) AS total
FROM claim cl
JOIN claim_communication cc ON cc.claim_id = cl.claim_id
GROUP BY cl.claim_type
ORDER BY fraud DESC;
```

**Expected Result:** 9 rows (9 claim types). Look at the fraud column to see which claim types dominate — those are the anti-fraud priority lines.

---

## B24: Hazard Remediation Overdue List

**Subject Area:** D Unstructured

**Business Context:** Similar to D8, but B24 considers not only "not started" but also "in progress for more than 6 months" as overdue. **These customers must "complete remediation before renewal."**

**Category:** Date arithmetic + CASE
**Difficulty:** Intermediate
**Role:** Risk-Control Manager

```sql
SELECT c.company_name, cl.city, cl.location_name,
       si.inspection_date, si.hazards_identified, si.remediation_status,
       JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) AS days_since,
       CASE
         WHEN si.remediation_status = '未开始'
              AND JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) > 60 THEN 'Severely overdue'
         WHEN si.remediation_status = '进行中'
              AND JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) > 180 THEN 'Progressing too slowly'
         ELSE 'Normal'
       END AS verdict
FROM site_inspection si
JOIN company_location cl ON cl.location_id = si.location_id
JOIN company c ON c.company_id = cl.company_id
WHERE si.hazards_identified IS NOT NULL
  AND si.remediation_status IN ('未开始', '进行中')
  AND JULIANDAY('2026-06-21') - JULIANDAY(si.inspection_date) > 60
ORDER BY days_since DESC;
```

**Expected Result:** Usually 30–80 rows (overdue premises). verdict='Severely overdue' are accounts that must be contacted immediately.

---

## B25: Communication-Author Activity (XOR Pattern)

**Subject Area:** D Unstructured

**Business Context:** This query demonstrates XOR-field handling — **counting how many communications each underwriter / adjuster wrote**. The 'U'||id / 'A'||id prefix trick unifies the ID space.

**Category:** XOR + aggregation
**Difficulty:** Intermediate
**Role:** Data Analyst

```sql
WITH unified AS (
  SELECT CASE WHEN author_underwriter_id IS NOT NULL
              THEN 'U' || author_underwriter_id
              ELSE 'A' || author_adjuster_id END AS author_key,
         CASE WHEN author_underwriter_id IS NOT NULL THEN 'Underwriter'
              ELSE 'Adjuster' END AS author_role,
         comm_id, signal_tag
  FROM claim_communication
)
SELECT author_key, author_role,
       COUNT(*) AS comm_count,
       SUM(CASE WHEN signal_tag = 'fraud_signal' THEN 1 ELSE 0 END) AS fraud_comms,
       SUM(CASE WHEN signal_tag = 'attorney_involvement' THEN 1 ELSE 0 END) AS attorney_comms
FROM unified
GROUP BY author_key, author_role
ORDER BY comm_count DESC
LIMIT 30;
```

**Expected Result:** 30 rows. Adjusters usually dominate (they author most communications). People with a high share of fraud_comms are anti-fraud specialists and could be assigned the toughest cases.

---

## B26: Customer Payment-Behavior Grade Bucketing

**Subject Area:** E Payment

**Business Context:** Bucket customer payment behavior into 4 grades: **Excellent / Good / Average / Poor** — these can serve as plus/minus factors at renewal.

**Category:** CASE + aggregation
**Difficulty:** Intermediate
**Role:** Finance Manager

```sql
WITH cust_pay AS (
  SELECT c.company_id, c.company_name,
         COUNT(pm.payment_id) AS payment_count,
         AVG(pm.days_late) AS avg_days_late,
         SUM(CASE WHEN pm.days_late > 30 THEN 1 ELSE 0 END) AS severe_late_count
  FROM company c
  JOIN policy p ON p.company_id = c.company_id
  JOIN invoice i ON i.policy_id = p.policy_id
  JOIN payment pm ON pm.invoice_id = i.invoice_id
  GROUP BY c.company_id, c.company_name
  HAVING payment_count >= 4
)
SELECT
  CASE
    WHEN avg_days_late <= 0 AND severe_late_count = 0 THEN 'Excellent'
    WHEN avg_days_late <= 7 AND severe_late_count <= 1 THEN 'Good'
    WHEN avg_days_late <= 20 THEN 'Average'
    ELSE 'Poor'
  END AS payment_grade,
  COUNT(*) AS company_count,
  ROUND(AVG(avg_days_late), 1) AS bucket_avg_days_late
FROM cust_pay
GROUP BY payment_grade
ORDER BY bucket_avg_days_late;
```

**Expected Result:** 4 rows. Excellent customers should dominate (>50%). Export the "Poor" customer list and pass it to collections and the renewal team.

---

## B27: Seriously Overdue Customer List + Active Premium

**Subject Area:** E Payment

**Business Context:** **A customer owes substantial premium but also has large policies still in force — the riskiest situation.** If not collected, premium becomes bad debt; if late payment continues during renewal, the regulator may view it as disguised credit-sale.

**Category:** JOIN + aggregation
**Difficulty:** Intermediate
**Role:** Credit Risk

```sql
SELECT c.company_name, c.industry,
       COUNT(DISTINCT i.invoice_id) AS overdue_invoices,
       ROUND(SUM(i.amount_due_cny), 0) AS total_overdue_cny,
       ROUND(c.total_active_premium_cny, 0) AS active_premium_at_risk
FROM company c
JOIN policy p ON p.company_id = c.company_id
JOIN invoice i ON i.policy_id = p.policy_id
WHERE i.status = '逾期'
GROUP BY c.company_id, c.company_name, c.industry,
         c.total_active_premium_cny
HAVING total_overdue_cny > 50000
ORDER BY total_overdue_cny DESC
LIMIT 50;
```

**Expected Result:** 50 rows. Customers with total_overdue / active_premium > 30% are "owing premium equal to 30% of in-force size" — dangerous accounts.

---

## B28: Accounts-Receivable Aging Analysis

**Subject Area:** E Payment

**Business Context:** A staple of the finance monthly report: **accounts receivable bucketed by aging** (0–30 days / 30–60 / 60–90 / 90–180 / > 180). Items > 90 days require bad-debt provisioning.

**Category:** Date bucketing
**Difficulty:** Intermediate
**Role:** Finance Manager

```sql
SELECT
  CASE
    WHEN JULIANDAY('2026-06-21') - JULIANDAY(due_date) <= 0 THEN 'Not yet due'
    WHEN JULIANDAY('2026-06-21') - JULIANDAY(due_date) <= 30 THEN '0–30 days'
    WHEN JULIANDAY('2026-06-21') - JULIANDAY(due_date) <= 60 THEN '30–60 days'
    WHEN JULIANDAY('2026-06-21') - JULIANDAY(due_date) <= 90 THEN '60–90 days'
    WHEN JULIANDAY('2026-06-21') - JULIANDAY(due_date) <= 180 THEN '90–180 days (quasi bad debt)'
    ELSE '> 180 days (bad-debt risk)'
  END AS aging_bucket,
  COUNT(*) AS invoice_count,
  ROUND(SUM(amount_due_cny), 0) AS total_amount_cny
FROM invoice
WHERE status IN ('待支付', '逾期')
GROUP BY aging_bucket
ORDER BY MIN(JULIANDAY('2026-06-21') - JULIANDAY(due_date));
```

**Expected Result:** 6 rows. The "> 180 days" bucket must be fully provisioned as bad debt (per accounting standards).

---

## B29: Correlation Between Payment Behavior and Loss Ratio

**Subject Area:** E Payment

**Business Context:** **Industry rule of thumb: customers who pay late are usually customers with high loss ratios.** Validate this hypothesis. If the correlation is strong, "payment behavior" can be added as a feature in the risk-score input. 

**Category:** CTE + aggregation
**Difficulty:** Advanced
**Role:** RevOps

```sql
WITH pay_band AS (
  SELECT c.company_id,
         CASE
           WHEN AVG(pm.days_late) <= 0 THEN 'On time'
           WHEN AVG(pm.days_late) <= 15 THEN 'Slightly late'
           WHEN AVG(pm.days_late) <= 45 THEN 'Moderately overdue'
           ELSE 'Severely overdue'
         END AS pay_band
  FROM company c
  JOIN policy p ON p.company_id = c.company_id
  JOIN invoice i ON i.policy_id = p.policy_id
  JOIN payment pm ON pm.invoice_id = i.invoice_id
  GROUP BY c.company_id
  HAVING COUNT(pm.payment_id) >= 4
),
lr_band AS (
  SELECT company_id,
         ROUND(SUM(total_losses_cny) * 1.0 / NULLIF(SUM(total_premium_cny), 0), 3) AS lr_3y
  FROM loss_run
  WHERE year >= 2023
  GROUP BY company_id
)
SELECT pb.pay_band,
       COUNT(*) AS company_count,
       ROUND(AVG(lb.lr_3y), 3) AS avg_loss_ratio
FROM pay_band pb
JOIN lr_band lb ON lb.company_id = pb.company_id
GROUP BY pb.pay_band
ORDER BY avg_loss_ratio;
```

**Expected Result:** 4 rows. Expected: "On time" customers LR ~0.60, "Severely overdue" customers LR ~0.85 — hypothesis confirmed. If LRs are similar across buckets, the hypothesis doesn't hold.

---

## B30: Industry Risk Tier vs. Average Loss Ratio

**Subject Area:** F External

**Business Context:** Validate the relationship between `risk_tier` and actual loss ratio. This data can be used to calibrate the "risk tier → premium multiplier" actuarial model.

**Category:** JOIN
**Difficulty:** Basic
**Role:** Actuary

```sql
SELECT c.industry, c.risk_tier,
       COUNT(DISTINCT c.company_id) AS company_count,
       ROUND(AVG(lr.loss_ratio), 3) AS avg_loss_ratio
FROM company c
JOIN loss_run lr ON lr.company_id = c.company_id
WHERE lr.year >= 2024
GROUP BY c.industry, c.risk_tier
ORDER BY c.industry, c.risk_tier;
```

**Expected Result:** ~40 rows (10 industries × 4 tiers). Within the same industry, LR should rise monotonically with risk_tier.

---

## B31: Regulatory Penalty Density Ranking (per Company)

**Subject Area:** F External

**Business Context:** The companies with the most cumulative penalties are high-compliance-risk accounts. Share this list with underwriters so they verify the latest penalty status at renewal.

**Category:** Aggregation + sorting
**Difficulty:** Basic
**Role:** Compliance Manager

```sql
SELECT c.company_name, c.industry,
       COUNT(rf.filing_id) AS violation_count,
       ROUND(SUM(rf.fine_amount_cny), 0) AS total_fines_cny,
       GROUP_CONCAT(DISTINCT rf.agency) AS agencies_involved,
       SUM(CASE WHEN rf.resolution_status = '进行中' THEN 1 ELSE 0 END) AS unresolved_count
FROM company c
JOIN regulatory_filing rf ON rf.company_id = c.company_id
GROUP BY c.company_id, c.company_name, c.industry
ORDER BY violation_count DESC
LIMIT 30;
```

**Expected Result:** 30 rows. violation_count > 5 is extremely high risk — basically should be declined.

---

## B32: Subsequent Loss Ratio of Credit-Downgrade Companies

**Subject Area:** F External

**Business Context:** **Does a credit-rating downgrade actually predict a rising loss ratio?** If so, credit monitoring is an effective early-warning system.

**Category:** CTE + multi-table
**Difficulty:** Advanced
**Role:** RevOps

```sql
WITH downgraded AS (
  SELECT DISTINCT company_id,
         MIN(report_date) AS first_downgrade_date
  FROM third_party_report
  WHERE rating_change = '下调'
    AND report_date BETWEEN '2024-01-01' AND '2024-12-31'
  GROUP BY company_id
),
post_lr AS (
  SELECT lr.company_id,
         ROUND(SUM(lr.total_losses_cny) * 1.0 / NULLIF(SUM(lr.total_premium_cny), 0), 3) AS lr_2025
  FROM loss_run lr WHERE lr.year = 2025
  GROUP BY lr.company_id
),
control_group AS (
  SELECT c.company_id
  FROM company c
  WHERE c.company_id NOT IN (SELECT company_id FROM downgraded)
)
SELECT 'Downgraded companies 2025 LR' AS metric,
       ROUND(AVG(pl.lr_2025), 3) AS avg_lr,
       COUNT(*) AS company_count
FROM downgraded d
JOIN post_lr pl ON pl.company_id = d.company_id
UNION ALL
SELECT 'Control group (no downgrade) 2025 LR' AS metric,
       ROUND(AVG(pl.lr_2025), 3) AS avg_lr,
       COUNT(*) AS company_count
FROM control_group cg
JOIN post_lr pl ON pl.company_id = cg.company_id;
```

**Expected Result:** 2 rows for comparison. If "downgraded" avg_lr is meaningfully higher than the control group, credit monitoring is proven effective.

---

## B33: Policy Portfolio of Heavily Fined Companies

**Subject Area:** F External

**Business Context:** For **companies with total fines > 500K CNY**, which active policies do we still have? Pull the list immediately to assess total exposure.

**Category:** JOIN + aggregation
**Difficulty:** Intermediate
**Role:** Compliance Manager

```sql
WITH high_fine AS (
  SELECT company_id, SUM(fine_amount_cny) AS total_fine
  FROM regulatory_filing
  WHERE filing_date >= DATE('2026-06-21', '-3 years')
  GROUP BY company_id
  HAVING total_fine > 500000
)
SELECT c.company_name, c.industry,
       ROUND(hf.total_fine, 0) AS total_fines_3y,
       COUNT(p.policy_id) AS active_policy_count,
       ROUND(SUM(p.current_annual_premium_cny), 0) AS active_premium_cny
FROM high_fine hf
JOIN company c ON c.company_id = hf.company_id
LEFT JOIN policy p ON p.company_id = c.company_id AND p.status = '有效'
GROUP BY c.company_id, c.company_name, c.industry, hf.total_fine
ORDER BY total_fines_3y DESC;
```

**Expected Result:** Usually 20–40 rows. Companies with active_premium > 300K CNY are joint focus for compliance + underwriting.

---

## B34: Top N Companies by Largest Industry-Benchmark Deviation

**Subject Area:** F External

**Business Context:** Similar to D11, but focused on **the extreme outliers**. Extreme positive deviation (far above industry) → adjust immediately; extreme negative deviation (far better than industry) → these are flagship cases for market expansion.

**Category:** JOIN + sorting
**Difficulty:** Intermediate
**Role:** VP Underwriting

```sql
WITH variance AS (
  SELECT c.company_id, c.company_name, c.industry,
         lr.loss_ratio AS company_lr,
         ib.avg_loss_ratio AS industry_avg,
         lr.loss_ratio - ib.avg_loss_ratio AS abs_var
  FROM loss_run lr
  JOIN company c ON c.company_id = lr.company_id
  JOIN industry_benchmark ib ON ib.industry = c.industry AND ib.year = lr.year
  WHERE lr.year = 2025
)
SELECT * FROM (
  SELECT 'Worst customers (above benchmark)' AS category, * FROM variance ORDER BY abs_var DESC LIMIT 15
)
UNION ALL
SELECT * FROM (
  SELECT 'Benchmark customers (below benchmark)' AS category, * FROM variance ORDER BY abs_var ASC LIMIT 15
);
```

> **SQLite dialect note:** In a compound query (UNION ALL), only the final SELECT can carry `ORDER BY / LIMIT` directly.
> Wrap each branch's `ORDER BY ... LIMIT 15` inside a subquery `SELECT * FROM (...)`, otherwise SQLite raises
> `ORDER BY clause should come after UNION ALL not before`.

**Expected Result:** 30 rows (15 per group). The "Benchmark customers" list can be used by sales for a "better terms at renewal" retention play.

---

## B35: Multi-Dimension Composite Risk-Score Ranking

**Subject Area:** F External

**Business Context:** The ultimate risk score. **Combines five dimensions — financials, losses, compliance, credit, and fraud signals** — into a 0–100 composite risk score that serves as the baseline AI-model feature for renewal decisions.

**Category:** Large composite CTE
**Difficulty:** Advanced
**Role:** Underwriting Manager

```sql
WITH fin_score AS (
  SELECT company_id,
         CASE WHEN MAX(debt_to_equity_ratio) > 2.0 THEN 20
              WHEN MAX(debt_to_equity_ratio) > 1.5 THEN 12
              WHEN MAX(debt_to_equity_ratio) > 1.0 THEN 6
              ELSE 0 END AS fin_pts
  FROM company_financial GROUP BY company_id
),
loss_score AS (
  SELECT company_id,
         CASE WHEN AVG(loss_ratio) > 1.0 THEN 30
              WHEN AVG(loss_ratio) > 0.85 THEN 20
              WHEN AVG(loss_ratio) > 0.70 THEN 10
              ELSE 0 END AS loss_pts
  FROM loss_run WHERE year >= 2023 GROUP BY company_id
),
reg_score AS (
  SELECT company_id,
         CASE WHEN COUNT(*) >= 5 THEN 20
              WHEN COUNT(*) >= 3 THEN 12
              WHEN COUNT(*) >= 1 THEN 5
              ELSE 0 END AS reg_pts
  FROM regulatory_filing
  WHERE filing_date >= DATE('2026-06-21', '-3 years')
  GROUP BY company_id
),
credit_score AS (
  SELECT company_id,
         CASE WHEN credit_rating IN ('BB','B','CCC') THEN 15
              WHEN credit_rating IN ('BBB') THEN 8
              ELSE 0 END AS credit_pts
  FROM third_party_report tpr
  WHERE report_date = (
    SELECT MAX(report_date) FROM third_party_report WHERE company_id = tpr.company_id
  )
),
fraud_score AS (
  SELECT p.company_id,
         CASE WHEN COUNT(cc.comm_id) >= 5 THEN 15
              WHEN COUNT(cc.comm_id) >= 2 THEN 8
              WHEN COUNT(cc.comm_id) >= 1 THEN 3
              ELSE 0 END AS fraud_pts
  FROM policy p
  LEFT JOIN claim cl ON cl.policy_id = p.policy_id
  LEFT JOIN claim_communication cc ON cc.claim_id = cl.claim_id
    AND cc.signal_tag IN ('fraud_signal', 'attorney_involvement')
  GROUP BY p.company_id
)
SELECT c.company_name, c.industry,
       COALESCE(f.fin_pts, 0) AS fin_pts,
       COALESCE(l.loss_pts, 0) AS loss_pts,
       COALESCE(r.reg_pts, 0) AS reg_pts,
       COALESCE(cs.credit_pts, 0) AS credit_pts,
       COALESCE(fr.fraud_pts, 0) AS fraud_pts,
       (COALESCE(f.fin_pts,0) + COALESCE(l.loss_pts,0) + COALESCE(r.reg_pts,0)
        + COALESCE(cs.credit_pts,0) + COALESCE(fr.fraud_pts,0)) AS composite_risk_score
FROM company c
LEFT JOIN fin_score f ON f.company_id = c.company_id
LEFT JOIN loss_score l ON l.company_id = c.company_id
LEFT JOIN reg_score r ON r.company_id = c.company_id
LEFT JOIN credit_score cs ON cs.company_id = c.company_id
LEFT JOIN fraud_score fr ON fr.company_id = c.company_id
ORDER BY composite_risk_score DESC
LIMIT 50;
```

**Expected Result:** 50 rows. composite_risk_score is out of 100; > 60 should go to the renewal underwriting committee, > 80 should almost certainly be declined. Sub-scores can be broken out to identify "which dimension is driving the risk for this company."

---

## Query Category Statistics

| Category | Count | Query IDs |
|----------|-------|-----------|
| Aggregation | 17 | D1, D4, D6, D7, D9, D12, D15, B1, B4, B6, B7, B8, B13, B19, B27, B30, B31 |
| JOIN operations | 14 | D3, D11, B1, B3, B11, B12, B13, B14, B15, B19, B21, B22, B27, B33 |
| Window functions | 6 | D13, B2, B3, B9, B17, B20 |
| Date bucketing / arithmetic | 7 | D1, D4, D8, B14, B16, B24, B28 |
| Subqueries / CTEs | 11 | D1, D10, B5, B10, B11, B22, B26, B29, B32, B33, B35 |
| Pivot | 3 | B18, B23, B25 |
| Advanced (CTE + window combined) | 10 | D10, D13, B5, B10, B11, B17, B20, B29, B32, B35 |

> Note: The table above reflects **capability-dimension coverage**; a single query can belong to multiple categories (e.g., uses both JOIN and aggregation), so row totals sum to more than 50.

## Role Coverage

| Role | Query count | IDs |
|------|-------------|-----|
| CEO / CFO / CRO | 3 | D1, B6, D13 |
| Underwriting Manager / VP | 12 | D2, D4, D6, D11, D14, B5, B8, B10, B20, B30, B34, B35 |
| Underwriter | 5 | D10, B1, B9, B13, B18 |
| Claims Manager / Director | 7 | D5, D15, B14, B15, B17, B19, D9 |
| Anti-fraud / Risk Control / Compliance | 7 | D8, D9, D12, B16, B21, B24, B31 |
| Finance / RevOps | 6 | D7, B26, B27, B28, B29, B32 |
| Distribution / Legal / Actuary | 5 | D3, B11, B12, B22, B30 |

## Difficulty Distribution

| Difficulty | Count | IDs |
|------------|-------|-----|
| Basic | 12 | D4, D8, D15, B1, B4, B6, B7, B8, B13, B15, B30, B31 |
| Intermediate | 28 | D1, D2, D3, D5, D6, D7, D9, D11, D12, D14, B2, B3, B9, B12, B14, B16, B18, B19, B21, B22, B23, B24, B25, B26, B27, B28, B33, B34 |
| Advanced | 10 | D10, D13, B5, B10, B11, B17, B20, B29, B32, B35 |

---

## SQLite Dialect Notes

- Date arithmetic uses `JULIANDAY()` and `DATE(..., '-N months/years')`, which are SQLite-specific. In PostgreSQL, replace with `EXTRACT(EPOCH FROM ...)` or `INTERVAL`.
- `GROUP_CONCAT()` is a SQLite function; PostgreSQL uses `STRING_AGG()`.
- Window functions require SQLite 3.25.0+ (after 2018-09).
- The `FILTER (WHERE ...)` clause requires SQLite 3.30+; otherwise use `CASE WHEN ... THEN 1 END` as a substitute.
- `NULLS LAST` is simulated in SQLite via `ORDER BY col IS NULL, col`.

## Integration with the InsightUnderwriter AI Agent

The roles these queries play in the AI Agent architecture:

1. **Text2SQL Agent training:** Use these 50 queries as (natural-language question → SQL) training pairs; after a few thousand human-supplemented additions, a specialized Text2SQL model can be fine-tuned.
2. **RAG Agent trigger:** When queries like D9 / D10 / B21 / B22 return high-risk signals, trigger RAG retrieval against `claim_communication.content` to extract details.
3. **Decision synthesis Agent:** Use D10 / B35 output as the core evidence for the recommendation conclusion.
4. **Data validation:** When new data is ingested, use these queries for regression testing (verify that key KPIs have not changed in disruptive ways).

A typical workflow example (analogous to ER document 17.8):
- User asks: "Should Company 1 be renewed?"
- AI orchestration: call D10 (comprehensive 360°) + B35 (composite risk score) + D9 (fraud heatmap)
- Output: recommendation + data-source links + key risk points

---

**End of SQL query document.**
