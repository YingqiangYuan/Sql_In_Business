# Prior Authorization Operations — Entity Relationship Documentation

**Dataset:** `health_insurance_prior_authorization_high`
**Industry:** Health Insurance (3.3.2)
**Use Case:** Prior Authorization Operations
**Complexity:** High
**Reference Date (TODAY):** resolved at generation time via
`date.today()` (the generator anchors all timestamps to the system clock
the day it runs, so `DATE('now', '-N days')` queries always have data
against today).
**History Window:** 12 months ending on TODAY.

---

## Business Context

### Company Background

**Meridian Health Plan** is a fictional regional health insurance payer
headquartered in Austin, Texas. It sells individual ACA marketplace plans
across the **Bronze / Silver / Gold / Platinum** metal tiers and three
product lines (**HMO / PPO / EPO**), serving roughly 250,000 members in
production. **This dataset is a deliberately small analytical sample of
400 members** drawn from that production book of business, scoped to 12
months of PA history. The narrow sample lets the queries return
interpretable numbers; the production-scale story still holds.

Prior Authorization (PA) is a core operational function within Meridian:
providers submit requests to certify medical necessity before performing
designated procedures or dispensing high-cost drugs, and Meridian's review
staff decides those requests within regulated turnaround windows.

### What This Dataset Represents

This dataset is a **payer-side operational data mart**, not a SaaS vendor's
AI-model evaluation log. Every entity describes a real piece of Meridian's
PA program — from the member's plan and the provider's network status, to
the request, the structured clinical items it carries, the unstructured
clinical notes and extracted facts that drove the decision, the decision
itself, the policy that was applied, the appeals it triggered, and finally
the downstream claim once the service was rendered.

### Operational Workflow

```
1. Provider submits PA request           (pa_requests)
2. Request carries diagnosis + procedure (request_clinical_items + clinical_notes)
3. Clinical staff extracts key facts     (extracted_clinical_facts)
4. Reviewer applies payer policy         (pa_decisions, applied_policy_id)
5. If denied, member/provider may appeal (appeals, appeal_letters)
6. If approved, service is performed
   and a claim is submitted              (claims)
```

### Analytical Questions This Dataset Supports

* PA volume, status mix, and turnaround SLA compliance by urgency tier.
* Approval / denial rates by metal tier, specialty, network status, reviewer
  role, and clinical category.
* Top denial codes (structured CARC/RARC values, not free-text reasons).
* Auth-to-claim conversion rate and dollar exposure ("approved but never
  used" leakage).
* Appeal volumes, multi-level appeal flow, and overturn rates.
* Reviewer productivity (auto-rule vs clinical reviewer vs medical director).
* Coverage gaps, member experience, and policy versioning.

---

## Entity Relationship Diagram

```mermaid
erDiagram
    plans            ||--o{ members              : "enrolls"
    members          ||--o{ pa_requests          : "submits"
    providers        ||--o{ pa_requests          : "initiates"
    pa_requests      ||--o{ request_clinical_items : "carries"
    pa_requests      ||--o{ clinical_notes       : "includes"
    pa_requests      ||--o{ extracted_clinical_facts : "yields"
    pa_requests      ||--o| pa_decisions         : "is_decided_by"
    reviewers        ||--o{ pa_decisions         : "decides"
    payer_policies   ||--o{ pa_decisions         : "applied_in"
    service_catalog  ||--o{ request_clinical_items : "referenced_by"
    pa_decisions     ||--o{ appeals              : "challenged_by"
    appeals          ||--o| appeal_letters       : "documented_by"
    pa_decisions     ||--o{ claims               : "authorizes"
    members          ||--o{ claims               : "incurs"
    sla_config       ||..|| pa_requests          : "rates_urgency_for"

    plans {
        string  plan_id PK
        string  plan_name
        string  metal_tier
        string  product_line
        string  network_type
        int     deductible_usd
        int     out_of_pocket_max_usd
        int     monthly_premium_usd
    }

    members {
        string   member_id PK
        string   first_name
        string   last_name
        date     date_of_birth
        string   gender
        string   state
        string   plan_id FK
        date     plan_start_date
        date     plan_end_date
        datetime created_at
    }

    providers {
        string  npi PK
        string  provider_name
        string  provider_type
        string  specialty
        string  tax_id
        bool    in_network
    }

    reviewers {
        string  reviewer_id PK
        string  reviewer_name
        string  role
        string  department
        date    hired_date
        bool    active
    }

    service_catalog {
        string  service_code PK
        string  code_type    PK
        string  description
        string  category
        int     avg_billed_amount_usd
    }

    sla_config {
        string  urgency PK
        int     sla_hours
        string  regulatory_basis
    }

    payer_policies {
        string  policy_id PK
        string  policy_name
        string  category
        text    cpt_codes_json
        text    icd10_codes_json
        string  applies_to_metal_tier
        date    effective_date
        date    expiry_date
        text    document_s3_key
        int     version
    }

    pa_requests {
        string   request_id PK
        string   member_id FK
        string   provider_npi FK
        datetime submitted_at
        string   urgency
        string   status
        text     raw_request_text
        string   source_channel
        datetime updated_at
    }

    request_clinical_items {
        string  item_id PK
        string  request_id FK
        string  service_code FK
        string  code_type    FK
        bool    is_primary
        int     sequence_num
    }

    clinical_notes {
        string   note_id PK
        string   request_id FK
        string   note_type
        text     note_content
        date     note_date
        string   authored_by
        datetime created_at
    }

    extracted_clinical_facts {
        string   fact_id PK
        string   request_id FK
        string   fact_category
        string   fact_key
        text     fact_value
        text     evidence_source
        float    confidence
        datetime extracted_at
    }

    pa_decisions {
        string   decision_id PK
        string   request_id FK
        string   decision
        string   decision_reason_code
        text     decision_reason_text
        text     criteria_met_json
        text     denial_codes_json
        float    confidence_score
        string   reviewer_id FK
        string   applied_policy_id FK
        datetime decided_at
        float    tat_hours
        bool     sla_breached
    }

    appeals {
        string   appeal_id PK
        string   decision_id FK
        string   appeal_level
        int      level_number
        bool     is_external_review
        datetime submitted_at
        datetime resolved_at
        string   outcome
        bool     overturned
        string   requested_by
    }

    appeal_letters {
        string   letter_id PK
        string   appeal_id FK
        text     letter_content
        datetime generated_at
        string   review_status
        string   reviewed_by
    }

    claims {
        string   claim_id PK
        string   decision_id FK
        string   member_id FK
        date     service_date
        datetime submitted_at
        float    billed_amount_usd
        float    allowed_amount_usd
        float    paid_amount_usd
        float    member_responsibility_usd
        string   claim_status
    }
```

---

## Table Definitions

### Reference Dimensions

#### 1. `plans`
Insurance plan catalog. Each plan is identified by metal tier, product line,
and network type, along with its standard ACA-style economics.

| Column | Type | Constraints | Description |
|---|---|---|---|
| plan_id | VARCHAR(20) | PRIMARY KEY | e.g., `PLAN-GOL-PPO-007` |
| plan_name | VARCHAR(120) | NOT NULL | Human-readable label |
| metal_tier | VARCHAR(20) | NOT NULL | `Bronze` / `Silver` / `Gold` / `Platinum` |
| product_line | VARCHAR(10) | NOT NULL | `HMO` / `PPO` / `EPO` |
| network_type | VARCHAR(20) | NOT NULL | `Closed` / `Open` / `Restricted` |
| deductible_usd | INTEGER | NOT NULL | Annual deductible |
| out_of_pocket_max_usd | INTEGER | NOT NULL | Annual OOP max |
| monthly_premium_usd | INTEGER | NOT NULL | Member monthly premium |

#### 2. `providers`
Healthcare providers (physicians, hospitals, surgical centers, clinics)
submitting PA requests.

| Column | Type | Constraints | Description |
|---|---|---|---|
| npi | VARCHAR(10) | PRIMARY KEY | National Provider Identifier |
| provider_name | VARCHAR(200) | NOT NULL | Provider or facility name |
| provider_type | VARCHAR(50) | | Physician / Hospital / Specialist / Clinic / Surgical Center |
| specialty | VARCHAR(50) | | Controlled list (10 specialties) |
| tax_id | VARCHAR(20) | | Tax identification number |
| in_network | BOOLEAN | | TRUE for ~85% of providers |

#### 3. `reviewers`
Internal staff (or the automated rules engine) authorized to decide PA
requests. The `role` enum drives BI questions about automation rate and
medical-director escalations.

| Column | Type | Constraints | Description |
|---|---|---|---|
| reviewer_id | VARCHAR(20) | PRIMARY KEY | e.g., `REV-0017` |
| reviewer_name | VARCHAR(200) | NOT NULL | Person name or `AUTO_RULE_ENGINE_v3.2` |
| role | VARCHAR(30) | NOT NULL | `auto_rule` / `clinical_reviewer` / `medical_director` / `external_reviewer` |
| department | VARCHAR(60) | | Medical / Pharmacy / Behavioral / Specialty / Appeals / Automation |
| hired_date | DATE | | Hire date |
| active | BOOLEAN | | TRUE for ~92% |

#### 4. `service_catalog`
Master dimension of CPT, ICD-10, and HCPCS codes used by PA. The composite
primary key is `(service_code, code_type)`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| service_code | VARCHAR(20) | PRIMARY KEY (part 1) | e.g., `27447`, `M17.11`, `J1745` |
| code_type | VARCHAR(10) | PRIMARY KEY (part 2) | `CPT` / `ICD10` / `HCPCS` |
| description | TEXT | NOT NULL | Clinical description |
| category | VARCHAR(40) | NOT NULL | `orthopedic` / `oncology` / `cardiac` / `behavioral_health` / `imaging` / `pharmacy` / `general_surgery` / `gastroenterology` / `pain_management` |
| avg_billed_amount_usd | INTEGER | | Typical billed dollars (0 for ICD-10 diagnoses) |

#### 5. `sla_config`
Static lookup of regulated turnaround windows by urgency tier.

| Column | Type | Constraints | Description |
|---|---|---|---|
| urgency | VARCHAR(20) | PRIMARY KEY | `routine` / `urgent` / `emergent` |
| sla_hours | INTEGER | NOT NULL | 336 / 72 / 2 |
| regulatory_basis | VARCHAR(120) | | CMS basis text |

#### 6. `payer_policies`
Coverage policies that drive decisions. Each policy lists its applicable
procedure codes (CPT and HCPCS — pharmacy / DME J-codes live alongside
CPTs in the same JSON array) plus its applicable ICD-10 codes, and may
be scoped to a metal tier.

| Column | Type | Constraints | Description |
|---|---|---|---|
| policy_id | VARCHAR(50) | PRIMARY KEY | e.g., `POL-CAR-0014` |
| policy_name | TEXT | NOT NULL | Human-readable title |
| category | VARCHAR(40) | NOT NULL | One of the `service_catalog.category` values (orthopedic, oncology, ...) — explicit column so queries do not parse `policy_id` |
| cpt_codes_json | TEXT | | JSON array of procedure codes (CPT **and** HCPCS) the policy covers; unnest with `json_each` |
| icd10_codes_json | TEXT | | JSON array of ICD-10 codes |
| applies_to_metal_tier | VARCHAR(20) | | NULL = applies to all tiers |
| effective_date | DATE | | Policy in force from |
| expiry_date | DATE | | Policy in force until |
| document_s3_key | TEXT | | Pointer to policy PDF |
| version | INTEGER | | Policy version (1–5) |

---

### Member-Side Entities

#### 7. `members`
Insurance members. Coverage windows are aligned so that ~95% of members are
actively enrolled on TODAY.

| Column | Type | Constraints | Description |
|---|---|---|---|
| member_id | VARCHAR(20) | PRIMARY KEY | e.g., `MEM000123` |
| first_name | VARCHAR(100) | NOT NULL | |
| last_name | VARCHAR(100) | NOT NULL | |
| date_of_birth | DATE | NOT NULL | |
| gender | VARCHAR(1) | | `M` / `F` / `U` distributed 49 / 49 / 2 |
| state | VARCHAR(2) | NOT NULL | US state of residence — Meridian sells in 5 states (TX 70%, OK 8%, LA 8%, AR 7%, NM 7%) |
| plan_id | VARCHAR(20) | FK → plans.plan_id | |
| plan_start_date | DATE | | |
| plan_end_date | DATE | | > TODAY for active members |
| created_at | TIMESTAMP | | Same as plan_start_date 00:00 |

---

### PA Operational Tables

#### 8. `pa_requests`
The main authorization request. `status` and the existence (and value) of
the `pa_decisions` row are kept consistent (see *Business Logic Constraints*
below).

| Column | Type | Constraints | Description |
|---|---|---|---|
| request_id | VARCHAR(36) | PRIMARY KEY | UUID stored as TEXT (SQLite has no native UUID) |
| member_id | VARCHAR(20) | FK → members.member_id | |
| provider_npi | VARCHAR(10) | FK → providers.npi | |
| submitted_at | TIMESTAMP | NOT NULL | Falls within member coverage |
| urgency | VARCHAR(20) | NOT NULL | `routine` (70%) / `urgent` (25%) / `emergent` (5%) |
| status | VARCHAR(30) | NOT NULL | `pending` / `in_review` / `approved` / `denied` / `pended` / `appealed` / `withdrawn` |
| raw_request_text | TEXT | | Free-text intake payload |
| source_channel | VARCHAR(20) | | `portal` (45%) / `ehr_api` (30%) / `fax` (20%) / `phone` (5%) |
| updated_at | TIMESTAMP | | Last update timestamp |

#### 9. `request_clinical_items`
ICD-10, CPT, and HCPCS line items attached to a request. References
`service_catalog` via the composite `(service_code, code_type)`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| item_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| service_code | VARCHAR(20) | FK → service_catalog.service_code | |
| code_type | VARCHAR(10) | FK → service_catalog.code_type | |
| is_primary | BOOLEAN | DEFAULT FALSE | First ICD-10 and first CPT/HCPCS |
| sequence_num | INTEGER | | 1-based ordering |

#### 10. `clinical_notes`
Unstructured physician documentation. `note_date <= submitted_at` is
enforced.

| Column | Type | Constraints | Description |
|---|---|---|---|
| note_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| note_type | VARCHAR(50) | | `physician_letter` / `lab_results` / `imaging_report` / `treatment_history` / `referral` |
| note_content | TEXT | NOT NULL | Realistic templated content |
| note_date | DATE | | ≤ submitted_at, within 180 days prior |
| authored_by | VARCHAR(200) | | Physician name |
| created_at | TIMESTAMP | | |

#### 11. `extracted_clinical_facts`
Structured key/value facts extracted from the unstructured notes by the
intake-triage step. Only generated for requests that have or will have a
decision (i.e., status not in `pending` / `in_review` / `withdrawn`).
Extraction completes within ~4 hours of submission.

| Column | Type | Constraints | Description |
|---|---|---|---|
| fact_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| fact_category | VARCHAR(50) | NOT NULL | `prior_treatment` / `diagnosis_confirmed` / `functional_status` / `lab_result` / `contraindication` / `duration_of_condition` / `medication_history` |
| fact_key | VARCHAR(200) | NOT NULL | e.g., `conservative_treatment_duration` |
| fact_value | TEXT | NOT NULL | |
| evidence_source | TEXT | | Excerpt that justified the fact |
| confidence | FLOAT | | 0.70 – 0.99 |
| extracted_at | TIMESTAMP | | 5–240 minutes after `submitted_at`, never beyond TODAY |

#### 12. `pa_decisions`
**Exactly one decision per request** (1:1, enforced by `UNIQUE(request_id)`).
A row exists only when the request reached a terminal or near-terminal
state.

| Column | Type | Constraints | Description |
|---|---|---|---|
| decision_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id, UNIQUE | |
| decision | VARCHAR(20) | NOT NULL | `approved` / `denied` / `pended` / `partial_approved` / `escalated` |
| decision_reason_code | VARCHAR(50) | | Lead denial code (CARC) or `PARTIAL` |
| decision_reason_text | TEXT | NOT NULL | Short human-readable label (≤ 1 sentence) |
| criteria_met_json | TEXT | | JSON object: 3–6 criterion keys mapped to true/false |
| denial_codes_json | TEXT | | JSON array of CARC/RARC codes (NULL for non-denials) |
| confidence_score | FLOAT | | 0.55 – 0.99, lower for `pended` / `escalated` |
| reviewer_id | VARCHAR(20) | FK → reviewers.reviewer_id | |
| applied_policy_id | VARCHAR(50) | FK → payer_policies.policy_id | NULL when no policy matched |
| decided_at | TIMESTAMP | NOT NULL | ≥ submitted_at, ≤ TODAY |
| tat_hours | FLOAT | NOT NULL | Materialized turnaround time (decided_at − submitted_at, in hours). Lets SLA queries skip the JULIANDAY math. |
| sla_breached | BOOLEAN | NOT NULL | TRUE when `tat_hours > sla_config.sla_hours` for the request's urgency tier. Materialized. |

#### 13. `appeals`
An appeal **process** initiated against a denial. A single denial may
spawn up to three rows in this table representing the three appeal levels.

| Column | Type | Constraints | Description |
|---|---|---|---|
| appeal_id | VARCHAR(36) | PRIMARY KEY | |
| decision_id | VARCHAR(36) | FK → pa_decisions.decision_id | Always references a denial |
| appeal_level | VARCHAR(20) | NOT NULL | Human-readable label: `1` / `2` / `external` |
| level_number | INTEGER | NOT NULL | `1` (first internal) / `2` (second internal) / `3` (external review). Sortable. |
| is_external_review | BOOLEAN | NOT NULL | TRUE when `level_number = 3` (Independent Review Organization) |
| submitted_at | TIMESTAMP | NOT NULL | 3–30 days after the prior step |
| resolved_at | TIMESTAMP | | NULL while still open |
| outcome | VARCHAR(20) | NOT NULL | `upheld` / `overturned` / `pending` |
| overturned | BOOLEAN | | Convenience flag for `outcome = 'overturned'` |
| requested_by | VARCHAR(30) | | `member` (~30%) / `provider` (~70%) |

#### 14. `appeal_letters`
Generated appeal correspondence — one letter per appeal record.

| Column | Type | Constraints | Description |
|---|---|---|---|
| letter_id | VARCHAR(36) | PRIMARY KEY | |
| appeal_id | VARCHAR(36) | FK → appeals.appeal_id | |
| letter_content | TEXT | NOT NULL | |
| generated_at | TIMESTAMP | | |
| review_status | VARCHAR(20) | | `draft` / `sent` / `accepted` / `rejected` |
| reviewed_by | VARCHAR(200) | | Reviewer who finalized the letter |

#### 15. `claims`
Downstream insurance claims for services that were actually rendered.
Generated for ~60% of approved/partial-approved decisions.

| Column | Type | Constraints | Description |
|---|---|---|---|
| claim_id | VARCHAR(36) | PRIMARY KEY | |
| decision_id | VARCHAR(36) | FK → pa_decisions.decision_id | |
| member_id | VARCHAR(20) | FK → members.member_id | |
| service_date | DATE | | Between decision date and TODAY-1 |
| submitted_at | TIMESTAMP | | 0–14 days after service_date |
| billed_amount_usd | FLOAT | | Sum of CPT-level avg billed × jitter |
| allowed_amount_usd | FLOAT | | Plan-allowed amount (55–92% of billed) |
| paid_amount_usd | FLOAT | | Allowed – member responsibility |
| member_responsibility_usd | FLOAT | | Copay + deductible + coinsurance |
| claim_status | VARCHAR(20) | | `paid` (85%) / `pending` (10%) / `denied` (5%) |

---

## Data Generation Rules

### Business Logic Constraints (Enforced)

1. **Temporal Consistency**
   - `members.plan_end_date > members.plan_start_date`.
   - `pa_requests.submitted_at` falls within `[plan_start_date, plan_end_date)`.
   - `clinical_notes.note_date <= DATE(pa_requests.submitted_at)`.
   - `pa_decisions.decided_at >= pa_requests.submitted_at`, sampled to
     respect the SLA window 90% of the time (10% breach tail).
   - `claims.service_date >= pa_decisions.decided_at`.
   - `appeals.submitted_at >= pa_decisions.decided_at`.

2. **Referential Integrity**
   - Every FK resolves to a valid parent row.
   - `pa_decisions.request_id` is **UNIQUE** (1:1 with the request).
   - `appeals` only reference `pa_decisions` where `decision = 'denied'`.
   - `claims` only reference `pa_decisions` where `decision IN ('approved', 'partial_approved')`.
   - `pa_decisions.applied_policy_id` is set only when at least one of the
     request's CPT codes is listed in the policy's `cpt_codes_json`, the
     policy is in force on `decided_at`, and the policy's tier scope (if
     any) matches the member's plan tier.

3. **Status ↔ Decision Consistency**
   | pa_requests.status | Has decision row? | pa_decisions.decision |
   |---|---|---|
   | `pending`     | No  | — |
   | `in_review`   | No  | — |
   | `withdrawn`   | No  | — |
   | `approved`    | Yes | `approved` (90%) or `partial_approved` (10%) |
   | `denied`      | Yes | `denied` |
   | `pended`      | Yes | `pended` (75%) or `escalated` (25%) |
   | `appealed`    | Yes | `denied` (original decision) |

4. **Realistic Distributions (observed in the generated data)**
   - `pa_requests.status` mix: approved ~55%, denied ~20%, pended ~6%,
     pending ~6%, in_review ~5%, appealed ~5%, withdrawn ~4%. Status
     weights are tier-scaled (Bronze leans toward denial, Platinum
     toward approval); the generator reserves an active queue of
     ~70 requests in `pending` / `in_review` (50 routine + 15 urgent +
     5 emergent) so the open-queue metrics have meaningful volume.
   - `pa_decisions.decision` mix (over decided requests): approved ~59%,
     denied ~27%, partial_approved ~6%, pended ~5%, escalated ~2%.
   - Approval rate by metal tier: Bronze ~50%, Silver ~61%, Gold ~68%,
     Platinum ~84%.
   - Member cost-share (% of allowed): Bronze ~30%, Silver ~24%,
     Gold ~17%, Platinum ~13%.
   - 85% of providers are in-network.
   - 92% of reviewers are active.
   - Gender: 49% M / 49% F / 2% U.
   - Urgency: 70% routine / 25% urgent / 5% emergent.
   - Member and provider request volume follow a 3-bucket Pareto: the
     top 10% of members handle ~25% of requests; the top 10% of providers
     ~25%.

5. **Appeal Flow**
   - About 60% of denied decisions trigger at least one appeal (every
     request with `status = 'appealed'` is forced to have one; an
     additional 50% of un-flagged denials are appealed at random).
   - **Effective escalation rates** (after chain short-circuits caused
     by overturns and still-pending cases): ~25-30% of L1 appeals reach
     level-2, and ~25-35% of those reach external review (an
     Independent Review Organization, `level_number = 3` with
     `is_external_review = TRUE`). The internal escalation gate fires
     at 50/50, but ~35% of L1 cases are overturned and ~5-10% are
     still pending — both end the chain before L2 (same dynamic at L2).
   - Overturn rate by level: level-1 ~35%, level-2 ~25%, external ~25%.

6. **Claim Conversion**
   - ~60% of approved (or partial-approved) decisions convert to a claim
     (the rest is "leakage").
   - **Modeling simplification**: this dataset emits exactly one claim
     per converted authorization. A real authorization for an ongoing
     therapy (e.g., "PT 12 weeks") would generate many claims; that
     1:N nuance is collapsed to 1:1 here so the BI surface stays simple.
   - Provider type affects billed amount: Hospital ×1.5, Surgical Center
     ×1.8, Clinic ×0.7, Physician ×1.0, Specialist ×1.1.
   - Claim status: paid 85% / pending 10% / denied 5%.

7. **SLA Configuration**
   - Routine: 336 hours (14 days, CMS standard).
   - Urgent: 72 hours (CMS expedited).
   - Emergent: 2 hours (internal SLA).

### Storage Conventions (SQLite-Specific)

SQLite has no native ARRAY, JSONB, or UUID types. The generator stores:

- **UUIDs** as `VARCHAR(36)` (canonical hyphenated form).
- **JSON arrays / objects** (`denial_codes_json`, `criteria_met_json`,
  `cpt_codes_json`, `icd10_codes_json`) as `TEXT` containing a compact JSON
  document. Queries that unnest these columns use `json_each(column)`:

  ```sql
  SELECT je.value AS cpt_code, COUNT(*) AS n
  FROM payer_policies pp, json_each(pp.cpt_codes_json) je
  GROUP BY je.value;
  ```

- **Booleans** as `INTEGER` (0 / 1) via SQLAlchemy's `Boolean` type.

### Determinism

All generators are seeded (`Faker.seed(42)`, `random.seed(42)`); regenerating
produces byte-identical TSV output.

---

## File Manifest

Generated files in `dataset/health_insurance_prior_authorization_high/`:

### Data Files (TSV)

| # | Filename | Table | Rows | Dependencies |
|---|---|---|---|---|
| 01 | `01_plans.tsv` | plans | 12 | — |
| 02 | `02_providers.tsv` | providers | 150 | — |
| 03 | `03_reviewers.tsv` | reviewers | 30 | — |
| 04 | `04_service_catalog.tsv` | service_catalog | 100 | — |
| 05 | `05_sla_config.tsv` | sla_config | 3 | — |
| 06 | `06_payer_policies.tsv` | payer_policies | 50 | service_catalog |
| 07 | `07_members.tsv` | members | 400 | plans |
| 08 | `08_pa_requests.tsv` | pa_requests | 700 | members, providers |
| 09 | `09_request_clinical_items.tsv` | request_clinical_items | ~2,300 | pa_requests, service_catalog, providers |
| 10 | `10_clinical_notes.tsv` | clinical_notes | ~1,380 | pa_requests |
| 11 | `11_extracted_clinical_facts.tsv` | extracted_clinical_facts | ~1,980 | pa_requests |
| 12 | `12_pa_decisions.tsv` | pa_decisions | ~670 | pa_requests, reviewers, payer_policies |
| 13 | `13_appeals.tsv` | appeals | ~85 | pa_decisions |
| 14 | `14_appeal_letters.tsv` | appeal_letters | ~85 | appeals |
| 15 | `15_claims.tsv` | claims | ~255 | pa_decisions, members, providers |

**Total Approximate Rows:** ~8,200

### Other Files

- `health_insurance_prior_authorization_high_data_generator.py` — generator script
- `health_insurance_prior_authorization_high.sqlite` — SQLite database
- `health_insurance_prior_authorization_high_er_document.md` — this document
- `health_insurance_prior_authorization_high_sql_queries.md` — 30 business SQL queries

---

## Usage Examples

### Loading the Database

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

engine = create_engine("sqlite:///health_insurance_prior_authorization_high.sqlite")
```

### Approval Rate by Metal Tier

```sql
SELECT pl.metal_tier,
       COUNT(*)                                                          AS total_decisions,
       SUM(CASE WHEN d.decision = 'approved' THEN 1 ELSE 0 END)          AS approved,
       ROUND(100.0 * SUM(CASE WHEN d.decision = 'approved' THEN 1 ELSE 0 END)
                  / COUNT(*), 2)                                         AS approval_rate_pct
FROM pa_decisions d
JOIN pa_requests r ON d.request_id = r.request_id
JOIN members     m ON r.member_id  = m.member_id
JOIN plans       pl ON m.plan_id   = pl.plan_id
GROUP BY pl.metal_tier
ORDER BY approval_rate_pct DESC;
```

### Top Denial Codes (Structured)

```sql
SELECT je.value AS denial_code, COUNT(*) AS occurrences
FROM pa_decisions d, json_each(d.denial_codes_json) je
WHERE d.denial_codes_json IS NOT NULL
GROUP BY je.value
ORDER BY occurrences DESC;
```

### Appeal Overturn Rate

```sql
SELECT appeal_level,
       COUNT(*)                                       AS total_resolved,
       SUM(CASE WHEN overturned THEN 1 ELSE 0 END)    AS overturned,
       ROUND(100.0 * SUM(CASE WHEN overturned THEN 1 ELSE 0 END)
                  / COUNT(*), 1)                      AS overturn_rate_pct
FROM appeals
WHERE outcome <> 'pending'
GROUP BY appeal_level;
```

---

## Data Quality Notes

- **Reproducibility** — seed 42 across `faker` and `random`. Within a
  single calendar day the generated TSVs are byte-identical; across days
  the row contents shift (because TODAY moves), but row counts and
  distributions stay within the same band.
- **Time anchor** — all timestamps are anchored to `date.today()` at
  generation time. SQL using `DATE('now', '-N days')` returns non-empty
  results because the data is always recentered on the day you regenerate.
- **Realism** — clinical codes (CPT, ICD-10, HCPCS) and denial codes
  (CO-97, N-130, etc.) are real-world identifiers.
- **Completeness** — no NULLs in required columns; nullable columns are
  documented per table.
- **Internal consistency** — every documented invariant was verified after
  generation; see the sanity-check queries in `_sql_queries.md`.

---

**End of ER Documentation**
