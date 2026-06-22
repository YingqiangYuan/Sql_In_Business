# FinTech — Real-Time Fraud & AML Platform (NovaRisk AI)

> **Important note on the company:** *NovaRisk AI* is a fictional company invented for this dataset. The business model, product surface, and data shapes are modeled after real AI-native fraud and anti-money-laundering (AML) SaaS players in the market (DataVisor, Feedzai, Featurespace, Hawk AI). Nothing here is a real company's data.

---

## 1. The Industry in Plain English

### 1.1 What problem does this whole industry exist to solve?

Every time someone taps a card, sends a Zelle, opens a bank account online, or starts a Buy-Now-Pay-Later checkout, **a bank or fintech somewhere has to make a yes/no decision in under a second**: is this a real customer doing a real thing, or is this somebody trying to steal money or launder dirty cash?

That decision is hard because:

- The "good guy" volume is enormous — billions of payments a day in the US alone, and customers expect instant approval.
- The "bad guy" volume is also huge but it hides inside the good guys — roughly **1 in every 1,000 transactions is fraudulent**, and that 0.1% can wipe out a small bank's annual profit if it slips through.
- Regulators (FinCEN in the US, FCA in the UK, EU AMLR after 2027) require the bank to file paperwork (called a **SAR — Suspicious Activity Report**) every time they spot suspected money laundering, and to do **KYC (Know Your Customer)** checks at onboarding. Get it wrong and the fine can be hundreds of millions of dollars.
- The attackers are organized. They use stolen identities, AI-generated deepfakes, stolen device fingerprints, mule accounts, and "structuring" (chopping a $30K deposit into four $9,500 chunks to dodge the $10K reporting trigger). They also share tactics fast.

The bank itself doesn't want to build this whole detection system in-house — it costs hundreds of engineers and millions in compute. So a market emerged of specialized **fraud and AML SaaS vendors** that sit in the bank's transaction flow as a real-time scoring layer.

### 1.2 What is "real-time scoring," concretely?

When a customer hits "Send $500" in a banking app, the bank's backend pauses for ~80 milliseconds and asks the fraud vendor's API: *"Customer 12345, device fingerprint abc..., transferring $500 from checking to a counterparty in Lagos at 2am — risk score?"* The vendor returns a number from 0 to 999 plus a recommended action: **APPROVE, REVIEW, STEP_UP** (require extra auth), or **DECLINE**. The bank's app then either lets the transfer go through, asks for a face scan, or blocks it. The customer never sees the vendor — they just see "Transfer complete" or "We need to verify it's you."

That is the entire value proposition: **a thin, fast, intelligent yes/no layer that sits between the customer's tap and the bank's ledger.**

### 1.3 Where does the data come from?

Every component of the stack emits data:

| What happens in real life | What it leaves behind in the data |
|---|---|
| A bank signs a contract with NovaRisk and gets API keys | A row in `client_institution` |
| A bank's customer opens an account through the mobile app | A row in `end_user` + one or more rows in `account` |
| The phone they used gets a fingerprint computed from browser/device signals | A row in `device` |
| Each time they log in or open the app, a session is created | A row in `device_session` |
| Each tap on "Send $X" is an event posted to the vendor | A row in `transaction` |
| The vendor's scoring engine returns a number + decision in < 100ms | A row in `risk_score_event` |
| If the score is high or a hard rule fires, an alert is raised | A row in `alert` |
| If alerts cluster suspiciously, an analyst opens an investigation | A row in `investigation_case` |
| If the investigation confirms money laundering, the bank files a SAR with FinCEN | A row in `sar_report` |
| The analyst chats with an AI agent ("Vera") to navigate all this | A row in `agent_interaction_log` |

So this dataset isn't an arbitrary set of tables — **it's the full data trail of one quarter (90 days) of activity across 12 client institutions**, from the moment a payment is initiated to the moment a regulator filing is sent.

---

## 2. The Business Model in Plain English

NovaRisk AI is a **B2B SaaS** company. Its customers are *not* consumers — they are banks, credit unions, fintechs, BNPL lenders, and payment processors. Twelve of them appear in this dataset.

Each client pays NovaRisk a multi-year contract worth roughly **$240,000 – $1.2M per year** (`annual_contract_value_usd` on `client_institution`). In return, the client gets:

1. **A real-time scoring API** — they POST a transaction, NovaRisk POSTs back a risk score in under 100ms.
2. **A model marketplace** — NovaRisk-trained ML models, both **unsupervised** (no labels needed — finds coordinated attack rings by clustering odd behavior) and **supervised** (trained on confirmed-fraud labels).
3. **A rules engine** — analysts can write rules like "decline any wire > $10K to a high-risk country if the device is less than 24 hours old."
4. **A case management workbench** — analysts triage alerts, bundle them into cases, file SARs.
5. **A conversational AI agent (Vera)** — analysts can ask questions in English ("show me all transactions over $5K from new devices yesterday") instead of writing SQL or configuring rules.
6. **The Data Consortium** — anonymized fraud signals shared across all NovaRisk clients, so if a device fingerprint was caught defrauding Bank A, Bank B also gets a warning when it shows up.

Why does the bank buy this instead of building it? Because:

- A typical mid-sized bank doesn't have 500 ML engineers and a graph-anomaly research team.
- The bank's fraud team is 40 people, not 4,000 — they need force multipliers.
- The savings are easy to quantify: a single SAR previously took an analyst **21 hours** to write. With Vera-style AI drafting, it takes **about 2 hours**. Across thousands of SARs per year, the labor savings alone cover the contract.

That's why every row in `sar_report.ai_drafted = TRUE` matters — it's a billable proof point.

---

## 3. How the Data "Grows" Day by Day

Think of this dataset as a forest, not a snapshot. Each table is fed by something upstream:

```
client_institution     (signs a contract → adds a logo to NovaRisk's website)
       │
       ├─► end_user    (the bank onboards a customer → KYC runs)
       │       │
       │       └─► account   (customer opens a checking + a card)
       │              │
       │              └─► transaction   (customer taps Send → event posted to API)
       │
       ├─► device      (one phone or laptop → may be shared across users — that's a red flag)
       │       │
       │       └─► device_session   (each login → also referenced by every txn from that session)
       │
       ├─► ml_model    (NovaRisk deploys a champion + a challenger per client)
       ├─► detection_rule  (5 rules per client)
       └─► analyst     (3-4 fraud analysts per client)

       transaction ──► risk_score_event   (one score per txn, < 100ms latency)
                              │
                              └─► alert (only if score ≥ 600 or a rule fires)
                                     │
                                     └─► investigation_case (analyst bundles 1-4 alerts)
                                            │
                                            ├─► sar_report (only if case status = SAR_FILED)
                                            └─► agent_interaction_log (Vera chats during the investigation)
```

The implicit time-arrow runs left-to-right: a transaction's `initiated_at` is always after the source account's `opened_at`, which is always after the end user's `onboarded_at`, which is always after the client institution's `contract_start_date`. The data generator enforces this so that the data **reads like real history, not a snapshot bag of rows**.

---

## 4. Dataset Summary

- **Total tables:** 20
- **Total rows:** ~4,540 across all tables
- **Window simulated:** 90-day quarter ending 2026-06-05
- **Client institutions:** 12 (banks, credit unions, fintechs, BNPL, payment processors)
- **Relationships:** 5 dimension / enum tables, several 1:N chains, two nullable many-to-one FKs on `alert` (`case_id`, `watchlist_match_id`)

---

## 5. Entity Relationship Diagram

```mermaid
erDiagram
    industry_vertical ||--o{ client_institution : "categorizes"
    client_institution ||--o{ ml_model : "owns"
    client_institution ||--o{ detection_rule : "configures"
    client_institution ||--o{ analyst : "employs"
    client_institution ||--o{ end_user : "onboards"
    client_institution ||--o{ investigation_case : "owns"
    end_user ||--o{ account : "opens"
    end_user ||--o{ device_session : "logs in via"
    device ||--o{ device_session : "produces"
    account ||--o{ transaction : "is source of"
    account ||--o{ transaction : "is destination of"
    device_session ||--o{ transaction : "originates"
    transaction ||--|| risk_score_event : "scored as"
    risk_decision_dim ||--o{ risk_score_event : "labels"
    ml_model ||--o{ risk_score_event : "produces"
    transaction ||--o{ alert : "may raise"
    fraud_type_dim ||--o{ alert : "categorizes"
    alert_status_dim ||--o{ alert : "states"
    detection_rule ||--o{ alert : "may fire"
    investigation_case ||--o{ alert : "bundles"
    case_status_dim ||--o{ investigation_case : "states"
    analyst ||--o{ investigation_case : "assigned to"
    investigation_case ||--o| sar_report : "may file"
    sanctions_watchlist ||--o{ sar_report : "may match"
    sanctions_watchlist ||--o{ alert : "may screen-hit"
    analyst ||--o{ agent_interaction_log : "issues"
    investigation_case ||--o{ agent_interaction_log : "context for"
```

---

## 6. Table Definitions

### 6.1 Reference / Dimension tables

#### 1. industry_vertical
**Description:** Catalog of business types that NovaRisk sells to. Used to segment revenue and tailor models.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(40) | UNIQUE, NOT NULL | Short code (e.g., `commercial_bank`) |
| description | VARCHAR(255) |  | Human description |

**Sample:**

| id | code | description |
|----|------|-------------|
| 1 | commercial_bank | Commercial bank serving SMB and enterprise clients |
| 2 | credit_union | Member-owned credit union |
| 3 | digital_fintech | Cloud-native challenger fintech |

---

#### 2. fraud_type_dim
**Description:** Catalog of fraud / money-laundering typologies. `severity_weight` multiplies into priority calculations.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(40) | UNIQUE, NOT NULL | e.g., `account_takeover`, `wire_fraud`, `deepfake_onboarding` |
| description | VARCHAR(255) |  | Plain-English typology description |
| severity_weight | FLOAT | NOT NULL | 0.5 (low harm) – 1.2 (high harm) |

---

#### 3. risk_decision_dim
**Description:** The four possible outputs of the real-time scoring API. The decision is chosen by score thresholds (APPROVE < 400 ≤ STEP_UP < 600 ≤ REVIEW < 800 ≤ DECLINE).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(20) | UNIQUE, NOT NULL | APPROVE / STEP_UP / REVIEW / DECLINE |
| description | VARCHAR(255) |  | What the bank's UI does on this decision |

---

#### 4. alert_status_dim
**Description:** Alert lifecycle states. Most alerts start `OPEN`, get triaged to `IN_REVIEW`, then close as false positive or true positive (or escalate into a case).

#### 5. case_status_dim
**Description:** Investigation case lifecycle states from `OPEN` to `SAR_FILED` / `CLOSED_NO_ACTION`.

---

### 6.2 Core entity tables

#### 6. client_institution
**Description:** A bank, credit union, fintech, BNPL lender, or payment processor that buys NovaRisk's platform. **This is NovaRisk's customer.** Twelve are seeded in this dataset.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| legal_name | VARCHAR(120) | NOT NULL | e.g., "Pioneer Federal Credit Union" |
| industry_vertical_id | INTEGER | FK → industry_vertical.id | |
| headquarters_country | VARCHAR(60) |  | |
| headquarters_state | VARCHAR(60) |  | |
| contract_start_date | DATETIME | NOT NULL | When the client signed (9 months – 3 years ago) |
| annual_contract_value_usd | FLOAT | NOT NULL | $240K – $1.2M |
| is_active | BOOLEAN | NOT NULL | |

**Sample:**

| id | legal_name | headquarters_country | annual_contract_value_usd |
|----|------------|----------------------|----------------------------|
| 1 | Pioneer Federal Credit Union | USA | 320,000 |
| 3 | Northwind Pay | USA | 880,000 |
| 4 | Skyline National Bank | USA | 1,200,000 |

---

#### 7. sanctions_watchlist
**Description:** Names / entities flagged on OFAC, EU, UK, Interpol, or internal PEP lists. AML transactions are screened against this — a hit is grounds for a SAR.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| list_source | VARCHAR(40) | NOT NULL | OFAC_SDN / EU_SANCTIONS / UK_HMT / INTERNAL_PEP / INTERPOL |
| listed_name | VARCHAR(160) | NOT NULL | Person or entity name |
| listed_country | VARCHAR(60) |  |  |
| risk_tier | VARCHAR(20) | NOT NULL | HIGH / MEDIUM / LOW |
| added_on | DATETIME | NOT NULL |  |

---

#### 8. device
**Description:** A unique device fingerprint (hash of browser version, fonts, screen size, OS, etc.). Behavioral biometrics let us spot when the same physical phone is being used by ten supposedly unrelated accounts — a hallmark of organized fraud rings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| fingerprint_hash | VARCHAR(64) | UNIQUE, NOT NULL | 48-char hex hash |
| device_type | VARCHAR(20) | NOT NULL | mobile / desktop / tablet |
| os_family | VARCHAR(20) | NOT NULL | iOS / Android / Windows / macOS / Linux |
| browser_family | VARCHAR(30) |  | Chrome / Safari / Firefox / Edge / Mobile App |
| first_seen_at | DATETIME | NOT NULL |  |
| is_emulator | BOOLEAN | NOT NULL | True ≈ 4% (red flag) |

---

#### 9. ml_model
**Description:** A scoring model version deployed for a specific client. NovaRisk's signature is **unsupervised clustering** — models that find anomalies without needing labeled fraud examples. Each client has 2 models: one **champion** (in production) and one **challenger** (being A/B tested).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| client_institution_id | INTEGER | FK → client_institution.id |  |
| model_name | VARCHAR(80) | NOT NULL | e.g., `unsupervised_clustering_v2.3.7` |
| model_family | VARCHAR(40) | NOT NULL | unsupervised_clustering / supervised_gbdt / graph_anomaly / deep_sequence |
| version | VARCHAR(20) | NOT NULL | Semver |
| deployed_at | DATETIME | NOT NULL |  |
| is_champion | BOOLEAN | NOT NULL | Exactly one champion per client at a time |

---

#### 10. detection_rule
**Description:** Hand-authored rules per client. Live alongside ML scores — sometimes catching things ML missed, sometimes acting as guardrails.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| client_institution_id | INTEGER | FK → client_institution.id |  |
| rule_code | VARCHAR(40) | NOT NULL | e.g., `STRUCTURING_PATTERN`, `KNOWN_MULE_DEVICE` |
| rule_description | VARCHAR(255) | NOT NULL | Plain-English condition |
| threshold_score | INTEGER | NOT NULL | Minimum score to fire (640–880) |
| is_enabled | BOOLEAN | NOT NULL | ~8% disabled (tuning down) |

---

#### 11. analyst
**Description:** Fraud or AML analyst at a client institution. They own alerts and cases, and they're the ones chatting with Vera in `agent_interaction_log`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| client_institution_id | INTEGER | FK → client_institution.id |  |
| full_name | VARCHAR(120) | NOT NULL |  |
| email | VARCHAR(255) | UNIQUE, NOT NULL |  |
| seniority | VARCHAR(20) | NOT NULL | junior / senior / lead |
| hired_on | DATETIME | NOT NULL |  |

---

#### 12. end_user
**Description:** A consumer or business who is a *customer of the bank* (not of NovaRisk). This is the bottom of the customer hierarchy: NovaRisk → client_institution → end_user.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| client_institution_id | INTEGER | FK → client_institution.id |  |
| full_name | VARCHAR(120) | NOT NULL |  |
| email_hash | VARCHAR(64) | NOT NULL | Hashed for privacy — raw email never stored (see JD: "tokenization and hashing to protect sensitive data") |
| country | VARCHAR(60) | NOT NULL |  |
| state | VARCHAR(60) | nullable | US state if `country='USA'` |
| onboarded_at | DATETIME | NOT NULL |  |
| kyc_status | VARCHAR(30) | NOT NULL | VERIFIED (88%) / PENDING (8%) / REJECTED (4%) |
| customer_risk_rating | VARCHAR(20) | NOT NULL | LOW / MEDIUM / HIGH from CDD |
| is_pep_match | BOOLEAN | NOT NULL | ~2%, politically exposed person |

---

#### 13. account
**Description:** A financial account at a client institution (checking, savings, card, wallet). One end_user can have several.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| end_user_id | INTEGER | FK → end_user.id |  |
| client_institution_id | INTEGER | FK → client_institution.id | Denormalized for fast joins |
| account_number_masked | VARCHAR(40) | NOT NULL | Last 4 digits only |
| account_type | VARCHAR(30) | NOT NULL | checking / savings / credit_card / debit_card / wallet |
| opened_at | DATETIME | NOT NULL |  |
| is_closed | BOOLEAN | NOT NULL | ~5% closed |
| daily_limit_usd | FLOAT | NOT NULL | $3K (wallet) – $50K (savings) |

---

#### 14. device_session
**Description:** A login or app session pairing a device with an end user. **Cross-user device sharing in this table is a coordinated-attack-ring signal** — about 8% of devices serve multiple users in this dataset, mimicking real-world fraud rings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| device_id | INTEGER | FK → device.id |  |
| end_user_id | INTEGER | FK → end_user.id |  |
| session_started_at | DATETIME | NOT NULL |  |
| session_ended_at | DATETIME | NOT NULL |  |
| ip_address | VARCHAR(45) | NOT NULL | IPv4 |
| geo_country | VARCHAR(60) |  | From IP geolocation |
| geo_city | VARCHAR(80) |  |  |
| is_vpn | BOOLEAN | NOT NULL | ~18% — many legitimate, some adversarial |

---

#### 15. transaction
**Description:** **The headline table.** A payment, transfer, withdrawal, or top-up event posted to NovaRisk's scoring API. Every row in this table generates one row in `risk_score_event`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| source_account_id | INTEGER | FK → account.id | Who's paying |
| destination_account_id | INTEGER | FK → account.id, nullable | Who's receiving (null for cash withdrawals, external wallet, etc.) |
| device_session_id | INTEGER | FK → device_session.id | Session that originated the txn |
| transaction_type | VARCHAR(30) | NOT NULL | wire / ach_push / ach_pull / card_purchase / p2p_transfer / atm_withdrawal / wallet_topup |
| channel | VARCHAR(30) | NOT NULL | mobile_app / web / branch / api / atm |
| amount_usd | FLOAT | NOT NULL | Normalized to USD |
| currency | VARCHAR(3) | NOT NULL | ISO 4217 |
| counterparty_country | VARCHAR(60) |  | Where the money is going |
| initiated_at | DATETIME | NOT NULL | Must lie inside its `device_session` window |
| settled_at | DATETIME | nullable | ~85% have settled; null = still pending |
| is_high_risk_corridor | BOOLEAN | NOT NULL | True iff counterparty_country ∈ {Iran, NK, Syria, Belarus, Russia, Myanmar} |

**Sample:**

| id | source_account_id | amount_usd | counterparty_country | is_high_risk_corridor |
|----|-------------------|-----------|----------------------|------------------------|
| 1 | 254 | 82.93 | Australia | false |
| 2 | 766 | 67.43 | Myanmar | true |
| 3 | 210 | 764.27 | Belarus | true |

---

#### 16. risk_score_event
**Description:** The output of NovaRisk's real-time scoring API for one transaction. 1:1 with `transaction`. Median `latency_ms` is ~100 — the platform's SLA promise.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| transaction_id | INTEGER | UNIQUE, FK → transaction.id | 1:1 |
| ml_model_id | INTEGER | FK → ml_model.id | The champion model in production at score time |
| decision_id | INTEGER | FK → risk_decision_dim.id | Mapped from score band |
| risk_score | INTEGER | NOT NULL | 0 (clean) – 999 (very risky) |
| scored_at | DATETIME | NOT NULL | initiated_at + 10–200 ms |
| latency_ms | INTEGER | NOT NULL | API round-trip latency |
| top_feature | VARCHAR(80) | NOT NULL | Which signal contributed most — explainability output |

---

#### 17. alert
**Description:** Triggered when a `risk_score_event` has `risk_score >= 600` (the unified alert threshold — see §7.3) or trips a detection rule. May or may not become part of a case. Also carries the sanctions-screening result for the underlying transaction.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| transaction_id | INTEGER | FK → transaction.id |  |
| detection_rule_id | INTEGER | FK → detection_rule.id, nullable | Null = pure ML alert, no rule fired |
| fraud_type_id | INTEGER | FK → fraud_type_dim.id |  |
| status_id | INTEGER | FK → alert_status_dim.id |  |
| case_id | INTEGER | FK → investigation_case.id, nullable | Set only when status is `ESCALATED` or `CLOSED_CONFIRMED_FRAUD` (see §7.8) |
| watchlist_match_id | INTEGER | FK → sanctions_watchlist.id, nullable | Non-null when the underlying transaction matched an OFAC / PEP / internal-PEP entry during AML screening. The underlying per-alert hit probability is **18% for wire / high-risk-corridor** txns and **4% otherwise**. In a 90-day, ~140-alert snapshot the observed rates typically land in **~10–25% / ~2–7%** respectively — the wire / high-risk-corridor sub-bucket has only ~30 alerts so its observed rate can fall outside any tight band purely from binomial sampling noise (95% Wilson CI for n=34, p=0.18 is roughly [8%, 33%]) |
| raised_at | DATETIME | NOT NULL |  |
| is_true_positive | BOOLEAN | nullable | Strict mapping (§7.9): `CLOSED_CONFIRMED_FRAUD`→True, `CLOSED_FALSE_POSITIVE`→False, all other statuses→NULL |

---

#### 18. investigation_case
**Description:** A bundle of alerts under one analyst's investigation. Cases are how analysts work — one alert is just a ping, but a *cluster* of alerts on the same account or device tells a story worth investigating.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| client_institution_id | INTEGER | FK → client_institution.id | All bundled alerts and the assigned analyst belong to this same client (invariant, see §7.10) |
| assigned_analyst_id | INTEGER | FK → analyst.id | Always from the same client as `client_institution_id` |
| case_status_id | INTEGER | FK → case_status_dim.id |  |
| opened_at | DATETIME | NOT NULL | **After the LATEST bundled alert's `raised_at`** — analysts can only bundle alerts that have already been raised |
| closed_at | DATETIME | nullable | Null while open. When set: `closed_at > filed_at` (admin close happens after SAR is filed) |
| total_exposure_usd | FLOAT | NOT NULL | Sum of bundled alerts' `transaction.amount_usd` ± noise (bidirectional, roughly ±5%) |
| priority | VARCHAR(20) | NOT NULL | LOW / MEDIUM / HIGH / CRITICAL |

---

#### 19. sar_report
**Description:** A SAR (Suspicious Activity Report) filed with FinCEN. Exists only when `investigation_case.case_status_id` maps to `SAR_FILED`. `ai_drafted = TRUE` ≈ 80% — NovaRisk's automated SAR-filing product wrote the narrative.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| case_id | INTEGER | UNIQUE, FK → investigation_case.id | 1:1 with SAR-filed cases |
| watchlist_match_id | INTEGER | FK → sanctions_watchlist.id, nullable | If the SAR was triggered by an OFAC/PEP hit |
| filing_reference | VARCHAR(40) | UNIQUE, NOT NULL | `FINCEN-YYYYMMDD-NNNNN` |
| filed_at | DATETIME | NOT NULL |  |
| narrative_summary | TEXT | NOT NULL | Plain-English description filed to FinCEN |
| total_reported_amount_usd | FLOAT | NOT NULL |  |
| ai_drafted | BOOLEAN | NOT NULL | True ≈ 80% |

**Sample narrative:**
> "Subject's device fingerprint was previously associated with confirmed fraud at another institution via the Data Consortium. 4 subsequent transactions totaling $6,190 from account ****8602 were blocked or reversed."

---

#### 20. agent_interaction_log
**Description:** Conversational AI agent (Vera) interactions with analysts. Each row is one analyst question routed to one of four sub-agents (Detection, Optimization, Investigation, Reporting), which then calls one tool. **This table is the audit trail of the AI agent product** — used for compliance review and for measuring tool-calling latency / cost.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK |  |
| analyst_id | INTEGER | FK → analyst.id | Who asked |
| case_id | INTEGER | FK → investigation_case.id, nullable | Often (~85%) tied to a case |
| agent_name | VARCHAR(40) | NOT NULL | Detection / Optimization / Investigation / Reporting |
| user_query | TEXT | NOT NULL | The analyst's natural-language question |
| tool_called | VARCHAR(60) | NOT NULL | Which tool the agent invoked (function-calling) |
| tokens_used | INTEGER | NOT NULL | LLM tokens consumed |
| latency_ms | INTEGER | NOT NULL | End-to-end response time |
| human_approved | BOOLEAN | NOT NULL | True ≈ 92% — the analyst accepted the agent's output |
| occurred_at | DATETIME | NOT NULL |  |

---

## 7. Data Generation Rules

### 7.1 Temporal Ordering (always enforced)

1. `client_institution.contract_start_date` < `end_user.onboarded_at` < `account.opened_at` < `device_session.session_started_at` < `transaction.initiated_at` < `risk_score_event.scored_at` < `alert.raised_at` < `investigation_case.opened_at` < `sar_report.filed_at` < `investigation_case.closed_at`
2. `device_session.session_ended_at` > `session_started_at`
3. A transaction's `initiated_at` always falls inside its session's `[started, ended]` window.
4. A device_session's `session_started_at` must be after the user's **first** `account.opened_at` (a user with no account cannot transact, and we only model sessions that lead to transactions).
5. `investigation_case.opened_at` is after the **latest** `raised_at` of all bundled alerts (not the earliest — analysts can only bundle alerts that have already been raised).

### 7.2 Score-to-decision mapping
- `risk_score >= 800` → `DECLINE`
- `600 ≤ risk_score < 800` → `REVIEW`
- `400 ≤ risk_score < 600` → `STEP_UP`
- `risk_score < 400` → `APPROVE`

### 7.3 Score distribution (BEFORE boost)
- 65% of transactions get a base score in 50–350 (clean)
- 25% in 350–650 (suspicious but not actionable)
- 10% in 650–999 (high-risk tail)
- High-risk corridor transactions get a +80–180 boost on top of the base score
- Transactions over $10K get a +40–120 boost

After the boost, the observed distribution will lean slightly higher — the base distribution above is the **untouched** baseline before any boost is applied. The alert threshold (§7.3.1) is `600`, so an alert can be raised from any base bucket once the boosts push the final score over 600 — alerts are *not* confined to the 10% pre-boost tail.

### 7.3.1 Unified alert threshold

An alert is raised when **`risk_score >= 600` (the REVIEW band start)** OR when an enabled detection rule fires for that transaction. The 600 threshold is intentional — it's the same boundary the decision engine uses to switch from STEP_UP to REVIEW.

### 7.4 Alert lifecycle distribution
| Status | Probability |
|--------|-------------|
| OPEN | 10% |
| IN_REVIEW | 15% |
| ESCALATED | 25% |
| CLOSED_FALSE_POSITIVE | 30% |
| CLOSED_CONFIRMED_FRAUD | 20% |

### 7.5 Case lifecycle distribution
| Status | Probability |
|--------|-------------|
| OPEN | 10% |
| INVESTIGATING | 30% |
| PENDING_SAR | 15% |
| SAR_FILED | 30% |
| CLOSED_NO_ACTION | 15% |

### 7.6 Coordinated attack ring signal
~8% of devices are deliberately marked as "shared" and reused across multiple end-users. After natural session sampling, the dataset typically has ~10 devices linked to 5+ distinct users (rings) and a long tail of 2-4-user devices (family sharing / weak signal). The `Detect Coordinated Attack Rings` query exploits this.

### 7.7 Privacy
End-user emails are SHA-256 hashed (`email_hash`); raw emails are never stored — mirrors the JD's "tokenization and hashing to protect sensitive data" expectation.

### 7.8 alert.case_id assignment invariant

`alert.case_id` is **non-null only for alerts whose status is `ESCALATED` or `CLOSED_CONFIRMED_FRAUD`**. Alerts in `OPEN`, `IN_REVIEW`, or `CLOSED_FALSE_POSITIVE` are never bundled into a case (they're still being triaged, or were rejected as false alarms).

### 7.9 is_true_positive ↔ alert_status mapping

| alert_status | is_true_positive |
|--------------|-------------------|
| OPEN | NULL |
| IN_REVIEW | NULL |
| ESCALATED | NULL |
| CLOSED_FALSE_POSITIVE | False |
| CLOSED_CONFIRMED_FRAUD | True |

Strictly enforced — these two columns are never out of sync.

### 7.10 Cross-table business invariants (cannot be expressed in DDL)

These rules are enforced in the generator but cannot be captured by foreign keys alone:

1. **Champion routing**: `risk_score_event.ml_model_id` belongs to a model whose `client_institution_id` equals the transaction's source-account client. ~85% of events use the **champion**, ~15% use the **challenger** (A/B traffic split). Each client has exactly one champion at any time.
2. **Analyst-case affinity**: `investigation_case.assigned_analyst_id.client_institution_id == investigation_case.client_institution_id`. Analysts work for a single bank.
3. **Agent-case affinity**: when `agent_interaction_log.case_id` is set, the analyst on the row belongs to that case's client institution.
4. **Account-user co-tenancy (denormalization)**: `account.client_institution_id == end_user.client_institution_id` for the linked user. The duplicated FK exists for query speed and is kept in sync by the generator.
5. **Bundled alerts share a client**: all alerts attached to one `investigation_case` resolve to the same `client_institution_id` via their source account.
6. **Cross-client destination accounts are allowed**: `transaction.destination_account_id` may belong to a *different* `client_institution` than the source — this models real cross-bank wires / ACH transfers, and is the only place where a row crosses tenant boundaries.

### 7.11 `transaction.amount_usd` vs `transaction.currency`

`amount_usd` is **always** the USD-equivalent value at transaction time — NovaRisk's platform normalizes to USD for cross-tenant comparability. `currency` is the **original** transaction currency (ISO 4217); it can be USD, EUR, GBP, etc. Roughly 85% of transactions in this dataset are originated in USD because the client base is mostly US institutions. Reading `amount_usd` is always safe regardless of the `currency` field.

### 7.12 High-risk-corridor country list

`is_high_risk_corridor = (counterparty_country ∈ {Iran, North Korea, Syria, Belarus, Russia, Myanmar})`. This is a **demo simplification**. In a real AML system these countries sit at different OFAC tiers — Iran / NK / Syria are comprehensive-sanctions, Russia / Belarus are sectoral, Myanmar is something in between — and the boolean flag would be replaced by a 3- or 4-level rating. The country mix in this dataset targets ~5% of transactions in high-risk corridors (matches industry norms).

---

## 8. File Manifest

| # | Filename | Table | Rows | Depends on |
|---|----------|-------|------|------------|
| 01 | 01_industry_vertical.tsv | industry_vertical | 5 | — |
| 02 | 02_fraud_type_dim.tsv | fraud_type_dim | 9 | — |
| 03 | 03_risk_decision_dim.tsv | risk_decision_dim | 4 | — |
| 04 | 04_alert_status_dim.tsv | alert_status_dim | 5 | — |
| 05 | 05_case_status_dim.tsv | case_status_dim | 5 | — |
| 06 | 06_client_institution.tsv | client_institution | 12 | industry_vertical |
| 07 | 07_sanctions_watchlist.tsv | sanctions_watchlist | 50 | — |
| 08 | 08_device.tsv | device | 400 | — |
| 09 | 09_ml_model.tsv | ml_model | 24 | client_institution |
| 10 | 10_detection_rule.tsv | detection_rule | 60 | client_institution |
| 11 | 11_analyst.tsv | analyst | 42 | client_institution |
| 12 | 12_end_user.tsv | end_user | 600 | client_institution |
| 13 | 13_account.tsv | account | 800 | end_user |
| 14 | 14_device_session.tsv | device_session | 600 | device, end_user |
| 15 | 15_transaction.tsv | transaction | 800 | account, device_session |
| 16 | 16_risk_score_event.tsv | risk_score_event | 800 | transaction, ml_model |
| 17 | 17_alert.tsv | alert | 143 | transaction, detection_rule, fraud_type, alert_status, investigation_case, sanctions_watchlist |
| 18 | 18_investigation_case.tsv | investigation_case | 32 | client_institution, analyst, case_status |
| 19 | 19_sar_report.tsv | sar_report | 9 | investigation_case, sanctions_watchlist |
| 20 | 20_agent_interaction_log.tsv | agent_interaction_log | 120 | analyst, investigation_case |

**Total rows:** ~4,540

> Why are there fewer cases (32) and SARs (9) than in the first cut? After the **alert→case bundling invariant** (§7.8) was tightened to admit only `ESCALATED` and `CLOSED_CONFIRMED_FRAUD` alerts, the eligible pool dropped from ~all alerts to about half (44%), and the resulting per-client case count fell accordingly. This is the correct realistic shape — most alerts never become cases.

---

## 9. Database Schema (SQLite DDL excerpt)

```sql
CREATE TABLE client_institution (
    id INTEGER PRIMARY KEY,
    legal_name VARCHAR(120) NOT NULL,
    industry_vertical_id INTEGER NOT NULL REFERENCES industry_vertical(id),
    headquarters_country VARCHAR(60),
    headquarters_state VARCHAR(60),
    contract_start_date DATETIME NOT NULL,
    annual_contract_value_usd FLOAT NOT NULL,
    is_active BOOLEAN NOT NULL
);

CREATE TABLE "transaction" (
    id INTEGER PRIMARY KEY,
    source_account_id INTEGER NOT NULL REFERENCES account(id),
    destination_account_id INTEGER REFERENCES account(id),
    device_session_id INTEGER NOT NULL REFERENCES device_session(id),
    transaction_type VARCHAR(30) NOT NULL,
    channel VARCHAR(30) NOT NULL,
    amount_usd FLOAT NOT NULL,
    currency VARCHAR(3) NOT NULL,
    counterparty_country VARCHAR(60),
    initiated_at DATETIME NOT NULL,
    settled_at DATETIME,
    is_high_risk_corridor BOOLEAN NOT NULL
);

CREATE TABLE risk_score_event (
    id INTEGER PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE REFERENCES "transaction"(id),
    ml_model_id INTEGER NOT NULL REFERENCES ml_model(id),
    decision_id INTEGER NOT NULL REFERENCES risk_decision_dim(id),
    risk_score INTEGER NOT NULL,
    scored_at DATETIME NOT NULL,
    latency_ms INTEGER NOT NULL,
    top_feature VARCHAR(80) NOT NULL
);
-- ... 17 more tables ...
```

> `transaction` is a reserved word in SQLite, so always quote it as `"transaction"` (or alias it: `FROM "transaction" t`) in queries.
