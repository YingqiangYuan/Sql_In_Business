# Healthcare — Obstetrics Ward Scheduling SQL Reference

> Companion doc: `healthcare_obstetrics_ward_scheduling_medium_er_document.md`
> All queries are compatible with **SQLite 3.x** (using `julianday()` for date arithmetic).
> Reference "current time" = `2026-02-13 08:00` (Demo start).
> Database file: `healthcare_obstetrics_ward_scheduling_medium.sqlite`

---

## Overview

### This Isn't a BI Query Pack — It's the POC Acceptance Checklist

This document lists **20 business-question SQL queries**. The goal is **not** to cover generic BI scenarios — it's to answer the specific business questions the vendor (the IT consulting firm) must prove to the customer (the OB hospital chain) on POC demo day.

| Dimension | This dataset | A typical BI query pack |
|------|---------|--------------|
| Data scale | ~500 rows, POC sandbox | Millions to billions |
| User role | Charge Nurse + Attending + ward manager (1-2 people) | Executive + analyst + data scientist |
| When the query runs | **Real-time, mid-operation** (handover, finding a bed, scheduling a procedure) | **Retrospective analysis** (quarterly trend, KPI) |
| Query purpose | Replace the manual lookups nurses do in the legacy CMS | Decision support |
| Tolerance for error | **Extremely low** — missing one high-risk patient is a medical incident | Moderate — the trend just needs to be visible |

### How Queries Map to Demo Scenarios

On POC demo day, the vendor walks the customer's nurses through **5 demo scenarios**. Each scenario uses 2-5 SQL queries underneath. The AI agent doesn't directly show SQL to the nurses — but it **calls these queries as tools** to answer the nurse's natural-language questions.

| Demo scenario | Queries used |
|----------|---------|
| 1️⃣ Shift Handover | Q1, Q5, Q6, Q14 |
| 2️⃣ Room Availability | Q2, Q10, Q18 |
| 3️⃣ Length-of-Stay prediction | Q9, Q13, Q17 |
| 4️⃣ High-Risk Alert | Q3, Q7, Q16 |
| 5️⃣ Order Scheduling | Q4, Q14, Q19 |
| (Cross-cutting) | Q8, Q11, Q12, Q15, Q20 |

### Query Index

| # | Title | Role | Category | Difficulty | Demo scenario |
|---|------|---------|------|------|----------|
| 1 | Current ward census (by status) | Charge Nurse | Aggregation | Basic | 1 |
| 2 | Bed availability by room type | Charge Nurse | Join | Basic | 2 |
| 3 | High-risk in-house patient list | Attending Physician | Join | Intermediate | 4 |
| 4 | Planned procedures in the next 48 hours | OR Coordinator | Join | Basic | 5 |
| 5 | Patients close to delivery (labor progress) | Charge Nurse | Window Function | Intermediate | 1, 2 |
| 6 | Unacknowledged alert summary | Charge Nurse | Join | Basic | 1, 4 |
| 7 | BP trends for high-risk patients | Attending Physician | Window Function | Advanced | 4 |
| 8 | Current workload per clinician | Department Manager | Aggregation | Intermediate | Cross-cutting |
| 9 | Average LOS by delivery method | Quality Analyst | Aggregation | Intermediate | 3 |
| 10 | Bed utilization by room type | Operations Manager | Subquery | Intermediate | 2 |
| 11 | Patients due within a week | Scheduling Coordinator | Date Analysis | Basic | Cross-cutting |
| 12 | Insurance mix of current admissions | Finance Analyst | Aggregation | Basic | Cross-cutting |
| 13 | Labor duration analysis (by parity + delivery method) | Quality Analyst | CTE | Advanced | 3 |
| 14 | Shift roster coverage report | Nurse Manager | Join | Intermediate | 1, 5 |
| 15 | Complications distribution | Clinical Director | Aggregation | Intermediate | Cross-cutting |
| 16 | Patients with the latest abnormal vitals | Clinical Nurse | Window + Filter | Intermediate | 4 |
| 17 | LOS prediction accuracy (predicted vs actual) | Quality Analyst | CTE | Advanced | 3 |
| 18 | Multiple-gestation tracking + NICU capacity | MFM Specialist | Join + Subquery | Intermediate | 2, 4 |
| 19 | Order completion rate by type | Operations Analyst | Aggregation | Intermediate | 5 |
| 20 | Admission timing distribution (day-of-week × shift) | Capacity Planner | Date Analysis | Intermediate | Cross-cutting |

---

## Queries

### Q1: Current Ward Census (by status)

**Business context:**
**The opening move of Demo scenario 1 (Shift Handover).** At 7:00 AM, when the night shift hands off to the day shift, the first thing the charge nurse coming on shift asks at the nurses' station is: "*Right now, how many patients are on the ward? What stage is each one in?*" This query is **the opening line of the whole POC demo** — the AI agent has to spit out an accurate headcount in under 1 second, because every downstream scheduling action is anchored on that baseline. Miss any one status and the incoming nurse will be blindsided.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Charge Nurse

```sql
-- Current census by admission status
SELECT
    status,
    COUNT(*) AS patient_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS percentage
FROM admission
WHERE status != 'discharged'
GROUP BY status
ORDER BY
    CASE status
        WHEN 'admitted' THEN 1
        WHEN 'in_labor' THEN 2
        WHEN 'delivered' THEN 3
        WHEN 'postpartum' THEN 4
        WHEN 'ready_for_discharge' THEN 5
    END;
```

**Expected output:**
Returns 5 rows (skipping `discharged`; the dataset's 1 discharged row is excluded). Each row is one status + the count. In this dataset: 4 admitted, 4 in_labor, 2 delivered, 3 postpartum, 2 ready_for_discharge (15 active total). The `percentage` column lets the nurse spot bottlenecks at a glance — e.g., a high in_labor share means the OR will be busy in the next 2-4 hours.

---

### Q2: Bed Availability by Room Type

**Business context:**
**The core query for Demo scenario 2 (Room Availability).** The ER just called: "We've got a mom with contractions every 5 minutes coming over now — got a labor room?" The charge nurse needs to answer in **3 seconds**. The legacy CMS only showed totals and didn't distinguish `cleaning` (mid-clean, not usable right now) from `available` (actually open). The POC must prove the AI can **distinguish all 4 states correctly** — this was one of the first pain points the customer's nurses raised.

**Category:** Join
**Difficulty:** Basic
**Business Role:** Charge Nurse

```sql
-- Bed-status breakdown by room type
SELECT
    r.room_type,
    COUNT(CASE WHEN b.status = 'available' THEN 1 END) AS available_beds,
    COUNT(CASE WHEN b.status = 'occupied' THEN 1 END) AS occupied_beds,
    COUNT(CASE WHEN b.status = 'cleaning' THEN 1 END) AS cleaning_beds,
    COUNT(CASE WHEN b.status = 'maintenance' THEN 1 END) AS maintenance_beds,
    COUNT(*) AS total_beds
FROM room r
JOIN bed b ON r.room_id = b.room_id
GROUP BY r.room_type
ORDER BY r.room_type;
```

**Expected output:**
5 rows, one per `room_type` (`labor` / `delivery` / `postpartum` / `nicu` / `triage`). On demo day labor rooms are typically full — `cleaning_beds` tells you which ones free up in ~30 minutes. Postpartum usually has spare capacity to absorb transfers from delivery.

> Note: this query **deliberately** doesn't fold `cleaning + maintenance` into a single "unavailable" bucket — the charge nurse needs to see "one bed opens up in 20 minutes" to plan ahead.

---

### Q3: High-Risk In-House Patient List

**Business context:**
**Opens Demo scenario 4 (High-Risk Alert).** Before morning rounds, the attending physician wants a list of **patients who need extra attention today**. High-risk classification comes from `ob_profile.risk_level = 'high'`, with triggers including: advanced maternal age, multiples, preterm, prior C-section planning VBAC, multiple complications. This query becomes the input for the attending's rounding-path plan — walk the list in ascending `gestational_weeks` (preterm risks first) to minimize back-and-forth.

**Category:** Join
**Difficulty:** Intermediate
**Business Role:** Attending Physician

```sql
-- All high-risk patients currently on the ward + locations + complications
SELECT
    p.name AS patient_name,
    p.age,
    ob.risk_level,
    ob.gestational_weeks,
    ob.fetus_count,
    ob.complications,
    a.status AS current_status,
    r.room_number,
    b.bed_label
FROM admission a
JOIN patient p ON a.patient_id = p.patient_id
JOIN ob_profile ob ON a.ob_id = ob.ob_id
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE a.status != 'discharged'
    AND ob.risk_level = 'high'
ORDER BY ob.gestational_weeks ASC;
```

**Expected output:**
~4-6 rows (idx2 / idx3 / idx4 are **deterministically** set to high-risk; a few more come in via random sampling — 6 in total in this snapshot). Sorted by `gestational_weeks ASC`, **first is the 34.2-week twins (idx4, with preterm_risk)**, followed by two rising-BP high-risk moms (with Preeclampsia / IUGR, etc.). `complications` is a JSON array, so the attending can see specific complications at a glance and decide whether to call in MFM (Maternal-Fetal Medicine) for consult.

---

### Q4: Planned Procedures in the Next 48 Hours

**Business context:**
**The core of Demo scenario 5 (Order Scheduling).** The OR (Operating Room) coordinator schedules today and tomorrow's procedures every morning at 7 AM. She needs to see: at what time? Which mom? Which OR? Surgeon? Anesthesiologist? This query feeds the OR coordinator's morning brief directly. **Future POC iterations will extend this into automatic conflict detection** (e.g., two C-sections scheduled in the same delivery room at the same time).

**Category:** Join
**Difficulty:** Basic
**Business Role:** OR Coordinator

```sql
-- Scheduled orders in the next 48 hours (C-section, induction, etc.)
SELECT
    o.scheduled_time,
    o.order_type,
    o.priority,
    p.name AS patient_name,
    r.room_number,
    prov.name AS assigned_provider,
    o.notes
FROM medical_order o
JOIN admission a ON o.admission_id = a.admission_id
JOIN patient p ON a.patient_id = p.patient_id
LEFT JOIN room r ON o.assigned_room_id = r.room_id
JOIN provider prov ON o.assigned_provider_id = prov.provider_id
WHERE o.status = 'scheduled'
    AND o.scheduled_time >= datetime('2026-02-13 08:00:00')
    AND o.scheduled_time < datetime('2026-02-15 08:00:00')
ORDER BY o.scheduled_time;
```

**Expected output:**
~2 rows (tomorrow 09:00 c_section + tomorrow 14:00 induction — carefully planted). The c_section must have `assigned_room_id` pointing at a delivery-type room; induction is usually done at the labor-room bedside and can be NULL. priority defaults to `routine`; future POC extensions can add emergency (immediate scheduling).

> Note: in real clinical practice `datetime('now')` is dynamic, but the POC uses a fixed reference time so the demo is reproducible.

---

### Q5: Patients Close to Delivery (Labor Progress)

**Business context:**
**Used by both Demo scenario 1 (Handover) and scenario 2 (Room Availability).** The charge nurse needs to predict: **which labor rooms will free up in the next 2 hours?** Clinical rule of thumb: cervix ≥ 8 cm + ruptured membranes ≈ delivery within 1-2 hours. This query takes the **most recent** labor_progress row per in_labor admission, sorted by cervix descending. The AI agent reasons backward from the result: "Emily is at 8 cm now; L-202 probably frees up around 10:00 for the new ER admit."

**Category:** Window Function
**Difficulty:** Intermediate
**Business Role:** Charge Nurse

```sql
-- Latest labor progress per admission, sorted by cervix descending
WITH latest_progress AS (
    SELECT
        lp.*,
        ROW_NUMBER() OVER (
            PARTITION BY lp.admission_id
            ORDER BY lp.recorded_at DESC
        ) AS rn
    FROM labor_progress lp
)
SELECT
    p.name AS patient_name,
    r.room_number,
    lp.cervical_dilation_cm,
    lp.station,
    lp.membrane_status,
    lp.recorded_at AS last_check,
    a.status
FROM latest_progress lp
JOIN admission a ON lp.admission_id = a.admission_id
JOIN patient p ON a.patient_id = p.patient_id
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE lp.rn = 1
    AND a.status IN ('admitted', 'in_labor')
ORDER BY lp.cervical_dilation_cm DESC;
```

**Expected output:**
~5-8 rows. At the top: cervix ~8 cm + ruptured membranes (1-2 hours to delivery). At the bottom: cervix 1-2 cm + intact membranes for admitted patients (won't deliver for 8-12 hours).

---

### Q6: Unacknowledged Alert Summary

**Business context:**
**The most serious moment of Demo scenario 1 (Handover).** The off-going nurse must hand every **unacknowledged alert** to the on-coming nurse — nothing gets lost. Each alert represents a **potential safety event for mom or fetus**; critical alerts require immediate paging of the attending. At demo time this dataset has 2 unacknowledged high_bp warnings (on idx2 / idx3) and 1 acknowledged preterm_risk — this query should return only the first two.

**Category:** Join
**Difficulty:** Basic
**Business Role:** Charge Nurse

```sql
-- All unacknowledged alerts + patient location + severity-ordered
SELECT
    al.alert_type,
    al.severity,
    al.message,
    al.triggered_at,
    p.name AS patient_name,
    r.room_number,
    b.bed_label,
    a.status AS patient_status
FROM alert al
JOIN admission a ON al.admission_id = a.admission_id
JOIN patient p ON a.patient_id = p.patient_id
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE al.acknowledged = 0
ORDER BY
    CASE al.severity WHEN 'critical' THEN 1 ELSE 2 END,
    al.triggered_at DESC;
```

**Expected output:**
2 rows (carefully controlled in the dataset), both high_bp warnings. The `message` column has narrative content like "Blood pressure trending upward: 125 → 131 → 137 → 143 mmHg systolic" — directly readable by the nurse, no need to drill into vital_sign. If a critical alert appeared, future POC iterations could layer on "automatically page the attending."

---

### Q7: BP Trends for High-Risk Patients

**Business context:**
**The "AI beats single-point thresholds" demonstration in Demo scenario 4 (High-Risk Alert).** The legacy CMS only alerts when a single reading hits BP ≥ 140, **missing the slow upward creep** that's an early sign of pregnancy-induced hypertension (PIH) or preeclampsia. The POC has to prove that AI catches the pattern "125 → 131 → 137 → 143" — a **sustained increase**, even when no single reading is critical. This query uses `LAG()` to compute the delta vs the previous reading and shows the attending the full trajectory.

**Category:** Window Function
**Difficulty:** Advanced
**Business Role:** Attending Physician

```sql
-- BP time series + per-step delta + threshold classification
WITH bp_readings AS (
    SELECT
        vs.admission_id,
        vs.recorded_at,
        vs.bp_systolic,
        vs.bp_diastolic,
        LAG(vs.bp_systolic) OVER (
            PARTITION BY vs.admission_id ORDER BY vs.recorded_at
        ) AS prev_systolic,
        LAG(vs.bp_diastolic) OVER (
            PARTITION BY vs.admission_id ORDER BY vs.recorded_at
        ) AS prev_diastolic
    FROM vital_sign vs
)
SELECT
    p.name AS patient_name,
    r.room_number,
    br.recorded_at,
    br.bp_systolic,
    br.bp_diastolic,
    br.bp_systolic - br.prev_systolic AS systolic_change,
    CASE
        WHEN br.bp_systolic >= 160 THEN 'CRITICAL'
        WHEN br.bp_systolic >= 140 THEN 'WARNING'
        ELSE 'Normal-but-watch'
    END AS bp_status
FROM bp_readings br
JOIN admission a ON br.admission_id = a.admission_id
JOIN patient p ON a.patient_id = p.patient_id
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE br.bp_systolic >= 130 OR br.bp_diastolic >= 85
ORDER BY p.name, br.recorded_at;
```

**Expected output:**
~6-10 rows (all vitals for the planted high-BP mom). `systolic_change` consistently positive = upward trend — that's the column POC reviewers will be watching to verify the AI catches the pattern.

---

### Q8: Current Workload Per Clinician

**Business context:**
**A cross-cutting support query.** The department manager's morning standup wants: which attending / nurse has the most patients? Anyone overloaded or underutilized? The POC validates that the AI correctly aggregates by both attending and primary_nurse fields.

**Category:** Aggregation
**Difficulty:** Intermediate
**Business Role:** Department Manager

```sql
-- Current patients per clinician + high-risk count
SELECT
    prov.name AS provider_name,
    prov.role,
    COUNT(DISTINCT a.admission_id) AS current_patients,
    SUM(CASE WHEN ob.risk_level = 'high' THEN 1 ELSE 0 END) AS high_risk_patients
FROM provider prov
LEFT JOIN admission a ON (
    a.attending_provider_id = prov.provider_id
    OR a.primary_nurse_id = prov.provider_id
)
LEFT JOIN ob_profile ob ON a.ob_id = ob.ob_id
WHERE prov.is_active = 1
    AND (a.status IS NULL OR a.status != 'discharged')
GROUP BY prov.provider_id, prov.name, prov.role
ORDER BY prov.role, current_patients DESC;
```

**Expected output:**
~15 rows (all active providers). Attendings typically have 3-4 patients each, nurses 2-3. If one nurse has 4 high_risk while another has 1 low-risk, the manager will rebalance.

---

### Q9: Average LOS by Delivery Method

**Business context:**
**The baseline for Demo scenario 3 (LOS prediction).** Clinical norms: vaginal 24-48h, c-section 72-96h. The Quality Analyst uses this query to **validate that the AI model's predictions fall within reasonable ranges**. If the AI predicts 40 hours for a C-section, the model isn't recognizing `delivery_method = c_section`.

**Category:** Aggregation
**Difficulty:** Intermediate
**Business Role:** Quality Analyst

```sql
-- Compare "predicted post-delivery LOS" vs "actual post-delivery LOS" by actual delivery method
-- Common aperture: both measured from delivery_time (predicted_los_hours is the post-delivery duration)
SELECT
    a.delivery_method_actual AS delivery_method,
    COUNT(*) AS delivered_count,
    ROUND(AVG(a.predicted_los_hours), 1) AS avg_predicted_postpartum_los_hours,
    ROUND(AVG(
        CASE WHEN a.actual_discharge_time IS NOT NULL
            THEN (julianday(a.actual_discharge_time) - julianday(a.delivery_time)) * 24
        END
    ), 1) AS avg_actual_postpartum_los_hours,
    SUM(CASE WHEN a.actual_discharge_time IS NOT NULL THEN 1 ELSE 0 END) AS discharged_count
FROM admission a
WHERE a.delivery_method_actual IS NOT NULL
GROUP BY a.delivery_method_actual
ORDER BY avg_predicted_postpartum_los_hours DESC;
```

**Expected output:**
~2 rows (actual delivery method can only be `vaginal` / `c_section` — VBAC is a *planned* category that resolves to vaginal or c_section when it happens, and **does not** appear as an actual). The predicted post-delivery LOS for c_section (72-96h) is clearly higher than vaginal (24-48h). `avg_actual_postpartum_los_hours` is only populated for **discharged** admissions (this snapshot has 1 discharged c_section: actual post-delivery LOS ≈ 84h, close to the prediction). **The aperture has been unified to post-delivery duration (measured from delivery)** — we no longer mix pre-delivery time into the average, and we no longer compare "total duration" to "post-delivery prediction."

---

### Q10: Bed Utilization by Room Type

**Business context:**
**An extension supporting Demo scenario 2.** The Operations Manager cares about structural issues: are labor rooms running > 85% occupied long-term (capacity bottleneck — time to add beds)? Are postpartum rooms < 60% utilized (overprovisioned)? The POC shows the AI can compute operations-level KPIs from a single data source.

**Category:** Subquery / Aggregation
**Difficulty:** Intermediate
**Business Role:** Operations Manager

```sql
-- Utilization by room type + "available soon" (includes cleaning)
SELECT
    r.room_type,
    COUNT(*) AS total_beds,
    SUM(CASE WHEN b.status = 'occupied' THEN 1 ELSE 0 END) AS occupied_beds,
    ROUND(
        SUM(CASE WHEN b.status = 'occupied' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        1
    ) AS utilization_pct,
    SUM(CASE WHEN b.status IN ('available', 'cleaning') THEN 1 ELSE 0 END) AS available_soon
FROM bed b
JOIN room r ON b.room_id = r.room_id
GROUP BY r.room_type
ORDER BY utilization_pct DESC;
```

**Expected output:**
5 rows; labor type typically has the highest utilization_pct (~80-100%). NICU is low (~25%) because this dataset only has a few preterm scenarios. `available_soon` includes cleaning — the practical "how many beds in 30 minutes" number the charge nurse needs.

---

### Q11: Patients Due Within a Week

**Business context:**
**The Scheduling Coordinator's appointment view.** Unlike outpatient clinics, OB patients don't all "show up when due" — some are **scheduled induction / C-section appointments**, others go into labor unexpectedly. The Scheduling Coordinator takes this list and calls each one to confirm: "Your induction is scheduled for the 9th at 9 AM, correct?" High-risk patients also get a reserved bed.

**Category:** Date Analysis
**Difficulty:** Basic
**Business Role:** Scheduling Coordinator

```sql
-- EDD within the next 7 days + not yet admitted
SELECT
    p.name AS patient_name,
    p.phone,
    ob.edd AS due_date,
    ob.gestational_weeks,
    ob.planned_delivery_method,
    ob.risk_level,
    ob.fetus_count,
    ROUND(julianday(ob.edd) - julianday('2026-02-13'), 1) AS days_until_due
FROM patient p
JOIN ob_profile ob ON p.patient_id = ob.patient_id
LEFT JOIN admission a ON p.patient_id = a.patient_id AND a.status != 'discharged'
WHERE a.admission_id IS NULL
    AND ob.edd BETWEEN date('2026-02-13') AND date('2026-02-13', '+7 days')
ORDER BY ob.edd;
```

**Expected output:**
~12-14 rows (this dataset returns about 13 in practice). `edd` is deterministically derived from `gestational_weeks`, so moms at ~39-40 weeks fall in the next 7 days — the hit count is not low. Then filter out already-admitted patients (`a.admission_id IS NULL`). Anyone with EDD ≤ 3 days is "high priority" — they could go into labor at any moment, and scheduling needs a reserved bed. High-risk + planned c_section also needs an early-confirmed OR time.

---

### Q12: Insurance Mix of Current Admissions

**Business context:**
**The Finance Analyst's payer-mix view.** US healthcare is **sensitive to insurance type**: Medicaid reimburses slowly but in volume, commercial pays more per claim but needs more documentation, self_pay requires upfront deposits. This query tells finance what the weekend billing structure will roughly look like. The attending may also use it during the demo — because Medicaid patients often have different prenatal-visit cadence.

**Category:** Aggregation
**Difficulty:** Basic
**Business Role:** Finance Analyst

```sql
-- Current admissions by insurance_type + high-risk count
SELECT
    p.insurance_type,
    COUNT(*) AS patient_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) AS percentage,
    SUM(CASE WHEN ob.risk_level = 'high' THEN 1 ELSE 0 END) AS high_risk_count
FROM admission a
JOIN patient p ON a.patient_id = p.patient_id
JOIN ob_profile ob ON a.ob_id = ob.ob_id
WHERE a.status != 'discharged'
GROUP BY p.insurance_type
ORDER BY patient_count DESC;
```

**Expected output:**
3 rows (`commercial` / `Medicaid` / `self_pay`). The current-admissions ratio matches the overall patient pool (~55/35/10). If `high_risk_count` is disproportionately high in Medicaid, Finance will discuss with the clinical team whether extra case management is needed.

---

### Q13: Labor Duration Analysis (by Parity + Delivery Method)

**Business context:**
**A clinical efficiency metric for the Quality Analyst.** Classic clinical knowledge: **first-time moms (P0)** average 12-18 hours of labor; **experienced moms (P≥1)** average 6-8 hours. If data over some period deviates significantly, the clinical pathway may have an issue (e.g., premature induction lengthening labor). The POC uses this query to show that AI can do **multidimensional grouped aggregation** — two dimensions: para + planned_delivery_method.

**Category:** CTE
**Difficulty:** Advanced
**Business Role:** Quality Analyst

```sql
-- Labor duration for delivered admissions (first labor_progress → delivery_time)
-- Grouped by (primipara / multipara) × actual delivery method
WITH labor_times AS (
    SELECT
        a.admission_id,
        MIN(lp.recorded_at) AS labor_start,
        a.delivery_time,
        ob.para,
        a.delivery_method_actual
    FROM admission a
    JOIN labor_progress lp ON a.admission_id = lp.admission_id
    JOIN ob_profile ob ON a.ob_id = ob.ob_id
    WHERE a.delivery_time IS NOT NULL
    GROUP BY a.admission_id
)
SELECT
    CASE WHEN lt.para = 0 THEN 'First-time mom (primipara)'
         ELSE 'Experienced mom (multipara)' END AS parity,
    lt.delivery_method_actual,
    COUNT(*) AS deliveries,
    ROUND(AVG((julianday(lt.delivery_time) - julianday(lt.labor_start)) * 24), 1) AS avg_labor_hours,
    ROUND(MIN((julianday(lt.delivery_time) - julianday(lt.labor_start)) * 24), 1) AS min_labor_hours,
    ROUND(MAX((julianday(lt.delivery_time) - julianday(lt.labor_start)) * 24), 1) AS max_labor_hours
FROM labor_times lt
GROUP BY
    CASE WHEN lt.para = 0 THEN 'First-time mom (primipara)'
         ELSE 'Experienced mom (multipara)' END,
    lt.delivery_method_actual;
```

**Expected output:**
~3-5 rows. We measure with **actual** delivery method (`delivery_method_actual`) rather than planned, so "planned vaginal that turned into an emergency C-section" doesn't get miscounted as vaginal.

> ⚠️ **About labor-duration magnitudes:** The "12-18h for first-time, 6-8h for experienced" numbers in the business context above are **real clinical norms**, but in this POC labor duration = `delivery_time − MIN(recorded_at)`, where both timestamps are driven by per-admission **scenario parameters** (`hours_ago` / `delivered_hours_ago`) — **with no causal relationship to `para`**. So in this ~500-row sandbox, all groups land around ~5-8h and **don't** reproduce the textbook primipara/multipara gap. That's the inevitable result of **a small sample + scenario-driven generation**, not a query bug — the value of this query is to demonstrate that **the schema supports multidimensional grouping by para × delivery method**, and the statistical pattern will appear once it's hooked up to a real EMR.

> Note: this query uses INNER JOIN on `labor_progress`, so **purely scheduled C-sections (not yet in labor, no exam record) won't appear** — e.g., this dataset's idx13 "C-section scheduled tomorrow" is still admitted and has no labor_progress yet, so it's not counted. Only deliveries that actually went through labor are measured. This is an intentional choice (labor duration only makes sense for births that involved labor).

---

### Q14: Shift Roster Coverage Report

**Business context:**
**Used by both Demo scenario 1 (Handover) and scenario 5 (Order Scheduling).** The nurse manager needs to confirm: are all the upcoming 3 days' shifts **fully staffed**? Are any shifts missing an anesthesiologist? If a C-section is scheduled tomorrow at 09:00 but no anesthesiologist is on day shift that day, the POC must catch that **resource gap**.

**Category:** Join
**Difficulty:** Intermediate
**Business Role:** Nurse Manager

```sql
-- Roster + headcount by role per shift
SELECT
    s.shift_date,
    s.shift_type,
    GROUP_CONCAT(DISTINCT CASE WHEN p.role = 'attending' THEN p.name END) AS attendings,
    GROUP_CONCAT(DISTINCT CASE WHEN p.role = 'nurse' THEN p.name END) AS nurses,
    GROUP_CONCAT(DISTINCT CASE WHEN p.role = 'anesthesiologist' THEN p.name END) AS anesthesiologists,
    COUNT(DISTINCT CASE WHEN p.role = 'attending' THEN p.provider_id END) AS attending_count,
    COUNT(DISTINCT CASE WHEN p.role = 'nurse' THEN p.provider_id END) AS nurse_count
FROM shift s
JOIN provider p ON s.provider_id = p.provider_id
GROUP BY s.shift_date, s.shift_type
ORDER BY s.shift_date, s.shift_type;
```

**Expected output:**
6 rows (3 days × 2 shifts/day). `attending_count ≥ 1` is required for the shift to be valid; standard nurse_count is 3 (day) / 2 (night). If the anesthesiologist column comes back NULL, that shift has no anesthesiologist — any c_section / epidural on that shift gets flagged red.

> Note: This snapshot is **fully staffed for every shift** (including 1 anesthesiologist), so there's no "no anesthesiologist" example here — that's intentional for the POC. The query is demonstrating the **ability to detect resource gaps (the schema supports it)**; in a real-world roster, any missing slot will show up immediately as a NULL column.

---

### Q15: Complications Distribution

**Business context:**
**The Clinical Director's patient-mix profile.** The hospital-wide complication mix drives **staffing** (e.g., a high rate of gestational diabetes → need a nutrition consult), **medication stocking** (e.g., lots of preeclampsia → stock more magnesium sulfate), and **collaboration cadence with MFM**. This query uses LIKE pattern matching against the JSON field to extract frequencies — POC SQLite has limited JSON support, so this is the workaround.

**Category:** Aggregation
**Difficulty:** Intermediate
**Business Role:** Clinical Director

```sql
-- Complication frequency (LIKE matching against the JSON field)
WITH complication_list AS (
    SELECT
        ob.ob_id,
        ob.patient_id,
        REPLACE(REPLACE(REPLACE(ob.complications, '["', ''), '"]', ''), '", "', '|') AS complications_clean
    FROM ob_profile ob
    WHERE ob.complications IS NOT NULL AND ob.complications != 'null'
)
SELECT 'Gestational diabetes' AS complication,
       COUNT(CASE WHEN complications_clean LIKE '%Gestational diabetes%' THEN 1 END) AS count
FROM complication_list
UNION ALL
SELECT 'Gestational hypertension',
       COUNT(CASE WHEN complications_clean LIKE '%Gestational hypertension%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Preeclampsia',
       COUNT(CASE WHEN complications_clean LIKE '%Preeclampsia%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Placenta previa',
       COUNT(CASE WHEN complications_clean LIKE '%Placenta previa%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Oligohydramnios',
       COUNT(CASE WHEN complications_clean LIKE '%Oligohydramnios%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Polyhydramnios',
       COUNT(CASE WHEN complications_clean LIKE '%Polyhydramnios%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Intrauterine growth restriction',
       COUNT(CASE WHEN complications_clean LIKE '%Intrauterine growth restriction%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Previous cesarean section',
       COUNT(CASE WHEN complications_clean LIKE '%Previous cesarean section%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Advanced maternal age',
       COUNT(CASE WHEN complications_clean LIKE '%Advanced maternal age%' THEN 1 END)
FROM complication_list
UNION ALL
SELECT 'Anemia',
       COUNT(CASE WHEN complications_clean LIKE '%Anemia%' THEN 1 END)
FROM complication_list
ORDER BY count DESC;
```

**Expected output:**
10 rows (covering all 10 complications from §4.2, sorted by frequency descending). Gestational hypertension / Preeclampsia / Anemia tend to come out near the top because they're planted onto high-risk admissions; the rest follow random sampling. Covering **all 10** is what lets the Clinical Director make undistorted training-priority and procurement decisions (the previous version counted only 5, missing half).

> Note: production would use PostgreSQL JSONB or `jsonb_array_elements`; LIKE is the pragmatic choice under SQLite constraints.

---

### Q16: Patients With the Latest Abnormal Vitals

**Business context:**
**The clinical nurse's view of Demo scenario 4.** Before rounding, the Clinical Nurse looks at the dashboard and asks: "Who's got an abnormal vital **on this round**?" This query takes the **latest** vital_sign per active admission, returns only patients hitting any threshold, and sorts by severity. The nurse uses it to plan the rounding order.

**Category:** Window Function + Filter
**Difficulty:** Intermediate
**Business Role:** Clinical Nurse

```sql
-- Latest vital_sign per admission + anomaly tag
WITH recent_vitals AS (
    SELECT
        vs.*,
        ROW_NUMBER() OVER (PARTITION BY vs.admission_id ORDER BY vs.recorded_at DESC) AS rn
    FROM vital_sign vs
)
SELECT
    p.name AS patient_name,
    r.room_number,
    rv.recorded_at,
    rv.bp_systolic || '/' || rv.bp_diastolic AS blood_pressure,
    rv.fetal_heart_rate AS fhr,
    rv.temperature,
    CASE
        WHEN rv.bp_systolic >= 160 OR rv.bp_diastolic >= 110 THEN 'BP-CRITICAL'
        WHEN rv.bp_systolic >= 140 OR rv.bp_diastolic >= 90 THEN 'BP-HIGH'
        WHEN rv.fetal_heart_rate < 110 OR rv.fetal_heart_rate > 160 THEN 'FHR-ABNORMAL'
        WHEN rv.temperature >= 100.4 THEN 'FEVER'
        ELSE 'Normal'
    END AS concern
FROM recent_vitals rv
JOIN admission a ON rv.admission_id = a.admission_id
JOIN patient p ON a.patient_id = p.patient_id
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE rv.rn = 1
    AND a.status != 'discharged'
    AND (rv.bp_systolic >= 140 OR rv.bp_diastolic >= 90
         OR rv.fetal_heart_rate < 110 OR rv.fetal_heart_rate > 160
         OR rv.temperature >= 100.4)
ORDER BY
    CASE
        WHEN rv.bp_systolic >= 160 THEN 1
        WHEN rv.bp_systolic >= 140 THEN 2
        ELSE 3
    END;
```

**Expected output:**
~1-3 rows. The planted BP-HIGH patient in this dataset reliably appears. Any critical row that shows up must be escalated to the attending immediately.

---

### Q17: LOS Prediction Accuracy (Predicted vs Actual)

**Business context:**
**One of the numbers the customer cares about most in the POC**: "How big is your AI's LOS prediction error, really?" The Quality Analyst answers directly from this query: average error 6 hours? Usable. Average 24 hours? Back to tuning. This query computes predicted-vs-actual deviation for **discharged** admissions (those with `actual_discharge_time`).

**Category:** CTE
**Difficulty:** Advanced
**Business Role:** Quality Analyst

```sql
-- Predicted vs actual post-delivery LOS deviation (discharged admissions only; both measured from delivery_time)
WITH los_comparison AS (
    SELECT
        a.admission_id,
        a.delivery_method_actual,
        a.predicted_los_hours,
        ROUND((julianday(a.actual_discharge_time) - julianday(a.delivery_time)) * 24, 1) AS actual_postpartum_los_hours
    FROM admission a
    WHERE a.actual_discharge_time IS NOT NULL
        AND a.predicted_los_hours IS NOT NULL
        AND a.delivery_time IS NOT NULL
)
SELECT
    delivery_method_actual,
    COUNT(*) AS cases,
    ROUND(AVG(predicted_los_hours), 1) AS avg_predicted,
    ROUND(AVG(actual_postpartum_los_hours), 1) AS avg_actual,
    ROUND(AVG(actual_postpartum_los_hours - predicted_los_hours), 1) AS avg_variance,
    ROUND(AVG(ABS(actual_postpartum_los_hours - predicted_los_hours)), 1) AS avg_abs_error,
    SUM(CASE WHEN ABS(actual_postpartum_los_hours - predicted_los_hours) <= 12 THEN 1 ELSE 0 END) AS within_12hrs
FROM los_comparison
GROUP BY delivery_method_actual;
```

**Expected output:**
Returns **1 row** (the snapshot has 1 discharged c_section: actual post-delivery LOS ≈ 84h vs predicted 72-96h, so `avg_abs_error` is small and `within_12hrs = 1`). **Prediction and actual now use the same aperture** (both post-delivery duration measured from `delivery_time`) — unlike the old version, which compared "total duration (admit → discharge)" with "post-delivery prediction," producing a baseline mismatch and returning 0 rows whenever `actual_discharge_time` was all NULL. POC-phase discharged samples are still small (only 1 row); a statistically valid accuracy report needs real deployment to accumulate sample size.

> POC talking point: "Sample is small now, but the schema and query are ready, the apertures are aligned — 2 weeks after go-live we can run a statistically valid accuracy report."

---

### Q18: Multiple-Gestation Tracking + NICU Capacity

**Business context:**
**The MFM (Maternal-Fetal Medicine) Specialist's specialty view.** Twins and triplets get the highest level of OB attention — preterm rate is 60%+, and you must confirm **NICU beds are simultaneously available** before sending mom to the OR. This query joins two things at once: the full multiple-gestation roster + real-time NICU capacity. It's also the demo 4 proof that the AI can read **across tables**.

**Category:** Join + Subquery
**Difficulty:** Intermediate
**Business Role:** MFM Specialist

```sql
-- All multiple gestations + current NICU available beds (as scalar subquery)
SELECT
    p.name AS patient_name,
    ob.fetus_count,
    ob.gestational_weeks,
    ob.risk_level,
    ob.planned_delivery_method,
    a.status AS admission_status,
    r.room_number,
    ob.complications,
    (SELECT COUNT(*) FROM bed b2
     JOIN room r2 ON b2.room_id = r2.room_id
     WHERE r2.room_type = 'nicu' AND b2.status = 'available') AS nicu_beds_available
FROM ob_profile ob
JOIN patient p ON ob.patient_id = p.patient_id
LEFT JOIN admission a ON ob.ob_id = a.ob_id AND a.status != 'discharged'
LEFT JOIN bed b ON a.current_bed_id = b.bed_id
LEFT JOIN room r ON b.room_id = r.room_id
WHERE ob.fetus_count > 1
ORDER BY ob.gestational_weeks ASC;
```

**Expected output:**
~2-4 rows (with a ~3.5% multiples rate + 1 deterministically planted 34.2-week twins (idx4), 50 moms produce 2-4 multiple gestations). `nicu_beds_available` is the real-time NICU capacity; in this snapshot all 8 NICU beds are empty (the mom herself doesn't go to NICU, and this POC has no newborn entity), so it always returns 8 — at demo time this means "twins can safely go to OR." In real deployment, if NICU is full (= 0) and a 34-week twin pregnancy is in_labor, MFM will immediately coordinate transfer out.

---

### Q19: Order Completion Rate by Type

**Business context:**
**A follow-up view for Demo scenario 5.** The Operations Analyst cares about: how many lab_tests actually completed at scheduled_time? How many c_sections were scheduled then cancelled (an overbook signal)? High cancellation = poor scheduling quality; sitting in scheduled forever = execution bottleneck.

**Category:** Aggregation
**Difficulty:** Intermediate
**Business Role:** Operations Analyst

```sql
-- Status breakdown by order_type + completion rate
SELECT
    order_type,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
    SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress,
    SUM(CASE WHEN status = 'scheduled' THEN 1 ELSE 0 END) AS scheduled,
    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled,
    ROUND(
        SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*),
        1
    ) AS completion_rate
FROM medical_order
GROUP BY order_type
ORDER BY total_orders DESC;
```

**Expected output:**
~3-4 rows (this dataset has about **20** orders total, mostly lab_test ~14 + epidural ~4, plus 1 c_section / 1 induction for tomorrow). lab_test rows are mostly `completed`; epidural is `completed` / `in_progress`; c_section / induction stay in `scheduled` (execution time hasn't arrived — not a problem, it's a planted plot device).

---

### Q20: Admission Timing Distribution (Day-of-Week × Shift)

**Business context:**
**The Capacity Planner's long-horizon staffing view.** OB-spontaneous-admission times are **non-random** — empirically, more admissions overnight (women only leave for the hospital once contractions become regular), and the weekday vs weekend mix differs too. The planner uses this query to **optimize the next 3 months of nurse staffing**: if Tuesday night brings the most admissions, add a nurse to that shift.

**Category:** Date Analysis
**Difficulty:** Intermediate
**Business Role:** Capacity Planner

```sql
-- Admissions bucketed by day-of-week + shift period
SELECT
    CASE CAST(strftime('%w', admit_time) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS day_of_week,
    CASE
        WHEN CAST(strftime('%H', admit_time) AS INTEGER) BETWEEN 7 AND 14 THEN 'Day Shift (7AM-3PM)'
        WHEN CAST(strftime('%H', admit_time) AS INTEGER) BETWEEN 15 AND 22 THEN 'Evening (3PM-11PM)'
        ELSE 'Night Shift (11PM-7AM)'
    END AS shift_period,
    COUNT(*) AS admission_count,
    ROUND(AVG(CASE WHEN ob.risk_level = 'high' THEN 1.0 ELSE 0.0 END) * 100, 1) AS high_risk_pct
FROM admission a
JOIN ob_profile ob ON a.ob_id = ob.ob_id
GROUP BY day_of_week, shift_period
ORDER BY
    CAST(strftime('%w', admit_time) AS INTEGER),
    CASE shift_period
        WHEN 'Day Shift (7AM-3PM)' THEN 1
        WHEN 'Evening (3PM-11PM)' THEN 2
        ELSE 3
    END;
```

**Expected output:**
~6-9 rows (this dataset covers only 3 days; you'd need 3-6 months in real deployment for statistically meaningful results). At the POC stage this query is mostly **showing the schema supports this kind of analysis** rather than producing conclusions — it's a "hook for the future" to show the customer.

> Note: this query buckets the day into 3 periods (Day 7-14 / Evening 15-22 / Night otherwise), which is **the capacity-planning analytical view**. That's different from the operational **2-shift schedule** (day 07-19 / night 19-07, see ER §4.6). Having both is intentional: staffing uses 2 shifts, capacity analysis uses a finer 3-segment split so we can surface evening peaks.

---

## Category Summary

| Category | Count | Query # |
|------|------|---------|
| Aggregation | 6 | Q1, Q8, Q9, Q12, Q15, Q19 |
| Join | 6 | Q2, Q3, Q4, Q6, Q14, Q18 |
| Window Function | 3 | Q5, Q7, Q16 |
| Date / Time Analysis | 2 | Q11, Q20 |
| CTE / Subquery | 3 | Q10, Q13, Q17 |

## Business Role Coverage

| Role | Count | Query # |
|------|------|---------|
| Charge Nurse | 4 | Q1, Q2, Q5, Q6 |
| Attending Physician | 2 | Q3, Q7 |
| Clinical Nurse | 1 | Q16 |
| Department Manager / Nurse Manager | 2 | Q8, Q14 |
| OR Coordinator | 1 | Q4 |
| Quality Analyst | 3 | Q9, Q13, Q17 |
| Operations Manager / Analyst | 2 | Q10, Q19 |
| Scheduling Coordinator | 1 | Q11 |
| Finance Analyst | 1 | Q12 |
| Clinical Director | 1 | Q15 |
| MFM Specialist | 1 | Q18 |
| Capacity Planner | 1 | Q20 |

## Difficulty Distribution

| Difficulty | Count | Share |
|------|------|------|
| Basic | 6 | 30% |
| Intermediate | 11 | 55% |
| Advanced | 3 | 15% |

---

## Expected Conversation Flow on POC Demo Day

> This is the vendor's demo-script skeleton. Listing it makes the mapping between SQL and demo clearer.

| Time | Nurse's natural-language question (actual demo line) | Query the AI calls |
|------|---------------------------|--------------|
| 07:05 | "Show me where everyone is right now." | Q1 |
| 07:08 | "Any beds open in labor?" | Q2 |
| 07:11 | "Who's about to deliver?" | Q5 |
| 07:14 | "Any alerts I should know about?" | Q6 |
| 07:18 | "Pull up the high-risk patient list for rounds." | Q3 |
| 07:22 | "What's Emily's BP doing — is it really trending up?" | Q7 |
| 07:30 | "OK, who delivers today? Any C-sections scheduled?" | Q4 |
| 07:35 | "Anesthesiology is on for the 9 AM C-section, right?" | Q14 |
| 09:45 | "Sarah delivered at 7:50 — when will she be ready to go home?" | Q9, Q17 (baseline comparison) |

---

## Notes

1. **Date functions**: all use SQLite's `julianday()`; on PostgreSQL switch to `EXTRACT(EPOCH FROM ...) / 86400`.
2. **JSON parsing**: LIKE workaround because the POC is on SQLite. Production uses PostgreSQL JSONB operators.
3. **`datetime('now')` replaced by a fixed reference time**: makes the demo reproducible; switch back to `'now'` for real deployment.
4. **Index hint**: this dataset is ~500 rows — no indexes needed. In production, at minimum index `admission(status, admit_time)`, `vital_sign(admission_id, recorded_at)`, `labor_progress(admission_id, recorded_at)`.
5. **POC acceptance**: on demo day, the vendor doesn't need the nurses to see SQL — they ask in natural language, and the AI agent calls these queries behind the scenes. This doc exists so the customer's IT team can **audit afterwards**: every AI answer should map to actual data in the schema.
