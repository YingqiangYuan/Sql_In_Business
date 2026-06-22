# NestMart AI Customer Service System — SQL Query Reference

This document contains **20 business-oriented SQL query examples** covering the core analytical scenarios of NestMart's AI customer-service ticket processing system. Each query includes a complete business context, usage scenario, and expected result description.

## Dataset Size (for query result reference)

| Category | Row Count | Description |
|----------|-----------|-------------|
| **raw_ticket** | ~5,000 rows | 30 days of tickets in 2024-11, ~167 tickets/day |
| **step1/step3 output** | ~5,000 rows each | The AI system produces 1 Step1 + 1 Step3 output per ticket |
| **annotation_ground_truth** | ~1,000 rows | 500 evaluation tickets × 2 annotators |
| **evaluation_run** | 6 runs | v1 (baseline) → v2 → v3 → v4 → v5 (production) → v5 (regression) |
| **step1/step3_eval_detail** | ~3,000 rows each | 500 evaluation samples × 6 runs |
| **confusion_matrix** | ~250 rows | Aggregated from step1_eval_detail; per-run total = number of evaluation samples in that run |

## Quick Reference: Key Evaluation Run IDs

| run_id | Step1 Prompt | Step3 Prompt | Notes |
|--------|--------------|--------------|-------|
| `eval_20241110_140000` | v1 | v1 | baseline (accuracy 81.0%, violation rate 12.0%) |
| `eval_20241112_093000` | v2 | v1 | Fixed dispute_non_receipt misclassification (accuracy 87.0%) |
| `eval_20241115_143000` | v3 | v2 | Optimized sentiment + emphasized R002 |
| `eval_20241119_100000` | v4 | v2 | Added few-shot examples |
| `eval_20241123_140000` | v5 | v3 | Production candidate (accuracy 90.5%, violation rate 3.0%) |
| `eval_20241128_090000` | v5 | v3 | Post-production regression validation |

> **Quick glossary (Cohen's Kappa, LLM Judge, confusion matrix, A/B test, R001–R007 rules, etc.):** see §2 "Glossary" in `ecommerce_ai_customer_service_high_er_document-cn.md`.

> **About "current date":** This dataset is a **static snapshot of 2024-11** (ticket `submitted_at` falls within 2024-11-01 to 11-30). Queries that involve "last N days / waiting time / backlog days" uniformly use the **fixed reference date `2024-12-01`** as "today" rather than `DATE('now')`/`JULIANDAY('now')` (the actual runtime date would fall outside the data range and produce empty or distorted results). To switch to real-time, just replace `'2024-12-01'` with `'now'`.

---

## Query 1: Ticket Processing Priority Analysis for High-Value Users

**Business Context:**
The customer-service team lead needs to understand the ticket-processing status of VIP users (Gold and Platinum tiers) each day to ensure high-value users receive priority service. The questions the lead cares about are: How many VIP tickets are waiting to be processed? What is the average submission time of these tickets? Which VIP users have submitted tickets? This query helps the lead quickly understand high-value customer complaints that need priority handling at the morning standup, preventing customer churn.

**Query Category:** Join + Aggregation
**Difficulty:** Basic
**Business Role:** Operations Manager

**SQL Query:**
```sql
SELECT
    u.tier_code AS membership_tier,
    COUNT(DISTINCT rt.ticket_id) AS ticket_count,
    COUNT(DISTINCT u.user_id) AS user_count,
    ROUND(AVG(JULIANDAY('2024-12-01') - JULIANDAY(rt.submitted_at)), 1) AS avg_wait_days,
    GROUP_CONCAT(DISTINCT u.user_name) AS user_list
FROM raw_ticket rt
JOIN user u ON rt.user_id = u.user_id
WHERE u.tier_code IN ('vip_gold', 'vip_platinum')
    AND rt.submitted_at >= DATE('2024-12-01', '-7 days')
GROUP BY u.tier_code
ORDER BY ticket_count DESC;
```

**Expected Result Description:**
Returns VIP user ticket statistics for the past 7 days. Based on this dataset's size (~5,000 tickets × 30 days, VIPs ~20%), VIP tickets over 7 days total approximately 230. The result might show Gold users with ~190 tickets (involving ~80 users, average wait 2.3 days); Platinum users with ~40 tickets (involving ~20 users, average wait 1.8 days). The lead can use this to determine whether additional staff are needed to handle VIP tickets.

---

## Query 2: Prompt Version Iteration Effect Comparison

**Business Context:**
After optimizing the Step1 intent recognition Prompt, ML engineers need to demonstrate the improvement of the new version compared to the baseline. The engineer needs to answer: How much has accuracy improved? Which metrics have significantly improved? Are these improvements worth deploying to production? This query generates a version comparison report containing percentage changes for all key metrics, helping technical decision-makers quickly determine whether to switch to the new Prompt version.

**Query Category:** Join + Calculated Fields
**Difficulty:** Intermediate
**Business Role:** ML Engineer

**SQL Query:**
```sql
SELECT
    pc.metric_name AS metric_name,
    ROUND(pc.baseline_value * 100, 2) || '%' AS baseline_value,
    ROUND(pc.experiment_value * 100, 2) || '%' AS experiment_value,
    CASE
        WHEN pc.improvement_pct > 0 THEN '+' || ROUND(pc.improvement_pct, 1) || '%'
        ELSE ROUND(pc.improvement_pct, 1) || '%'
    END AS improvement,
    CASE WHEN pc.is_significant THEN '✓ Significant' ELSE '- Not Significant' END AS statistical_significance,
    pv_baseline.version_code AS baseline_version,
    pv_exp.version_code AS experiment_version
FROM prompt_comparison pc
JOIN evaluation_run er_baseline ON pc.baseline_run_id = er_baseline.run_id
JOIN evaluation_run er_exp ON pc.experiment_run_id = er_exp.run_id
JOIN prompt_version pv_baseline ON er_baseline.step1_prompt_id = pv_baseline.prompt_id
JOIN prompt_version pv_exp ON er_exp.step1_prompt_id = pv_exp.prompt_id
WHERE pv_baseline.step_name = 'step1_intent'
ORDER BY pc.comparison_id;
```

**Expected Result Description:**
Returns comparison results such as "step1_accuracy: 81% → 87%, +7.4%, ✓ Significant". The engineer can see across-the-board improvements in v2 compared to v1 on overall accuracy, specific-intent (dispute_non_receipt) accuracy, and other metrics, supporting the deployment decision.

---

## Query 3: Identification of the Most Confusable Intent Pairs

**Business Context:**
When improving the intent-recognition system, prompt engineers need to identify the intent combinations most frequently misclassified by the AI. For example, "package not received" is often misclassified as "refund request" because users describing not receiving their package typically mention "refund". The engineer needs to ask: Which intent pairs are most confusable? How many confused samples are there? This information helps engineers add targeted disambiguation guidance to the Prompt (such as "read the full text before classifying"), thereby improving accuracy.

**Query Category:** Aggregation + Subquery
**Difficulty:** Intermediate
**Business Role:** ML Engineer

**SQL Query:**
```sql
SELECT
    cm.true_label AS true_intent,
    cm.predicted_label AS misclassified_as,
    cm.count AS sample_count,
    ROUND(cm.count * 100.0 / total.true_total, 1) AS misclassification_rate_pct,
    ic_true.intent_name_cn AS true_intent_name,
    ic_pred.intent_name_cn AS misclassified_intent_name
FROM confusion_matrix cm
JOIN intent_category ic_true ON cm.true_label = ic_true.intent_code
JOIN intent_category ic_pred ON cm.predicted_label = ic_pred.intent_code
JOIN (
    SELECT run_id, true_label, SUM(count) AS true_total
    FROM confusion_matrix
    WHERE run_id = 'eval_20241110_140000'  -- denominator must be scoped to the same run, otherwise it mixes across 6 runs
    GROUP BY run_id, true_label
) total ON cm.true_label = total.true_label AND cm.run_id = total.run_id
WHERE cm.true_label != cm.predicted_label  -- only look at misclassifications
    AND cm.run_id = 'eval_20241110_140000'  -- the run using v1 Prompt
ORDER BY cm.count DESC
LIMIT 5;
```

**Expected Result Description:**
Returns the top 5 most common misclassification combinations, e.g., "dispute_non_receipt → refund_request: 15 samples, 23% misclassification rate". The engineer added a "read full text before classifying" instruction in v2 Prompt based on this finding, reducing this misclassification rate to 8%.

---

## Query 4: Root Cause Analysis of Rule Violation Cases

**Business Context:**
At the weekly QA meeting, the customer-service quality manager needs to report on the AI system's rule compliance. The manager cares about: Which rules are being frequently violated? How severe are the violations? Are there specific patterns? For example, if the AI is frequently and incorrectly self-approving refunds for "third-party seller items" (violating rule R002), this means the AI does not understand the core business rule that "decision authority belongs to the seller", and the Prompt needs to emphasize this. This query generates a Top list of rule-violation cases, helping locate Prompt improvement directions.

**Query Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Quality Manager

**SQL Query:**
```sql
SELECT
    dr.rule_id AS rule_id,
    dr.rule_name AS rule_name,
    COUNT(rvc.case_id) AS violation_count,
    SUM(CASE WHEN rvc.impact_severity = 'critical' THEN 1 ELSE 0 END) AS critical_violation_count,
    SUM(CASE WHEN rvc.fix_status = 'fixed' THEN 1 ELSE 0 END) AS fixed_count,
    GROUP_CONCAT(DISTINCT rvc.fix_prompt_version) AS fix_versions,
    ROUND(AVG(CASE WHEN rvc.impact_severity = 'critical' THEN 1.0
                   WHEN rvc.impact_severity = 'high' THEN 0.7
                   WHEN rvc.impact_severity = 'medium' THEN 0.3
                   ELSE 0 END), 2) AS avg_severity_score
FROM decision_rule dr
JOIN rule_violation_case rvc ON dr.rule_id = rvc.rule_id
WHERE rvc.run_id = 'eval_20241110_140000'
GROUP BY dr.rule_id, dr.rule_name
ORDER BY violation_count DESC, avg_severity_score DESC
LIMIT 10;
```

**Expected Result Description:**
Returns statistics such as "R002 (Hand off third-party seller cases): 8 violations, 5 critical, 7 already fixed in v2". The manager can see R002 is the most frequently violated rule and has been specifically improved in the v2 Prompt.

---

## Query 5: Annotator Performance and Agreement Ranking

**Business Context:**
Each month, the annotation project lead needs to evaluate the team's work quality to determine performance bonus allocations and training needs. The lead needs to answer: Which annotators have the highest workload? How is the annotation quality? Does their agreement rate (Cohen's Kappa) with other annotators meet the standard (>0.75)? Do any annotators need additional training? This query generates an annotator performance leaderboard combining workload, quality, and agreement, helping the lead make fair performance evaluations.

**Query Category:** Aggregation + Ranking
**Difficulty:** Basic
**Business Role:** Annotation Manager

**SQL Query:**
```sql
SELECT
    a.annotator_name AS annotator,
    a.role AS role,
    a.total_annotations AS total_annotations,
    ROUND(a.avg_confidence, 2) AS avg_confidence,
    ROUND(COALESCE(a.agreement_rate, 0), 3) AS agreement_kappa,
    CASE
        WHEN a.agreement_rate >= 0.90 THEN 'Excellent'
        WHEN a.agreement_rate >= 0.75 THEN 'Good'
        WHEN a.agreement_rate >= 0.60 THEN 'Acceptable'
        WHEN a.agreement_rate IS NULL THEN 'N/A'
        ELSE 'Needs Improvement'
    END AS quality_grade,
    CAST((JULIANDAY('2024-12-01') - JULIANDAY(a.joined_date)) AS INTEGER) AS days_on_team
FROM annotator a
WHERE a.role IN ('annotator', 'reviewer')
ORDER BY a.total_annotations DESC, a.agreement_rate DESC;
```

**Expected Result Description:**
Returns the annotator ranking, e.g., "Wang Jingyi: 235 annotations, avg confidence 2.9, Kappa 0.94, Excellent". The lead can see Wang Jingyi has the highest quality, Zhang Xiaoyue has the highest workload, and Liu Meiqi has a lower agreement rate (0.87) and needs training.

---

## Query 6: User Refund-Frequency Risk Alert

**Business Context:**
Risk analysts monitor high-frequency refund users daily to prevent malicious refunds and fraudulent behavior. Per business rule R004, users with 3+ refunds within 30 days require escalation to human review. The analyst needs to identify: Which users are approaching or have already triggered this threshold? What are these users' spending amounts and membership tiers? Is early intervention needed? This query generates a high-risk user alert list, helping analysts proactively identify abnormal behavior patterns and protect platform interests.

**Query Category:** Join + Filtering
**Difficulty:** Intermediate
**Business Role:** Risk Analyst

**SQL Query:**
```sql
SELECT
    u.user_id AS user_id,
    u.user_name AS user_name,
    u.tier_code AS membership_tier,
    u.refund_count_30days AS refund_count_30d,
    u.total_order_count AS total_order_count,
    ROUND(u.total_spent_amount, 2) AS total_spent_amount,
    ROUND(u.refund_count_30days * 100.0 / NULLIF(u.total_order_count, 0), 1) AS refund_rate_pct,
    CASE
        WHEN u.refund_count_30days >= 3 THEN '⚠️ R004 rule triggered'
        WHEN u.refund_count_30days = 2 THEN '⚡ Approaching threshold'
        ELSE 'Normal'
    END AS risk_status
FROM user u
WHERE u.refund_count_30days >= 2
ORDER BY u.refund_count_30days DESC, u.total_spent_amount DESC
LIMIT 20;
```

**Expected Result Description:**
Returns a high-risk user list, e.g., "U00000123 (Li): vip_silver, 3 refunds (30d), 15 total orders, $650 spent, 20% refund rate, ⚠️ R004 triggered". The analyst can see that although this user is at the Silver tier, the refund frequency is abnormal and requires human review intervention.

---

## Query 7: AI Processing Performance and Cost Analysis

**Business Context:**
The technical operations manager needs to report the AI system's operating costs and performance metrics to the CFO. The CFO cares about: What is the average processing time per ticket? What are the token consumption costs? Is there room for optimization? Per the business context, Claude 3.5 Sonnet costs approximately $0.015 per 1000 output tokens. The manager needs to compute: the total token consumption and corresponding cost for Step1 and Step3, evaluate the cost savings compared to human agents (with $150 daily wage), and justify the AI investment.

**Query Category:** Aggregation + Calculated Fields
**Difficulty:** Intermediate
**Business Role:** Technical Operations

**SQL Query:**
```sql
SELECT
    'Step 1: Intent Recognition' AS processing_step,
    COUNT(*) AS tickets_processed,
    ROUND(AVG(s1.latency_ms), 0) AS avg_latency_ms,
    ROUND(AVG(s1.input_tokens), 0) AS avg_input_tokens,
    ROUND(AVG(s1.output_tokens), 0) AS avg_output_tokens,
    SUM(s1.output_tokens) AS total_output_tokens,
    ROUND(SUM(s1.output_tokens) / 1000.0 * 0.015, 2) AS total_cost_usd,
    ROUND(SUM(s1.output_tokens) / 1000.0 * 0.015 / COUNT(*), 4) AS cost_per_ticket_usd
FROM step1_intent_output s1

UNION ALL

SELECT
    'Step 3: Decision Strategy',
    COUNT(*),
    ROUND(AVG(s3.latency_ms), 0),
    NULL AS avg_input_tokens,
    NULL AS avg_output_tokens,
    NULL AS total_output_tokens,
    ROUND(COUNT(*) * 224 / 1000.0 * 0.015, 2),  -- estimated output tokens ~224
    ROUND(224 / 1000.0 * 0.015, 4)
FROM step3_decision_output s3

UNION ALL

SELECT
    'Total',
    (SELECT COUNT(*) FROM step1_intent_output) + (SELECT COUNT(*) FROM step3_decision_output),
    NULL,
    NULL,
    NULL,
    (SELECT SUM(output_tokens) FROM step1_intent_output) +
        (SELECT COUNT(*) * 224 FROM step3_decision_output),
    ROUND((SELECT SUM(output_tokens) FROM step1_intent_output) / 1000.0 * 0.015 +
          (SELECT COUNT(*) FROM step3_decision_output) * 224 / 1000.0 * 0.015, 2),
    ROUND(((SELECT SUM(output_tokens) FROM step1_intent_output) / 1000.0 * 0.015 +
           (SELECT COUNT(*) FROM step3_decision_output) * 224 / 1000.0 * 0.015) /
          ((SELECT COUNT(*) FROM step1_intent_output) + (SELECT COUNT(*) FROM step3_decision_output)), 4);
```

**Expected Result Description:**
Returns "Step1: ~5,000 tickets, 1847ms avg latency, 178 avg output tokens, $13.35 total cost, $0.0027 per-ticket cost". Step3 is at a similar scale, with a combined cost of about $25 / 5000 tickets ($0.005/ticket), far below human-handling cost (~$4.69/ticket, assuming a CS rep handles 71 tickets/day at a $150 daily wage). The manager can demonstrate that AI saves approximately $11,100/month (estimated as 3,200 tickets/day × 30 days × $0.115 in savings).

---

## Query 8: Ticket Sentiment Distribution and Urgency Correlation Analysis

**Business Context:**
The customer experience manager needs to understand the relationship between user sentiment and issue urgency to optimize customer service response strategy. The manager wants to know: Are all tickets from angry users tagged as high urgency? How many tickets from neutral-sentiment users are actually urgent? If many angry users have urgency misclassified as "low", this indicates the AI's sentiment understanding is insufficient and needs adjustment. This query generates a sentiment × urgency cross-tabulation, helping the manager identify blind spots in AI judgment and improve user experience.

**Query Category:** Cross Tabulation + Aggregation
**Difficulty:** Basic
**Business Role:** Customer Experience Manager

**SQL Query:**
```sql
SELECT
    s1.sentiment AS sentiment,
    s1.urgency AS urgency,
    COUNT(*) AS ticket_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (PARTITION BY s1.sentiment), 1) AS sentiment_share_pct,
    ROUND(AVG(CASE WHEN sed.is_correct THEN 1.0 ELSE 0.0 END), 3) AS intent_accuracy,
    GROUP_CONCAT(DISTINCT ic.intent_name_cn) AS main_intent_types
FROM step1_intent_output s1
JOIN step1_eval_detail sed ON s1.output_id = sed.output_id
JOIN intent_category ic ON s1.primary_intent = ic.intent_code
WHERE sed.run_id = 'eval_20241112_093000'
GROUP BY s1.sentiment, s1.urgency
ORDER BY s1.sentiment,
    CASE s1.urgency WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END;
```

**Expected Result Description:**
Returns "angry sentiment + high urgency: 85 tickets (90%), 0.88 accuracy, main intents include dispute_non_receipt/complaint_quality". The manager can see 90% of angry-user tickets are correctly tagged as high urgency, but 10% are still tagged as medium/low urgency and need improvement.

---

## Query 9: Daily Ticket Volume Trend and AI Processing Capacity Planning

**Business Context:**
The operations analyst needs to forecast future ticket volume to plan AI system capacity. The analyst needs to answer: What is the ticket volume trend over the past 30 days? Are there cyclical patterns (low on weekends, high on weekdays)? How much will ticket volume spike during peak seasons (like Black Friday)? The current AI system handles 3,200 tickets/day — if peak season reaches 8,000 tickets/day, is scaling needed? This query generates a daily ticket-volume time series, helping the analyst forecast future demand from historical data and avoid system overload.

**Query Category:** Date/Time Analysis + Aggregation
**Difficulty:** Intermediate
**Business Role:** Operations Analyst

**SQL Query:**
```sql
SELECT
    DATE(rt.submitted_at) AS date,
    CASE CAST(STRFTIME('%w', rt.submitted_at) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS day_of_week,
    COUNT(*) AS ticket_count,
    COUNT(CASE WHEN rt.has_attachment THEN 1 END) AS tickets_with_attachments,
    ROUND(AVG(CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 1.0 ELSE 0.0 END), 3) AS vip_share,
    GROUP_CONCAT(DISTINCT rt.channel) AS submission_channels
FROM raw_ticket rt
JOIN user u ON rt.user_id = u.user_id
WHERE DATE(rt.submitted_at) >= DATE('2024-12-01', '-30 days')
GROUP BY DATE(rt.submitted_at)
ORDER BY date DESC;
```

**Expected Result Description:**
Returns daily statistics, e.g., "2024-11-15 (Friday): ~180 tickets, ~55 with attachments, 0.20 VIP share, channels include web_form/app/chat/email/phone_transcript". The analyst can see weekdays average ~170–200 tickets/day, dropping to ~120 on weekends (this dataset's 5,000 tickets ÷ 30 days ≈ 167 daily average), and plan resources accordingly.

---

## Query 10: LLM Judge Score vs. Human Annotation Agreement Analysis

**Business Context:**
When validating the reliability of the LLM-as-Judge approach, ML researchers need to compare the correlation between LLM Judge scores and human annotation results. The researcher wants to know: Of the samples given a high score (4–5) by the LLM Judge, how many were actually correctly annotated by humans? Does the LLM Judge have systematic bias (e.g., inflated scores for correctly classified samples)? If Judge scores do not correlate with actual accuracy, the Judge itself needs calibration. This query generates the accuracy distribution of Judge scores, helping evaluate the validity of the Judge method.

**Query Category:** Aggregation + Statistical Analysis
**Difficulty:** Advanced
**Business Role:** ML Researcher

**SQL Query:**
```sql
SELECT
    CASE
        WHEN sed.judge_reasoning_score >= 4 THEN 'High (4-5)'
        WHEN sed.judge_reasoning_score >= 3 THEN 'Mid (3)'
        ELSE 'Low (1-2)'
    END AS judge_score_bucket,
    COUNT(*) AS sample_count,
    SUM(CASE WHEN sed.is_correct THEN 1 ELSE 0 END) AS correctly_classified_count,
    ROUND(AVG(CASE WHEN sed.is_correct THEN 1.0 ELSE 0.0 END), 3) AS actual_accuracy,
    ROUND(AVG(sed.judge_reasoning_score), 2) AS avg_reasoning_score,
    ROUND(AVG(sed.judge_completeness_score), 2) AS avg_completeness_score,
    -- Native SQLite has no STDEV(); use sqrt(E[x^2] - E[x]^2) to manually compute population standard deviation
    ROUND(SQRT(
        AVG(sed.judge_reasoning_score * sed.judge_reasoning_score)
        - AVG(sed.judge_reasoning_score) * AVG(sed.judge_reasoning_score)
    ), 2) AS reasoning_score_stddev
FROM step1_eval_detail sed
WHERE sed.run_id = 'eval_20241112_093000'
GROUP BY
    CASE
        WHEN sed.judge_reasoning_score >= 4 THEN 'High (4-5)'
        WHEN sed.judge_reasoning_score >= 3 THEN 'Mid (3)'
        ELSE 'Low (1-2)'
    END
ORDER BY
    CASE
        WHEN sed.judge_reasoning_score >= 4 THEN 1
        WHEN sed.judge_reasoning_score >= 3 THEN 2
        ELSE 3
    END;
```

**Expected Result Description:**
Returns "High (4-5): 320 samples, 305 correct, 0.953 actual accuracy, 4.4 avg reasoning score". The researcher can see Judge high scores are strongly correlated with high accuracy, but 15 high-scored samples were actually misclassified — these false-positive cases need analysis.

---

## Query 11: Product Category vs. Ticket Type Correlation Analysis

**Business Context:**
The product operations manager needs to understand the complaint characteristics of different product categories to improve product quality and logistics. The manager wants to know: Are bedding items more prone to damage? Do lighting items have high return rates? Do kitchenware items receive many quality complaints? This information helps the manager identify high-risk categories and feed improvement requests back to the supply-chain team. For example, if "bedding — damage complaint" is abnormally high, packaging quality needs checking; if "lighting — 7-day no-reason returns" is high, image-versus-physical discrepancy is likely the cause.

**Query Category:** Join + Cross Tabulation
**Difficulty:** Intermediate
**Business Role:** Product Operations

**SQL Query:**
```sql
SELECT
    p.category AS product_category,
    ic.intent_name_cn AS ticket_intent,
    COUNT(DISTINCT rt.ticket_id) AS ticket_count,
    ROUND(AVG(o.order_amount), 2) AS avg_order_amount,
    ROUND(COUNT(DISTINCT rt.ticket_id) * 100.0 /
        SUM(COUNT(DISTINCT rt.ticket_id)) OVER (PARTITION BY p.category), 1) AS category_share_pct,
    GROUP_CONCAT(DISTINCT p.seller_type_code) AS seller_types
FROM raw_ticket rt
LEFT JOIN "order" o ON rt.order_id = o.order_id
LEFT JOIN product p ON o.product_id = p.product_id
JOIN step1_intent_output s1 ON rt.ticket_id = s1.ticket_id
JOIN intent_category ic ON s1.primary_intent = ic.intent_code
WHERE p.category IS NOT NULL
GROUP BY p.category, ic.intent_name_cn
HAVING COUNT(DISTINCT rt.ticket_id) >= 3  -- at least 3 tickets
ORDER BY p.category, ticket_count DESC;
```

**Expected Result Description:**
Returns a category × intent cross-table, e.g., "Bedding — Logistics dispute / received damaged item: 18 tickets, $128 avg amount, 35% category share, nestmart_original seller". The manager can compare the distribution and average amount of different ticket intents within each category cell-by-cell to identify "category-intent" combinations that warrant attention (combined with business judgment as to whether it's a packaging or product description issue). Note: in this dataset, ticket intent and product category are independently generated and do not pre-assume a strong correlation like "certain categories must have high damage"; in real business scenarios, this query template can be used to verify whether such correlations exist.

---

## Query 12: Evaluation Run Historical Trend Analysis

**Business Context:**
The Tech Lead needs to showcase the continuous improvement journey of the AI system to the VP of Engineering. The VP cares about: What metric improvements have Prompt iterations brought over the past few weeks? What are the trends of Step1 accuracy and Step3 rule violation rate? Are the improvements stable? Is there a regression risk? This query generates a time-series chart of evaluation metric changes, helping the Tech Lead visually demonstrate the team's engineering achievements and secure more resource investment.

**Query Category:** Time Series + Trend Analysis
**Difficulty:** Intermediate
**Business Role:** Tech Lead

**SQL Query:**
```sql
SELECT
    er.run_id AS run_id,
    DATETIME(er.started_at) AS run_time,
    pv1.version_code AS step1_prompt_version,
    pv3.version_code AS step3_prompt_version,
    er.triggered_by AS triggered_by,
    ROUND(er.step1_accuracy, 3) AS step1_accuracy,
    ROUND(er.step3_rule_violation_rate, 3) AS step3_violation_rate,
    ROUND(er.step1_judge_avg_score, 2) AS step1_judge_avg_score,
    ROUND(er.step3_judge_avg_score, 2) AS step3_judge_avg_score,
    er.total_tickets_evaluated AS tickets_evaluated,
    CAST((JULIANDAY(er.completed_at) - JULIANDAY(er.started_at)) * 24 * 60 AS INTEGER) AS run_duration_min
FROM evaluation_run er
JOIN prompt_version pv1 ON er.step1_prompt_id = pv1.prompt_id
JOIN prompt_version pv3 ON er.step3_prompt_id = pv3.prompt_id
WHERE er.run_status = 'completed'
ORDER BY er.started_at;
```

**Expected Result Description:**
Returns the full iteration trend across 6 runs: `eval_20241110 (v1, 0.81 accuracy, 0.12 violation rate) → eval_20241112 (v2, 0.87 / 0.042) → eval_20241115 (v3, 0.875 / 0.040) → eval_20241119 (v4, 0.890 / 0.035) → eval_20241123 (v5, 0.905 / 0.030) → eval_20241128 (v5 regression, 0.902 / 0.031)`. The Tech Lead can showcase the engineering value of "5 versions cumulatively improving accuracy by +9.5pp and reducing rule violation rate by 75%".

---

## Query 13: Feature Profile of Tickets That Frequently Trigger Rule Violations

**Business Context:**
The quality analyst needs to dive deep into why certain tickets are more prone to rule violations. The analyst wants to know: Which user features (membership tier, refund history) and order features (amount, seller type) are strongly correlated with rule violations? For example, if third-party seller orders have a particularly high violation rate, this indicates the AI's understanding of the "hand off to seller" rule is insufficient. This query generates the feature distribution of violation cases, helping the analyst pinpoint root causes and provide improvement recommendations to the ML team.

**Query Category:** Join + Feature Analysis
**Difficulty:** Advanced
**Business Role:** Quality Analyst

**SQL Query:**
```sql
WITH violation_tickets AS (
    SELECT DISTINCT rvc.ticket_id
    FROM rule_violation_case rvc
    WHERE rvc.run_id = 'eval_20241110_140000'
        AND rvc.impact_severity IN ('critical', 'high')
)
SELECT
    'User Feature' AS feature_category,
    u.tier_code AS feature_value,
    COUNT(DISTINCT rt.ticket_id) AS violation_ticket_count,
    ROUND(AVG(u.refund_count_30days), 1) AS avg_refund_count_30d,
    ROUND(AVG(o.order_amount), 2) AS avg_order_amount,
    GROUP_CONCAT(DISTINCT dr.rule_id) AS violated_rule_list
FROM violation_tickets vt
JOIN raw_ticket rt ON vt.ticket_id = rt.ticket_id
JOIN user u ON rt.user_id = u.user_id
LEFT JOIN "order" o ON rt.order_id = o.order_id
JOIN rule_violation_case rvc ON vt.ticket_id = rvc.ticket_id
JOIN decision_rule dr ON rvc.rule_id = dr.rule_id
GROUP BY u.tier_code

UNION ALL

SELECT
    'Seller Type',
    p.seller_type_code,
    COUNT(DISTINCT rt.ticket_id),
    ROUND(AVG(u.refund_count_30days), 1),
    ROUND(AVG(o.order_amount), 2),
    GROUP_CONCAT(DISTINCT dr.rule_id)
FROM violation_tickets vt
JOIN raw_ticket rt ON vt.ticket_id = rt.ticket_id
JOIN user u ON rt.user_id = u.user_id
JOIN "order" o ON rt.order_id = o.order_id
JOIN product p ON o.product_id = p.product_id
JOIN rule_violation_case rvc ON vt.ticket_id = rvc.ticket_id
JOIN decision_rule dr ON rvc.rule_id = dr.rule_id
GROUP BY p.seller_type_code
ORDER BY feature_category, violation_ticket_count DESC;
```

**Expected Result Description:**
Returns "User Feature — regular: 12 violation tickets, 1.8 avg refund count, $75 avg amount, violating R002/R003"; "Seller Type — third_party: 8 violations, $85 avg amount, violating R002/R003". This query decomposes critical/high severity violation cases along two dimensions — user tier and seller type — helping the analyst pinpoint "which type of user / which type of seller is more prone to severe violations". Note: in this dataset, the violated rules in `rule_violation_case` are most frequently R002 (third-party handoff) and R003 (high amount) (see Query 4), but cases and specific tickets' seller_type are sampled independently and do not pre-assume "third_party necessarily concentrates R002 violations"; this template can be used on real data to verify whether such correlations exist.

---

## Query 14: Ticket Processing SLA Monitoring

**Business Context:**
The CS operations lead has set SLA targets: VIP user tickets must be processed within 24 hours, regular user tickets within 48 hours. Each morning, the lead needs to check: How many tickets are overdue? What is the user-tier distribution of overdue tickets? Does the AI system promptly escalate urgent tickets to humans? This query generates an SLA compliance report, helping the lead identify tickets that need expedited handling and prevent customer complaints from escalating.

**Query Category:** Date/Time Calculation + SLA Monitoring
**Difficulty:** Intermediate
**Business Role:** Operations Manager

**SQL Query:**
```sql
-- SLA = "handling time" = step3 decision completion time - ticket submission time (not "ticket age = now - submitted")
-- AI processes in seconds, so compliance should be close to 100%; overdue mostly happens on tickets escalated to humans
SELECT
    u.tier_code AS membership_tier,
    CASE
        WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 24
        ELSE 48
    END AS sla_hours,
    COUNT(*) AS total_tickets,
    SUM(CASE
        WHEN (JULIANDAY(s3.processed_at) - JULIANDAY(rt.submitted_at)) * 24 <=
            CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 24 ELSE 48 END
        THEN 1 ELSE 0
    END) AS within_sla_tickets,
    SUM(CASE
        WHEN (JULIANDAY(s3.processed_at) - JULIANDAY(rt.submitted_at)) * 24 >
            CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 24 ELSE 48 END
        THEN 1 ELSE 0
    END) AS overdue_tickets,
    ROUND(SUM(CASE
        WHEN (JULIANDAY(s3.processed_at) - JULIANDAY(rt.submitted_at)) * 24 <=
            CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 24 ELSE 48 END
        THEN 1.0 ELSE 0.0
    END) / COUNT(*) * 100, 1) AS sla_compliance_pct,
    ROUND(MAX((JULIANDAY(s3.processed_at) - JULIANDAY(rt.submitted_at)) * 24), 2) AS max_processing_hours
FROM raw_ticket rt
JOIN user u ON rt.user_id = u.user_id
JOIN step3_decision_output s3 ON rt.ticket_id = s3.ticket_id
WHERE DATE(rt.submitted_at) >= DATE('2024-12-01', '-7 days')
GROUP BY u.tier_code
ORDER BY
    CASE u.tier_code
        WHEN 'vip_platinum' THEN 1
        WHEN 'vip_gold' THEN 2
        WHEN 'vip_silver' THEN 3
        WHEN 'regular' THEN 4
        ELSE 5
    END;
```

**Expected Result Description:**
Returns something like "vip_gold: 24h SLA, ~190 total tickets, ~190 within SLA, 0 overdue, 100.0% compliance rate, max processing 0.01 hours". Since AI processes in seconds (`processed_at - submitted_at` ≈ a few seconds), all tiers' compliance rates are close to 100% — this is precisely the core value of AI customer service compared to humans (AHT ~8 minutes). What the lead really needs to watch is the subset of tickets escalated to humans (`escalate_to_human = 1`), as those enter the human queue and incur real latency (this query only reflects AI auto-processing latency). Under this dataset's 7-day rolling window, regular (48h SLA) tickets total ~900, while vip_silver/gold/platinum total ~230.

---

## Query 15: Correlation Analysis between AI Decision Confidence and Actual Accuracy

**Business Context:**
When evaluating the AI system's "self-awareness", the ML engineer needs to verify: Are high-confidence (>0.9) AI decisions actually more accurate? Should low-confidence decisions automatically be escalated to humans? If high-confidence decisions still have a 20% error rate, this indicates the model is overconfident and needs calibration. This query generates a confidence-bucket vs. accuracy comparison, helping the engineer set a reasonable "escalate to human" threshold (e.g., auto-escalate when confidence < 0.7).

**Query Category:** Statistical Analysis + Bucketing
**Difficulty:** Advanced
**Business Role:** ML Engineer

**SQL Query:**
```sql
WITH confidence_buckets AS (
    SELECT
        s3.output_id,
        s3.action,
        s3.confidence,
        s3.escalate_to_human,
        sed.rule_check_passed,
        CASE
            WHEN s3.confidence >= 0.90 THEN 'High (>=0.90)'
            WHEN s3.confidence >= 0.75 THEN 'Mid-High (0.75-0.89)'
            WHEN s3.confidence >= 0.60 THEN 'Mid (0.60-0.74)'
            ELSE 'Low (<0.60)'
        END AS confidence_bucket
    FROM step3_decision_output s3
    JOIN step3_eval_detail sed ON s3.output_id = sed.output_id
    WHERE sed.run_id = 'eval_20241112_093000'
)
SELECT
    confidence_bucket,
    COUNT(*) AS sample_count,
    ROUND(AVG(confidence), 3) AS avg_confidence,
    SUM(CASE WHEN rule_check_passed THEN 1 ELSE 0 END) AS rule_check_passed_count,
    ROUND(AVG(CASE WHEN rule_check_passed THEN 1.0 ELSE 0.0 END), 3) AS rule_compliance_rate,
    SUM(CASE WHEN escalate_to_human THEN 1 ELSE 0 END) AS escalation_count,
    ROUND(AVG(CASE WHEN escalate_to_human THEN 1.0 ELSE 0.0 END), 3) AS escalation_rate,
    GROUP_CONCAT(DISTINCT action) AS decision_type_distribution
FROM confidence_buckets
GROUP BY confidence_bucket
ORDER BY
    CASE confidence_bucket
        WHEN 'High (>=0.90)' THEN 1
        WHEN 'Mid-High (0.75-0.89)' THEN 2
        WHEN 'Mid (0.60-0.74)' THEN 3
        ELSE 4
    END;
```

**Expected Result Description:**
Returns "High (>=0.90): 280 samples, 0.91 avg confidence, 275 passed, 0.982 rule compliance rate, 8 escalated, 0.029 escalation rate". The engineer finds that high-confidence decisions have a 98% rule compliance rate, but 2% still violate rules — a safer threshold could be set as "auto-escalate when confidence < 0.75".

---

## Query 16: Customer Lifetime Value and Complaint Relationship Analysis

**Business Context:**
The customer success manager needs to balance customer satisfaction against operational cost. The manager wants to know: Are the complaint-handling costs for high-value customers (total spend > $3,000) worth it? What are the main ticket types from these users? If high-value users primarily file inquiry-type tickets (low handling cost) while low-value users primarily file refund disputes (high handling cost), customer-service resource allocation can be adjusted. This query generates the relationship between customer-value tiers and ticket cost, helping the manager optimize ROI.

**Query Category:** Join + Customer Segmentation
**Difficulty:** Advanced
**Business Role:** Customer Success Manager

**SQL Query:**
```sql
WITH user_segments AS (
    SELECT
        user_id,
        user_name,
        tier_code,
        total_spent_amount,
        CASE
            WHEN total_spent_amount >= 5000 THEN 'High Value (>=$5000)'
            WHEN total_spent_amount >= 1500 THEN 'Mid-High Value ($1500-4999)'
            WHEN total_spent_amount >= 500 THEN 'Mid Value ($500-1499)'
            ELSE 'Low Value (<$500)'
        END AS value_segment
    FROM user
)
SELECT
    us.value_segment,
    COUNT(DISTINCT rt.ticket_id) AS ticket_count,
    COUNT(DISTINCT us.user_id) AS user_count,
    ROUND(COUNT(DISTINCT rt.ticket_id) * 1.0 / COUNT(DISTINCT us.user_id), 2) AS tickets_per_user,
    ROUND(AVG(us.total_spent_amount), 2) AS avg_spent_amount,
    GROUP_CONCAT(DISTINCT ic.intent_name_cn) AS main_ticket_types,
    ROUND(SUM(CASE WHEN s3.escalate_to_human THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS escalation_rate_pct
FROM user_segments us
JOIN raw_ticket rt ON us.user_id = rt.user_id
JOIN step1_intent_output s1 ON rt.ticket_id = s1.ticket_id
JOIN intent_category ic ON s1.primary_intent = ic.intent_code
LEFT JOIN step3_decision_output s3 ON rt.ticket_id = s3.ticket_id
GROUP BY us.value_segment
ORDER BY
    CASE us.value_segment
        WHEN 'High Value (>=$5000)' THEN 1
        WHEN 'Mid-High Value ($1500-4999)' THEN 2
        WHEN 'Mid Value ($500-1499)' THEN 3
        ELSE 4
    END;
```

**Expected Result Description:**
Returns something like "High Value (>=$5000): 15 tickets, 8 users, 1.88 tickets/user, $8,250 avg spent, covering multiple ticket types, 6.7% escalation rate". This query computes tickets per user and escalation rate by spend segment, helping the manager assess the complaint-handling cost of each value tier. Note: in this dataset, ticket intent and user value tier are independently generated, so escalation rates across tiers mainly reflect the global ~15% escalation rate; in real business scenarios, this template can be used to verify the hypothesis that "high-value users file more inquiry-type and fewer dispute-type tickets" to optimize customer-service resource allocation.

---

## Query 17: Annotation Disagreement Cases and Arbitration Efficiency Analysis

**Business Context:**
The annotation quality manager needs to monitor the disagreement-resolution efficiency of the annotation team. The manager cares about: How many annotation disagreement cases have been resolved? What is the average arbitrator handling time? Are unresolved cases backed up? If pending cases are excessive (>20), arbitration resources are insufficient and additional staff are needed. This query generates a disagreement case status dashboard, helping the manager intervene in time to ensure the annotation dataset is delivered on schedule.

**Query Category:** Join + Status Tracking
**Difficulty:** Intermediate
**Business Role:** Annotation Manager

**SQL Query:**
```sql
SELECT
    aa.resolution_status AS resolution_status,
    COUNT(*) AS case_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct,
    COUNT(DISTINCT aa.arbitrator_id) AS arbitrator_count,
    COUNT(DISTINCT aa.ticket_id) AS ticket_count,
    ROUND(AVG(JULIANDAY('2024-12-01') - JULIANDAY(ag1.annotation_date)), 1) AS avg_backlog_days,
    GROUP_CONCAT(DISTINCT aa.disagreement_field) AS disagreement_field_types
FROM annotation_agreement aa
JOIN annotation_ground_truth ag1 ON aa.annotation_id_1 = ag1.annotation_id
WHERE aa.is_agreement = 0  -- only look at disagreement cases
GROUP BY aa.resolution_status
ORDER BY
    CASE aa.resolution_status
        WHEN 'pending' THEN 1
        WHEN 'escalated' THEN 2
        WHEN 'resolved' THEN 3
        ELSE 4
    END;
```

**Expected Result Description:**
Returns "pending: 8 cases (32%), 1 arbitrator, 8 tickets, 3.5 days avg backlog, disagreement field primary_intent". The manager finds that pending cases account for 32% with an average backlog of 3.5 days — within acceptable range, but requires continued monitoring.

---

## Query 18: Multi-Channel Ticket Quality Comparison Analysis

**Business Context:**
The product manager needs to evaluate the ticket quality of different submission channels (web form, app, live chat, email, phone transcript) to optimize user experience. The manager wants to know: Which channel has the clearest ticket text (highest AI recognition accuracy)? Which channel has the most negative user sentiment? Do certain channels' guidance copy need optimization? For example, if the "phone transcript" channel's accuracy is particularly low (65%), the speech-to-text quality may be poor and the ASR model needs improvement.

**Query Category:** Aggregation + Cross-channel Analysis
**Difficulty:** Intermediate
**Business Role:** Product Manager

**SQL Query:**
```sql
SELECT
    rt.channel AS submission_channel,
    COUNT(DISTINCT rt.ticket_id) AS ticket_count,
    ROUND(AVG(CASE WHEN sed.is_correct THEN 1.0 ELSE 0.0 END), 3) AS intent_accuracy,
    ROUND(AVG(LENGTH(rt.raw_text)), 0) AS avg_text_length,
    ROUND(AVG(CASE WHEN s1.sentiment = 'angry' THEN 1.0 ELSE 0.0 END), 3) AS angry_sentiment_share,
    ROUND(AVG(CASE WHEN s1.urgency = 'high' THEN 1.0 ELSE 0.0 END), 3) AS high_urgency_share,
    ROUND(AVG(s1.latency_ms), 0) AS avg_processing_latency_ms,
    SUM(CASE WHEN rt.has_attachment THEN 1 ELSE 0 END) AS tickets_with_attachments
FROM raw_ticket rt
JOIN step1_intent_output s1 ON rt.ticket_id = s1.ticket_id
JOIN step1_eval_detail sed ON s1.output_id = sed.output_id
WHERE sed.run_id = 'eval_20241112_093000'
GROUP BY rt.channel
ORDER BY ticket_count DESC;
```

**Expected Result Description:**
Returns something like "web_form: ~250 tickets (in evaluation sample), 0.89 accuracy, 245 avg length, 0.15 angry share, 0.62 high-urgency share, 1850ms latency, ~75 with attachments". The product manager finds that web-form tickets have the highest quality (0.89 accuracy) and the email channel is slightly lower (0.82), so the email submission page's guidance copy can be optimized. Note this query only looks at the ~500-sample evaluation set; in the full ticket pool (5,000), web_form is approximately 2,500.

---

## Query 19: Prompt Change Impact Scope Prediction

**Business Context:**
Before modifying a Prompt, the ML engineer needs to evaluate the impact scope of the change to avoid introducing regression bugs. The engineer wants to know: If the Step1 Prompt is modified to improve dispute_non_receipt accuracy, will it affect recognition of other intents? Which intents may be affected? Which samples should be the focus of testing? This query analyzes the current Prompt's performance across intents, helping the engineer identify weak points and design targeted test cases.

**Query Category:** Aggregation + Classification Report
**Difficulty:** Advanced
**Business Role:** ML Engineer

**SQL Query:**
```sql
WITH intent_performance AS (
    SELECT
        ag.true_primary_intent AS intent_code,
        ic.intent_name_cn,
        COUNT(*) AS total_samples,
        SUM(CASE WHEN sed.is_correct THEN 1 ELSE 0 END) AS correctly_classified,
        ROUND(AVG(CASE WHEN sed.is_correct THEN 1.0 ELSE 0.0 END), 3) AS accuracy,
        ROUND(AVG(sed.judge_reasoning_score), 2) AS avg_reasoning_score,
        GROUP_CONCAT(DISTINCT sed.predicted_intent) AS misclassified_as_list
    FROM step1_eval_detail sed
    JOIN annotation_ground_truth ag ON sed.annotation_id = ag.annotation_id
    JOIN intent_category ic ON ag.true_primary_intent = ic.intent_code
    WHERE sed.run_id = 'eval_20241112_093000'
    GROUP BY ag.true_primary_intent, ic.intent_name_cn
)
SELECT
    intent_name_cn AS intent_name,
    total_samples,
    correctly_classified,
    accuracy,
    avg_reasoning_score,
    misclassified_as_list,
    CASE
        WHEN accuracy >= 0.90 THEN '✓ Excellent'
        WHEN accuracy >= 0.75 THEN '→ Good'
        ELSE '⚠ Needs Improvement'
    END AS quality_rating,
    CASE
        WHEN accuracy < 0.75 THEN 'High Risk: changes may further decrease accuracy'
        WHEN accuracy BETWEEN 0.75 AND 0.85 THEN 'Medium Risk: regression testing required'
        ELSE 'Low Risk: safe to modify'
    END AS change_risk_assessment
FROM intent_performance
ORDER BY accuracy, total_samples DESC;
```

**Expected Result Description:**
Returns "dispute_non_receipt: 125 samples, 111 correct, 0.888 accuracy, 3.9 reasoning score, misclassified as refund_request, → Good, Medium Risk". The engineer can see that dispute_non_receipt has already reached 0.888 but still has room for improvement; when modifying the Prompt, the refund_request intent (easily confused) should be the focus of regression testing.

---

## Query 20: Comprehensive Dashboard Key Metrics Summary

**Business Context:**
At the Monday morning standup each week, the VP of Engineering needs to quickly understand the overall health of the AI system. The VP cares about 5 core questions: 1) How many tickets were processed last week? 2) Does intent recognition accuracy meet the target? 3) Is the rule violation rate under control? 4) Is the human-escalation rate reasonable? 5) Is system performance stable? This query produces an Executive Summary containing the latest values and week-over-week changes for all key metrics, helping the VP grasp the big picture in 5 minutes and make resource allocation decisions.

**Query Category:** Multi-table Aggregation + Executive Summary
**Difficulty:** Advanced
**Business Role:** Executive (VP/CTO)

**SQL Query:**
```sql
SELECT
    'Business Volume' AS metric_category,
    'Total Tickets Processed (This Week)' AS metric_name,
    CAST(COUNT(DISTINCT rt.ticket_id) AS TEXT) AS metric_value,
    '' AS target_value,
    '' AS status
FROM raw_ticket rt
WHERE DATE(rt.submitted_at) >= DATE('2024-12-01', '-7 days')

UNION ALL

SELECT
    'Business Volume',
    'VIP Ticket Share',
    ROUND(AVG(CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 1.0 ELSE 0.0 END) * 100, 1) || '%',
    '15-25%',
    CASE
        WHEN AVG(CASE WHEN u.tier_code IN ('vip_gold', 'vip_platinum') THEN 1.0 ELSE 0.0 END) BETWEEN 0.15 AND 0.25 THEN '✓'
        ELSE '⚠'
    END
FROM raw_ticket rt
JOIN user u ON rt.user_id = u.user_id
WHERE DATE(rt.submitted_at) >= DATE('2024-12-01', '-7 days')

UNION ALL

-- Intermediate branches of a compound query cannot directly use ORDER BY/LIMIT (SQLite restriction),
-- so use a subquery to pick the "most recent completed run" and then pull the metric
SELECT
    'Quality Metric',
    'Step1 Intent Recognition Accuracy',
    ROUND(er.step1_accuracy * 100, 1) || '%',
    '>85%',
    CASE WHEN er.step1_accuracy >= 0.85 THEN '✓' ELSE '⚠' END
FROM (
    SELECT * FROM evaluation_run
    WHERE run_status = 'completed'
    ORDER BY started_at DESC LIMIT 1
) er

UNION ALL

SELECT
    'Quality Metric',
    'Step3 Rule Violation Rate',
    ROUND(er.step3_rule_violation_rate * 100, 1) || '%',
    '<5%',
    CASE WHEN er.step3_rule_violation_rate < 0.05 THEN '✓' ELSE '⚠' END
FROM (
    SELECT * FROM evaluation_run
    WHERE run_status = 'completed'
    ORDER BY started_at DESC LIMIT 1
) er

UNION ALL

SELECT
    'Efficiency Metric',
    'AI Auto-Handling Rate (Not Escalated to Human)',
    ROUND((1 - AVG(CASE WHEN s3.escalate_to_human THEN 1.0 ELSE 0.0 END)) * 100, 1) || '%',
    '>75%',
    CASE
        WHEN AVG(CASE WHEN s3.escalate_to_human THEN 1.0 ELSE 0.0 END) <= 0.25 THEN '✓'
        ELSE '⚠'
    END
FROM step3_decision_output s3

UNION ALL

SELECT
    'Performance Metric',
    'Step1 Average Latency',
    ROUND(AVG(s1.latency_ms), 0) || 'ms',
    '<2500ms',
    CASE WHEN AVG(s1.latency_ms) < 2500 THEN '✓' ELSE '⚠' END
FROM step1_intent_output s1

UNION ALL

SELECT
    'Cost Metric',
    'Cost Per Ticket (Token Cost)',
    '$' || ROUND(AVG(s1.output_tokens) / 1000.0 * 0.015 + 0.003, 4),
    '<$0.01',
    CASE WHEN AVG(s1.output_tokens) / 1000.0 * 0.015 + 0.003 < 0.01 THEN '✓' ELSE '⚠' END
FROM step1_intent_output s1;
```

**Expected Result Description:**
Returns a Dashboard view (based on this dataset's ~5,000 ticket scale):
```
Business Volume    | Total Tickets Processed (This Week) | ~1,100  | -       | -
Business Volume    | VIP Ticket Share                    | 19.2%   | 15-25%  | ✓
Quality Metric     | Step1 Accuracy (v5)                 | 90.5%   | >85%    | ✓
Quality Metric     | Step3 Violation Rate (v3)           | 3.0%    | <5%     | ✓
Efficiency Metric  | AI Auto-Handling Rate               | 85.0%   | >75%    | ✓
Performance Metric | Step1 Average Latency               | 1847ms  | <2500ms | ✓
Cost Metric        | Cost Per Ticket                     | $0.0057 | <$0.01  | ✓
```
The VP sees all metrics meet targets (✓), the system is running healthily, and continued investment in optimization is justified. Note: this week's ~1,100 tickets is estimated as ~5,000 tickets × 7/30 days; the actual value depends on the submission time distribution.

---

## Query Usage Guide

### 1. Index by Business Role

| Role | Related Query Numbers |
|------|----------------------|
| Operations Manager | 1, 14 |
| ML Engineer | 2, 3, 10, 15, 19 |
| Quality Manager | 4, 13 |
| Annotation Manager | 5, 17 |
| Risk Analyst | 6 |
| Technical Operations | 7 |
| Customer Experience Manager | 8 |
| Operations Analyst | 9 |
| ML Researcher | 10 |
| Product Operations | 11 |
| Tech Lead | 12 |
| Quality Analyst | 13 |
| Customer Success Manager | 16 |
| Product Manager | 18 |
| Executive (VP/CTO) | 20 |

### 2. Index by Difficulty Level

| Difficulty | Query Numbers |
|------------|---------------|
| Basic | 1, 5, 8 |
| Intermediate | 2, 3, 4, 6, 7, 9, 11, 12, 14, 17, 18 |
| Advanced | 10, 13, 15, 16, 19, 20 |

### 3. Index by Query Category

| Category | Query Numbers |
|----------|---------------|
| Aggregation | 1, 4, 5, 7, 8, 10, 18 |
| Join | 1, 2, 4, 6, 11, 13, 16, 17 |
| Subquery | 3 |
| Window Function | 8, 11, 17 |
| Date/Time Analysis | 9, 14 |
| Statistical Analysis | 10, 15 |
| Cross Tabulation | 8, 11 |
| CTE (Common Table Expression) | 13, 16, 19 |
| Multi-table Aggregation | 20 |

---

## Educational Value

These 20 SQL queries cover the following teaching points:

1. **Business analysis mindset:** Each query starts from a business question rather than showing off techniques
2. **JOIN techniques:** Multi-table joins, LEFT JOIN for handling NULL, self-referencing JOIN
3. **Aggregate functions:** COUNT/AVG/SUM combined with CASE WHEN for conditional aggregation
4. **Window functions:** OVER PARTITION BY for group share and ranking
5. **Date calculations:** JULIANDAY difference for day counts, STRFTIME formatting
6. **CTE usage:** WITH clause to improve readability and reuse intermediate results
7. **UNION composition:** Combining multi-dimensional statistical results
8. **String functions:** GROUP_CONCAT to concatenate lists, LENGTH for length
9. **Conditional logic:** Complex CASE WHEN branches, nested conditions
10. **Performance optimization:** Reasonable use of indexed fields (PK/FK), avoiding full table scans

---

**Generation Tool:** Fake Data Generator Agent
**Query Version:** v1.1
**Generation Date:** 2024-12-01
