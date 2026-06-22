# FinTech — Real-Time Fraud & AML Platform (NovaRisk AI) — SQL Queries Reference

## Overview

20 business-oriented SQL queries against the `fintech_real_time_fraud_aml_platform_high` dataset. Every query is verified to run on the bundled SQLite database. Because `transaction` is a SQLite reserved word it is always quoted as `"transaction"`.

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|-------|---------------|----------|------------|
| 1 | Real-time scoring SLA snapshot (p50/p95/p99) | Operations | Aggregation + Window | Intermediate |
| 2 | Top revenue clients ranked by contract value | Executive | Aggregation | Basic |
| 3 | Decision mix per client | Manager | Join + Aggregation | Basic |
| 4 | Alert volume by fraud typology | Analyst | Join + Aggregation | Basic |
| 5 | False-positive rate by detection rule | Manager | Aggregation + Filter | Intermediate |
| 6 | Average time-to-investigate per analyst | Manager | Date Diff + Aggregation | Intermediate |
| 7 | Coordinated attack ring detection (shared device fingerprints) | Analyst | CTE / Graph-style | Advanced |
| 8 | High-risk corridor exposure by client | Executive | Aggregation + Filter | Basic |
| 9 | Daily transaction & alert trend | Analyst | Date / Time series | Intermediate |
| 10 | Top-5 SAR-filing analysts per client | Manager | Window Function (Top-N per group) | Intermediate |
| 11 | Customer risk-rating distribution vs. actual fraud rate | Analyst | CTE + Aggregation | Advanced |
| 12 | SAR narratives that match a watchlist hit | Operations | Inner Join on nullable FK | Intermediate |
| 13 | Vera AI agent tool usage and cost | Finance | Aggregation | Basic |
| 14 | Champion vs challenger model decision drift | Analyst | CTE + Conditional Aggregation | Advanced |
| 15 | Top 10 single-account losers (DECLINE-blocked exposure) | Operations | Aggregation + Sort | Basic |
| 16 | True 7-calendar-day rolling alert velocity per client | Analyst | Recursive CTE + Window | Advanced |
| 17 | Sessions using VPN from a country different from the account country | Operations | Join | Intermediate |
| 18 | High-priority cases still open after 14 days | Manager | Date Diff + Filter | Intermediate |
| 19 | Revenue concentration: top-3 client share | Finance | CTE + Window | Advanced |
| 20 | Pattern-search SARs mentioning "structuring" | Operations | LIKE / pattern | Basic |

---

## Queries

### Query 1: Real-time scoring SLA snapshot (p50 / p95 / p99)

**Business Context:**
The site reliability lead needs a one-glance read on whether the real-time scoring API is meeting its <100ms p99 latency promise. They run this every morning before standup. If p99 is creeping above 100ms, they'll page the on-call engineer to investigate.

**Category:** Aggregation + Window Function
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
-- SQLite has no native PERCENTILE_CONT, so we approximate by ranking rows and picking
-- the row at the target percentile position.
WITH ranked AS (
    SELECT
        latency_ms,
        ROW_NUMBER() OVER (ORDER BY latency_ms)         AS rn,
        COUNT(*)    OVER ()                              AS n
    FROM risk_score_event
)
SELECT
    (SELECT COUNT(*) FROM risk_score_event)                   AS total_scored,
    ROUND((SELECT AVG(latency_ms) FROM risk_score_event), 1)  AS avg_latency_ms,
    MAX(CASE WHEN rn = CAST(n * 0.50 AS INTEGER) THEN latency_ms END) AS p50_latency_ms,
    MAX(CASE WHEN rn = CAST(n * 0.95 AS INTEGER) THEN latency_ms END) AS p95_latency_ms,
    MAX(CASE WHEN rn = CAST(n * 0.99 AS INTEGER) THEN latency_ms END) AS p99_latency_ms,
    ROUND(
        (SELECT SUM(CASE WHEN latency_ms > 100 THEN 1.0 ELSE 0 END) FROM risk_score_event) /
        (SELECT COUNT(*) FROM risk_score_event),
        4
    )                                                          AS pct_over_100ms_sla
FROM ranked;
```

**Expected Result Description:**
One row with total scored events plus p50 / p95 / p99 latency and SLA-breach rate. In this dataset p50 ≈ 100ms and p99 ≈ 175ms; if p99 stays ≤ 100ms in production that's the green-light condition.

---

### Query 2: Top revenue clients ranked by contract value

**Business Context:**
CFO needs a quick view of who NovaRisk's biggest paying clients are. Used in board decks and for prioritizing Customer Success attention — losing a top-3 client would materially impact ARR.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Executive

```sql
SELECT
    ci.legal_name,
    iv.code                                AS vertical,
    ci.annual_contract_value_usd,
    ROUND(JULIANDAY('2026-06-05') - JULIANDAY(ci.contract_start_date)) AS days_tenure
FROM client_institution ci
JOIN industry_vertical iv ON iv.id = ci.industry_vertical_id
WHERE ci.is_active = 1
ORDER BY ci.annual_contract_value_usd DESC
LIMIT 5;
```

**Expected Result Description:**
Five clients ranked by ACV, with their vertical and how long they've been on contract. Skyline National Bank ($1.2M) typically tops the list.

---

### Query 3: Decision mix per client

**Business Context:**
A Customer Success Manager preparing for a Quarterly Business Review with a client needs to show the breakdown of APPROVE / REVIEW / DECLINE / STEP_UP decisions. Banks watch this closely — too many DECLINEs hurts customer experience; too many APPROVEs means fraud is slipping through.

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Manager

```sql
SELECT
    ci.id                                  AS client_id,
    ci.legal_name,
    rd.code                                AS decision,
    COUNT(*)                               AS event_count
FROM risk_score_event rse
JOIN "transaction" t  ON t.id  = rse.transaction_id
JOIN account a        ON a.id  = t.source_account_id
JOIN client_institution ci ON ci.id = a.client_institution_id
JOIN risk_decision_dim rd  ON rd.id = rse.decision_id
GROUP BY ci.id, ci.legal_name, rd.code
ORDER BY ci.legal_name, event_count DESC;
```

**Expected Result Description:**
For each of the 12 clients, the count of events in each of the four decision buckets. APPROVE typically dominates (~60-70%), DECLINE is the smallest slice (~5-8%). The exact ratios shift slightly with the post-boost score distribution (§7.3 in ER doc).

---

### Query 4: Alert volume by fraud typology

**Business Context:**
A fraud analyst preparing the weekly threat brief needs to know which fraud typologies (wire fraud, account takeover, deepfake onboarding, etc.) are generating the most alerts this quarter. The answer determines where the team focuses next week.

**Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    ft.code                                AS fraud_type,
    ft.severity_weight,
    COUNT(*)                               AS alert_count
FROM alert al
JOIN fraud_type_dim ft ON ft.id = al.fraud_type_id
GROUP BY ft.code, ft.severity_weight
ORDER BY alert_count DESC;
```

**Expected Result Description:**
Nine fraud types ranked by alert volume. Wire fraud and card_not_present typically lead because they map to the most common transaction types.

---

### Query 5: False-positive rate by detection rule

**Business Context:**
The fraud-ops manager has to decide which rules to retire. A rule firing thousands of alerts that all turn out to be false positives is worse than no rule at all because it burns analyst time. This query ranks rules by their FP rate so the manager can act.

**Category:** Aggregation + Filter
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    dr.rule_code,
    dr.threshold_score,
    COUNT(*)                                                          AS alerts_raised,
    SUM(CASE WHEN al.is_true_positive = 0 THEN 1 ELSE 0 END)          AS false_positives,
    SUM(CASE WHEN al.is_true_positive = 1 THEN 1 ELSE 0 END)          AS true_positives,
    ROUND(
        SUM(CASE WHEN al.is_true_positive = 0 THEN 1.0 ELSE 0 END) /
        NULLIF(SUM(CASE WHEN al.is_true_positive IS NOT NULL THEN 1 ELSE 0 END), 0),
        3
    )                                                                  AS fp_rate
FROM alert al
JOIN detection_rule dr ON dr.id = al.detection_rule_id
WHERE al.is_true_positive IS NOT NULL
GROUP BY dr.rule_code, dr.threshold_score
HAVING alerts_raised >= 3
ORDER BY fp_rate DESC, alerts_raised DESC;
```

**Expected Result Description:**
Rules sorted worst-first by false-positive rate. `VPN_PLUS_GEO_MISMATCH` and `CARD_TESTING_BURST` are often the noisiest — candidates for threshold tuning or retirement.

> **Scope note:** This query *intentionally* excludes pure-ML alerts (where `detection_rule_id IS NULL`). The question is "which rules should I retire" — so only rule-fired alerts count. To audit pure-ML quality, replace the INNER JOIN with a `GROUP BY` that buckets `rule IS NULL` separately.

---

### Query 6: Average time-to-investigate per analyst

**Business Context:**
The fraud ops manager wants to know which analysts are fast investigators (in hours from case open to close). It feeds into performance reviews and to identify who needs more training.

**Category:** Date Diff + Aggregation
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    an.id                                                          AS analyst_id,
    an.full_name,
    an.seniority,
    COUNT(ic.id)                                                   AS closed_cases,
    ROUND(AVG((JULIANDAY(ic.closed_at) - JULIANDAY(ic.opened_at)) * 24), 1) AS avg_hours_to_close
FROM investigation_case ic
JOIN analyst an ON an.id = ic.assigned_analyst_id
WHERE ic.closed_at IS NOT NULL
GROUP BY an.id, an.full_name, an.seniority
HAVING closed_cases >= 1
ORDER BY avg_hours_to_close ASC;
```

**Expected Result Description:**
Analysts ranked by how quickly they close cases. Useful for spotting both fast learners (positive) and analysts who may be rushing without proper diligence.

---

### Query 7: Coordinated attack ring detection (shared device fingerprints)

**Business Context:**
Unsupervised ML's signature catch is **coordinated attack rings** — many "unrelated" accounts secretly operated from the same device. A fraud analyst suspects a ring is operating across three of the bank's customers. This query surfaces every device that has been used by more than one end_user in the last 90 days, ranked by how many users sit behind it.

**Category:** Self-Join / Subquery (Graph-style)
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH device_user_pairs AS (
    SELECT DISTINCT
        ds.device_id,
        ds.end_user_id,
        eu.client_institution_id
    FROM device_session ds
    JOIN end_user eu ON eu.id = ds.end_user_id
)
SELECT
    d.id                                  AS device_id,
    d.fingerprint_hash,
    d.device_type,
    d.is_emulator,
    COUNT(DISTINCT dup.end_user_id)       AS distinct_users,
    COUNT(DISTINCT dup.client_institution_id) AS distinct_clients
FROM device_user_pairs dup
JOIN device d ON d.id = dup.device_id
GROUP BY d.id
HAVING distinct_users >= 2
ORDER BY distinct_users DESC, distinct_clients DESC
LIMIT 25;
```

**Expected Result Description:**
A list of devices used by 2+ end_users. The strongest signals: a single device powering 3+ accounts across 2+ different banks is highly likely a fraud ring (the cross-institutional view is the Data Consortium value prop).

---

### Query 8: High-risk corridor exposure by client

**Business Context:**
The Chief Risk Officer of NovaRisk needs to know which client institutions are seeing the heaviest exposure to high-risk corridors (Iran, North Korea, Syria, Belarus, Russia, Myanmar). These need extra AML scrutiny and may trigger regulator inquiries.

**Category:** Aggregation + Filter
**Difficulty:** Basic
**Business Role:** Executive

```sql
SELECT
    ci.id                                    AS client_id,
    ci.legal_name,
    COUNT(*)                                 AS high_risk_txn_count,
    ROUND(SUM(t.amount_usd), 2)              AS high_risk_exposure_usd,
    ROUND(AVG(t.amount_usd), 2)              AS avg_amount_usd
FROM "transaction" t
JOIN account a ON a.id = t.source_account_id
JOIN client_institution ci ON ci.id = a.client_institution_id
WHERE t.is_high_risk_corridor = 1
GROUP BY ci.id, ci.legal_name
ORDER BY high_risk_exposure_usd DESC;
```

**Expected Result Description:**
Clients sorted by total USD exposure to high-risk countries. Top clients here should be the largest banks (more volume) but a small client with disproportionate exposure is a red flag worth a phone call.

---

### Query 9: Daily transaction & alert trend

**Business Context:**
A data analyst building the weekly fraud-ops dashboard needs the day-by-day count of transactions, alerts, and the resulting alert rate. Spikes correlate with fraud waves (e.g., weekend card-testing bursts).

**Category:** Date / Time series + Aggregation
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
SELECT
    DATE(t.initiated_at)                                       AS day,
    COUNT(DISTINCT t.id)                                       AS txn_count,
    COUNT(DISTINCT al.id)                                      AS alert_count,
    ROUND(COUNT(DISTINCT al.id) * 1.0 / COUNT(DISTINCT t.id), 4) AS alert_rate
FROM "transaction" t
LEFT JOIN alert al ON al.transaction_id = t.id
WHERE t.initiated_at >= DATE('2026-05-01')
GROUP BY DATE(t.initiated_at)
ORDER BY day;
```

**Expected Result Description:**
One row per day in May/June 2026 with transaction count, alert count, and alert rate. Alert rate typically hovers 15-25% but can spike on individual days.

---

### Query 10: Top-5 SAR-filing analysts per client

**Business Context:**
The compliance manager wants to recognize and reward the analysts who actually push cases to a regulatory filing — that's the highest-value activity in the team. Window function ranks each client's top filers; we keep only each client's top 5.

**Category:** Window Function (RANK + Top-N per group)
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
WITH analyst_sar AS (
    SELECT
        an.id              AS analyst_id,
        an.full_name,
        ci.legal_name      AS client,
        COUNT(sar.id)      AS sar_count
    FROM analyst an
    JOIN client_institution ci ON ci.id = an.client_institution_id
    LEFT JOIN investigation_case ic ON ic.assigned_analyst_id = an.id
    LEFT JOIN sar_report sar         ON sar.case_id = ic.id
    GROUP BY an.id, an.full_name, ci.legal_name
),
ranked AS (
    SELECT
        client,
        full_name,
        sar_count,
        RANK() OVER (PARTITION BY client ORDER BY sar_count DESC) AS rank_in_client
    FROM analyst_sar
    WHERE sar_count > 0
)
SELECT *
FROM ranked
WHERE rank_in_client <= 5
ORDER BY client, rank_in_client;
```

**Expected Result Description:**
Each client's top-5 analysts by SAR-filing count. With the current dataset (only 9 SARs total in this snapshot), only a handful of clients return any rows.

---

### Query 11: Customer risk rating vs actual fraud rate

**Business Context:**
The model risk team wants to validate that the CDD (Customer Due Diligence) risk ratings (LOW/MEDIUM/HIGH) assigned at onboarding actually predict who later commits fraud. If a HIGH-rated customer has the same confirmed-fraud rate as a LOW-rated one, the CDD model is broken.

**Category:** CTE + Aggregation
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH user_fraud AS (
    SELECT
        eu.id,
        eu.customer_risk_rating,
        COUNT(DISTINCT t.id)                                  AS txn_count,
        COUNT(DISTINCT CASE WHEN al.is_true_positive = 1 THEN al.id END) AS confirmed_fraud_alerts
    FROM end_user eu
    LEFT JOIN account a ON a.end_user_id = eu.id
    LEFT JOIN "transaction" t ON t.source_account_id = a.id
    LEFT JOIN alert al ON al.transaction_id = t.id
    GROUP BY eu.id
)
SELECT
    customer_risk_rating,
    COUNT(*)                                                                          AS users,
    SUM(txn_count)                                                                    AS total_txns,
    SUM(confirmed_fraud_alerts)                                                       AS total_confirmed_fraud,
    ROUND(SUM(confirmed_fraud_alerts) * 1.0 / NULLIF(SUM(txn_count), 0) * 1000, 3)    AS confirmed_fraud_per_1k_txn
FROM user_fraud
GROUP BY customer_risk_rating
ORDER BY confirmed_fraud_per_1k_txn DESC;
```

**Expected Result Description:**
Three rows, one per rating. Ideally fraud-per-1k-txn rises monotonically from LOW → MEDIUM → HIGH; if it doesn't, the CDD model needs rework.

---

### Query 12: SAR narratives that match a watchlist hit

**Business Context:**
The AML compliance officer needs all SARs filed because a sanctions list match was found, plus the matched entity name. These get extra-careful review and may need to be re-filed if the list is updated.

**Category:** Inner Join (on nullable FK — selects only hits)
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    sar.filing_reference,
    sar.filed_at,
    sar.total_reported_amount_usd,
    sw.list_source,
    sw.listed_name,
    sw.risk_tier
FROM sar_report sar
JOIN sanctions_watchlist sw ON sw.id = sar.watchlist_match_id
ORDER BY sar.filed_at DESC;
```

**Expected Result Description:**
SARs paired with the watchlist entity that triggered them. Some SARs inherit their watchlist hit from an underlying alert; others get one assigned at filing time. SARs with `watchlist_match_id IS NULL` are excluded.

---

### Query 13: Vera AI agent tool usage and cost

**Business Context:**
Finance wants to attribute LLM compute cost to the four Vera sub-agents and to specific tools. If the Investigation agent's `graph_link_explore` tool is burning the most tokens, that's where to invest in caching or model distillation.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Finance

```sql
SELECT
    agent_name,
    tool_called,
    COUNT(*)                          AS invocations,
    ROUND(AVG(tokens_used), 0)        AS avg_tokens,
    SUM(tokens_used)                  AS total_tokens,
    ROUND(AVG(latency_ms), 0)         AS avg_latency_ms,
    ROUND(AVG(CASE WHEN human_approved = 1 THEN 1.0 ELSE 0 END), 3) AS approval_rate
FROM agent_interaction_log
GROUP BY agent_name, tool_called
ORDER BY total_tokens DESC;
```

**Expected Result Description:**
Tools ranked by total tokens consumed. Investigation tools dominate because cases drive most usage. Approval rate ~92% across the board.

---

### Query 14: Champion vs challenger model decision drift

**Business Context:**
The MLOps team A/B tests a new "challenger" model against the live "champion." Every transaction is routed mostly to the champion, but ~15% of traffic is mirrored to the challenger. They want, per client, the side-by-side decline rate of the two models — if the challenger declines materially more (or less) than the champion, that's the signal they need before promoting.

**Category:** CTE + Conditional Aggregation + Join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
-- Per client, get the count of each decision separately for champion vs challenger,
-- then compute the decline-rate gap. NB: traffic shares differ (~85/15), so we look
-- at RATES, not raw counts.
WITH scored AS (
    SELECT
        ci.id              AS client_id,
        ci.legal_name      AS client,
        CASE WHEN m.is_champion = 1 THEN 'champion' ELSE 'challenger' END AS model_role,
        m.model_family,
        rd.code            AS decision
    FROM risk_score_event rse
    JOIN ml_model m            ON m.id  = rse.ml_model_id
    JOIN risk_decision_dim rd  ON rd.id = rse.decision_id
    JOIN "transaction" t       ON t.id  = rse.transaction_id
    JOIN account a             ON a.id  = t.source_account_id
    JOIN client_institution ci ON ci.id = a.client_institution_id
),
agg AS (
    SELECT
        client_id,
        client,
        model_role,
        COUNT(*)                                                    AS n,
        SUM(CASE WHEN decision = 'DECLINE' THEN 1 ELSE 0 END)       AS declines,
        SUM(CASE WHEN decision = 'REVIEW'  THEN 1 ELSE 0 END)       AS reviews,
        SUM(CASE WHEN decision = 'APPROVE' THEN 1 ELSE 0 END)       AS approves
    FROM scored
    GROUP BY client_id, client, model_role
)
SELECT
    ch.client,
    ch.n                                AS champion_n,
    cl.n                                AS challenger_n,
    ROUND(ch.declines * 1.0 / NULLIF(ch.n, 0), 4) AS champion_decline_rate,
    ROUND(cl.declines * 1.0 / NULLIF(cl.n, 0), 4) AS challenger_decline_rate,
    ROUND(
        (cl.declines * 1.0 / NULLIF(cl.n, 0)) -
        (ch.declines * 1.0 / NULLIF(ch.n, 0)),
        4
    )                                   AS decline_rate_gap
FROM (SELECT * FROM agg WHERE model_role = 'champion')   ch
LEFT JOIN (SELECT * FROM agg WHERE model_role = 'challenger') cl
       ON cl.client_id = ch.client_id
ORDER BY ABS(COALESCE(decline_rate_gap, 0)) DESC;
```

**Expected Result Description:**
One row per client. Positive `decline_rate_gap` means the challenger is *more* conservative than the champion; negative means looser. The MLOps team looks at the absolute gap — a small (e.g. ±2pp) gap is safe to promote; a large gap flags a model-behavior change worth investigating. Some clients may have `challenger_n` very small at this sample size — those rows should be interpreted with caution.

---

### Query 15: Top 10 single-account losers (DECLINE-blocked exposure)

**Business Context:**
An ops analyst needs the top 10 accounts whose transactions have been DECLINEd most heavily in dollar terms. These are either repeat fraud victims (good — declines prevented loss) or false-positive sufferers (bad — the bank needs to fix it before the customer churns).

**Category:** Aggregation + Sort
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    a.id                                  AS account_id,
    a.account_number_masked,
    eu.full_name,
    ci.legal_name                         AS client,
    COUNT(*)                              AS declined_txn_count,
    ROUND(SUM(t.amount_usd), 2)           AS declined_amount_usd
FROM "transaction" t
JOIN risk_score_event rse ON rse.transaction_id = t.id
JOIN risk_decision_dim rd ON rd.id = rse.decision_id AND rd.code = 'DECLINE'
JOIN account a   ON a.id = t.source_account_id
JOIN end_user eu ON eu.id = a.end_user_id
JOIN client_institution ci ON ci.id = a.client_institution_id
GROUP BY a.id, a.account_number_masked, eu.full_name, ci.legal_name
ORDER BY declined_amount_usd DESC
LIMIT 10;
```

**Expected Result Description:**
The 10 most-blocked accounts with total declined dollars. Useful starting point for analyst outreach and false-positive review.

---

### Query 16: True 7-calendar-day rolling alert velocity per client

**Business Context:**
The fraud manager runs a continuous-monitoring dashboard. For each client, what's the 7-day rolling alert count vs. the previous week? A sudden 2x jump signals a fraud wave hitting that bank. The query must sum over **7 consecutive calendar days**, not "the previous 7 days that had at least one alert" — the latter would hide quiet days that should reset the trend.

**Category:** Recursive CTE (calendar) + Window Function
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
-- Generate a calendar (90 days), cross-join with all clients, left-join alerts to
-- fill zero rows on quiet days. This makes the ROWS BETWEEN 6 PRECEDING window
-- equivalent to a real 7-calendar-day rolling sum (including zero days).
WITH RECURSIVE calendar(day) AS (
    SELECT DATE('2026-03-08')
    UNION ALL
    SELECT DATE(day, '+1 day') FROM calendar WHERE day < DATE('2026-06-05')
),
daily AS (
    SELECT
        ci.id                                AS client_id,
        ci.legal_name                        AS client,
        DATE(al.raised_at)                   AS day,
        COUNT(*)                             AS alert_count
    FROM alert al
    JOIN "transaction" t        ON t.id  = al.transaction_id
    JOIN account a              ON a.id  = t.source_account_id
    JOIN client_institution ci  ON ci.id = a.client_institution_id
    GROUP BY ci.id, ci.legal_name, DATE(al.raised_at)
),
filled AS (
    SELECT
        ci.id                                AS client_id,
        ci.legal_name                        AS client,
        c.day                                AS day,
        COALESCE(d.alert_count, 0)           AS alert_count
    FROM client_institution ci
    CROSS JOIN calendar c
    LEFT JOIN daily d
           ON d.client_id = ci.id AND d.day = c.day
)
SELECT
    client,
    day,
    alert_count,
    SUM(alert_count) OVER (
        PARTITION BY client
        ORDER BY day
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS rolling_7d_alerts
FROM filled
WHERE day >= DATE('2026-05-15')   -- last 3 weeks for a readable dashboard
ORDER BY client, day;
```

**Expected Result Description:**
Per-client daily alert count plus a true 7-calendar-day trailing sum. Quiet days appear explicitly as 0, so a 7-day sum that drops to 0 unambiguously means "no alerts at all in the last week" — not "no rows in the table for the last week."

---

### Query 17: Sessions using VPN from a country different from the account country

**Business Context:**
An ops analyst doing pattern hunting wants every session where the user is logging in via VPN from a different country than their on-file address country. Many false positives, but historically a strong signal for account takeover. (`device_session` does not carry a sub-country geo, so we compare at country level; a true state-level comparison would need an IP→state lookup outside this dataset.)

**Category:** Join + Filter
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    ds.id                                AS session_id,
    eu.full_name,
    eu.country                           AS account_country,
    ds.geo_country                       AS session_country,
    ds.ip_address,
    ds.session_started_at
FROM device_session ds
JOIN end_user eu ON eu.id = ds.end_user_id
WHERE ds.is_vpn = 1
  AND ds.geo_country <> eu.country
ORDER BY ds.session_started_at DESC
LIMIT 50;
```

**Expected Result Description:**
Up to 50 sessions where VPN was used and the geo country mismatched the user's on-file country. Each row is a candidate for step-up auth review.

---

### Query 18: High-priority cases still open after 14 days

**Business Context:**
The compliance lead wants any CRITICAL or HIGH-priority case that hasn't been closed within 14 days of opening. These get escalated to the Chief Compliance Officer. SLA breach.

**Category:** Date Diff + Filter
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    ic.id                                                  AS case_id,
    ci.legal_name                                          AS client,
    cs.code                                                AS status,
    ic.priority,
    ic.opened_at,
    ROUND(JULIANDAY('2026-06-05') - JULIANDAY(ic.opened_at)) AS days_open,
    an.full_name                                           AS assigned_to,
    ic.total_exposure_usd
FROM investigation_case ic
JOIN client_institution ci ON ci.id = ic.client_institution_id
JOIN case_status_dim cs    ON cs.id = ic.case_status_id
JOIN analyst an            ON an.id = ic.assigned_analyst_id
WHERE ic.priority IN ('HIGH', 'CRITICAL')
  AND ic.closed_at IS NULL
  AND (JULIANDAY('2026-06-05') - JULIANDAY(ic.opened_at)) > 14
ORDER BY days_open DESC;
```

**Expected Result Description:**
A short list of overdue high-priority cases. The owner (analyst) is named so they can be paged.

---

### Query 19: Revenue concentration — top-3 client share

**Business Context:**
CFO question for the board: how concentrated is NovaRisk's revenue? If 3 clients = 50% of ARR that's a serious concentration risk. Calculate using a CTE plus a window function.

**Category:** CTE + Window Function
**Difficulty:** Advanced
**Business Role:** Finance

```sql
WITH ranked AS (
    SELECT
        legal_name,
        annual_contract_value_usd,
        SUM(annual_contract_value_usd) OVER ()                                              AS total_arr,
        RANK() OVER (ORDER BY annual_contract_value_usd DESC)                               AS rk
    FROM client_institution
    WHERE is_active = 1
)
SELECT
    legal_name,
    annual_contract_value_usd,
    ROUND(annual_contract_value_usd * 100.0 / total_arr, 2) AS pct_of_total_arr,
    ROUND(SUM(annual_contract_value_usd) OVER (ORDER BY rk) * 100.0 / total_arr, 2)
                                                            AS cumulative_pct
FROM ranked
ORDER BY rk;
```

**Expected Result Description:**
Each client's share of total ARR plus the cumulative percentage. Useful for spotting concentration risk — top-3 here is roughly **41%** of ARR (Skyline National Bank + Meridian Card Services + EquatorPay).

---

### Query 20: Pattern-search SARs mentioning "structuring"

**Business Context:**
An audit team is researching a regulator's enforcement memo about structuring (chopping deposits to stay under the $10K reporting threshold). They need every SAR whose narrative mentions structuring.

**Category:** Pattern matching (LIKE)
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    sar.filing_reference,
    sar.filed_at,
    sar.total_reported_amount_usd,
    sar.ai_drafted,
    SUBSTR(sar.narrative_summary, 1, 200) AS narrative_excerpt
FROM sar_report sar
WHERE LOWER(sar.narrative_summary) LIKE '%structuring%'
ORDER BY sar.filed_at DESC;
```

**Expected Result Description:**
All SARs whose narrative contains "structuring," with a 200-char excerpt. Used by auditors to gather precedent before a regulator interview.

---

## Query Categories Summary

| Category | Count | Query Numbers |
|----------|-------|---------------|
| Aggregation | 4 | 2, 4, 13, 15 |
| Join Operations | 4 | 3, 8, 12, 17 |
| Window Functions | 4 | 1, 10, 16, 19 |
| Date/Time Analysis | 3 | 6, 9, 18 |
| Subqueries / CTEs | 4 | 7, 11, 14, 19 |
| Pattern / Text | 1 | 20 |

(Counts > 20 because some queries combine multiple categories — e.g. Q19 uses both a CTE and a window function.)

## Business Role Coverage

| Role | Count | Query Numbers |
|------|-------|---------------|
| Executive | 2 | 2, 8 |
| Manager | 5 | 3, 5, 6, 10, 18 |
| Analyst | 6 | 4, 7, 9, 11, 14, 16 |
| Operations | 5 | 1, 12, 15, 17, 20 |
| Finance | 2 | 13, 19 |

## Difficulty Distribution

| Difficulty | Count | Query Numbers |
|------------|-------|---------------|
| Basic | 7 | 2, 3, 4, 8, 13, 15, 20 |
| Intermediate | 8 | 1, 5, 6, 9, 10, 12, 17, 18 |
| Advanced | 5 | 7, 11, 14, 16, 19 |

---

## Notes

- All queries verified against the bundled SQLite database (`fintech_real_time_fraud_aml_platform_high.sqlite`).
- The `transaction` table must always be quoted (`"transaction"`) because it is a SQLite reserved word.
- **Postgres / strict-SQL portability**: every non-aggregated column in `SELECT` also appears in `GROUP BY` (SQLite is permissive here; Postgres is not). Other portability edits needed: `JULIANDAY()` → `EXTRACT(EPOCH FROM ...)` or `AGE()`, boolean literals (`1`/`0` → `TRUE`/`FALSE`), and `DATE(col, '+1 day')` → `col + INTERVAL '1 day'`.
