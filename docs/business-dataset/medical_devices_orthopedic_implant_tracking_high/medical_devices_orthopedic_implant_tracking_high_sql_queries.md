# Medical Devices — Orthopedic Implant Tracking SQL Queries Reference

> **System of record:** MidAtlantic Orthopedic Health Network (MAOHN) implant registry.
> **Vantage point:** Hospital-side; every cost framing is from MAOHN's perspective, every recall framing is from MAOHN's patient-safety response perspective.

---

## How to Read This Document

Each query addresses a real question asked by an identifiable MAOHN role. Where the question can be asked in two slightly different ways (e.g. "rate per implant" vs "rate per surgery"), this document picks **one canonical definition** and uses it consistently.

**Canonical definitions used throughout:**

| Metric | Canonical definition | Why |
|---|---|---|
| **Adverse event rate** | Events per 100 **surgeries** (not per implant) | A multi-implant procedure that produces one event should count as one affected case |
| **"Affected by recall"** | An implanted unit whose `lot_id` matches a lot-scoped recall, **OR** whose `product_id` matches a product-wide recall (where `recall.lot_id IS NULL`) | Both scopes are real; SQL must handle both |
| **Implant cost** | `pricing_history.contracted_price_usd` valid at the unit's `received_date` (point-in-time price) | MSRP is misleading because contracts vary |
| **"Used"** | The unit appears in `surgery_implant` | The silver `inventory.status = 'Used'` is derived from this, so the two agree |
| **Lot quality status** | The lot's most recent `quality_test_event` with `result IN ('Pass', 'Fail')` | A `Conditional` event is not a final disposition |

**Gold-layer views** (queries 18–20) are pre-defined `CREATE VIEW` statements that wrap common joins/derivations. Source-of-truth raw events still drive everything; the views are convenience.

---

## Query Index

| # | Title | Business Role | Category | Difficulty |
|---|---|---|---|---|
| 1 | Total implant usage by product category | Executive | Aggregation + Join | Basic |
| 2 | Patients with implants from active recalls (lot-scoped OR product-wide) | Manager | Multi-table Join | Advanced |
| 3 | Surgeon performance rankings by volume | Manager | Window Function | Intermediate |
| 4 | Adverse event rate by manufacturer | Analyst | Aggregation + Join | Intermediate |
| 5 | Expiring available inventory (next 90 days) | Operations | Date Range | Basic |
| 6 | High-cost products pending FDA approval | Regulatory | Join + Aggregation | Intermediate |
| 7 | Month-over-month surgery volume (last 12 months) | Executive | Window + Date | Intermediate |
| 8 | Patients affected by Class I recalls (full lookup) | Operations | Multi-table Join + CASE | Advanced |
| 9 | Inventory turnover by hospital | Analyst | Aggregation + Join | Intermediate |
| 10 | GPO contract price compliance audit | Finance | CTE + Join | Advanced |
| 11 | Unacknowledged recall notifications past SLA | Operations | Date Filter + CASE | Intermediate |
| 12 | Average surgery duration by procedure type | Analyst | Aggregation + GROUP BY | Basic |
| 13 | Lots whose latest quality test failed | Manager | CTE + Window | Advanced |
| 14 | Comprehensive adverse event report with implant traceability | Analyst | Multi-table Join | Advanced |
| 15 | Surgeons with highest adverse event rates (volume-controlled) | Manager | CTE + Window Function | Advanced |
| 16 | Inventory status distribution by hospital and location | Operations | Aggregation + GROUP BY | Basic |
| 17 | FDA submission approval rate by submission type | Regulatory | Conditional Aggregation | Intermediate |
| 18 | Annual implant cost by hospital (uses `v_hospital_monthly_implant_cost` gold view) | Finance | View + Aggregation | Intermediate |
| 19 | Recall response SLA compliance (uses `v_recall_response_sla` gold view) | Manager | View + CTE | Advanced |
| 20 | Patient revision rate within 2 years | Analyst | CTE + Self-join | Advanced |

---

## Queries

### Query 1: Total Implant Usage by Product Category

**Business Context:**
The MAOHN Chief Medical Officer reviews quarterly utilization across the 12 hospitals to identify which orthopedic product categories drive the most volume. The output supports purchasing committee discussions about which vendor relationships warrant strategic investment. A category at 35% of volume justifies premium service-level commitments from that vendor.

**Category:** Aggregation + Join
**Difficulty:** Basic
**Business Role:** Executive

```sql
-- Count implants used per category, with percentage of network-wide total.
-- Denominator is the count of joined rows (FK-trimmed) so percentages always sum to 100.
WITH used AS (
    SELECT ic.id AS category_id, ic.name AS category_name, si.id AS si_id
    FROM implant_category ic
    JOIN implant_product ip ON ic.id = ip.category_id
    JOIN implant_lot il ON ip.id = il.product_id
    JOIN inventory i ON il.id = i.lot_id
    JOIN surgery_implant si ON i.id = si.inventory_id
)
SELECT
    category_name,
    COUNT(si_id) AS total_implants_used,
    ROUND(COUNT(si_id) * 100.0 / (SELECT COUNT(*) FROM used), 2) AS percentage_of_total
FROM used
GROUP BY category_id, category_name
ORDER BY total_implants_used DESC;
```

**Expected result:** Ranked category list with usage count and share of total. Typical signal: 1–2 categories carry 50%+ of volume and dominate spend.

---

### Query 2: Patients with Implants From Active Recalls (Lot-scoped OR Product-wide)

**Business Context:**
MAOHN's Risk Management Director must produce, on demand, the full list of patients who received implants currently under active recall — including recalls that pulled a single bad lot AND recalls that pulled an entire product line. Missing the product-wide bucket has resulted in regulatory findings at peer hospitals; missing the lot bucket misses the most surgically actionable cases. The query must handle both scopes correctly.

**Category:** Multi-table Join
**Difficulty:** Advanced
**Business Role:** Manager

```sql
-- A unit is "affected" when EITHER the recall is lot-scoped AND inventory.lot_id matches,
-- OR the recall is product-wide (recall.lot_id IS NULL) AND inventory's product matches.
-- The corrected join below enforces that scope precisely.
SELECT
    r.recall_number,
    r.recall_class,
    r.recall_reason,
    p.mrn,
    p.first_name || ' ' || p.last_name AS patient_name,
    ip.product_name,
    il.lot_number,
    s.surgery_date,
    h.name AS hospital_name,
    CASE
        WHEN rn.id IS NULL THEN 'NOT NOTIFIED'
        WHEN rn.acknowledgment_date IS NULL THEN 'NOTIFIED - NO ACK'
        ELSE 'ACKNOWLEDGED'
    END AS notification_status
FROM recall r
JOIN implant_product ip ON r.product_id = ip.id
JOIN implant_lot il
    ON (r.lot_id = il.id)                                  -- lot-scoped recall
    OR (r.lot_id IS NULL AND il.product_id = r.product_id) -- product-wide recall
JOIN inventory i ON il.id = i.lot_id
JOIN surgery_implant si ON i.id = si.inventory_id
JOIN surgery s ON si.surgery_id = s.id
JOIN patient p ON s.patient_id = p.id
JOIN hospital h ON s.hospital_id = h.id
LEFT JOIN recall_notification rn
    ON r.id = rn.recall_id AND si.id = rn.surgery_implant_id
WHERE r.status = 'Active'
ORDER BY r.recall_class, p.last_name;
```

**Expected result:** One row per (recall × affected implanted unit). Class I rows are the urgent action items. `NOT NOTIFIED` rows trigger immediate outreach.

---

### Query 3: Surgeon Performance Rankings by Volume

**Business Context:**
The Hospital Operations Director ranks surgeons by total case volume to inform OR block-time allocation and recruitment retention. Specialty-level ranks isolate the high-volume specialist from the merely-busy generalist.

**Category:** Window Function
**Difficulty:** Intermediate
**Business Role:** Manager

```sql
SELECT
    s.first_name || ' ' || s.last_name AS surgeon_name,
    s.specialty,
    COUNT(surg.id) AS total_surgeries,
    ROUND(AVG(surg.duration_minutes), 1) AS avg_duration_minutes,
    RANK()       OVER (ORDER BY COUNT(surg.id) DESC) AS overall_rank,
    DENSE_RANK() OVER (PARTITION BY s.specialty ORDER BY COUNT(surg.id) DESC) AS specialty_rank
FROM surgeon s
JOIN surgery surg ON s.id = surg.surgeon_id
GROUP BY s.id, s.first_name, s.last_name, s.specialty
ORDER BY total_surgeries DESC
LIMIT 20;
```

**Expected result:** Top 20 surgeons by volume with specialty-relative rank. Mentor candidates emerge as high-volume + short avg duration.

---

### Query 4: Adverse Event Rate by Manufacturer

**Business Context:**
The Clinical Quality Director computes adverse event rate **per 100 surgeries** (the canonical definition) for each manufacturer, restricted to manufacturers with at least 10 surgeries' worth of implants in the data so the rate is statistically meaningful. The rate informs vendor scorecards.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
-- Per the canonical definition, an "event rate" is per SURGERY, not per implant.
-- One adverse event on any implant in a multi-implant surgery counts the surgery once.
WITH manufacturer_surgeries AS (
    SELECT
        m.id AS manufacturer_id,
        m.name AS manufacturer_name,
        m.country,
        si.surgery_id,
        COUNT(ae.id) AS events_on_this_surgery_for_this_mfr
    FROM manufacturer m
    JOIN implant_product ip ON m.id = ip.manufacturer_id
    JOIN implant_lot il ON ip.id = il.product_id
    JOIN inventory i ON il.id = i.lot_id
    JOIN surgery_implant si ON i.id = si.inventory_id
    LEFT JOIN adverse_event ae ON si.id = ae.surgery_implant_id
    GROUP BY m.id, m.name, m.country, si.surgery_id
)
SELECT
    manufacturer_name,
    country,
    COUNT(DISTINCT surgery_id) AS total_surgeries,
    SUM(CASE WHEN events_on_this_surgery_for_this_mfr > 0 THEN 1 ELSE 0 END) AS surgeries_with_event,
    ROUND(
        SUM(CASE WHEN events_on_this_surgery_for_this_mfr > 0 THEN 1 ELSE 0 END) * 100.0
        / COUNT(DISTINCT surgery_id),
        2
    ) AS adverse_event_rate_per_100_surgeries
FROM manufacturer_surgeries
GROUP BY manufacturer_id, manufacturer_name, country
HAVING COUNT(DISTINCT surgery_id) >= 10
ORDER BY adverse_event_rate_per_100_surgeries DESC;
```

**Expected result:** Manufacturers with elevated rates surface at the top, triggering quality reviews and contract renegotiation conversations.

---

### Query 5: Expiring Available Inventory (Next 90 Days)

**Business Context:**
A Supply Chain Analyst runs this daily to identify high-cost units that risk expiring on the shelf. The `unit_cost` is sourced from the **point-in-time `pricing_history`** record valid on the unit's `received_date`, not a fixed catalog price — this matches what the unit actually cost MAOHN.

**Category:** Date Range + Join
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
-- Pull units in 'Available' state whose lot expires within 90 days.
-- Cost is the contracted price effective when the unit was received.
SELECT
    i.serial_number,
    ip.product_name,
    m.name AS manufacturer,
    il.lot_number,
    il.expiration_date,
    CAST(JULIANDAY(il.expiration_date) - JULIANDAY('now') AS INTEGER) AS days_until_expiration,
    i.location,
    h.name AS hospital,
    ph.contracted_price_usd AS unit_cost_at_receipt,
    i.is_consignment
FROM inventory i
JOIN implant_lot il ON i.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
JOIN manufacturer m ON ip.manufacturer_id = m.id
JOIN hospital h ON i.hospital_id = h.id
LEFT JOIN pricing_history ph
    ON ph.product_id = ip.id
   AND ph.manufacturer_id = m.id
   AND ph.effective_date <= i.received_date
   AND (ph.end_date IS NULL OR ph.end_date > i.received_date)
WHERE i.status = 'Available'
  AND il.expiration_date BETWEEN DATE('now') AND DATE('now', '+90 days')
ORDER BY il.expiration_date ASC, ph.contracted_price_usd DESC;
```

**Expected result:** Units sorted by urgency and value. Consignment units (where `is_consignment = TRUE`) are less financially painful — vendor retains the loss.

---

### Query 6: High-Cost Products Pending FDA Approval

**Business Context:**
MAOHN's Regulatory Affairs lead tracks vendor products in active FDA review to anticipate when new high-cost technologies will become available for inclusion in the formulary. "High cost" is defined relative to the current contracted price.

**Category:** Join + Aggregation
**Difficulty:** Intermediate
**Business Role:** Regulatory

```sql
-- Note: "current price" is the SCD2 row with end_date IS NULL, which is the
-- shortcut for "as-of NOW". For point-in-time pricing as-of an arbitrary
-- date (e.g. a unit's received_date), see Q5/Q10/Q18 which use the full
-- effective_date <= D AND (end_date IS NULL OR end_date > D) predicate.
WITH current_price AS (
    SELECT
        product_id,
        manufacturer_id,
        contracted_price_usd
    FROM pricing_history
    WHERE end_date IS NULL
)
SELECT
    ip.product_name,
    ip.model_number,
    cp.contracted_price_usd AS current_contracted_price,
    m.name AS manufacturer,
    ic.name AS category,
    rs.submission_type,
    rs.submission_number,
    rs.submission_date,
    CAST(JULIANDAY('now') - JULIANDAY(rs.submission_date) AS INTEGER) AS days_in_review,
    rs.regulatory_body
FROM implant_product ip
JOIN manufacturer m ON ip.manufacturer_id = m.id
JOIN implant_category ic ON ip.category_id = ic.id
JOIN regulatory_submission rs ON ip.id = rs.product_id
LEFT JOIN current_price cp ON cp.product_id = ip.id AND cp.manufacturer_id = m.id
WHERE rs.status = 'Pending'
  AND cp.contracted_price_usd > 5000
ORDER BY cp.contracted_price_usd DESC, rs.submission_date ASC;
```

**Expected result:** High-value products in pending submissions, with days in review highlighting unusually slow reviews (>180 days for 510(k) is atypical).

---

### Query 7: Month-over-Month Surgery Volume (Last 12 Months)

**Business Context:**
The MAOHN COO needs a true rolling 12-month view to detect seasonal patterns or volume erosion. Earlier versions of this query forgot the date filter and returned all-time data; the version below is explicit.

**Category:** Window Function + Date Analysis
**Difficulty:** Intermediate
**Business Role:** Executive

```sql
WITH monthly AS (
    SELECT
        STRFTIME('%Y-%m', surgery_date) AS surgery_month,
        COUNT(*) AS surgery_count
    FROM surgery
    WHERE surgery_date >= DATE('now', '-12 months')
    GROUP BY STRFTIME('%Y-%m', surgery_date)
)
SELECT
    surgery_month,
    surgery_count,
    LAG(surgery_count) OVER (ORDER BY surgery_month) AS prev_month_count,
    surgery_count - LAG(surgery_count) OVER (ORDER BY surgery_month) AS volume_change,
    ROUND(
        (surgery_count - LAG(surgery_count) OVER (ORDER BY surgery_month)) * 100.0
        / NULLIF(LAG(surgery_count) OVER (ORDER BY surgery_month), 0),
        1
    ) AS percent_change
FROM monthly
ORDER BY surgery_month;
```

**Expected result:** 12 chronologically-ordered rows with deltas. Declines > 10% MoM warrant investigation; seasonal dips (December) inform staffing.

---

### Query 8: Patients Affected by Class I Recalls (Full Lookup)

**Business Context:**
A Class I recall notification arrives. The Chief Medical Officer needs every piece of information needed for immediate patient outreach in a single result set. Critically, this version **handles both lot-scoped and product-wide Class I recalls** — the earlier version silently excluded product-wide pulls, which are common for design defects.

**Category:** Multi-table Join + CASE
**Difficulty:** Advanced
**Business Role:** Operations

```sql
SELECT DISTINCT
    r.recall_number,
    r.recall_reason,
    p.mrn,
    p.first_name || ' ' || p.last_name AS patient_name,
    p.date_of_birth,
    CAST((JULIANDAY('now') - JULIANDAY(p.date_of_birth)) / 365.25 AS INTEGER) AS patient_age,
    ip.product_name,
    ip.model_number,
    i.serial_number,
    s.surgery_date,
    s.procedure_name,
    si.implant_site,
    surg.first_name || ' ' || surg.last_name AS surgeon_name,
    surg.phone AS surgeon_phone,
    h.name AS hospital_name,
    h.phone AS hospital_phone,
    COALESCE(p.insurance_provider, 'UNINSURED') AS insurance_status,
    CASE
        WHEN r.lot_id IS NULL THEN 'PRODUCT-WIDE'
        ELSE 'LOT-SCOPED'
    END AS recall_scope
FROM recall r
JOIN implant_product ip ON r.product_id = ip.id
JOIN implant_lot il
    ON (r.lot_id = il.id)
    OR (r.lot_id IS NULL AND il.product_id = r.product_id)
JOIN inventory i ON il.id = i.lot_id
JOIN surgery_implant si ON i.id = si.inventory_id
JOIN surgery s ON si.surgery_id = s.id
JOIN patient p ON s.patient_id = p.id
JOIN surgeon surg ON s.surgeon_id = surg.id
JOIN hospital h ON s.hospital_id = h.id
WHERE r.recall_class = 'Class I'
  AND r.status = 'Active'
ORDER BY s.surgery_date DESC;
```

**Expected result:** Patient-by-patient roster including a `recall_scope` flag that lets the recall coordinator triage product-wide pulls separately.

---

### Query 9: Inventory Turnover by Hospital

**Business Context:**
The Regional Supply Chain Director identifies hospitals tying up capital in slow-moving inventory. "Used" is derived from `inventory.status` (which is itself derived from `inventory_movement`), so the metric agrees with the audit trail.

**Category:** Aggregation + Join
**Difficulty:** Intermediate
**Business Role:** Analyst

```sql
WITH current_price AS (
    SELECT product_id, manufacturer_id, contracted_price_usd
    FROM pricing_history
    WHERE end_date IS NULL
)
SELECT
    h.name AS hospital_name,
    h.city,
    h.state,
    COUNT(*) AS total_inventory_units,
    SUM(CASE WHEN i.status = 'Available' THEN 1 ELSE 0 END) AS available_units,
    SUM(CASE WHEN i.status = 'Used' THEN 1 ELSE 0 END) AS used_units,
    ROUND(
        SUM(CASE WHEN i.status = 'Used' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1
    ) AS turnover_percentage,
    ROUND(
        SUM(CASE WHEN i.status = 'Available' AND NOT i.is_consignment
                 THEN cp.contracted_price_usd ELSE 0 END), 2
    ) AS capital_tied_up_usd
FROM hospital h
JOIN inventory i ON h.id = i.hospital_id
JOIN implant_lot il ON i.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
LEFT JOIN current_price cp ON cp.product_id = ip.id AND cp.manufacturer_id = ip.manufacturer_id
GROUP BY h.id, h.name, h.city, h.state
ORDER BY turnover_percentage ASC;
```

**Expected result:** Hospitals with low turnover + high tied-up capital are candidates for inventory redistribution. Consignment units are excluded from `capital_tied_up_usd` because MAOHN does not own them until use.

---

### Query 10: GPO Contract Price Compliance Audit

**Business Context:**
Procurement leadership checks whether MAOHN is actually paying the contracted price on its GPO purchases. The query compares the contracted price effective at receipt against an industry baseline (in real life this is MSRP from `list_price_usd`). A persistent overpay pattern triggers a vendor conversation.

**Category:** CTE + Join
**Difficulty:** Advanced
**Business Role:** Finance

```sql
WITH unit_at_receipt AS (
    SELECT
        i.id AS inventory_id,
        i.received_date,
        ip.id AS product_id,
        ip.product_name,
        m.name AS manufacturer,
        ph.contract_type,
        ph.list_price_usd,
        ph.contracted_price_usd,
        ROUND(
            (ph.list_price_usd - ph.contracted_price_usd) * 100.0
            / NULLIF(ph.list_price_usd, 0),
            1
        ) AS discount_pct
    FROM inventory i
    JOIN implant_lot il ON i.lot_id = il.id
    JOIN implant_product ip ON il.product_id = ip.id
    JOIN manufacturer m ON ip.manufacturer_id = m.id
    JOIN pricing_history ph
        ON ph.product_id = ip.id
       AND ph.manufacturer_id = m.id
       AND ph.effective_date <= i.received_date
       AND (ph.end_date IS NULL OR ph.end_date > i.received_date)
)
SELECT
    manufacturer,
    contract_type,
    COUNT(*) AS units_received,
    ROUND(AVG(list_price_usd), 2)        AS avg_list_price,
    ROUND(AVG(contracted_price_usd), 2)  AS avg_contracted_price,
    ROUND(AVG(discount_pct), 1)          AS avg_discount_pct,
    ROUND(SUM(list_price_usd - contracted_price_usd), 2) AS total_savings_vs_list
FROM unit_at_receipt
GROUP BY manufacturer, contract_type
ORDER BY total_savings_vs_list DESC;
```

**Expected result:** GPO contracts should show 10–30% discount vs list. Consignment shows 0% discount (the model has no in-line discount until use). Sub-5% GPO discounts flag underperforming contracts.

---

### Query 11: Unacknowledged Recall Notifications Past SLA

**Business Context:**
A Recall Coordinator monitors notifications sent but not yet acknowledged, comparing elapsed time to the FDA-aligned SLA per recall class (Class I: 3 days, Class II: 30 days, Class III: 60 days).

**Category:** Date Filter + CASE
**Difficulty:** Intermediate
**Business Role:** Operations

```sql
SELECT
    rn.id AS notification_id,
    r.recall_number,
    r.recall_class,
    r.recall_reason,
    rn.notification_date,
    CAST(JULIANDAY('now') - JULIANDAY(rn.notification_date) AS INTEGER) AS days_since_notification,
    CASE r.recall_class
        WHEN 'Class I' THEN 3
        WHEN 'Class II' THEN 30
        WHEN 'Class III' THEN 60
    END AS sla_days,
    rn.notified_party,
    rn.notification_method,
    p.mrn,
    p.first_name || ' ' || p.last_name AS patient_name,
    ip.product_name,
    h.name AS hospital_name
FROM recall_notification rn
JOIN recall r ON rn.recall_id = r.id
JOIN surgery_implant si ON rn.surgery_implant_id = si.id
JOIN surgery s ON si.surgery_id = s.id
JOIN patient p ON s.patient_id = p.id
JOIN hospital h ON s.hospital_id = h.id
JOIN inventory i ON si.inventory_id = i.id
JOIN implant_lot il ON i.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
WHERE rn.acknowledgment_date IS NULL
  AND r.status = 'Active'
  AND (JULIANDAY('now') - JULIANDAY(rn.notification_date)) > (
        CASE r.recall_class
            WHEN 'Class I' THEN 3
            WHEN 'Class II' THEN 30
            WHEN 'Class III' THEN 60
        END
      )
ORDER BY r.recall_class, days_since_notification DESC;
```

**Expected result:** Past-SLA rows surface for immediate escalation. Class I past 3 days is a regulatory finding waiting to happen.

---

### Query 12: Average Surgery Duration by Procedure Type

**Business Context:**
The OR Scheduling Manager calibrates block-time estimates against actual duration. High-variance procedures need wider buffers; low-variance procedures can be scheduled tightly.

**Category:** Aggregation + GROUP BY
**Difficulty:** Basic
**Business Role:** Analyst

```sql
SELECT
    procedure_name,
    procedure_code,
    COUNT(*) AS procedure_count,
    ROUND(AVG(duration_minutes), 1)          AS avg_duration_minutes,
    MIN(duration_minutes)                    AS min_duration,
    MAX(duration_minutes)                    AS max_duration,
    ROUND(AVG(duration_minutes) / 60.0, 1)   AS avg_duration_hours
FROM surgery
WHERE duration_minutes IS NOT NULL
GROUP BY procedure_code, procedure_name
HAVING COUNT(*) >= 5
ORDER BY procedure_count DESC;
```

**Expected result:** Average + range per CPT. A TKA at avg 135 min (range 90–210) supports a 2.5-hour scheduling block.

---

### Query 13: Lots Whose Latest Quality Test Failed

**Business Context:**
Quality Assurance verifies that lots whose **most recent definitive QC event** is a `Fail` did not slip into inventory. The check uses the raw `quality_test_event` log — `implant_lot.quality_test_passed` was removed precisely because a boolean cannot capture multi-stage QC.

**Category:** CTE + Window Function
**Difficulty:** Advanced
**Business Role:** Manager

```sql
-- "Lot quality status" = the result of the most recent Pass/Fail event (Conditional is not definitive).
WITH ranked AS (
    SELECT
        lot_id,
        result,
        test_date,
        ROW_NUMBER() OVER (
            PARTITION BY lot_id
            ORDER BY test_date DESC
        ) AS rn
    FROM quality_test_event
    WHERE result IN ('Pass', 'Fail')
),
failed_lots AS (
    SELECT lot_id FROM ranked WHERE rn = 1 AND result = 'Fail'
)
SELECT
    il.lot_number,
    ip.product_name,
    m.name AS manufacturer,
    il.manufacture_date,
    il.quantity_manufactured,
    COUNT(i.id) AS units_in_inventory,
    SUM(CASE WHEN i.status = 'Available' THEN 1 ELSE 0 END) AS available_units,
    SUM(CASE WHEN i.status = 'Used'      THEN 1 ELSE 0 END) AS used_units,
    GROUP_CONCAT(DISTINCT h.name) AS hospitals_affected
FROM failed_lots fl
JOIN implant_lot il ON fl.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
JOIN manufacturer m ON ip.manufacturer_id = m.id
LEFT JOIN inventory i ON il.id = i.lot_id
LEFT JOIN hospital h ON i.hospital_id = h.id
GROUP BY il.id, il.lot_number, ip.product_name, m.name,
         il.manufacture_date, il.quantity_manufactured
ORDER BY used_units DESC, available_units DESC;
```

**Expected result:** Ideally zero rows with `used_units > 0`. Any `Available` units on a failed lot must be quarantined immediately.

---

### Query 14: Comprehensive Adverse Event Report With Implant Traceability

**Business Context:**
The Clinical Quality Analyst prepares the quarterly FDA MAUDE review packet. Every adverse event row contains complete UDI-DI/UDI-PI traceability and clinical context.

**Category:** Multi-table Join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
SELECT
    ae.id AS event_id,
    ae.event_date,
    ae.event_type,
    ae.severity,
    ae.fda_mdr_number,
    p.mrn,
    -- patient_age is computed at SURGERY TIME (not 'now') so the value is stable
    -- and clinically meaningful even after the dataset ages.
    CAST((JULIANDAY(s.surgery_date) - JULIANDAY(p.date_of_birth)) / 365.25 AS INTEGER) AS patient_age,
    p.gender,
    p.allergies,
    s.surgery_date,
    CAST(JULIANDAY(ae.event_date) - JULIANDAY(s.surgery_date) AS INTEGER) AS days_post_surgery,
    s.procedure_name,
    s.surgery_type,
    si.implant_site,
    ip.product_name,
    ip.udi_di,
    i.udi_pi,
    ip.model_number,
    m.name AS manufacturer,
    ic.name AS implant_category,
    surg.first_name || ' ' || surg.last_name AS surgeon_name,
    surg.specialty,
    surg.years_experience,
    h.name AS hospital_name,
    ae.patient_outcome,
    ae.corrective_action,
    ae.reported_by,
    ae.reported_date
FROM adverse_event ae
JOIN surgery_implant si ON ae.surgery_implant_id = si.id
JOIN surgery s ON si.surgery_id = s.id
JOIN patient p ON s.patient_id = p.id
JOIN surgeon surg ON s.surgeon_id = surg.id
JOIN hospital h ON s.hospital_id = h.id
JOIN inventory i ON si.inventory_id = i.id
JOIN implant_lot il ON i.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
JOIN manufacturer m ON ip.manufacturer_id = m.id
JOIN implant_category ic ON ip.category_id = ic.id
ORDER BY ae.severity DESC, ae.event_date DESC;
```

**Expected result:** Per-event detail with full traceability. `days_post_surgery` is guaranteed positive because the generator enforces `event_date > implantation_timestamp`.

---

### Query 15: Surgeons With Highest Adverse Event Rates (Volume-Controlled)

**Business Context:**
The Medical Director's peer-review cycle uses the canonical **per-surgery** rate. A minimum case volume of 20 surgeries removes statistically meaningless outliers.

**Category:** CTE + Window Function
**Difficulty:** Advanced
**Business Role:** Manager

```sql
WITH per_surgery_events AS (
    -- One row per (surgeon, surgery) noting whether the surgery had any event.
    SELECT
        surg.id AS surgeon_id,
        s.id    AS surgery_id,
        MAX(CASE WHEN ae.id IS NOT NULL THEN 1 ELSE 0 END) AS had_event,
        MAX(CASE WHEN ae.severity IN ('Severe', 'Life-threatening') THEN 1 ELSE 0 END) AS had_serious_event
    FROM surgeon surg
    JOIN surgery s ON surg.id = s.surgeon_id
    JOIN surgery_implant si ON s.id = si.surgery_id
    LEFT JOIN adverse_event ae ON si.id = ae.surgery_implant_id
    GROUP BY surg.id, s.id
),
surgeon_metrics AS (
    -- GROUP BY lists every non-aggregate column from SELECT (strict-SQL safe).
    SELECT
        pse.surgeon_id,
        s.first_name,
        s.last_name,
        s.specialty,
        s.years_experience,
        COUNT(*)                AS total_surgeries,
        SUM(pse.had_event)      AS surgeries_with_event,
        SUM(pse.had_serious_event) AS surgeries_with_serious_event
    FROM per_surgery_events pse
    JOIN surgeon s ON pse.surgeon_id = s.id
    GROUP BY pse.surgeon_id, s.first_name, s.last_name, s.specialty, s.years_experience
    HAVING COUNT(*) >= 20
)
SELECT
    first_name || ' ' || last_name AS surgeon_name,
    specialty,
    years_experience,
    total_surgeries,
    surgeries_with_event,
    surgeries_with_serious_event,
    ROUND(surgeries_with_event * 100.0 / total_surgeries, 2)         AS adverse_event_rate,
    ROUND(surgeries_with_serious_event * 100.0 / total_surgeries, 2) AS serious_event_rate,
    RANK() OVER (ORDER BY surgeries_with_event * 100.0 / total_surgeries DESC) AS rate_rank
FROM surgeon_metrics
ORDER BY adverse_event_rate DESC
LIMIT 15;
```

**Expected result:** Surgeons ranked by per-surgery event rate. Outliers trigger peer review and additional training.

---

### Query 16: Inventory Status Distribution by Hospital and Location

**Business Context:**
The Materials Manager visualizes current inventory state by physical storage location. `Quarantined` units flag QA holds; `Expired` units flag waste cleanup needed.

**Category:** Aggregation + GROUP BY
**Difficulty:** Basic
**Business Role:** Operations

```sql
SELECT
    h.name AS hospital_name,
    COALESCE(i.location, 'NO LOCATION (terminal state)') AS storage_location,
    i.status,
    COUNT(*) AS unit_count
FROM inventory i
JOIN hospital h ON i.hospital_id = h.id
GROUP BY h.name, i.location, i.status
ORDER BY h.name, unit_count DESC;
```

**Expected result:** A clean inventory grid. Note: terminal-state units (`Used`, `Expired`, `Recalled`) intentionally have `NULL` location — this is by design, derived from the last `inventory_movement`.

---

### Query 17: FDA Submission Approval Rate by Type

**Business Context:**
The Regulatory Affairs Director compares pathway success rates. `Withdrawn` is **excluded from the denominator** since it represents a non-decision — including it would conflate process abandonment with regulatory denial.

**Category:** Conditional Aggregation
**Difficulty:** Intermediate
**Business Role:** Regulatory

```sql
SELECT
    submission_type,
    regulatory_body,
    COUNT(*) AS total_submissions,
    SUM(CASE WHEN status = 'Approved'  THEN 1 ELSE 0 END) AS approved_count,
    SUM(CASE WHEN status = 'Pending'   THEN 1 ELSE 0 END) AS pending_count,
    SUM(CASE WHEN status = 'Denied'    THEN 1 ELSE 0 END) AS denied_count,
    SUM(CASE WHEN status = 'Withdrawn' THEN 1 ELSE 0 END) AS withdrawn_count,
    ROUND(
        SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(
            SUM(CASE WHEN status IN ('Approved', 'Pending', 'Denied') THEN 1 ELSE 0 END),
            0
        ),
        1
    ) AS approval_rate_pct,
    ROUND(
        AVG(CASE
                WHEN status = 'Approved'
                THEN JULIANDAY(approval_date) - JULIANDAY(submission_date)
            END
        ), 0
    ) AS avg_approval_days
FROM regulatory_submission
GROUP BY submission_type, regulatory_body
ORDER BY total_submissions DESC;
```

**Expected result:** 510(k) typically shows ~90% approval over ~145 days; PMA shows lower rate over much longer windows.

---

### Query 18: Annual Implant Cost by Hospital (Gold View)

**Business Context:**
The CFO requests the canonical annual-cost-per-hospital rollup. This query reads from a **gold-layer view** that wraps the join + point-in-time pricing, so finance dashboards can rely on a single source of truth.

**Category:** View + Aggregation
**Difficulty:** Intermediate
**Business Role:** Finance

```sql
-- Gold view — define once, reuse everywhere.
CREATE VIEW IF NOT EXISTS v_hospital_monthly_implant_cost AS
SELECT
    h.id   AS hospital_id,
    h.name AS hospital_name,
    h.city,
    h.state,
    STRFTIME('%Y', s.surgery_date)    AS fiscal_year,
    STRFTIME('%Y-%m', s.surgery_date) AS fiscal_month,
    s.id                              AS surgery_id,
    si.id                             AS surgery_implant_id,
    i.id                              AS inventory_id,
    ip.id                             AS product_id,
    -- Point-in-time price at the unit's received_date
    ph.contracted_price_usd           AS unit_cost_at_receipt
FROM hospital h
JOIN surgery s ON h.id = s.hospital_id
JOIN surgery_implant si ON s.id = si.surgery_id
JOIN inventory i  ON si.inventory_id = i.id
JOIN implant_lot il ON i.lot_id = il.id
JOIN implant_product ip ON il.product_id = ip.id
LEFT JOIN pricing_history ph
    ON ph.product_id      = ip.id
   AND ph.manufacturer_id = ip.manufacturer_id
   AND ph.effective_date <= i.received_date
   AND (ph.end_date IS NULL OR ph.end_date > i.received_date);

-- Use the view:
WITH per_surgery AS (
    SELECT
        hospital_id, hospital_name, city, state, fiscal_year,
        surgery_id,
        COUNT(*)                   AS implants_per_surgery,
        SUM(unit_cost_at_receipt)  AS cost_per_surgery
    FROM v_hospital_monthly_implant_cost
    WHERE fiscal_year >= STRFTIME('%Y', DATE('now', '-1 year'))
    GROUP BY hospital_id, hospital_name, city, state, fiscal_year, surgery_id
)
SELECT
    hospital_name,
    city,
    state,
    fiscal_year,
    COUNT(*)                              AS total_surgeries,
    SUM(implants_per_surgery)             AS total_implants_used,
    ROUND(AVG(implants_per_surgery), 2)   AS avg_implants_per_surgery,
    ROUND(SUM(cost_per_surgery), 2)       AS total_implant_cost,
    ROUND(AVG(cost_per_surgery), 2)       AS avg_cost_per_surgery
FROM per_surgery
GROUP BY hospital_name, city, state, fiscal_year
ORDER BY total_implant_cost DESC;
```

**Expected result:** Per-hospital annual spend with **correctly-averaged** implants per surgery (the fan-out bug from the prior version is fixed by averaging in the per-surgery CTE, not at the row-per-implant level).

---

### Query 19: Recall Response SLA Compliance (Gold View)

**Business Context:**
The Recall Coordinator monitors weekly whether MAOHN is meeting its FDA-aligned notification SLAs. This query reads from a gold view that pre-computes per-recall SLA windows.

**Category:** View + CTE
**Difficulty:** Advanced
**Business Role:** Manager

```sql
CREATE VIEW IF NOT EXISTS v_recall_response_sla AS
SELECT
    r.id            AS recall_id,
    r.recall_number,
    r.recall_class,
    r.recall_date,
    r.status        AS recall_status,
    rn.id           AS notification_id,
    rn.notification_date,
    rn.acknowledgment_date,
    JULIANDAY(rn.notification_date)  - JULIANDAY(r.recall_date)        AS days_to_notify,
    JULIANDAY(rn.acknowledgment_date) - JULIANDAY(rn.notification_date) AS days_to_ack,
    CASE r.recall_class
        WHEN 'Class I'   THEN 3
        WHEN 'Class II'  THEN 30
        WHEN 'Class III' THEN 60
    END AS sla_notify_days
FROM recall r
LEFT JOIN recall_notification rn ON r.id = rn.recall_id;

SELECT
    recall_number,
    recall_class,
    recall_date,
    recall_status,
    COUNT(notification_id)                                   AS notifications_sent,
    SUM(CASE WHEN acknowledgment_date IS NOT NULL THEN 1 ELSE 0 END) AS acknowledgments_received,
    ROUND(
        SUM(CASE WHEN acknowledgment_date IS NOT NULL THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(notification_id), 0),
        1
    ) AS acknowledgment_rate_pct,
    ROUND(AVG(days_to_notify), 1)               AS avg_days_to_notify,
    MAX(days_to_notify)                         AS max_days_to_notify,
    SUM(CASE WHEN days_to_notify > sla_notify_days THEN 1 ELSE 0 END) AS notifications_past_sla,
    ROUND(
        SUM(CASE WHEN days_to_notify > sla_notify_days THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(notification_id), 0),
        1
    ) AS pct_past_sla
FROM v_recall_response_sla
GROUP BY recall_id, recall_number, recall_class, recall_date, recall_status
ORDER BY recall_class, pct_past_sla DESC;
```

**Expected result:** Each row shows notification volume, ack rate, average / max time-to-notify, and the fraction past SLA. Class I rows with `pct_past_sla > 0` are immediate escalations.

---

### Query 20: Patient Revision Rate Within 2 Years

**Business Context:**
The Clinical Quality Analyst measures the rate of revision within 24 months — a core orthopedic outcomes metric. Uses the `surgery.revision_of_surgery_id` self-FK to identify revision events, and joins to `patient_followup_visit` to count revision-indicated visits that have not yet converted to actual revisions.

**Category:** CTE + Self-join
**Difficulty:** Advanced
**Business Role:** Analyst

```sql
WITH first_per_patient AS (
    -- TRUE first non-revision implant surgery per patient. A patient who
    -- gets bilateral knees done as two independent primaries only contributes
    -- one index case, so the denominator is not inflated.
    SELECT
        s.id           AS surgery_id,
        s.patient_id,
        s.procedure_code,
        s.procedure_name,
        s.surgery_date,
        ROW_NUMBER() OVER (
            PARTITION BY s.patient_id
            ORDER BY s.surgery_date ASC, s.id ASC
        ) AS rn
    FROM surgery s
    WHERE s.revision_of_surgery_id IS NULL
),
index_surgeries AS (
    SELECT
        fpp.surgery_id   AS index_surgery_id,
        fpp.patient_id,
        fpp.procedure_code,
        fpp.procedure_name,
        fpp.surgery_date AS index_date,
        ip.id  AS product_id,
        m.name AS manufacturer
    FROM first_per_patient fpp
    JOIN surgery_implant si ON fpp.surgery_id = si.surgery_id
    JOIN inventory i  ON si.inventory_id = i.id
    JOIN implant_lot il ON i.lot_id = il.id
    JOIN implant_product ip ON il.product_id = ip.id
    JOIN manufacturer m ON ip.manufacturer_id = m.id
    WHERE fpp.rn = 1
),
revisions AS (
    SELECT
        rev.revision_of_surgery_id AS index_surgery_id,
        rev.surgery_date           AS revision_date
    FROM surgery rev
    WHERE rev.revision_of_surgery_id IS NOT NULL
),
revision_flags AS (
    SELECT
        idx.product_id,
        idx.manufacturer,
        idx.procedure_name,
        idx.index_surgery_id,
        CASE
            WHEN r.revision_date IS NOT NULL
                 AND (JULIANDAY(r.revision_date) - JULIANDAY(idx.index_date)) <= 730
            THEN 1 ELSE 0
        END AS revised_within_2y,
        CASE
            WHEN EXISTS (
                SELECT 1 FROM patient_followup_visit f
                JOIN surgery_implant si2 ON f.surgery_implant_id = si2.id
                WHERE si2.surgery_id = idx.index_surgery_id
                  AND f.revision_indicated = TRUE
            ) THEN 1 ELSE 0
        END AS revision_indicated_in_followup
    FROM index_surgeries idx
    LEFT JOIN revisions r ON idx.index_surgery_id = r.index_surgery_id
)
SELECT
    manufacturer,
    procedure_name,
    COUNT(*) AS index_cases,
    SUM(revised_within_2y) AS revisions_within_2y,
    SUM(revision_indicated_in_followup) AS revision_indicated_followup_count,
    ROUND(SUM(revised_within_2y) * 100.0 / COUNT(*), 2) AS revision_rate_pct
FROM revision_flags
GROUP BY manufacturer, procedure_name
HAVING COUNT(*) >= 5
ORDER BY revision_rate_pct DESC;
```

**Expected result:** Revision rate per (manufacturer, procedure). Procedures > 5% revision-within-2y warrant deep dives; the `revision_indicated_followup_count` foreshadows future revisions that have not yet happened.

---

## Query Categories Summary

A query may belong to multiple categories — the counts below double-count by design so a learner can find every example of a given technique.

| Category | Count | Query Numbers |
|---|---|---|
| Aggregation | 6 | 1, 4, 9, 12, 16, 17 |
| Multi-table Joins | 5 | 2, 8, 11, 14, 18 |
| Window Functions | 4 | 3, 7, 13, 20 |
| Date/Time Analysis | 3 | 5, 7, 11 |
| CTEs / Subqueries | 9 | 1, 4, 6, 10, 13, 15, 18, 19, 20 |
| Self-join / Self-FK | 1 | 20 |
| Gold-layer Views | 2 | 18, 19 |

## Business Role Coverage

| Role | Count | Query Numbers |
|---|---|---|
| Executive | 2 | 1, 7 |
| Manager | 5 | 2, 3, 13, 15, 19 |
| Analyst | 5 | 4, 9, 12, 14, 20 |
| Operations | 4 | 5, 8, 11, 16 |
| Finance | 2 | 10, 18 |
| Regulatory | 2 | 6, 17 |

## Difficulty Distribution

Each query is counted in exactly one bucket.

| Difficulty | Count | Query Numbers |
|---|---|---|
| Basic | 3 | 1, 12, 16 |
| Intermediate | 9 | 3, 4, 5, 6, 7, 9, 11, 17, 18 |
| Advanced | 8 | 2, 8, 10, 13, 14, 15, 19, 20 |

---

## Notes

- All queries are SQLite 3.x. Window functions require SQLite 3.25+.
- All temporal-ordering invariants (`event_date > implantation_timestamp`, `notification_date > recall_date`, etc.) are enforced by the generator, so date-arithmetic columns like `days_post_surgery` are guaranteed non-negative.
- Both **lot-scoped** and **product-wide** recalls are exercised by Q2 and Q8 using the same canonical JOIN pattern.
- Pricing queries always use the **point-in-time price effective at the unit's `received_date`** rather than a single denormalized `unit_cost` column. This is the right semantic for cost-of-goods-sold reporting.
- Gold-layer views (Q18, Q19) are intended to be created once per database and reused; in a production data warehouse they would be materialized for performance.
- Queries that reference `DATE('now')` assume the data is fresh; the generator anchors all dates to a fixed `NOW` constant, so the dataset will eventually drift away from `DATE('now')`. Regenerate when reusing.
