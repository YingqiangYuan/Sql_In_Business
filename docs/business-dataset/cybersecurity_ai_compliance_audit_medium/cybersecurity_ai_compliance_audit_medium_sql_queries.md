# Cybersecurity - AI Compliance Audit System SQL Query Reference

## Overview

This document provides **20 business-oriented SQL queries** designed for the `cybersecurity_ai_compliance_audit_medium` dataset. Each query addresses a realistic question that a business stakeholder might actually raise.

> **Cross-database note:** All queries are written against SQLite 3.x. The table name `user` is a reserved keyword in databases such as PostgreSQL; when migrating, wrap it in double quotes or backticks (e.g. `"user"`). The date functions `julianday()`, `strftime()`, and `date('now')` are SQLite-specific and must be replaced with the equivalent functions of the target database when porting.

> **Time-anchor note:** The dataset uses a dynamic time anchor (the generator run time is "today"). Queries that reference `julianday('now')` or `date('now')` have correct discriminative power when executed shortly after generator run.

> **Business context:** This dataset simulates a single customer tenant on **Sentinel AI Governance** (a fictional SaaS company providing an AI compliance audit platform to mid-to-large enterprises). The queries below revolve around Sentinel's core daily workflows — compliance auditing, risk assessment, incident response, remediation tracking, and model governance. See the companion ER document for the full business backdrop and personas.

---

## Glossary

Compliance-audit terminology is frequently conflated in everyday conversation. This section pins down the meaning used in this document:

| Term | Definition | Notes |
|------|-----------|-------|
| **Risk Tier** | The 4-tier enum on `ai_model.risk_tier`: `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` | "High Risk" in this document is consistently `risk_tier IN ('CRITICAL', 'HIGH')` across all queries |
| **Risk Score** | `likelihood_score × impact_score × severity_weight`, composite score of a single risk_assessment row (0.9 – 45) | An **independent** dimension from risk_tier: risk_tier is a model-level label, risk_score is an assessment-level number |
| **Coverage Rate** | Assessed controls / total controls | Measures "is the audit done"; a **progress** metric, not a compliance one |
| **Compliance Rate** | COMPLIANT / **Applicable** Assessments | Measures "is what we assessed compliant"; a **health** metric |
| **Applicable Assessment** | Assessment with `compliance_status != 'NOT_APPLICABLE'` | NOT_APPLICABLE means "this control doesn't apply to this model"; it **must not** enter the compliance-rate denominator |
| **Stale Audit** | `last_audit_date IS NULL` or > 180 days ago | Core definition of Query 19 |
| **Open Incident** | `status NOT IN ('RESOLVED', 'CLOSED')` | Covers OPEN / INVESTIGATING / CONTAINED |
| **Open Remediation** | `control_status.is_terminal = 0` | Covers PENDING / IN_PROGRESS / DEFERRED |
| **Production Model** | `deployment_env = 'production'` AND `is_active = 1` | Note `production` is lowercase; SQL comparisons are case-sensitive |
| **MTTR** | Mean Time To Resolve = `AVG((julianday(resolved_at) - julianday(reported_at)) * 24)` hours | Meaningful only for incidents already RESOLVED/CLOSED |
| **Overdue** | `due_date < date('now')` AND not yet completed | Requires `is_terminal = 0` to count as "truly overdue" |

---

## Query Usage Scenarios

The table below regroups the 20 queries by **real usage cadence**, so readers know "when to run which query":

| Scenario | Cadence | Queries | Primary user |
|----------|---------|---------|--------------|
| **Daily standup** | Daily | Q9 (high-priority backlog), Q13 (overdue list) | Operations Manager, Operations |
| **Weekly report** | Weekly | Q5 (completion rate), Q10 (audit-log distribution), Q4 (monthly trend), Q18 (assignee workload) | Operations Manager, Security Analyst, Compliance Auditor |
| **Monthly review** | Monthly | Q8 (MTTR), Q15 (type×severity), Q12 (risk-category assessments) | Security Analyst, Operations Manager, Analyst |
| **Quarterly compliance audit** | Quarterly | Q14 (framework coverage & rate), Q19 (audit-coverage check), Q2 (framework control distribution) | Compliance Manager |
| **Executive / board dashboard** | Quarterly | Q1 (high-risk overview), Q17 (production risk summary), Q20 (key metrics) | Executive / C-Level |
| **Incident-triggered investigation** | Ad-hoc | Q16 (user operation trail), Q11 (owner risk responsibility), Q3 (unmitigated high-risk) | Compliance Auditor, Risk Manager |
| **HR governance review** | Ad-hoc | Q7 (department activity) | HR Manager |
| **Model launch / retirement** | Event-driven | Q1 (risk-tier check), Q19 (audit-coverage check), Q6 (risk leaderboard) | Compliance Manager, Analyst |

---

## Cross-Query Consistency Conventions

To make sure readers don't mistake "stylistically varying queries" for "inconsistent semantics", here are the unified conventions that hold across all 20 queries:

| Concept | Unified form | Appears in |
|---------|-------------|-----------|
| "high risk" model | `risk_tier IN ('CRITICAL', 'HIGH')` | Q11, Q20 |
| "production" environment | `deployment_env = 'production'` (**lowercase**) | Q17 |
| "open" incident | `status NOT IN ('RESOLVED', 'CLOSED')` | Q20 |
| "open" remediation | `cs.is_terminal = 0` (JOIN control_status) | Q9, Q13, Q18, Q20 |
| "completed" remediation | `cs.code = 'COMPLETED'` or `status_id = 3` | Q5, Q18 |
| "unmitigated" risk | `mitigation_status = 'NOT_STARTED'` | Q3, Q17, Q20 |
| time relative to "today" | `julianday('now')` or `date('now')` (at runtime) | Q9, Q13, Q19, Q20 |
| divide-by-zero guard | `NULLIF(denominator, 0)` | Q14, Q20 |
| row-inflation guard | `COUNT(DISTINCT CASE WHEN ... THEN id END)` | Q11 |

If you find a query using a form that diverges from the table above, that divergence is **a deliberate choice driven by the business problem** (e.g. Q11's weighted `avg_risk_score`) — and is called out in that query's "fix note" or "semantic note".

---

## Difficulty Ladder

The 20 queries progress from beginner SQL to advanced semantic pitfalls. The table below suggests a learning path:

### Basic (7 queries) — for SQL beginners

| Query | Learning point |
|-------|---------------|
| Q1 High-risk model overview | Basic `GROUP BY` + `SUM(CASE WHEN)` counts |
| Q5 Remediation completion rate | Subquery for total + percentage |
| Q7 Department activity | Single-table aggregation + derived active rate |
| Q9 High-priority backlog | Multi-table JOIN + simple filter |
| Q10 Audit-log distribution | Aggregation + share + `COUNT(DISTINCT)` |
| Q12 Risk-category assessments | LEFT JOIN + multi-column averages |
| Q15 Incident type×severity | Pivot-style multi-column SUM(CASE) |

### Intermediate (9 queries) — multi-table + dates + polymorphism

| Query | Learning point |
|-------|---------------|
| Q2 Framework control implementation | Multi-table JOIN + `GROUP_CONCAT(DISTINCT)` |
| Q3 Unmitigated high-risk | Multi-table JOIN + compound conditions |
| Q4 Monthly trend | `strftime('%Y-%m', ...)` date bucketing |
| Q8 MTTR | `julianday(a) - julianday(b)` date diff + multi-column aggregation |
| Q11 Model-owner risk | ⚠️ **row-inflation pitfall** + `COUNT(DISTINCT CASE)` fix |
| Q13 Overdue list | Date comparison + multi-table JOIN |
| Q16 User-operation trail | LEFT JOIN + LIMIT + time ordering |
| Q17 Production risk summary | Multi-condition filter + LEFT JOIN handles nulls |
| Q19 Model audit coverage | Subquery counts + conditional time branch |

### Advanced (4 queries) — CTE, window functions, business semantics

| Query | Learning point |
|-------|---------------|
| Q6 Model risk leaderboard | CTE + `RANK() OVER` + scalar subquery comparison |
| Q14 Framework coverage & rate | ⚠️ **NOT_APPLICABLE denominator pitfall** + dual-denominator pattern |
| Q18 Assignee workload | Multiple metrics + `RANK() OVER` |
| Q20 Key metrics dashboard | Many scalar subqueries + `NULLIF` divide-by-zero guard |

### Key business-semantic pitfalls (worth re-reading)

- **Q11 row-inflation:** When you `LEFT JOIN` a 1:N downstream table and then use `SUM(CASE WHEN parent.col=...)`, the result gets multiplied by the downstream row count. Fix: `COUNT(DISTINCT CASE WHEN parent.col=... THEN parent.id END)`.
- **Q11 weighted vs equal-weight average:** `AVG(ra.risk_score)` is weighted by assessment row count (models with more assessments dominate), not equal-weight per model. Both semantics are defensible; pick based on the business question.
- **Q14 NOT_APPLICABLE in denominator:** "Control inapplicable" must not be counted as "non-compliant". The compliance-rate denominator must exclude NOT_APPLICABLE; otherwise the number is artificially deflated.
- **Q19 time-anchor drift:** Query 19 compares `julianday('now')` against `last_audit_date`. If the dataset is regenerated 6+ months ago and never re-run, all `last_audit_date` values turn stale and the query's hit rate drifts toward 100%, losing discriminative power. The generator's dynamic anchor is designed to prevent this — but it requires **running queries shortly after regeneration** to keep that power.

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | High-risk model compliance overview | Executive | Aggregation | Basic |
| 2 | Control implementation status by framework | Compliance Manager | Join + Aggregation | Intermediate |
| 3 | Unmitigated high-risk assessments | Risk Manager | Join | Basic |
| 4 | Monthly trend of security incidents | Security Analyst | Date analysis | Intermediate |
| 5 | Remediation action completion-rate statistics | Operations Manager | Aggregation | Basic |
| 6 | Model risk-score leaderboard | Analyst | Window function | Advanced |
| 7 | Per-department user activity analysis | HR Manager | Aggregation | Basic |
| 8 | Incident mean-time-to-resolve analysis | Operations Manager | Date analysis | Intermediate |
| 9 | High-priority pending remediation actions | Operations | Join | Basic |
| 10 | Audit-log action-type distribution | Compliance Auditor | Aggregation | Basic |
| 11 | Model-owner risk-responsibility analysis | Risk Manager | Join + Aggregation | Intermediate |
| 12 | Per-risk-category assessment-volume comparison | Analyst | Aggregation | Basic |
| 13 | Overdue remediation actions list | Operations Manager | Join + Date | Intermediate |
| 14 | Framework compliance-assessment coverage & rate | Compliance Manager | CTE | Advanced |
| 15 | Incident type × severity cross-analysis | Security Analyst | Aggregation | Intermediate |
| 16 | User-operation audit trail | Compliance Auditor | Join | Intermediate |
| 17 | Production-environment model risk summary | Executive | Join + Aggregation | Intermediate |
| 18 | Remediation-assignee workload analysis | Operations Manager | Window function | Advanced |
| 19 | Model audit-coverage check | Compliance Manager | Subquery | Intermediate |
| 20 | Key compliance metrics dashboard | Executive | CTE + Aggregation | Advanced |

---

## Query Details

### Query 1: High-risk model compliance overview

**Business context:**
The CTO or CISO needs a quick read on the overall risk posture of the AI models deployed across the organization. Before a board update or quarterly compliance review, leadership wants a concise overview showing how many models sit in each risk tier and the active/inactive breakdown. This helps gauge aggregate risk exposure and prioritize resource allocation.

**Category:** Aggregation
**Difficulty:** Basic
**Business role:** Executive / C-Level

```sql
-- Count AI models by risk tier and active status
SELECT
    risk_tier,
    SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_models,
    SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) AS inactive_models,
    COUNT(*) AS total_models
FROM ai_model
GROUP BY risk_tier
ORDER BY
    CASE risk_tier
        WHEN 'CRITICAL' THEN 1
        WHEN 'HIGH' THEN 2
        WHEN 'MEDIUM' THEN 3
        WHEN 'LOW' THEN 4
    END;
```

**Expected result:**
Returns 4 rows (CRITICAL, HIGH, MEDIUM, LOW), each showing the number of active models, inactive models, and total models in that tier. Helps executives quickly identify how many CRITICAL and HIGH-tier models exist.

---

### Query 2: Control implementation status by framework

**Business context:**
The compliance manager needs to report control implementation progress for each framework to the audit committee. Different frameworks (NIST AI RMF, GDPR, HIPAA, etc.) have different control requirements; the manager wants to know how many controls each framework defines and how they distribute across categories. This helps identify compliance gaps and resource needs.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business role:** Compliance Manager

```sql
-- Count controls and category distribution per compliance framework
SELECT
    cf.name AS framework_name,
    cf.version,
    cc.category,
    COUNT(*) AS control_count,
    GROUP_CONCAT(DISTINCT cc.priority) AS priorities
FROM compliance_framework cf
JOIN compliance_control cc ON cf.id = cc.framework_id
GROUP BY cf.id, cf.name, cf.version, cc.category
ORDER BY cf.name, cc.category;
```

**Expected result:**
Returns the number of controls per category (Governance, Data Management, etc.) under each framework, plus the set of priorities involved. The compliance manager can spot which framework/category combinations have the most controls and require the most attention.

---

### Query 3: Unmitigated high-risk assessments

**Business context:**
The risk manager reviews unmitigated high-risk items every week. When a risk score exceeds a threshold (e.g. 20) and the status is still NOT_STARTED, these items demand immediate attention. The risk manager needs to reach out to model owners and assessors to push mitigation forward.

**Category:** Join
**Difficulty:** Basic
**Business role:** Risk Manager

```sql
-- Find high-risk-score assessments still in NOT_STARTED state
SELECT
    ra.id AS assessment_id,
    am.model_name,
    am.risk_tier,
    rc.name AS risk_category,
    ra.risk_score,
    ra.mitigation_status,
    u.full_name AS assessor,
    ra.findings,
    ra.assessed_at
FROM risk_assessment ra
JOIN ai_model am ON ra.ai_model_id = am.id
JOIN risk_category rc ON ra.risk_category_id = rc.id
JOIN user u ON ra.assessor_id = u.id
WHERE ra.risk_score >= 20
  AND ra.mitigation_status = 'NOT_STARTED'
ORDER BY ra.risk_score DESC;
```

**Expected result:**
Returns assessments with risk_score ≥ 20 and status NOT_STARTED, ordered by risk_score descending. Includes model name, risk category, assessor, and other details to help the risk manager follow up.

---

### Query 4: Monthly trend of security incidents

**Business context:**
The Security Operations Center (SOC) lead needs to analyze the monthly trend of security incidents. Knowing whether incident counts are trending up or down, and which months are peaks, helps adjust security staffing and budget. This is also a key indicator when reporting security posture to management.

**Category:** Date analysis
**Difficulty:** Intermediate
**Business role:** Security Analyst

```sql
-- Monthly incident count and severity distribution
SELECT
    strftime('%Y-%m', reported_at) AS month,
    COUNT(*) AS total_incidents,
    SUM(CASE WHEN severity = 'CRITICAL' THEN 1 ELSE 0 END) AS critical_count,
    SUM(CASE WHEN severity = 'HIGH' THEN 1 ELSE 0 END) AS high_count,
    SUM(CASE WHEN severity = 'MEDIUM' THEN 1 ELSE 0 END) AS medium_count,
    SUM(CASE WHEN severity = 'LOW' THEN 1 ELSE 0 END) AS low_count
FROM security_incident
GROUP BY strftime('%Y-%m', reported_at)
ORDER BY month;
```

**Expected result:**
Returns monthly incident statistics with severity breakdown. The analyst can plot trend charts to identify peak months and overall direction.

---

### Query 5: Remediation action completion-rate statistics

**Business context:**
The operations manager needs to report remediation progress in the weekly standup. They need to know how many remediation actions are completed, in progress, pending, or deferred, in order to evaluate team execution efficiency and whether additional resources are required. Completion rate is a key operational KPI.

**Category:** Aggregation
**Difficulty:** Basic
**Business role:** Operations Manager

```sql
-- Count remediation actions and their percentages by status
SELECT
    cs.code AS status_code,
    cs.name AS status_name,
    cs.is_terminal,
    COUNT(*) AS action_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM remediation_action), 2) AS percentage
FROM remediation_action ra
JOIN control_status cs ON ra.status_id = cs.id
GROUP BY cs.id, cs.code, cs.name, cs.is_terminal
ORDER BY
    CASE cs.code
        WHEN 'COMPLETED' THEN 1
        WHEN 'IN_PROGRESS' THEN 2
        WHEN 'PENDING' THEN 3
        WHEN 'DEFERRED' THEN 4
        WHEN 'CANCELLED' THEN 5
    END;
```

**Expected result:**
Returns the action count and percentage per status. The operations manager can quickly see the completion rate (COMPLETED percentage) and the ratio of pending work (PENDING + IN_PROGRESS).

---

### Query 6: Model risk-score leaderboard

**Business context:**
The risk analyst needs to identify the AI models carrying the highest risk in the organization. Each model may have multiple risk assessments (one per risk category); the analyst computes per-model average and max risk scores and compares them with the overall average. This helps prioritize remediation of the riskiest models.

**Category:** Window function
**Difficulty:** Advanced
**Business role:** Analyst

```sql
-- Use a CTE to pre-aggregate per model, then apply RANK + LIMIT —
-- this avoids ambiguity in the RANK + LIMIT semantics
WITH model_stats AS (
    SELECT
        am.id,
        am.model_name,
        am.risk_tier,
        am.deployment_env,
        COUNT(ra.id) AS assessment_count,
        ROUND(AVG(ra.risk_score), 2) AS avg_risk_score,
        MAX(ra.risk_score) AS max_risk_score
    FROM ai_model am
    JOIN risk_assessment ra ON am.id = ra.ai_model_id
    WHERE am.is_active = 1
    GROUP BY am.id, am.model_name, am.risk_tier, am.deployment_env
)
SELECT
    model_name,
    risk_tier,
    deployment_env,
    assessment_count,
    avg_risk_score,
    max_risk_score,
    RANK() OVER (ORDER BY avg_risk_score DESC) AS risk_rank,
    ROUND(avg_risk_score - (SELECT AVG(risk_score) FROM risk_assessment), 2) AS vs_overall_avg
FROM model_stats
ORDER BY avg_risk_score DESC
LIMIT 15;
```

**Expected result:**
Returns the top 15 highest-risk models with assessment count, average and max risk scores, and the delta versus the overall average. Positive means above average, negative means below.

---

### Query 7: Per-department user activity analysis

**Business context:**
The HR manager or department leads need to understand user distribution and activity status across departments within the compliance system. This helps gauge each department's engagement with compliance work and whether account cleanup (deactivating inactive accounts) is needed.

**Category:** Aggregation
**Difficulty:** Basic
**Business role:** HR Manager

```sql
-- Per-department user counts and activity status
SELECT
    department,
    COUNT(*) AS total_users,
    SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_users,
    SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) AS inactive_users,
    ROUND(SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS active_rate
FROM user
GROUP BY department
ORDER BY total_users DESC;
```

**Expected result:**
Returns per-department user totals, active/inactive counts, and active rate. Low-active-rate departments may warrant attention.

---

### Query 8: Incident mean-time-to-resolve analysis

**Business context:**
The operations manager needs to measure the security team's response efficiency. Mean Time To Resolve (MTTR) is a key SLA metric. Analyzing MTTR by incident type and severity helps identify which incident classes are slow to handle and may need process improvements or extra resources.

**Category:** Date analysis
**Difficulty:** Intermediate
**Business role:** Operations Manager

```sql
-- Average resolution time (in hours) by incident type and severity
SELECT
    incident_type,
    severity,
    COUNT(*) AS resolved_count,
    ROUND(AVG(
        (julianday(resolved_at) - julianday(reported_at)) * 24
    ), 1) AS avg_resolution_hours,
    ROUND(MIN(
        (julianday(resolved_at) - julianday(reported_at)) * 24
    ), 1) AS min_hours,
    ROUND(MAX(
        (julianday(resolved_at) - julianday(reported_at)) * 24
    ), 1) AS max_hours
FROM security_incident
WHERE resolved_at IS NOT NULL
GROUP BY incident_type, severity
ORDER BY avg_resolution_hours DESC;
```

**Expected result:**
Returns average resolution time (hours) for resolved incidents, grouped by incident type and severity. The operations manager can identify incident types with long MTTR and optimize their handling.

---

### Query 9: High-priority pending remediation actions

**Business context:**
The operations team checks the most urgent pending remediations in the daily morning standup. P1-Critical and P2-High priority actions must be handled first. The team needs to know assignees, due dates, and related controls to follow up and coordinate.

**Category:** Join
**Difficulty:** Basic
**Business role:** Operations

```sql
-- Find high-priority remediation actions that are not yet complete
SELECT
    ra.id,
    ra.title,
    cc.control_id,
    cc.priority,
    cs.name AS status,
    u.full_name AS assigned_to,
    u.department,
    ra.due_date,
    ROUND(julianday(ra.due_date) - julianday('now'), 0) AS days_until_due
FROM remediation_action ra
JOIN compliance_control cc ON ra.control_id = cc.id
JOIN control_status cs ON ra.status_id = cs.id
JOIN user u ON ra.assigned_to_id = u.id
WHERE cs.is_terminal = 0
  AND cc.priority IN ('P1-Critical', 'P2-High')
ORDER BY cc.priority, ra.due_date;
```

**Expected result:**
Returns high-priority (P1, P2) pending remediation actions with due dates and days remaining. Negative values mean overdue and require immediate attention.

---

### Query 10: Audit-log action-type distribution

**Business context:**
The compliance auditor analyzes the distribution of action types in the system to spot anomalous patterns. For example, excessive DELETE operations may indicate data cleanup or potential issues; excessive EXPORT operations may signal data exfiltration risk. This is foundational compliance analysis.

**Category:** Aggregation
**Difficulty:** Basic
**Business role:** Compliance Auditor

```sql
-- Count audit log entries by action type
SELECT
    action_type,
    COUNT(*) AS log_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM audit_log), 2) AS percentage,
    COUNT(DISTINCT user_id) AS unique_users
FROM audit_log
GROUP BY action_type
ORDER BY log_count DESC;
```

**Expected result:**
Returns log count, percentage, and unique-user count per action type. The auditor can identify high-frequency operations and anomalies.

---

### Query 11: Model-owner risk-responsibility analysis

**Business context:**
The risk management team needs to evaluate the risk responsibility carried by each model owner. Some users may own multiple high-risk models, becoming a "single point of risk" in the organization. Identifying these users helps with risk diversification and succession planning.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business role:** Risk Manager

```sql
-- Fix row inflation: use COUNT(DISTINCT CASE WHEN ... END) to avoid the
-- LEFT JOIN risk_assessment multiplying the risk_tier sum by assessment count
SELECT
    u.full_name AS owner_name,
    u.role,
    u.department,
    COUNT(DISTINCT am.id) AS model_count,
    COUNT(DISTINCT CASE WHEN am.risk_tier = 'CRITICAL' THEN am.id END) AS critical_models,
    COUNT(DISTINCT CASE WHEN am.risk_tier = 'HIGH' THEN am.id END) AS high_models,
    ROUND(AVG(ra.risk_score), 2) AS avg_risk_score
FROM user u
JOIN ai_model am ON u.id = am.owner_id
LEFT JOIN risk_assessment ra ON am.id = ra.ai_model_id
WHERE am.is_active = 1
GROUP BY u.id, u.full_name, u.role, u.department
HAVING COUNT(DISTINCT am.id) > 1
ORDER BY critical_models DESC, high_models DESC, model_count DESC;
```

**Expected result:**
Returns users who own multiple active models, with their CRITICAL/HIGH model counts and average risk score. Users with concentrated high risk warrant attention.

> **Fix note:** The original query used `SUM(CASE WHEN am.risk_tier = 'CRITICAL' THEN 1 ELSE 0 END)`, which gets multiplied by the assessment count under `LEFT JOIN risk_assessment` (each model is duplicated by its number of assessments), inflating `critical_models` far above the true value. Switching to `COUNT(DISTINCT CASE WHEN ... THEN am.id END)` deduplicates by model id no matter how the join duplicates rows.

> **`avg_risk_score` semantic note (weighted vs equal-weight):** The `AVG(ra.risk_score)` here is **weighted by assessment row count**—a model with 5 assessments contributes 5 risk_score values to the average, while another with 1 contributes only 1. This reflects "how much cumulative risk was assessed". If the business wants "per-model equal-weight average" (aggregate per model first, then average over models), use a two-level CTE:
> ```sql
> WITH per_model AS (
>     SELECT am.owner_id, am.id, AVG(ra.risk_score) AS model_avg_risk
>     FROM ai_model am JOIN risk_assessment ra ON am.id = ra.ai_model_id
>     WHERE am.is_active = 1 GROUP BY am.owner_id, am.id
> )
> SELECT owner_id, AVG(model_avg_risk) AS owner_equal_weight_avg FROM per_model GROUP BY owner_id;
> ```
> Both semantics are defensible; the choice depends on whether the business question is "which owner carries the largest cumulative risk volume" or "which owner's models average a higher risk level".

---

### Query 12: Per-risk-category assessment-volume comparison

**Business context:**
The risk analyst wants to know which risk categories receive the most assessment attention—a proxy for how much focus each risk type gets. If categories with high severity weight receive few assessments, this may signal a blind spot that needs strengthening.

**Category:** Aggregation
**Difficulty:** Basic
**Business role:** Analyst

```sql
-- Per-risk-category assessment count and average scores
SELECT
    rc.code,
    rc.name,
    rc.severity_weight,
    COUNT(ra.id) AS assessment_count,
    ROUND(AVG(ra.risk_score), 2) AS avg_risk_score,
    ROUND(AVG(ra.likelihood_score), 2) AS avg_likelihood,
    ROUND(AVG(ra.impact_score), 2) AS avg_impact
FROM risk_category rc
LEFT JOIN risk_assessment ra ON rc.id = ra.risk_category_id
GROUP BY rc.id, rc.code, rc.name, rc.severity_weight
ORDER BY assessment_count DESC;
```

**Expected result:**
Returns assessment statistics per risk category. Categories with high severity weight but few assessments may need additional coverage.

---

### Query 13: Overdue remediation actions list

**Business context:**
The operations manager reports overdue remediation actions to management weekly. Overdue items mean risk exposure has exceeded its expected duration and may impact compliance status. Identifying overdue actions, owners, and days overdue helps escalate and reallocate resources.

**Category:** Join + Date
**Difficulty:** Intermediate
**Business role:** Operations Manager

```sql
-- Find overdue but unfinished remediation actions
SELECT
    ra.id,
    ra.title,
    cc.control_id,
    cc.priority,
    cs.name AS status,
    u.full_name AS assigned_to,
    ra.due_date,
    ROUND(julianday('now') - julianday(ra.due_date), 0) AS days_overdue
FROM remediation_action ra
JOIN compliance_control cc ON ra.control_id = cc.id
JOIN control_status cs ON ra.status_id = cs.id
JOIN user u ON ra.assigned_to_id = u.id
WHERE cs.is_terminal = 0
  AND ra.due_date < date('now')
ORDER BY days_overdue DESC;
```

**Expected result:**
Returns all overdue, unfinished remediation actions sorted by days overdue descending. The operations manager can prioritize the longest-overdue items.

---

### Query 14: Framework compliance-assessment coverage & rate

**Business context:**
The compliance manager reports each framework's actual assessment coverage and conformance to the CIO. Two independent metrics matter: (1) **Assessment coverage** = how many controls in the framework have been assessed at least once (measures audit progress); (2) **Compliance rate** = within the **applicable** assessments, the share concluded as COMPLIANT (measures compliance health). Low coverage means audit work is incomplete; high coverage but low compliance rate means many problems were found and remediation pressure is high.

> **Key denominator note:** `NOT_APPLICABLE` means "this control does not apply to this model" — a meta-conclusion of the assessment. It **should not** enter the compliance-rate denominator, or "control inapplicable" would be miscounted as "non-compliant", artificially deflating the rate. This query uses `applicable_assessments` (excluding NOT_APPLICABLE) as the denominator, while also surfacing `total_assessments` (including NOT_APPLICABLE) for comparison.

**Category:** CTE
**Difficulty:** Advanced
**Business role:** Compliance Manager

```sql
-- Use the model_control_assessment bridge table to measure each framework's
-- "assessed scope" and "compliance health" directly.
-- Critical: exclude NOT_APPLICABLE from the compliance-rate denominator
-- (an inapplicable control is not the same as a non-compliant one)
WITH framework_assessments AS (
    SELECT
        cc.framework_id,
        COUNT(DISTINCT cc.id) AS total_controls,
        COUNT(DISTINCT mca.control_id) AS assessed_controls,
        COUNT(mca.id) AS total_assessments,
        SUM(CASE WHEN mca.compliance_status != 'NOT_APPLICABLE'
                 THEN 1 ELSE 0 END) AS applicable_assessments,
        SUM(CASE WHEN mca.compliance_status = 'COMPLIANT' THEN 1 ELSE 0 END) AS compliant_count,
        SUM(CASE WHEN mca.compliance_status = 'PARTIALLY_COMPLIANT' THEN 1 ELSE 0 END) AS partial_count,
        SUM(CASE WHEN mca.compliance_status = 'NON_COMPLIANT' THEN 1 ELSE 0 END) AS non_compliant_count,
        SUM(CASE WHEN mca.compliance_status = 'NOT_APPLICABLE' THEN 1 ELSE 0 END) AS not_applicable_count
    FROM compliance_control cc
    LEFT JOIN model_control_assessment mca ON cc.id = mca.control_id
    GROUP BY cc.framework_id
)
SELECT
    cf.name AS framework_name,
    cf.version,
    fa.total_controls,
    fa.assessed_controls,
    ROUND(fa.assessed_controls * 100.0 / NULLIF(fa.total_controls, 0), 1) AS coverage_pct,
    fa.total_assessments,
    fa.applicable_assessments,
    fa.compliant_count,
    fa.partial_count,
    fa.non_compliant_count,
    fa.not_applicable_count,
    -- Compliance-rate denominator uses applicable_assessments,
    -- excluding "inapplicable" assessments
    ROUND(fa.compliant_count * 100.0 / NULLIF(fa.applicable_assessments, 0), 1) AS compliance_rate_pct
FROM framework_assessments fa
JOIN compliance_framework cf ON fa.framework_id = cf.id
ORDER BY coverage_pct DESC;
```

**Expected result:**
Returns three independent dimensions per framework: (1) coverage = assessed controls / total controls; (2) applicable scope = assessment rows excluding NOT_APPLICABLE; (3) compliance rate = COMPLIANT / applicable assessments. Low coverage → audit gaps; low compliance rate → many problems discovered, heavy remediation load; high NOT_APPLICABLE share → controls and models are poorly matched (many controls simply don't apply). Together they distinguish "audit not done yet" / "audit done, found many problems" / "wrong controls selected" — three very different situations.

---

### Query 15: Incident type × severity cross-analysis

**Business context:**
The security analyst wants to understand the severity distribution of each incident type. For example, are PROMPT_INJECTION incidents mostly HIGH or CRITICAL? This informs response strategy and prioritization per incident class.

**Category:** Aggregation
**Difficulty:** Intermediate
**Business role:** Security Analyst

```sql
-- Cross-tabulate incident type and severity
SELECT
    incident_type,
    SUM(CASE WHEN severity = 'CRITICAL' THEN 1 ELSE 0 END) AS critical,
    SUM(CASE WHEN severity = 'HIGH' THEN 1 ELSE 0 END) AS high,
    SUM(CASE WHEN severity = 'MEDIUM' THEN 1 ELSE 0 END) AS medium,
    SUM(CASE WHEN severity = 'LOW' THEN 1 ELSE 0 END) AS low,
    COUNT(*) AS total
FROM security_incident
GROUP BY incident_type
ORDER BY total DESC;
```

**Expected result:**
Returns severity distribution per incident type. The analyst can spot which incident types are typically more severe and need more urgent response.

---

### Query 16: User-operation audit trail

**Business context:**
When investigating a potential compliance violation, the compliance auditor must trace all operations performed by a specific user. This query produces the full operational timeline — action types, entities involved, and IP addresses — for forensic analysis.

**Category:** Join
**Difficulty:** Intermediate
**Business role:** Compliance Auditor

```sql
-- Trace the operation history of a specific user (example: user id = 5)
SELECT
    al.timestamp,
    u.full_name,
    u.role,
    al.action_type,
    al.entity_type,
    al.entity_id,
    am.model_name,
    al.details,
    al.ip_address
FROM audit_log al
JOIN user u ON al.user_id = u.id
LEFT JOIN ai_model am ON al.ai_model_id = am.id
WHERE al.user_id = 5
ORDER BY al.timestamp DESC
LIMIT 50;
```

**Expected result:**
Returns the most recent 50 operations of the specified user with full details. The auditor can reconstruct the user's operational timeline and spot anomalies.

> **Polymorphic entity_id note:** `al.entity_id` is paired with `al.entity_type`. To join back to the real record via `(entity_type, entity_id)`, the application layer must select the target table based on `entity_type` (there is no schema-level FK constraint).

---

### Query 17: Production-environment model risk summary

**Business context:**
CTOs and CISOs care most about risk in production AI models. Compared with development and testing environments, production issues directly impact business and customers. This query summarizes production model risk, helping leadership understand the real business risk exposure.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business role:** Executive

```sql
-- Summarize risk assessments for production-environment models
SELECT
    am.risk_tier,
    COUNT(DISTINCT am.id) AS model_count,
    COUNT(ra.id) AS total_assessments,
    ROUND(AVG(ra.risk_score), 2) AS avg_risk_score,
    SUM(CASE WHEN ra.mitigation_status = 'NOT_STARTED' THEN 1 ELSE 0 END) AS unmitigated,
    SUM(CASE WHEN ra.mitigation_status = 'MITIGATED' THEN 1 ELSE 0 END) AS mitigated
FROM ai_model am
LEFT JOIN risk_assessment ra ON am.id = ra.ai_model_id
WHERE am.deployment_env = 'production'
  AND am.is_active = 1
GROUP BY am.risk_tier
ORDER BY
    CASE am.risk_tier
        WHEN 'CRITICAL' THEN 1
        WHEN 'HIGH' THEN 2
        WHEN 'MEDIUM' THEN 3
        WHEN 'LOW' THEN 4
    END;
```

**Expected result:**
Returns risk-assessment summaries for production models by risk tier, including average risk score and mitigation status distribution. Executives can focus on unmitigated assessments within CRITICAL/HIGH tiers.

---

### Query 18: Remediation-assignee workload analysis

**Business context:**
The operations manager evaluates whether remediation assignments are balanced. Some people may be overloaded while others are relatively idle. This analysis helps rebalance workloads and ensure timely completion.

**Category:** Window function
**Difficulty:** Advanced
**Business role:** Operations Manager

```sql
-- Analyze workload distribution across remediation assignees
SELECT
    u.full_name,
    u.role,
    u.department,
    COUNT(*) AS total_assigned,
    SUM(CASE WHEN cs.is_terminal = 0 THEN 1 ELSE 0 END) AS open_actions,
    SUM(CASE WHEN cs.code = 'COMPLETED' THEN 1 ELSE 0 END) AS completed,
    ROUND(SUM(CASE WHEN cs.code = 'COMPLETED' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS completion_rate,
    RANK() OVER (ORDER BY SUM(CASE WHEN cs.is_terminal = 0 THEN 1 ELSE 0 END) DESC) AS workload_rank
FROM remediation_action ra
JOIN user u ON ra.assigned_to_id = u.id
JOIN control_status cs ON ra.status_id = cs.id
GROUP BY u.id, u.full_name, u.role, u.department
HAVING COUNT(*) >= 2
ORDER BY open_actions DESC;
```

**Expected result:**
Returns remediation statistics per assignee — total assigned, open count, completed count, and completion rate. The workload rank helps identify the most overloaded individuals.

---

### Query 19: Model audit-coverage check

**Business context:**
The compliance manager must ensure every active model is periodically audited. Models that have never been audited, or whose last audit was more than six months ago, need scheduling. This is a critical check for continuous compliance.

> **Scope note:** This query does not additionally require "registered for more than 6 months" for never-audited models — any model with `last_audit_date IS NULL` is included. This means recently registered models also appear in the result; the compliance manager should consult `created_at` to judge actual audit urgency. To strictly filter for "models registered more than 6 months ago that still need auditing", add `AND julianday('now') - julianday(am.created_at) > 180` to the WHERE clause.

**Category:** Subquery
**Difficulty:** Intermediate
**Business role:** Compliance Manager

```sql
-- Find models that need auditing (never audited or last audit > 180 days ago)
SELECT
    am.model_name,
    am.version,
    am.model_type,
    am.risk_tier,
    am.deployment_env,
    u.full_name AS owner,
    am.created_at,
    am.last_audit_date,
    CASE
        WHEN am.last_audit_date IS NULL THEN 'Never audited'
        ELSE CAST(ROUND(julianday('now') - julianday(am.last_audit_date)) AS INTEGER) || ' days ago'
    END AS audit_status,
    (SELECT COUNT(*) FROM risk_assessment WHERE ai_model_id = am.id) AS assessment_count
FROM ai_model am
JOIN user u ON am.owner_id = u.id
WHERE am.is_active = 1
  AND (
    am.last_audit_date IS NULL
    OR julianday('now') - julianday(am.last_audit_date) > 180
  )
ORDER BY
    CASE WHEN am.last_audit_date IS NULL THEN 0 ELSE 1 END,
    am.last_audit_date;
```

**Expected result:**
Returns active models needing audit, prioritizing never-audited models first. The compliance manager can plan upcoming audits accordingly. Because the dataset uses a dynamic time anchor, this query's hit rate should land between 20-30% (~20% never audited + ~10% already stale), preserving discriminative power.

---

### Query 20: Key compliance metrics dashboard

**Business context:**
The CTO or CISO needs a consolidated compliance dashboard summarizing key indicators across multiple dimensions. This query bundles all the key numbers used in management weekly or monthly reports into a single result row, ready to drive a dashboard.

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business role:** Executive / C-Level

```sql
-- Consolidated compliance metrics dashboard
WITH metrics AS (
    SELECT
        (SELECT COUNT(*) FROM ai_model WHERE is_active = 1) AS active_models,
        (SELECT COUNT(*) FROM ai_model WHERE is_active = 1 AND risk_tier IN ('CRITICAL', 'HIGH')) AS high_risk_models,
        (SELECT COUNT(*) FROM risk_assessment) AS total_assessments,
        (SELECT COUNT(*) FROM risk_assessment WHERE mitigation_status = 'NOT_STARTED') AS unmitigated_risks,
        (SELECT COUNT(*) FROM security_incident WHERE status NOT IN ('RESOLVED', 'CLOSED')) AS open_incidents,
        (SELECT COUNT(*) FROM security_incident WHERE severity = 'CRITICAL' AND status NOT IN ('RESOLVED', 'CLOSED')) AS critical_open_incidents,
        (SELECT COUNT(*) FROM remediation_action ra JOIN control_status cs ON ra.status_id = cs.id WHERE cs.is_terminal = 0) AS open_remediations,
        (SELECT COUNT(*) FROM remediation_action ra JOIN control_status cs ON ra.status_id = cs.id WHERE cs.is_terminal = 0 AND ra.due_date < date('now')) AS overdue_remediations,
        (SELECT COUNT(DISTINCT framework_id) FROM compliance_control) AS frameworks_in_use,
        (SELECT COUNT(*) FROM user WHERE is_active = 1) AS active_users,
        (SELECT COUNT(*) FROM model_control_assessment WHERE compliance_status = 'NON_COMPLIANT') AS non_compliant_assessments
)
SELECT
    active_models AS 'Active Models',
    high_risk_models AS 'High-Risk Models',
    ROUND(high_risk_models * 100.0 / NULLIF(active_models, 0), 1) AS 'High-Risk %',
    total_assessments AS 'Total Assessments',
    unmitigated_risks AS 'Unmitigated Risks',
    open_incidents AS 'Open Incidents',
    critical_open_incidents AS 'CRITICAL Open Incidents',
    open_remediations AS 'Open Remediations',
    overdue_remediations AS 'Overdue Remediations',
    frameworks_in_use AS 'Frameworks In Use',
    active_users AS 'Active Users',
    non_compliant_assessments AS 'Non-Compliant Control Assessments'
FROM metrics;
```

**Expected result:**
Returns a single row containing every key metric. Executives can see at a glance: high-risk model share, unmitigated risk count, CRITICAL open incidents, overdue remediations, model-control non-compliance count, and more. All division denominators are wrapped in `NULLIF(..., 0)` to prevent division-by-zero.

---

## Query Category Summary

| Category | Count | Query IDs |
|----------|-------|-----------|
| Aggregation | 5 | 1, 5, 7, 10, 12 |
| Join | 3 | 3, 9, 16 |
| Window function | 2 | 6, 18 |
| Date/time analysis | 3 | 4, 8, 13 |
| Subquery / CTE | 3 | 14, 19, 20 |
| Join + Aggregation | 4 | 2, 11, 15, 17 |

## Business Role Coverage

| Role | Count | Query IDs |
|------|-------|-----------|
| Executive / C-Level | 3 | 1, 17, 20 |
| Compliance Manager | 3 | 2, 14, 19 |
| Risk Manager | 2 | 3, 11 |
| Operations Manager | 4 | 5, 8, 13, 18 |
| Operations | 1 | 9 |
| Analyst | 2 | 6, 12 |
| Security Analyst | 2 | 4, 15 |
| Compliance Auditor | 2 | 10, 16 |
| HR Manager | 1 | 7 |

**Total:** 3+3+2+4+1+2+2+2+1 = 20 ✓ (each query belongs to exactly one role)

---

## Notes

- All queries are written in SQLite 3.x syntax.
- The table name `user` is a reserved keyword in databases such as PostgreSQL; it must be quoted when migrating.
- The date functions `julianday()`, `strftime()`, and `date('now')` are SQLite-specific; porting to other databases requires using the target dialect equivalents (e.g. PostgreSQL's `EXTRACT`, `AGE`, `NOW()`).
- The numeric prefix in TSV filenames indicates the load order (topological sort).
- The dataset uses a dynamic time anchor: absolute dates update on each regeneration; running queries shortly after generator run keeps `julianday('now')` aligned with data dates.
