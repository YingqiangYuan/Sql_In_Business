# Prior Authorization Operations — Business SQL Queries

**Dataset:** `health_insurance_prior_authorization_high`
**Engine:** SQLite (all queries are SQLite-compatible)
**Total Queries:** 30
**Reference Date (TODAY):** resolved at generation time via
`date.today()`. The generator re-anchors timestamps to the system date
on every run, so every `DATE('now', '-N days')` filter returns
non-empty results whenever the queries are executed soon after a regen.

---

## Query Index

| # | Title | Category | Difficulty | Role |
|---|---|---|---|---|
|  1 | Daily PA Request Volume by Status | Aggregation + Date | Basic | Operations |
|  2 | Approval Rate by Metal Tier | Join + Aggregation | Basic | Executive |
|  3 | Top Denial Codes by Frequency (JSON unnest) | Aggregation + JSON | Intermediate | Analyst |
|  4 | Reviewer Productivity by Role | Join + Aggregation | Basic | Manager |
|  5 | Average Turnaround Hours by Urgency | Join + Aggregation + Date | Intermediate | Manager |
|  6 | SLA Breach Rate by Urgency | Join + Aggregation | Intermediate | Operations |
|  7 | Provider Approval Rate Outliers | Join + Aggregation | Intermediate | Manager |
|  8 | In-Network vs Out-of-Network Approval Rates | Join + Aggregation | Basic | Finance |
|  9 | PA-to-Claim Conversion (Leakage) | Join + Aggregation | Intermediate | Finance |
| 10 | Appeal Volume by Level | Aggregation | Basic | Operations |
| 11 | Appeal Overturn Rate by Level | Aggregation | Basic | Manager |
| 12 | Multi-Level Appeal Flow Funnel | CTE + Aggregation | Advanced | Analyst |
| 13 | Specialty-Level Denial Heatmap | Join + Aggregation | Intermediate | Analyst |
| 14 | Top 10 Procedures by Request Volume | Join + Aggregation | Basic | Operations |
| 15 | Confidence Score Quartiles by Decision | Window (NTILE) | Intermediate | Analyst |
| 16 | Monthly PA Volume Trend with MoM Growth | Window (LAG) | Intermediate | Executive |
| 17 | 6-Month Decision Mix Drift | CTE + Window | Advanced | Executive |
| 18 | Pending Requests Aging with SLA Risk | Date + Join | Intermediate | Operations |
| 19 | Members with Multiple PA Requests (Chronic Cohort) | Subquery | Basic | Analyst |
| 20 | Reviewer Workload Balance | CTE + Window (RANK) | Advanced | Manager |
| 21 | Policy Application Rate by Category | Join + JSON | Intermediate | Analyst |
| 22 | Members Approaching Coverage End | Date + Join | Intermediate | Operations |
| 23 | Auto-Rule vs Human Decision Outcomes | Join + Aggregation | Intermediate | Executive |
| 24 | Clinical Note Type Distribution | Aggregation + Subquery | Basic | Operations |
| 25 | Low-Confidence Extracted Facts for QA Review | Join + Filter | Basic | Analyst |
| 26 | Top 10 Providers by Authorized Spend | Join + Aggregation | Intermediate | Finance |
| 27 | Member Cost-Share by Metal Tier | Join + Aggregation | Intermediate | Finance |
| 28 | Appeal Recovery Dollars (Overturned Denials) | CTE + Join | Advanced | Finance |
| 29 | Stalled Requests Past SLA but Not Decided | Date + Subquery | Advanced | Operations |
| 30 | Denial Reason Pareto (Cumulative %) | Window + JSON | Advanced | Analyst |

---

## Queries

### Query 1: Daily PA Request Volume by Status

**Category:** Aggregation + Date
**Difficulty:** Basic
**Business Role:** Operations

**Business Context:**
The operations team runs this report every morning at 8 AM to size the day's
review queue. Volume spikes (Monday mornings, post-holiday) drive same-day
staffing decisions, and the status mix flags whether enough cases are
clearing review vs. piling up in `pending` / `in_review`. Any sustained
shift in the status mix is escalated to the operations director.

**SQL:**
```sql
SELECT
    DATE(submitted_at)            AS submission_date,
    status,
    COUNT(*)                      AS request_count
FROM pa_requests
WHERE submitted_at >= DATE('now', '-30 days')
GROUP BY DATE(submitted_at), status
ORDER BY submission_date DESC, request_count DESC;
```

**Expected Result:**
A daily breakdown of the last 30 days. Status values come from the
`pa_requests.status` enum: `approved` / `denied` / `pended` / `appealed` /
`withdrawn` (with rare `pending` / `in_review`, since the generator
suppresses those for older submissions). With ~2 requests/day per status,
typical days show 4–8 rows.

---

### Query 2: Approval Rate by Metal Tier

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Executive

**Business Context:**
Approval rates by metal tier feed Meridian's quarterly product review.
Lower-tier (Bronze) plans typically have stricter medical-necessity
enforcement than Platinum, and any tier showing an approval rate >10
percentage points outside its peers is investigated for either policy
miscalibration or unusual provider behavior.

**SQL:**
```sql
SELECT
    pl.metal_tier,
    COUNT(*)                                                          AS total_decisions,
    SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
             THEN 1 ELSE 0 END)                                       AS approved,
    SUM(CASE WHEN d.decision = 'denied' THEN 1 ELSE 0 END)            AS denied,
    ROUND(100.0 * SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
                           THEN 1 ELSE 0 END) / COUNT(*), 2)          AS approval_rate_pct
FROM pa_decisions d
JOIN pa_requests  r  ON d.request_id = r.request_id
JOIN members      m  ON r.member_id  = m.member_id
JOIN plans        pl ON m.plan_id    = pl.plan_id
GROUP BY pl.metal_tier
ORDER BY approval_rate_pct DESC;
```

**Expected Result:**
Four rows (Bronze / Silver / Gold / Platinum). Approval rate is tier-tilted
by design: Bronze ~50%, Silver ~61%, Gold ~68%, Platinum ~84%.

---

### Query 3: Top Denial Codes by Frequency (JSON Unnest)

**Category:** Aggregation + JSON
**Difficulty:** Intermediate
**Business Role:** Analyst

**Business Context:**
The denial code (CARC/RARC) is the **structured** reason behind a denial —
unlike the free-text `decision_reason_text`, it clusters cleanly. The
denial-management analyst publishes this list monthly: codes accounting for
>10% of denials become candidates for provider re-education or policy
clarification.

**SQL:**
```sql
SELECT
    je.value                                  AS denial_code,
    COUNT(*)                                  AS occurrences,
    ROUND(100.0 * COUNT(*) /
          SUM(COUNT(*)) OVER (), 2)           AS pct_of_total
FROM pa_decisions d, json_each(d.denial_codes_json) je
WHERE d.denial_codes_json IS NOT NULL
  AND d.decided_at >= DATE('now', '-6 months')
GROUP BY je.value
ORDER BY occurrences DESC;
```

**Expected Result:**
~9 rows (one per CARC/RARC code). Top code (e.g., `N-130`) typically
~15–18% of all denial-code mentions; long tail of codes each ~5–10%.

---

### Query 4: Reviewer Productivity by Role

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Manager

**Business Context:**
The medical operations manager tracks decisions made by each reviewer role
to measure automation rate. `auto_rule` decisions cost ~$2 each;
`medical_director` decisions cost ~$80 each. A sustained climb in
medical-director share means either rule coverage is shrinking or case
complexity is rising — both of which require action.

**SQL:**
```sql
SELECT
    rv.role,
    COUNT(d.decision_id)                                              AS decisions,
    ROUND(100.0 * COUNT(d.decision_id) /
          SUM(COUNT(d.decision_id)) OVER (), 2)                       AS pct_of_total,
    ROUND(AVG(d.confidence_score), 3)                                 AS avg_confidence,
    SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
             THEN 1 ELSE 0 END)                                       AS approved_count,
    ROUND(100.0 * SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
                           THEN 1 ELSE 0 END) / COUNT(d.decision_id), 2)
                                                                      AS approval_rate_pct
FROM reviewers rv
JOIN pa_decisions d ON d.reviewer_id = rv.reviewer_id
WHERE d.decided_at >= DATE('now', '-90 days')
GROUP BY rv.role
ORDER BY decisions DESC;
```

**Expected Result:**
Four roles. `clinical_reviewer` and `auto_rule` should dominate (~60% +
~30% of decisions). `medical_director` and `external_reviewer` are smaller
but show the lowest approval rates because they handle escalations.

---

### Query 5: Average Turnaround Hours by Urgency

**Category:** Join + Aggregation + Date
**Difficulty:** Intermediate
**Business Role:** Manager

**Business Context:**
Turnaround time vs SLA is the headline operational metric. The SLA director
publishes this weekly. Average >50% of the SLA window for any urgency tier
triggers a process review.

**SQL:**
```sql
-- Uses pa_decisions.tat_hours, the materialized turnaround-time field,
-- so we don't recompute JULIANDAY differences in every query.
SELECT
    r.urgency,
    sla.sla_hours,
    COUNT(*)                  AS decided_requests,
    ROUND(AVG(d.tat_hours), 2) AS avg_hours_to_decide,
    ROUND(MIN(d.tat_hours), 2) AS min_hours,
    ROUND(MAX(d.tat_hours), 2) AS max_hours
FROM pa_requests   r
JOIN pa_decisions  d   ON d.request_id = r.request_id
JOIN sla_config    sla ON sla.urgency  = r.urgency
WHERE r.submitted_at >= DATE('now', '-90 days')
GROUP BY r.urgency, sla.sla_hours
ORDER BY
    CASE r.urgency
        WHEN 'emergent' THEN 1
        WHEN 'urgent'   THEN 2
        WHEN 'routine'  THEN 3
    END;
```

**Expected Result:**
Three rows. `emergent` average should be near 1 hour (SLA = 2);
`urgent` averages around 30–50 hours (SLA = 72); `routine` averages
around 100–200 hours (SLA = 336).

---

### Query 6: SLA Breach Rate by Urgency

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Operations

**Business Context:**
A breach in `emergent` urgency can directly delay patient care; one breach
in 100 routine cases is normal noise. This report drives operational
escalations and is reviewed in the daily ops huddle.

**SQL:**
```sql
-- Uses pa_decisions.sla_breached, the materialized breach flag.
SELECT
    r.urgency,
    sla.sla_hours,
    COUNT(*)                                              AS total_decisions,
    SUM(CASE WHEN d.sla_breached THEN 1 ELSE 0 END)       AS breaches,
    ROUND(100.0 * SUM(CASE WHEN d.sla_breached THEN 1 ELSE 0 END)
                / COUNT(*), 2)                            AS breach_rate_pct
FROM pa_requests  r
JOIN pa_decisions d   ON d.request_id = r.request_id
JOIN sla_config   sla ON sla.urgency  = r.urgency
WHERE r.submitted_at >= DATE('now', '-90 days')
GROUP BY r.urgency, sla.sla_hours
ORDER BY breach_rate_pct DESC;
```

**Expected Result:**
By construction the generator inserts a ~10% breach tail. Expect each
urgency tier to show a breach rate around 8–12%.

---

### Query 7: Provider Approval Rate Outliers

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Manager

**Business Context:**
Provider network managers identify providers whose requests are
disproportionately denied (suggesting poor documentation, off-policy
prescribing, or fraud), and those with abnormally high approval rates
(potential rubber-stamp risk worth auditing). Both ends of the distribution
are followed up.

**SQL:**
```sql
SELECT
    p.npi,
    p.provider_name,
    p.specialty,
    p.in_network,
    COUNT(d.decision_id)                                              AS total_decisions,
    SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
             THEN 1 ELSE 0 END)                                       AS approved,
    ROUND(100.0 * SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
                           THEN 1 ELSE 0 END) / COUNT(d.decision_id), 2)
                                                                      AS approval_rate_pct
FROM providers     p
JOIN pa_requests   r ON r.provider_npi = p.npi
JOIN pa_decisions  d ON d.request_id   = r.request_id
WHERE r.submitted_at >= DATE('now', '-180 days')
GROUP BY p.npi, p.provider_name, p.specialty, p.in_network
HAVING COUNT(d.decision_id) >= 5
ORDER BY approval_rate_pct ASC, total_decisions DESC
LIMIT 20;
```

**Expected Result:**
20 providers with at least 5 decisions in the last 180 days. Lowest
approval rates (often 30–45%) are flagged for follow-up; the list is
naturally biased toward out-of-network providers and specialties like
Oncology / Pain Management.

---

### Query 8: In-Network vs Out-of-Network Approval Rates

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Finance

**Business Context:**
Finance tracks the approval-rate gap between in-network and OON providers
to estimate cost exposure: OON approvals lead to balance-billing
complaints and higher allowed amounts. A gap >15 points triggers a network
adequacy review.

**SQL:**
```sql
SELECT
    p.in_network,
    COUNT(d.decision_id)                                              AS total_decisions,
    SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
             THEN 1 ELSE 0 END)                                       AS approved,
    SUM(CASE WHEN d.decision = 'denied' THEN 1 ELSE 0 END)            AS denied,
    ROUND(100.0 * SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
                           THEN 1 ELSE 0 END) / COUNT(d.decision_id), 2)
                                                                      AS approval_rate_pct,
    ROUND(AVG(d.confidence_score), 3)                                 AS avg_confidence
FROM providers     p
JOIN pa_requests   r ON r.provider_npi = p.npi
JOIN pa_decisions  d ON d.request_id   = r.request_id
WHERE r.submitted_at >= DATE('now', '-180 days')
GROUP BY p.in_network
ORDER BY p.in_network DESC;
```

**Expected Result:**
Two rows. With 85% of providers in-network, the in-network row should hold
~85% of decisions and show a higher approval rate than the OON row.

---

### Query 9: PA-to-Claim Conversion (Leakage)

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Finance

**Business Context:**
"PA approved but no claim ever filed" is leakage: the member was authorized
but never received the service. Some leakage is normal (scheduling delays,
member changing mind); persistent high leakage indicates either pre-auth
fatigue or providers gaming the system. The CFO uses this as a leading
indicator of reserve over-statement.

**SQL:**
```sql
SELECT
    COUNT(DISTINCT d.decision_id)                                     AS approved_decisions,
    COUNT(DISTINCT c.claim_id)                                        AS claims_filed,
    ROUND(100.0 * COUNT(DISTINCT c.claim_id) /
                  COUNT(DISTINCT d.decision_id), 2)                   AS conversion_pct,
    COUNT(DISTINCT d.decision_id) - COUNT(DISTINCT c.decision_id)     AS leakage_count
FROM pa_decisions d
LEFT JOIN claims  c ON c.decision_id = d.decision_id
WHERE d.decision     IN ('approved', 'partial_approved')
  AND d.decided_at   >= DATE('now', '-180 days');
```

**Expected Result:**
A single-row report. Approved decisions ~300; claims ~180; conversion ~60%;
leakage ~120 decisions.

---

### Query 10: Appeal Volume by Level

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Operations

**Business Context:**
Appeals operations sizes its case load by level: level-1 is internal review,
level-2 is medical-director review, external is an Independent Review
Organization (IRO). Each level has different staffing and SLA needs.

**SQL:**
```sql
SELECT
    level_number,
    appeal_level,
    COUNT(*)                                                AS total_appeals,
    SUM(CASE WHEN outcome = 'pending'    THEN 1 ELSE 0 END) AS still_open,
    SUM(CASE WHEN outcome = 'upheld'     THEN 1 ELSE 0 END) AS upheld,
    SUM(CASE WHEN outcome = 'overturned' THEN 1 ELSE 0 END) AS overturned
FROM appeals
WHERE submitted_at >= DATE('now', '-180 days')
GROUP BY level_number, appeal_level
ORDER BY level_number;
```

**Expected Result:**
Three rows reflecting the escalation funnel. Level-1 dominates (~100
cases), level-2 ~25, external review ~10. The `still_open` column shows
"in-flight" appeals waiting on a resolution — typically ~5-10% of each
level — which the appeals team triages weekly.

---

### Query 11: Appeal Overturn Rate by Level

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Manager

**Business Context:**
An overturn means the original denial was wrong. Higher overturn rate at
level-1 than at external review suggests the initial reviewer pool needs
training. Higher overturn at external review suggests internal denial
policy is too strict.

**SQL:**
```sql
-- appeal_level (text) and level_number (int) are both stored; the int
-- column sorts naturally, the text label reads naturally.
SELECT
    level_number,
    appeal_level,
    COUNT(*)                                          AS resolved_appeals,
    SUM(CASE WHEN overturned THEN 1 ELSE 0 END)       AS overturned,
    ROUND(100.0 * SUM(CASE WHEN overturned THEN 1 ELSE 0 END)
                / COUNT(*), 2)                        AS overturn_rate_pct
FROM appeals
WHERE outcome <> 'pending'
GROUP BY level_number, appeal_level
ORDER BY level_number;
```

**Expected Result:**
Three rows. Generated overturn rates approximate: level-1 ~35%, level-2
~25%, external ~18%.

---

### Query 12: Multi-Level Appeal Flow Funnel

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business Role:** Analyst

**Business Context:**
The analyst maps the funnel from a denial through level-1, level-2, and
external review, computing what fraction of denials each step represents.
This drives planning for appeal-management staffing and projects the
distribution of recovered dollars.

**SQL:**
```sql
WITH denials AS (
    SELECT decision_id FROM pa_decisions WHERE decision = 'denied'
),
levels AS (
    SELECT
        d.decision_id,
        MAX(CASE WHEN a.level_number = 1       THEN 1 ELSE 0 END) AS has_l1,
        MAX(CASE WHEN a.level_number = 2       THEN 1 ELSE 0 END) AS has_l2,
        MAX(CASE WHEN a.is_external_review = 1 THEN 1 ELSE 0 END) AS has_ext,
        MAX(CASE WHEN a.overturned             THEN 1 ELSE 0 END) AS any_overturned
    FROM denials d
    LEFT JOIN appeals a ON a.decision_id = d.decision_id
    GROUP BY d.decision_id
)
SELECT
    COUNT(*)                                                          AS total_denials,
    SUM(has_l1)                                                       AS appealed_l1,
    SUM(has_l2)                                                       AS escalated_l2,
    SUM(has_ext)                                                      AS escalated_external,
    SUM(any_overturned)                                               AS ever_overturned,
    ROUND(100.0 * SUM(has_l1)         / COUNT(*), 2)                  AS l1_appeal_rate_pct,
    ROUND(100.0 * SUM(has_l2)         / NULLIF(SUM(has_l1), 0), 2)    AS l1_to_l2_escalation_pct,
    ROUND(100.0 * SUM(has_ext)        / NULLIF(SUM(has_l2), 0), 2)    AS l2_to_ext_escalation_pct,
    ROUND(100.0 * SUM(any_overturned) / COUNT(*), 2)                  AS overall_overturn_rate_pct
FROM levels;
```

**Expected Result:**
One-row summary. With ~140 denials, ~60% appealed at L1
(`l1_appeal_rate_pct`), ~25-30% of those advanced to L2
(`l1_to_l2_escalation_pct`; the internal escalation gate fires at 50%
but ~35% of L1 are overturned and ~5-10% are still pending, both of
which end the chain), and ~25-35% of L2 reached external review
(`l2_to_ext_escalation_pct`). Overall overturn rate ~25%.

---

### Query 13: Specialty-Level Denial Heatmap

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

**Business Context:**
Where do denials concentrate? An analyst slices the decision mix by provider
specialty to spot whether a particular specialty (e.g., Pain Management,
Oncology) drives most of the denials. This drives specialty-specific
policy clarification and provider outreach campaigns.

**SQL:**
```sql
SELECT
    p.specialty,
    COUNT(d.decision_id)                                              AS total_decisions,
    SUM(CASE WHEN d.decision = 'approved'         THEN 1 ELSE 0 END)  AS approved,
    SUM(CASE WHEN d.decision = 'partial_approved' THEN 1 ELSE 0 END)  AS partial,
    SUM(CASE WHEN d.decision = 'denied'           THEN 1 ELSE 0 END)  AS denied,
    SUM(CASE WHEN d.decision = 'pended'           THEN 1 ELSE 0 END)  AS pended,
    ROUND(100.0 * SUM(CASE WHEN d.decision = 'denied' THEN 1 ELSE 0 END)
                / COUNT(d.decision_id), 2)                            AS denial_rate_pct
FROM providers    p
JOIN pa_requests  r ON r.provider_npi = p.npi
JOIN pa_decisions d ON d.request_id   = r.request_id
GROUP BY p.specialty
HAVING COUNT(d.decision_id) >= 10
ORDER BY denial_rate_pct DESC;
```

**Expected Result:**
Up to 10 rows, one per specialty with at least 10 decisions. Denial rates
typically range 20–40% across specialties.

---

### Query 14: Top 10 Procedures by Request Volume

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Operations

**Business Context:**
Operations leaders want to know which procedures dominate PA volume — that
list informs which policies need the strongest automation rules. A code
that appears on >5% of all requests is a high-leverage automation target.

**SQL:**
```sql
SELECT
    sc.service_code,
    sc.code_type,
    sc.description,
    sc.category,
    COUNT(DISTINCT i.request_id)                                      AS request_count,
    ROUND(100.0 * COUNT(DISTINCT i.request_id) /
          (SELECT COUNT(*) FROM pa_requests), 2)                      AS pct_of_all_requests
FROM request_clinical_items i
JOIN service_catalog sc
     ON sc.service_code = i.service_code
    AND sc.code_type    = i.code_type
WHERE sc.code_type IN ('CPT', 'HCPCS')
GROUP BY sc.service_code, sc.code_type, sc.description, sc.category
ORDER BY request_count DESC
LIMIT 10;
```

**Expected Result:**
Top 10 procedure codes by attached-request count. Typical top entries are
high-volume codes like `27447` (TKA) and `J1745` (infliximab), each on
~3% of all requests.

---

### Query 15: Confidence Score Quartiles by Decision

**Category:** Window (NTILE)
**Difficulty:** Intermediate
**Business Role:** Analyst

**Business Context:**
A reviewer assigns a confidence score to each decision. The analyst checks
whether the score's quartile distribution matches the decision type — e.g.,
`pended` and `escalated` should sit on lower quartiles than `approved`. A
mismatch indicates the confidence-scoring rubric is drifting.

**SQL:**
```sql
WITH ranked AS (
    SELECT
        decision,
        confidence_score,
        NTILE(4) OVER (PARTITION BY decision ORDER BY confidence_score) AS quartile
    FROM pa_decisions
    WHERE decided_at >= DATE('now', '-90 days')
)
SELECT
    decision,
    COUNT(*)                                                          AS decisions,
    ROUND(MAX(CASE WHEN quartile = 1 THEN confidence_score END), 3)   AS p25_max,
    ROUND(MAX(CASE WHEN quartile = 2 THEN confidence_score END), 3)   AS p50_max,
    ROUND(MAX(CASE WHEN quartile = 3 THEN confidence_score END), 3)   AS p75_max,
    ROUND(MAX(confidence_score), 3)                                   AS max_score
FROM ranked
GROUP BY decision
ORDER BY p50_max DESC;
```

**Expected Result:**
Five rows. `approved` typically shows p50 ~0.90 and `escalated` / `pended`
~0.65–0.75.

---

### Query 16: Monthly PA Volume Trend with MoM Growth

**Category:** Window (LAG)
**Difficulty:** Intermediate
**Business Role:** Executive

**Business Context:**
The CEO's monthly board pack opens with month-over-month PA volume. Steady
double-digit MoM growth informs capacity planning; a single month of
unexpected decline (>15%) triggers a market-share review.

**SQL:**
```sql
WITH monthly AS (
    SELECT
        strftime('%Y-%m', submitted_at)                AS month,
        COUNT(*)                                       AS request_count
    FROM pa_requests
    GROUP BY strftime('%Y-%m', submitted_at)
)
SELECT
    month,
    request_count,
    LAG(request_count) OVER (ORDER BY month)           AS prev_month,
    ROUND(100.0 *
          (request_count - LAG(request_count) OVER (ORDER BY month)) /
          NULLIF(LAG(request_count) OVER (ORDER BY month), 0), 2)     AS mom_growth_pct
FROM monthly
ORDER BY month DESC;
```

**Expected Result:**
~12 monthly rows. Each month ~50–70 requests; MoM growth fluctuates in the
±20% band given the moderate volume.

---

### Query 17: 6-Month Decision Mix Drift

**Category:** CTE + Window
**Difficulty:** Advanced
**Business Role:** Executive

**Business Context:**
The CMO watches whether the approved/denied/pended mix is drifting over
time. A consistent quarter-over-quarter rise in denial share suggests
policy tightening or provider behaviour shift; a fall in pended share
shows the agent is making decisions more confidently.

**SQL:**
```sql
WITH decided AS (
    SELECT
        strftime('%Y-%m', d.decided_at) AS month,
        d.decision
    FROM pa_decisions d
    WHERE d.decided_at >= DATE('now', '-6 months')
),
counts AS (
    SELECT month, decision, COUNT(*) AS n
    FROM decided GROUP BY month, decision
),
month_totals AS (
    SELECT month, SUM(n) AS total FROM counts GROUP BY month
)
SELECT
    c.month,
    c.decision,
    c.n,
    mt.total,
    ROUND(100.0 * c.n / mt.total, 2)                                  AS pct_of_month,
    ROUND(100.0 * c.n / mt.total
          - LAG(ROUND(100.0 * c.n / mt.total, 2))
                OVER (PARTITION BY c.decision ORDER BY c.month), 2)   AS mom_share_change_pct
FROM counts c
JOIN month_totals mt ON mt.month = c.month
ORDER BY c.month DESC, c.decision;
```

**Expected Result:**
A long table (6 months × up to 5 decision values). `pct_of_month` should
hover around the long-run shares (approved ~60%, denied ~25%); the
`mom_share_change_pct` shows the period-to-period drift in points.

---

### Query 18: Pending Requests Aging with SLA Risk

**Category:** Date + Join
**Difficulty:** Intermediate
**Business Role:** Operations

**Business Context:**
The 9 AM ops huddle reviews this report to triage stuck requests. Anything
past 50% of its SLA is "at risk"; past 100% is a "breach". The list is
ordered worst-first and the operations director assigns owners on the spot.

**SQL:**
```sql
SELECT
    r.request_id,
    r.member_id,
    p.provider_name,
    r.urgency,
    sla.sla_hours,
    r.submitted_at,
    ROUND((JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0, 1)   AS hours_pending,
    CASE
        WHEN (JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0
                > sla.sla_hours              THEN 'BREACH'
        WHEN (JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0
                > sla.sla_hours * 0.5        THEN 'AT_RISK'
        ELSE 'ON_TRACK'
    END                                                               AS sla_status
FROM pa_requests r
JOIN providers   p   ON p.npi      = r.provider_npi
JOIN sla_config  sla ON sla.urgency = r.urgency
WHERE r.status IN ('pending', 'in_review')
ORDER BY hours_pending DESC;
```

**Expected Result:**
~70 currently-open requests (the generator reserves an active queue of
~50 routine / ~15 urgent / ~5 emergent). Of these, roughly 35–40 are
on-track, ~25–30 are at risk (past 50% of SLA), and ~5–10 are in breach.

---

### Query 19: Members with Multiple PA Requests (Chronic Cohort)

**Category:** Subquery
**Difficulty:** Basic
**Business Role:** Analyst

**Business Context:**
Members who submit several PA requests in a year are often chronic patients
who would benefit from care-management outreach. The clinical-ops analyst
hands this cohort to the case-management team for proactive enrollment.

**SQL:**
```sql
SELECT
    m.member_id,
    m.first_name || ' ' || m.last_name        AS member_name,
    pl.metal_tier,
    cnt.request_count
FROM (
    SELECT member_id, COUNT(*) AS request_count
    FROM pa_requests
    WHERE submitted_at >= DATE('now', '-365 days')
    GROUP BY member_id
    HAVING COUNT(*) >= 3
) cnt
JOIN members m  ON m.member_id = cnt.member_id
JOIN plans   pl ON pl.plan_id  = m.plan_id
ORDER BY cnt.request_count DESC, m.member_id
LIMIT 50;
```

**Expected Result:**
About 50 members with 3+ requests in the trailing year — the
high-utilizer / chronic cohort the power-law distribution surfaces.
Top entries show 8–15 requests for the most-active members.

---

### Query 20: Reviewer Workload Balance

**Category:** CTE + Window (RANK)
**Difficulty:** Advanced
**Business Role:** Manager

**Business Context:**
Within each role, the manager ranks individual reviewers by decision count
to surface overloaded staff (top 5 vs bottom 5). Sustained imbalance leads
to burnout; auto-rule "reviewers" can also be ranked to evaluate which
rule versions cover the most cases.

**SQL:**
```sql
WITH per_reviewer AS (
    SELECT
        rv.reviewer_id,
        rv.reviewer_name,
        rv.role,
        COUNT(d.decision_id)                            AS decisions,
        ROUND(AVG(d.confidence_score), 3)               AS avg_conf
    FROM reviewers rv
    LEFT JOIN pa_decisions d
        ON d.reviewer_id = rv.reviewer_id
       AND d.decided_at  >= DATE('now', '-90 days')
    WHERE rv.active = 1
    GROUP BY rv.reviewer_id, rv.reviewer_name, rv.role
)
SELECT
    role,
    reviewer_id,
    reviewer_name,
    decisions,
    avg_conf,
    RANK()      OVER (PARTITION BY role ORDER BY decisions DESC) AS rank_in_role,
    PERCENT_RANK() OVER (PARTITION BY role ORDER BY decisions)   AS pct_rank_in_role
FROM per_reviewer
ORDER BY role, decisions DESC;
```

**Expected Result:**
~28 rows (one per active reviewer). Within `clinical_reviewer`, the top
reviewer might handle 40+ decisions while the lightest handles <10 —
fodder for workload rebalancing.

---

### Query 21: Policy Application Rate by Category

**Category:** Join + JSON
**Difficulty:** Intermediate
**Business Role:** Analyst

**Business Context:**
A policy is considered "applied" when a decision row's `applied_policy_id`
points to it. Tracking application rate by clinical category exposes gaps:
if `behavioral_health` decisions never hit any policy, either the policy
library is missing coverage or the matching logic is broken.

**SQL:**
```sql
-- Uses payer_policies.category directly (no fragile policy_id parsing).
SELECT
    pp.category,
    COUNT(DISTINCT pp.policy_id)                          AS policies_in_catalog,
    SUM(json_array_length(pp.cpt_codes_json))             AS covered_procedure_slots,
    COUNT(d.decision_id)                                  AS decisions_applied
FROM payer_policies pp
LEFT JOIN pa_decisions d ON d.applied_policy_id = pp.policy_id
GROUP BY pp.category
ORDER BY decisions_applied DESC;
```

**Expected Result:**
One row per category. `orthopedic` and `cardiac` usually dominate
`decisions_applied` because the catalog skews toward those CPT codes.

---

### Query 22: Members Approaching Coverage End

**Category:** Date + Join
**Difficulty:** Intermediate
**Business Role:** Operations

**Business Context:**
A member whose coverage expires within 60 days but has an open PA request
is at high risk of having that request denied for ineligibility after
expiration. Member services proactively reaches out to renew or extend
coverage. This list goes to the retention team every Friday.

**SQL:**
```sql
SELECT
    m.member_id,
    m.first_name || ' ' || m.last_name                                AS member_name,
    pl.metal_tier,
    m.plan_end_date,
    CAST(JULIANDAY(m.plan_end_date) - JULIANDAY('now') AS INTEGER)    AS days_until_end,
    COUNT(r.request_id)                                               AS open_requests
FROM members m
JOIN plans   pl ON pl.plan_id   = m.plan_id
LEFT JOIN pa_requests r
       ON r.member_id = m.member_id
      AND r.status IN ('pending', 'in_review')
WHERE m.plan_end_date BETWEEN DATE('now') AND DATE('now', '+60 days')
GROUP BY m.member_id, m.first_name, m.last_name, pl.metal_tier, m.plan_end_date
ORDER BY m.plan_end_date, open_requests DESC;
```

**Expected Result:**
Several members whose coverage expires in the next 60 days. The retention
team prioritises members with open requests.

---

### Query 23: Auto-Rule vs Human Decision Outcomes

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Executive

**Business Context:**
The COO presents automation impact quarterly. The expected pattern: the
auto-rule engine handles a large share of straightforward approvals; humans
take the harder denials and pends. If automation share ever drops below
30%, an investment review is triggered.

**SQL:**
```sql
SELECT
    CASE WHEN rv.role = 'auto_rule' THEN 'automated' ELSE 'human' END AS reviewer_group,
    COUNT(d.decision_id)                                              AS decisions,
    SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
             THEN 1 ELSE 0 END)                                       AS approved,
    SUM(CASE WHEN d.decision = 'denied' THEN 1 ELSE 0 END)            AS denied,
    SUM(CASE WHEN d.decision IN ('pended', 'escalated')
             THEN 1 ELSE 0 END)                                       AS pended_or_escalated,
    ROUND(100.0 * SUM(CASE WHEN d.decision IN ('approved', 'partial_approved')
                           THEN 1 ELSE 0 END) / COUNT(d.decision_id), 2)
                                                                      AS approval_rate_pct,
    ROUND(AVG(d.confidence_score), 3)                                 AS avg_confidence
FROM pa_decisions d
JOIN reviewers    rv ON rv.reviewer_id = d.reviewer_id
GROUP BY CASE WHEN rv.role = 'auto_rule' THEN 'automated' ELSE 'human' END
ORDER BY decisions DESC;
```

**Expected Result:**
Two rows. `automated` carries 30–40% of all decisions and skews toward
approvals; `human` group handles the harder mix.

---

### Query 24: Clinical Note Type Distribution

**Category:** Aggregation + Subquery
**Difficulty:** Basic
**Business Role:** Operations

**Business Context:**
Operations checks documentation patterns to spot providers submitting
PA requests without supporting documentation. If `physician_letter` is
present on <90% of requests, providers are skipping the most important
documentation type.

**SQL:**
```sql
SELECT
    note_type,
    COUNT(*)                                                          AS note_count,
    COUNT(DISTINCT request_id)                                        AS requests_with_type,
    ROUND(100.0 * COUNT(DISTINCT request_id) /
          (SELECT COUNT(*) FROM pa_requests), 2)                      AS pct_of_requests
FROM clinical_notes
GROUP BY note_type
ORDER BY note_count DESC;
```

**Expected Result:**
Five rows (one per note type). `physician_letter` appears on the largest
share of requests; `referral` typically the least common.

---

### Query 25: Low-Confidence Extracted Facts for QA Review

**Category:** Join + Filter
**Difficulty:** Basic
**Business Role:** Analyst

**Business Context:**
QA analysts spot-check facts extracted with confidence below 0.80 to
calibrate the extraction rubric and identify documentation gaps. The list
is worked through every Wednesday.

**SQL:**
```sql
SELECT
    ecf.fact_id,
    ecf.request_id,
    ecf.fact_category,
    ecf.fact_key,
    ecf.fact_value,
    ROUND(ecf.confidence, 3)                                          AS confidence,
    r.urgency,
    r.status
FROM extracted_clinical_facts ecf
JOIN pa_requests              r ON r.request_id = ecf.request_id
WHERE ecf.confidence < 0.80
  AND ecf.extracted_at >= DATE('now', '-30 days')
ORDER BY ecf.confidence ASC, ecf.extracted_at DESC
LIMIT 50;
```

**Expected Result:**
Up to 50 low-confidence facts. Most are in the `prior_treatment` or
`contraindication` categories, where free-text documentation is fuzziest.

---

### Query 26: Top 10 Providers by Authorized Spend

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Finance

**Business Context:**
Finance tracks the providers driving the largest *paid* dollars (not just
volume). The top 10 receive ~40% of payments and are managed as strategic
accounts. A double-digit drop in any top-10 provider's paid amount is a
churn signal.

**SQL:**
```sql
SELECT
    p.npi,
    p.provider_name,
    p.specialty,
    COUNT(DISTINCT c.claim_id)                                        AS claims,
    ROUND(SUM(c.paid_amount_usd), 2)                                  AS total_paid_usd,
    ROUND(SUM(c.billed_amount_usd), 2)                                AS total_billed_usd,
    ROUND(SUM(c.paid_amount_usd) /
          NULLIF(SUM(c.billed_amount_usd), 0) * 100.0, 2)             AS paid_pct_of_billed
FROM providers     p
JOIN pa_requests   r ON r.provider_npi = p.npi
JOIN pa_decisions  d ON d.request_id   = r.request_id
JOIN claims        c ON c.decision_id  = d.decision_id
WHERE c.claim_status = 'paid'
GROUP BY p.npi, p.provider_name, p.specialty
ORDER BY total_paid_usd DESC
LIMIT 10;
```

**Expected Result:**
10 providers with the largest paid totals. Top providers tend to be
hospitals or surgical centers due to higher per-claim dollars.

---

### Query 27: Member Cost-Share by Metal Tier

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Finance

**Business Context:**
Bronze members carry the largest share of cost relative to allowed amount;
Platinum the smallest. Finance verifies that the actuarial design holds
post-claim. A surprise (e.g., Gold members paying as much as Silver
members) flags either benefit-config bugs or atypical utilization.

**SQL:**
```sql
SELECT
    pl.metal_tier,
    COUNT(c.claim_id)                                                 AS claims,
    ROUND(SUM(c.allowed_amount_usd), 2)                               AS total_allowed,
    ROUND(SUM(c.paid_amount_usd), 2)                                  AS plan_paid,
    ROUND(SUM(c.member_responsibility_usd), 2)                        AS member_share,
    ROUND(100.0 * SUM(c.member_responsibility_usd) /
                  NULLIF(SUM(c.allowed_amount_usd), 0), 2)            AS member_share_pct_of_allowed
FROM claims c
JOIN members m  ON m.member_id = c.member_id
JOIN plans   pl ON pl.plan_id  = m.plan_id
WHERE c.claim_status = 'paid'
GROUP BY pl.metal_tier
ORDER BY member_share_pct_of_allowed DESC;
```

**Expected Result:**
Four rows. Bronze members show the highest `member_share_pct` (~30%);
Platinum the lowest (~13%); Silver ~24%; Gold ~17%.

---

### Query 28: Appeal Recovery Dollars (Overturned Denials)

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Finance

**Business Context:**
When a denial is overturned, the member or provider eventually realises
care that the original decision blocked. Finance estimates "recovery
dollars" by summing the expected billed amount of those CPT codes. This
quantifies the operational cost of incorrect first denials and is the
headline metric for the Appeals function.

**SQL:**
```sql
WITH overturned AS (
    SELECT DISTINCT a.decision_id
    FROM appeals a
    WHERE a.overturned = 1
),
overturned_items AS (
    SELECT
        o.decision_id,
        i.service_code,
        i.code_type
    FROM overturned o
    JOIN pa_decisions d ON d.decision_id = o.decision_id
    JOIN request_clinical_items i ON i.request_id = d.request_id
    WHERE i.code_type IN ('CPT', 'HCPCS')
)
SELECT
    COUNT(DISTINCT oi.decision_id)                                    AS overturned_denials,
    COUNT(*)                                                          AS line_items,
    ROUND(SUM(sc.avg_billed_amount_usd), 2)                           AS estimated_recovery_billed_usd,
    ROUND(AVG(sc.avg_billed_amount_usd), 2)                           AS avg_line_item_value_usd
FROM overturned_items oi
JOIN service_catalog sc
     ON sc.service_code = oi.service_code
    AND sc.code_type    = oi.code_type;
```

**Expected Result:**
One-row summary. ~20–30 overturned denials with several hundred thousand
dollars of estimated recovery (depends on CPT mix).

---

### Query 29: Stalled Requests Past SLA but Not Decided

**Category:** Date + Subquery
**Difficulty:** Advanced
**Business Role:** Operations

**Business Context:**
These are the worst operational cases: an open request (status `pending`
or `in_review`) whose hours-pending exceeds the SLA for its urgency. The
generator seeds a ~10% "stalled" tail into the active queue so this
report typically returns 5–10 cases — every row is a regulatory exposure
and is escalated to a medical director with a CAPA ticket.

(Note: for *decided* requests, the breach flag is materialized on
`pa_decisions.sla_breached`. This query addresses the orthogonal case of
requests that have not yet reached a decision, so it computes the
hours-pending directly.)

**SQL:**
```sql
SELECT
    r.request_id,
    r.member_id,
    p.provider_name,
    p.specialty,
    r.urgency,
    sla.sla_hours,
    r.submitted_at,
    ROUND((JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0, 1)   AS hours_pending,
    ROUND((JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0
          - sla.sla_hours, 1)                                         AS hours_over_sla,
    (SELECT COUNT(*) FROM clinical_notes cn
       WHERE cn.request_id = r.request_id)                            AS note_count
FROM pa_requests r
JOIN providers   p   ON p.npi      = r.provider_npi
JOIN sla_config  sla ON sla.urgency = r.urgency
WHERE r.status IN ('pending', 'in_review')
  AND (JULIANDAY('now') - JULIANDAY(r.submitted_at)) * 24.0 > sla.sla_hours
ORDER BY hours_over_sla DESC;
```

**Expected Result:**
Typically 5–10 stalled requests, ordered by how far past SLA they are.
The mix is biased toward `routine` (largest backlog) with a handful of
`emergent` cases at the top of the list — each `emergent` row is the
highest priority since its SLA is only 2 hours.

---

### Query 30: Denial Reason Pareto (Cumulative %)

**Category:** Window + JSON
**Difficulty:** Advanced
**Business Role:** Analyst

**Business Context:**
The Pareto principle says ~80% of denials are explained by ~20% of denial
codes. The Analyst confirms this and identifies the "vital few" codes to
target with provider re-education campaigns. Cumulative percentage tells
the team where the 80% line lands.

**SQL:**
```sql
WITH denial_counts AS (
    SELECT
        je.value                                       AS denial_code,
        COUNT(*)                                       AS occurrences
    FROM pa_decisions d, json_each(d.denial_codes_json) je
    WHERE d.denial_codes_json IS NOT NULL
    GROUP BY je.value
),
ranked AS (
    SELECT
        denial_code,
        occurrences,
        ROUND(100.0 * occurrences /
              SUM(occurrences) OVER (), 2)             AS pct_of_total,
        ROUND(100.0 *
              SUM(occurrences) OVER (ORDER BY occurrences DESC
                                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              / SUM(occurrences) OVER (), 2)           AS cumulative_pct,
        ROW_NUMBER() OVER (ORDER BY occurrences DESC)  AS rank
    FROM denial_counts
)
SELECT
    rank,
    denial_code,
    occurrences,
    pct_of_total,
    cumulative_pct,
    CASE WHEN cumulative_pct <= 80.0 THEN 'vital_few'
         ELSE 'trivial_many' END                       AS pareto_class
FROM ranked
ORDER BY rank;
```

**Expected Result:**
9 rows (one per CARC/RARC code). The denial-code weights are Pareto by
design: `N-130` (~30%) and `CO-50` (~21%) together account for ~50% of
all denial-code mentions; the top 4 codes cumulatively reach ~80%; the
remaining 5 are the long tail.

---

## Query Coverage Summary

### By Category

| Category | Query #s | Count | % |
|---|---|---|---|
| Aggregation (incl. Date variants) | 1, 10, 11, 24 | 4 | 13% |
| Join + Aggregation | 2, 4, 5, 6, 7, 8, 9, 13, 14, 22, 23, 26, 27 | 13 | 43% |
| Window function | 15, 16, 17, 20, 30 | 5 | 17% |
| CTE | 12, 17, 20, 28 | 4 | 13% |
| Subquery | 19, 29 | 2 | 7% |
| JSON unnest | 3, 21, 30 | 3 | 10% |
| Date analysis | 1, 5, 6, 16, 17, 18, 22, 29 | 8 | 27% |

*(Some queries cross multiple categories; counts sum to more than 30.)*

### By Difficulty

| Difficulty | Query #s | Count | % |
|---|---|---|---|
| Basic        | 1, 2, 4, 8, 10, 11, 14, 19, 24, 25 | 10 | 33% |
| Intermediate | 3, 5, 6, 7, 9, 13, 15, 16, 18, 21, 22, 23, 26, 27 | 14 | 47% |
| Advanced     | 12, 17, 20, 28, 29, 30 | 6 | 20% |

### By Business Role

| Role | Query #s | Count | % |
|---|---|---|---|
| Executive  | 2, 16, 17, 23 | 4 | 13% |
| Manager    | 4, 5, 7, 11, 20 | 5 | 17% |
| Analyst    | 3, 12, 13, 15, 19, 21, 25, 30 | 8 | 27% |
| Operations | 1, 6, 10, 14, 18, 22, 24, 29 | 8 | 27% |
| Finance    | 8, 9, 26, 27, 28 | 5 | 17% |

---

**End of SQL Queries Document**
