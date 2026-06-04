# E-commerce Retail - Subscription Growth Marketing

## Business Context

**VerdantBox** is a fictional North American direct-to-consumer (DTC) subscription
platform specializing in organic, plant-based, and functional health food. The
platform serves the US and Canada with curated boxes of pantry staples, snacks,
beverages, supplements, frozen meals, and refrigerated essentials. Customers can
shop à la carte or subscribe to **VerdantBox+**, a paid membership that unlocks
free shipping, member-only pricing, and exclusive curated drops.

The dataset models the **Growth Marketing team's analytical surface**: how 18
months of customer activity ties into a continuously evolving portfolio of
marketing campaigns. The team simultaneously runs three campaign types —
**ACQUISITION** (paid social, search, referral), **MEMBERSHIP_CONVERSION**
(driving trial users to paid plans), and **REACTIVATION** (winning back dormant
customers) — across multiple channels (email, push, SMS, paid social, Google,
YouTube, affiliate, in-app, referral). The schema separates campaign definition
from event-level delivery (`marketing_touchpoint`) and response
(`touchpoint_response`), enabling multi-touch attribution and funnel analytics.

Typical questions this dataset answers: cohort retention curves, channel ROAS,
member vs. non-member LTV, segment-level conversion rates, funnel drop-off
between sent → opened → clicked → converted, campaign-portfolio P&L, and
"which segments should we target for the next reactivation wave."

## Complexity Level: High

- **Tables:** 16 tables
- **Total Records:** ~9,000 rows
- **Relationships:** 14 one-to-many, 1 one-to-one (customer ↔ membership_subscription), 2 many-to-many (junction tables), 1 self-referential hierarchy

> ⚠️ **The table name `order` is a SQL reserved word.** Always quote it in raw
> SQL: `"order"` (SQLite/PostgreSQL) or `` `order` `` (MySQL). SQLAlchemy
> emits the quoted form automatically.

---

## Entity Relationship Diagram

```mermaid
erDiagram
    channel_type ||--o{ customer : "acquisition_channel"
    channel_type ||--o{ campaign_channel : "channel"
    product_category ||--o{ product_category : "parent"
    product_category ||--o{ product : "categorizes"
    audience_segment ||--o{ campaign : "target"
    audience_segment ||--o{ customer_segment_membership : "segment"
    campaign ||--o{ customer : "acquisition_campaign"
    campaign ||--o{ creative_asset : "uses"
    campaign ||--o{ campaign_channel : "spends_on"
    campaign ||--o{ promo_code : "issues"
    campaign ||--o{ order : "attributed_to"
    customer ||--o{ customer_segment_membership : "belongs_to"
    customer ||--o| membership_subscription : "subscribes (0..1)"
    customer ||--o{ marketing_touchpoint : "receives"
    customer ||--o{ order : "places"
    customer ||--o{ promo_redemption : "redeems"
    campaign_channel ||--o{ marketing_touchpoint : "delivered_via"
    creative_asset ||--o{ marketing_touchpoint : "uses_creative"
    marketing_touchpoint ||--o{ touchpoint_response : "triggers"
    order ||--o{ order_item : "contains"
    order ||--o{ promo_redemption : "applies"
    product ||--o{ order_item : "purchased"
    promo_code ||--o{ promo_redemption : "redeemed"

    channel_type {
        int id PK
        string channel_code UK
        string channel_name
        string channel_category
        float typical_cpm_usd
        float typical_ctr_pct
        bool is_active
    }
    product_category {
        int id PK
        string category_name
        int parent_category_id FK
        int level
        string description
    }
    audience_segment {
        int id PK
        string segment_name
        string segment_type
        string rule_definition
        int estimated_size
        date created_date
        bool is_active
    }
    campaign {
        int id PK
        string campaign_code UK
        string campaign_name
        string objective
        string status
        date start_date
        date end_date
        float total_budget_usd
        int target_segment_id FK
        string owner_name
        string primary_kpi
        datetime created_at
    }
    customer {
        int id PK
        string first_name
        string last_name
        string email UK
        string phone
        date birth_date
        string gender
        string country
        string state_or_province
        string city
        string postal_code
        date signup_date
        string lifecycle_stage
        int acquisition_channel_id FK
        int acquisition_campaign_id FK
        bool email_subscribed
        bool sms_subscribed
        bool push_subscribed
    }
    product {
        int id PK
        string sku UK
        string product_name
        int category_id FK
        string brand
        float list_price_usd
        float member_price_usd
        float cost_usd
        bool is_organic
        bool is_subscription_eligible
        date launch_date
        bool is_active
    }
    creative_asset {
        int id PK
        int campaign_id FK
        string asset_name
        string asset_type
        string headline
        string body_copy
        string cta_text
        string target_emotion
        date created_date
        bool is_winner
    }
    campaign_channel {
        int id PK
        int campaign_id FK
        int channel_id FK
        float channel_budget_usd
        float spend_to_date_usd
        int target_impressions
    }
    customer_segment_membership {
        int id PK
        int customer_id FK
        int segment_id FK
        date assigned_date
        float score
    }
    membership_subscription {
        int id PK
        int customer_id FK
        string plan_tier
        string billing_cycle
        float monthly_fee_usd
        date trial_start_date
        date activation_date
        date cancellation_date
        string status
        bool auto_renew
    }
    promo_code {
        int id PK
        string code UK
        int campaign_id FK
        string discount_type
        float discount_value
        float min_order_value_usd
        date valid_from
        date valid_to
        int max_redemptions
        int redemption_count
    }
    marketing_touchpoint {
        int id PK
        int customer_id FK
        int campaign_channel_id FK
        int creative_asset_id FK
        datetime sent_at
        string delivery_status
        float cost_usd
    }
    touchpoint_response {
        int id PK
        int touchpoint_id FK
        string response_type
        datetime response_at
        string device_type
        string landed_on_page
    }
    order {
        int id PK
        string order_number UK
        int customer_id FK
        string order_status
        datetime order_date
        float subtotal_usd
        float shipping_usd
        float tax_usd
        float discount_usd
        float total_usd
        int item_count
        bool is_member_at_purchase
        bool is_first_order
        int attributed_campaign_id FK
    }
    order_item {
        int id PK
        int order_id FK
        int product_id FK
        int quantity
        float unit_price_usd
        float line_total_usd
    }
    promo_redemption {
        int id PK
        int promo_code_id FK
        int order_id FK
        int customer_id FK
        datetime redeemed_at
        float discount_applied_usd
    }
```

---

## Table Definitions

### 1. channel_type

**Description:** Reference taxonomy of marketing channels (paid / owned / earned) with typical economics.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| channel_code | VARCHAR(40) | UNIQUE, NOT NULL | Short code, e.g. `PAID_SOCIAL_META` |
| channel_name | VARCHAR(80) | NOT NULL | Human-readable channel name |
| channel_category | VARCHAR(20) | NOT NULL | One of `Owned`, `Paid`, `Earned` |
| typical_cpm_usd | FLOAT | NOT NULL | Industry-typical cost per mille |
| typical_ctr_pct | FLOAT | NOT NULL | Industry-typical click-through rate (%) |
| is_active | BOOLEAN | NOT NULL | Whether channel is in production use |

**Sample Data:**

| id | channel_code | channel_name | channel_category | typical_cpm_usd | typical_ctr_pct |
|----|--------------|--------------|------------------|-----------------|-----------------|
| 1 | EMAIL | Email Newsletter | Owned | 0.50 | 3.5 |
| 5 | PAID_SOCIAL_META | Paid Social - Meta (FB/IG) | Paid | 9.50 | 1.2 |
| 7 | GOOGLE_ADS | Google Search Ads | Paid | 14.00 | 3.0 |

---

### 2. product_category

**Description:** Two-level product taxonomy (8 top-level + ~32 sub-categories).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| category_name | VARCHAR(80) | NOT NULL | Category display name |
| parent_category_id | INTEGER | FK → product_category.id, NULL | Self-reference; NULL for top-level |
| level | INTEGER | NOT NULL | 1 (top) or 2 (sub) |
| description | TEXT | NOT NULL | Long description |

**Foreign Keys:**
- `parent_category_id` → `product_category.id` (self-FK, hierarchical)

---

### 3. audience_segment

**Description:** Rule-based audience segment definitions used to target campaigns.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| segment_name | VARCHAR(120) | NOT NULL | Segment display name |
| segment_type | VARCHAR(40) | NOT NULL | `behavioral`, `geo`, `demographic`, `channel_pref`, `subscription`, `category_affinity`, `advocacy` |
| rule_definition | TEXT | NOT NULL | Pseudo-SQL or human-readable rule |
| estimated_size | INTEGER | NOT NULL | Marketing-system **estimate** of segment size (see note below) |
| created_date | DATE | NOT NULL | When the segment was authored |
| is_active | BOOLEAN | NOT NULL | Whether the segment is in production |

> **`estimated_size` vs actual `customer_segment_membership`:** the
> `estimated_size` column is the original marketing-system estimate at the
> time the segment was authored (e.g., "approx 5,000 dormant customers in
> the past 60 days"). The actual current membership count is computed via
> `COUNT(*) FROM customer_segment_membership WHERE segment_id = ?`. In this
> generated dataset the two will not match — `estimated_size` is randomly
> generated in the 800–25,000 range, while actual memberships are sampled
> from the 1,000-customer base. In production they would drift apart over
> time as customers enter/leave segments.

---

### 4. campaign

**Description:** A marketing campaign definition. Status spans completed/active/planned, supporting both retrospective and forward-looking queries.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| campaign_code | VARCHAR(40) | UNIQUE, NOT NULL | Short code, e.g. `ACQ-202509-007` |
| campaign_name | VARCHAR(150) | NOT NULL | Full descriptive name |
| objective | VARCHAR(40) | NOT NULL | `ACQUISITION` / `MEMBERSHIP_CONVERSION` / `REACTIVATION` |
| status | VARCHAR(20) | NOT NULL | `COMPLETED` / `ACTIVE` / `PLANNED` |
| start_date | DATE | NOT NULL | Campaign start |
| end_date | DATE | NOT NULL | Campaign end |
| total_budget_usd | FLOAT | NOT NULL | Total budget |
| target_segment_id | INTEGER | FK → audience_segment.id, NOT NULL | Primary target segment |
| owner_name | VARCHAR(80) | NOT NULL | Campaign owner / DRI |
| primary_kpi | VARCHAR(40) | NOT NULL | Primary success metric |
| created_at | DATETIME | NOT NULL | Record creation timestamp |

---

### 5. customer

**Description:** End customer profile + acquisition attribution + channel preferences.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| first_name, last_name | VARCHAR | NOT NULL | Person name |
| email | VARCHAR(150) | UNIQUE, NOT NULL | Login email |
| phone | VARCHAR(30) | NOT NULL | Phone number |
| birth_date | DATE | NOT NULL | DOB (used for age derivation) |
| gender | VARCHAR(10) | NOT NULL | `F` / `M` / `NB` / `U` |
| country | VARCHAR(20) | NOT NULL | `USA` or `Canada` |
| state_or_province | VARCHAR(40) | NOT NULL | US state code or CA province code |
| city, postal_code | VARCHAR | NOT NULL | Address |
| signup_date | DATE | NOT NULL | Account creation date |
| lifecycle_stage | VARCHAR(20) | NOT NULL | `new` / `active` / `at_risk` / `dormant` / `churned` |
| acquisition_channel_id | INTEGER | FK → channel_type.id, NULL | Acquired-by channel (NULL = organic) |
| acquisition_campaign_id | INTEGER | FK → campaign.id, NULL | Acquired-by campaign |
| email_subscribed, sms_subscribed, push_subscribed | BOOLEAN | NOT NULL | Channel opt-ins |

---

### 6. product

**Description:** Health-food SKU master.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| sku | VARCHAR(40) | UNIQUE, NOT NULL | Stock-keeping unit identifier |
| product_name | VARCHAR(150) | NOT NULL | Product display name |
| category_id | INTEGER | FK → product_category.id, NOT NULL | Category |
| brand | VARCHAR(80) | NOT NULL | Brand name |
| list_price_usd | FLOAT | NOT NULL | Standard list price |
| member_price_usd | FLOAT | NOT NULL | Member-only price |
| cost_usd | FLOAT | NOT NULL | Wholesale cost |
| is_organic | BOOLEAN | NOT NULL | USDA Organic |
| is_subscription_eligible | BOOLEAN | NOT NULL | Whether it can be in a subscription box |
| launch_date | DATE | NOT NULL | First listed date |
| is_active | BOOLEAN | NOT NULL | Currently shoppable |

---

### 7. creative_asset

**Description:** Creative asset (copy/headline/CTA) attached to a campaign.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| campaign_id | INTEGER | FK → campaign.id, NOT NULL | Owning campaign |
| asset_name | VARCHAR(120) | NOT NULL | Internal label |
| asset_type | VARCHAR(30) | NOT NULL | `email_html`, `push_copy`, `sms_copy`, `banner_image`, `video_15s`, `video_30s`, `landing_page` |
| headline | VARCHAR(200) | NOT NULL | Headline copy |
| body_copy | TEXT | NOT NULL | Body |
| cta_text | VARCHAR(40) | NOT NULL | Call-to-action button text |
| target_emotion | VARCHAR(40) | NOT NULL | `aspirational`, `relatable`, `educational`, `urgent`, `trust-building`, `playful` |
| created_date | DATE | NOT NULL | Date asset was made |
| is_winner | BOOLEAN | NOT NULL | Won the A/B test |

---

### 8. campaign_channel

**Description:** Per-campaign per-channel budget and spend allocation (M:N).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| campaign_id | INTEGER | FK → campaign.id, NOT NULL | Owning campaign |
| channel_id | INTEGER | FK → channel_type.id, NOT NULL | Channel |
| channel_budget_usd | FLOAT | NOT NULL | Allocated channel budget |
| spend_to_date_usd | FLOAT | NOT NULL | Spent so far |
| target_impressions | INTEGER | NOT NULL | Forecast impressions |

---

### 9. customer_segment_membership

**Description:** Junction table — which customer belongs to which segment, with assignment date and score.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| customer_id | INTEGER | FK → customer.id, NOT NULL | Customer |
| segment_id | INTEGER | FK → audience_segment.id, NOT NULL | Segment |
| assigned_date | DATE | NOT NULL | Membership assignment date |
| score | FLOAT | NOT NULL | Match score (0–1) |

---

### 10. membership_subscription

**Description:** VerdantBox+ subscription record per customer.
**Cardinality:** 1:1 — at most one subscription record per customer; not
every customer has a subscription. The status field captures lifecycle
(`trial` → `active`/`cancelled`/`trial_ended`). The generator uses
`random.sample(customer_ids, k=500)` to enforce uniqueness on `customer_id`.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| customer_id | INTEGER | FK → customer.id, NOT NULL | Subscriber |
| plan_tier | VARCHAR(20) | NOT NULL | `Plus` or `Plus Premium` |
| billing_cycle | VARCHAR(20) | NOT NULL | `monthly` or `annual` |
| monthly_fee_usd | FLOAT | NOT NULL | Effective monthly fee |
| trial_start_date | DATE | NOT NULL | Start of free trial |
| activation_date | DATE | NULL | Date trial converted to paid (NULL if never) |
| cancellation_date | DATE | NULL | Cancellation date |
| status | VARCHAR(20) | NOT NULL | `trial` / `trial_ended` / `active` / `cancelled` |
| auto_renew | BOOLEAN | NOT NULL | Whether auto-renew is on |

---

### 11. promo_code

**Description:** Promotional codes tied to a campaign.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| code | VARCHAR(30) | UNIQUE, NOT NULL | Promo code string |
| campaign_id | INTEGER | FK → campaign.id, NOT NULL | Owning campaign |
| discount_type | VARCHAR(20) | NOT NULL | `PERCENT` / `FIXED` / `FREE_SHIPPING` |
| discount_value | FLOAT | NOT NULL | Magnitude (e.g. 20 for 20% off) |
| min_order_value_usd | FLOAT | NOT NULL | Minimum cart subtotal |
| valid_from, valid_to | DATE | NOT NULL | Validity window |
| max_redemptions | INTEGER | NOT NULL | Cap |
| redemption_count | INTEGER | NOT NULL | Aggregate count to date |

---

### 12. marketing_touchpoint

**Description:** Event-level — one row per marketing send attempt
(includes `delivered`, `bounced`, and `failed` outcomes via `delivery_status`).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| customer_id | INTEGER | FK → customer.id, NOT NULL | Recipient |
| campaign_channel_id | INTEGER | FK → campaign_channel.id, NOT NULL | Which campaign × channel |
| creative_asset_id | INTEGER | FK → creative_asset.id, NOT NULL | Creative used |
| sent_at | DATETIME | NOT NULL | Delivery timestamp |
| delivery_status | VARCHAR(20) | NOT NULL | `delivered` / `bounced` / `failed` |
| cost_usd | FLOAT | NOT NULL | Per-send batch cost = `channel.typical_cpm_usd × U(2.0, 5.0)`; SUM by `campaign_channel_id` reconciles into `campaign_channel.spend_to_date_usd` |

---

### 13. touchpoint_response

**Description:** User response to a delivered touchpoint.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| touchpoint_id | INTEGER | FK → marketing_touchpoint.id, NOT NULL | Originating send |
| response_type | VARCHAR(20) | NOT NULL | `open` / `click` / `dismiss` / `convert` |
| response_at | DATETIME | NOT NULL | Response timestamp |
| device_type | VARCHAR(20) | NOT NULL | `iOS` / `Android` / `Desktop` / `Tablet` |
| landed_on_page | VARCHAR(100) | NOT NULL | URL path landed on (or `n/a`) |

---

### 14. order

**Description:** Order header. Includes member-at-purchase flag and (probabilistic) campaign attribution.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| order_number | VARCHAR(30) | UNIQUE, NOT NULL | Customer-facing order number |
| customer_id | INTEGER | FK → customer.id, NOT NULL | Buyer |
| order_status | VARCHAR(20) | NOT NULL | `processing` / `shipped` / `delivered` / `returned` / `cancelled` |
| order_date | DATETIME | NOT NULL | Placement timestamp |
| subtotal_usd, shipping_usd, tax_usd, discount_usd, total_usd | FLOAT | NOT NULL | Line economics |
| item_count | INTEGER | NOT NULL | Number of line items |
| is_member_at_purchase | BOOLEAN | NOT NULL | Whether buyer was a member at order time |
| is_first_order | BOOLEAN | NOT NULL | True iff this order has MIN(order_date) for its customer (enforced via reconciliation) |
| attributed_campaign_id | INTEGER | FK → campaign.id, NULL | See attribution model below |

> **Attribution model (`attributed_campaign_id`):** computed in two passes
> during generation. First, real **last-touch attribution** — the most
> recent `click`/`convert` `touchpoint_response` for this customer within
> 60 days BEFORE the order. Second, **date-window fallback** — if no real
> touchpoint chain exists, ~70% of remaining orders are assigned a random
> campaign whose window contains the order date (biased to `ACQUISITION`
> for first orders and `MEMBERSHIP_CONVERSION`/`REACTIVATION` for repeat
> orders). The generator log reports the split between the two paths.
> Note: this is **campaign-level** attribution, not channel-level —
> Q2 (Channel ROAS) uses spend-share weighting to approximate.

---

### 15. order_item

**Description:** Order line item.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| order_id | INTEGER | FK → order.id, NOT NULL | Parent order |
| product_id | INTEGER | FK → product.id, NOT NULL | Product |
| quantity | INTEGER | NOT NULL | Units |
| unit_price_usd | FLOAT | NOT NULL | Price at purchase (list or member) |
| line_total_usd | FLOAT | NOT NULL | quantity × unit_price |

---

### 16. promo_redemption

**Description:** Promo code redeemed on an order.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK | Primary key |
| promo_code_id | INTEGER | FK → promo_code.id, NOT NULL | Code |
| order_id | INTEGER | FK → order.id, NOT NULL | Order |
| customer_id | INTEGER | FK → customer.id, NOT NULL | Redeemer |
| redeemed_at | DATETIME | NOT NULL | Same as order_date |
| discount_applied_usd | FLOAT | NOT NULL | Dollar discount applied |

---

## Data Generation Rules

### Reconciled Invariants (enforced by post-generation reconcile pass)

These are computed from child tables AFTER the initial gen_* pass, so the
parent rows always tie out to their children. Validated in tests; see
generator's `reconcile_*` functions.

1. `order.subtotal_usd = SUM(order_item.line_total_usd)` per order
2. `order.item_count   = COUNT(order_item)` per order
3. `order.total_usd    = subtotal_usd + shipping_usd + tax_usd − discount_usd`
4. `order_item.line_total_usd = quantity × unit_price_usd`
5. `order.is_first_order = True` iff this row has `MIN(order_date)` for its customer
6. `campaign_channel.spend_to_date_usd = SUM(marketing_touchpoint.cost_usd)`
   over touchpoints with this `campaign_channel_id`
7. `promo_code.redemption_count = COUNT(promo_redemption)` per promo_code
8. `creative_asset.is_winner` — at most ONE winner per `(campaign_id, asset_type)`
   group; groups with only one variant have no winner

### Business Logic Constraints

1. **Temporal ordering**
   - `customer.signup_date` ≤ `order.order_date`
   - `marketing_touchpoint.sent_at` ∈ `[campaign.start_date, campaign.end_date]` AND ≥ `customer.signup_date`
   - `touchpoint_response.response_at` > `marketing_touchpoint.sent_at` (within 72h)
   - `membership_subscription.activation_date` is ~30 days after `trial_start_date`
   - `promo_redemption.redeemed_at` ∈ `[promo_code.valid_from, promo_code.valid_to]`

2. **Status realism**
   - Campaign mix ≈ 70% `COMPLETED`, 20% `ACTIVE`, 10% `PLANNED`
   - Order mix biased to `delivered` (~92%) once order age ≥ 7 days
   - Customer lifecycle stages distributed: ~5% new, ~40% active, ~18% at_risk, ~22% dormant, ~16% churned

3. **Pricing & member economics**
   - Members buy at `member_price_usd`; non-members at `list_price_usd`
   - Members get free shipping (`shipping_usd = 0`)
   - **Members buy bigger baskets** (item_count drawn from 3-6 vs 1-3 for
     non-members) — this is the mechanism behind "Member AOV > Non-Member AOV"

4. **Tax**
   - `tax_usd = subtotal_usd × state_tax_rate` per US state / Canadian province
     (e.g., CA 9.25%, NY 8%, OR 0%, ON 13%, QC 14.975%); fallback 8%

5. **Distribution realism**
   - **Member AOV ~$225 vs Non-Member ~$120** (~87% higher in generated data,
     driven by 4.6 vs 2.0 avg items per order × member-discounted prices)
   - Acquisition channel mix: Paid Social Meta (22%) > TikTok (18%) > Google (14%) > Referral (12%) > Organic / NULL (17%)
   - 88% US / 12% Canada
   - First orders biased to attribute to `ACQUISITION` campaigns; repeat
     orders to `MEMBERSHIP_CONVERSION` / `REACTIVATION` (fallback path only)

6. **Funnel realism**
   - 94% of touchpoints deliver; 3% bounce; 3% fail
   - Of delivered touchpoints, ~85% generate a response
   - Response mix (terminal-state): 50% open / 30% click / 12% dismiss / 8% convert
   - `convert` implies the customer clicked first; `click` implies opened first

7. **Touchpoint cost economics**
   - Per-touchpoint cost = `channel.typical_cpm_usd × U(2.0, 5.0)` — each
     touchpoint represents one batch-send event whose cost scales with the
     channel's per-thousand-impression economics
   - Owned channels (email, push) <$3 / touchpoint; paid channels $5-$70

8. **Attribution split (observed in current generated data)**
   - Total attributed: ~65% of orders
   - Real last-touch (touchpoint chain): ~3-10% of total orders
   - Date-window fallback: ~55-60% of total orders
   - Unattributed: ~35% (orders with no eligible campaign window)

### Faker Strategies

| Field Pattern | Faker Method | Notes |
|---------------|--------------|-------|
| email | composed from `first_name + last_name + id + domain` | Guaranteed unique |
| phone | `fake.numerify("###-###-####")` | NA-style |
| name (person) | `fake.first_name()` / `fake.last_name()` | Locale en_US |
| birth_date | `fake.date_of_birth(minimum_age=18, maximum_age=72)` | Adult range |
| city (US) | `fake.city()` | US locale |
| zipcode (US) | `fake.zipcode()` | 5-digit |
| postal (Canada) | random A1A 1A1-style | Built manually |
| body_copy | `fake.paragraph(nb_sentences=3)` | 3-sentence body |

---

## File Manifest

| # | Filename | Table | Rows | Dependencies |
|---|----------|-------|------|--------------|
| 01 | 01_channel_type.tsv | channel_type | 10 | none |
| 02 | 02_product_category.tsv | product_category | 40 | self |
| 03 | 03_audience_segment.tsv | audience_segment | 60 | none |
| 04 | 04_campaign.tsv | campaign | 50 | audience_segment |
| 05 | 05_customer.tsv | customer | 1000 | channel_type, campaign |
| 06 | 06_product.tsv | product | 500 | product_category |
| 07 | 07_creative_asset.tsv | creative_asset | 200 | campaign |
| 08 | 08_campaign_channel.tsv | campaign_channel | ~159 | campaign, channel_type |
| 09 | 09_customer_segment_membership.tsv | customer_segment_membership | 1000 | customer, audience_segment |
| 10 | 10_membership_subscription.tsv | membership_subscription | 500 | customer (1:1) |
| 11 | 11_promo_code.tsv | promo_code | 80 | campaign |
| 12 | 12_marketing_touchpoint.tsv | marketing_touchpoint | 1000 | customer, campaign_channel, creative_asset |
| 13 | 13_touchpoint_response.tsv | touchpoint_response | ~800 | marketing_touchpoint |
| 14 | 14_order.tsv | order | 1000 | customer, campaign, membership_subscription |
| 15 | 15_order_item.tsv | order_item | ~2,400 | order, product |
| 16 | 16_promo_redemption.tsv | promo_redemption | ~180 | promo_code, order, customer |

Total: **~9,000 rows** across 16 tables. (Order items grow to ~2,400 since
each order has 1-6 line items, generated according to `target_item_count`
per order to satisfy the `subtotal = SUM(line_total)` invariant.)

---

## Database Schema (SQLite DDL)

The full DDL is generated by SQLAlchemy when running the data generator. Each
table is created with PK + FK constraints intact. See the generator script
`ecommerce_subscription_growth_marketing_high_data_generator.py` for the
authoritative schema definitions.
