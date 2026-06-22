# Cybersecurity - AI Compliance Audit System

## Business Context

This dataset simulates an enterprise-grade AI compliance audit system, targeting organizations that deploy AI/ML models in production. The system helps enterprises track and manage AI compliance, including compliance controls under frameworks such as NIST AI RMF, GDPR, and HIPAA, as well as AI model risk assessment, security incident management, and remediation action workflows.

Primary users include AI Security Engineers, Compliance Auditors, MLOps Engineers, and Risk Management personnel. The data can be used to build compliance dashboards, generate audit reports, track risk mitigation progress, and perform security incident analysis.

## Complexity Level: Medium

- **Number of Tables:** 11 tables
- **Total Records:** ~1,399 rows
- **Relationship Types:** Multiple 1:N foreign-key relationships, 1 M:N bridge table (`model_control_assessment`), including enum tables and optional foreign keys

## Time Anchor Notice

To prevent the dataset from "going stale" and causing SQL queries to lose discriminative power (e.g. Query 19 compares `julianday('now')` with historical snapshot dates), all date fields are dynamically derived from `datetime.now()` at generator run time. This means absolute dates update on every regeneration, while relative offsets to "today" remain consistent.

---

## Imaginary Company Profile

**Sentinel AI Governance** ("Sentinel") is a fictional North American SaaS company that provides an **AI compliance audit & governance platform** for mid-to-large enterprises deploying AI/ML models in production. Sentinel positions itself as the customer's internal "AI compliance hub" — unifying data scattered across MLOps tools, security ticketing systems, and compliance spreadsheets into a single source of truth, so that CISO board updates, compliance-auditor framework audits, and risk-manager remediation tracking all operate on the same factual baseline of "model × control × evidence × remediation".

| Dimension | Setting |
|-----------|---------|
| Customer profile | Banks (subject to SR 11-7 and GDPR), hospitals & insurers (HIPAA), SaaS companies (SOC 2 Type II) |
| Customer size | Mid-to-large enterprises with 30–200 production AI models |
| Platform positioning | "Compliance Single Source of Truth" — does not replace MLOps / SIEM, but aggregates evidence across them |
| Regulatory coverage | NIST AI RMF, GDPR, HIPAA, OWASP AI Top 10, ISO 27001, SOC 2 |
| Data time range | ~18 months of historical activity + current open incidents and in-flight remediations |

This dataset simulates a **single customer tenant** snapshot on the Sentinel platform: 30 internal users, 50 governed AI models, 100 controls across 6 compliance frameworks, plus the assessments performed, incidents discovered, and remediations underway against them.

> **Scale clarification:** The "30–200 production models" range above describes Sentinel's **customer-profile band**, not the scale of this dataset itself. This dataset simulates a single-tenant snapshot at the **low end** of that range (50 models, of which ~12 are in `production`) — corresponding to either a mid-sized enterprise just starting its AI governance journey, or a single business unit of a larger one.

---

## Business Drivers & Regulatory Context

Why is 2024–2026 the inflection point for AI compliance auditing? Laying out the regulatory backdrop helps explain what real-world need this dataset corresponds to:

- **NIST AI RMF 1.0** (released Jan 2023) became the de-facto reference framework for AI risk in the US, explicitly requiring end-to-end traceability of "risk identification → assessment → mitigation → governance".
- **EU AI Act** (passed in 2024, phased into effect from 2026) requires high-risk AI systems to retain technical documentation, risk assessments, and post-market monitoring records.
- **California SB 1047** (2024 frontier-model safety proposal) created internal "compliance-first" pressure inside large US enterprises.
- **SR 11-7** (Federal Reserve & OCC model risk management guidance), originally scoped to statistical models in banks, has been extended by regulators to AI models as LLMs entered credit and fraud workflows.
- **GDPR Article 22** (right to explanation of automated decisions) + **HIPAA** (healthcare data protection) collectively bring "AI handling of personal data" under audit scope.
- **SOC 2 Type II** (continuous-operating-effectiveness audits) imposes specific recordkeeping requirements on AI model audits at SaaS companies.

The cumulative effect: every mid-to-large enterprise needs a "central ledger" to answer "**which model, against which control, was assessed by whom, with what conclusion, and where is the evidence**" — this is the reason the `model_control_assessment` bridge table exists, and the design center of this dataset.

---

## Personas

The 8 `user.role` values can be grouped, by decision level × concerns, into 5 personas. Each persona has its own daily activities, KPIs, and most-used query IDs:

| Persona | Roles included | Daily activities | KPIs they care about | Common queries |
|---------|---------------|------------------|---------------------|----------------|
| **Executive / C-Level**<br/>(CISO / CTO) | (not a `user` role; expressed through reporting structure) | Quarterly board updates, regulator engagement, budget decisions | High-risk model share, open CRITICAL incidents, overall compliance rate | Q1, Q17, Q20 |
| **Compliance Manager** | Compliance Auditor (managerial track) | Framework audit progress, coverage tracking, reporting to CIO | Coverage Rate, Compliance Rate, Audit Coverage Gap | Q2, Q14, Q19 |
| **Risk Manager** | Risk Manager | Risk-score management, remediation decisions, single-point-of-risk identification | NOT_STARTED high-risk count, owner concentration | Q3, Q11 |
| **Operations / Frontline** | MLOps Engineer, DevOps Engineer, Compliance Auditor (execution track) | Daily remediation follow-up, overdue chasing, morning standup | High-priority backlog, days overdue, completion rate | Q5, Q8, Q9, Q13, Q18 |
| **Analyst / Investigator** | Security Analyst, Data Scientist, Product Manager | Incident trend analysis, root-cause investigation, cross-entity forensics | Monthly incident trend, type×severity matrix, user-operation timeline | Q4, Q6, Q10, Q12, Q15, Q16 |
| **HR / Org** | Department managers (external interface) | Account cleanup, activity assessment | Department active rate | Q7 |

> **Note:** "Executive" is not an enum value of `user.role`. It denotes the leadership tier implied by reporting relationships and is expressed through queries rather than data modeling.

---

## Capability Matrix

This dataset supports the following 7 analytical capabilities. Each capability spans a specific set of tables and forms an independent "question chain":

| Capability | Example business questions | Tables involved |
|------------|--------------------------|----------------|
| **Compliance dashboard** | "High-risk model share, unmitigated risks, open incidents, overdue remediations" | ai_model, risk_assessment, security_incident, remediation_action, control_status |
| **Framework compliance assessment** | "How many controls has NIST AI RMF covered? What's the compliance rate?" | compliance_framework, compliance_control, model_control_assessment |
| **Risk-score pipeline** | "Which models have the highest risk_score? What's the average likelihood × impact × weight?" | ai_model, risk_assessment, risk_category |
| **Incident response workflow** | "Incident MTTR, type×severity distribution, root cause analysis" | security_incident, remediation_action, control_status |
| **Remediation tracking** | "Remediation completion rate, overdue list, assignee workload" | remediation_action, control_status, compliance_control, user |
| **Audit forensics** | "What operations did a given user perform? Which entity was modified by whom and when?" | audit_log, user, ai_model |
| **Model governance** | "Time from model registration to first audit, long-unaudited models" | ai_model, model_control_assessment, user |

---

## Temporal Layers

The time data in this dataset can be partitioned into three layers — "historical / current / future window". Understanding these layers helps shape queries:

| Layer | Time window | Entities | Typical queries |
|------|------------|----------|-----------------|
| **Historical baseline** | 12–18 months ago | RESOLVED/CLOSED incidents, COMPLETED remediations, historical assessments | Q4 (monthly trend), Q8 (MTTR) |
| **Currently active** | 0–6 months ago | OPEN/INVESTIGATING/CONTAINED incidents, IN_PROGRESS/PENDING remediations, recent assessments | Q3, Q9, Q13, Q20 |
| **Unaudited window** | 6+ months ago or NULL | Active models with stale or missing audits | Q19 |
| **Forward-looking** | +1 to +90 days from today | `remediation_action.due_date` not yet due, `next_review_date` | Q9 (days_until_due) |

Because of the dynamic time anchor, every regeneration slides all three layers forward toward "today" while preserving the relative structure.

---

## KPI Dictionary

The table below lists Sentinel's core KPIs. Each KPI is given as: formula (using actual fields in the dataset), business interpretation, and the corresponding query ID:

| KPI | Formula | Interpretation | Query |
|-----|---------|---------------|-------|
| **Assessment Coverage Rate** | `COUNT(DISTINCT mca.control_id) / COUNT(DISTINCT cc.id)` | Share of controls under a framework that have been assessed at least once — measures "is the audit done" | Q14 |
| **Compliance Rate**<br/>(applicable scope) | `SUM(status=COMPLIANT) / SUM(status != NOT_APPLICABLE)` | Compliance health within the applicable scope. **Denominator excludes NOT_APPLICABLE** | Q14 |
| **Audit Coverage Gap** | `COUNT(active_models WHERE last_audit_date IS NULL OR julianday('now') - julianday(last_audit_date) > 180)` | Long-unaudited active models. Healthy when < 30% | Q19 |
| **MTTR** (Mean Time To Resolve) | `AVG((julianday(resolved_at) - julianday(reported_at)) * 24)` hours | Average incident resolution time, a key SLA metric | Q8 |
| **Remediation Completion Rate** | `SUM(status_id=3) / COUNT(*)` | Remediation completion rate, an operational KPI | Q5 |
| **High-Risk Model Share** | `COUNT(risk_tier IN ('CRITICAL','HIGH')) / COUNT(*)` over active models | High-risk model share, a board-level indicator | Q1, Q17, Q20 |
| **Risk Score** | `likelihood_score × impact_score × severity_weight` | Composite risk score per assessment (range 0.9 – 45) | Q3, Q6, Q11, Q17 |
| **Overdue Remediation Count** | `COUNT(due_date < date('now') AND is_terminal=0)` | Overdue remediation count, reported to management weekly | Q13, Q20 |
| **Open Incident Count** | `COUNT(status NOT IN ('RESOLVED','CLOSED'))` | Unclosed incident count | Q20 |
| **Owner Concentration Risk** | CRITICAL + HIGH model count per single owner | Single-point-of-risk for model owners | Q11 |
| **Assignee Workload** | `COUNT(*) PER assigned_to_id` | Number of remediations per assignee, measures overload | Q18 |

---

## Numeric Snapshot (Reference Distributions)

Key numeric facts from the 1,399 rows of this dataset (based on fixed `RANDOM_SEED=42`; actual values fluctuate ~±5% across reruns):

### Entity scale

| Entity | Rows | Notes |
|--------|------|-------|
| Compliance frameworks | 6 | NIST AI RMF / GDPR / HIPAA / OWASP_AI / ISO 27001 / SOC 2 |
| Risk categories | 8 | Includes ADVERSARIAL (highest weight 1.8) and EXPLAINABILITY (lowest 0.9) |
| Users | 30 | Across 8 roles / 6 departments |
| AI models | 50 | ~12 in `production` environment |
| Compliance controls | 100 | Distributed across 6 frameworks and 6 categories |
| Risk assessments | 200 | ~4 risk_assessment rows per model on average |
| Model × Control assessments (MCA) | 300 | Covers ~94 of 100 controls; all (model, control) pairs unique |
| Audit log | 500 | Across 11 action_types, polymorphic across 8 entity_types |
| Security incidents | 80 | Across 8 incident_types and 4 severity tiers |
| Remediation actions | 120 | 60% triggered by incidents, 40% by risk assessments, **XOR strict** |

### Key ratios (reference values)

| Metric | Actual range | Design target |
|--------|------------|---------------|
| High-risk model share | ~30–40% | Weighted distribution expects 40% (HIGH+CRITICAL) |
| Query 19 hit rate (models needing audit) | ~20–25% | Design target 20–30%, retains discriminative power |
| Compliance Rate (by framework) | ~45–65% | Reflects "many problems found vs. healthy" |
| MCA NOT_APPLICABLE share | ~9–10% | Weighted 10% |
| Remediation completion rate | ~18–20% | COMPLETED share under uniform 5-state distribution |
| RESOLVED+CLOSED incident share | ~40% | 2/5 under uniform distribution (accepted simplification) |
| Mutual-exclusion violations | 0 | XOR strictly enforced |
| Temporal violations | 0 | Cross-table derivation hard-constrained |

### Time spans (typical distributions under dynamic anchor)

| Field | Distribution |
|-------|--------------|
| user.created_at | 2 months – 2 years ago |
| ai_model.created_at | 1 month – 1.5 years ago |
| security_incident.reported_at | 0 – 12 months ago |
| risk_assessment.assessed_at | 0 – 12 months ago |
| remediation_action.created_at | Upstream incident/assessment + 1–30 days |
| remediation_action.completed_at | Always ≤ NOW (double-clamp guarantee) |

---

## Typical Business Scenarios (User Stories)

The 5 scenarios below put the dataset "back into" real daily workflows, demonstrating how 11 tables combined support these flows:

### Scenario 1: Monday standup — Operations Manager
"How many remediations are overdue this week? Who has the most on their plate? What's urgent among the high-priority items?"
→ Query 13 (overdue list) + Query 18 (assignee workload) + Query 9 (high-priority pending)

### Scenario 2: Quarterly board — CISO update
"What's our high-risk model share? How many CRITICAL incidents remain open? Where is our compliance risk exposure in the next 6 months?"
→ Query 20 (key metrics dashboard) + Query 1 (high-risk overview) + Query 17 (production risk summary)

### Scenario 3: New framework launch — Compliance Manager
"How many NIST AI RMF controls have we assessed? What's the compliance rate? Which controls remain unassessed?"
→ Query 14 (framework coverage & rate) + Query 2 (framework control distribution) + Query 19 (audit-coverage check)

### Scenario 4: Incident response — Security Analyst
"How many PROMPT_INJECTION incidents last month? Average time to resolve? What's the relationship between type and severity?"
→ Query 4 (monthly trend) + Query 8 (MTTR) + Query 15 (type×severity cross-analysis)

### Scenario 5: Compliance forensics — Compliance Auditor
"What did user ID=5 do last month? Any unauthorized EXPORT operations?" + "Which high-risk assessments remain unmitigated?"
→ Query 16 (user operation trail) + Query 10 (action-type distribution) + Query 3 (unmitigated high-risk)

---

## Entity Relationship Diagram

```mermaid
erDiagram
    COMPLIANCE_FRAMEWORK ||--o{ COMPLIANCE_CONTROL : "defines"
    RISK_CATEGORY ||--o{ RISK_ASSESSMENT : "categorizes"
    CONTROL_STATUS ||--o{ REMEDIATION_ACTION : "tracks"
    USER ||--o{ AI_MODEL : "owns"
    USER ||--o{ RISK_ASSESSMENT : "performs"
    USER ||--o{ AUDIT_LOG : "generates"
    USER ||--o{ SECURITY_INCIDENT : "reports"
    USER ||--o{ REMEDIATION_ACTION : "is responsible for"
    USER ||--o{ MODEL_CONTROL_ASSESSMENT : "assesses"
    AI_MODEL ||--o{ RISK_ASSESSMENT : "is assessed by"
    AI_MODEL ||--o{ AUDIT_LOG : "is recorded in"
    AI_MODEL ||--o{ SECURITY_INCIDENT : "is affected by"
    AI_MODEL ||--o{ MODEL_CONTROL_ASSESSMENT : "is evaluated by"
    COMPLIANCE_CONTROL ||--o{ MODEL_CONTROL_ASSESSMENT : "is evaluated by"
    SECURITY_INCIDENT ||--o{ REMEDIATION_ACTION : "triggers"
    RISK_ASSESSMENT ||--o{ REMEDIATION_ACTION : "triggers"
    COMPLIANCE_CONTROL ||--o{ REMEDIATION_ACTION : "is implemented by"

    COMPLIANCE_FRAMEWORK {
        int id PK
        string code UK
        string name
        text description
        string version
        datetime effective_date
    }

    RISK_CATEGORY {
        int id PK
        string code UK
        string name
        float severity_weight
        text description
    }

    CONTROL_STATUS {
        int id PK
        string code UK
        string name
        boolean is_terminal
    }

    USER {
        int id PK
        string email UK
        string full_name
        string role
        string department
        boolean is_active
        datetime created_at
    }

    AI_MODEL {
        int id PK
        string model_name
        string version
        string model_type
        string deployment_env
        int owner_id FK
        string risk_tier
        text description
        datetime created_at
        datetime last_audit_date
        boolean is_active
    }

    COMPLIANCE_CONTROL {
        int id PK
        string control_id UK
        int framework_id FK
        string name
        text description
        string category
        string priority
    }

    RISK_ASSESSMENT {
        int id PK
        int ai_model_id FK
        int risk_category_id FK
        int assessor_id FK
        int likelihood_score
        int impact_score
        float risk_score
        string mitigation_status
        text findings
        datetime assessed_at
    }

    MODEL_CONTROL_ASSESSMENT {
        int id PK
        int ai_model_id FK
        int control_id FK
        int assessor_id FK
        string compliance_status
        text evidence_summary
        datetime assessed_at
        datetime next_review_date
    }

    AUDIT_LOG {
        int id PK
        datetime timestamp
        int user_id FK
        int ai_model_id FK
        string action_type
        string entity_type
        int entity_id
        text details
        string ip_address
    }

    SECURITY_INCIDENT {
        int id PK
        string incident_id UK
        int ai_model_id FK
        int reported_by_id FK
        string incident_type
        string severity
        string status
        text description
        text root_cause
        datetime reported_at
        datetime resolved_at
    }

    REMEDIATION_ACTION {
        int id PK
        int incident_id FK
        int risk_assessment_id FK
        int control_id FK
        int assigned_to_id FK
        int status_id FK
        string title
        text description
        datetime due_date
        datetime created_at
        datetime completed_at
    }
```

---

## Table Definitions

### 1. compliance_framework

**Description:** Compliance framework reference table, storing AI governance standards such as NIST AI RMF, GDPR, and HIPAA.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Framework short code (e.g. NIST_AI_RMF) |
| name | VARCHAR(100) | NOT NULL | Full framework name |
| description | TEXT | | Detailed description |
| version | VARCHAR(20) | | Framework version |
| effective_date | DATETIME | | Effective date |

**Foreign keys:** None

**Full enumeration (6 entries):**

| id | code | Description |
|----|------|-------------|
| 1 | NIST_AI_RMF | NIST AI Risk Management Framework |
| 2 | GDPR | EU General Data Protection Regulation |
| 3 | HIPAA | US Health Insurance Portability and Accountability Act |
| 4 | OWASP_AI | OWASP AI Security Top 10 |
| 5 | ISO_27001 | ISO/IEC 27001 Information Security |
| 6 | SOC2 | SOC 2 Type II audit standard |

**Simplification notice (known deviation):** In the real world, the same control may map to multiple frameworks simultaneously (e.g. NIST AC-2 also satisfies ISO 27001). At Medium complexity we simplify `compliance_control.framework_id` to 1:N (each control belongs to exactly one framework). M:N framework mapping can be added in an extended version.

---

### 2. risk_category

**Description:** Enumeration of AI risk categories, defining each risk type and its severity weight.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(30) | UNIQUE, NOT NULL | Category code |
| name | VARCHAR(100) | NOT NULL | Category name |
| severity_weight | FLOAT | NOT NULL | Risk score weight (0.9-1.8) |
| description | TEXT | | Category description |

**Foreign keys:** None

**Full enumeration (8 entries):**

| id | code | name | severity_weight |
|----|------|------|-----------------|
| 1 | DATA_PRIVACY | Data Privacy Violation | 1.5 |
| 2 | MODEL_BIAS | Algorithmic Bias | 1.3 |
| 3 | ADVERSARIAL | Adversarial Attack | 1.8 |
| 4 | DATA_DRIFT | Data Drift | 1.0 |
| 5 | MODEL_INVERSION | Model Inversion Attack | 1.6 |
| 6 | PROMPT_INJECTION | Prompt Injection | 1.7 |
| 7 | SUPPLY_CHAIN | Supply Chain Vulnerability | 1.4 |
| 8 | EXPLAINABILITY | Lack of Explainability | 0.9 |

---

### 3. control_status

**Description:** Enumeration of control statuses, used to track remediation action progress.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Status code |
| name | VARCHAR(50) | NOT NULL | Display name |
| is_terminal | BOOLEAN | DEFAULT FALSE | Whether this is a terminal state |

**Foreign keys:** None

**Full enumeration (5 entries):**

| id | code | name | is_terminal |
|----|------|------|-------------|
| 1 | PENDING | Pending Review | false |
| 2 | IN_PROGRESS | In Progress | false |
| 3 | COMPLETED | Completed | true |
| 4 | DEFERRED | Deferred | false |
| 5 | CANCELLED | Cancelled | true |

---

### 4. user

**Description:** System users, including auditors, engineers, managers, and other roles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| email | VARCHAR(100) | UNIQUE, NOT NULL | User email |
| full_name | VARCHAR(100) | NOT NULL | Full name |
| role | VARCHAR(50) | NOT NULL | Job title / role |
| department | VARCHAR(50) | NOT NULL | Department |
| is_active | BOOLEAN | DEFAULT TRUE | Whether the user is active |
| created_at | DATETIME | NOT NULL | Creation time |

**Foreign keys:** None

**Full role enumeration (8 roles):**
- AI Security Engineer (Engineering)
- Compliance Auditor (Compliance)
- Data Scientist (Data Science)
- MLOps Engineer (Engineering)
- Risk Manager (Risk Management)
- Security Analyst (Security)
- Product Manager (Product)
- DevOps Engineer (Engineering)

**Full department enumeration (6 departments):** `Engineering`, `Compliance`, `Data Science`, `Risk Management`, `Security`, `Product`.
(Role → department is an N:1 mapping: Engineering contains 3 roles [AI Security Engineer / MLOps Engineer / DevOps Engineer]; the others map 1:1. When Query 7 groups by `department`, it ends up with exactly 6 buckets.)

**Sample data:**

| id | email | full_name | role | department |
|----|-------|-----------|------|------------|
| 1 | john.doe@example.com | John Doe | AI Security Engineer | Engineering |
| 2 | jane.smith@example.com | Jane Smith | Compliance Auditor | Compliance |

---

### 5. ai_model

**Description:** AI/ML model registry, recording all AI models deployed or being developed within the organization.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| model_name | VARCHAR(100) | NOT NULL | Model name |
| version | VARCHAR(20) | NOT NULL | Semantic version |
| model_type | VARCHAR(50) | NOT NULL | Model type (Classification, LLM, etc.) |
| deployment_env | VARCHAR(30) | NOT NULL | Deployment environment |
| owner_id | INTEGER | FK → user.id | Model owner |
| risk_tier | VARCHAR(20) | NOT NULL | Risk tier |
| description | TEXT | | Model description |
| created_at | DATETIME | NOT NULL | Registration date |
| last_audit_date | DATETIME | | Last audit date |
| is_active | BOOLEAN | DEFAULT TRUE | Whether the model is active |

**Foreign keys:**
- `owner_id` → `user.id`

**deployment_env enumeration:** `production`, `staging`, `development`, `canary` (note: all lowercase; SQL comparisons are case-sensitive)

**model_type enumeration:** `Classification`, `Regression`, `NLP`, `Computer Vision`, `Recommendation`, `Anomaly Detection`, `LLM`, `Embedding`

**Sample data:**

| id | model_name | version | model_type | risk_tier | deployment_env |
|----|------------|---------|------------|-----------|----------------|
| 1 | FraudDetector_XYZ | v2.1.15 | Classification | HIGH | production |
| 2 | ChatBot_ABC | v1.0.5 | LLM | CRITICAL | staging |

---

### 6. compliance_control

**Description:** Compliance control catalog, mapping to specific framework requirements.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| control_id | VARCHAR(30) | UNIQUE, NOT NULL | Control identifier |
| framework_id | INTEGER | FK → compliance_framework.id | Owning framework |
| name | VARCHAR(200) | NOT NULL | Control name |
| description | TEXT | | Detailed description |
| category | VARCHAR(50) | NOT NULL | Category |
| priority | VARCHAR(20) | NOT NULL | Priority |

**Foreign keys:**
- `framework_id` → `compliance_framework.id`

**Full category enumeration (6 categories):**
- Governance
- Data Management
- Model Development
- Deployment
- Monitoring
- Incident Response

**Full priority enumeration (4 tiers):** `P1-Critical`, `P2-High`, `P3-Medium`, `P4-Low`

**Sample data:**

| id | control_id | framework_id | name | category | priority |
|----|------------|--------------|------|----------|----------|
| 1 | NIST-GOV-001 | 1 | Implement automated validation for AI model inputs | Governance | P1-Critical |
| 2 | GDPR-DAT-002 | 2 | Establish continuous monitoring for model performance | Data Management | P2-High |

---

### 7. risk_assessment

**Description:** Records AI model risk assessments, capturing the results of each risk evaluation.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| ai_model_id | INTEGER | FK → ai_model.id | Model being assessed |
| risk_category_id | INTEGER | FK → risk_category.id | Risk category |
| assessor_id | INTEGER | FK → user.id | Assessor |
| likelihood_score | INTEGER | NOT NULL | Likelihood score (1-5) |
| impact_score | INTEGER | NOT NULL | Impact score (1-5) |
| risk_score | FLOAT | NOT NULL | Composite risk score |
| mitigation_status | VARCHAR(30) | NOT NULL | Mitigation status |
| findings | TEXT | | Assessment findings |
| assessed_at | DATETIME | NOT NULL | Assessment date |

**Foreign keys:**
- `ai_model_id` → `ai_model.id`
- `risk_category_id` → `risk_category.id`
- `assessor_id` → `user.id`

**Risk score formula:** `risk_score = likelihood_score * impact_score * severity_weight`

**Full mitigation_status enumeration (5 values):** `NOT_STARTED`, `IN_PROGRESS`, `MITIGATED`, `ACCEPTED`, `TRANSFERRED`

**Findings examples:**
- `Model shows elevated risk in edge case handling scenarios requiring attention.`
- `Assessment identified compliance gap related to data preprocessing that needs mitigation.`
- `Review found potential bias patterns affecting inference pipeline components.`
- `Analysis detected vulnerability in access controls requiring control implementation.`

**Sample data:**

| id | ai_model_id | risk_category_id | likelihood_score | impact_score | risk_score | mitigation_status |
|----|-------------|------------------|------------------|--------------|------------|-------------------|
| 1 | 5 | 3 | 4 | 5 | 36.0 | IN_PROGRESS |
| 2 | 12 | 1 | 2 | 3 | 9.0 | MITIGATED |

---

### 8. model_control_assessment

**Description:** Model × control compliance assessment bridge table (M:N). Compliance auditors assess each model against every applicable control, recording the compliance conclusion ("does this model satisfy this control?"), an evidence summary, the assessment timestamp, and the next planned review date. This is the core action record of AI compliance auditing, making "model–control compliance" a first-class queryable entity.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| ai_model_id | INTEGER | FK → ai_model.id, NOT NULL | Model being assessed |
| control_id | INTEGER | FK → compliance_control.id, NOT NULL | Control being assessed |
| assessor_id | INTEGER | FK → user.id, NOT NULL | Assessor |
| compliance_status | VARCHAR(30) | NOT NULL | Compliance conclusion |
| evidence_summary | TEXT | | Evidence summary (pointer to the evidence chain in a real system) |
| assessed_at | DATETIME | NOT NULL | Assessment time |
| next_review_date | DATETIME | | Planned next review time |

**Foreign keys:**
- `ai_model_id` → `ai_model.id`
- `control_id` → `compliance_control.id`
- `assessor_id` → `user.id`

**Full compliance_status enumeration (4 values):**
- `COMPLIANT` (50%)
- `PARTIALLY_COMPLIANT` (25%)
- `NON_COMPLIANT` (15%)
- `NOT_APPLICABLE` (10%)

**Uniqueness constraint (enforced by the generator, not declared in schema):** Each `(ai_model_id, control_id)` pair appears at most once per generation. Production systems typically add a `UNIQUE(ai_model_id, control_id, assessed_at)` composite constraint to support historical assessments; this dataset omits it for simplicity.

**Sample data:**

> ⚠️ The dates below are placeholders chosen at documentation time (intended to be roughly 3-4 months before "today"). Because the dataset uses a **dynamic time anchor** (`datetime.now()` at generator run time), actual dates in sqlite shift with each regeneration. The table demonstrates **field structure and data shape** and does not correspond 1:1 to the generated sqlite contents.

| id | ai_model_id | control_id | compliance_status | assessed_at | next_review_date |
|----|-------------|------------|-------------------|-------------|------------------|
| 1 | 12 | 35 | COMPLIANT | 2026-03-12 | 2026-09-08 |
| 2 | 7 | 18 | PARTIALLY_COMPLIANT | 2026-02-01 | 2026-08-15 |

---

### 9. audit_log

**Description:** System audit log, providing a complete trace of every compliance-related operation.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| timestamp | DATETIME | NOT NULL | Operation timestamp |
| user_id | INTEGER | FK → user.id | Acting user |
| ai_model_id | INTEGER | FK → ai_model.id, NULLABLE | Associated model (nullable) |
| action_type | VARCHAR(50) | NOT NULL | Action type |
| entity_type | VARCHAR(50) | NOT NULL | Entity type (polymorphic) |
| entity_id | INTEGER | | Entity ID (polymorphic FK, no schema constraint) |
| details | TEXT | | Operation details |
| ip_address | VARCHAR(45) | | Client IP |

**Foreign keys:**
- `user_id` → `user.id`
- `ai_model_id` → `ai_model.id` (nullable)

**Polymorphic (entity_type, entity_id) field notes:** This is **an intentional polymorphic reference**. `entity_id` has no schema-level FK constraint because different `entity_type` values point to different tables. The generator guarantees that `entity_id` falls within the real id range of the corresponding table (e.g. `entity_id ∈ [1, 30]` when `entity_type='USER'`), so consumers can manually join back to the real record via `(entity_type, entity_id)`. The synthetic type `entity_type='REPORT'` has no backing table; it represents "export report" operations and uses a synthetic id range of 1-50.

**Full action_type enumeration (11 values):** `CREATE`, `UPDATE`, `DELETE`, `VIEW`, `EXPORT`, `APPROVE`, `REJECT`, `DEPLOY`, `ROLLBACK`, `ASSESS`, `REMEDIATE`

**Full entity_type enumeration (8 values):** `AI_MODEL`, `RISK_ASSESSMENT`, `COMPLIANCE_CONTROL`, `SECURITY_INCIDENT`, `REMEDIATION_ACTION`, `USER`, `MODEL_CONTROL_ASSESSMENT`, `REPORT`

**ip_address notes:** The VARCHAR(45) width reserves room for IPv6 (including IPv4-mapped form), but the current generator only produces IPv4 strings (`fake.ipv4()`); all actual values are ≤ 15 characters long.

**Temporal constraint:** `timestamp` is strictly later than `user.created_at`; if `ai_model_id` is non-null, it is also strictly later than that `ai_model.created_at`.

**Sample data:**

> ⚠️ The dates below are placeholders chosen at documentation time. Because the dataset uses a **dynamic time anchor** (`datetime.now()` at generator run time), actual dates in sqlite shift with each regeneration. The table demonstrates **field structure and data shape** only.

| id | timestamp | user_id | action_type | entity_type | details |
|----|-----------|---------|-------------|-------------|---------|
| 1 | 2026-05-15 10:30:00 | 5 | CREATE | AI_MODEL | User performed create on ai model record |
| 2 | 2026-05-15 14:22:00 | 3 | ASSESS | RISK_ASSESSMENT | Action assess completed for risk assessment entity |

---

### 10. security_incident

**Description:** AI system security incident table, recording attacks, breaches, and other security issues.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| incident_id | VARCHAR(30) | UNIQUE, NOT NULL | Incident identifier (year derived from `reported_at.year`) |
| ai_model_id | INTEGER | FK → ai_model.id | Affected model |
| reported_by_id | INTEGER | FK → user.id | Reporter |
| incident_type | VARCHAR(50) | NOT NULL | Incident type |
| severity | VARCHAR(20) | NOT NULL | Severity level |
| status | VARCHAR(30) | NOT NULL | Current status |
| description | TEXT | NOT NULL | Incident description |
| root_cause | TEXT | | Root cause analysis (populated only when RESOLVED/CLOSED) |
| reported_at | DATETIME | NOT NULL | Report time |
| resolved_at | DATETIME | | Resolution time |

**Foreign keys:**
- `ai_model_id` → `ai_model.id`
- `reported_by_id` → `user.id`

**Full incident_type enumeration (8 types):**
- ADVERSARIAL_ATTACK
- DATA_BREACH
- PROMPT_INJECTION
- MODEL_THEFT
- UNAUTHORIZED_ACCESS
- DATA_POISONING
- API_ABUSE
- INSIDER_THREAT

**Full status enumeration (5 values):** `OPEN`, `INVESTIGATING`, `CONTAINED`, `RESOLVED`, `CLOSED`

**incident_id format:** `INC-{YYYY}-{NNNN}`, where `YYYY` is derived from `reported_at.year` (no longer hard-coded to 2023).

**Sample data:**

| id | incident_id | ai_model_id | incident_type | severity | status |
|----|-------------|-------------|---------------|----------|--------|
| 1 | INC-2026-0001 | 12 | PROMPT_INJECTION | HIGH | INVESTIGATING |
| 2 | INC-2026-0002 | 5 | ADVERSARIAL_ATTACK | CRITICAL | RESOLVED |

---

### 11. remediation_action

**Description:** Remediation action table, tracking corrective measures for security incidents and risk findings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| incident_id | INTEGER | FK → security_incident.id, NULLABLE | Linked incident |
| risk_assessment_id | INTEGER | FK → risk_assessment.id, NULLABLE | Linked assessment |
| control_id | INTEGER | FK → compliance_control.id | Control being implemented |
| assigned_to_id | INTEGER | FK → user.id | Assignee |
| status_id | INTEGER | FK → control_status.id | Current status |
| title | VARCHAR(200) | NOT NULL | Action title |
| description | TEXT | | Action details |
| due_date | DATETIME | NOT NULL | Due date |
| created_at | DATETIME | NOT NULL | Creation time |
| completed_at | DATETIME | | Completion time |

**Foreign keys:**
- `incident_id` → `security_incident.id` (nullable)
- `risk_assessment_id` → `risk_assessment.id` (nullable)
- `control_id` → `compliance_control.id`
- `assigned_to_id` → `user.id`
- `status_id` → `control_status.id`

**Strict mutual-exclusion rule:** `incident_id` and `risk_assessment_id` are **exactly-one non-null** (XOR). Each remediation action must reference one upstream source (an incident or a risk assessment) and only one—they cannot both be null and cannot both be set.

**Sample data:**

| id | incident_id | risk_assessment_id | control_id | title | status_id |
|----|-------------|-------------------|------------|-------|-----------|
| 1 | 5 | NULL | 12 | Implement input validation to address identified vulnerability | 2 |
| 2 | NULL | 23 | 8 | Configure automated scanning monitoring for early detection | 3 |

---

## Data Generation Rules

### Business Logic Constraints

1. **Risk score formula:** `risk_score = likelihood_score * impact_score * severity_weight`
2. **Temporal ordering:**
   - `reported_at < resolved_at` (for resolved incidents)
   - `ai_model.created_at > owner.created_at`
   - `risk_assessment.assessed_at > ai_model.created_at`
   - `model_control_assessment.assessed_at > ai_model.created_at`
   - `security_incident.reported_at > ai_model.created_at`
   - `audit_log.timestamp > user.created_at` (acting user must exist)
   - `audit_log.timestamp > ai_model.created_at` (when a model is referenced)
   - `remediation_action.created_at > incident.reported_at` OR `> risk_assessment.assessed_at` (upstream-triggered)
   - `remediation_action.completed_at ≤ NOW` and `> created_at`
3. **Completion logic:** `completed_at` is set only when `status_id = 3` (COMPLETED)
4. **Mutual exclusion (XOR):** `remediation_action.incident_id` and `risk_assessment_id` have exactly one non-null
5. **Foreign-key integrity:** Every FK must reference an existing parent record
6. **Polymorphic entity_id:** Aligned with `entity_type`, falls within the target table's id range (no schema-level FK constraint)
7. **incident_id year:** Derived from `reported_at.year`; cross-year incidents automatically receive the correct year prefix

### Distribution Rules

| Field | Distribution |
|-------|--------------|
| ai_model.risk_tier | Weighted: HIGH(30%), MEDIUM(35%), LOW(25%), CRITICAL(10%) |
| security_incident.severity | Weighted: CRITICAL(10%), HIGH(25%), MEDIUM(40%), LOW(25%) |
| ai_model.is_active | 85% true, 15% false |
| user.is_active | 90% true, 10% false |
| risk_assessment.mitigation_status | Uniform across 5 states (NOT_STARTED / IN_PROGRESS / MITIGATED / ACCEPTED / TRANSFERRED) |
| model_control_assessment.compliance_status | Weighted: COMPLIANT(50%), PARTIALLY_COMPLIANT(25%), NON_COMPLIANT(15%), NOT_APPLICABLE(10%) |
| ai_model.last_audit_date | 20% NULL (never audited); among audited models, those with age ≥ 220 days have a 50% chance of being stale (>180 days ago), otherwise recent (≤180 days) |
| security_incident.status | Uniform across 5 states (accepted simplification; in practice RESOLVED+CLOSED is usually 60-80%) |
| audit_log.ai_model_id | 70% non-null, 30% model-agnostic |
| remediation_action.incident_id vs risk_assessment_id | 60% linked to an incident, 40% linked to a risk assessment |

### Faker Strategies

| Field pattern | Faker method / strategy |
|---------------|------------------------|
| email | `fake.unique.email()` |
| full_name | `fake.name()` |
| ip_address | `fake.ipv4()` (IPv4 only; VARCHAR(45) reserves room for IPv6) |
| description | `fake.paragraph(nb_sentences=2)` |
| findings | Templated random combinations (see findings examples above) |
| evidence_summary | Templated random combinations (method × artifact) |
| model_name | Prefix + `fake.lexify('???').upper()` |

---

## File Manifest

| # | Filename | Table | Rows | Dependencies |
|---|----------|-------|------|--------------|
| 01 | 01_compliance_framework.tsv | compliance_framework | 6 | none |
| 02 | 02_risk_category.tsv | risk_category | 8 | none |
| 03 | 03_control_status.tsv | control_status | 5 | none |
| 04 | 04_user.tsv | user | 30 | none |
| 05 | 05_ai_model.tsv | ai_model | 50 | user |
| 06 | 06_compliance_control.tsv | compliance_control | 100 | compliance_framework |
| 07 | 07_risk_assessment.tsv | risk_assessment | 200 | ai_model, risk_category, user |
| 08 | 08_model_control_assessment.tsv | model_control_assessment | 300 | ai_model, compliance_control, user |
| 09 | 09_audit_log.tsv | audit_log | 500 | user, ai_model |
| 10 | 10_security_incident.tsv | security_incident | 80 | ai_model, user |
| 11 | 11_remediation_action.tsv | remediation_action | 120 | security_incident, risk_assessment, compliance_control, user, control_status |

**Total records:** ~1,399 rows

### TSV File Contract

If consuming the TSV files directly (e.g. importing into another database or reading with polars/pandas) instead of going through SQLite, note the following implicit conventions (determined by the generator's `polars.DataFrame.write_csv(..., separator="\t")`):

| Aspect | Convention |
|--------|------------|
| Encoding | UTF-8 (no BOM) |
| Field separator | tab (`\t`) |
| Line terminator | LF (`\n`) |
| Header | First row; column names match the table definitions in this ER document |
| NULL representation | Empty string (a `nullable=True` field with no value is written as empty) |
| Boolean type | String `true` / `false` (lowercase) |
| Datetime | ISO 8601 string, e.g. `2026-06-20T15:30:00` (second precision) |
| Floats | Plain decimal strings (e.g. `36.0`, no scientific notation) |
| Load order | Strictly follow the topological order indicated by filename prefixes 01..11, otherwise FK constraints will fail |

Downstream consumers should treat empty strings as NULL (the generator does the same conversion when loading into SQLite).

---

## Database Schema (SQLite DDL)

```sql
-- Auto-generated DDL for reference
CREATE TABLE compliance_framework (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    version VARCHAR(20),
    effective_date DATETIME
);

CREATE TABLE risk_category (
    id INTEGER PRIMARY KEY,
    code VARCHAR(30) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    severity_weight FLOAT NOT NULL,
    description TEXT
);

CREATE TABLE control_status (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(50) NOT NULL,
    is_terminal BOOLEAN DEFAULT FALSE
);

CREATE TABLE user (
    id INTEGER PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    department VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME NOT NULL
);

CREATE TABLE ai_model (
    id INTEGER PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    version VARCHAR(20) NOT NULL,
    model_type VARCHAR(50) NOT NULL,
    deployment_env VARCHAR(30) NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES user(id),
    risk_tier VARCHAR(20) NOT NULL,
    description TEXT,
    created_at DATETIME NOT NULL,
    last_audit_date DATETIME,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE compliance_control (
    id INTEGER PRIMARY KEY,
    control_id VARCHAR(30) UNIQUE NOT NULL,
    framework_id INTEGER NOT NULL REFERENCES compliance_framework(id),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    priority VARCHAR(20) NOT NULL
);

CREATE TABLE risk_assessment (
    id INTEGER PRIMARY KEY,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    risk_category_id INTEGER NOT NULL REFERENCES risk_category(id),
    assessor_id INTEGER NOT NULL REFERENCES user(id),
    likelihood_score INTEGER NOT NULL,
    impact_score INTEGER NOT NULL,
    risk_score FLOAT NOT NULL,
    mitigation_status VARCHAR(30) NOT NULL,
    findings TEXT,
    assessed_at DATETIME NOT NULL
);

CREATE TABLE model_control_assessment (
    id INTEGER PRIMARY KEY,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    control_id INTEGER NOT NULL REFERENCES compliance_control(id),
    assessor_id INTEGER NOT NULL REFERENCES user(id),
    compliance_status VARCHAR(30) NOT NULL,
    evidence_summary TEXT,
    assessed_at DATETIME NOT NULL,
    next_review_date DATETIME
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    user_id INTEGER NOT NULL REFERENCES user(id),
    ai_model_id INTEGER REFERENCES ai_model(id),
    action_type VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id INTEGER,
    details TEXT,
    ip_address VARCHAR(45)
);

CREATE TABLE security_incident (
    id INTEGER PRIMARY KEY,
    incident_id VARCHAR(30) UNIQUE NOT NULL,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    reported_by_id INTEGER NOT NULL REFERENCES user(id),
    incident_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL,
    description TEXT NOT NULL,
    root_cause TEXT,
    reported_at DATETIME NOT NULL,
    resolved_at DATETIME
);

CREATE TABLE remediation_action (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER REFERENCES security_incident(id),
    risk_assessment_id INTEGER REFERENCES risk_assessment(id),
    control_id INTEGER NOT NULL REFERENCES compliance_control(id),
    assigned_to_id INTEGER NOT NULL REFERENCES user(id),
    status_id INTEGER NOT NULL REFERENCES control_status(id),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    due_date DATETIME NOT NULL,
    created_at DATETIME NOT NULL,
    completed_at DATETIME
);
```

---

## Known Simplifications (Trade-offs at Medium Complexity)

To stay within the Medium complexity boundary, the entities below are intentionally not modeled. They are listed here for future High-complexity versions:

- **Evidence / attachment entity:** Currently carried by the `model_control_assessment.evidence_summary` text field. Real systems typically have a dedicated table for files, URLs, uploaders, hashes, etc.
- **training_dataset / model_artifact:** Training-dataset and model-artifact traceability (required by parts of NIST AI RMF).
- **data_subject / consent:** GDPR/HIPAA data-subject and consent records.
- **organization / team hierarchy:** Currently only a `user.department` string; no hierarchical structure.
- **Same control mapping to multiple frameworks (M:N):** `compliance_control.framework_id` is simplified to 1:N.
