# Search Advertising — Attribution Agent (Large)

## 1. Business Context

### 1.1 What this dataset represents

This dataset models a North America **Search Ads 360 (SA360)** portfolio:
the day-to-day operational and reporting data of a media agency (or
in-house marketing team) that runs paid-search campaigns across **Google
Ads (~75% of spend) and Microsoft Advertising (~25%)** for 80 US
advertisers in 10 IAB-style industries (Retail, Travel, Financial
Services, Healthcare, Auto, Insurance, B2B SaaS, Education, Real Estate,
Restaurants).

It is sized and shaped for Text-to-SQL and agent-style analytical
workloads — an analyst should be able to ask cross-engine spend, CPA,
ROAS, impression-share, search-term, and attribution questions in
natural language and get correct answers, on data that has realistic
distributional anchors rather than uniform noise.

The rest of this section is written for readers who are **not** paid-search
practitioners. If you already work in SA360, skim §1.6 (workflow ↔ table
map) and §1.7 (data lifecycle) and skip the rest.

### 1.2 Search advertising in 60 seconds

When you type a query into a search engine — say, *"cheap flights to
maui"* — the engine returns two kinds of results on the same page:

- **Organic results**: ranked by the engine's relevance algorithm. Free.
- **Sponsored results** (labeled "Ad" or "Sponsored"): chosen by a
  real-time auction. Advertisers pay for these.

Search advertising is the business of those sponsored slots. The
advertiser (say, a travel OTA) tells the engine in advance: *"if a user
searches for 'cheap flights to maui' or anything similar, I'm willing to
bid up to $4.50 to show them my ad."* When a matching query comes in,
the engine runs an instant auction among all advertisers competing for
that query, ranks them by **bid × Quality Score**, and shows the top few.

There are three sides in the market:

| Side | Who | What they want |
|---|---|---|
| The **user** | Someone running a search | A relevant answer to their query |
| The **advertiser** | A company selling something | Clicks / conversions at a price they can afford |
| The **engine** | Google, Microsoft, etc. | Auction revenue and a long-term reputation that the ads it shows are useful |

This dataset models the **advertiser side** (specifically, an agency that
operates campaigns on the advertisers' behalf).

### 1.3 Where the money flows

The advertiser is charged **per click**, not per impression — if the ad
is shown but the user doesn't click, the advertiser pays nothing. The
amount paid per click (CPC) is usually less than the advertiser's max
bid; it is the minimum needed to beat the next-ranked competitor.
Variants exist (Target CPA bidding pays per conversion; Target ROAS
optimizes for revenue, etc. — see `bid_strategy_type`), but the basic
unit of cost in this dataset is **click cost**.

Three economic actors split the money:

- **Engine revenue** — every click the user makes becomes a charge on
  the advertiser's account. This is how Google and Microsoft monetize
  search.
- **Advertiser margin** — the advertiser hopes the clicks turn into
  paying customers, where the customer's lifetime value exceeds CPC
  plus a margin.
- **Agency fee** — if the advertiser uses a media agency to run their
  campaigns (about 80% of advertisers in this dataset), the agency
  charges either a percentage of spend (8–20% — see
  `agency_client.fee_percentage`) or a flat retainer.

The advertiser monitors two efficiency metrics constantly:

- **CPA** (cost per acquisition): `total spend ÷ total conversions`.
  How much did one new customer cost?
- **ROAS** (return on ad spend): `conversion value ÷ spend`. For each
  $1 spent, how many $ came back as customer revenue?

A campaign with $50 CPA and 4.0 ROAS is healthy — every $50 of spend
returns $200 of customer value. A campaign with $200 CPA and 0.8 ROAS
is bleeding money and needs intervention.

### 1.4 What Search Ads 360 is

Most large advertisers don't run on just one engine. A US retailer might
have Google Ads for the bulk of search demand and Microsoft Advertising
to catch the Bing / Edge audience. Logging into each engine's UI
separately is painful at scale — you can't compare cross-engine spend,
you can't reuse bid strategies, and conversion tracking goes through two
separate pipes.

**Search Ads 360 (SA360)** is Google's enterprise platform that solves
this. The advertiser links each of their engine accounts to SA360, and
SA360 becomes the single pane of glass for managing campaigns,
delegating bidding, allocating budgets, and unifying conversion tracking
across engines. Agencies almost always work in SA360 because they
typically manage multiple advertisers across multiple engines.

This dataset models that SA360 layer — not a single engine's view, but
the aggregated portfolio across both Google Ads and Microsoft Advertising
for 80 advertisers.

### 1.5 The campaign hierarchy (the "tree")

Every advertiser's account in this dataset is organized as a five-level
tree, which is the canonical Google Ads / SA360 structure:

```
advertiser                       ← the company paying for ads
  └── engine_account             ← one per (advertiser, engine)
       └── campaign              ← a budget envelope + targeting + status
            └── ad_group         ← a theme inside the campaign
                 ├── keyword     ← what users search for
                 └── text_ad     ← what users see when they click
```

A real-world example to keep in mind while reading the table definitions:

- **advertiser**: "Acme Travel Co." (an OTA)
- **engine_account**: one for Google Ads, one for Microsoft Advertising
- **campaign**: "Acme — Cancun Hotels — Mobile" (US-only, $2,000/day
  budget, Target ROAS strategy)
- **ad_group**: "Cancun All-Inclusive Resorts" (a theme)
- **keyword**: `"all inclusive cancun"` (Exact Match, max CPC $4.50)
- **text_ad**: "Save on Cancun All-Inclusive Resorts | Free Cancellation"

When a user searches for "all inclusive cancun", the engine matches it
against Acme's keyword, runs an auction, and (if Acme wins) serves Acme's
text ad. If the user clicks, Acme is charged the auction-cleared CPC.

### 1.6 Business workflows this dataset supports

Eight day-to-day business workflows produce or consume the tables in
this dataset:

| # | Workflow | Who runs it | Tables touched |
|---|---|---|---|
| 1 | **Campaign setup & maintenance** — build the tree, set targeting, pause/enable | Campaign Manager | `campaign`, `ad_group`, `keyword`, `text_ad`, `match_type` |
| 2 | **Bid strategy configuration** — pick Target CPA / Target ROAS / Manual CPC and the targets | Senior Analyst | `bid_strategy`, `bid_strategy_type`, `campaign.bid_strategy_id` |
| 3 | **Budget planning & pacing** — set daily/monthly budgets, raise/lower as the month progresses | Account Manager | `campaign_budget` |
| 4 | **Daily performance reporting** — yesterday's spend, clicks, conversions; cross-device CPA; engine comparison | Analyst / Executive | `daily_stats`, `device`, `engine_account` |
| 5 | **Impression-share diagnostics** — am I losing impressions because I'm under-bidding (`lost_is_rank`) or under-budgeting (`lost_is_budget`)? | Manager | `daily_stats.lost_is_*`, `campaign_budget` |
| 6 | **Search-term mining** — what did users actually type, which queries convert, which should I exclude | Operations | `search_term_report`, `keyword`, `match_type` |
| 7 | **Conversion tracking** — Floodlight tags fire on the advertiser's website when a user purchases / signs up / etc. | Marketing Ops | `floodlight_tag`, `conversion` |
| 8 | **Multi-touch attribution** — for each conversion, which channels and campaigns touched the user along the way; how would credit shift under different attribution models | Senior Analyst / Executive | `attribution_path`, `channel`, `conversion` |

The 20 SQL queries in `search_advertising_attribution_agent_large_sql_queries.md`
cover all eight workflows.

### 1.7 How the data is generated (lifecycle)

The 21 tables fall into four lifecycle classes, which dictates both row
counts and how often each table is rewritten in real systems:

| Class | What it is | Real-world cadence | This dataset |
|---|---|---|---|
| **Reference / dimension** | Universal taxonomies that don't belong to any single advertiser | Updated by Google maybe once a year | `industry`, `region`, `bid_strategy_type`, `match_type`, `device`, `channel` (~37 rows total) |
| **Organizational** | The advertiser-agency-engine commercial structure | Changes on contract events (months / years) | `agency`, `advertiser`, `agency_client`, `engine_account` (~320 rows) |
| **Account structure** | The campaign tree — what's being advertised, with what bids and budgets | Edited weekly: campaigns added, paused, budgets shifted | `bid_strategy`, `campaign`, `campaign_budget`, `ad_group`, `keyword`, `text_ad`, `floodlight_tag` (~60,000 rows — keyword is the bulk) |
| **Facts / events** | What actually happened, day by day | Written daily by the engine; events arrive continuously | `daily_stats`, `conversion`, `attribution_path`, `search_term_report` (~480,000 rows) |

This is why a single advertiser produces only ~10 campaign rows but
~2,000+ `daily_stats` rows per day in production: account-structure data
is slow, fact data is high-volume. The same ratio holds in this dataset.

For each table the generator (`*_data_generator.py`) implements a
specific production rule — for example, `daily_stats` rows are emitted
per (campaign × day × device) only inside the campaign's active window,
and the `cost / daily_budget` ratio drives `lost_is_budget` upward when
the campaign is hitting its cap. See §5 ("Data Generation Rules") for
the full list.

## 2. Complexity Level: Large

- **Tables:** 21 (6 dimensions, 3 organizational, 8 account-structural,
  1 conversion-tracking, 3 fact)
- **Total Records:** ~570k rows
- **Reference window:** last 90 days for `daily_stats`, last 30 days for
  `search_term_report`
- **Single currency** (USD), **single timezone** (America/Los_Angeles)

> **Note on the complexity label.** The skill specification defines three
> complexity tiers — `low` / `medium` / `high` (4–6 / 8–12 / 15–20 tables
> respectively). This dataset uses `large` as a deliberate extension above
> `high`: 21 tables and ~570k rows are required to model the SA360
> attribution + bid + budget surface end-to-end. Functionally it should be
> read as "extended high."

| Table | Rows | Purpose |
|---|---:|---|
| industry | 10 | IAB-style industry taxonomy |
| region | 7 | US Census-style region codes |
| bid_strategy_type | 8 | Google Ads bid strategy taxonomy |
| match_type | 3 | Exact / Phrase / Broad |
| device | 3 | Mobile / Desktop / Tablet |
| channel | 6 | Attribution channel taxonomy |
| agency | 15 | Media agency entities |
| advertiser | 80 | Advertiser brands |
| agency_client | 64 | ~80% of advertisers are agency-managed |
| engine_account | ~120 | Per-engine accounts per advertiser (Google primary, Microsoft secondary) |
| bid_strategy | ~270 | Bid strategy instances |
| campaign | ~800 | Campaigns |
| campaign_budget | ~1,500 | Budget changes over time |
| ad_group | ~4,200 | Ad groups |
| keyword | ~42,000 | Keywords |
| text_ad | ~12,500 | Text ads |
| floodlight_tag | ~285 | Conversion tracking tags |
| daily_stats | ~165,000 | Daily campaign performance |
| conversion | 5,000 | Conversion events |
| attribution_path | ~15,400 | Per-touchpoint attribution credits (~3.1 touchpoints/conversion on average; the geometric path-length distribution gives an expected value of 3.08) |
| search_term_report | ~318,000 | Search-term performance, stratified per-keyword |

---

## 3. Entity Relationship Diagram

```mermaid
erDiagram
    %% Organization
    region ||--o{ agency : "located in"
    industry ||--o{ advertiser : "classifies"
    agency ||--o{ agency_client : "manages"
    advertiser ||--o{ agency_client : "managed by"

    %% Account structure
    advertiser ||--o{ engine_account : "owns"
    advertiser ||--o{ bid_strategy : "defines"
    advertiser ||--o{ floodlight_tag : "configures"
    bid_strategy_type ||--o{ bid_strategy : "typed as"

    engine_account ||--o{ campaign : "hosts"
    bid_strategy  |o--o{ campaign : "(optional) drives"
    advertiser    ||--o{ campaign : "runs"

    campaign ||--o{ campaign_budget : "budgeted by"
    campaign ||--o{ ad_group : "contains"
    ad_group ||--o{ keyword : "targets"
    ad_group ||--o{ text_ad : "serves"
    match_type ||--o{ keyword : "matches as"

    %% Facts
    campaign ||--o{ daily_stats : "performs"
    device   ||--o{ daily_stats : "broken down by"

    floodlight_tag ||--o{ conversion : "fires"
    advertiser     ||--o{ conversion : "credited to"

    conversion ||--o{ attribution_path : "explained by"
    channel    ||--o{ attribution_path : "via channel"
    campaign   ||--o{ attribution_path : "touched via"
    ad_group   ||--o{ attribution_path : "touched via"
    keyword    ||--o{ attribution_path : "touched via"

    campaign ||--o{ search_term_report : "surfaces"
    ad_group ||--o{ search_term_report : "via"
    keyword  ||--o{ search_term_report : "matches"
```

The diagram is intentionally collapsed to relationships; full column lists
are documented per-table below.

---

## 4. Table Definitions

### Dimension tables

#### 1. industry
IAB-style industry taxonomy used to classify advertisers.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| code | VARCHAR(30) | UNIQUE, NOT NULL | Short code (e.g. `RETAIL`) |
| name | VARCHAR(50) | NOT NULL | Display name |
| description | TEXT | nullable | One-line scope |

Sample: `(1, 'RETAIL', 'Retail & E-commerce', 'Online and brick-and-mortar consumer goods')`

#### 2. region
US Census-style region codes used to locate agencies.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| code | VARCHAR(20) | UNIQUE, NOT NULL | NE / MW / SO / SE / WE / PAC / MT |
| name | VARCHAR(50) | NOT NULL | Northeast, Midwest, …  |

#### 3. bid_strategy_type
The eight Google Ads bid strategy archetypes. `is_automated=1` identifies
Smart Bidding strategies.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| code | VARCHAR(30) | UNIQUE, NOT NULL | `MANUAL_CPC`, `TARGET_CPA`, `MAX_CONV`, … |
| name | VARCHAR(100) | NOT NULL | Display name |
| description | TEXT | nullable | One-line semantics |
| is_automated | BOOLEAN | NOT NULL | Stored as `0`/`1` in SQLite |

#### 4. match_type
Exact / Phrase / Broad match types for keywords.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| code | VARCHAR(20) | UNIQUE | `EXACT` / `PHRASE` / `BROAD` |
| name | VARCHAR(50) | NOT NULL | Display name |

#### 5. device
Mobile / Desktop / Tablet — primary axis of `daily_stats` device breakdown.

#### 6. channel
Attribution channel taxonomy: Paid Search, Display, Paid Social, Email,
Direct, Organic Search. Used only by `attribution_path`.

### Organization

#### 7. agency
Media agencies that broker advertiser relationships.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| agency_code | VARCHAR(20) | UNIQUE | `AGY_001`, … |
| agency_name | VARCHAR(100) | NOT NULL | en_US Faker company + " Media" |
| region_id | INTEGER | FK → region.id | |
| tier_level | VARCHAR(20) | NOT NULL | Platinum / Gold / Silver / Standard |
| account_manager | VARCHAR(50) | NOT NULL | Person name |
| contact_email | VARCHAR(100) | NOT NULL | |
| contact_phone | VARCHAR(30) | NOT NULL | |
| created_at | DATETIME | NOT NULL | |

#### 8. advertiser
Advertiser brands. Industry mix follows the IAB-style taxonomy in `industry`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| advertiser_code | VARCHAR(20) | UNIQUE | `ADV_001`, … |
| company_name | VARCHAR(100) | NOT NULL | en_US Faker company name |
| industry_id | INTEGER | FK → industry.id | |
| sub_industry | VARCHAR(50) | nullable | Not populated in this dataset |
| company_size | VARCHAR(20) | NOT NULL | SMB / Mid-Market / Enterprise |
| monthly_spend_tier | VARCHAR(20) | NOT NULL | `<10K`, `10K-50K`, `50K-200K`, `>200K` |
| primary_goal | VARCHAR(50) | NOT NULL | Brand Awareness / Lead Generation / Sales Conversion / App Installs |
| website_url | VARCHAR(200) | NOT NULL | |
| created_at | DATETIME | NOT NULL | |
| account_status | VARCHAR(20) | NOT NULL | Active / Paused / Suspended (~85/12/3) |

#### 9. agency_client
M:N-capable bridge between agency and advertiser. About 80% of advertisers
are agency-managed; the other 20% are direct.

> **Currently used as 1:N.** The schema permits an advertiser to be linked
> to multiple agencies (concurrent sub-channel agreements, historical
> contracts as the advertiser has moved between agencies, etc.), but the
> current generator emits **at most one row per advertiser** (each managed
> advertiser is picked once from `random.sample`). The 64 rows therefore
> behave as a 1:N "current agency of record" lookup. The M:N schema is
> retained so that downstream extensions (multi-agency portfolio history,
> sub-agency rollups) do not require a migration. `UNIQUE(agency_id,
> advertiser_id)` is enforced at the database level.

> **Invariant.** `(agency_id, advertiser_id)` is unique within this table.
> An advertiser is never double-managed by the same agency. (Without this,
> queries that join `agency_client` to fact tables fan out across duplicate
> bridge rows.)
>
> **`is_active` distribution.** ~60% of rows have `contract_end IS NULL`
> (open-ended contracts, `is_active=1`), ~20% have a past `contract_end`
> (`is_active=0`), ~20% have a future `contract_end` (`is_active=1`).
> Net effect: ~80% active / ~20% expired. The 0/1 split lets the
> `is_active = 1` filter actually filter something.
>
> **Tier ↔ company-size correlation.** When picking which agency manages
> an advertiser, the agency's `tier_level` is biased by the advertiser's
> `company_size`: Platinum agencies skew toward Enterprise / Mid-Market;
> Standard agencies handle only SMB.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| agency_id | INTEGER | FK → agency.id | part of `UNIQUE(agency_id, advertiser_id)` |
| advertiser_id | INTEGER | FK → advertiser.id | part of `UNIQUE(agency_id, advertiser_id)` |
| contract_start | DATE | NOT NULL | |
| contract_end | DATE | nullable | NULL = open-ended |
| fee_percentage | FLOAT | NOT NULL | 8-20% |
| is_active | BOOLEAN | NOT NULL | Stored as `0`/`1` |

### Account structure

#### 10. engine_account
Per-engine accounts under an advertiser. Every advertiser has a Google Ads
account (the dominant engine in the NA market); ~50% additionally have a
Microsoft Advertising account. Combined with per-campaign engine choice,
this produces a portfolio with ~75% of campaigns / spend on Google Ads and
~25% on Microsoft Advertising. Yahoo Japan, included earlier as the third
engine, has been removed: it is a Japan-market SA360 partner that does not
serve US advertisers.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| account_code | VARCHAR(20) | UNIQUE | `ENG_0001`, … |
| advertiser_id | INTEGER | FK → advertiser.id | |
| engine_type | VARCHAR(30) | NOT NULL | Google Ads / Microsoft Advertising |
| account_name | VARCHAR(100) | NOT NULL | |
| currency | VARCHAR(10) | NOT NULL | Always `USD` in this dataset |
| timezone | VARCHAR(50) | NOT NULL | Always `America/Los_Angeles` |
| status | VARCHAR(20) | NOT NULL | Active / Paused (~90/10) |
| created_at | DATETIME | NOT NULL | |

#### 11. bid_strategy
Per-advertiser bid strategy configurations. 2–5 per advertiser.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| strategy_code | VARCHAR(20) | UNIQUE | `BID_0001`, … |
| advertiser_id | INTEGER | FK → advertiser.id | |
| strategy_name | VARCHAR(100) | NOT NULL | |
| strategy_type_id | INTEGER | FK → bid_strategy_type.id | |
| target_cpa | FLOAT | nullable | Set only for Target CPA |
| target_roas | FLOAT | nullable | Set only for Target ROAS |
| max_cpc_limit | FLOAT | nullable | Set only for Manual / Enhanced CPC |
| target_impr_share | FLOAT | nullable | Set only for Target Impression Share |
| impr_share_location | VARCHAR(30) | nullable | Anywhere / Top of page / Absolute top |
| status | VARCHAR(20) | NOT NULL | Active / Paused |
| created_at | DATETIME | NOT NULL | |
| last_modified | DATETIME | NOT NULL | |

#### 12. campaign
The campaign entity. 5–15 per advertiser. Naming convention follows the
Google Ads idiom `{Brand}_{Product}_{MatchType}_{Geo}_{Device}_C{id}`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| campaign_code | VARCHAR(20) | UNIQUE | `CMP_00001`, … |
| advertiser_id | INTEGER | FK → advertiser.id | |
| engine_account_id | INTEGER | FK → engine_account.id | |
| campaign_name | VARCHAR(200) | NOT NULL | |
| campaign_type | VARCHAR(30) | NOT NULL | Search / Shopping / Display / Video / Performance Max |
| campaign_subtype | VARCHAR(30) | nullable | Standard / Smart / Dynamic for Search; NULL otherwise |
| bid_strategy_id | INTEGER | FK, nullable | |
| status | VARCHAR(20) | NOT NULL | Enabled / Paused / Removed (~70/25/5) |
| start_date | DATE | NOT NULL | Up to 18 months ago |
| end_date | DATE | nullable | 30% of campaigns have an end_date |
| targeting_location | VARCHAR(100) | NOT NULL | One US state, metro, or "United States" (single-value VARCHAR — not a pipe-list like `targeting_language`). Real SA360 supports targeting multiple geos per campaign; this is a known demo simplification. |
| targeting_language | VARCHAR(50) | NOT NULL | English / Spanish / English; Spanish |
| targeting_device | VARCHAR(50) | NOT NULL | All / Mobile only / Desktop + Tablet / Mobile + Tablet |
| created_at | DATETIME | NOT NULL | |

> **Note:** `targeting_location` / `targeting_language` / `targeting_device`
> are scalar VARCHARs holding a single value or short pipe-list. Real SA360
> supports multi-value targeting; this is a known demo simplification.

#### 13. campaign_budget
Budget rows are versioned by `effective_date`. To resolve the budget in
effect on date D, callers use
`MAX(effective_date) WHERE effective_date <= D`. There is no `is_current`
flag and no `end_date`; the next row's `effective_date` implicitly closes
the prior version.

> **Invariant.** `(campaign_id, effective_date)` is unique — enforced at
> the database level via `UNIQUE` constraint. The generator spaces
> successive `effective_date` values for the same campaign by at least 20
> days (cumulative offsets), so the strict-monotonic property holds within
> each campaign. `daily_budget` is drawn from a range that scales with the
> parent advertiser's `monthly_spend_tier` (SMB advertisers get $50–$500
> budgets, Enterprise tier gets $3,000–$30,000).

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| campaign_id | INTEGER | FK → campaign.id | |
| daily_budget | FLOAT | NOT NULL | USD |
| monthly_budget | FLOAT | NOT NULL | **Derived: always equals `daily_budget × 30`.** Stored on the row for query convenience; querying either column should give the same answer modulo rounding. |
| budget_delivery | VARCHAR(30) | NOT NULL | Standard / Accelerated |
| effective_date | DATE | NOT NULL | Date the budget became active |
| created_at | DATETIME | NOT NULL | |

#### 14. ad_group
3–8 per campaign. Names are seeded from the campaign's industry's keyword
lexicon (e.g. `"medicare supplement plans - AdGroup"`).

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| ad_group_code | VARCHAR(20) | UNIQUE | `AGP_00001`, … |
| campaign_id | INTEGER | FK → campaign.id | |
| ad_group_name | VARCHAR(200) | NOT NULL | |
| default_cpc | FLOAT | NOT NULL | |
| status | VARCHAR(20) | NOT NULL | Enabled / Paused / Removed |
| created_at | DATETIME | NOT NULL | |

#### 15. keyword
5–15 per ad group, drawn from a per-industry English keyword lexicon.
Quality score is biased toward 6–8 (bell-shaped), not uniform.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| keyword_code | VARCHAR(20) | UNIQUE | `KW_000001`, … |
| ad_group_id | INTEGER | FK → ad_group.id | |
| keyword_text | VARCHAR(300) | NOT NULL | English keyword |
| match_type_id | INTEGER | FK → match_type.id | |
| status | VARCHAR(20) | NOT NULL | Enabled / Paused / Removed |
| max_cpc | FLOAT | NOT NULL | Advertiser-set CPC ceiling |
| quality_score | INTEGER | NOT NULL | 3–10, bell-shaped around 6–7 |
| expected_ctr | VARCHAR(20) | NOT NULL | Below Average / Average / Above Average |
| ad_relevance | VARCHAR(20) | NOT NULL | Same scale |
| landing_page_exp | VARCHAR(20) | NOT NULL | Same scale |
| first_page_cpc | FLOAT | NOT NULL | Demo simplification: 0.6 × max_cpc |
| top_of_page_cpc | FLOAT | NOT NULL | Demo simplification: 1.2 × max_cpc |
| created_at | DATETIME | NOT NULL | |

#### 16. text_ad
2–4 per ad group. `quality_score` is retained at ad level for query
flexibility, but real Google Ads exposes QS only at the keyword level. Two
of the headlines and one description are nullable to mimic the optional
asset slots of an RSA.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| ad_code | VARCHAR(20) | UNIQUE | `AD_000001`, … |
| ad_group_id | INTEGER | FK → ad_group.id | |
| headline_1 | VARCHAR(100) | NOT NULL | |
| headline_2 | VARCHAR(100) | NOT NULL | |
| headline_3 | VARCHAR(100) | nullable | |
| description_1 | VARCHAR(200) | NOT NULL | |
| description_2 | VARCHAR(200) | nullable | |
| final_url | VARCHAR(500) | NOT NULL | |
| display_url | VARCHAR(200) | NOT NULL | |
| status | VARCHAR(20) | NOT NULL | Enabled / Paused / Removed |
| quality_score | INTEGER | NOT NULL | 4–10 |
| created_at | DATETIME | NOT NULL | |

### Conversion tracking & facts

#### 17. floodlight_tag
SA360 Floodlight tags — per-advertiser conversion-tracking definitions.
2–5 per advertiser. `attribution_model` records the "production" model in
use; the `attribution_path` table separately stores credits for all six
models so analytical what-if comparison is possible (see §5.3 below).

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| tag_code | VARCHAR(30) | UNIQUE | `FL_0001`, … |
| advertiser_id | INTEGER | FK → advertiser.id | |
| tag_name | VARCHAR(100) | NOT NULL | |
| conversion_type | VARCHAR(50) | NOT NULL | Purchase / Lead / Signup / PageView / AddToCart / AppInstall |
| counting_method | VARCHAR(30) | NOT NULL | Standard / Unique |
| attribution_model | VARCHAR(30) | NOT NULL | One of the six attribution models |
| lookback_window | INTEGER | NOT NULL | One of {7, 14, 30, 60, 90}; bounds `attribution_path.hours_before_conv` |
| status | VARCHAR(20) | NOT NULL | |
| created_at | DATETIME | NOT NULL | |

#### 18. daily_stats
Per-campaign / per-day / per-device performance. **Grain:
`(campaign_id, report_date, device_id)`.** This is the single largest fact
table.

> The retired predecessor used a polymorphic `(entity_type, entity_id)`
> pattern that admitted multiple grain levels but blocked FK integrity and
> required every query to filter `entity_type='Campaign'`. The polymorphic
> columns are now gone; everything is campaign-grained.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| campaign_id | INTEGER | FK → campaign.id | NOT NULL |
| report_date | DATE | NOT NULL | |
| device_id | INTEGER | FK → device.id | NOT NULL |
| impressions | INTEGER | NOT NULL | |
| clicks | INTEGER | NOT NULL | |
| cost | FLOAT | NOT NULL | USD |
| conversions | FLOAT | NOT NULL | |
| conversion_value | FLOAT | NOT NULL | USD |
| ctr | FLOAT | NOT NULL | clicks/impressions, rounded to 4 dp |
| avg_cpc | FLOAT | NOT NULL | USD |
| cpa | FLOAT | nullable | NULL when conversions = 0 |
| roas | FLOAT | nullable | NULL when cost = 0 |
| impression_share | FLOAT | NOT NULL | 25–95 |
| search_impr_share | FLOAT | **nullable** | = `impression_share` for Search campaigns; **NULL** for Display / Video / Performance Max / Shopping |
| lost_is_budget | FLOAT | NOT NULL | Elevated when daily cost > 80% of in-effect budget |
| lost_is_rank | FLOAT | NOT NULL | `100 - impression_share - lost_is_budget`, ≥ 0 by construction |
| search_abs_top_is | FLOAT | **nullable** | ≤ `search_top_is`; **NULL** for non-Search campaigns |
| search_top_is | FLOAT | **nullable** | ≤ `impression_share`; **NULL** for non-Search campaigns |

> **`search_*_is` semantics.** Real SA360 only reports impression-share
> position metrics for Search inventory; Display / Video / Performance Max /
> Shopping rows have no equivalent metric. This dataset honours that:
> `search_impr_share`, `search_top_is`, and `search_abs_top_is` are NULL on
> every non-Search campaign. Queries that reference these columns (Query 16
> in particular) must either filter `campaign_type = 'Search'` or use
> `WHERE search_top_is IS NOT NULL`.

> **`daily_stats.conversions` vs the `conversion` table.** These two
> "conversions" measure different things and **should not be added
> together or compared row-for-row.** `daily_stats.conversions` is the
> engine-reported daily aggregate (the value the engine surfaces in its
> reports), and the total aggregated across the 165k rows is on the order
> of several million. The `conversion` table is the Floodlight event log
> (5,000 individual events). For teaching purposes the two scales are
> intentionally different — Text-to-SQL prompts that ask
> "how many conversions" should pick **one** definition and stick to it.

Coverage: rows are generated only inside the intersection of `[today-90d,
today]` and the campaign's effective window
`[start_date, end_date or today]`. Total ≈ 165k rows.

#### 19. conversion
Conversion events. 5000 rows across 90 days.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| conversion_code | VARCHAR(30) | UNIQUE | `CONV_000001`, … |
| advertiser_id | INTEGER | FK → advertiser.id | |
| floodlight_tag_id | INTEGER | FK → floodlight_tag.id | |
| conversion_time | DATETIME | NOT NULL | |
| conversion_value | FLOAT | NOT NULL | USD |
| currency | VARCHAR(10) | NOT NULL | Always `USD` |
| quantity | INTEGER | NOT NULL | 1–5 |

#### 20. attribution_path
Per-touchpoint conversion credit assignment. **Grain: one row per
`(conversion_id, touchpoint_order)`.** 2–6 touchpoints per conversion.

Hard invariants (verified at generation time):

- `(campaign_id, ad_group_id, keyword_id)` references — when not NULL —
  belong to the same advertiser as the parent conversion. There are no
  cross-advertiser touchpoints.
- `(ad_group_id ∈ campaign.children, keyword_id ∈ ad_group.children)` — the
  hierarchy is internally consistent on each row.
- `touchpoint_order = 1` is the earliest touch in time; `touchpoint_order =
  N` is immediately pre-conversion. `hours_before_conv` is monotonically
  non-increasing in `touchpoint_order`.
- `hours_before_conv ≤ floodlight_tag.lookback_window * 24`.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| conversion_id | INTEGER | FK → conversion.id | NOT NULL |
| advertiser_id | INTEGER | FK → advertiser.id | NOT NULL. **Denormalized** — also resolvable via `conversion.advertiser_id`. Stored on the touchpoint row so per-advertiser channel queries do not need to join through `conversion`. Generator guarantees the two values match. |
| touchpoint_order | INTEGER | NOT NULL | 1-indexed; 1 = first touch |
| channel_id | INTEGER | FK → channel.id | NOT NULL |
| campaign_id | INTEGER | FK → campaign.id, nullable | |
| ad_group_id | INTEGER | FK → ad_group.id, nullable | NULL if campaign_id is NULL |
| keyword_id | INTEGER | FK → keyword.id, nullable | NULL if ad_group_id is NULL |
| interaction_type | VARCHAR(20) | NOT NULL | Impression (80%) / Click (15%) / View (5%) |
| interaction_time | DATETIME | NOT NULL | |
| days_before_conv | INTEGER | NOT NULL | `hours_before_conv // 24` |
| hours_before_conv | INTEGER | NOT NULL | See invariants above |
| last_click_credit | FLOAT | NOT NULL | 1.0 only on the last touchpoint |
| first_click_credit | FLOAT | NOT NULL | 1.0 only on the first touchpoint |
| linear_credit | FLOAT | NOT NULL | `1/N` per touchpoint |
| time_decay_credit | FLOAT | NOT NULL | Geometric: `2^i / Σ 2^j` |
| position_credit | FLOAT | NOT NULL | 40% first, 40% last, 20% spread across middles. **N=2 special case: (0.5, 0.5)** (see §5.1.B #9). Because the path-length distribution is skewed toward N=2 (~40% of conversions), the 0.5 value is a visible spike in the `position_credit` histogram — by design, not a bug. |
| data_driven_credit | FLOAT | NOT NULL | Normalized random — see §5.3 caveat |

#### 21. search_term_report
What users actually typed that surfaced an impression. Stratified per
keyword (≈5 random days × ≈1–2 search terms each). `keyword_id` is
**nullable**: ~15% of rows are broad-match overflow (the search engine
served a query that did not directly match a stored keyword); the
`campaign_id` and `ad_group_id` still resolve to the ad group that
surfaced the impression.

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PK | |
| report_date | DATE | NOT NULL | |
| campaign_id | INTEGER | FK → campaign.id | NOT NULL |
| ad_group_id | INTEGER | FK → ad_group.id | NOT NULL |
| keyword_id | INTEGER | FK → keyword.id, nullable | ~15% NULL (broad-match overflow) |
| search_term | VARCHAR(500) | NOT NULL | Raw user query |
| match_type_used | VARCHAR(20) | NOT NULL | Exact / Phrase / Broad |
| impressions | INTEGER | NOT NULL | |
| clicks | INTEGER | NOT NULL | |
| cost | FLOAT | NOT NULL | |
| conversions | FLOAT | NOT NULL | |
| conversion_value | FLOAT | NOT NULL | |
| added_excluded | VARCHAR(20) | nullable | NULL / Added / Excluded |

---

## 5. Data Generation Rules

### 5.1 Business logic constraints

#### 5.1.A Cross-table advertiser-scope invariants

Every fact and account-structure row carries one or more references that
must remain inside the same advertiser. These invariants are enforced by
construction in the generator and verified at the end of every run:

| Table | Reference | Constraint |
|---|---|---|
| `engine_account` | `advertiser_id` | (source of truth) |
| `bid_strategy` | `advertiser_id` | (source of truth) |
| `floodlight_tag` | `advertiser_id` | (source of truth) |
| `campaign` | `engine_account_id` | `engine_account.advertiser_id == campaign.advertiser_id` |
| `campaign` | `bid_strategy_id` (when not NULL) | `bid_strategy.advertiser_id == campaign.advertiser_id` |
| `conversion` | `floodlight_tag_id` | `floodlight_tag.advertiser_id == conversion.advertiser_id` |
| `attribution_path` | `campaign_id` / `ad_group_id` / `keyword_id` | all in the conversion's advertiser subtree |

#### 5.1.B Distributional constraints

1. **Advertiser hierarchy is hard.** `attribution_path` touchpoint
   references to `campaign_id`, `ad_group_id`, `keyword_id` only point at
   entities owned by the conversion's advertiser. Hierarchy within a
   touchpoint row (campaign → ad_group → keyword) is also consistent.
2. **Touchpoint time order ⇒ touchpoint_order.** Sample N
   `hours_before_conv` values, sort descending, assign 1..N. So
   `touchpoint_order=1` is always the chronologically earliest touch.
3. **Lookback window bounds.** `hours_before_conv ≤ lookback_window × 24`.
4. **Impression-share decomposition is non-negative.** Sample
   `impression_share` first; sample `lost_is_budget` from
   `[0, 100 - impression_share]`; derive `lost_is_rank` as the remainder.
5. **Monotonic IS positions.** Sample `search_top_is ≤ impression_share`,
   then `search_abs_top_is ≤ search_top_is`. (Search campaigns only.)
6. **`search_*_is` NULL for non-Search campaigns.** Display / Video /
   Performance Max / Shopping rows of `daily_stats` have NULL
   `search_impr_share`, `search_top_is`, `search_abs_top_is`.
7. **Budget pressure correlates with `lost_is_budget`.** When a campaign's
   daily cost exceeds ~80% of the in-effect `daily_budget`,
   `lost_is_budget` is biased upward.
8. **daily_stats respects campaign lifecycle.** Rows are emitted only for
   `report_date ∈ [max(campaign.start_date, today-90), min(campaign.end_date
   or today, today)]`.
9. **Attribution credits sum to 1.0 per conversion per model**, modulo
   `round(..., 4)` rounding noise (≤ 0.0005 per conversion). Includes
   the N=2 path case where Position-Based credit is (0.5, 0.5) — the
   classic (0.4, 0.4) split would leave the column summing to 0.8.
10. **Path-length distribution.** Number of touchpoints per conversion is
    sampled from a truncated geometric: weights `[40, 30, 15, 10, 5]` for
    N ∈ {2, 3, 4, 5, 6} — heavy on short paths, as in real attribution data.
11. **Channel mix by touchpoint position.** First-touch channels skew
    Display / Paid Social (upper-funnel); last-touch channels skew
    Paid Search / Direct (lower-funnel). Middle touches use a flatter
    distribution.
12. **QS subcomponent correlation.** `expected_ctr`, `ad_relevance`,
    `landing_page_exp` are weighted by the keyword's overall
    `quality_score`: a QS-9 keyword draws "Above Average" with ~70%
    probability; a QS-4 keyword draws "Below Average" with ~55%.
13. **Broad-match overflow.** Roughly 15% of `search_term_report` rows have
    NULL `keyword_id` — the engine matched a user query without a direct
    keyword tie.
14. **CTR realism.** Drawn from a mixture biased toward 1–6% (paid-search
    industry norm), with rare branded-style up to ~12%. No uniform-up-to-15%
    tail.
15. **Device differentiation.** Per-row `impressions` are scaled by device:
    Mobile × 1.5, Desktop × 0.7, Tablet × 0.25. Conversion rate is scaled
    inversely: Desktop × 1.5, Mobile × 0.75, Tablet × 0.95. End result:
    Mobile carries ~60% of impressions but Desktop posts the lowest CPA.
16. **Engine differentiation.** Microsoft Advertising rows clear at ~80% of
    Google Ads CPC (less competition) and convert ~12% lower
    (`ENGINE_CPC_SCALE`, `ENGINE_CONV_RATE_SCALE`). Net portfolio CPA
    differs between engines by single-digit percent.
17. **Industry conversion value.** `avg_conv_value` per row is drawn from
    a per-industry range (`INDUSTRY_CONV_VALUE_RANGE`): Real Estate /
    Financial Services / Insurance / Auto land high ($500–$2000);
    Restaurants / Retail land low ($15–$350). ROAS differences across
    industries reflect real ticket-size patterns.
18. **Industry Quality-Score bias.** Competitive verticals (Insurance,
    Financial Services, Real Estate) push QS distribution toward 5–6;
    low-competition verticals (B2B SaaS, Education, Restaurants) push QS
    toward 8–9.
19. **`agency_client.is_active` distribution.** ~80% active / ~20% expired,
    not 100% active. The `is_active = 1` filter is meaningful. (The 20%
    "expired" share comes from the `past` branch of the contract_end
    sampler — `[60% open, 20% past, 20% future]`.)

#### 5.1.C Known simplifications

- `created_at` timestamps across the parent → child chain are sampled
  from overlapping windows. A child's `created_at` may occasionally
  precede its parent's. Strict chronological enforcement would require
  threading parent timestamps through eight generator functions; the
  ROI is low for a teaching dataset since no query joins on `created_at`.
- **No `negative_keyword` entity.** In real SA360 operations,
  negative-keyword lists (attached at campaign or ad-group level) are a
  first-class object — they record search terms the advertiser has
  *excluded* from matching. This dataset only models the historical
  *event* of a search term being excluded (via
  `search_term_report.added_excluded = 'Excluded'`); there is no separate
  table of currently-active negatives. Workflow #6 (search-term mining)
  is still usable; workflows that need to evaluate "would this query be
  blocked today" are out of scope.
- **`agency_client` is currently 1:N.** See §9 for the rationale.
- **`campaign.targeting_location` is single-valued.** See §12 for the
  rationale.
- **`text_ad.quality_score`** — Google Ads actually exposes Quality
  Score only at the keyword level. We retain a numeric QS at ad level
  for query flexibility but it should be read as a synthetic per-ad
  quality proxy, not an SA360 reportable.
- **`daily_stats.cost` is not capped by `daily_budget`.** The generator
  raises `lost_is_budget` when daily cost approaches budget but does not
  hard-cap spend at the daily budget cap. A real engine would stop
  serving once the budget is exhausted; for teaching purposes the
  un-capped cost lets queries surface the over-pacing signal cleanly via
  `lost_is_budget` rather than via a missing-row pattern.

### 5.2 Reference-date convention (the `v_reference_date` view)

All time-windowed SQL queries reference

```sql
(SELECT reference_date FROM v_reference_date)
```

rather than `DATE('now', ...)`. The view is created by
`create_sqlite_database()` as

```sql
CREATE VIEW v_reference_date AS
SELECT MAX(report_date) AS reference_date FROM daily_stats
```

so the "today" of the dataset is anchored to its own most-recent fact row.
This means queries continue to return meaningful results no matter how long
ago the data was generated.

### 5.3 Floodlight `attribution_model` vs the six `*_credit` columns

The Floodlight tag declares the *production* attribution model that the
advertiser has chosen for reporting purposes (e.g. "Data Driven"). The
`attribution_path` table stores credits for **all six** models on every
touchpoint regardless of the tag's setting. This is a deliberate
denormalization for teaching purposes: it lets analysts run
"what would these conversions look like under last-click vs. first-click
vs. data-driven?" comparisons without rewriting the dataset. The trade-off
is that there is no row-level link between
`floodlight_tag.attribution_model` and which credit column is "the truth"
for that tag — that mapping must be expressed in SQL (e.g. via a `CASE`
that selects the column matching `tag.attribution_model`).

**Production-model mix.** `floodlight_tag.attribution_model` is biased
toward Last Click — sampling weights are roughly
`Last Click: 45%, Data Driven: 15%, First Click / Linear / Time Decay /
Position Based: 10% each`. This matches the SA360 default and what most
advertisers actually run, so "which model is in production" queries find
Last Click dominant. For multi-model what-if analysis use the six
`*_credit` columns directly.

### 5.4 Single-currency / single-timezone simplification

Every `engine_account.currency` and every `conversion.currency` is `USD`.
Every `engine_account.timezone` is `America/Los_Angeles`. The schema
carries these columns because real SA360 deployments are multi-currency
and multi-timezone; this dataset just doesn't exercise those paths.

### 5.5 Faker strategies

| Field pattern | Faker method | Notes |
|---|---|---|
| Company names | `fake.company()` | `en_US` locale |
| Person names | `fake.name()` | |
| Emails | `fake.company_email()` | |
| Phones | `fake.phone_number()` | US format |
| URLs | `https://www.{fake.domain_name()}` | |
| Dates | `fake.date_between(start_date="-540d", end_date="-30d")` | Day-based offsets (Faker reads `-30m` as minutes, not months) |
| Datetimes | `fake.date_time_between(...)` | Same offset convention |
| Booleans | written as Python int 0/1 directly | sidesteps polars's `true`/`false` text |

### 5.6 Booleans on disk

`agency_client.is_active` and `bid_strategy_type.is_automated` are written
to TSV as integer `0` / `1` (not `true` / `false`). The loader coerces both
strings and integers to Python `bool` before handing them to SQLAlchemy. All
SQL queries can use `is_active = 1` and `is_active = 0` reliably.

---

## 6. Database Schema (SQLite DDL)

The full DDL is created at runtime by `Base.metadata.create_all(engine)`.
Salient definitions (abbreviated):

```sql
CREATE TABLE daily_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    campaign_id INTEGER NOT NULL REFERENCES campaign(id),
    report_date DATE NOT NULL,
    device_id INTEGER NOT NULL REFERENCES device(id),
    impressions INTEGER NOT NULL,
    clicks INTEGER NOT NULL,
    cost FLOAT NOT NULL,
    conversions FLOAT NOT NULL,
    conversion_value FLOAT NOT NULL,
    ctr FLOAT NOT NULL,
    avg_cpc FLOAT NOT NULL,
    cpa FLOAT,
    roas FLOAT,
    impression_share FLOAT NOT NULL,
    search_impr_share FLOAT,         -- NULL on non-Search campaigns
    lost_is_budget FLOAT NOT NULL,
    lost_is_rank FLOAT NOT NULL,
    search_abs_top_is FLOAT,         -- NULL on non-Search campaigns
    search_top_is FLOAT              -- NULL on non-Search campaigns
);

CREATE TABLE attribution_path (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversion_id INTEGER NOT NULL REFERENCES conversion(id),
    advertiser_id INTEGER NOT NULL REFERENCES advertiser(id),
    touchpoint_order INTEGER NOT NULL,
    channel_id INTEGER NOT NULL REFERENCES channel(id),
    campaign_id INTEGER REFERENCES campaign(id),
    ad_group_id INTEGER REFERENCES ad_group(id),
    keyword_id INTEGER REFERENCES keyword(id),
    interaction_type VARCHAR(20) NOT NULL,
    interaction_time DATETIME NOT NULL,
    days_before_conv INTEGER NOT NULL,
    hours_before_conv INTEGER NOT NULL,
    last_click_credit FLOAT NOT NULL,
    first_click_credit FLOAT NOT NULL,
    linear_credit FLOAT NOT NULL,
    time_decay_credit FLOAT NOT NULL,
    position_credit FLOAT NOT NULL,
    data_driven_credit FLOAT NOT NULL
);

CREATE VIEW v_reference_date AS
SELECT MAX(report_date) AS reference_date FROM daily_stats;

-- UNIQUE constraints created by SQLAlchemy on the tables above:
-- agency_client:    UNIQUE (agency_id, advertiser_id)
-- campaign_budget:  UNIQUE (campaign_id, effective_date)
```

---

## 7. File Manifest

| # | Filename | Table | Rows | Depends on |
|---|---|---|---:|---|
| 01 | 01_industry.tsv | industry | 10 | — |
| 02 | 02_region.tsv | region | 7 | — |
| 03 | 03_bid_strategy_type.tsv | bid_strategy_type | 8 | — |
| 04 | 04_match_type.tsv | match_type | 3 | — |
| 05 | 05_device.tsv | device | 3 | — |
| 06 | 06_channel.tsv | channel | 6 | — |
| 07 | 07_agency.tsv | agency | 15 | region |
| 08 | 08_advertiser.tsv | advertiser | 80 | industry |
| 09 | 09_agency_client.tsv | agency_client | 64 | agency, advertiser |
| 10 | 10_engine_account.tsv | engine_account | ~120 | advertiser |
| 11 | 11_bid_strategy.tsv | bid_strategy | ~270 | advertiser, bid_strategy_type |
| 12 | 12_campaign.tsv | campaign | ~800 | advertiser, engine_account, bid_strategy |
| 13 | 13_campaign_budget.tsv | campaign_budget | ~1,500 | campaign |
| 14 | 14_ad_group.tsv | ad_group | ~4,200 | campaign |
| 15 | 15_keyword.tsv | keyword | ~42,000 | ad_group, match_type |
| 16 | 16_text_ad.tsv | text_ad | ~12,500 | ad_group |
| 17 | 17_floodlight_tag.tsv | floodlight_tag | ~285 | advertiser |
| 18 | 18_daily_stats.tsv | daily_stats | ~165,000 | campaign, device |
| 19 | 19_conversion.tsv | conversion | 5,000 | advertiser, floodlight_tag |
| 20 | 20_attribution_path.tsv | attribution_path | ~15,400 | conversion, channel, campaign, ad_group, keyword |
| 21 | 21_search_term_report.tsv | search_term_report | ~318,000 | campaign, ad_group, keyword |

After all TSVs are loaded, the SQL view `v_reference_date` is created.
