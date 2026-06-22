# Digital Lending - AI Credit Approval Assistant

## Business Context

This dataset models a **digital lending platform's intelligent credit approval system**. When loan applications are submitted, an AI Agent automatically:
1. Retrieves applicant's credit reports from bureaus
2. Evaluates risk rules against application data
3. Finds similar historical cases for reference
4. Generates approval recommendations for human underwriters

**Target Users:**
- **Text-to-SQL Demo**: Business analysts querying "What's the rejection rate by product in the last 30 days?"
- **LLM Agent Demo**: AI assistant helping underwriters by retrieving relevant data and generating insights
- **RAG Demo**: Retrieving similar historical cases and risk policy documentation

**Interview Relevance for Capital One:**
- Credit decisioning is Capital One's core competency
- Demonstrates understanding of LLM + Agent + Tool Use patterns
- Shows realistic data modeling for financial services

## Complexity Level: High

- **Tables:** 18 tables
- **Total Records:** ~5,000+ rows
- **Relationships:** 10+ foreign key relationships, supporting complex JOINs and window functions

---

## Entity Relationship Diagram

```mermaid
erDiagram
    %% Enum Tables
    application_status {
        int id PK
        string code UK
        string name
        string description
    }

    employment_type {
        int id PK
        string code UK
        string name
    }

    loan_purpose {
        int id PK
        string code UK
        string name
        string description
    }

    decision_type {
        int id PK
        string code UK
        string name
        bool is_auto
    }

    risk_level {
        int id PK
        string code UK
        string name
        int score_min
        int score_max
    }

    %% Core Business Tables
    loan_product {
        int id PK
        string code UK
        string name
        float min_amount
        float max_amount
        int min_term_months
        int max_term_months
        float base_interest_rate
        int min_credit_score
    }

    applicant {
        int id PK
        string ssn_last4
        string first_name
        string last_name
        string email
        date date_of_birth
        string state
    }

    credit_report {
        int id PK
        int applicant_id FK
        string bureau
        int fico_score
        float utilization_ratio
        int delinquent_accounts
    }

    employment_info {
        int id PK
        int applicant_id FK
        int employment_type_id FK
        string employer_name
        float annual_income
        bool is_verified
    }

    loan_application {
        int id PK
        string application_number UK
        int applicant_id FK
        int product_id FK
        int purpose_id FK
        int status_id FK
        float requested_amount
        float approved_amount
        float debt_to_income_ratio
        datetime submitted_at
    }

    %% Approval Process Tables
    risk_rule {
        int id PK
        string rule_code UK
        string name
        string category
        string severity
        string action
    }

    rule_evaluation {
        int id PK
        int application_id FK
        int rule_id FK
        bool triggered
        string trigger_value
    }

    approval_decision {
        int id PK
        int application_id FK
        int decision_type_id FK
        int risk_level_id FK
        int risk_score
        bool is_approved
        string ai_recommendation
    }

    approval_history {
        int id PK
        int application_id FK
        int from_status_id FK
        int to_status_id FK
        string action
        string actor_type
    }

    %% Extension Tables
    similar_case {
        int id PK
        int source_application_id FK
        int similar_application_id FK
        float similarity_score
    }

    document {
        int id PK
        int application_id FK
        string doc_type
        string verification_status
    }

    fraud_flag {
        int id PK
        int application_id FK
        string flag_type
        string severity
        bool is_resolved
    }

    audit_log {
        int id PK
        string entity_type
        int entity_id
        string action
        string actor_type
    }

    %% Relationships
    applicant ||--o{ credit_report : "has"
    applicant ||--o| employment_info : "has"
    applicant ||--o{ loan_application : "submits"

    employment_type ||--o{ employment_info : "categorizes"

    loan_product ||--o{ loan_application : "offers"
    loan_purpose ||--o{ loan_application : "describes"
    application_status ||--o{ loan_application : "tracks"

    loan_application ||--o{ rule_evaluation : "triggers"
    loan_application ||--o| approval_decision : "receives"
    loan_application ||--o{ approval_history : "logs"
    loan_application ||--o{ document : "requires"
    loan_application ||--o{ fraud_flag : "may have"
    loan_application ||--o{ similar_case : "references"

    risk_rule ||--o{ rule_evaluation : "evaluates"
    decision_type ||--o{ approval_decision : "classifies"
    risk_level ||--o{ approval_decision : "rates"

    application_status ||--o{ approval_history : "from"
    application_status ||--o{ approval_history : "to"
```

---

## Table Definitions

### 1. application_status

**Description:** Enumeration of loan application lifecycle states

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Status code (PENDING, IN_REVIEW, APPROVED, etc.) |
| name | VARCHAR(50) | NOT NULL | Human-readable status name |
| description | TEXT | | Detailed description of status meaning |

**Sample Data:**

| id | code | name | description |
|----|------|------|-------------|
| 1 | PENDING | Pending Review | Application submitted, awaiting initial review |
| 2 | IN_REVIEW | In Review | Application is being reviewed by underwriter |
| 3 | APPROVED | Approved | Application approved, pending funding |
| 4 | DECLINED | Declined | Application declined |

---

### 2. employment_type

**Description:** Types of employment status for income assessment

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Employment type code |
| name | VARCHAR(50) | NOT NULL | Employment type name |

**Sample Data:**

| id | code | name |
|----|------|------|
| 1 | FULL_TIME | Full-time Employee |
| 2 | SELF_EMPLOYED | Self-employed |
| 3 | RETIRED | Retired |

---

### 3. loan_purpose

**Description:** Enumeration of loan purposes for categorization and compliance

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(30) | UNIQUE, NOT NULL | Purpose code |
| name | VARCHAR(100) | NOT NULL | Purpose name |
| description | TEXT | | Detailed explanation |

**Sample Data:**

| id | code | name | description |
|----|------|------|-------------|
| 1 | HOME_PURCHASE | Home Purchase | Buying a primary residence |
| 5 | DEBT_CONSOLIDATION | Debt Consolidation | Consolidating multiple debts |

---

### 4. decision_type

**Description:** Types of approval decisions (auto vs manual)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(30) | UNIQUE, NOT NULL | Decision type code |
| name | VARCHAR(50) | NOT NULL | Decision type name |
| is_auto | BOOLEAN | NOT NULL | Whether decision was automated |

**Sample Data:**

| id | code | name | is_auto |
|----|------|------|---------|
| 1 | AUTO_APPROVE | Auto-Approved | true |
| 3 | MANUAL_APPROVE | Manual Approval | false |

---

### 5. risk_level

**Description:** Risk classification levels based on risk scores

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Risk level code |
| name | VARCHAR(50) | NOT NULL | Risk level name |
| score_min | INTEGER | NOT NULL | Minimum score for this level |
| score_max | INTEGER | NOT NULL | Maximum score for this level |
| color | VARCHAR(20) | | Display color for UI |

**Sample Data:**

| id | code | name | score_min | score_max | color |
|----|------|------|-----------|-----------|-------|
| 1 | VERY_LOW | Very Low Risk | 0 | 200 | green |
| 4 | HIGH | High Risk | 601 | 800 | orange |

---

### 6. loan_product

**Description:** Available loan products with terms and eligibility requirements

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | Product code |
| name | VARCHAR(100) | NOT NULL | Product name |
| description | TEXT | | Product description |
| min_amount | FLOAT | NOT NULL | Minimum loan amount |
| max_amount | FLOAT | NOT NULL | Maximum loan amount |
| min_term_months | INTEGER | NOT NULL | Minimum loan term |
| max_term_months | INTEGER | NOT NULL | Maximum loan term |
| base_interest_rate | FLOAT | NOT NULL | Base APR (%) |
| min_credit_score | INTEGER | NOT NULL | Minimum FICO score required |
| is_active | BOOLEAN | DEFAULT true | Whether product is currently offered |
| created_at | DATETIME | | Product creation timestamp |

**Sample Data:**

| id | code | name | min_amount | max_amount | base_interest_rate | min_credit_score |
|----|------|------|------------|------------|-------------------|------------------|
| 1 | MORTGAGE_30Y | 30-Year Fixed Mortgage | 50000 | 2000000 | 6.5 | 620 |
| 5 | PERSONAL | Personal Loan | 1000 | 50000 | 9.99 | 640 |

---

### 7. risk_rule

**Description:** Risk assessment rules used in automated decisioning

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| rule_code | VARCHAR(30) | UNIQUE, NOT NULL | Rule identifier |
| name | VARCHAR(200) | NOT NULL | Rule name |
| description | TEXT | | Rule explanation |
| category | VARCHAR(50) | | Rule category (credit/income/fraud/compliance) |
| severity | VARCHAR(20) | | Rule severity (info/warning/hard_stop) |
| condition_sql | TEXT | | SQL-like condition expression |
| action | VARCHAR(50) | | Action when triggered (flag/reduce_amount/reject) |
| is_active | BOOLEAN | DEFAULT true | Whether rule is active |
| version | INTEGER | DEFAULT 1 | Rule version number |
| created_at | DATETIME | | Rule creation timestamp |
| updated_at | DATETIME | | Last update timestamp |

**Sample Data:**

| id | rule_code | name | category | severity | action |
|----|-----------|------|----------|----------|--------|
| 1 | CREDIT_SCORE_MIN | Minimum Credit Score Check | credit | hard_stop | reject |
| 6 | DTI_MAX | Maximum Debt-to-Income Ratio | income | hard_stop | reject |
| 10 | VELOCITY_CHECK | Application Velocity Check | fraud | warning | flag |

---

### 8. applicant

**Description:** Individual loan applicants with personal information

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| ssn_last4 | VARCHAR(4) | NOT NULL | Last 4 digits of SSN |
| first_name | VARCHAR(50) | NOT NULL | First name |
| last_name | VARCHAR(50) | NOT NULL | Last name |
| email | VARCHAR(255) | NOT NULL | Email address |
| phone | VARCHAR(20) | | Phone number |
| date_of_birth | DATE | NOT NULL | Date of birth |
| address_line1 | VARCHAR(255) | | Street address |
| address_line2 | VARCHAR(255) | | Apartment/suite |
| city | VARCHAR(100) | | City |
| state | VARCHAR(2) | | US state code |
| zip_code | VARCHAR(10) | | ZIP code |
| created_at | DATETIME | | Record creation timestamp |

**Foreign Keys:** None

**Sample Data:**

| id | first_name | last_name | email | state | date_of_birth |
|----|------------|-----------|-------|-------|---------------|
| 1 | John | Smith | jsmith@email.com | CA | 1985-03-15 |
| 2 | Sarah | Johnson | sjohnson@email.com | TX | 1990-07-22 |

---

### 9. credit_report

**Description:** Credit bureau reports containing FICO scores and credit history

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | Associated applicant |
| bureau | VARCHAR(20) | NOT NULL | Credit bureau (Experian/Equifax/TransUnion) |
| fico_score | INTEGER | NOT NULL | FICO credit score (300-850) |
| total_accounts | INTEGER | | Total credit accounts |
| open_accounts | INTEGER | | Currently open accounts |
| total_balance | FLOAT | | Total outstanding balance |
| total_credit_limit | FLOAT | | Total available credit |
| utilization_ratio | FLOAT | | Credit utilization (0-100%) |
| delinquent_accounts | INTEGER | | Number of delinquent accounts |
| public_records | INTEGER | | Bankruptcies, judgments, etc. |
| inquiries_last_6mo | INTEGER | | Credit inquiries in last 6 months |
| oldest_account_age_months | INTEGER | | Age of oldest account |
| report_date | DATETIME | NOT NULL | When report was pulled |
| raw_data | TEXT | | Original JSON response |

**Foreign Keys:**
- `applicant_id` → `applicant.id`

**Sample Data:**

| id | applicant_id | bureau | fico_score | utilization_ratio | delinquent_accounts |
|----|--------------|--------|------------|-------------------|---------------------|
| 1 | 1 | Experian | 742 | 23.5 | 0 |
| 2 | 1 | Equifax | 738 | 24.1 | 0 |
| 3 | 2 | TransUnion | 651 | 67.2 | 1 |

---

### 10. employment_info

**Description:** Applicant employment and income information

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | Associated applicant |
| employment_type_id | INTEGER | FK → employment_type.id, NOT NULL | Employment type |
| employer_name | VARCHAR(200) | | Current employer |
| job_title | VARCHAR(100) | | Job title |
| annual_income | FLOAT | NOT NULL | Stated annual income |
| monthly_income | FLOAT | NOT NULL | Monthly income (annual/12) |
| employment_start_date | DATE | | Start date at current employer |
| is_verified | BOOLEAN | DEFAULT false | Whether income has been verified |
| verification_date | DATETIME | | When verification occurred |
| verification_method | VARCHAR(50) | | How income was verified |

**Foreign Keys:**
- `applicant_id` → `applicant.id`
- `employment_type_id` → `employment_type.id`

**Sample Data:**

| id | applicant_id | employer_name | annual_income | is_verified | verification_method |
|----|--------------|---------------|---------------|-------------|---------------------|
| 1 | 1 | Google LLC | 185000.00 | true | paystub |
| 2 | 2 | Self | 72000.00 | true | tax_return |

---

### 11. loan_application

**Description:** Core table for loan applications with all request details

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_number | VARCHAR(20) | UNIQUE, NOT NULL | Unique application ID |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | Applicant |
| product_id | INTEGER | FK → loan_product.id, NOT NULL | Loan product |
| purpose_id | INTEGER | FK → loan_purpose.id, NOT NULL | Loan purpose |
| status_id | INTEGER | FK → application_status.id, NOT NULL | Current status |
| requested_amount | FLOAT | NOT NULL | Requested loan amount |
| requested_term_months | INTEGER | NOT NULL | Requested loan term |
| approved_amount | FLOAT | | Final approved amount |
| approved_term_months | INTEGER | | Final approved term |
| approved_interest_rate | FLOAT | | Final APR |
| monthly_payment | FLOAT | | Calculated monthly payment |
| debt_to_income_ratio | FLOAT | | DTI ratio (%) |
| channel | VARCHAR(20) | | Application channel (web/mobile/branch) |
| ip_address | VARCHAR(45) | | IP address of application |
| device_fingerprint | VARCHAR(100) | | Device identifier |
| submitted_at | DATETIME | NOT NULL | Submission timestamp |
| decision_at | DATETIME | | Decision timestamp |
| funded_at | DATETIME | | Funding timestamp |
| created_at | DATETIME | | Record creation |

**Foreign Keys:**
- `applicant_id` → `applicant.id`
- `product_id` → `loan_product.id`
- `purpose_id` → `loan_purpose.id`
- `status_id` → `application_status.id`

**Sample Data:**

| id | application_number | applicant_id | product_id | requested_amount | status_id | channel |
|----|--------------------|--------------|------------|------------------|-----------|---------|
| 1 | APP20240101000001 | 1 | 5 | 25000.00 | 3 | web |
| 2 | APP20240115000002 | 2 | 3 | 35000.00 | 4 | mobile |

---

### 12. rule_evaluation

**Description:** Records of risk rule evaluations for each application

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | Application being evaluated |
| rule_id | INTEGER | FK → risk_rule.id, NOT NULL | Rule being evaluated |
| triggered | BOOLEAN | NOT NULL | Whether rule condition was met |
| trigger_value | VARCHAR(255) | | Actual value that triggered rule |
| threshold_value | VARCHAR(255) | | Rule threshold |
| evaluated_at | DATETIME | NOT NULL | Evaluation timestamp |

**Foreign Keys:**
- `application_id` → `loan_application.id`
- `rule_id` → `risk_rule.id`

**Sample Data:**

| id | application_id | rule_id | triggered | trigger_value | threshold_value |
|----|----------------|---------|-----------|---------------|-----------------|
| 1 | 1 | 1 | false | 742 | 640 |
| 2 | 2 | 6 | true | 47.2 | 43.0 |

---

### 13. approval_decision

**Description:** Final approval decisions with AI recommendations

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | Application |
| decision_type_id | INTEGER | FK → decision_type.id, NOT NULL | Auto vs manual |
| risk_level_id | INTEGER | FK → risk_level.id, NOT NULL | Risk classification |
| risk_score | INTEGER | | Calculated risk score (0-1000) |
| is_approved | BOOLEAN | NOT NULL | Final decision |
| decision_reason | TEXT | | Explanation of decision |
| decline_codes | VARCHAR(255) | | Comma-separated decline reason codes |
| reviewer_id | VARCHAR(50) | | Human reviewer (if manual) |
| ai_recommendation | TEXT | | AI agent's recommendation text |
| ai_confidence | FLOAT | | AI confidence score (0-1) |
| decision_at | DATETIME | NOT NULL | Decision timestamp |

**Foreign Keys:**
- `application_id` → `loan_application.id`
- `decision_type_id` → `decision_type.id`
- `risk_level_id` → `risk_level.id`

**Sample Data:**

| id | application_id | is_approved | ai_recommendation | ai_confidence |
|----|----------------|-------------|-------------------|---------------|
| 1 | 1 | true | Based on strong credit history and stable income, recommend approval at standard rates. | 0.92 |
| 2 | 2 | false | High DTI ratio but excellent payment history. Recommend decline. | 0.78 |

---

### 14. approval_history

**Description:** Audit trail of application status transitions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | Application |
| from_status_id | INTEGER | FK → application_status.id | Previous status |
| to_status_id | INTEGER | FK → application_status.id, NOT NULL | New status |
| action | VARCHAR(50) | NOT NULL | Action taken |
| actor_type | VARCHAR(20) | | Who took action (system/agent/human) |
| actor_id | VARCHAR(50) | | Actor identifier |
| notes | TEXT | | Additional notes |
| created_at | DATETIME | | Transition timestamp |

**Foreign Keys:**
- `application_id` → `loan_application.id`
- `from_status_id` → `application_status.id`
- `to_status_id` → `application_status.id`

---

### 15. similar_case

**Description:** Precomputed similar historical cases for Agent retrieval

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| source_application_id | INTEGER | FK → loan_application.id, NOT NULL | Current application |
| similar_application_id | INTEGER | FK → loan_application.id, NOT NULL | Similar historical application |
| similarity_score | FLOAT | NOT NULL | Similarity score (0-1) |
| matching_factors | TEXT | | JSON: factors that matched |
| computed_at | DATETIME | NOT NULL | When similarity was computed |

**Foreign Keys:**
- `source_application_id` → `loan_application.id`
- `similar_application_id` → `loan_application.id`

---

### 16. document

**Description:** Supporting documents uploaded with applications

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | Application |
| doc_type | VARCHAR(50) | NOT NULL | Document type (income_proof, id_card, etc.) |
| file_name | VARCHAR(255) | NOT NULL | Original filename |
| file_size_bytes | INTEGER | | File size |
| mime_type | VARCHAR(50) | | MIME type |
| ocr_extracted_text | TEXT | | Text extracted via OCR |
| verification_status | VARCHAR(20) | | pending/verified/rejected |
| uploaded_at | DATETIME | NOT NULL | Upload timestamp |
| verified_at | DATETIME | | Verification timestamp |

**Foreign Keys:**
- `application_id` → `loan_application.id`

---

### 17. fraud_flag

**Description:** Fraud detection alerts on applications

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | Flagged application |
| flag_type | VARCHAR(50) | NOT NULL | Type (identity/income/address/device/velocity) |
| severity | VARCHAR(20) | NOT NULL | Severity (low/medium/high/critical) |
| description | TEXT | NOT NULL | Flag explanation |
| evidence | TEXT | | JSON evidence details |
| is_resolved | BOOLEAN | DEFAULT false | Whether flag was resolved |
| resolution_notes | TEXT | | How flag was resolved |
| flagged_at | DATETIME | NOT NULL | When flag was raised |
| resolved_at | DATETIME | | When flag was resolved |

**Foreign Keys:**
- `application_id` → `loan_application.id`

---

### 18. audit_log

**Description:** System-wide audit trail for compliance

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| entity_type | VARCHAR(50) | NOT NULL | Entity type (application/applicant/decision) |
| entity_id | INTEGER | NOT NULL | Entity ID |
| action | VARCHAR(50) | NOT NULL | Action (create/update/view/approve/decline) |
| actor_type | VARCHAR(20) | NOT NULL | Actor type (system/agent/human/api) |
| actor_id | VARCHAR(50) | | Actor identifier |
| old_value | TEXT | | Previous value (JSON) |
| new_value | TEXT | | New value (JSON) |
| ip_address | VARCHAR(45) | | Request IP |
| user_agent | VARCHAR(500) | | Browser/client info |
| created_at | DATETIME | | Log timestamp |

---

## Data Generation Rules

### Business Logic Constraints

1. **Credit Score Range:** FICO scores are 300-850, with realistic distribution (median ~700)
2. **DTI Calculation:** debt_to_income_ratio = (monthly_debt / monthly_income) * 100
3. **Approval Logic:**
   - ~60% approval rate overall
   - Auto-approval for low-risk profiles (FICO > 720, DTI < 35%)
   - Manual review for borderline cases
4. **Temporal Ordering:** submitted_at < decision_at < funded_at
5. **Product-Purpose Alignment:** Mortgages linked to HOME_PURCHASE/REFINANCE, Auto loans to AUTO_PURCHASE, etc.
6. **Status Distribution:** ~40% Approved, ~25% Declined, ~10% Funded, remaining in various states

### Faker Generation Strategies

| Field Pattern | Faker Method | Notes |
|---------------|--------------|-------|
| email | `fake.unique.email()` | Unique per applicant |
| phone | `fake.phone_number()` | US format |
| name | `fake.first_name()`, `fake.last_name()` | Separate fields |
| address | `fake.street_address()` | Full street address |
| state | Random from US_STATES list | 2-letter code |
| date (past) | `fake.date_between('-2y', 'today')` | Last 2 years |
| datetime | `fake.date_time_between('-18m', 'now')` | Last 18 months |
| amount | `random.uniform(min, max)` | Product-specific ranges |
| credit_score | `random.randint(520, 820)` | Realistic distribution |

---

## File Manifest

| Order | Filename | Table | Rows | Dependencies |
|-------|----------|-------|------|--------------|
| 01 | 01_application_status.tsv | application_status | 7 | None |
| 02 | 02_employment_type.tsv | employment_type | 7 | None |
| 03 | 03_loan_purpose.tsv | loan_purpose | 11 | None |
| 04 | 04_decision_type.tsv | decision_type | 5 | None |
| 05 | 05_risk_level.tsv | risk_level | 5 | None |
| 06 | 06_loan_product.tsv | loan_product | 8 | None |
| 07 | 07_risk_rule.tsv | risk_rule | 16 | None |
| 08 | 08_applicant.tsv | applicant | 500 | None |
| 09 | 09_credit_report.tsv | credit_report | ~800 | applicant |
| 10 | 10_employment_info.tsv | employment_info | 500 | applicant, employment_type |
| 11 | 11_loan_application.tsv | loan_application | 800 | applicant, loan_product, loan_purpose, application_status |
| 12 | 12_rule_evaluation.tsv | rule_evaluation | ~8000 | loan_application, risk_rule |
| 13 | 13_approval_decision.tsv | approval_decision | 800 | loan_application, decision_type, risk_level |
| 14 | 14_approval_history.tsv | approval_history | ~2500 | loan_application, application_status |
| 15 | 15_similar_case.tsv | similar_case | 1000 | loan_application |
| 16 | 16_document.tsv | document | ~2000 | loan_application |
| 17 | 17_fraud_flag.tsv | fraud_flag | ~80 | loan_application |
| 18 | 18_audit_log.tsv | audit_log | 2000 | None (references entities by type/id) |

**Total:** ~18,000+ rows across 18 tables

---

## Database Schema (SQLite DDL)

```sql
-- Enum Tables
CREATE TABLE application_status (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    description TEXT
);

CREATE TABLE employment_type (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL
);

CREATE TABLE loan_purpose (
    id INTEGER PRIMARY KEY,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT
);

CREATE TABLE decision_type (
    id INTEGER PRIMARY KEY,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    is_auto BOOLEAN NOT NULL
);

CREATE TABLE risk_level (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    score_min INTEGER NOT NULL,
    score_max INTEGER NOT NULL,
    color VARCHAR(20)
);

-- Core Business Tables
CREATE TABLE loan_product (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    min_amount FLOAT NOT NULL,
    max_amount FLOAT NOT NULL,
    min_term_months INTEGER NOT NULL,
    max_term_months INTEGER NOT NULL,
    base_interest_rate FLOAT NOT NULL,
    min_credit_score INTEGER NOT NULL,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME
);

CREATE TABLE applicant (
    id INTEGER PRIMARY KEY,
    ssn_last4 VARCHAR(4) NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    date_of_birth DATE NOT NULL,
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),
    created_at DATETIME
);

CREATE TABLE credit_report (
    id INTEGER PRIMARY KEY,
    applicant_id INTEGER NOT NULL REFERENCES applicant(id),
    bureau VARCHAR(20) NOT NULL,
    fico_score INTEGER NOT NULL,
    total_accounts INTEGER,
    open_accounts INTEGER,
    total_balance FLOAT,
    total_credit_limit FLOAT,
    utilization_ratio FLOAT,
    delinquent_accounts INTEGER,
    public_records INTEGER,
    inquiries_last_6mo INTEGER,
    oldest_account_age_months INTEGER,
    report_date DATETIME NOT NULL,
    raw_data TEXT
);

CREATE TABLE employment_info (
    id INTEGER PRIMARY KEY,
    applicant_id INTEGER NOT NULL REFERENCES applicant(id),
    employment_type_id INTEGER NOT NULL REFERENCES employment_type(id),
    employer_name VARCHAR(200),
    job_title VARCHAR(100),
    annual_income FLOAT NOT NULL,
    monthly_income FLOAT NOT NULL,
    employment_start_date DATE,
    is_verified BOOLEAN DEFAULT 0,
    verification_date DATETIME,
    verification_method VARCHAR(50)
);

CREATE TABLE loan_application (
    id INTEGER PRIMARY KEY,
    application_number VARCHAR(20) NOT NULL UNIQUE,
    applicant_id INTEGER NOT NULL REFERENCES applicant(id),
    product_id INTEGER NOT NULL REFERENCES loan_product(id),
    purpose_id INTEGER NOT NULL REFERENCES loan_purpose(id),
    status_id INTEGER NOT NULL REFERENCES application_status(id),
    requested_amount FLOAT NOT NULL,
    requested_term_months INTEGER NOT NULL,
    approved_amount FLOAT,
    approved_term_months INTEGER,
    approved_interest_rate FLOAT,
    monthly_payment FLOAT,
    debt_to_income_ratio FLOAT,
    channel VARCHAR(20),
    ip_address VARCHAR(45),
    device_fingerprint VARCHAR(100),
    submitted_at DATETIME NOT NULL,
    decision_at DATETIME,
    funded_at DATETIME,
    created_at DATETIME
);

-- Approval Process Tables
CREATE TABLE risk_rule (
    id INTEGER PRIMARY KEY,
    rule_code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    severity VARCHAR(20),
    condition_sql TEXT,
    action VARCHAR(50),
    is_active BOOLEAN DEFAULT 1,
    version INTEGER DEFAULT 1,
    created_at DATETIME,
    updated_at DATETIME
);

CREATE TABLE rule_evaluation (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES loan_application(id),
    rule_id INTEGER NOT NULL REFERENCES risk_rule(id),
    triggered BOOLEAN NOT NULL,
    trigger_value VARCHAR(255),
    threshold_value VARCHAR(255),
    evaluated_at DATETIME NOT NULL
);

CREATE TABLE approval_decision (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES loan_application(id),
    decision_type_id INTEGER NOT NULL REFERENCES decision_type(id),
    risk_level_id INTEGER NOT NULL REFERENCES risk_level(id),
    risk_score INTEGER,
    is_approved BOOLEAN NOT NULL,
    decision_reason TEXT,
    decline_codes VARCHAR(255),
    reviewer_id VARCHAR(50),
    ai_recommendation TEXT,
    ai_confidence FLOAT,
    decision_at DATETIME NOT NULL
);

CREATE TABLE approval_history (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES loan_application(id),
    from_status_id INTEGER REFERENCES application_status(id),
    to_status_id INTEGER NOT NULL REFERENCES application_status(id),
    action VARCHAR(50) NOT NULL,
    actor_type VARCHAR(20),
    actor_id VARCHAR(50),
    notes TEXT,
    created_at DATETIME
);

-- Extension Tables
CREATE TABLE similar_case (
    id INTEGER PRIMARY KEY,
    source_application_id INTEGER NOT NULL REFERENCES loan_application(id),
    similar_application_id INTEGER NOT NULL REFERENCES loan_application(id),
    similarity_score FLOAT NOT NULL,
    matching_factors TEXT,
    computed_at DATETIME NOT NULL
);

CREATE TABLE document (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES loan_application(id),
    doc_type VARCHAR(50) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_size_bytes INTEGER,
    mime_type VARCHAR(50),
    ocr_extracted_text TEXT,
    verification_status VARCHAR(20),
    uploaded_at DATETIME NOT NULL,
    verified_at DATETIME
);

CREATE TABLE fraud_flag (
    id INTEGER PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES loan_application(id),
    flag_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    description TEXT NOT NULL,
    evidence TEXT,
    is_resolved BOOLEAN DEFAULT 0,
    resolution_notes TEXT,
    flagged_at DATETIME NOT NULL,
    resolved_at DATETIME
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL,
    entity_id INTEGER NOT NULL,
    action VARCHAR(50) NOT NULL,
    actor_type VARCHAR(20) NOT NULL,
    actor_id VARCHAR(50),
    old_value TEXT,
    new_value TEXT,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    created_at DATETIME
);
```
