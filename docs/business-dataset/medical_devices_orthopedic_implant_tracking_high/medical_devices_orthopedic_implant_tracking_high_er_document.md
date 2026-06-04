# Medical Devices — Orthopedic Implant Tracking

> **System of record:** Centralized orthopedic implant registry operated by a regional hospital network.
> **Audience:** SQL learners, BI engineers, data modeling instructors, healthcare analytics teams.

---

## 1. Business Context

### 1.1 The company

**MidAtlantic Orthopedic Health Network (MAOHN)** is a fictitious regional non-profit hospital network of **12 acute-care hospitals** (50–800 beds each) across the Mid-Atlantic United States. MAOHN performs roughly **6,000 orthopedic surgeries per year**, of which roughly two-thirds involve at least one implanted medical device (total joint arthroplasty, fracture fixation, spinal fusion, etc.).

MAOHN is **the operator of this database**. It is **not** a manufacturer, not a GPO, not the FDA, and not a third-party UDI SaaS. Every modeling decision in this document follows from that single vantage point.

### 1.2 How MAOHN makes money

Like most US hospital networks, MAOHN earns revenue per patient encounter, primarily through:

| Payer | % of orthopedic revenue (representative) |
|---|---|
| Medicare / Medicare Advantage | ~55% |
| Commercial insurance (BCBS, UHC, Aetna, Cigna) | ~30% |
| Medicaid | ~10% |
| Self-pay / other | ~5% |

For an implant procedure, the **implant itself is a cost line item, not a revenue line item**. Medicare reimburses a bundled DRG (e.g. MS-DRG 470 for major joint replacement) that *includes* the implant cost. Every dollar MAOHN saves on implant procurement flows straight to margin. This is why **implant cost containment is a top-three CFO priority**, and why the database has so much pricing and consignment detail.

### 1.3 Why this database exists

MAOHN built this registry to solve four problems no single upstream system can solve on its own:

1. **FDA Part 11 + UDI compliance.** Every implanted device must be traceable from manufacturer lot to specific patient, with an audit trail of every status change. This is a 21 CFR Part 820 / Part 803 requirement.
2. **Recall response under SLA.** When the FDA or a manufacturer announces a recall, MAOHN must (a) pull affected units from shelf inventory, (b) identify every patient with an implanted affected unit, and (c) notify them within regulator-mandated windows (Class I: 3 days; Class II: 30 days; Class III: 60 days). Failing this exposes the network to enforcement actions and litigation.
3. **Cost-per-case control.** With implants representing 40–60% of the total cost of an orthopedic admission, the Supply Chain VP needs unit-level visibility into what was paid, what was on consignment, and what was wasted (expired, recalled, opened-but-unused).
4. **Adverse-event and outcomes monitoring.** Required for FDA MDR (Medical Device Reporting) and for the Quality Committee's continuous-improvement reviews.

### 1.4 Data flow and upstream systems

This registry is a **consolidated analytical mart**, not a transactional system. Data flows in nightly from five upstream sources:

```mermaid
flowchart LR
    EHR["Epic EHR<br/>clinical · nightly batch"]
    SIS["Surgical Information System (SIS)<br/>real-time event stream"]
    ERP["Workday ERP<br/>procurement & inventory · nightly batch"]
    GUDID["FDA GUDID feed<br/>daily polling"]
    FDA["FDA enforcement RSS + recall API<br/>hourly polling"]
    QRM["Quality / Risk Mgmt<br/>case management · manual entry"]
    Registry[("Orthopedic Implant Registry<br/>(this database)")]
    BI["BI / dashboards"]

    EHR --> Registry
    SIS --> Registry
    ERP --> Registry
    GUDID --> Registry
    FDA --> Registry
    QRM --> Registry
    Registry --> BI
```

| Upstream system | Feeds these tables | Cadence | Lag |
|---|---|---|---|
| Epic EHR | `patient`, `surgery`, `patient_followup_visit`, `adverse_event` (clinician-entered) | Nightly batch | T+1 day |
| Surgical Information System (SIS) | `surgery_implant` (which unit went in which patient at the OR table), `surgery.duration_minutes` | Real-time event stream | < 5 min |
| Workday ERP | `purchase_order`, `inventory`, `inventory_movement`, `pricing_history` | Nightly batch | T+1 day |
| GUDID feed (FDA) | `manufacturer`, `implant_product`, `implant_category`, `regulatory_submission` | Daily polling | T+1 day |
| FDA enforcement RSS + manufacturer notices | `recall`, `recall_notification` (initial recall record) | Hourly polling, manual entry for follow-up | < 1 hour |
| Quality / Risk Mgmt case system | `adverse_event` (post-discharge events), `quality_test_event` | Manual entry, daily | T+1 to T+30 days |

### 1.5 Who owns what

Within MAOHN, each table has an accountable steward. The data owner approves schema changes, signs off on data quality, and answers reviewer questions during audits.

| Domain | Steward / Owner | Tables |
|---|---|---|
| **Reference data** (sourced from GUDID/FDA — not authoritative; cached locally) | Regulatory Affairs | `manufacturer`, `implant_category`, `implant_product`, `regulatory_submission` |
| **Clinical** | VP of Surgical Services | `patient`, `surgeon`, `hospital`, `surgery`, `surgery_implant`, `adverse_event`, `patient_followup_visit` |
| **Supply chain** | VP of Supply Chain | `implant_lot`, `inventory`, `inventory_movement`, `purchase_order`, `pricing_history`, `quality_test_event` |
| **Regulatory / risk** | Chief Compliance Officer | `recall`, `recall_notification`, `audit_log` |

### 1.6 Data layering (raw → silver → gold)

This dataset is intentionally layered so SQL learners can practice both querying raw events and reading from pre-derived current state:

| Layer | Purpose | Tables / artifacts |
|---|---|---|
| **Raw (bronze)** — append-only event logs, source of truth | Replay history, reconstruct any past state | `inventory_movement`, `quality_test_event`, `pricing_history`, `patient_followup_visit`, `audit_log` |
| **Silver** — current-state cache, conformed dimensions | Fast lookup of "what is true right now" | `inventory.status`, `inventory.location` (cached from `inventory_movement`), `patient`, `surgeon`, `hospital`, `implant_product`, `implant_lot`, `surgery`, `surgery_implant`, `adverse_event`, `recall`, `recall_notification`, `purchase_order` |
| **Gold** — pre-aggregated analytical views | Dashboard / executive reporting | Defined as `CREATE VIEW` statements in the SQL queries reference: `v_hospital_monthly_implant_cost`, `v_recall_response_sla`, `v_lot_quality_status`, `v_product_current_price` |

**Where silver-state and raw events disagree**, the raw event log wins. The generator builds raw events first and derives the silver-state columns from them, so the two cannot drift.

### 1.7 Stakeholder questions this dataset answers

| Stakeholder | Sample question | Backed by query # |
|---|---|---|
| Chief Medical Officer | "Which patients received Class I recalled implants?" | Q8 |
| Hospital Risk Management | "Of all active recalls, who hasn't been notified yet?" | Q2, Q11 |
| VP Supply Chain | "What's tied up in expiring inventory across the network?" | Q5 |
| CFO / Finance | "What did we spend per hospital per year on implants?" | Q20 |
| Clinical Quality Director | "Which manufacturers have the highest adverse event rates?" | Q4 |
| Quality Committee | "What's the surgeon-level adverse event rate, controlling for volume?" | Q15 |
| OR Scheduling Manager | "How long does a typical TKA take here, with min/max?" | Q12 |
| Recall Coordinator | "How fast are we hitting our notification SLAs?" | Q19 |
| Procurement | "Are we paying contracted price, or have prices drifted?" | Q10 (reframed) |
| Service Line Admin | "Who is the typical hip replacement patient?" | Q18 |

---

## 2. Complexity Tier

- **Tier:** High (enterprise analytical mart)
- **Tables:** 20
- **Total records:** ~9,500 rows
- **Relationships:** 24 one-to-many, 1 many-to-many (`surgery` ↔ `inventory` via `surgery_implant`), 1 self-reference (`surgery.revision_of_surgery_id`), 1 polymorphic reference (`audit_log` → any table)

---

## 3. Entity Relationship Diagram

```mermaid
erDiagram
    %% Reference data (sourced from GUDID/FDA; owned by Regulatory Affairs)
    ImplantCategory ||--o{ ImplantProduct : "classifies"
    Manufacturer ||--o{ ImplantProduct : "produces"
    ImplantProduct ||--o{ RegulatorySubmission : "submitted for"
    ImplantProduct ||--o{ ImplantLot : "manufactured in lots"
    ImplantProduct ||--o{ Recall : "may be recalled"
    ImplantProduct ||--o{ PricingHistory : "priced over time"

    %% Supply chain
    ImplantLot ||--o{ QualityTestEvent : "tested by"
    ImplantLot ||--o{ Inventory : "yields units"
    Recall }o--o| ImplantLot : "may scope to lot (nullable FK)"
    PurchaseOrder ||--o{ Inventory : "ordered units"
    Hospital ||--o{ Inventory : "stores"
    Hospital ||--o{ PurchaseOrder : "places orders"
    Manufacturer ||--o{ PurchaseOrder : "fulfills"
    Manufacturer ||--o{ PricingHistory : "sets price"
    Inventory ||--o{ InventoryMovement : "tracked by"
    Recall ||..o{ Inventory : "scopes shelf stock (derived; no physical FK)"

    %% Clinical
    Patient ||--o{ Surgery : "undergoes"
    Surgeon ||--o{ Surgery : "performs"
    Surgery ||--o{ Surgery : "revised by"
    Hospital ||--o{ Surgery : "hosts"
    Surgery ||--o{ SurgeryImplant : "uses"
    Inventory ||--o{ SurgeryImplant : "consumed by"
    Surgeon ||--o{ SurgeryImplant : "implants unit"
    SurgeryImplant ||--o{ AdverseEvent : "may produce"
    Patient ||--o{ PatientFollowupVisit : "attends"
    SurgeryImplant ||--o{ PatientFollowupVisit : "tracked at"

    %% Regulatory / risk
    Recall ||--o{ RecallNotification : "fans out as"
    SurgeryImplant ||--o{ RecallNotification : "addresses unit"

    ImplantCategory {
        int id PK
        string name UK
        text description
    }

    Manufacturer {
        int id PK
        string name
        string country
        string contact_email
        string contact_phone
        bool is_active
    }

    ImplantProduct {
        int id PK
        int category_id FK
        int manufacturer_id FK
        string product_name
        string model_number
        string udi_di UK "FDA UDI Device Identifier"
        string material
        string size_specification
        bool is_active
    }

    Hospital {
        int id PK
        string name
        string address
        string city
        string state
        string zip_code
        string phone
        string trauma_level
    }

    Surgeon {
        int id PK
        string first_name
        string last_name
        string npi_number UK "National Provider Identifier"
        string specialty
        string license_number
        string license_state
        string email
        string phone
        int years_experience
    }

    Patient {
        int id PK
        string mrn UK "Medical Record Number"
        string first_name
        string last_name
        datetime date_of_birth
        string gender
        string blood_type
        float weight_kg
        float height_cm
        text allergies
        string insurance_provider
        string insurance_policy_number
    }

    ImplantLot {
        int id PK
        int product_id FK
        string lot_number UK
        datetime expiration_date
        datetime manufacture_date
        int quantity_manufactured
        string sterilization_method
    }

    QualityTestEvent {
        int id PK
        int lot_id FK
        datetime test_date
        string test_type
        string result "Pass, Fail, Conditional"
        string tester
        text notes
    }

    PurchaseOrder {
        int id PK
        int hospital_id FK
        int manufacturer_id FK
        string po_number UK
        datetime order_date
        datetime expected_delivery_date
        datetime actual_delivery_date
        string status "Open, Delivered, Cancelled"
        bool is_consignment
        float total_amount_usd
    }

    PricingHistory {
        int id PK
        int product_id FK
        int manufacturer_id FK
        datetime effective_date
        datetime end_date "NULL if currently active"
        float list_price_usd
        float contracted_price_usd
        string contract_type "GPO, Direct, Consignment"
    }

    Inventory {
        int id PK
        int hospital_id FK
        int lot_id FK
        int purchase_order_id FK
        string serial_number UK
        string udi_pi "derived from UDI-DI + lot + serial"
        datetime received_date
        bool is_consignment
        string status "DERIVED from latest InventoryMovement"
        string location "DERIVED from latest InventoryMovement"
        datetime last_updated
    }

    InventoryMovement {
        int id PK
        int inventory_id FK
        int sequence_no "1, 2, 3 per inventory_id"
        string movement_type "Received, Transferred, Used, Expired, Recalled, Inspected"
        datetime movement_date
        string from_location
        string to_location
        string performed_by
        text notes
    }

    Surgery {
        int id PK
        int patient_id FK
        int surgeon_id FK
        int hospital_id FK
        int revision_of_surgery_id FK "self-FK; non-null for revisions"
        datetime surgery_date
        string procedure_code "CPT code"
        string procedure_name
        string diagnosis_code "ICD-10"
        text diagnosis_description
        string surgery_type "Emergency, Elective"
        int duration_minutes
        string anesthesia_type
        int asa_score "1-6"
        text notes
    }

    SurgeryImplant {
        int id PK
        int surgery_id FK
        int inventory_id FK,UK "each unit used once"
        string implant_site
        datetime implantation_timestamp "within surgery window"
        int implanted_by_surgeon_id FK
    }

    AdverseEvent {
        int id PK
        int surgery_implant_id FK
        datetime event_date "> implantation_timestamp"
        string event_type
        string severity
        text description
        string reported_by
        datetime reported_date
        string fda_mdr_number
        string patient_outcome
        text corrective_action
    }

    PatientFollowupVisit {
        int id PK
        int patient_id FK
        int surgery_implant_id FK
        datetime visit_date "> implantation_timestamp"
        string visit_type "Routine, 6-Week, 6-Month, 1-Year, Symptomatic"
        string functional_score "Excellent, Good, Fair, Poor"
        bool revision_indicated
        text clinician_notes
        string clinician_name
    }

    Recall {
        int id PK
        int product_id FK
        int lot_id FK "nullable; NULL = product-wide"
        string recall_number UK
        datetime recall_date
        text recall_reason
        string recall_class "Class I, II, III"
        string fda_enforcement_report
        string status
        datetime completion_date
    }

    RecallNotification {
        int id PK
        int recall_id FK
        int surgery_implant_id FK
        datetime notification_date "> recall.recall_date"
        string notification_method
        string notified_party
        datetime acknowledgment_date "> notification_date"
        text action_taken
    }

    RegulatorySubmission {
        int id PK
        int product_id FK
        string submission_type "510(k), PMA, De Novo, HDE"
        string submission_number UK
        datetime submission_date
        datetime approval_date "consistent with status"
        string status "Pending, Approved, Denied, Withdrawn"
        string regulatory_body
        string submission_path
    }

    AuditLog {
        int id PK
        string table_name "owned silver/raw table name"
        int record_id "FK to a real row in that table"
        string action "INSERT, UPDATE, DELETE"
        string changed_by
        datetime change_timestamp
        text old_values "JSON"
        text new_values "JSON"
        text reason
    }
```

---

## 4. Table Definitions

Tables are ordered by topological dependency.

### 4.1 `implant_category`

**Description:** Classification of orthopedic implant types (bone plate, screw, joint replacement, spinal device, etc.). Pure reference data, sourced from the GUDID feed.
**Owner:** Regulatory Affairs.
**Layer:** Silver (conformed dimension).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | Primary key |
| `name` | VARCHAR(100) | NOT NULL, UNIQUE | Category name |
| `description` | TEXT | | Detailed description |

**Sample:**

| id | name | description |
|---|---|---|
| 1 | Bone Plate | Metal plates for fracture fixation |
| 4 | Hip Replacement | Total or partial hip prosthesis |

---

### 4.2 `manufacturer`

**Description:** Medical device manufacturers. **Reference data sourced from the GUDID feed**, not authoritative — MAOHN does not own manufacturer master data. The `fda_establishment_id` column was intentionally removed because hospitals do not have access to it.
**Owner:** Regulatory Affairs.
**Layer:** Silver (conformed dimension, cached from external feed).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | Primary key |
| `name` | VARCHAR(200) | NOT NULL | Manufacturer company name |
| `country` | VARCHAR(100) | | Country of manufacture |
| `contact_email` | VARCHAR(255) | | Primary contact email |
| `contact_phone` | VARCHAR(20) | | Primary contact phone |
| `is_active` | BOOLEAN | DEFAULT TRUE | Whether actively supplying MAOHN |

**Sample:**

| id | name | country | is_active |
|---|---|---|---|
| 1 | Stryker Corporation | USA | TRUE |
| 2 | Zimmer Biomet | USA | TRUE |
| 3 | DePuy Synthes (J&J) | USA | TRUE |

---

### 4.3 `implant_product`

**Description:** Product catalog with FDA UDI-DI. **Reference data sourced from the GUDID feed.** Note: `unit_cost` is NOT stored here — pricing is contract-driven and time-varying, so it lives in `pricing_history`. FDA approval metadata is NOT stored here either — it lives in `regulatory_submission`, which is the source of truth.
**Owner:** Regulatory Affairs.
**Layer:** Silver (conformed dimension, cached from GUDID).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | Primary key |
| `category_id` | INTEGER | FK → `implant_category.id` | |
| `manufacturer_id` | INTEGER | FK → `manufacturer.id` | |
| `product_name` | VARCHAR(200) | NOT NULL | Commercial product name |
| `model_number` | VARCHAR(100) | | Manufacturer's catalog number |
| `udi_di` | VARCHAR(100) | UNIQUE, NOT NULL | FDA UDI Device Identifier (GS1 AI 01 format, 14 digits) |
| `material` | VARCHAR(100) | | Material composition |
| `size_specification` | VARCHAR(100) | NULLABLE | Size/dimension |
| `is_active` | BOOLEAN | DEFAULT TRUE | Currently marketed |

**Sample:**

| id | product_name | udi_di | material |
|---|---|---|---|
| 1 | Triathlon Knee System | 00382000123456 | Cobalt-Chromium |
| 2 | Stryker Accolade II Hip | 00382000234567 | Titanium Alloy |

---

### 4.4 `hospital`

**Description:** MAOHN's 12 acute-care facilities.
**Owner:** Clinical (VP Surgical Services).
**Layer:** Silver (conformed dimension).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `name` | VARCHAR(200) | NOT NULL | |
| `address` | VARCHAR(255) | | |
| `city` | VARCHAR(100) | | |
| `state` | VARCHAR(2) | | Two-letter state code |
| `zip_code` | VARCHAR(10) | | |
| `phone` | VARCHAR(20) | | |
| `trauma_level` | VARCHAR(20) | NULLABLE | Level I, II, III, or NULL |

---

### 4.5 `surgeon`

**Description:** Orthopedic surgeons credentialed at MAOHN. NPI is the unique identifier across all US healthcare systems.
**Owner:** Clinical.
**Layer:** Silver (conformed dimension).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `first_name` | VARCHAR(100) | | |
| `last_name` | VARCHAR(100) | | |
| `npi_number` | VARCHAR(10) | UNIQUE, NOT NULL | 10-digit National Provider Identifier |
| `specialty` | VARCHAR(100) | | Subspecialty |
| `license_number` | VARCHAR(50) | | |
| `license_state` | VARCHAR(2) | | |
| `email` | VARCHAR(255) | | |
| `phone` | VARCHAR(20) | | |
| `years_experience` | INTEGER | NULLABLE | |

---

### 4.6 `patient`

**Description:** Patients of MAOHN who have received at least one orthopedic implant. MRN is the local identifier; it is not portable across hospitals.
**Owner:** Clinical (sourced from Epic EHR nightly).
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `mrn` | VARCHAR(50) | UNIQUE, NOT NULL | Medical Record Number |
| `first_name` | VARCHAR(100) | | |
| `last_name` | VARCHAR(100) | | |
| `date_of_birth` | DATETIME | | |
| `gender` | VARCHAR(10) | | |
| `blood_type` | VARCHAR(10) | NULLABLE | |
| `weight_kg` | FLOAT | NULLABLE | |
| `height_cm` | FLOAT | NULLABLE | |
| `allergies` | TEXT | NULLABLE | Free-text — known limitation; richer comorbidity capture is on the roadmap |
| `insurance_provider` | VARCHAR(100) | NULLABLE | |
| `insurance_policy_number` | VARCHAR(50) | NULLABLE | |

---

### 4.7 `implant_lot`

**Description:** Manufacturing lot/batch. The boolean `quality_test_passed` has been **removed** from this table — quality test results are now stored in the `quality_test_event` raw layer, and "pass status" is derived (a lot is considered "passed" only if its latest non-Conditional `quality_test_event` is `Pass`).
**Owner:** Supply Chain (sourced from ERP).
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `product_id` | INTEGER | FK → `implant_product.id` | |
| `lot_number` | VARCHAR(50) | UNIQUE, NOT NULL | Manufacturer's lot/batch number |
| `expiration_date` | DATETIME | | |
| `manufacture_date` | DATETIME | | |
| `quantity_manufactured` | INTEGER | | 50–500 |
| `sterilization_method` | VARCHAR(100) | NULLABLE | Gamma, EtO, Electron Beam |

---

### 4.8 `quality_test_event` *(new — raw layer)*

**Description:** Append-only event log of QC tests performed on each lot. Real QC is multi-stage (incoming inspection, sterility, mechanical, conditional release), so a lot has 1–4 events. The current "pass/fail" status of a lot is a derived value, not a stored boolean.
**Owner:** Supply Chain.
**Layer:** Raw (bronze).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `lot_id` | INTEGER | FK → `implant_lot.id` | |
| `test_date` | DATETIME | NOT NULL | Must be ≥ lot's `manufacture_date` and ≤ today |
| `test_type` | VARCHAR(50) | NOT NULL | Incoming Inspection, Sterility, Mechanical Load, Visual |
| `result` | VARCHAR(20) | NOT NULL | Pass, Fail, Conditional |
| `tester` | VARCHAR(200) | | QC technician name |
| `notes` | TEXT | NULLABLE | |

**Derivation rule:** a lot is considered "passed" if and only if (a) it has at least one event, and (b) its most recent definitive (`Pass` or `Fail`) event is `Pass`.

---

### 4.9 `pricing_history` *(new — raw layer)*

**Description:** Append-only SCD2-style price log. Each row is the price of a product from a given manufacturer over a date interval. `end_date IS NULL` means "currently active." This is the source of truth for "what did we pay for unit X received on date Y?"
**Owner:** Supply Chain (sourced from ERP contract management).
**Layer:** Raw (bronze).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `product_id` | INTEGER | FK → `implant_product.id` | |
| `manufacturer_id` | INTEGER | FK → `manufacturer.id` | |
| `effective_date` | DATETIME | NOT NULL | Inclusive |
| `end_date` | DATETIME | NULLABLE | Exclusive; NULL = still active |
| `list_price_usd` | FLOAT | | Manufacturer MSRP |
| `contracted_price_usd` | FLOAT | | What MAOHN actually pays |
| `contract_type` | VARCHAR(30) | | GPO, Direct, Consignment |

**Invariant:** for a given `(product_id, manufacturer_id)`, intervals are contiguous and non-overlapping.

---

### 4.10 `purchase_order` *(new — commercial layer)*

**Description:** Hospital purchase orders sent to manufacturers. ~60% of high-cost implants are **consignment** (vendor retains ownership until the unit is implanted), which is why `is_consignment` exists at both the PO and the inventory level. Tracks the upstream commercial layer that ties manufacturer → hospital and is essential for AP reconciliation.
**Owner:** Supply Chain.
**Layer:** Silver (from ERP).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `hospital_id` | INTEGER | FK → `hospital.id` | |
| `manufacturer_id` | INTEGER | FK → `manufacturer.id` | |
| `po_number` | VARCHAR(50) | UNIQUE, NOT NULL | |
| `order_date` | DATETIME | | |
| `expected_delivery_date` | DATETIME | | |
| `actual_delivery_date` | DATETIME | NULLABLE | NULL until delivered |
| `status` | VARCHAR(20) | | Open, Delivered, Cancelled |
| `is_consignment` | BOOLEAN | | TRUE if vendor retains title until use |
| `total_amount_usd` | FLOAT | | Sum of contracted prices × units ordered |

---

### 4.11 `inventory`

**Description:** Individual implant unit at a MAOHN hospital. Each row is a physically distinct device with a unique serial number. The `status` and `location` columns are **silver-layer caches** derived from `inventory_movement`; the generator builds movements first and reads these columns off the latest movement.
**Owner:** Supply Chain.
**Layer:** Silver (derived from raw `inventory_movement`).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `hospital_id` | INTEGER | FK → `hospital.id` | |
| `lot_id` | INTEGER | FK → `implant_lot.id` | |
| `purchase_order_id` | INTEGER | FK → `purchase_order.id` | |
| `serial_number` | VARCHAR(50) | UNIQUE, NOT NULL | |
| `udi_pi` | VARCHAR(100) | NOT NULL | **Derived** as `(01){product.udi_di}(10){lot.lot_number}(21){serial_number}` per GS1 AIs |
| `received_date` | DATETIME | NOT NULL | Must be ≥ lot's `manufacture_date` |
| `is_consignment` | BOOLEAN | | Inherited from owning PO |
| `status` | VARCHAR(20) | | **DERIVED.** Possible values: `Available`, `Used`, `Expired`, `Recalled`, `Quarantined` |
| `location` | VARCHAR(100) | NULLABLE | **DERIVED** from latest movement |
| `last_updated` | DATETIME | | Timestamp of latest `inventory_movement` |

---

### 4.12 `inventory_movement`

**Description:** Append-only log of every physical action on an inventory unit. **This is the source of truth** for inventory state — every Received → (Transferred?) → terminal-event sequence is reproducible from this table.
**Owner:** Supply Chain.
**Layer:** Raw (bronze).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `inventory_id` | INTEGER | FK → `inventory.id` | |
| `sequence_no` | INTEGER | NOT NULL | 1, 2, 3, … per `inventory_id` |
| `movement_type` | VARCHAR(20) | NOT NULL | Received, Transferred, Used, Expired, Recalled, Inspected, Quarantined |
| `movement_date` | DATETIME | NOT NULL | Monotonically increasing within each `inventory_id` |
| `from_location` | VARCHAR(100) | NULLABLE | NULL for `Received` |
| `to_location` | VARCHAR(100) | NULLABLE | NULL for terminal events (`Used`, `Expired`, `Recalled`) |
| `performed_by` | VARCHAR(200) | | |
| `notes` | TEXT | NULLABLE | |

**Lifecycle invariant:** the first movement for an inventory unit is always `Received`. Terminal events (`Used`, `Expired`, `Recalled`) are always last and never followed by another movement.

---

### 4.13 `surgery`

**Description:** Surgical procedure performed at a MAOHN hospital. `revision_of_surgery_id` is a self-FK that links a revision surgery to the original — orthopedic implants are frequently revised, and this column makes revisions visible.
**Owner:** Clinical (Epic + SIS).
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `patient_id` | INTEGER | FK → `patient.id` | |
| `surgeon_id` | INTEGER | FK → `surgeon.id` | Primary surgeon |
| `hospital_id` | INTEGER | FK → `hospital.id` | |
| `revision_of_surgery_id` | INTEGER | FK → `surgery.id`, NULLABLE | If non-NULL, this is a revision |
| `surgery_date` | DATETIME | NOT NULL | Must be after any referenced inventory's `received_date` |
| `procedure_code` | VARCHAR(20) | | CPT code |
| `procedure_name` | VARCHAR(200) | | |
| `diagnosis_code` | VARCHAR(20) | | ICD-10 |
| `diagnosis_description` | TEXT | | |
| `surgery_type` | VARCHAR(20) | | Emergency, Elective |
| `duration_minutes` | INTEGER | NULLABLE | 60–360 |
| `anesthesia_type` | VARCHAR(50) | NULLABLE | General, Spinal, Regional Block |
| `asa_score` | INTEGER | NULLABLE | 1–6 |
| `notes` | TEXT | NULLABLE | |

---

### 4.14 `surgery_implant`

**Description:** Junction recording which inventory unit was implanted during which surgery. `UNIQUE(inventory_id)` enforces the physical reality that each serial number can only be implanted once.
**Owner:** Clinical (SIS).
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `surgery_id` | INTEGER | FK → `surgery.id` | |
| `inventory_id` | INTEGER | FK → `inventory.id`, **UNIQUE** | |
| `implant_site` | VARCHAR(100) | NULLABLE | Anatomical location |
| `implantation_timestamp` | DATETIME | NOT NULL | **Must be within `[surgery_date, surgery_date + duration_minutes]`** |
| `implanted_by_surgeon_id` | INTEGER | FK → `surgeon.id` | The placing surgeon — usually the primary, occasionally an assistant |

---

### 4.15 `adverse_event`

**Description:** Adverse events (complications) tied to an implanted unit. Required for FDA MDR. Event dates are strictly post-implantation.
**Owner:** Clinical + Quality Risk Mgmt.
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `surgery_implant_id` | INTEGER | FK → `surgery_implant.id` | |
| `event_date` | DATETIME | NOT NULL | **Strictly > `surgery_implant.implantation_timestamp`** |
| `event_type` | VARCHAR(100) | | Infection, Loosening, Breakage, etc. |
| `severity` | VARCHAR(30) | | Minor, Moderate, Severe, Life-threatening |
| `description` | TEXT | | |
| `reported_by` | VARCHAR(200) | | |
| `reported_date` | DATETIME | NOT NULL | **≥ `event_date`** |
| `fda_mdr_number` | VARCHAR(50) | NULLABLE | NULL if not yet MDR-reported |
| `patient_outcome` | VARCHAR(100) | NULLABLE | |
| `corrective_action` | TEXT | NULLABLE | |

---

### 4.16 `patient_followup_visit` *(new — raw / longitudinal layer)*

**Description:** Append-only log of post-surgery follow-up visits. Real outcomes come from longitudinal observation, not from a single value at the time of the adverse event. Standard post-op cadence is 6 weeks, 6 months, 1 year, then annually; symptomatic visits are interleaved.
**Owner:** Clinical (Epic EHR).
**Layer:** Raw (bronze).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `patient_id` | INTEGER | FK → `patient.id` | |
| `surgery_implant_id` | INTEGER | FK → `surgery_implant.id` | |
| `visit_date` | DATETIME | NOT NULL | **> `implantation_timestamp`** |
| `visit_type` | VARCHAR(30) | | Routine, 6-Week, 6-Month, 1-Year, Symptomatic |
| `functional_score` | VARCHAR(20) | NULLABLE | Excellent, Good, Fair, Poor |
| `revision_indicated` | BOOLEAN | DEFAULT FALSE | If TRUE, often precedes a `surgery.revision_of_surgery_id` link |
| `clinician_notes` | TEXT | NULLABLE | |
| `clinician_name` | VARCHAR(200) | | |

---

### 4.17 `recall`

**Description:** Device recall issued by manufacturer or FDA. Lot-scoped if `lot_id` is set; product-wide if `lot_id IS NULL`. Status and `completion_date` are kept consistent (`Completed`/`Terminated` ⇒ `completion_date NOT NULL`; `Active` ⇒ `completion_date IS NULL`).
**Owner:** Regulatory / Risk.
**Layer:** Silver (ingested from FDA enforcement RSS + manufacturer notices).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `product_id` | INTEGER | FK → `implant_product.id` | |
| `lot_id` | INTEGER | FK → `implant_lot.id`, NULLABLE | NULL = product-wide |
| `recall_number` | VARCHAR(50) | UNIQUE | FDA-assigned (e.g. `Z-1234-2024`) |
| `recall_date` | DATETIME | NOT NULL | |
| `recall_reason` | TEXT | | |
| `recall_class` | VARCHAR(20) | | Class I, II, or III |
| `fda_enforcement_report` | VARCHAR(100) | NULLABLE | |
| `status` | VARCHAR(20) | | Active, Completed, Terminated |
| `completion_date` | DATETIME | NULLABLE | Required if `status` ∈ {Completed, Terminated}, else NULL |

---

### 4.18 `recall_notification`

**Description:** Per-implanted-unit notifications fanned out from a recall. **Strict scope rule:** each notification's `surgery_implant_id` must reference a unit whose `lot_id` (when recall is lot-scoped) or `product_id` (when product-wide) matches the recall. The generator enforces this — it never picks an unrelated implant.
**Owner:** Regulatory / Risk.
**Layer:** Silver.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `recall_id` | INTEGER | FK → `recall.id` | |
| `surgery_implant_id` | INTEGER | FK → `surgery_implant.id` | Must match recall's product/lot scope |
| `notification_date` | DATETIME | NOT NULL | **> `recall.recall_date`** |
| `notification_method` | VARCHAR(30) | | Email, Phone, Mail, Patient Portal |
| `notified_party` | VARCHAR(50) | | Patient, Hospital, Surgeon |
| `acknowledgment_date` | DATETIME | NULLABLE | **> `notification_date`** when set |
| `action_taken` | TEXT | NULLABLE | |

---

### 4.19 `regulatory_submission`

**Description:** FDA regulatory submissions for product approvals. **Source of truth for FDA approval metadata** — the prior denormalized `fda_approval_date` and `fda_510k_number` columns on `implant_product` have been removed.
**Owner:** Regulatory Affairs.
**Layer:** Silver (sourced from GUDID + FDA 510(k) database).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `product_id` | INTEGER | FK → `implant_product.id` | |
| `submission_type` | VARCHAR(20) | | 510(k), PMA, De Novo, HDE |
| `submission_number` | VARCHAR(50) | UNIQUE | |
| `submission_date` | DATETIME | NOT NULL | |
| `approval_date` | DATETIME | NULLABLE | Required if `status = Approved`, else NULL |
| `status` | VARCHAR(20) | | Pending, Approved, Denied, Withdrawn |
| `regulatory_body` | VARCHAR(50) | | FDA, EMA, Health Canada |
| `submission_path` | VARCHAR(255) | NULLABLE | Document path |

---

### 4.20 `audit_log`

**Description:** System audit log capturing every owned data modification. **Each row's `(table_name, record_id)` pair resolves to an actual row in this database** — the generator samples real IDs, not random integers. Required for FDA 21 CFR Part 11 audit defense.
**Owner:** Compliance.
**Layer:** Raw (bronze).

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO_INCREMENT | |
| `table_name` | VARCHAR(50) | NOT NULL | Owned table name |
| `record_id` | INTEGER | NOT NULL | Real row in `table_name` |
| `action` | VARCHAR(10) | NOT NULL | INSERT, UPDATE, DELETE |
| `changed_by` | VARCHAR(200) | NOT NULL | User who made the change |
| `change_timestamp` | DATETIME | NOT NULL | |
| `old_values` | TEXT | NULLABLE | JSON of pre-change values |
| `new_values` | TEXT | NULLABLE | JSON of post-change values |
| `reason` | TEXT | NULLABLE | |

**Polymorphic reference:** `record_id` has no enforced FK (polymorphic by `table_name`), but every row references a real ID in the named table.

---

## 5. Data Generation Rules

The generator enforces these rules. Any rule a `SELECT` query depends on is also called out here so reviewers can verify both sides agree.

### 5.1 Temporal ordering invariants

| Rule | Enforced by |
|---|---|
| `implant_lot.manufacture_date` < `implant_lot.expiration_date` | `gen_implant_lots` |
| `inventory.received_date` ≥ `implant_lot.manufacture_date` | `gen_inventory` |
| `quality_test_event.test_date` ≥ `implant_lot.manufacture_date` and ≤ today | `gen_quality_test_events` |
| `purchase_order.expected_delivery_date` > `purchase_order.order_date` | `gen_purchase_orders` |
| `purchase_order.actual_delivery_date` > `purchase_order.order_date` (when set) | `gen_purchase_orders` |
| `inventory.received_date` ≥ `purchase_order.actual_delivery_date` of owning PO | `gen_inventory` |
| `surgery.surgery_date` > `inventory.received_date` for every used unit | `gen_surgeries` (samples surgery date after at least one available unit exists) |
| `surgery_implant.implantation_timestamp` ∈ `[surgery.surgery_date, surgery.surgery_date + duration_minutes]` | `gen_surgery_implants` |
| `adverse_event.event_date` > `surgery_implant.implantation_timestamp` | `gen_adverse_events` |
| `adverse_event.reported_date` ≥ `adverse_event.event_date` | `gen_adverse_events` |
| `patient_followup_visit.visit_date` > `surgery_implant.implantation_timestamp` | `gen_patient_followup_visits` |
| `recall_notification.notification_date` > `recall.recall_date` | `gen_recall_notifications` |
| `recall_notification.acknowledgment_date` > `recall_notification.notification_date` (when set) | `gen_recall_notifications` |
| `inventory_movement.movement_date` for `sequence_no = 1` ≥ `inventory.received_date` | `gen_inventory_movements` |
| `inventory_movement.movement_date` is monotonically increasing within each `inventory_id` | `gen_inventory_movements` |
| `pricing_history` intervals contiguous and non-overlapping per `(product_id, manufacturer_id)` | `gen_pricing_history` |
| `regulatory_submission.approval_date` > `submission_date` (when set) | `gen_regulatory_submissions` |
| `surgery.revision_of_surgery_id` references a prior surgery on the same patient with an earlier `surgery_date` | `gen_surgeries` |

### 5.2 Referential and scope integrity

| Rule | Enforced by |
|---|---|
| All FKs resolve | All `gen_*` functions sample from already-generated ID lists |
| `surgery_implant.inventory_id` is UNIQUE | `gen_surgery_implants` tracks used IDs in a set |
| **`recall_notification.surgery_implant_id`** references an implant whose `lot_id` (lot-scoped recall) or `product_id` (product-wide recall) matches the recall | `gen_recall_notifications` filters candidate implants by recall scope before sampling |
| `adverse_event.surgery_implant_id` only references implants that have actually been used (i.e., exist in `surgery_implant`) | `gen_adverse_events` samples from `surgery_implant.id` only |
| `surgery_implant.implanted_by_surgeon_id` is either the primary surgeon (80%) or a different credentialed surgeon (20%) | `gen_surgery_implants` |
| `audit_log.(table_name, record_id)` always resolves to a real row | `gen_audit_log` samples real IDs from the generated DataFrames |

### 5.3 Derivation invariants (silver from raw)

| Silver value | Derived from | Generator order |
|---|---|---|
| `inventory.status` | latest `inventory_movement.movement_type` | movements generated first per unit, then status assigned from the terminal/latest movement |
| `inventory.location` | latest `inventory_movement.to_location` | same |
| `inventory.last_updated` | latest `inventory_movement.movement_date` | same |
| `inventory.udi_pi` | `(01){product.udi_di}(10){lot.lot_number}(21){serial_number}` per GS1 Application Identifiers | computed at row construction |
| A lot's "quality passed" status (used in SQL queries) | most recent definitive `quality_test_event.result` for that lot | derived in queries, not stored |
| Current product price (used in SQL queries) | `pricing_history` row with `effective_date ≤ now < COALESCE(end_date, +∞)` | derived in queries |
| `recall.status` | drawn first; `completion_date` set iff status ≠ `Active` | consistent by construction |
| `regulatory_submission.approval_date` | NULL iff `status` = Pending/Withdrawn; NOT NULL iff `status` = Approved/Denied | consistent by construction |

### 5.4 Value ranges and distributions

The training dataset is intentionally smaller than a real registry, so `inventory.status` distribution reflects the demo scale (1,500 surgery_implant rows out of 2,500 inventory units → ~53% Used) rather than the real-world steady-state (~88% Available). The reviewer-facing claim is "Used count == surgery_implant count," not a fixed percentage.

| Field | Range / distribution | Source |
|---|---|---|
| `asa_score` | 1–6, weighted toward 1–3 | ASA Physical Status Classification |
| `duration_minutes` | 60–360 | Real OR data |
| `quantity_manufactured` | 50–500 per lot | |
| `years_experience` | 5–35 | |
| `surgery.surgery_type` | 80% Elective, 20% Emergency | MAOHN historical |
| `inventory.status` (derived) | "Used" count equals `surgery_implant` row count; of the remainder ~96% Available, ~4% Quarantined, with a small fraction Expired (requires past `expiration_date`) or Recalled (requires lot/product in a recall scope) | Two-phase generator output |
| `quality_test_event.result` | 92% Pass, 5% Conditional, 3% Fail | MAOHN QC historical |
| `adverse_event.severity` | 70% Minor, 20% Moderate, 8% Severe, 2% Life-threatening | FDA MAUDE-aligned |
| `recall.recall_class` | 10% Class I, 60% Class II, 30% Class III | FDA enforcement historical |
| `regulatory_submission.status` | 70% Approved, 15% Pending, 10% Denied, 5% Withdrawn | FDA historical |
| `recall` count | ~5% of products have at least one recall | |
| Adverse events | ~10% of surgeries produce at least one adverse event | |
| `pricing_history.contracted_price_usd` | 10–30% discount off `list_price_usd` for GPO/Direct; 0% for Consignment (vendor retains title) | Industry norm |
| `purchase_order.is_consignment` | Linearly interpolated by the manufacturer's high-cost-category share: 0.20 (all low-cost) → 0.60 (all high-cost). A manufacturer with a mixed catalog (typical) lands ~0.35–0.50. | Industry norm |

### 5.5 Faker / random strategies

| Field pattern | Strategy |
|---|---|
| Person name | `fake.first_name()` / `fake.last_name()` |
| Company | `fake.company()` |
| Email / phone | `fake.email()`, `fake.phone_number()` |
| Address | `fake.street_address()`, `fake.city()`, `fake.state_abbr()`, `fake.zipcode()` |
| `mrn` | `fake.unique.random_int(min=100000, max=9999999)` prefixed `MRN` (uniqueness guaranteed) |
| `npi_number` | `fake.unique.random_int(min=1000000000, max=9999999999)` (uniqueness guaranteed) |
| `serial_number` | `fake.unique.bothify('SN????##########')` |
| `lot_number` | `fake.unique.bothify('LOT????####')` |
| `udi_di` (GS1 AI 01, 14 digits) | `fake.unique.numerify('00382000######')` |
| `udi_pi` | Derived deterministically — see §5.3 |
| `po_number` | `f"PO-{year}-{fake.unique.random_int(min=10000, max=99999)}"` |

---

## 6. File Manifest

Tables are emitted as TSV files in topological order, then loaded into SQLite. **Note the ordering of `recall` before `inventory`** — this is required because the inventory lifecycle finalization step (Phase B) uses recall scope to decide which units become `Recalled`. Topological order reflects the actual generation dependencies, not alphabetical convention.

| # | Filename | Table | Rows | Layer | Steward |
|---|---|---|---|---|---|
| 01 | `01_implant_category.tsv` | `implant_category` | 8 | Silver | Regulatory |
| 02 | `02_manufacturer.tsv` | `manufacturer` | 15 | Silver | Regulatory |
| 03 | `03_hospital.tsv` | `hospital` | 12 | Silver | Clinical |
| 04 | `04_surgeon.tsv` | `surgeon` | 100 | Silver | Clinical |
| 05 | `05_patient.tsv` | `patient` | 500 | Silver | Clinical |
| 06 | `06_implant_product.tsv` | `implant_product` | 200 | Silver | Regulatory |
| 07 | `07_regulatory_submission.tsv` | `regulatory_submission` | 250 | Silver | Regulatory |
| 08 | `08_pricing_history.tsv` | `pricing_history` | ~440 | Raw | Supply Chain |
| 09 | `09_implant_lot.tsv` | `implant_lot` | 400 | Silver | Supply Chain |
| 10 | `10_quality_test_event.tsv` | `quality_test_event` | ~800 | Raw | Supply Chain |
| 11 | `11_purchase_order.tsv` | `purchase_order` | 300 | Silver | Supply Chain |
| 12 | `12_recall.tsv` | `recall` | 12 | Silver | Regulatory |
| 13 | `13_inventory.tsv` | `inventory` | 2,500 | Silver (derived) | Supply Chain |
| 14 | `14_inventory_movement.tsv` | `inventory_movement` | ~5,800 | Raw | Supply Chain |
| 15 | `15_surgery.tsv` | `surgery` | 800 | Silver | Clinical |
| 16 | `16_surgery_implant.tsv` | `surgery_implant` | ~1,300 | Silver | Clinical |
| 17 | `17_adverse_event.tsv` | `adverse_event` | ~80 | Silver | Clinical / Risk |
| 18 | `18_patient_followup_visit.tsv` | `patient_followup_visit` | ~1,500 | Raw | Clinical |
| 19 | `19_recall_notification.tsv` | `recall_notification` | ~125 | Silver | Regulatory |
| 20 | `20_audit_log.tsv` | `audit_log` | 800 | Raw | Compliance |

**Total:** ~14,000 rows across 20 tables.

---

## 7. Known Limitations

A senior healthcare-data reviewer would flag these — they are intentional scope cuts, not oversights:

- **No HIPAA consent / patient_data_use_agreement entity.** This is synthetic training data; modeling consent would obscure the SQL patterns. A real MAOHN registry would have one.
- **`patient.allergies` is free text.** A production schema would normalize this into `patient_allergy` and `patient_comorbidity` tables. Out of scope for this tier.
- **`audit_log` is illustrative, not exhaustive.** Each audit row references a real `(table, id)` and `change_timestamp ≥ that row's anchor date`, but a real Part 11 audit log would have one row per actual DML event with a guaranteed total order matching the underlying transaction log. The 800 rows here are a representative sample sufficient to demonstrate Part 11 query patterns, not a complete trail.
- **`purchase_order.total_amount_usd` is a coarse approximation.** It is sampled in `[$5,000, $250,000]` and is *not* constrained to equal `Σ(unit_count × contracted_price_usd)` of the inventory units delivered against the PO. An AP-reconciliation query that joins PO totals against unit-level pricing will not balance exactly; we accept this for demo data.
- **`pricing_history` intervals are non-overlapping per `(product, manufacturer)`** but the manufacturer-side overlap of the same product across multiple distributors is not modeled — every product has exactly one manufacturer in this schema.
- **GPO contract tier / chargebacks not modeled.** Pricing captures `contract_type` ∈ {GPO, Direct, Consignment}; the layer below (specific GPO master agreements, tiered volume discounts, vendor chargebacks) would belong in a separate commercial dataset.
- **No surgical rep / vendor representative attendance log.** Real OR procedures often have a manufacturer rep present (regulatory and conflict-of-interest topic); out of scope here.
- **Surgery dates are uniformly distributed** across the 2-year window. Real volume has monthly/seasonal patterns (elective surgeries dip in December, etc.); not modeled.
- **Frozen `NOW = 2026-06-01` anchor in the generator vs. SQLite `DATE('now')` in queries.** All generated timestamps are anchored to `NOW = 2026-06-01`. SQL queries that reference `DATE('now')` use the system clock, so their results will drift as the data ages. Regenerate the dataset when reusing it long after creation.
