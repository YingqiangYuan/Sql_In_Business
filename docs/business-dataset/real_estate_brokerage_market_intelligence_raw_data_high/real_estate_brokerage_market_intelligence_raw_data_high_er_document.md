# Real Estate Brokerage — Market Intelligence Raw Data

## A One-Page Guide for People New to the Industry

Before diving into tables and columns, here is how to think about what this data represents in the real world. If you've never bought a home through an agent, or never worked in real estate, the schema makes more sense once you know the underlying story.

### What is a residential brokerage?

A **residential brokerage** is a company that helps people buy and sell homes. They don't own the houses — they're the middlemen. The brokerage employs (or contracts with) licensed **real estate agents**, who do the actual work of meeting clients, listing homes, showing properties, and negotiating offers.

Brokerages make money exclusively from **commissions** — a percentage (typically 5-6% of the sale price) charged when a home actually changes hands. This commission is normally split 50/50 between the seller's agent and the buyer's agent. Each side's commission is then split again between the agent and their brokerage — junior agents might keep 65-70%, while senior agents with proven track records keep 80-88%. The economics are brutal: if no deal closes, nobody gets paid.

This dataset is built around a fictional brokerage called **Crestline Realty** — a mid-sized company with about 200 agents working across three regions (Bay Area, Southern California, Pacific Northwest). Crestline holds maybe 2-3% market share in each of these regions — competitors include big names like Compass, Coldwell Banker, Keller Williams, Redfin, and Berkshire Hathaway HomeServices. Crestline isn't the biggest, but its leadership believes it can win by giving agents better data and tools than the competition.

### How does a typical home sale actually unfold?

The story behind almost every row in this dataset:

1. **A homeowner decides to sell.** They contact a real estate agent (the "listing agent"). The agent visits the house, suggests a price, signs a listing agreement, and **puts the home on the market** by entering it into the **MLS** (see next section).
2. **Other agents discover the listing.** Their buyer clients are searching for "3-bedroom homes in 94301 under $2M." The MLS surfaces the home; the buyer's agent schedules a **showing** — they physically walk the buyer through the property.
3. **The buyer makes an offer.** Their agent writes it up. The seller might accept, reject, or counter. In a hot market, multiple buyers compete; in a cool market, the seller might lower the asking price (a "price reduction") to attract attention.
4. **A contract is signed.** The listing status flips from "Active" (ACT) to "Pending" (PND). Now there's a 30-45 day escrow period: inspections happen, the bank approves the buyer's mortgage, the title is checked.
5. **The deal closes.** Status flips to "Sold" (SLD). Money changes hands. The agents get paid (typically a week or two after close).
6. **Sometimes deals fall apart.** Inspections reveal hidden problems; the buyer's financing collapses; the seller gets cold feet. The status flips back to Active, or to Expired (EXP) / Withdrawn (WTH). About 15-25% of listings never actually close.

Every step above creates rows in this dataset. The schema is essentially a **frozen log of these events** across 3.5 years and 60 zip codes.

### What is the MLS, and why does it matter so much?

The **Multiple Listing Service** is a region-by-region, industry-shared database of every property that's actively for sale. It's the single most important piece of plumbing in residential real estate. It works like this:

- When an agent lists a home, they **must** put it in the MLS so other agents in the region can show it to their buyers.
- The MLS is operated by local Realtor associations, not by any individual brokerage.
- Every licensed agent in the region pays a fee to access the MLS.
- The MLS exposes detailed property data (bedrooms, square footage, photos, list price, status history, days on market) to all member agents.

**Crucial consequence**: when Crestline pulls "MLS data," they get information on **every listing in the region**, not just their own. That's why `mls_property`, `mls_listing`, and `mls_sold_transaction` in this dataset contain both Crestline-owned listings (~30%) AND competitor listings (~70%). Crestline sees Compass's listings, Compass sees Crestline's — that's the whole point. This is also why analyzing "what's our market share in zip 94301?" or "what's Compass charging vs. us?" is possible: the MLS gives everyone the same shared view of the entire market.

### What lives in Crestline's private CRM?

The CRM (Customer Relationship Management system, in this case a Salesforce-style setup) is the **opposite** of the MLS — it's Crestline's **private** data: leads they've captured, customers they're working with, sales pipeline, agent activity logs, internal commission accounting. No competitor can see any of this. The CRM is where Crestline's competitive advantage lives.

Every Crestline agent who makes a phone call, sends an email, hosts an open house, or holds a buyer-consultation meeting logs that activity in the CRM. Every buyer or seller who walks into a Crestline open house becomes a `crm_contact`. Every serious conversation about buying or selling a specific home becomes a `crm_opportunity` that moves through pipeline stages (Lead → Qualified → Showing → Offer → Under Contract → Closed Won/Lost). When deals close, `crm_transaction` and `crm_commission_split` record who got paid what.

### Why pull in external data (Zillow, Freddie Mac, Census, Walk Score)?

Internal data tells you what Crestline did. External data tells you **what the world around Crestline was doing at the same time**. If sales volume dropped in Q4 2023, was that Crestline's fault, or was it because the Federal Reserve had pushed 30-year mortgage rates to 7.79%? Without the external context, you can't tell. The four external feeds in this dataset all answer "what was the market backdrop?" questions:

- **Zillow Home Value Index** — what's a typical home worth in this zip code right now?
- **Zillow Market Temperature** — is this zip currently hot (bidding wars) or cool (concessions)?
- **Freddie Mac mortgage rates** — what was the cost of borrowing this week?
- **Census/BLS demographics** — how rich, employed, and populated is this county?
- **Walk Score** — how walkable / transit-friendly is this specific address?

### Why does this dataset matter?

A brokerage with 200 agents closes maybe 2,500-3,000 deals per year. Each deal involves dozens of touchpoints, hundreds of dollars of marketing spend, and weeks of agent effort. Sitting on top of years of this transactional history are answers to questions that drive the entire business:

- **Pricing**: When we list a 3BR house in Palo Alto for $2.4M, is that the right price? What did comparable homes close for last quarter?
- **Performance**: Which of our 200 agents are the most productive? Why?
- **Market temperature**: Is Mountain View heating up or cooling down? Should we tell sellers "list now" or "wait six months"?
- **Opportunity finding**: Are there zip codes where we have very few listings but high buyer demand? That's where we should recruit more agents.
- **Forecasting**: Given mortgage rates are at 6.7% and trending sideways, what's our likely transaction volume next quarter?
- **Customer matching**: We have 5,000 buyer-side contacts in our CRM. Which of our currently-active listings would each one find interesting?

Every analytical question above requires **joining data across the three domains** — MLS (what's happening in the market), CRM (what's happening inside our company), and external (what's happening in the macro environment). That's exactly why this dataset is structured the way it is.

---

## How the Data "Grows": From Real-World Events to Database Rows

The schema below is not arbitrary — each table corresponds to a real-world event or entity. This is the cause-and-effect chain you'll see threading through the table definitions:

### MLS domain — public market record

| Real-world event | Resulting database row |
|---|---|
| A house exists at 123 Main St, Palo Alto | `mls_property` (one row, persistent) |
| A homeowner decides to list it on June 1 | `mls_listing` (new row, status=ACT) |
| The agent enters the listing into MLS | `mls_listing_event_history` (event_type=STATUS_CHANGE, new_status=ACT) |
| 7 days later, no offers — agent drops price $50K | `mls_listing_event_history` (event_type=PRICE_CHANGE) |
| A buyer's agent shows the home to a client | `mls_listing_showing` (one row per visit) |
| Buyer makes accepted offer 20 days in | `mls_listing` status flips to PND; `mls_listing_event_history` records the flip; `mls_pending_sale` row appears |
| Escrow closes 35 days later | `mls_listing` status flips to SLD; `mls_pending_sale` row disappears; `mls_sold_transaction` row appears |
| The same house is re-listed 3 years later | A **new** `mls_listing` row, but same `mls_property` row |

The MLS domain is the **public diary of the housing market** — every transition, price change, and showing is recorded for everyone to see.

### CRM domain — Crestline's private workspace

| Real-world event | Resulting database row |
|---|---|
| Stranger walks into a Crestline open house, leaves email | `crm_contact` (Contact_Type=Lead) |
| Agent calls them next day to follow up | `crm_agent_activity` (Activity_Type=CALL) |
| They mention they're buying, want 3BR in 94040 under $1.8M | `crm_contact` updated with `Preferred_*` fields |
| Agent creates a sales opportunity to track this lead | `crm_opportunity` (StageName=Lead, Type=Buyer) |
| Agent emails them 4 listings to consider | 4× `crm_agent_activity` (Activity_Type=EMAIL) |
| They tour 2 of them | 2× `crm_agent_activity` (Activity_Type=SHOWING), and on Crestline-owned listings, also `mls_listing_showing` rows |
| They like one, make an offer | `crm_opportunity` advances to StageName=Offer, then Under Contract |
| Offer accepted, deal closes 45 days later | `crm_opportunity` → Closed Won; `crm_transaction` row created; `crm_commission_split` row(s) — agent gets $30K, company keeps $6K |
| Or: financing falls through | `crm_opportunity` → Closed Lost; `Lost_Reason__c="Financing fell through"` |

The CRM domain is the **inside-the-company funnel** — every contact, every conversation, every dollar of payout is tracked, and the agent-by-agent productivity story emerges from it.

### External domain — context from the outside world

| Real-world event | Resulting database row |
|---|---|
| Each calendar month, Zillow recalculates ZHVI per zip | One row per zip per month in `ext_zillow_home_value_index` |
| Each week, Freddie Mac publishes the PMMS survey | One row per week in `ext_freddie_mac_mortgage_rate` |
| Each year, Census updates county demographics | One row per county per year in `ext_census_demographics` |
| When Crestline lists a new property, they fetch its Walk Score once | One row per property in `ext_walk_score` |

External data is **slower-moving** than MLS/CRM — monthly, weekly, yearly — but it provides the **denominator and the context** that makes the other two domains interpretable.

### How the three domains interlock

```
                  ┌──────────────────────────────┐
                  │  MLS (public, full market)   │
                  │  "What is happening across   │
                  │  every brokerage in town?"   │
                  └──────────────┬───────────────┘
                                 │ shares agent licenses + property IDs
                                 ▼
   ┌─────────────────────────────────────────────────────┐
   │  CRM (private, Crestline only)                      │
   │  "What is happening inside our company —            │
   │   who's working with whom, what's closing?"         │
   └─────────────────────┬───────────────────────────────┘
                         │ joins by zip + close month + listing
                         ▼
   ┌─────────────────────────────────────────────────────┐
   │  External (public, macro context)                   │
   │  "What were the market and macro conditions         │
   │   when all of the above happened?"                  │
   └─────────────────────────────────────────────────────┘
```

Pulling these three together is what turns "raw operational data" into **market intelligence**.

---

## Scope and Snapshot

- **Geography**: 3 markets (Bay Area, Southern California, Pacific Northwest), 60 zip codes total (about 20 per market). Zip codes are pre-labeled with a temperature (HOT / STABLE / COOL) that drives realistic differences in days-on-market and sale-to-list ratio.
- **Time window**: 2023-01-01 to 2026-06-05 (3.4 years of history).
- **Effective "current date"**: 2026-06-05. All "today" / "currently active" semantics in the schema are anchored to this date.
- **Crestline's footprint inside this scope**: ~30% of all MLS listings in the 60-zip footprint are Crestline-branded. The other ~70% are 8 competitor brokerages.

---

## Dataset Statistics

- **Tables:** 23
- **Total Records:** ~328,000 rows
- **Relationships:** 19 hard FKs + 6 nullable FKs (`crm_contact.Owner_Agent_Id__c`, `crm_opportunity.Listing_Id__c`, `crm_transaction.Sold_Id__c`, `crm_agent_activity.Contact_Id__c`, `crm_agent_activity.Opportunity_Id__c`, `mls_listing_showing.Contact_Id__c`) — plus loose license/brokerage joins between MLS and CRM
- **Special features:** MLS↔CRM coupling via license number (Crestline owns the disjoint `DRE00001-200` range, competitors use `DRE9*`); 5-form Crestline brokerage spelling variants in `LISTING_OFFICE_NAME` (so dbt staging has fuzzy-matching work to do); buyer-demand signal via `mls_listing_showing`

> The dataset is intentionally **source-faithful**: MLS-style field naming (`LIST_PRICE`, `STATUS_CD`, `DOM`), Salesforce-style custom field suffixes (`__c`, `LastModifiedDate`), source-system status enums (`ACT` / `PND` / `SLD`), and a small amount of deliberately dirty data (ZIP+4 format, near-duplicate contacts, brokerage-name typos). The point is that downstream cleaning / standardization layers have something realistic to clean.

See `..._design_decisions.md` for the design rationale and revision log (R0 → R3).

---

## Entity Relationship Diagram

```mermaid
erDiagram
    geo_market ||--o{ geo_county : "contains"
    geo_county ||--o{ geo_city : "contains"
    geo_city ||--o{ geo_zip_code : "contains"
    geo_market ||--o{ crm_office : "hosts"

    geo_zip_code ||--o{ mls_property : "located in"
    mls_property ||--o{ mls_listing : "is listed as"
    mls_listing ||--o{ mls_listing_event_history : "has events"
    mls_listing ||--o| mls_sold_transaction : "may close as"
    mls_listing ||--o| mls_pending_sale : "may go pending as"
    mls_listing ||--o{ mls_listing_showing : "is shown"

    crm_office ||--o{ crm_agent : "employs"
    crm_agent ||--o{ crm_agent_zip_coverage : "covers"
    geo_zip_code ||--o{ crm_agent_zip_coverage : "covered by"
    crm_agent |o--o{ crm_contact : "may own"

    crm_contact ||--o{ crm_opportunity : "is subject of"
    crm_agent ||--o{ crm_opportunity : "owns"
    mls_listing ||--o{ crm_opportunity : "may relate to"

    crm_opportunity ||--o{ crm_transaction : "closes as"
    mls_sold_transaction ||--o| crm_transaction : "matches"
    crm_transaction ||--o{ crm_commission_split : "splits into"
    crm_agent ||--o{ crm_commission_split : "receives"

    crm_agent ||--o{ crm_agent_activity : "performs"
    crm_contact ||--o{ crm_agent_activity : "involves"
    crm_opportunity ||--o{ crm_agent_activity : "advances"
    crm_contact ||--o{ mls_listing_showing : "attended by"

    geo_zip_code ||--o{ ext_zillow_home_value_index : "tracked by"
    geo_zip_code ||--o{ ext_zillow_market_temperature : "tracked by"
    geo_county ||--o{ ext_census_demographics : "described by"
    mls_property ||--o| ext_walk_score : "scored by"

    crm_agent }o..o{ mls_listing : "license join (loose)"
```

The dotted "license join" represents the **soft FK**: `mls_listing.LISTING_AGENT_LICENSE` matches `crm_agent.License_Number__c` ONLY for Crestline-owned listings (~30%). Non-Crestline listings use a disjoint `DRE9*` license range and will never match a Crestline agent.

---

## Table Definitions

### Geo Reference Dimensions

#### 1. `geo_market`

Top-level market segmentation.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| market_id | INTEGER | PK | Surrogate key |
| market_code | VARCHAR(10) | NOT NULL, UNIQUE | Short code (BAY, SOCAL, PNW) |
| market_name | VARCHAR(100) | NOT NULL | Full name |
| state | VARCHAR(2) | NOT NULL | Primary state |

**Rows:** 3

#### 2. `geo_county`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| county_id | INTEGER | PK | Surrogate key |
| county_name | VARCHAR(100) | NOT NULL | County name |
| state | VARCHAR(2) | NOT NULL | State |
| market_id | INTEGER | FK → geo_market | Parent market |

**Rows:** 12

#### 3. `geo_city`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| city_id | INTEGER | PK | Surrogate key |
| city_name | VARCHAR(100) | NOT NULL | City name |
| county_id | INTEGER | FK → geo_county | Parent county |

**Rows:** 30

#### 4. `geo_zip_code`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| zip_id | INTEGER | PK | Surrogate key |
| zip5 | VARCHAR(5) | NOT NULL, UNIQUE | 5-digit ZIP |
| city_id | INTEGER | FK → geo_city | Parent city |
| temperature | VARCHAR(10) | NOT NULL | HOT, STABLE, COOL — drives DOM/SLR distributions |
| price_multiplier | FLOAT | NOT NULL | Local price level vs. market median |

**Rows:** 60 (20 per market). Temperature distribution: ~18 HOT, ~30 STABLE, ~12 COOL.

---

### MLS Domain (full-market source feed)

#### 5. `mls_property`

Physical property entity (the address itself, persistent across multiple listings).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| PROPERTY_ID | INTEGER | PK | Source surrogate key |
| STREET_NUM | VARCHAR(20) | NOT NULL | Street number |
| STREET_NAME | VARCHAR(200) | NOT NULL | Street name (~5% have whitespace/case issues) |
| UNIT_NUM | VARCHAR(20) | NULL | Condo unit number |
| CITY | VARCHAR(100) | NOT NULL | City name |
| STATE | VARCHAR(2) | NOT NULL | State |
| ZIP | VARCHAR(10) | NOT NULL | ZIP code (~5% ZIP+4 format) |
| zip_id | INTEGER | FK → geo_zip_code | Resolved ZIP |
| PROPERTY_TYPE | VARCHAR(20) | NOT NULL | SFR, CONDO, TOWNHOUSE, MULTI_FAMILY |
| BED_COUNT | INTEGER | NOT NULL | Bedrooms |
| BATH_COUNT | FLOAT | NOT NULL | Baths (half-baths = 0.5) |
| SQFT | INTEGER | NULL (~8%) | Living area |
| LOT_SQFT | INTEGER | NULL (CONDOs) | Lot size |
| YEAR_BUILT | INTEGER | NULL (~10%) | Year built |
| HOA_FEE | FLOAT | NULL (SFR) | Monthly HOA fee (CONDO/TOWNHOUSE only) |
| GARAGE_SPACES | INTEGER | NULL (~5%) | Garage spaces |
| CREATED_DT | DATETIME | NOT NULL | MLS record creation |

**Rows:** 25,000

#### 6. `mls_listing`

A specific time a property was on the market.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| LISTING_ID | INTEGER | PK | Surrogate key |
| MLS_NUMBER | VARCHAR(20) | NOT NULL, UNIQUE | MLS identifier |
| PROPERTY_ID | INTEGER | FK → mls_property | Parent property |
| LIST_PRICE | FLOAT | NOT NULL | Initial list price |
| LIST_DT | DATE | NOT NULL | Listed date |
| STATUS_CD | VARCHAR(5) | NOT NULL | ACT, PND, SLD, EXP, WTH |
| STATUS_DT | DATE | NOT NULL | Current-status date |
| DOM | INTEGER | NULL | Days on market |
| LISTING_AGENT_LICENSE | VARCHAR(20) | NOT NULL | DRE license. Crestline listings: `DRE{1-200:05d}` (matches `crm_agent.License_Number__c`); competitor: `DRE9{nnnnn}` (disjoint) |
| LISTING_OFFICE_NAME | VARCHAR(200) | NOT NULL | Brokerage name. Crestline variants: `Crestline Realty`, `Crestline Realty Inc`, `Crestline Realty LLC`, `CRESTLINE REALTY`, `Crestline  Realty` (5 forms, ~5% spelling variation) |
| IS_CRESTLINE_LISTING | BOOLEAN | NOT NULL | Convenience boolean derived from OFFICE_NAME at generation time (production dbt staging would compute this) |
| PUBLIC_REMARKS | TEXT | NULL (~5%) | Public description |

**Rows:** 40,000. ~30% (12,118) are Crestline; ~70% (27,882) are competitors.

#### 7. `mls_listing_event_history`

Per-listing event log (price changes + status changes) — renamed from `mls_listing_price_history` to reflect dual event types.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| HISTORY_ID | INTEGER | PK | Surrogate key |
| LISTING_ID | INTEGER | FK → mls_listing | Parent listing |
| EVENT_DT | DATE | NOT NULL | Event date |
| EVENT_TYPE | VARCHAR(20) | NOT NULL | PRICE_CHANGE or STATUS_CHANGE |
| OLD_PRICE | FLOAT | NULL | Prior price |
| NEW_PRICE | FLOAT | NULL | New price |
| OLD_STATUS | VARCHAR(5) | NULL | Prior status |
| NEW_STATUS | VARCHAR(5) | NULL | New status |

**Rows:** 65,000

#### 8. `mls_sold_transaction`

Closed sales (full MLS market view, both Crestline and competitor closings).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| SOLD_ID | INTEGER | PK | Surrogate key |
| LISTING_ID | INTEGER | FK → mls_listing | Closed listing |
| SALE_PRICE | FLOAT | NOT NULL | Final sale price |
| CLOSE_DT | DATE | NOT NULL | Close of escrow |
| LIST_TO_SALE_RATIO | FLOAT | NOT NULL | SALE / LIST. HOT zips ~1.04, COOL ~0.96 |
| BUYER_AGENT_LICENSE | VARCHAR(20) | NOT NULL | Buyer-side license (Crestline ~30%, competitor ~70%) |
| LISTING_AGENT_LICENSE | VARCHAR(20) | NOT NULL | Listing-side license |
| FINANCING_TYPE | VARCHAR(20) | NOT NULL | CASH, CONVENTIONAL, FHA, VA, JUMBO |

**Rows:** ~24,800

#### 9. `mls_pending_sale`

Snapshot of currently-pending listings.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| PENDING_ID | INTEGER | PK | Surrogate key |
| LISTING_ID | INTEGER | FK → mls_listing | Pending listing |
| CONTRACT_DT | DATE | NOT NULL | Contract signed |
| EXPECTED_CLOSE_DT | DATE | NOT NULL | Anticipated close |
| CONTRACT_PRICE | FLOAT | NOT NULL | Agreed price |
| CONTINGENCIES | VARCHAR(200) | NULL | Semicolon-separated contingencies |

**Rows:** ~250 (R2: filtered to current snapshot — contracts within last 60 days of 2026-06-05)

#### 10. `mls_listing_showing` (NEW in R1)

Per-listing showing events — supports buyer-demand signal aggregation for Module 4.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| SHOWING_ID | INTEGER | PK | Surrogate key |
| LISTING_ID | INTEGER | FK → mls_listing | Subject listing |
| Agent_License__c | VARCHAR(20) | NOT NULL | Showing agent's license (loose match to crm_agent for Crestline) |
| Contact_Id__c | VARCHAR(20) | FK → crm_contact (nullable) | Attendee — only set when known Crestline contact attended |
| SHOWING_DT | DATE | NOT NULL | Showing date |
| Showing_Type__c | VARCHAR(20) | NOT NULL | PRIVATE, OPEN_HOUSE, VIRTUAL |
| Resulted_In_Offer__c | BOOLEAN | NOT NULL | Whether attendee made an offer |
| Notes__c | TEXT | NULL (~40%) | Showing agent's notes |

**Rows:** ~72,000. HOT zips average 2.5 showings per listing, STABLE 1.5, COOL 0.6.

---

### CRM Domain (Crestline-only)

#### 11. `crm_office`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Salesforce-style Id |
| Name | VARCHAR(200) | NOT NULL | Office display name |
| Market_Id__c | INTEGER | FK → geo_market | Parent market |
| Street__c, City__c, State__c, Zip__c | various | NOT NULL | Address |
| Opened_Date__c | DATE | NOT NULL | Office opening date |

**Rows:** 8

#### 12. `crm_agent`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Salesforce Id (`AGT00001`...) |
| License_Number__c | VARCHAR(20) | NOT NULL, UNIQUE | DRE license — **the cross-domain join key to `mls_listing.LISTING_AGENT_LICENSE`** (range `DRE00001`..`DRE00200`) |
| First_Name__c, Last_Name__c | VARCHAR(50) | NOT NULL | Agent name |
| Email__c | VARCHAR(200) | NOT NULL | Work email |
| Phone__c | VARCHAR(30) | NULL | Mobile (mixed formats) |
| Office_Id__c | VARCHAR(20) | FK → crm_office | Home office |
| Hire_Date__c | DATE | NOT NULL | Start date |
| Termination_Date__c | DATE | NULL | Termination (set if inactive) |
| Commission_Split_Pct__c | FLOAT | NOT NULL | Agent's split (JUNIOR 0.65-0.72, MID 0.72-0.80, SENIOR 0.80-0.88) |
| Tier__c | VARCHAR(20) | NOT NULL | JUNIOR, MID, SENIOR |
| IsActive__c | BOOLEAN | NOT NULL | Currently active flag |
| LastModifiedDate | DATETIME | NOT NULL | Salesforce-style audit ts |

**Rows:** 200

#### 13. `crm_agent_zip_coverage` (renamed in R1 from `crm_agent_region_coverage`)

Many-to-many — which zip codes each agent considers primary/secondary territory.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Junction Id |
| Agent_Id__c | VARCHAR(20) | FK → crm_agent | Agent |
| Zip_Id__c | INTEGER | FK → geo_zip_code | Covered zip |
| Is_Primary__c | BOOLEAN | NOT NULL | Primary territory flag |

**Rows:** ~500 (avg 2.5 zips per agent)

#### 14. `crm_contact`

Salesforce Contact records — buyers, sellers, leads. Includes buyer preference fields directly on Contact (Salesforce-standard approach).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Salesforce Id |
| FirstName, LastName | VARCHAR(50) | NOT NULL | Person name (~4% have whitespace/case issues) |
| Email | VARCHAR(200) | NULL (~10%) | Email (mixed domains) |
| Phone | VARCHAR(30) | NULL (~5%) | Phone (mixed formats) |
| Mailing_Street/City/State/Zip__c | various | NULL | Mailing address |
| Contact_Type__c | VARCHAR(20) | NOT NULL | Buyer, Seller, Both, Lead |
| Lead_Source__c | VARCHAR(50) | NULL | Web, Referral, Open House, Cold Call, Repeat Client |
| **Preferred_Min_Price__c** | FLOAT | NULL | Min budget (Buyer/Both only) |
| **Preferred_Max_Price__c** | FLOAT | NULL | Max budget |
| **Preferred_Bed_Count__c** | INTEGER | NULL | Preferred bedrooms |
| **Preferred_Zip__c** | VARCHAR(10) | NULL | Single preferred zip (~70%) or NULL (open to all) |
| **Preferred_Property_Type__c** | VARCHAR(20) | NULL | SFR, CONDO, TOWNHOUSE, MULTI_FAMILY, ANY |
| Owner_Agent_Id__c | VARCHAR(20) | FK → crm_agent (nullable ~5%) | Owning agent |
| CreatedDate | DATETIME | NOT NULL | Record creation |

**Rows:** 5,000. ~3% are near-duplicates (same email, varied name).

#### 15. `crm_opportunity`

Sales-pipeline records.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Salesforce Id |
| Name | VARCHAR(200) | NOT NULL | Opportunity name |
| Contact_Id__c | VARCHAR(20) | FK → crm_contact | Client contact |
| Owner_Agent_Id__c | VARCHAR(20) | FK → crm_agent | Owner |
| Opportunity_Type__c | VARCHAR(20) | NOT NULL | Buyer or Seller |
| StageName | VARCHAR(50) | NOT NULL | Lead, Qualified, Showing, Offer, Under Contract, **Closed Won, Closed Lost** |
| Amount | FLOAT | NULL | Estimated deal size |
| CloseDate | DATE | NULL | Close date (set when Won/Lost) |
| Listing_Id__c | INTEGER | FK → mls_listing (nullable) | Linked Crestline-owned listing |
| Lost_Reason__c | VARCHAR(100) | NULL | Set when Closed Lost |
| CreatedDate | DATETIME | NOT NULL | Creation timestamp |

**Rows:** 10,000. Stage distribution roughly: Lead 10%, Qualified 15%, Showing 15%, Offer 10%, Under Contract 10%, Closed Won 25%, Closed Lost 15%.

#### 16. `crm_transaction`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Salesforce Id |
| Opportunity_Id__c | VARCHAR(20) | FK → crm_opportunity | Source opp (Closed Won) |
| Sold_Id__c | INTEGER | FK → mls_sold_transaction (nullable) | Matching MLS sold (only Crestline-listed) |
| Side__c | VARCHAR(10) | NOT NULL | BUYER or SELLER |
| Sale_Price__c | FLOAT | NOT NULL | Final sale price |
| Gross_Commission__c | FLOAT | NOT NULL | SALE × rate |
| Commission_Rate_Pct__c | FLOAT | NOT NULL | 2.5%-3.0% per side |
| Contract_Date__c, Close_Date__c | DATE | NOT NULL | Contract / Close |
| Earnest_Money__c | FLOAT | NULL | Earnest deposit |
| CreatedDate | DATETIME | NOT NULL | Creation timestamp |

**Rows:** ~2,500

#### 17. `crm_commission_split`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Surrogate key |
| Transaction_Id__c | VARCHAR(20) | FK → crm_transaction | Parent txn |
| Agent_Id__c | VARCHAR(20) | FK → crm_agent | Receiving agent |
| Split_Pct__c | FLOAT | NOT NULL | Agent's split |
| Agent_Take__c | FLOAT | NOT NULL | Agent payout |
| Company_Take__c | FLOAT | NOT NULL | Company payout |
| Payout_Date__c | DATE | NULL | Payout date |

**Rows:** ~2,700 (1 per txn + ~10% co-list)

#### 18. `crm_agent_activity`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| Id | VARCHAR(20) | PK | Surrogate key |
| Agent_Id__c | VARCHAR(20) | FK → crm_agent | Performing agent |
| Contact_Id__c | VARCHAR(20) | FK → crm_contact (nullable ~10%) | Related contact |
| Opportunity_Id__c | VARCHAR(20) | FK → crm_opportunity (nullable ~40%) | Related opp |
| Activity_Type__c | VARCHAR(20) | NOT NULL | CALL, EMAIL, SHOWING, OPEN_HOUSE, MEETING, TEXT |
| Activity_Date__c | DATETIME | NOT NULL | Timestamp |
| Duration_Minutes__c | INTEGER | NULL | Duration |
| Notes__c | TEXT | NULL (~30%) | Notes |
| Outcome__c | VARCHAR(50) | NULL | Outcome label |

**Rows:** 50,000. Note: ~10% of non-null `Opportunity_Id__c` references point to Closed-Lost opps (per Decision 2 — soft-staleness signal).

---

### External Data Domain

#### 19. `ext_zillow_home_value_index`

Monthly ZHVI per zip.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Surrogate key |
| RegionName | VARCHAR(10) | NOT NULL | ZIP (Zillow's column name) |
| zip_id | INTEGER | FK → geo_zip_code | Resolved zip |
| Date | DATE | NOT NULL | First of month |
| ZHVI | FLOAT | NOT NULL | Home Value Index ($) |
| ZHVI_MoM_Pct | FLOAT | NULL (first month) | Month-over-month % |
| ZHVI_YoY_Pct | FLOAT | NULL (first year) | Year-over-year % |

**Rows:** 2,520 (60 zips × 42 months)

#### 20. `ext_zillow_market_temperature`

Monthly market temperature label (derived metric — not a public Zillow API).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Surrogate key |
| RegionName | VARCHAR(10) | NOT NULL | ZIP |
| zip_id | INTEGER | FK → geo_zip_code | Resolved zip |
| Date | DATE | NOT NULL | First of month |
| Market_Temperature | VARCHAR(20) | NOT NULL | Very Hot, Hot, Warm, Neutral, Cool, Cold |
| Sale_to_List_Ratio | FLOAT | NOT NULL | Monthly average SLR |
| Median_DOM | INTEGER | NOT NULL | Monthly median DOM |

**Rows:** 2,520

#### 21. `ext_freddie_mac_mortgage_rate`

Weekly PMMS rates with R1 trajectory matching real Freddie Mac history.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Surrogate key |
| Week_End_Date | DATE | NOT NULL, UNIQUE | Week-ending date |
| Rate_30Y_Fixed | FLOAT | NOT NULL | 30Y rate (%) — 2023-Jan 6.48 → 2023-Oct peak 7.79 → 2024+ ~6.5-6.95 |
| Rate_15Y_Fixed | FLOAT | NOT NULL | 15Y rate (%) |
| Points_30Y | FLOAT | NOT NULL | Average points |

**Rows:** 179

#### 22. `ext_census_demographics`

Annual county-level data.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Surrogate key |
| county_id | INTEGER | FK → geo_county | County |
| Year | INTEGER | NOT NULL | Calendar year |
| Population | INTEGER | NOT NULL | Population estimate |
| Median_Household_Income | INTEGER | NOT NULL | Median household income ($) |
| Employment_Rate | FLOAT | NOT NULL | Employment-to-population ratio |

**Rows:** 48 (12 counties × 4 years)

#### 23. `ext_walk_score`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, AUTO | Surrogate key |
| PROPERTY_ID | INTEGER | FK → mls_property | Subject property |
| Walk_Score, Transit_Score, Bike_Score | INTEGER | NOT NULL | 0-100 scores |
| Score_Date | DATE | NOT NULL | Fetch date |

**Rows:** 25,000

---

## Data Generation Rules

### Business Logic Constraints

1. **Temporal Ordering**: `LIST_DT ≤ EVENT_DT (all listing events) ≤ STATUS_DT`; `CONTRACT_DT ≤ CLOSE_DT`.
2. **Referential Integrity**: All hard FKs reference existing parents. Nullable FKs (`Owner_Agent_Id__c`, `Contact_Id__c` on activity, `Listing_Id__c` on opportunity, `Sold_Id__c` on transaction) reflect real-world Salesforce behavior.
3. **Sale-to-list Ratio by Temperature**:
   - HOT: N(1.04, σ=0.04), clamped [0.80, 1.30]
   - STABLE: N(1.00, σ=0.03)
   - COOL: N(0.96, σ=0.04)
4. **DOM Distribution**: LogNormal — median ~12 (HOT), ~33 (STABLE), ~67 (COOL) days.
5. **Pareto Productivity** (R3: tenure-correlated for transactions):
   - Activities: `paretovariate(alpha=0.8)`, randomly-assigned — top quintile ~86% of activities (strong long tail; reflects realistic outreach volume disparity)
   - Opportunities/Transactions: `paretovariate(alpha=2.5)`, **tenure-weighted** (`tenure_weighted_pareto`: longest tenure → highest weight with 15% rank-swap noise) — top quintile ~45% of GCI, with SENIOR agents reliably populating top 10 of Query 3
6. **Macro Trend** (matches project narrative):
   - 2024 volume down ~22% vs 2023 (rate-shock + lock-in effect)
   - 2025 partial recovery (+14% YoY)
   - 2026 H1 stable
   - Mortgage rate trajectory matches real Freddie Mac PMMS history
7. **Price Tiers**: Bay Area > SoCal > PNW median sale price.
8. **Commission Math**: `Gross_Commission = Sale_Price × Commission_Rate_Pct / 100`; `Agent_Take = Gross_Commission × Split_Pct`.
9. **MLS-CRM Coupling (NEW in R1)**:
   - ~30% of MLS listings have Crestline brokerage variant in `LISTING_OFFICE_NAME`
   - Crestline listings: `LISTING_AGENT_LICENSE` ∈ `crm_agent.License_Number__c` (`DRE00001`..`DRE00200`, Pareto-weighted toward senior agents)
   - Competitor listings: `LISTING_AGENT_LICENSE` ∈ disjoint range `DRE9{nnnnn}` — will NEVER collide with Crestline
   - `crm_opportunity.Listing_Id__c` and `crm_transaction.Sold_Id__c` only reference Crestline-owned listings/sales
10. **Showing Density**: HOT zips ~2.5 showings per listing, STABLE 1.5, COOL 0.6 (R2: matches design Decision 7).

### Deliberate Dirty Data

| Pattern | Rate | Location |
|---------|------|----------|
| ZIP+4 format | ~5% | `mls_property.ZIP`, `crm_contact.Mailing_Zip__c` |
| NULL `Email` | ~10% | `crm_contact.Email` |
| NULL `Phone` | ~5% | `crm_contact.Phone` |
| Mixed phone formats | ~50% non-null | `crm_contact.Phone`, `crm_agent.Phone__c` |
| NULL `SQFT` | ~8% | `mls_property.SQFT` |
| NULL `YEAR_BUILT` | ~10% | `mls_property.YEAR_BUILT` |
| Near-duplicate contacts | ~3% | `crm_contact` |
| Whitespace/case oddities | ~4-5% | `mls_property.STREET_NAME`, `crm_contact.FirstName` |
| Crestline brokerage spelling variants | ~5% (of Crestline listings) — 4 spelling variants: `Crestline Realty Inc`, `Crestline Realty LLC`, `CRESTLINE REALTY`, `Crestline  Realty` (double space) | `mls_listing.LISTING_OFFICE_NAME` |
| NULL `PUBLIC_REMARKS` | ~5% | `mls_listing.PUBLIC_REMARKS` |
| Activity → Lost opp (soft stale) | ~10% of non-null | `crm_agent_activity.Opportunity_Id__c` |

### Faker Strategies

| Field Pattern | Faker Method |
|---------------|--------------|
| Person names | `fake.first_name()`, `fake.last_name()` |
| Street names | `fake.street_name()` |
| Email | Composed `{first}.{last}{n}@{domain}` |
| Phone | `fake.phone_number()` + reformat |
| Dates | `fake.date_between(start, end)` |
| Sentences | `fake.sentence(nb_words=...)` |
| Mortgage rate | Piecewise-linear anchors + N(0, 0.04) noise |
| DOM | `random.lognormvariate(mu, sigma)` per temperature |
| Pareto (activities) | `random.paretovariate(alpha=0.8)` — heavy tail, random assignment |
| Pareto (opps/transactions) | `random.paretovariate(alpha=2.5)` — moderate, **tenure-weighted** (longest hire date gets highest Pareto rank, with 15% rank-swap noise) |

---

## File Manifest

| # | Filename | Table | Rows | Notes |
|---|----------|-------|------|-------|
| 01 | 01_geo_market.tsv | geo_market | 3 | |
| 02 | 02_geo_county.tsv | geo_county | 12 | |
| 03 | 03_geo_city.tsv | geo_city | 30 | |
| 04 | 04_geo_zip_code.tsv | geo_zip_code | 60 | R1: expanded from 15 |
| 05 | 05_crm_office.tsv | crm_office | 8 | |
| 06 | 06_crm_agent.tsv | crm_agent | 200 | Licenses DRE00001..DRE00200 |
| 07 | 07_crm_agent_zip_coverage.tsv | crm_agent_zip_coverage | ~500 | R1: renamed from `_region_coverage` |
| 08 | 08_crm_contact.tsv | crm_contact | 5,000 | R1: + Preferred_Property_Type__c |
| 09 | 09_mls_property.tsv | mls_property | 25,000 | R1: scaled up |
| 10 | 10_mls_listing.tsv | mls_listing | 40,000 | R1: + IS_CRESTLINE_LISTING |
| 11 | 11_mls_listing_event_history.tsv | mls_listing_event_history | 65,000 | R1: renamed from `_price_history` |
| 12 | 12_mls_sold_transaction.tsv | mls_sold_transaction | ~24,800 | |
| 13 | 13_mls_pending_sale.tsv | mls_pending_sale | ~250 | R2: filtered to last 60 days |
| 14 | 14_mls_listing_showing.tsv | mls_listing_showing | ~72,000 | R1 new; R2 density 2.5/1.5/0.6 |
| 15 | 15_crm_opportunity.tsv | crm_opportunity | 10,000 | Includes Lost stage |
| 16 | 16_crm_transaction.tsv | crm_transaction | ~2,500 | |
| 17 | 17_crm_commission_split.tsv | crm_commission_split | ~2,700 | |
| 18 | 18_crm_agent_activity.tsv | crm_agent_activity | 50,000 | |
| 19 | 19_ext_zillow_home_value_index.tsv | ext_zillow_home_value_index | 2,520 | R1: 42 months |
| 20 | 20_ext_zillow_market_temperature.tsv | ext_zillow_market_temperature | 2,520 | |
| 21 | 21_ext_freddie_mac_mortgage_rate.tsv | ext_freddie_mac_mortgage_rate | 179 | R1: real PMMS trajectory |
| 22 | 22_ext_census_demographics.tsv | ext_census_demographics | 48 | |
| 23 | 23_ext_walk_score.tsv | ext_walk_score | 25,000 | |
| | | **TOTAL** | **~328,000** | |
