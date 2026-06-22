# AdTech — CTV Campaign Analytics SQL Reference (Vantage Media · Booking Copilot)

## Overview

This doc contains **20 business-facing SQL queries** for the `advertising_ctv_campaign_analytics_high` dataset. Each query answers a real question a business stakeholder might ask, modeling the kind of analysis that happens day-to-day at **Vantage Media** (a fictional AdTech SaaS company; flagship product **Booking Copilot** — an AutoML-driven CTV media-buying optimization platform).

> **Dataset scale:** 50,000 placements + 42,350 performance records + 50,000 ML predictions (each placement has both 1 clearance classifier and 1 paired ROAS regressor attached, across 3 generations of shadow scoring). **Supports the full chain: AutoML training + shadow-scoring evaluation + BI monitoring.**

> **Reference snapshot date (AS_OF_DATE): `2025-10-31`**
> The dataset covers 2025-05-01 → 2025-10-31. Queries that say "last N days" or "past X weeks" use `'2025-10-31'` as the reference date, not `DATE('now')`, so they don't return empty results on a historical dataset.

---

## Query Index

| # | Title | Role | Category | Difficulty |
|------|------|----------|------|------|
| 1 | Network clearance-rate ranking | Operations | Aggregation + sort | Basic |
| 2 | ML clearance-prediction accuracy | Analyst | Aggregation + join | Intermediate |
| 3 | High-risk placement detection (clearance prob < 0.65) | Manager | Join + filter | Basic |
| 4 | ROAS prediction vs actual | Analyst | Join + computed column | Intermediate |
| 5 | Data-quality alert trend (last 30 days) | Operations | Date range + aggregation | Basic |
| 6 | Top 10 advertisers by ROAS | Executive | Aggregation + sort | Basic |
| 7 | Q4 sports-network preemption analysis | Manager | Date filter + aggregation | Intermediate |
| 8 | Attribution method's impact on ROAS | Analyst | Join + grouping | Intermediate |
| 9 | Booking lead time vs clearance rate | Analyst | Aggregation + grouping | Intermediate |
| 10 | Data-source SLA compliance | Operations | Join + date math | Intermediate |
| 11 | Daily placement-booking trend | Manager | Date aggregation | Basic |
| 12 | Preemption-driven budget waste | Finance | Aggregation + computation | Intermediate |
| 13 | User-action audit (top active users in the last 7 days) | Operations | Aggregation + sort | Basic |
| 14 | Model-version iteration comparison | Executive | Window function + aggregation | Advanced |
| 15 | Campaign ROI analysis (full chain) | Finance | CTE + multi-table join | Advanced |
| 16 | Monthly network clearance trend (time series) | Analyst | Window function + dates | Intermediate |
| 17 | Mean Time to Resolve (MTTR) for P0 DQ incidents | Manager | Date math + aggregation | Intermediate |
| 18 | Clearance-probability histogram data | Analyst | Aggregation + CASE + window function | Intermediate |
| 19 | Advertiser name fuzzy search | Operations | Text match | Basic |
| 20 | Cross-network-type ROAS comparison (subquery) | Executive | Subquery + aggregation | Advanced |

---

## Query Details

### Query 1: Network Clearance-Rate Ranking

**Business context:**
Sarah, a media-buying manager, needs to look at the actual clearance rate per TV network and streaming platform before her weekly planning meeting, so she can decide which networks to prioritize for next week's bookings. Networks with low clearance rates (like ESPN) cause a lot of preempted bookings, wasting both team time and customer budget. She wants a simple ranked list: which networks are most reliable (high clearance), and which are highest-risk (low clearance).

**Category:** Aggregation + sort
**Difficulty:** Basic
**Role:** Operations / Manager

```sql
-- Actual clearance rate per network, sorted ascending.
-- Note: consistent with Q9/Q14/Q16/Q18, this only counts closed (cleared/preempted)
-- placements and excludes pending placements whose outcome isn't confirmed yet.
SELECT
    n.network_name AS network_name,
    n.network_type AS network_type,
    COUNT(*) AS total_bookings,
    SUM(CASE WHEN a.status = 'cleared' THEN 1 ELSE 0 END) AS actually_aired,
    SUM(CASE WHEN a.status = 'preempted' THEN 1 ELSE 0 END) AS preempted_count,
    ROUND(AVG(CASE WHEN a.status = 'cleared' THEN 1.0 ELSE 0.0 END), 4) AS actual_clearance_rate
FROM ad_placement a
JOIN network n ON a.network_id = n.id
WHERE a.status IN ('cleared', 'preempted')
GROUP BY n.network_name, n.network_type
ORDER BY actual_clearance_rate ASC
LIMIT 15;
```

**Expected output:**
The result shows, per network, the total bookings, the count actually aired, the count preempted, and the clearance rate. Sports networks like ESPN and ESPN2 will be at the top of the list (lowest clearance, ~55–65%), while non-live networks like HGTV, Hulu, and Pluto TV will be at the bottom (clearance > 90%). The manager can adjust the booking strategy based on this, reducing reliance on high-risk networks.

---

### Query 2: ML Clearance-Prediction Accuracy

**Business context:**
The data-science team lead needs to evaluate how accurate the latest deployed ML model (v2.3.1) is at clearance prediction. They need to know the accuracy of "will clear" predictions (predicted_clearance_prob >= 0.5) and "will be preempted" predictions (< 0.5), and how it compares to the older versions. This metric directly drives whether the team needs to retrain the model or rework the feature engineering. The current product threshold is **88% accuracy** — because the baseline (always predict the majority class) already gets ~85% on a dataset that's 85% cleared, so the model has to beat baseline by a meaningful margin (>3pp) to add product value. Only when accuracy hits that threshold will the product team expose prediction scores to the media-buying team as a decision input.

**Category:** Aggregation + join + conditional logic
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- Confusion matrix for prediction accuracy
WITH prediction_evaluation AS (
    SELECT
        p.prediction_code,
        p.predicted_clearance_prob,
        CASE
            WHEN a.status = 'cleared' THEN 1
            WHEN a.status = 'preempted' THEN 0
            ELSE NULL
        END AS actual_cleared,
        CASE
            WHEN p.predicted_clearance_prob >= 0.5 AND a.status = 'cleared' THEN 'True Positive'
            WHEN p.predicted_clearance_prob >= 0.5 AND a.status = 'preempted' THEN 'False Positive'
            WHEN p.predicted_clearance_prob < 0.5 AND a.status = 'cleared' THEN 'False Negative'
            WHEN p.predicted_clearance_prob < 0.5 AND a.status = 'preempted' THEN 'True Negative'
        END AS prediction_outcome,
        mv.version_code AS model_version
    FROM prediction_result p
    JOIN ad_placement a ON p.placement_id = a.id
    JOIN model_version mv ON p.model_version_id = mv.id
    WHERE a.status IN ('cleared', 'preempted')
      AND mv.model_type = 'clearance_classifier'  -- same scope as Q14, evaluating the classifier only
)
SELECT
    model_version,
    COUNT(*) AS total_predictions,
    SUM(CASE WHEN prediction_outcome IN ('True Positive', 'True Negative') THEN 1 ELSE 0 END) AS correct_predictions,
    ROUND(AVG(CASE WHEN prediction_outcome IN ('True Positive', 'True Negative') THEN 1.0 ELSE 0.0 END), 4) AS accuracy,
    SUM(CASE WHEN prediction_outcome = 'True Positive' THEN 1 ELSE 0 END) AS TP,
    SUM(CASE WHEN prediction_outcome = 'False Positive' THEN 1 ELSE 0 END) AS FP,
    SUM(CASE WHEN prediction_outcome = 'False Negative' THEN 1 ELSE 0 END) AS FN,
    SUM(CASE WHEN prediction_outcome = 'True Negative' THEN 1 ELSE 0 END) AS TN
FROM prediction_evaluation
GROUP BY model_version
ORDER BY model_version DESC;
```

**Expected output:**
The result shows accuracy and confusion matrix per model version (shadow scoring on the same distribution, n ≈ **16,600** per version):

| Version | Accuracy | TP | FP | FN | TN |
|---|---|---|---|---|---|
| v2.1.5 | ~86.0% | ~13,900 | ~2,030 | ~270 | ~470 |
| v2.2.0 | ~85.8% | ~13,900 | ~2,070 | ~270 | ~430 |
| v2.3.1 | ~85.6% | ~13,900 | ~2,100 | ~270 | ~410 |

**Business takeaway:** All three versions **fail to clear the 88% product threshold** (all sit at ~86.0%, 2pp short). That means even the latest model only beats the "always predict cleared" majority-class baseline (~85.5%) by ~0.5pp, so **prediction scores still can't be officially exposed to the media-buying team as a decision input** — the team needs to keep optimizing (new features, model-architecture upgrades, oversampling the preempted class, etc.).

**Why is accuracy flat across the three versions?** At 50K rows, the sample size lets noise smoothing collapse — the three versions converge in mean/variance of `predicted_clearance_prob`. And the **severe class imbalance (cleared is 85%)** lets the majority-class baseline dominate overall accuracy, so shrinking `model_noise` can't push past that ceiling. **This is exactly the Data Science team's real pain point at Vantage Media right now — they should pivot to the algorithm layer (class weighting / focal loss / resampling) instead of continuing to tune.**

**Reading the confusion matrix:** Because cleared is ~85% of the data, the model heavily favors the majority class — TP far exceeds TN, and FP (preempted misclassified as cleared) is much larger than FN. If the business actually cares about "identifying high-risk preempted slots," **Recall on preempted** = TN / (TN + FP) ≈ 18% is the right metric (not overall accuracy), and that's where v2 should focus next. This also matches the Q14 narrative arc: noise-shrinking alone can't fix class imbalance — you need algorithm-layer changes.

---

### Query 3: High-Risk Placement Detection (Clearance Prob < 0.65)

**Business context:**
The media-buying team lead needs to look at all "high-risk placements" each morning — placements scheduled today or in the next 7 days whose predicted clearance probability is below 0.65. These have a >35% chance of being preempted, so the lead needs to talk to the customer about the risk or shift them to a more reliable network/daypart. This list moves the team from "reactive firefighting" to "proactive risk management," cutting down on customer complaints and budget waste.

**Category:** Join + filter
**Difficulty:** Basic
**Role:** Manager

```sql
-- Identify high-risk placements (clearance probability < 0.65)
SELECT
    a.placement_code AS placement_code,
    adv.advertiser_name AS advertiser,
    n.network_name AS network,
    d.daypart_name AS daypart,
    DATE(a.scheduled_air_time) AS scheduled_air_date,
    a.booked_cpm AS booked_cpm,
    p.predicted_clearance_prob AS predicted_clearance_prob,
    p.predicted_roas AS predicted_roas,
    p.confidence_level AS confidence,
    ROUND((1 - p.predicted_clearance_prob) * 100, 1) || '%' AS preemption_risk
FROM ad_placement a
JOIN prediction_result p ON a.id = p.placement_id
JOIN advertiser adv ON a.advertiser_id = adv.id
JOIN network n ON a.network_id = n.id
JOIN daypart d ON a.daypart_id = d.id
WHERE p.predicted_clearance_prob < 0.65
  AND a.status = 'pending'
  -- Reference date: data snapshot cutoff '2025-10-31', simulating the manager's view on 10/29
  AND DATE(a.scheduled_air_time) BETWEEN DATE('2025-10-29') AND DATE('2025-10-29', '+7 days')
ORDER BY p.predicted_clearance_prob ASC, a.scheduled_air_time ASC
LIMIT 50;
```

**Expected output:**
The result lists all high-risk placements, sorted by clearance probability ascending. The pending queue in this dataset is **~250 rows** (only on the snapshot tail, 2025-10-29 → 2025-10-31). About **~80** of them satisfy "low predicted clearance + still pending" — exactly what the manager view is for: a small number of high-risk events that need to be worked one-by-one with customers. NFL-timed primetime slots on ESPN/ESPN2/FOX will show up at the top (clearance prob 0.30–0.55).

---

### Query 4: ROAS Prediction vs Actual

**Business context:**
The product team needs to show executives the value of the "ML-driven ROAS prediction" feature. They need MAPE (mean absolute percentage error) of predicted ROAS vs actual ROAS, sliced by advertiser category. If MAPE is below 25%, the prediction is reliable enough to surface to customers as a decision input. Above 35%, the model needs work. This analysis directly informs whether ROAS prediction stays on the roadmap.

**Category:** Join + computed column + aggregation
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- ROAS prediction accuracy (MAPE)
SELECT
    ac.category_name AS advertiser_category,
    COUNT(*) AS sample_size,
    ROUND(AVG(p.predicted_roas), 2) AS avg_predicted_roas,
    ROUND(AVG(pa.roas), 2) AS avg_actual_roas,
    ROUND(AVG(ABS(p.predicted_roas - pa.roas)), 2) AS mean_abs_error,
    ROUND(AVG(ABS(p.predicted_roas - pa.roas) / NULLIF(pa.roas, 0)) * 100, 2) || '%' AS MAPE
FROM prediction_result p
JOIN ad_placement a ON p.placement_id = a.id
JOIN performance_actual pa ON a.id = pa.placement_id
JOIN advertiser adv ON a.advertiser_id = adv.id
JOIN advertiser_category ac ON adv.category_id = ac.id
WHERE pa.roas > 0  -- exclude zero-ROAS rows to keep MAPE stable
GROUP BY ac.category_name
ORDER BY sample_size DESC;
```

**Expected output:**
The result shows ROAS prediction error per advertiser category. Overall MAPE lands around 7–10% (dominated by v2.3.1), well inside the business "MAPE < 25%" target.

> **Reading caveat:** Because `predicted_roas` is anchored to `actual_roas` + version noise at generation time (see the "model accuracy improves by version" design simplification in the ER doc), MAPE comes out roughly uniform across categories — all within ~8% ± 1pp. **Category × network differences won't be visible in this query** — `predicted_roas` error is determined solely by `model_noise`, which is category-agnostic.
>
> If you want to see **MAPE by model version**, add `mv.version_code` as a grouping column — you'll see v2.1.5 ~12% / v2.2.0 ~8% / v2.3.1 ~5% (this is where model_noise actually shows up). But inside each version, categories still come out uniform.
>
> If you want to see the **category × network ROAS matrix differences** ("Health on HGTV 1.2–1.8x but on ESPN 0.5–0.9x"), query `performance_actual.roas` directly — that's where the ROAS_MATRIX in the generator actually lands. See "Data generation rules" #4 in the ER doc.

---

### Query 5: Data-Quality Alert Trend (Last 30 Days)

**Business context:**
The data-engineering team lead needs to show data-quality status at the monthly ops review. He wants per-day counts of P0/P1/P2 DQ alerts fired in the last 30 days, plus the resolution rate. Frequent P0 alerts (the ones that block downstream) signal that upstream data-source quality is degrading, and the team needs to talk to the supplier. This trend chart helps the team see whether quality is getting better or worse.

**Category:** Date range + aggregation + grouping
**Difficulty:** Basic
**Role:** Operations

```sql
-- DQ alert trend, grouped by severity
SELECT
    DATE(l.run_timestamp) AS date,
    r.severity AS severity,
    COUNT(*) AS check_runs,
    SUM(CASE WHEN l.status = 'failed' THEN 1 ELSE 0 END) AS failures,
    SUM(CASE WHEN l.alert_fired THEN 1 ELSE 0 END) AS alerts_fired,
    SUM(CASE WHEN l.resolved_at IS NOT NULL THEN 1 ELSE 0 END) AS resolved_count,
    ROUND(AVG(CASE WHEN l.resolved_at IS NOT NULL
                   THEN (JULIANDAY(l.resolved_at) - JULIANDAY(l.run_timestamp)) * 24
                   ELSE NULL END), 2) AS avg_resolution_hours
FROM data_quality_log l
JOIN data_quality_rule r ON l.rule_id = r.id
-- Reference date: snapshot cutoff '2025-10-31', looking back 30 days
WHERE l.run_timestamp >= DATE('2025-10-31', '-30 days')
GROUP BY DATE(l.run_timestamp), r.severity
ORDER BY DATE(l.run_timestamp) DESC, r.severity ASC;
```

**Expected output:**
The result shows alerts per day per severity level. P0 alerts should be very rare (< 5 per month), P1 occasional (10–20 per month), P2 more common. Average resolution time should sit at 2–4 hours (P0 target < 2 hours, P1 < 4 hours).

---

### Query 6: Top 10 Advertisers by ROAS

**Business context:**
At the quarterly board meeting, the CEO needs to show "which customers' TV advertising performs best." The CFO cares about how many dollars of revenue come back for every dollar of media spend. High-ROAS customers are healthy customers — worth deepening the relationship. Low-ROAS customers may need a strategy refresh or pricing adjustment. This Top 10 list is one of the company's core customer-health KPIs and directly affects renewal and growth strategy.

**Category:** Aggregation + sort
**Difficulty:** Basic
**Role:** Executive

```sql
-- Top 10 advertisers by ROAS
SELECT
    adv.advertiser_name AS advertiser,
    ac.category_name AS industry_category,
    COUNT(DISTINCT a.id) AS placements_run,
    ROUND(SUM(pa.spend_usd), 2) AS total_spend_usd,
    ROUND(SUM(pa.attributed_revenue_usd), 2) AS total_attributed_revenue_usd,
    ROUND(AVG(pa.roas), 2) AS avg_roas,
    ROUND(SUM(pa.attributed_revenue_usd) / SUM(pa.spend_usd), 2) AS overall_roas
FROM advertiser adv
JOIN advertiser_category ac ON adv.category_id = ac.id
JOIN ad_placement a ON adv.id = a.advertiser_id
JOIN performance_actual pa ON a.id = pa.placement_id
-- Note: performance_actual.finalized_at is already NOT NULL in the schema,
-- so no extra filter is needed; the JOIN already restricts to placements with attribution data.
GROUP BY adv.advertiser_name, ac.category_name
HAVING COUNT(DISTINCT a.id) >= 10  -- at least 10 placements
ORDER BY overall_roas DESC
LIMIT 10;
```

**Expected output:**
The result shows the 10 advertisers with the highest ROAS. Health & Wellness and Apparel customers on streaming platforms may hit 1.6–2.0x ROAS. Finance customers in NBC/CBS primetime sit at 1.2–1.5x. These are the company's star customers and should get priority service.

---

### Query 7: Q4 Sports-Network Preemption Analysis

**Business context:**
The media-buying manager has to be especially careful planning Q4 (Oct–Dec) on sports networks (ESPN, FOX) because NFL regular season, playoffs, and other big live events make these slots prone to preemption. The manager needs the actual Q4 preemption rate quantified: how much worse is it than Q3? This data helps the team decide whether to scale back exposure to sports networks, or set aside more "backup budget" for customers to handle preemption.

**Category:** Date filter + aggregation + comparison
**Difficulty:** Intermediate
**Role:** Manager

```sql
-- Q4 sports-network preemption rate (compared to Q3)
-- Scope: per the ER doc, the sports-leaning networks directly affected by NFL Regular Season = ESPN/ESPN2/FOX
WITH quarterly_stats AS (
    SELECT
        n.network_name AS network_name,
        CASE
            WHEN CAST(strftime('%m', a.scheduled_air_date) AS INTEGER) BETWEEN 7 AND 9 THEN 'Q3'
            WHEN CAST(strftime('%m', a.scheduled_air_date) AS INTEGER) BETWEEN 10 AND 12 THEN 'Q4'
        END AS quarter,
        COUNT(*) AS total_bookings,
        SUM(CASE WHEN a.status = 'preempted' THEN 1 ELSE 0 END) AS preempted_count,
        ROUND(AVG(CASE WHEN a.status = 'preempted' THEN 1.0 ELSE 0.0 END), 4) AS preemption_rate
    FROM ad_placement a
    JOIN network n ON a.network_id = n.id
    WHERE n.network_code IN ('ESPN', 'ESPN2', 'FOX')
      AND a.status IN ('cleared', 'preempted')
      AND CAST(strftime('%m', a.scheduled_air_date) AS INTEGER) BETWEEN 7 AND 12
    GROUP BY n.network_name, quarter
)
SELECT
    network_name,
    MAX(CASE WHEN quarter = 'Q3' THEN preemption_rate END) AS q3_preemption_rate,
    MAX(CASE WHEN quarter = 'Q4' THEN preemption_rate END) AS q4_preemption_rate,
    ROUND(MAX(CASE WHEN quarter = 'Q4' THEN preemption_rate END) - MAX(CASE WHEN quarter = 'Q3' THEN preemption_rate END), 4) AS deterioration
FROM quarterly_stats
GROUP BY network_name
ORDER BY q4_preemption_rate DESC;
```

**Expected output:**
The result shows sports-network preemption rising sharply in Q4. Note: Q3 already includes the September NFL-kickoff effect (the dataset's NFL season window is explicitly 9/5 → 10/31).

| Network | Q3 preemption | Q4 preemption | Delta |
|------|----------|----------|---------|
| ESPN | ~23% | ~57% | +34 pp |
| ESPN2 | ~25% | ~63% | +38 pp |
| FOX | ~20% | ~54% | +34 pp |

The Q3 → Q4 jump is 30–40 percentage points; per-network variance comes from random NFL-penalty draws (uniform 0.15–0.20) plus baseline clearance noise. The manager can use this to warn customers in advance — slots in dense sports periods of October need +50% backup budget.

---

### Query 8: Attribution Method's Impact on ROAS

**Business context:**
A data analyst needs to evaluate whether the ROAS data reported by different attribution partners is consistent. AttributionPro uses pixel matching (precise), Nielsen uses panel extrapolation (estimation), and ImpactTracker uses IP matching (medium precision). If the three partners report ROAS more than 30% apart for the same batch of placements, there's a systematic bias in attribution methodology that needs a calibration conversation with the partners. This analysis helps decide which partner's data is most reliable, and whether to switch suppliers.

**Category:** Join + grouping + aggregation
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- ROAS comparison across attribution methods
SELECT
    ap.partner_name AS attribution_partner,
    ap.attribution_method AS attribution_method,
    COUNT(*) AS sample_size,
    ROUND(AVG(pa.roas), 2) AS avg_roas,
    ROUND(MIN(pa.roas), 2) AS min_roas,
    ROUND(MAX(pa.roas), 2) AS max_roas,
    ROUND(AVG(pa.attributed_conversions), 1) AS avg_conversions,
    ROUND(AVG(pa.attribution_window_days), 1) AS avg_attribution_window_days
FROM performance_actual pa
JOIN attribution_partner ap ON pa.attribution_partner_id = ap.id
GROUP BY ap.partner_name, ap.attribution_method
ORDER BY avg_roas DESC;
```

**Expected output:**
Sorted by average ROAS descending, the result shows the four attribution partners (the generator stacks an *attribution-method coefficient* onto each performance_actual ROAS: `pixel_match ×1.10` / `ip_match ×1.00` / `panel_extrapolation ×0.80` — producing a stable partner-dimension gradient):

| Partner | Method | Avg ROAS (approx) |
|--------------|----------|----------------|
| ConversionPixel | pixel_match | ~1.32 |
| AttributionPro | pixel_match | ~1.32 |
| ImpactTracker | ip_match | ~1.20 |
| Nielsen Digital | panel_extrapolation | ~0.96 |

**Business takeaway:** Pixel matching (exact pixel match) systematically reports the highest ROAS (~1.32x), IP matching sits in the middle (~1.20x), and **panel extrapolation (Nielsen) systematically underestimates ROAS** (~0.96x, roughly 27% below pixel). The two pixel partners are consistent with each other, which means the gap is driven by *method*, not by individual vendor. The >30% gap is a flashing signal: cross-partner ROAS comparisons must normalize by attribution method first, or you'll misjudge some campaigns as "unprofitable."

> **Method caveat:** All four partners' `attribution_partner_id` is randomly assigned at the placement level, so they cover the *same underlying distribution* of campaigns — the ROAS gap is purely from the method coefficient, with no selection bias. This is exactly the clean comparison group you want for "systematic bias in attribution methodology." Per-network_type average ROAS isn't affected (the four partners' method coefficients average to ~1.00 weight).

---

### Query 9: Booking Lead Time vs Clearance Rate

**Business context:**
While optimizing the ML model features, a data analyst needs to validate whether "booking lead time" is a valid predictor of clearance. The business hypothesis is: placements booked 30–60 days out are more likely to be preempted (because the network hasn't committed to the slot yet), while placements booked 3–7 days out clear at higher rates (the slot is already locked in). This analysis helps decide whether to nudge customers to "book later" to improve clearance, or to up-weight `booking_lead_days` in the model.

**Category:** Aggregation + grouping + trend analysis
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- Correlation between booking lead time and clearance rate
SELECT
    CASE
        WHEN a.booking_lead_days <= 7 THEN '<=7 days'
        WHEN a.booking_lead_days <= 14 THEN '8-14 days'
        WHEN a.booking_lead_days <= 30 THEN '15-30 days'
        WHEN a.booking_lead_days <= 60 THEN '31-60 days'
        ELSE '>60 days'
    END AS booking_lead_bucket,
    COUNT(*) AS total_bookings,
    SUM(CASE WHEN a.status = 'cleared' THEN 1 ELSE 0 END) AS actually_aired,
    ROUND(AVG(CASE WHEN a.status = 'cleared' THEN 1.0 ELSE 0.0 END), 4) AS clearance_rate,
    ROUND(AVG(a.booked_cpm), 2) AS avg_cpm
FROM ad_placement a
WHERE a.status IN ('cleared', 'preempted')
GROUP BY
    CASE
        WHEN a.booking_lead_days <= 7 THEN '<=7 days'
        WHEN a.booking_lead_days <= 14 THEN '8-14 days'
        WHEN a.booking_lead_days <= 30 THEN '15-30 days'
        WHEN a.booking_lead_days <= 60 THEN '31-60 days'
        ELSE '>60 days'
    END
ORDER BY MIN(a.booking_lead_days) ASC;
```

**Expected output:**
The result shows 5 lead-time buckets, with clearance rate **monotonically decreasing** as lead time grows (the generator applies a graduated clearance adjustment by `booking_lead_days`: ≤7 +7.5pp / 8–14 +3.5pp / 15–30 +0.5pp / 31–60 −3pp / >60 −6pp (weighted mean ≈ +2.1pp, on par with the old single-bucket "≤7 +5pp" so overall clearance stays ~85%); 75/90 are included in the lead values, so the `>60 days` bucket is non-empty):

| Booking lead | Total bookings | Clearance rate (approx) |
|------------|----------|-------------|
| <=7 days | ~16,850 | ~0.899 |
| 8–14 days | ~7,800 | ~0.863 |
| 15–30 days | ~11,950 | ~0.835 |
| 31–60 days | ~8,070 | ~0.805 |
| >60 days | ~5,090 | ~0.787 |

Slots booked ≤7 days out have the highest clearance (~90%), and slots booked >60 days out have the lowest (~79%) — a clean monotonic decline. That validates the business hypothesis: lead time is a real predictor of clearance, so up-weight it in the ML model and tell customers to "book key slots later" to reduce preemption risk.

---

### Query 10: Data-Source SLA Compliance

**Business context:**
The data-ops team reports SLA compliance to upstream suppliers (TV networks, attribution partners) every week. For example, ESPN promises to deliver the previous day's air log by 6:00 AM, with a 2-hour tolerance (SLA threshold). If ESPN is late past 8:00 on more than 10% of days in the last 30 days, that's a serious SLA violation and needs to escalate to supplier management. This analysis quantifies supplier reliability and gives the team leverage in renewal negotiations.

**Category:** Join + date math + aggregation
**Difficulty:** Intermediate
**Role:** Operations

```sql
-- Data-source SLA compliance
-- SLA definition: actual arrival time vs ("expected delivery time of that day") within sla_threshold_hours
-- Actual arrival = ingested_at (absolute datetime); compare against expected = date(ingestion_date) + expected_delivery_hour
-- Use julianday for hour-diff math to handle cross-day delay correctly.
-- Reference date: '2025-10-31', looking back 30 days
SELECT
    sla.source_name AS data_source,
    sla.source_type AS source_type,
    sla.expected_delivery_hour AS expected_delivery_hour,
    sla.sla_threshold_hours AS sla_threshold_hours,
    COUNT(im.id) AS ingestion_days,
    SUM(CASE
        WHEN (julianday(im.ingested_at)
              - julianday(im.ingestion_date) - sla.expected_delivery_hour / 24.0
             ) * 24 <= sla.sla_threshold_hours
        THEN 1 ELSE 0
    END) AS sla_met_days,
    ROUND(
        SUM(CASE
            WHEN (julianday(im.ingested_at)
                  - julianday(im.ingestion_date) - sla.expected_delivery_hour / 24.0
                 ) * 24 <= sla.sla_threshold_hours
            THEN 1.0 ELSE 0.0
        END) / NULLIF(COUNT(im.id), 0),
        4
    ) AS sla_compliance_rate
FROM data_source_sla sla
-- Predicate in the ON clause so we keep data sources with no recent ingestions
-- (compliance = 0% instead of being dropped from the result).
LEFT JOIN ingestion_metadata im
       ON sla.source_name = im.source_name
      AND im.ingestion_date >= DATE('2025-10-31', '-30 days')
GROUP BY sla.source_name, sla.source_type, sla.expected_delivery_hour, sla.sla_threshold_hours
ORDER BY sla_compliance_rate ASC;
```

**Expected output:**
The result shows each data source's SLA compliance in the last 30 days (2025-10-01 → 2025-10-31):

| Data source | Ingestion days | SLA compliance |
|--------|---------|----------|
| Nielsen Panel Data | ~23 | ~100% (panel data has a 48h tolerance window, so delay tolerance is high) |
| AttributionPro API | ~20 | ~85% (typical attribution-API performance) |
| ESPN Delivery Log | ~25 | ~64% (Q4 NFL produces a network-log peak with noticeable delay) |
| NBC Delivery Log | ~21 | ~52% (similar to ESPN, needs supplier follow-up) |
| Hulu Impression Feed | ~24 | ~0% (**a known historical mismatch between the data-source SLA and the upstream's real delivery cadence** — SLA config says expected=4h, but the supplier actually delivers around noon; the classic "business ops and data governance need to align" ops scenario) |

The Hulu 0% row is Vantage Media's current **real ops pain point**: the data-governance team signed an SLA template 12 months ago, but Hulu's actual delivery cadence is midday, and the SLA was never updated. This kind of "config disconnected from reality" issue is exactly what BI alerts + quarterly supplier reviews are supposed to catch.

---

### Query 11: Daily Placement-Booking Trend

**Business context:**
The business-development manager monitors the company's growth trend. Daily placement bookings is an important leading indicator — sustained growth means strong customer demand; a decline may signal churn or competitive pressure. This trend goes into the weekly leadership meeting and helps the CEO judge whether the company is on track. Especially in Q4 (peak season), bookings should grow 30–40% over Q3.

**Category:** Date aggregation + trend analysis
**Difficulty:** Basic
**Role:** Manager

```sql
-- Daily placement-booking trend
-- Reference date: '2025-10-31' (snapshot cutoff); look back 60 days and forward 30 days.
-- Naming: "gross media buy" is what the advertiser spends in total, not platform net revenue;
-- platform take-rate (10-15%) needs a separate conversion.
SELECT
    DATE(a.scheduled_air_date) AS air_date,
    COUNT(*) AS booking_count,
    SUM(a.booked_impressions) AS total_booked_impressions,
    ROUND(SUM(a.booked_cpm * a.booked_impressions / 1000), 2) AS gross_media_buy_usd
FROM ad_placement a
WHERE DATE(a.scheduled_air_date) >= DATE('2025-10-31', '-60 days')
  AND DATE(a.scheduled_air_date) <= DATE('2025-10-31', '+30 days')
GROUP BY DATE(a.scheduled_air_date)
ORDER BY DATE(a.scheduled_air_date) ASC;
```

**Expected output:**
The result shows daily bookings and gross media buy. The actual range is 2025-09-01 → 2025-10-31 (61 days):
- September: ~253 bookings/day, ~$0.41M gross media buy
- October: ~358 bookings/day, ~$0.57M gross media buy (**Q4 booking +40% by design**)
- Monthly totals: September 7,605 (~$12.2M) / October **11,095** (~$17.7M)
- The forward-looking 30 days (November) is empty in this dataset because the snapshot cuts off at 2025-10-31. **In production**, November would contain already-booked future placements; the dataset deliberately omits them to keep the "snapshot cutoff" semantics clean.

Weekdays are typically higher than weekends. This trend is used for business-health monitoring.

---

### Query 12: Undelivered Opportunity Cost from Preemption

**Business context:**
The CFO needs to explain to the board "why the company should invest in ML prediction features." The right metric isn't actual cash loss (preempted slots are typically uncharged) — it's the **undelivered opportunity cost**: impressions that were locked in and could have been monetized but never aired. If the average preempted slot has ~$1,600 of latent media buy, ~900 preemptions per month is ~$1.5M of unrealized GMV. Cutting preventable preemption by 30% via ML prediction recovers ~$450K of billable capacity each month — that's the foundation of the ROI calculation.

**Category:** Aggregation + computation + financial analysis
**Difficulty:** Intermediate
**Role:** Finance

```sql
-- Undelivered opportunity cost from preemption
-- Note: in CTV, preempted slots are usually not billed to the advertiser, so this is
-- "the media buy this slot would have generated if it had aired normally" (opportunity cost),
-- not realized loss.
SELECT
    strftime('%Y-%m', a.scheduled_air_date) AS month,
    COUNT(*) AS preempted_count,
    ROUND(SUM(a.booked_cpm * a.booked_impressions / 1000), 2) AS undelivered_opportunity_cost_usd,
    ROUND(AVG(a.booked_cpm * a.booked_impressions / 1000), 2) AS avg_opportunity_cost_per_slot,
    SUM(a.booked_impressions) AS undelivered_impressions
FROM ad_placement a
WHERE a.status = 'preempted'
GROUP BY strftime('%Y-%m', a.scheduled_air_date)
ORDER BY month DESC;
```

**Expected output:**
The result aggregates undelivered opportunity cost per month:

| Month | Preempted | Undelivered opportunity cost | Avg per slot |
|------|---------|---------------|---------|
| 2025-05 | ~884 | ~$1.45M | ~$1.6K |
| 2025-06 | ~853 | ~$1.37M | ~$1.6K |
| 2025-07 | ~921 | ~$1.48M | ~$1.6K |
| 2025-08 | ~876 | ~$1.43M | ~$1.6K |
| 2025-09 | ~1,081 | ~$1.84M | ~$1.7K (NFL kickoff degradation) |
| 2025-10 | **~2,783** | **~$4.55M** | ~$1.6K (Q4 +40% + NFL peak, double hit) |

October alone has ~$4.5M of undelivered opportunity cost — this is the **core KPI for AutoML Booking Copilot ROI**. From this the CFO can estimate: even if ML prediction reduces preventable preemption by 25% (a typical baseline → optimized model gain), October alone recovers ~$1.1M of billable capacity, **annualized to roughly $8–10M** — enough to justify the AutoML platform and data-science team's R&D investment.

---

### Query 13: User-Action Audit (Top Active Users in the Last 7 Days)

**Business context:**
The security team monitors platform user activity to catch anomalies. For example, if a single user creates/cancels a lot of bookings in a short window, they may be probing for security holes or doing something malicious. This audit report lists the most active users in the last 7 days and their main action types. Anything weird (e.g., one user firing 500 `modify_booking` events in a day) needs immediate investigation.

**Category:** Aggregation + sort + date filter
**Difficulty:** Basic
**Role:** Operations

```sql
-- Top active users in the last 7 days
SELECT
    ua.user_name AS user_name,
    COUNT(*) AS total_actions,
    SUM(CASE WHEN ua.action_type = 'book_placement' THEN 1 ELSE 0 END) AS book_count,
    SUM(CASE WHEN ua.action_type = 'modify_booking' THEN 1 ELSE 0 END) AS modify_count,
    SUM(CASE WHEN ua.action_type = 'cancel_booking' THEN 1 ELSE 0 END) AS cancel_count,
    SUM(CASE WHEN ua.action_type = 'view_analytics' THEN 1 ELSE 0 END) AS view_analytics_count,
    MAX(ua.action_timestamp) AS last_activity
FROM user_action ua
-- Reference date: snapshot cutoff '2025-10-31', look back 7 days
WHERE ua.action_timestamp >= DATETIME('2025-10-31', '-7 days')
GROUP BY ua.user_name
ORDER BY total_actions DESC
LIMIT 20;
```

**Expected output:**
The result shows the 20 most active users. Under normal conditions, media buyers (like sarah_chen) should have lots of book + view actions. If a user's cancel share is unusually high (>50%), that warrants investigation.

---

### Query 14: Model-Version Iteration Comparison (Window Function)

**Business context:**
The Chief Data Officer (CDO) needs to show the CEO "whether the data-science team's model-iteration work is actually paying off." He wants a clean comparison showing accuracy gain from one model version to the next. If v2.3.1 only improves over v2.2.0 by 1%, marginal returns are flat and R&D should pivot; if it improves by 5%, the investment is working. This analysis uses window functions to compute period-over-period growth — a high-level SQL skill.

**Category:** Window function + aggregation + comparison
**Difficulty:** Advanced
**Role:** Executive

```sql
-- Model-version iteration comparison (with period-over-period growth)
WITH model_performance AS (
    SELECT
        mv.version_code AS model_version,
        mv.deployed_at AS deployed_at,
        COUNT(*) AS prediction_count,
        ROUND(AVG(CASE
            WHEN (p.predicted_clearance_prob >= 0.5 AND a.status = 'cleared') OR
                 (p.predicted_clearance_prob < 0.5 AND a.status = 'preempted')
            THEN 1.0 ELSE 0.0
        END), 4) AS clearance_prediction_accuracy
    FROM prediction_result p
    JOIN ad_placement a ON p.placement_id = a.id
    JOIN model_version mv ON p.model_version_id = mv.id
    WHERE a.status IN ('cleared', 'preempted')
      AND mv.model_type = 'clearance_classifier'
    GROUP BY mv.version_code, mv.deployed_at
)
SELECT
    model_version,
    deployed_at,
    prediction_count,
    clearance_prediction_accuracy,
    LAG(clearance_prediction_accuracy) OVER (ORDER BY deployed_at, model_version) AS prev_version_accuracy,
    ROUND(clearance_prediction_accuracy - LAG(clearance_prediction_accuracy) OVER (ORDER BY deployed_at, model_version), 4) AS accuracy_gain,
    ROUND((clearance_prediction_accuracy - LAG(clearance_prediction_accuracy) OVER (ORDER BY deployed_at, model_version)) /
          LAG(clearance_prediction_accuracy) OVER (ORDER BY deployed_at, model_version) * 100, 2) || '%' AS gain_pct
FROM model_performance
-- ORDER BY tiebreaker (model_version) keeps LAG stable if two versions deploy on the same day
ORDER BY deployed_at DESC, model_version DESC;
```

**Expected output:**
The result shows the three clearance binary-classification accuracies essentially flat (~86%): v2.1.5 ~86.0%, v2.2.0 ~85.8%, v2.3.1 ~85.6% (n ≈ 16,600 per version). **This is a deliberate negative-narrative** — at 50K samples, noise smoothing makes the three versions' prediction distributions converge, and **class imbalance (85% cleared)** lets the majority-class baseline lock in overall accuracy; shrinking `model_noise` can't break past it.

**CDO recommendation:** Stop tuning hyperparameters on the clearance classifier. The next generation should:
1. Swap the loss function (focal loss / class-weighted cross-entropy) to force learning on the preempted class
2. Oversample the training set (SMOTE) or undersample
3. Add new features (real-time NFL schedule, weekly programming structure per network, advertiser's historical preemption rate)
4. Redirect investment into ROAS regression (Q4 shows MAPE has gone 12% → 5%; marginal gains still exist)

> **Shadow-scoring note:** The three model versions are all online simultaneously, and each placement is scored by a randomly chosen one. `model_version.deployed_at` is when the version became primary, but all versions backtest. That lets version comparisons run on the same data distribution, avoiding the "old version only saw easy data, new version only saw hard data" confound. This **multi-version coexistence + same-distribution backtest** is exactly the BI capability Vantage Media's AutoML platform demos to customers: "we are continuously evaluating every candidate model."

> **ROAS regressor comparison:** This query only inspects the clearance classifier (via `p.model_version_id`).
> Each prediction also carries a paired **ROAS regressor** recorded in `prediction_result.roas_model_version_id`
> (v2.1.5-roas/id4 → v2.2.0-roas/id5 → v2.3.1-roas/id6). To see ROAS-regression version iteration,
> swap in performance_actual and compute MAPE per regressor — you'll see a **monotonic drop 12% → 8% → 5%**:
>
> ```sql
> SELECT mv.version_code,
>        ROUND(AVG(ABS(p.predicted_roas - pa.roas) / pa.roas) * 100, 2) AS roas_mape_pct
> FROM prediction_result p
> JOIN performance_actual pa ON p.placement_id = pa.placement_id
> JOIN model_version mv ON p.roas_model_version_id = mv.id   -- note: join on roas_model_version_id
> WHERE pa.roas > 0 AND mv.model_type = 'roas_regressor'
> GROUP BY mv.version_code ORDER BY mv.version_code;
> ```
>
> Marginal gains here are still alive, so the AutoML team should keep optimizing the ROAS model and pause clearance-model iteration.

---

### Query 15: Campaign ROI Analysis (Full Chain CTE)

**Business context:**
The finance director needs a complete ROI calculation for every campaign. This means rolling up actual spend and attributed revenue across all the campaign's placements and computing ROI = (revenue − cost) / cost. A negative ROI (cost > revenue) means the campaign failed, and the team needs to dig into why. This query uses CTEs to compute in layers — first placement-level, then campaign-level — a typical pattern for complex finance analysis.

**Category:** CTE + multi-table join + financial computation
**Difficulty:** Advanced
**Role:** Finance

```sql
-- Full campaign ROI analysis
WITH campaign_spend AS (
    SELECT
        c.campaign_code,
        c.campaign_name,
        adv.advertiser_name,
        c.budget_usd AS budget,
        COUNT(DISTINCT a.id) AS booked_placements,
        SUM(CASE WHEN a.status = 'cleared' THEN 1 ELSE 0 END) AS actually_aired,
        SUM(COALESCE(pa.spend_usd, 0)) AS actual_spend,
        SUM(COALESCE(pa.attributed_revenue_usd, 0)) AS attributed_revenue,
        SUM(COALESCE(pa.attributed_conversions, 0)) AS total_conversions
    FROM campaign c
    JOIN advertiser adv ON c.advertiser_id = adv.id
    LEFT JOIN ad_placement a ON c.id = a.campaign_id
    LEFT JOIN performance_actual pa ON a.id = pa.placement_id
    GROUP BY c.campaign_code, c.campaign_name, adv.advertiser_name, c.budget_usd
)
SELECT
    campaign_code AS campaign_code,
    campaign_name AS campaign_name,
    advertiser_name AS advertiser,
    budget,
    booked_placements,
    actually_aired,
    ROUND(actual_spend, 2) AS actual_spend,
    ROUND(attributed_revenue, 2) AS attributed_revenue,
    total_conversions,
    ROUND((attributed_revenue - actual_spend) / NULLIF(actual_spend, 0), 2) AS ROI,
    ROUND(attributed_revenue / NULLIF(actual_spend, 0), 2) AS ROAS,
    ROUND((budget - actual_spend) / NULLIF(budget, 0) * 100, 1) || '%' AS budget_remaining_pct
FROM campaign_spend
WHERE actual_spend > 0
ORDER BY ROI DESC
LIMIT 20;
```

**Expected output:**
The result shows ROI per campaign. Successful campaigns should land at ROI 0.2–0.8 (i.e., 20–80% return), with ROAS at 1.2–1.8x. Failed campaigns have negative ROI and need a finance conversation with the customer.

**Budget remaining %:** The generator back-computes `budget_usd` per campaign from the sum of its placements' planned spend (Σ booked_cpm × booked_impressions / 1000) × uniform 0.9–1.4. So this column gives a **meaningful real range**: average budget ~$226K, average actual spend ~$170K, **median budget remaining ~27%** (most campaigns under budget), range about −7% to +88%. A few (~2%) modestly overshoot because clearance ran high (remaining < 0), matching the design intent of ER `DQR-009 Campaign Budget Overrun` ("occasional overrun alert"). Finance can use this to flag campaigns near or past budget.

> **Budget apertures:** `campaign.budget_usd` (mean ~$226K) is back-computed from placement volume, and placements are distributed proportional to `advertiser.total_budget_usd` (§1.2 customer tiers, mean ~$1.42M/year). So the total of all of a customer's campaign budgets over 6 months is about half-year magnitude of the annual budget (median ~0.53×) — a single campaign budget is almost never going to exceed the customer's annual budget, so Q6 / Q15 / Q19 stay self-consistent when showing customer budget and spend together.

---

### Query 16: Monthly Network Clearance Trend (Time Series + Window Function)

**Business context:**
A data analyst is producing data for the "network clearance-rate trend prediction" product feature. He needs to show clearance trends for each network over the last 6 months, with month-over-month change. If a network's clearance is dropping steadily (e.g., ESPN going from 75% in July to 58% in October), that network's risk is rising and the ML model should up-weight accordingly. This time-series analysis uses window functions to compute period-over-period change.

**Category:** Window function + date aggregation + trend analysis
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- Monthly network clearance trend (time series)
WITH monthly_clearance AS (
    SELECT
        n.network_name AS network,
        strftime('%Y-%m', a.scheduled_air_date) AS month,
        COUNT(*) AS bookings,
        SUM(CASE WHEN a.status = 'cleared' THEN 1 ELSE 0 END) AS cleared_count,
        ROUND(AVG(CASE WHEN a.status = 'cleared' THEN 1.0 ELSE 0.0 END), 4) AS clearance_rate
    FROM ad_placement a
    JOIN network n ON a.network_id = n.id
    WHERE a.status IN ('cleared', 'preempted')
    GROUP BY n.network_name, strftime('%Y-%m', a.scheduled_air_date)
)
SELECT
    network,
    month,
    bookings,
    cleared_count,
    clearance_rate,
    LAG(clearance_rate) OVER (PARTITION BY network ORDER BY month) AS prev_month_rate,
    ROUND(clearance_rate - LAG(clearance_rate) OVER (PARTITION BY network ORDER BY month), 4) AS mom_change,
    CASE
        WHEN clearance_rate > LAG(clearance_rate) OVER (PARTITION BY network ORDER BY month) THEN '^ improving'
        WHEN clearance_rate < LAG(clearance_rate) OVER (PARTITION BY network ORDER BY month) THEN 'v worsening'
        ELSE '- flat'
    END AS trend
FROM monthly_clearance
ORDER BY network, month DESC;
```

**Expected output:**
The result shows monthly clearance trends per network. ESPN clearance should drop noticeably in September–October (NFL kickoff), tagged "worsening." HGTV stays flat year-round, tagged "flat."

---

### Query 17: Mean Time to Resolve (MTTR) for P0 DQ Incidents

**Business context:**
The data-engineering director reports "data-quality incident response speed" at the quarterly OKR review. The company target is to keep MTTR (mean time to resolve) on P0 incidents (downstream-blocking severe issues) under 2 hours. He needs the MTTR for every P0 incident in the last 90 days, broken down by rule type. If a particular rule type (e.g., "attribution data delay check") keeps blowing through MTTR, that's a signal the response workflow or auto-remediation needs work.

**Category:** Date math + aggregation + filter
**Difficulty:** Intermediate
**Role:** Manager

```sql
-- Mean Time to Resolve (MTTR) for P0 DQ incidents
SELECT
    r.rule_name AS rule_name,
    r.severity AS severity,
    COUNT(*) AS incident_count,
    SUM(CASE WHEN l.resolved_at IS NOT NULL THEN 1 ELSE 0 END) AS resolved_count,
    ROUND(AVG(CASE
        WHEN l.resolved_at IS NOT NULL
        THEN (JULIANDAY(l.resolved_at) - JULIANDAY(l.run_timestamp)) * 24
        ELSE NULL
    END), 2) AS avg_resolution_hours,
    ROUND(MAX(CASE
        WHEN l.resolved_at IS NOT NULL
        THEN (JULIANDAY(l.resolved_at) - JULIANDAY(l.run_timestamp)) * 24
        ELSE NULL
    END), 2) AS max_resolution_hours,
    ROUND(AVG(CASE WHEN l.resolved_at IS NOT NULL THEN 1.0 ELSE 0.0 END), 4) AS resolution_rate
FROM data_quality_log l
JOIN data_quality_rule r ON l.rule_id = r.id
WHERE r.severity = 'P0'
  AND l.status IN ('failed', 'warning')
  -- Reference date: snapshot cutoff '2025-10-31', look back 90 days to cover the full data window
  AND l.run_timestamp >= DATETIME('2025-10-31', '-90 days')
GROUP BY r.rule_name, r.severity
ORDER BY avg_resolution_hours DESC;
```

**Expected output:**
The result shows MTTR per P0 rule. Most P0s should resolve in 1–2 hours. If a rule's MTTR is consistently above 4 hours, the engineering director needs to step in and fix the workflow. Resolution rate should be near 100%.

---

### Query 18: Clearance-Probability Histogram Data

**Business context:**
A product manager wants a "predicted clearance distribution" chart in the UI to help users understand where most placements' clearance probabilities land. For example, if 60% of placements have predicted clearance probability 0.8–1.0 (high reliability), the platform is picking high-quality inventory; if 30% land in 0.4–0.6 (high risk), the selection strategy needs work. This query is the data source for that histogram — bucketed by clearance probability.

**Category:** Aggregation + CASE bucketing
**Difficulty:** Intermediate
**Role:** Analyst

```sql
-- Clearance-probability histogram data
SELECT
    CASE
        WHEN p.predicted_clearance_prob < 0.2 THEN '0.0-0.2 (extreme risk)'
        WHEN p.predicted_clearance_prob < 0.4 THEN '0.2-0.4 (high risk)'
        WHEN p.predicted_clearance_prob < 0.6 THEN '0.4-0.6 (medium risk)'
        WHEN p.predicted_clearance_prob < 0.8 THEN '0.6-0.8 (low risk)'
        ELSE '0.8-1.0 (very low risk)'
    END AS clearance_prob_bucket,
    COUNT(*) AS placement_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(AVG(p.predicted_roas), 2) AS avg_predicted_roas,
    SUM(CASE WHEN a.status = 'cleared' THEN 1 ELSE 0 END) AS actually_cleared,
    ROUND(AVG(CASE WHEN a.status = 'cleared' THEN 1.0 ELSE 0.0 END), 4) AS actual_clearance_rate
FROM prediction_result p
JOIN ad_placement a ON p.placement_id = a.id
WHERE a.status IN ('cleared', 'preempted')
GROUP BY
    CASE
        WHEN p.predicted_clearance_prob < 0.2 THEN '0.0-0.2 (extreme risk)'
        WHEN p.predicted_clearance_prob < 0.4 THEN '0.2-0.4 (high risk)'
        WHEN p.predicted_clearance_prob < 0.6 THEN '0.4-0.6 (medium risk)'
        WHEN p.predicted_clearance_prob < 0.8 THEN '0.6-0.8 (low risk)'
        ELSE '0.8-1.0 (very low risk)'
    END
ORDER BY MIN(p.predicted_clearance_prob) ASC;
```

**Expected output:**
The result shows 5 clearance-probability buckets (n ≈ 49,748 cleared+preempted):

| Bucket | Count | Share |
|------|-----|------|
| 0.0-0.2 (extreme risk) | 0 | 0% (model_noise in this dataset doesn't produce extreme values) |
| 0.2-0.4 (high risk) | ~710 | ~1.4% |
| 0.4-0.6 (medium risk) | ~2,200 | ~4.4% |
| 0.6-0.8 (low risk) | ~9,990 | ~20.1% |
| 0.8-1.0 (very low risk) | **~36,840** | **~74.1%** |

This distribution gives the PM a clear signal: **~74% of bookings are low-risk**, meaning Vantage Media's recommendation engine is already filtering out most high-risk slots for buyers; the ~12,900 medium/low-risk slots (~26%) are where ML actually needs to step in. This is also the rationale for Booking Copilot's UI only highlighting slots with clearance < 0.65 (see Q3).

---

### Query 19: Advertiser Name Fuzzy Search

**Business context:**
The customer-success team needs fast advertiser lookup in the CRM. Because names have multiple spellings or abbreviations (e.g., "Luminary Health" vs "Luminary" vs "LumHealth"), they need fuzzy search: the user types a partial keyword (e.g., "Lum") and the system returns all matching advertisers with their basics. A simple LIKE query — but heavily used in practice.

**Category:** Text match + join
**Difficulty:** Basic
**Role:** Operations

```sql
-- Advertiser name fuzzy search
SELECT
    adv.advertiser_code AS advertiser_code,
    adv.advertiser_name AS advertiser_name,
    ac.category_name AS industry_category,
    adv.total_budget_usd AS total_budget,
    DATE(adv.onboarded_at) AS onboarded_date,
    COUNT(DISTINCT c.id) AS campaign_count,
    COUNT(DISTINCT a.id) AS placement_count
FROM advertiser adv
JOIN advertiser_category ac ON adv.category_id = ac.id
LEFT JOIN campaign c ON adv.id = c.advertiser_id
LEFT JOIN ad_placement a ON adv.id = a.advertiser_id
WHERE adv.advertiser_name LIKE '%Health%'  -- replace with the actual search keyword
GROUP BY adv.advertiser_code, adv.advertiser_name, ac.category_name,
         adv.total_budget_usd, adv.onboarded_at
ORDER BY adv.advertiser_name ASC;
```

**Expected output:**
The result returns all advertisers whose names contain "Health," with their campaign and placement counts. The CS manager can quickly locate target customers.

---

### Query 20: Cross-Network-Type ROAS Comparison (Subquery)

**Business context:**
At a strategy meeting, the CEO needs to answer "should we focus on linear TV or streaming?" That means comparing ROAS across network types (linear cable, linear broadcast, streaming). If streaming's average ROAS is 30% higher than linear TV, the company should lean into streaming. This query uses a subquery to compute ROAS per network type and put them side-by-side — a key input for an executive decision.

**Category:** Subquery + aggregation + comparison
**Difficulty:** Advanced
**Role:** Executive

```sql
-- Cross-network-type ROAS comparison
-- Design notes:
-- 1) "avg ROAS" is row-level mean(roas) — easily biased by small orders
-- 2) "overall ROAS" = SUM(revenue) / SUM(spend) is spend-weighted — the real return the CFO cares about
-- 3) "relative diff vs platform" is benchmarked against the *spend-weighted platform overall ROAS*
--    (NOT the arithmetic average of the three network-type overall ROAS)
WITH network_type_performance AS (
    SELECT
        n.network_type AS network_type,
        COUNT(DISTINCT a.id) AS placements_run,
        SUM(pa.spend_usd) AS total_spend,
        SUM(pa.attributed_revenue_usd) AS total_revenue,
        SUM(pa.attributed_conversions) AS total_conversions,
        ROUND(AVG(pa.roas), 2) AS avg_roas,
        ROUND(SUM(pa.attributed_revenue_usd) / NULLIF(SUM(pa.spend_usd), 0), 2) AS overall_roas
    FROM ad_placement a
    JOIN network n ON a.network_id = n.id
    JOIN performance_actual pa ON a.id = pa.placement_id
    GROUP BY n.network_type
),
platform_total AS (
    SELECT
        SUM(pa.attributed_revenue_usd) / NULLIF(SUM(pa.spend_usd), 0) AS platform_overall_roas
    FROM performance_actual pa
)
SELECT
    network_type,
    placements_run,
    ROUND(total_spend, 2) AS total_spend_usd,
    ROUND(total_revenue, 2) AS total_revenue_usd,
    total_conversions,
    avg_roas,
    overall_roas,
    ROUND((overall_roas - (SELECT platform_overall_roas FROM platform_total)) /
          (SELECT platform_overall_roas FROM platform_total) * 100, 2) || '%' AS relative_diff_vs_platform
FROM network_type_performance
ORDER BY overall_roas DESC;
```

**Expected output:**
The result compares the three network types. `streaming_avod` overall ROAS should land at 1.5–1.7x, 20–30% higher than `linear_cable` at 1.2–1.4x. The CEO can set strategic priorities from this.

---

## Query Classification Summary

Note: a query can belong to multiple categories (e.g., Q16 uses both window functions and CTEs); the "count" column below uses primary category only.

| Category | Count | Query # |
|------|------|----------|
| Aggregation | 5 | 1, 5, 6, 11, 13 |
| Join | 5 | 3, 4, 8, 10, 19 |
| Window function | 3 | 14, 16, 18 |
| Date / time analysis | 3 | 7, 9, 17 |
| Subquery / CTE | 6 | 2, 7, 14, 15, 16, 20 |
| Text match | 1 | 19 |
| Computed columns (derived metrics) | 6 | 4, 9, 11, 12, 15, 20 |

## Business-Role Coverage

Each query is assigned a primary role; Q18 is Analyst (product/data team use); see Q3 for the Manager view.

| Role | Count | Query # |
|------|------|----------|
| Executive / C-Level | 3 | 6, 14, 20 |
| Manager | 4 | 3, 7, 11, 17 |
| Analyst | 6 | 2, 4, 8, 9, 16, 18 |
| Operations | 5 | 1, 5, 10, 13, 19 |
| Finance | 2 | 12, 15 |

## Difficulty Distribution

| Difficulty | Count | Query # |
|------|------|----------|
| Basic | 7 | 1, 3, 5, 6, 11, 13, 19 |
| Intermediate | 10 | 2, 4, 7, 8, 9, 10, 12, 16, 17, 18 |
| Advanced | 3 | 14, 15, 20 |

---

## Notes

- All queries are written in SQLite 3.x syntax.
- Queries can be adapted with minor changes for other databases (PostgreSQL, MySQL, Snowflake).
- The leading numbers in TSV filenames indicate the table load order (topological sort).
- Before running analysis, run the "Data integrity validation" queries from the ER doc first.
- Date functions use SQLite's `DATE()`, `DATETIME()`, `strftime()` syntax.

---

**Document version:** 2.0 (scaled to 50K placements + AutoML business narrative integrated)
**Generated date:** 2026-06-20
**Applicable dataset:** advertising_ctv_campaign_analytics_high (Vantage Media · Booking Copilot)
**Total queries:** 20
**Core ML use cases:** Clearance Prediction (binary classification) + ROAS Prediction (regression)
**Shadow scoring:** 3 model generations online simultaneously for evaluation (clearance classifier + paired ROAS regressor), n ≈ 16,600 per generation
