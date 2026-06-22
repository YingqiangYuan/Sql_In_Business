# Digital Lending - AI Credit Approval Assistant SQL Queries Reference

## Overview

This document provides **20 business-oriented SQL queries** designed for the `digital_lending_credit_approval_assistant_high` dataset. Each query addresses a real question that stakeholders in a lending operation might ask.

**Use Cases:**
- **Text-to-SQL Demo:** Train LLMs to convert natural language to these SQL patterns
- **Agent Tool Calls:** Provide these as tool definitions for LLM agents
- **Interview Showcase:** Demonstrate understanding of financial data analysis

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | Daily Approval Rate Trend | Executive | Aggregation + Date | Intermediate |
| 2 | Product Performance Dashboard | Manager | Aggregation + Join | Basic |
| 3 | High-Risk Applications This Week | Operations | Join + Filter | Basic |
| 4 | Underwriter Workload Distribution | Manager | Aggregation | Basic |
| 5 | Credit Score Distribution by Decision | Analyst | Window Function | Intermediate |
| 6 | Top Decline Reasons | Analyst | Aggregation + String | Intermediate |
| 7 | Average Time to Decision | Operations | Aggregation + Date | Intermediate |
| 8 | Revenue by Channel | Finance | Aggregation + Join | Basic |
| 9 | Fraud Flag Resolution Rate | Operations | Aggregation | Basic |
| 10 | Similar Case Lookup | Agent | Subquery + Join | Intermediate |
| 11 | Rule Trigger Frequency | Analyst | Aggregation + Join | Intermediate |
| 12 | Income Verification Gap | Manager | CTE + Join | Advanced |
| 13 | DTI Analysis by Product | Analyst | Window Function | Advanced |
| 14 | Application Funnel Conversion | Executive | CTE | Advanced |
| 15 | State-wise Lending Volume | Finance | Aggregation + Join | Basic |
| 16 | Document Verification Backlog | Operations | Filter + Join | Basic |
| 17 | AI Confidence vs Actual Outcomes | Analyst | Join + Aggregation | Intermediate |
| 18 | Month-over-Month Growth | Executive | Window Function | Advanced |
| 19 | Repeat Applicant Analysis | Analyst | Subquery | Intermediate |
| 20 | Risk Rule Effectiveness | Analyst | CTE + Join | Advanced |

---

## Query Details

### Query 1: Daily Approval Rate Trend

**Business Context:**
The Chief Risk Officer reviews daily approval rates to monitor if the underwriting team is too lenient or too strict. Sudden changes might indicate policy drift, system issues, or market shifts. This metric is tracked in daily stand-ups and executive dashboards.

**Category:** Aggregation + Date Analysis
**Difficulty:** Intermediate
**Business Role:** Executive (CRO, CEO)

```sql
-- Daily approval rate for the last 30 days
SELECT
    DATE(decision_at) AS decision_date,
    COUNT(*) AS total_decisions,
    SUM(CASE WHEN is_approved = 1 THEN 1 ELSE 0 END) AS approved_count,
    ROUND(100.0 * SUM(CASE WHEN is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate_pct
FROM approval_decision
WHERE decision_at >= DATE('now', '-30 days')
GROUP BY DATE(decision_at)
ORDER BY decision_date DESC;
```

**Expected Result Description:**
Returns a daily breakdown showing total decisions, approvals, and approval percentage. A healthy lending operation typically shows 55-65% approval rates. Significant daily variation (>10%) warrants investigation.

---

### Query 2: Product Performance Dashboard

**Business Context:**
Product managers need to understand which loan products are performing well in terms of volume, approval rates, and average loan amounts. This helps with product strategy, pricing decisions, and marketing budget allocation.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Manager (Product Manager)

```sql
-- Loan product performance summary
SELECT
    p.name AS product_name,
    COUNT(la.id) AS application_count,
    SUM(CASE WHEN s.code = 'APPROVED' OR s.code = 'FUNDED' THEN 1 ELSE 0 END) AS approved_count,
    ROUND(100.0 * SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate,
    ROUND(AVG(la.requested_amount), 2) AS avg_requested_amount,
    ROUND(AVG(la.approved_amount), 2) AS avg_approved_amount
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
JOIN application_status s ON la.status_id = s.id
GROUP BY p.id, p.name
ORDER BY application_count DESC;
```

**Expected Result Description:**
Shows each product's volume, approval rate, and average amounts. Personal loans typically have highest volume but lower amounts. Mortgages have lower volume but highest amounts.

---

### Query 3: High-Risk Applications This Week

**Business Context:**
Risk operations managers start each day reviewing high-risk applications that need immediate attention. These are flagged by the automated system and require manual review before proceeding. Missing these could lead to fraud losses or compliance issues.

**Category:** Join + Filter
**Difficulty:** Basic
**Business Role:** Operations (Risk Operations Manager)

```sql
-- High-risk applications needing review this week
SELECT
    la.application_number,
    a.first_name || ' ' || a.last_name AS applicant_name,
    p.name AS product_name,
    la.requested_amount,
    ad.risk_score,
    rl.name AS risk_level,
    ad.ai_recommendation,
    la.submitted_at
FROM loan_application la
JOIN approval_decision ad ON la.id = ad.application_id
JOIN risk_level rl ON ad.risk_level_id = rl.id
JOIN applicant a ON la.applicant_id = a.id
JOIN loan_product p ON la.product_id = p.id
JOIN application_status s ON la.status_id = s.id
WHERE rl.code IN ('HIGH', 'VERY_HIGH')
  AND s.code IN ('PENDING', 'IN_REVIEW')
  AND la.submitted_at >= DATE('now', '-7 days')
ORDER BY ad.risk_score DESC
LIMIT 20;
```

**Expected Result Description:**
Lists pending high-risk applications with applicant info, requested amount, risk score, and AI recommendation. Operators use this to prioritize their review queue.

---

### Query 4: Underwriter Workload Distribution

**Business Context:**
Operations directors need to ensure underwriting workload is distributed evenly across the team. Uneven distribution leads to burnout, delays, and inconsistent decisions. This query helps with staffing and workflow optimization.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Manager (Operations Director)

```sql
-- Underwriter workload for manual decisions
SELECT
    ad.reviewer_id AS underwriter,
    COUNT(*) AS total_reviews,
    SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) AS approvals,
    SUM(CASE WHEN ad.is_approved = 0 THEN 1 ELSE 0 END) AS declines,
    ROUND(100.0 * SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate
FROM approval_decision ad
JOIN decision_type dt ON ad.decision_type_id = dt.id
WHERE dt.is_auto = 0
  AND ad.reviewer_id IS NOT NULL
GROUP BY ad.reviewer_id
ORDER BY total_reviews DESC;
```

**Expected Result Description:**
Shows each underwriter's total reviews and approval rate. Significant variance in approval rates between underwriters may indicate training needs or inconsistent policy application.

---

### Query 5: Credit Score Distribution by Decision

**Business Context:**
Credit risk analysts want to understand the credit score distribution for approved vs. declined applications. This helps validate that the credit policy is working as intended and identify if there are edge cases where good credits are being declined.

**Category:** Window Function
**Difficulty:** Intermediate
**Business Role:** Analyst (Credit Risk Analyst)

```sql
-- Credit score percentiles by approval decision
SELECT
    CASE WHEN ad.is_approved = 1 THEN 'Approved' ELSE 'Declined' END AS decision,
    COUNT(*) AS count,
    MIN(cr.fico_score) AS min_score,
    ROUND(AVG(cr.fico_score), 0) AS avg_score,
    MAX(cr.fico_score) AS max_score
FROM loan_application la
JOIN approval_decision ad ON la.id = ad.application_id
JOIN applicant a ON la.applicant_id = a.id
JOIN credit_report cr ON a.id = cr.applicant_id
WHERE cr.bureau = 'Experian'  -- Use one bureau for consistency
GROUP BY ad.is_approved
ORDER BY decision;
```

**Expected Result Description:**
Shows credit score statistics split by approval decision. Approved applications should have significantly higher average scores. If overlap is too large, credit policy may need adjustment.

---

### Query 6: Top Decline Reasons

**Business Context:**
Compliance officers and product managers need to understand why applications are being declined. This helps identify if policies are too restrictive, if there are documentation issues, or if certain customer segments are being underserved.

**Category:** Aggregation + String Manipulation
**Difficulty:** Intermediate
**Business Role:** Analyst (Compliance Analyst)

```sql
-- Top decline reasons analysis
WITH decline_reasons AS (
    SELECT
        ad.application_id,
        ad.decline_codes,
        ad.decision_reason
    FROM approval_decision ad
    WHERE ad.is_approved = 0
      AND ad.decline_codes IS NOT NULL
)
SELECT
    decline_codes,
    COUNT(*) AS occurrence_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM decline_reasons), 2) AS pct_of_declines
FROM decline_reasons
GROUP BY decline_codes
ORDER BY occurrence_count DESC
LIMIT 10;
```

**Expected Result Description:**
Lists the most common decline code combinations. High DTI and low credit scores typically dominate. Unusual patterns (e.g., high fraud flags) warrant investigation.

---

### Query 7: Average Time to Decision

**Business Context:**
Customer experience teams track time-to-decision as a key metric. Faster decisions lead to higher conversion rates and customer satisfaction. This query helps identify bottlenecks in the approval process.

**Category:** Aggregation + Date Calculation
**Difficulty:** Intermediate
**Business Role:** Operations (Customer Experience Manager)

```sql
-- Average time from submission to decision by product and channel
SELECT
    p.name AS product_name,
    la.channel,
    COUNT(*) AS decision_count,
    ROUND(AVG(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS avg_hours_to_decision,
    ROUND(MIN(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS min_hours,
    ROUND(MAX(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS max_hours
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
WHERE la.decision_at IS NOT NULL
GROUP BY p.name, la.channel
ORDER BY product_name, avg_hours_to_decision;
```

**Expected Result Description:**
Shows average decision time in hours by product and channel. Web/mobile should be faster than branch. Personal loans should be faster than mortgages. Long times indicate process issues.

---

### Query 8: Revenue Projection by Channel

**Business Context:**
Finance teams need to project interest revenue by acquisition channel for budgeting and marketing ROI analysis. This helps allocate marketing spend to the most profitable channels.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Finance (FP&A Analyst)

```sql
-- Projected monthly interest revenue by channel
SELECT
    la.channel,
    COUNT(*) AS funded_loans,
    SUM(la.approved_amount) AS total_funded_amount,
    ROUND(AVG(la.approved_interest_rate), 2) AS avg_rate,
    ROUND(SUM(la.monthly_payment), 2) AS total_monthly_payment,
    ROUND(SUM(la.monthly_payment * 12 * (la.approved_interest_rate / 100)), 2) AS est_annual_interest
FROM loan_application la
JOIN application_status s ON la.status_id = s.id
WHERE s.code = 'FUNDED'
  AND la.approved_amount IS NOT NULL
GROUP BY la.channel
ORDER BY total_funded_amount DESC;
```

**Expected Result Description:**
Shows funded volume and estimated interest revenue by channel. Web typically leads in volume, but branch may have higher average loan sizes.

---

### Query 9: Fraud Flag Resolution Rate

**Business Context:**
Fraud operations managers track how quickly fraud flags are being resolved. Unresolved flags create operational backlogs and delay funding. High resolution rates with low false positive rates indicate effective fraud detection.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Operations (Fraud Operations Manager)

```sql
-- Fraud flag resolution metrics by type
SELECT
    flag_type,
    severity,
    COUNT(*) AS total_flags,
    SUM(CASE WHEN is_resolved = 1 THEN 1 ELSE 0 END) AS resolved_count,
    ROUND(100.0 * SUM(CASE WHEN is_resolved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS resolution_rate,
    ROUND(AVG(
        CASE WHEN is_resolved = 1
        THEN JULIANDAY(resolved_at) - JULIANDAY(flagged_at)
        ELSE NULL END
    ), 2) AS avg_days_to_resolve
FROM fraud_flag
GROUP BY flag_type, severity
ORDER BY total_flags DESC;
```

**Expected Result Description:**
Shows fraud flag counts and resolution rates by type and severity. Critical flags should have highest resolution rates. Long resolution times for high-severity flags indicate staffing issues.

---

### Query 10: Similar Case Lookup for Agent

**Business Context:**
When an AI agent is reviewing a new application, it queries for similar historical cases to provide context. This helps underwriters understand how similar applications were handled and what the outcomes were.

**Category:** Subquery + Join
**Difficulty:** Intermediate
**Business Role:** Agent (AI Credit Assistant)

```sql
-- Find similar historical cases for a given application
-- Replace :application_id with actual ID
SELECT
    sc.similarity_score,
    similar_la.application_number AS similar_app_number,
    p.name AS product_name,
    similar_la.requested_amount,
    CASE WHEN ad.is_approved = 1 THEN 'Approved' ELSE 'Declined' END AS outcome,
    ad.decision_reason,
    cr.fico_score,
    sc.matching_factors
FROM similar_case sc
JOIN loan_application similar_la ON sc.similar_application_id = similar_la.id
JOIN approval_decision ad ON similar_la.id = ad.application_id
JOIN loan_product p ON similar_la.product_id = p.id
JOIN applicant a ON similar_la.applicant_id = a.id
JOIN credit_report cr ON a.id = cr.applicant_id
WHERE sc.source_application_id = 1  -- Replace with actual application ID
  AND cr.bureau = 'Experian'
ORDER BY sc.similarity_score DESC
LIMIT 5;
```

**Expected Result Description:**
Returns top 5 most similar historical applications with their outcomes. Agent uses this to say: "I found 5 similar cases - 4 were approved with similar credit profiles."

---

### Query 11: Rule Trigger Frequency Analysis

**Business Context:**
Risk policy analysts review which rules are triggering most frequently to understand if policies are calibrated correctly. Rules that never trigger may be obsolete. Rules that always trigger may be too broad.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Analyst (Risk Policy Analyst)

```sql
-- Rule trigger frequency and impact
SELECT
    rr.rule_code,
    rr.name AS rule_name,
    rr.category,
    rr.severity,
    COUNT(*) AS total_evaluations,
    SUM(CASE WHEN re.triggered = 1 THEN 1 ELSE 0 END) AS times_triggered,
    ROUND(100.0 * SUM(CASE WHEN re.triggered = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS trigger_rate
FROM rule_evaluation re
JOIN risk_rule rr ON re.rule_id = rr.id
GROUP BY rr.id, rr.rule_code, rr.name, rr.category, rr.severity
ORDER BY times_triggered DESC;
```

**Expected Result Description:**
Shows each rule's trigger frequency. Hard-stop rules should have low trigger rates (<10%). Warning rules may have higher rates (15-30%). Rules with 0% or 100% trigger rates need review.

---

### Query 12: Income Verification Gap Analysis

**Business Context:**
Compliance requires income verification for loans above certain thresholds. This query identifies applications where income wasn't verified but should have been, flagging potential compliance gaps.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Manager (Compliance Manager)

```sql
-- Applications that may need income verification
WITH verification_required AS (
    SELECT
        la.id AS application_id,
        la.application_number,
        la.requested_amount,
        ei.is_verified,
        ei.annual_income,
        p.name AS product_name
    FROM loan_application la
    JOIN applicant a ON la.applicant_id = a.id
    JOIN employment_info ei ON a.id = ei.applicant_id
    JOIN loan_product p ON la.product_id = p.id
    JOIN application_status s ON la.status_id = s.id
    WHERE la.requested_amount > 50000
      AND s.code IN ('APPROVED', 'FUNDED')
)
SELECT
    product_name,
    COUNT(*) AS total_high_value,
    SUM(CASE WHEN is_verified = 1 THEN 1 ELSE 0 END) AS verified_count,
    SUM(CASE WHEN is_verified = 0 THEN 1 ELSE 0 END) AS unverified_count,
    ROUND(100.0 * SUM(CASE WHEN is_verified = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS verification_gap_pct
FROM verification_required
GROUP BY product_name
ORDER BY verification_gap_pct DESC;
```

**Expected Result Description:**
Shows percentage of high-value loans approved without income verification. Compliance requires this to be under 5% for certain products. Higher rates need remediation.

---

### Query 13: DTI Analysis by Product with Percentiles

**Business Context:**
Risk analysts need to understand DTI distributions to set appropriate thresholds. This helps identify if certain products are attracting over-leveraged borrowers and need policy adjustments.

**Category:** Window Function
**Difficulty:** Advanced
**Business Role:** Analyst (Credit Risk Analyst)

```sql
-- DTI distribution analysis by product
SELECT
    p.name AS product_name,
    COUNT(*) AS app_count,
    ROUND(AVG(la.debt_to_income_ratio), 2) AS avg_dti,
    ROUND(MIN(la.debt_to_income_ratio), 2) AS min_dti,
    ROUND(MAX(la.debt_to_income_ratio), 2) AS max_dti,
    SUM(CASE WHEN la.debt_to_income_ratio <= 30 THEN 1 ELSE 0 END) AS dti_under_30,
    SUM(CASE WHEN la.debt_to_income_ratio > 30 AND la.debt_to_income_ratio <= 43 THEN 1 ELSE 0 END) AS dti_30_to_43,
    SUM(CASE WHEN la.debt_to_income_ratio > 43 THEN 1 ELSE 0 END) AS dti_over_43
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
WHERE la.debt_to_income_ratio IS NOT NULL
GROUP BY p.name
ORDER BY avg_dti DESC;
```

**Expected Result Description:**
Shows DTI distribution buckets by product. Qualified mortgages require DTI under 43%. High percentages above 43% indicate policy violations or exceptions.

---

### Query 14: Application Funnel Conversion

**Business Context:**
Executive leadership tracks the application funnel to understand where applicants drop off. This is a key metric for investor reporting and operational improvement initiatives.

**Category:** CTE
**Difficulty:** Advanced
**Business Role:** Executive (CEO, COO)

```sql
-- Application funnel analysis
WITH status_counts AS (
    SELECT
        s.code AS status_code,
        s.name AS status_name,
        COUNT(*) AS count
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY s.id, s.code, s.name
),
total_apps AS (
    SELECT SUM(count) AS total FROM status_counts
)
SELECT
    sc.status_name,
    sc.count,
    ROUND(100.0 * sc.count / ta.total, 2) AS pct_of_total,
    CASE sc.status_code
        WHEN 'PENDING' THEN 'Stage 1: Pending'
        WHEN 'IN_REVIEW' THEN 'Stage 2: In Review'
        WHEN 'APPROVED' THEN 'Stage 3: Approved'
        WHEN 'FUNDED' THEN 'Stage 4: Funded'
        WHEN 'DECLINED' THEN 'Exit: Declined'
        WHEN 'CANCELLED' THEN 'Exit: Cancelled'
        ELSE 'Other'
    END AS funnel_stage
FROM status_counts sc
CROSS JOIN total_apps ta
ORDER BY
    CASE sc.status_code
        WHEN 'PENDING' THEN 1
        WHEN 'IN_REVIEW' THEN 2
        WHEN 'APPROVED' THEN 3
        WHEN 'FUNDED' THEN 4
        ELSE 5
    END;
```

**Expected Result Description:**
Shows application counts at each stage. A healthy funnel might show: 5% Pending, 5% In Review, 35% Approved, 10% Funded, 25% Declined, 10% Cancelled, 5% Expired.

---

### Query 15: State-wise Lending Volume

**Business Context:**
Finance and compliance teams need to track lending volume by state for regulatory reporting and geographic risk concentration analysis. Some states have specific lending regulations.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Finance (Regulatory Reporting Analyst)

```sql
-- Lending volume by state
SELECT
    a.state,
    COUNT(la.id) AS application_count,
    SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approved_count,
    SUM(la.approved_amount) AS total_approved_amount,
    ROUND(AVG(la.approved_amount), 2) AS avg_loan_amount
FROM loan_application la
JOIN applicant a ON la.applicant_id = a.id
JOIN application_status s ON la.status_id = s.id
WHERE a.state IS NOT NULL
GROUP BY a.state
ORDER BY total_approved_amount DESC
LIMIT 15;
```

**Expected Result Description:**
Shows top 15 states by lending volume. Large states (CA, TX, FL, NY) typically dominate. Concentration >25% in one state may indicate geographic risk.

---

### Query 16: Document Verification Backlog

**Business Context:**
Operations teams need to track document verification backlog to ensure timely processing. Delays in document verification directly impact time-to-funding and customer satisfaction.

**Category:** Filter + Join
**Difficulty:** Basic
**Business Role:** Operations (Document Processing Manager)

```sql
-- Documents pending verification
SELECT
    d.doc_type,
    COUNT(*) AS pending_count,
    MIN(d.uploaded_at) AS oldest_upload,
    ROUND(AVG(JULIANDAY('now') - JULIANDAY(d.uploaded_at)), 1) AS avg_days_pending
FROM document d
JOIN loan_application la ON d.application_id = la.id
JOIN application_status s ON la.status_id = s.id
WHERE d.verification_status = 'pending'
  AND s.code IN ('PENDING', 'IN_REVIEW')
GROUP BY d.doc_type
ORDER BY pending_count DESC;
```

**Expected Result Description:**
Shows document verification backlog by type. Income proofs and bank statements typically have longest queues. Documents pending >3 days need expedited processing.

---

### Query 17: AI Confidence vs Actual Outcomes

**Business Context:**
Data science teams evaluate AI model performance by comparing confidence scores to actual outcomes. This helps identify if the model needs recalibration and builds trust in AI recommendations.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst (Data Science / ML Engineer)

```sql
-- AI confidence score accuracy analysis
SELECT
    CASE
        WHEN ad.ai_confidence < 0.7 THEN 'Low (<70%)'
        WHEN ad.ai_confidence < 0.85 THEN 'Medium (70-85%)'
        ELSE 'High (>85%)'
    END AS confidence_bucket,
    COUNT(*) AS total_decisions,
    SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) AS approvals,
    ROUND(100.0 * SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate,
    ROUND(AVG(ad.ai_confidence), 3) AS avg_confidence
FROM approval_decision ad
WHERE ad.ai_confidence IS NOT NULL
GROUP BY confidence_bucket
ORDER BY avg_confidence;
```

**Expected Result Description:**
Shows how approval rates correlate with AI confidence. High confidence recommendations should have clear outcomes (high approval for approve recommendations). Misalignment indicates model drift.

---

### Query 18: Month-over-Month Application Growth

**Business Context:**
Executive leadership tracks MoM growth to understand business trajectory. This metric is reported to the board and investors. Declining growth triggers strategic reviews.

**Category:** Window Function
**Difficulty:** Advanced
**Business Role:** Executive (CEO, CFO)

```sql
-- Month-over-month application and approval growth
WITH monthly_stats AS (
    SELECT
        strftime('%Y-%m', submitted_at) AS month,
        COUNT(*) AS applications,
        SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approvals,
        SUM(approved_amount) AS approved_volume
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY strftime('%Y-%m', submitted_at)
)
SELECT
    month,
    applications,
    approvals,
    approved_volume,
    LAG(applications) OVER (ORDER BY month) AS prev_month_apps,
    ROUND(100.0 * (applications - LAG(applications) OVER (ORDER BY month)) /
          LAG(applications) OVER (ORDER BY month), 2) AS app_growth_pct,
    ROUND(100.0 * (approved_volume - LAG(approved_volume) OVER (ORDER BY month)) /
          LAG(approved_volume) OVER (ORDER BY month), 2) AS volume_growth_pct
FROM monthly_stats
ORDER BY month DESC
LIMIT 12;
```

**Expected Result Description:**
Shows last 12 months with MoM growth rates. Healthy growth is 5-15% MoM. Negative growth for 2+ consecutive months warrants strategic review.

---

### Query 19: Repeat Applicant Analysis

**Business Context:**
Marketing and risk teams want to understand repeat applicant behavior. Repeat customers have lower acquisition costs but may also indicate credit seeking behavior that elevates risk.

**Category:** Subquery
**Difficulty:** Intermediate
**Business Role:** Analyst (Marketing Analyst)

```sql
-- Repeat applicant analysis
WITH applicant_apps AS (
    SELECT
        applicant_id,
        COUNT(*) AS application_count,
        MIN(submitted_at) AS first_app,
        MAX(submitted_at) AS last_app,
        SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approved_count
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY applicant_id
)
SELECT
    CASE
        WHEN application_count = 1 THEN 'Single Application'
        WHEN application_count = 2 THEN '2 Applications'
        WHEN application_count >= 3 THEN '3+ Applications'
    END AS applicant_type,
    COUNT(*) AS applicant_count,
    SUM(application_count) AS total_applications,
    ROUND(AVG(approved_count * 1.0 / application_count), 2) AS avg_approval_rate
FROM applicant_apps
GROUP BY applicant_type
ORDER BY applicant_count DESC;
```

**Expected Result Description:**
Shows applicant distribution by application frequency. Most should be single applicants. High percentage of 3+ applicants may indicate credit seeking or poor product fit.

---

### Query 20: Risk Rule Effectiveness Analysis

**Business Context:**
Risk policy teams need to evaluate if rules are effectively predicting risk. Rules that trigger but don't correlate with actual declines may need adjustment. This analysis informs annual policy reviews.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Analyst (Risk Policy Analyst)

```sql
-- Evaluate rule effectiveness: do triggered rules correlate with declines?
WITH rule_outcomes AS (
    SELECT
        re.rule_id,
        rr.rule_code,
        rr.name AS rule_name,
        rr.severity,
        re.triggered,
        ad.is_approved
    FROM rule_evaluation re
    JOIN risk_rule rr ON re.rule_id = rr.id
    JOIN loan_application la ON re.application_id = la.id
    JOIN approval_decision ad ON la.id = ad.application_id
)
SELECT
    rule_code,
    rule_name,
    severity,
    SUM(CASE WHEN triggered = 1 THEN 1 ELSE 0 END) AS triggered_count,
    SUM(CASE WHEN triggered = 1 AND is_approved = 0 THEN 1 ELSE 0 END) AS triggered_and_declined,
    ROUND(100.0 * SUM(CASE WHEN triggered = 1 AND is_approved = 0 THEN 1 ELSE 0 END) /
          NULLIF(SUM(CASE WHEN triggered = 1 THEN 1 ELSE 0 END), 0), 2) AS decline_rate_when_triggered,
    SUM(CASE WHEN triggered = 0 AND is_approved = 0 THEN 1 ELSE 0 END) AS not_triggered_but_declined
FROM rule_outcomes
GROUP BY rule_id, rule_code, rule_name, severity
HAVING triggered_count > 0
ORDER BY triggered_count DESC;
```

**Expected Result Description:**
Shows correlation between rule triggers and declines. Hard-stop rules should have >90% decline rate when triggered. Low correlation (<50%) suggests rule is not predictive and needs review.

---

## Query Category Summary

| Category | Count | Query Numbers |
|----------|-------|---------------|
| Aggregation | 5 | 2, 4, 8, 9, 15 |
| Join Operations | 5 | 2, 3, 10, 11, 17 |
| Window Functions | 3 | 5, 13, 18 |
| Date/Time Analysis | 3 | 1, 7, 8 |
| Subquery/CTE | 4 | 10, 12, 14, 20 |

## Business Role Coverage

| Role | Count | Query Numbers |
|------|-------|---------------|
| Executive (C-Level) | 3 | 1, 14, 18 |
| Manager | 4 | 2, 4, 12, 16 |
| Analyst | 7 | 5, 6, 11, 13, 17, 19, 20 |
| Operations | 4 | 3, 7, 9, 16 |
| Finance | 2 | 8, 15 |

## Difficulty Distribution

| Difficulty | Count | Query Numbers |
|------------|-------|---------------|
| Basic | 7 | 2, 3, 4, 8, 9, 15, 16 |
| Intermediate | 8 | 1, 5, 6, 7, 10, 11, 17, 19 |
| Advanced | 5 | 12, 13, 14, 18, 20 |

---

## Notes

- All queries are written for SQLite 3.x syntax
- Queries can be adapted for PostgreSQL/MySQL with minor modifications
- Date functions use SQLite's `DATE()`, `JULIANDAY()`, and `strftime()` functions
- For production use, add appropriate indexes on frequently filtered columns
- Query 10 requires a parameter (`:application_id`) - replace with actual value when testing
