# Cloud Provider - Customer Success Management

> **Dataset:** `cloud_provider_customer_success_medium`
> **Company (fictional):** NimbusScale, Inc.
> **Complexity:** Medium (11 tables, ~2,290 rows)
> **Reference "today":** `2026-06-20`
> **Generator:** Fake Data Generator Agent
> **Maturity:** v1.0 stable

---

## Table of Contents

1. [Business Context](#1-business-context)
2. [Dataset Overview](#2-dataset-overview)
3. [Supported Analytical Themes](#3-supported-analytical-themes)
4. [CSM Operating Rhythm → Query Map](#4-csm-operating-rhythm--query-map)
5. [Entity Relationship Diagram](#entity-relationship-diagram)
6. [Table Definitions](#table-definitions)
7. [Data Generation Rules](#data-generation-rules)
8. [File Manifest](#file-manifest)
9. [Database Schema (SQLite DDL)](#database-schema-sqlite-ddl)

---

## 1. Business Context

### Company

**NimbusScale, Inc.** is a fictional North American mid-market cloud infrastructure provider founded in 2019. NimbusScale competes in the AWS / Azure / GCP space but focuses on the "mid-market + AI-friendly" segment: companies between 50 and 100,000 employees who need a PaaS platform that bundles **Compute, Storage, Networking, and AI/ML inference** with a single contract, single bill, and one named Customer Success Manager.

Headquartered in Seattle with regional offices in Frankfurt, Tokyo, and São Paulo. ~150 active paying customers worldwide. Revenue is **subscription ARR**, billed monthly against a contractual `monthly_committed_spend`. The corporate email domain `@cloudprovider.com` is a legacy registration carried over from the company's pre-rebrand days.

### Customer Tiers (Persona)

| Tier | Headcount | Annual Contract Value | Sales Motion | CSM Coverage |
|------|-----------|-----------------------|--------------|--------------|
| **Enterprise** | 5,000 – 100,000 | $600K – $6M | Strategic AE + Solutions Architect | High-touch CSM (~1:5), named relationship |
| **Business** | 500 – 10,000 | $120K – $960K | Mid-Market AE | Mid-Market CSM, ~1:15 ratio |
| **Pro** | 50 – 1,000 | $12K – $180K | Inside Sales + Self-Serve | Pooled Mid-Market / SMB CSM |
| **Basic** | 5 – 100 | $1.2K – $36K | Self-Serve, PLG | SMB CSM, reactive only |

### CSM Organization

The Customer Success org has **15 CSMs** split by specialization (a common pattern at Gainsight / Totango / ChurnZero customers):

- **Enterprise CSMs (4, all active)** — own a small portfolio of Enterprise accounts (4-6 each, ~5 on average), run quarterly QBRs with the customer's exec sponsor, drive renewal and expansion conversations directly
- **Mid-Market CSMs (6, 5 active)** — manage Business + part of Pro; 7-19 accounts each (~15 on average); mostly digital touchpoints with quarterly check-ins
- **SMB CSMs (5, 4 active)** — pooled coverage of Pro + Basic; 10-17 accounts each (~14 on average); primarily reactive (respond to health-score alerts and product signals)

Two CSMs are `is_active = FALSE` (one Mid-Market, one SMB). Their customers have already been **reassigned** to in-role colleagues of the same specialization — reflecting the day-after-departure organizational state.

### CSM Tech Stack (for reference)

NimbusScale's CSM team operates a stack analogous to **Gainsight + Salesforce + Zendesk**: Gainsight-style health scoring (this dataset's `health_score`), Salesforce-style customer / subscription records (`customer`, `subscription`), Zendesk-style support tickets (rolled up into `usage_metrics.support_tickets_count`). The `csm_task` table is the Gainsight "CTA" (Call-To-Action) equivalent.

### CSM Operating Beats

| Cadence | Activity | Tables touched |
|---------|----------|----------------|
| **Daily** | Triage open / overdue tasks; respond to health-score alerts | `csm_task`, `health_score`, `interaction_log` |
| **Weekly** | Monday standup — review usage drops, escalate at-risk accounts | `usage_metrics`, `health_score` |
| **Monthly** | Churn-risk report; financial review of committed vs. actual spend | `health_score`, `subscription`, `usage_metrics` |
| **Quarterly** | QBR with Enterprise + Business customers; renewal forecasting | `interaction_log` (`QBR Meeting` type), `subscription` |
| **Pre-meeting** | Customer 360 pull before any external touchpoint | All customer-related tables |

### Target Demos

- **Text-to-SQL Agent**: A business analyst asks "Which Enterprise customers had usage drop > 20% last month?" → Agent produces correct SQL (`usage_metrics` + `LAG()` window)
- **LLM Customer 360 Agent**: An AI assistant pulls the customer's full profile (subscription, latest health, recent interactions, open tasks) before a CSM joins a call
- **RAG Demo**: Surface historical similar accounts (by industry + tier + health trajectory) as references when planning a renewal play

---

## 2. Dataset Overview

| Metric | Value |
|--------|-------|
| Tables | 11 |
| Total rows | ~2,290 (±20 seed jitter) |
| FK relationships | 10 (all one-to-many) |
| Enum / lookup tables | 4 (`account_tier`, `health_score_reason`, `interaction_type`, `region`) |
| Employee table | 1 (`csm`) |
| Business tables | 6 (`customer`, `subscription`, `usage_metrics`, `health_score`, `csm_task`, `interaction_log`) |
| UNIQUE constraints | 2 (`usage_metrics(customer_id, month_year)`, `health_score(customer_id, score_date)`) |
| Business invariants | 15 (see [Data Generation Rules](#data-generation-rules)) |
| SQLite database size | ~320 KB |

### Per-Table Row Counts

| # | Table | Rows | Role |
|---|-------|------|------|
| 01 | account_tier | 4 | Lookup |
| 02 | health_score_reason | 8 | Lookup |
| 03 | interaction_type | 6 | Lookup |
| 04 | region | 10 | Lookup |
| 05 | csm | 15 | Employee (13 active + 2 inactive) |
| 06 | customer | 150 | Core (140 active + 10 churned-only, ±2 seed jitter) |
| 07 | subscription | ~170 | Sales (1-2 per customer) |
| 08 | usage_metrics | ~790 | Time-series (up to 6 months × customer) |
| 09 | health_score | ~427 | Time-series (3 monthly snapshots × customer) |
| 10 | csm_task | 300 | Activity |
| 11 | interaction_log | 400 | Activity |

---

## 3. Supported Analytical Themes

The 20 reference queries (see companion `..._sql_queries.md`) are organized into five business themes. Each theme corresponds to a real CSM workflow at NimbusScale:

| Theme | Description | Queries | Primary Business Roles |
|-------|-------------|---------|------------------------|
| 🩺 **Customer Health Monitoring** | Score-driven health tracking; validate the support-ticket ↔ health correlation; track sentiment trends across the portfolio | Q11, Q14, Q18 | Analyst, Customer Experience Manager |
| 🔄 **Renewal Risk Management** | Identify customers at risk of not renewing; surface contracts expiring within 30/60/90 days; track QBR completion as a renewal-readiness signal | Q3, Q12, Q17, Q19 | CSM Manager, Director of Customer Success, Operations |
| 📈 **Expansion Opportunity** | Find customers with sustained usage growth and high health; analyze monthly spend trends for upsell timing | Q4, Q15 | CSM Manager, Sales Director |
| 👥 **CSM Team Operations** | Task throughput by status; high-priority work queue; per-CSM workload distribution balancing across tier specializations | Q6, Q9, Q16 | Operations Manager, Director of Operations |
| 📊 **Portfolio Analytics & Executive Reporting** | Customer composition by tier / region / industry; biggest health swings; Enterprise commitment vs. actual; interaction frequency; customer 360 view | Q1, Q2, Q5, Q7, Q8, Q10, Q13, Q20 | Executive / C-Level, Finance, CSM Manager, Analyst, CSM (Customer 360) |

---

## 4. CSM Operating Rhythm → Query Map

Mapping each query to its natural place in the CSM team's calendar makes the dataset usable as a Text-to-SQL training corpus: each query has a "who asks this, when, and why" anchor.

| When | Who | Question | Query |
|------|-----|----------|-------|
| **Monday standup** (weekly) | CSM Manager | "Which customers' usage dropped > 20% last month?" | **Q2** |
| **Monday standup** (weekly) | CSM Team Lead | "What high-priority tasks are still open?" | **Q9** |
| **Weekly** (status report) | Operations Manager | "Task counts and completion rate this week" | **Q6** |
| **Month start** | Director of Customer Success | "Who is up for renewal in 90 days AND has low health?" | **Q3** |
| **Mid-month** | Finance / CFO | "Enterprise actual spend vs. committed — overage analysis" | **Q8** |
| **Mid-month** | Analyst | "Does our ticket count → health negative correlation hold?" | **Q14** |
| **Month end** | Director of Customer Success | "Generate the full churn-risk report" | **Q12** |
| **Month end** | CSM Manager | "Top 15 customers by health-score swing" | **Q7** |
| **Quarterly** | Regional Sales Director | "Customer count + 6-month spend by AWS region" | **Q5** |
| **Quarterly** | Operations (on behalf of CS VP) | "QBR completion by Enterprise + Business in last 90 days" | **Q19** |
| **Quarterly** | VP Product | "What's the AI/ML adoption rate across our base?" | **Q11** |
| **Quarterly** | Analyst | "Industry breakdown — count, spend, AI/ML mix" | **Q13** |
| **Quarterly** | Director of Operations | "CSM workload balance — by specialization" | **Q16** |
| **Quarter end** | Sales Director | "Which customers are ripe for expansion this quarter?" | **Q15** |
| **Weekly** | Finance + Legal | "Contracts expiring in next 30/60/90 days" | **Q17** |
| **Weekly** | Customer Experience Manager | "Last 6 months sentiment trend" | **Q18** |
| **Daily** | CS Operations Analyst | "Interaction frequency per customer (last 90d)" | **Q10** |
| **QBR-prep** (ad-hoc) | Sales VP | "Show me the current customer portfolio mix" | **Q1** |
| **Pre-customer-meeting** (ad-hoc) | CSM | "Pull the full 360 view of customer X" | **Q20** |
| **Annual planning** (ad-hoc) | Finance Analyst | "Monthly spend trend for a target customer (last 6mo)" | **Q4** |

---

## Entity Relationship Diagram

```mermaid
erDiagram
    account_tier ||--o{ customer : "tier"
    region ||--o{ customer : "primary region"
    region ||--o{ csm : "territory"
    csm ||--o{ customer : "owns"
    customer ||--o{ subscription : "has"
    customer ||--o{ usage_metrics : "generates"
    customer ||--o{ health_score : "scored over time"
    customer ||--o{ csm_task : "tasks for"
    customer ||--o{ interaction_log : "interactions with"
    health_score_reason ||--o{ health_score : "score reason"
    interaction_type ||--o{ interaction_log : "interaction type"

    account_tier {
        int id PK
        string name
        string description
        float monthly_min_spend
        string support_level
    }

    health_score_reason {
        int id PK
        string code
        string name
        string impact_direction
        float weight
    }

    interaction_type {
        int id PK
        string name
        string description
        boolean is_proactive
    }

    region {
        int id PK
        string code
        string name
        string continent
    }

    csm {
        int id PK
        string name
        string email UK
        date hire_date
        int territory_region_id FK
        string tier_specialization
        boolean is_active
    }

    customer {
        int id PK
        string company_name
        string industry
        int employee_count
        int account_tier_id FK
        int primary_region_id FK
        int csm_id FK
        string account_owner_email
        datetime created_at
        boolean is_active
    }

    subscription {
        int id PK
        int customer_id FK
        date contract_start_date
        date contract_end_date
        float monthly_committed_spend
        float discount_percentage
        boolean auto_renewal
        string status
    }

    usage_metrics {
        int id PK
        int customer_id FK
        date month_year
        float compute_spend
        float storage_spend
        float network_spend
        float ai_ml_spend
        float total_spend
        int active_services_count
        int support_tickets_count
    }

    health_score {
        int id PK
        int customer_id FK
        date score_date
        int overall_score
        int usage_score
        int engagement_score
        int support_score
        int primary_reason_id FK
        text notes
    }

    csm_task {
        int id PK
        int customer_id FK
        string task_type
        string title
        text description
        date due_date
        string priority
        string status
        datetime created_at
        datetime completed_at
    }

    interaction_log {
        int id PK
        int customer_id FK
        int interaction_type_id FK
        datetime interaction_date
        int duration_minutes
        int attendees_count
        text summary
        string sentiment
        boolean follow_up_required
    }
```

---

## Table Definitions

### 1. account_tier

**Description:** Customer account tier enum, defining tier characteristics and support level.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| name | VARCHAR(50) | NOT NULL, UNIQUE | Tier name (Enterprise, Business, Pro, Basic) |
| description | VARCHAR(200) | | Tier description |
| monthly_min_spend | FLOAT | NOT NULL | Minimum monthly spend for this tier |
| support_level | VARCHAR(50) | | Corresponding support level |

**Sample Data:**

| id | name | description | monthly_min_spend | support_level |
|----|------|-------------|-------------------|---------------|
| 1 | Enterprise | Large enterprise customers with dedicated support | 50000.0 | Enterprise |
| 2 | Business | Growing businesses with business-level support | 10000.0 | Business |
| 3 | Pro | Professional tier for SMBs | 1000.0 | Developer |
| 4 | Basic | Basic tier for startups | 0.0 | Basic |

---

### 2. health_score_reason

**Description:** Reason types for health score changes. The `weight` field is reserved for business use and is currently not consumed by any SQL query.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| code | VARCHAR(50) | NOT NULL, UNIQUE | Reason code |
| name | VARCHAR(100) | NOT NULL | Reason description |
| impact_direction | VARCHAR(20) | | Impact direction (positive/negative/neutral) |
| weight | FLOAT | DEFAULT 1.0 | Business-side weight (informational; not consumed by SQL) |

**Sample Data:**

| id | code | name | impact_direction | weight |
|----|------|------|------------------|--------|
| 1 | USAGE_INCREASE | Usage increased significantly | positive | 1.5 |
| 2 | USAGE_DECREASE | Usage decreased significantly | negative | 2.0 |
| 7 | CONTRACT_RISK | Contract renewal at risk | negative | 2.5 |

---

### 3. interaction_type

**Description:** Customer interaction type enum.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| name | VARCHAR(50) | NOT NULL, UNIQUE | Interaction type name |
| description | VARCHAR(200) | | Type description |
| is_proactive | BOOLEAN | DEFAULT TRUE | Whether this is a proactive outreach |

---

### 4. region

**Description:** Cloud region enum, corresponding to AWS regions (us-east-1, eu-west-1, etc.). Note: `code` represents NimbusScale's cloud datacenter regions, which do not map one-to-one to the company's office cities (Seattle / Frankfurt / Tokyo / São Paulo) — datacenters typically outnumber offices and are distributed based on customer load.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| code | VARCHAR(20) | NOT NULL, UNIQUE | Region code |
| name | VARCHAR(100) | NOT NULL | Full region name |
| continent | VARCHAR(50) | | Continent |

---

### 5. csm

**Description:** Customer Success Manager (CSM) employee master table. Each CSM has a `tier_specialization` (Enterprise / Mid-Market / SMB); a customer's `csm_id` must come from an **active** CSM of the matching specialization.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| name | VARCHAR(100) | NOT NULL | CSM name |
| email | VARCHAR(255) | NOT NULL, UNIQUE | CSM corporate email (format: `firstname.lastname.<csm_id>@cloudprovider.com`) |
| hire_date | DATE | NOT NULL | Hire date |
| territory_region_id | INTEGER | FK → region.id | Primary territory region |
| tier_specialization | VARCHAR(20) | NOT NULL | Specialization (Enterprise / Mid-Market / SMB) |
| is_active | BOOLEAN | DEFAULT TRUE | Whether the CSM is currently employed |

**Specialization & Customer Assignment Rules:**
- `Enterprise` CSM (4 people, all active): Only serve Enterprise tier customers
- `Mid-Market` CSM (6 people, 5 of whom are active): Mainly serve Business customers and some Pro customers
- `SMB` CSM (5 people, 4 of whom are active): Mainly serve Pro and Basic customers

**Departure / Reassignment Rule:**
- Of the 15 CSMs, 2 are inactive (1 Mid-Market, 1 SMB), simulating "departed" employees
- Customer assignment samples **only from active CSMs by specialization**, equivalent to a departed CSM's customers being handed over to in-role colleagues of the same specialization (so inactive CSMs have `customer_count = 0`)
- Query 16 and similar queries with `WHERE csm.is_active = 1` return 13 rows (= 15 total - 2 inactive), aligning with the "active CSM workload" business semantic

**Sample Data (email shows the format; actual `name` is randomly drawn by faker, so `id` and name are not fixed in correspondence):**

| id | name | email | hire_date | tier_specialization | is_active |
|----|------|-------|-----------|---------------------|-----------|
| 1 | Allen Robinson | allen.robinson.1@cloudprovider.com | 2022-03-15 | Enterprise | TRUE |
| 5 | Gabrielle Davis | gabrielle.davis.5@cloudprovider.com | 2021-08-20 | Mid-Market | TRUE |
| 10 | Lisa Hensley | lisa.hensley.10@cloudprovider.com | 2020-11-04 | Mid-Market | **FALSE** |
| 11 | Amber Perez | amber.perez.11@cloudprovider.com | 2024-01-10 | SMB | TRUE |
| 15 | Nicholas Martin | nicholas.martin.15@cloudprovider.com | 2023-05-22 | SMB | **FALSE** |

---

### 6. customer

**Description:** Customer company core entity. CSM ownership is held via the `csm_id` FK (CSM contact details live in the `csm` table). `is_active` is derived from subscription status — any non-churned/expired subscription means the customer is considered active.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| company_name | VARCHAR(200) | NOT NULL | Company name |
| industry | VARCHAR(100) | | Industry |
| employee_count | INTEGER | | Employee count |
| account_tier_id | INTEGER | NOT NULL, FK → account_tier.id | Account tier |
| primary_region_id | INTEGER | NOT NULL, FK → region.id | Primary region |
| csm_id | INTEGER | NOT NULL, FK → csm.id | Assigned CSM |
| account_owner_email | VARCHAR(255) | | Customer main contact email |
| created_at | DATETIME | NOT NULL | Customer creation time |
| is_active | BOOLEAN | DEFAULT TRUE | Whether active (derived from subscription status) |

---

### 7. subscription

**Description:** Customer subscription / contract.
- `monthly_committed_spend` is tier-banded (Enterprise 50k-500k / Business 10k-80k / Pro 1k-15k / Basic 100-3k)
- `discount_percentage` is tier-banded (higher tiers get larger discounts)
- `contract_start_date` is no earlier than `customer.created_at`
- `contract_end_date` is computed using exact month arithmetic (`add_months`)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| customer_id | INTEGER | NOT NULL, FK → customer.id | Owning customer |
| contract_start_date | DATE | NOT NULL | Contract start date (≥ customer.created_at) |
| contract_end_date | DATE | NOT NULL | Contract end date |
| monthly_committed_spend | FLOAT | NOT NULL | Monthly committed spend (tier-banded) |
| discount_percentage | FLOAT | DEFAULT 0.0 | Discount % (tier-banded) |
| auto_renewal | BOOLEAN | DEFAULT TRUE | Auto-renew flag |
| status | VARCHAR(20) | DEFAULT 'active' | active/pending_renewal/churned/expired |

---

### 8. usage_metrics

**Description:** Monthly customer usage metrics.
- UNIQUE constraint `(customer_id, month_year)`
- `base_compute / base_storage / base_network` are tier-scaled
- `active_services_count` is tier-banded (Enterprise 10-30, Business 5-18, Pro 3-10, Basic 1-6)
- `support_tickets_count` is inversely driven by the customer's health baseline: `tickets ~ Gauss(μ, σ)` where `μ = 1 + 7·(100-baseline)/55`
- `month_year` is no earlier than the month of `customer.created_at`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| customer_id | INTEGER | NOT NULL, FK → customer.id | Owning customer |
| month_year | DATE | NOT NULL | Month (first day of month) |
| compute_spend | FLOAT | DEFAULT 0.0 | Compute spend |
| storage_spend | FLOAT | DEFAULT 0.0 | Storage spend |
| network_spend | FLOAT | DEFAULT 0.0 | Network spend |
| ai_ml_spend | FLOAT | DEFAULT 0.0 | AI/ML spend |
| total_spend | FLOAT | NOT NULL | Total spend = compute + storage + network + ai_ml |
| active_services_count | INTEGER | DEFAULT 1 | Number of services in use |
| support_tickets_count | INTEGER | DEFAULT 0 | Support ticket count (inversely correlated with health) |

**Unique constraint:** `(customer_id, month_year)`

---

### 9. health_score

**Description:** Customer health score history.
- Three sub-scores (`usage_score / engagement_score / support_score`) are independently sampled, all NOT NULL
- `overall_score = round(0.4·usage + 0.3·engagement + 0.3·support)` — sub-scores drive the composite, not the reverse
- `support_score` is explicitly driven (inversely) by the customer's recent average ticket count
- `score_date` is no earlier than `customer.created_at`
- UNIQUE constraint `(customer_id, score_date)`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| customer_id | INTEGER | NOT NULL, FK → customer.id | Owning customer |
| score_date | DATE | NOT NULL | Score date |
| overall_score | INTEGER | NOT NULL | Composite health (0-100, derived from sub-scores) |
| usage_score | INTEGER | NOT NULL | Usage trend score |
| engagement_score | INTEGER | NOT NULL | Engagement score |
| support_score | INTEGER | NOT NULL | Support experience score (inversely driven by ticket count) |
| primary_reason_id | INTEGER | NOT NULL, FK → health_score_reason.id | Primary reason |
| notes | TEXT | NULLABLE | Notes |

**Unique constraint:** `(customer_id, score_date)`

---

### 10. csm_task

**Description:** CSM tasks.

- `created_at` is no earlier than `customer.created_at`
- `task_type` is weighted by the customer's subscription status / `health_baseline`, aligning with business intuition (see "task_type ↔ customer-state coupling" below)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| customer_id | INTEGER | NOT NULL, FK → customer.id | Related customer |
| task_type | VARCHAR(50) | NOT NULL | Task type (distribution correlated with customer state) |
| title | VARCHAR(200) | NOT NULL | Task title |
| description | TEXT | | Task description |
| due_date | DATE | NOT NULL | Due date |
| priority | VARCHAR(20) | DEFAULT 'medium' | low/medium/high/critical |
| status | VARCHAR(20) | DEFAULT 'open' | open/in_progress/completed/cancelled |
| created_at | DATETIME | NOT NULL | Created at |
| completed_at | DATETIME | NULLABLE | Completed at |

**Task type enum:**
- `renewal_prep`: Renewal preparation
- `expansion_opportunity`: Expansion opportunity
- `risk_mitigation`: Risk mitigation
- `qbr_scheduling`: QBR meeting scheduling
- `onboarding`: New-service onboarding
- `training`: Training scheduling

**task_type ↔ customer-state coupling rule:**

| Customer state (by subscription + health_baseline) | Dominant task_type weights | Business intuition |
|----------------------------------------------------|----------------------------|--------------------|
| **churned / expired-only** (no active, no pending_renewal subs) | **No tasks assigned** | CSM no longer serves this customer |
| **pending_renewal** (has pending_renewal sub) | `renewal_prep` 45% / `qbr_scheduling` 20% / others 35% | Renewal window needs a proposal |
| **active + baseline ≥ 75** (healthy) | `expansion_opportunity` 35% / `training` 20% / `qbr_scheduling` 20% / others 25% | High health → expansion potential |
| **active + baseline < 60** (low-health) | `risk_mitigation` 45% / `qbr_scheduling` 20% / `training` 15% / others 20% | Low health → risk intervention |
| **active + baseline 60-74** (mid-health) | `qbr_scheduling` 25% / `training` 20% / `expansion_opportunity` 20% / others 35% | Balanced |

> This coupling guarantees that churned-only customers always have 0 tasks, the renewal_prep share among pending_renewal customers far exceeds uniform distribution, and high-baseline customers receive significantly more expansion_opportunity tasks than risk_mitigation tasks — making the business stories told by Query 12 (churn risk) and Query 15 (expansion opportunity) materially more convincing in the data.

---

### 11. interaction_log

**Description:** Customer interaction records. `interaction_date` is no earlier than `customer.created_at`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO_INCREMENT | Primary key |
| customer_id | INTEGER | NOT NULL, FK → customer.id | Related customer |
| interaction_type_id | INTEGER | NOT NULL, FK → interaction_type.id | Interaction type |
| interaction_date | DATETIME | NOT NULL | Interaction time (≥ customer.created_at) |
| duration_minutes | INTEGER | NULLABLE | Duration in minutes (NULL for Email type) |
| attendees_count | INTEGER | DEFAULT 1 | Number of attendees |
| summary | TEXT | NULLABLE | Interaction summary |
| sentiment | VARCHAR(20) | NULLABLE | positive/neutral/negative |
| follow_up_required | BOOLEAN | DEFAULT FALSE | Whether follow-up is required |

---

## Data Generation Rules

### Business Logic Constraints

1. **Account tier distribution:** Enterprise 15%, Business 30%, Pro 35%, Basic 20%
2. **Employee count correlation:** Enterprise 5,000-100,000; Business 500-10,000; Pro 50-1,000; Basic 5-100
3. **CSM specialization assignment:**
   - Enterprise CSM → Enterprise customers
   - Mid-Market CSM → Business customers + some Pro
   - SMB CSM → Pro + Basic customers
4. **monthly_committed_spend tier-banded:**
   - Enterprise: $50,000 - $500,000
   - Business: $10,000 - $80,000
   - Pro: $1,000 - $15,000
   - Basic: $100 - $3,000
5. **discount_percentage tier-banded:**
   - Enterprise: 10-30%; Business: 5-20%; Pro: 0-10%; Basic: 0-5%
6. **Contract length:** Randomly 12/24/36 months, using exact month arithmetic
7. **Subscription status logic:** Contract end date determines status (expired/pending_renewal/active)
8. **Health score:**
   - Each customer is assigned a latent `health_baseline ∈ [45, 95]` at generation time (**not persisted** — used only inside the generator). This field is the latent "health propensity" that drives both ticket count and the health sub-scores
   - Sub-scores (usage / engagement / support) are independently sampled from baseline + noise
   - `support_score` is inversely driven by the customer's average ticket count over the **actual months covered by usage_metrics (up to ~6 months)**: `95 - 6·avg_tickets + N(0,6)`
   - `overall = round(0.4·usage + 0.3·engagement + 0.3·support)` — sub-scores drive the composite
9. **support_tickets_count inversely drives health:** Monthly ticket count ~ Gauss(μ, σ) where μ = 1 + 7·(100-baseline)/55, so low `health_baseline` customers have more tickets — backing the strong negative correlation that Query 14 surfaces
10. **Usage trend:** 40% growing, 35% stable, 25% declining (monthly increment/decrement factors)
11. **AI/ML adoption:** 60% of customers consume AI/ML services in their base spend
12. **Temporal consistency constraints:**
    - subscription.contract_start_date ≥ customer.created_at
    - usage_metrics.month_year ≥ the month of customer.created_at
    - health_score.score_date ≥ customer.created_at
    - csm_task.created_at ≥ customer.created_at
    - interaction_log.interaction_date ≥ customer.created_at
13. **customer.is_active derivation:** If all of a customer's subscriptions are in {churned, expired}, then is_active = FALSE
14. **CSM departure & customer reassignment:** Of the 15 CSMs, id=10 (Mid-Market) and id=15 (SMB) are `is_active=FALSE`, simulating departures. Customer assignment samples only from the active CSM pool by specialization, so inactive CSMs have `customer_count = 0` — equivalent to "the departed CSM's customers have been taken over by in-role colleagues of the same specialization". Query 16 and similar queries with `WHERE csm.is_active = 1` return 13 rows (= 15 - 2 inactive).
15. **csm_task.task_type ↔ customer-state lightweight coupling:** Tasks select task_type weighted by the customer's current subscription status + `health_baseline`; see the coupling rule table under §10 csm_task. Core effects:
    - **churned / expired-only customers**: No tasks assigned (CSM no longer serves them)
    - **pending_renewal customers**: `renewal_prep` share ~37% (far above the uniform 17%)
    - **active + baseline ≥75**: `expansion_opportunity` significantly outweighs `risk_mitigation`
    - **active + baseline <60**: `risk_mitigation` dominates

### Faker Generation Strategy

| Field pattern | Faker method | Notes |
|---------------|--------------|-------|
| company_name | `fake.company()` | English company name |
| csm.name | `fake.name()` | CSM full name |
| csm.email | `firstname.lastname.<csm_id>@cloudprovider.com` | Guaranteed UNIQUE |
| account_owner_email | `fake.company_email()` | Corporate email format |
| customer.created_at | `fake.date_time_between('-3y', '-1m')` | Temporal baseline |
| industry | `random.choice(industries)` | 15 industries |

---

## File Manifest

| # | File | Table | Rows (typical) | Depends on |
|---|------|-------|----------------|------------|
| 01 | 01_account_tier.tsv | account_tier | 4 | — |
| 02 | 02_health_score_reason.tsv | health_score_reason | 8 | — |
| 03 | 03_interaction_type.tsv | interaction_type | 6 | — |
| 04 | 04_region.tsv | region | 10 | — |
| 05 | 05_csm.tsv | csm | 15 | region |
| 06 | 06_customer.tsv | customer | 150 | account_tier, region, csm |
| 07 | 07_subscription.tsv | subscription | ~175 | customer |
| 08 | 08_usage_metrics.tsv | usage_metrics | ~800 | customer |
| 09 | 09_health_score.tsv | health_score | ~430 | customer, health_score_reason |
| 10 | 10_csm_task.tsv | csm_task | 300 | customer |
| 11 | 11_interaction_log.tsv | interaction_log | 400 | customer, interaction_type |

**Total:** ~2,290 rows (±20 seed jitter)

> usage_metrics / health_score row counts are slightly lower than 6 × 150 / 3 × 150 as expected: for customers whose `created_at` falls within the recent 1-5 months, the months prior to creation are skipped by the temporal constraint (usage_metrics ~ 790-800 vs. theoretical 900; health_score ~ 425-435 vs. theoretical 450; ±10 jitter possible).

> **Note on this-month customers in queries:** Customers created within the current month (created_at between -1m and today) do not yet have usage_metrics rows due to the temporal constraint, so they are silently excluded from aggregation queries that INNER JOIN usage_metrics / health_score (Q5, Q13, Q14, Q15). This matches business reality (no historical data yet to analyze). Q1 / Q3 / Q17 and other queries that depend only on customer or subscription are unaffected.

---

## Database Schema (SQLite DDL)

```sql
-- Enum / lookup tables
CREATE TABLE account_tier (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(200),
    monthly_min_spend FLOAT NOT NULL,
    support_level VARCHAR(50)
);

CREATE TABLE health_score_reason (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    impact_direction VARCHAR(20),
    weight FLOAT DEFAULT 1.0
);

CREATE TABLE interaction_type (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(200),
    is_proactive BOOLEAN DEFAULT TRUE
);

CREATE TABLE region (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    continent VARCHAR(50)
);

-- CSM employee table
CREATE TABLE csm (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    hire_date DATE NOT NULL,
    territory_region_id INTEGER NOT NULL REFERENCES region(id),
    tier_specialization VARCHAR(20) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

-- Core business tables
CREATE TABLE customer (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name VARCHAR(200) NOT NULL,
    industry VARCHAR(100),
    employee_count INTEGER,
    account_tier_id INTEGER NOT NULL REFERENCES account_tier(id),
    primary_region_id INTEGER NOT NULL REFERENCES region(id),
    csm_id INTEGER NOT NULL REFERENCES csm(id),
    account_owner_email VARCHAR(255),
    created_at DATETIME NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE subscription (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    contract_start_date DATE NOT NULL,
    contract_end_date DATE NOT NULL,
    monthly_committed_spend FLOAT NOT NULL,
    discount_percentage FLOAT DEFAULT 0.0,
    auto_renewal BOOLEAN DEFAULT TRUE,
    status VARCHAR(20) DEFAULT 'active'
);

CREATE TABLE usage_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    month_year DATE NOT NULL,
    compute_spend FLOAT DEFAULT 0.0,
    storage_spend FLOAT DEFAULT 0.0,
    network_spend FLOAT DEFAULT 0.0,
    ai_ml_spend FLOAT DEFAULT 0.0,
    total_spend FLOAT NOT NULL,
    active_services_count INTEGER DEFAULT 1,
    support_tickets_count INTEGER DEFAULT 0,
    UNIQUE (customer_id, month_year)
);

CREATE TABLE health_score (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    score_date DATE NOT NULL,
    overall_score INTEGER NOT NULL,
    usage_score INTEGER NOT NULL,
    engagement_score INTEGER NOT NULL,
    support_score INTEGER NOT NULL,
    primary_reason_id INTEGER NOT NULL REFERENCES health_score_reason(id),
    notes TEXT,
    UNIQUE (customer_id, score_date)
);

CREATE TABLE csm_task (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    task_type VARCHAR(50) NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    due_date DATE NOT NULL,
    priority VARCHAR(20) DEFAULT 'medium',
    status VARCHAR(20) DEFAULT 'open',
    created_at DATETIME NOT NULL,
    completed_at DATETIME
);

CREATE TABLE interaction_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES customer(id),
    interaction_type_id INTEGER NOT NULL REFERENCES interaction_type(id),
    interaction_date DATETIME NOT NULL,
    duration_minutes INTEGER,
    attendees_count INTEGER DEFAULT 1,
    summary TEXT,
    sentiment VARCHAR(20),
    follow_up_required BOOLEAN DEFAULT FALSE
);
```
