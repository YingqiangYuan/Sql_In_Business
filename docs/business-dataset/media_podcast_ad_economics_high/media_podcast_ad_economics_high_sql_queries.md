# Media Industry — Podcast Ad Economics SQL Query Reference

> **Companion document:** `media_podcast_ad_economics_high_er_document.md` (recommended: read the business background section before diving into the SQL)
> **Database:** `media_podcast_ad_economics_high.sqlite`
> **SQL dialect:** SQLite 3.x
> **Reference "today":** 2026-06-21

---

## A Note for Interns: How to Use This Document

You are a **data analyst intern** on the Revenue Operations team at StreamCast Media. Your mentor tells you: **"These 27 SQL queries are the 'muscle memory' you'll use over and over for the next 3 months. Memorize them, modify them, understand the business behind them — and you'll be ready to ship."**

Every query has four sections — **read them in this order**:

1. **Business Context** — **read this first!** Understand "who is asking this question, why, and what they want to do with the data." Without the business context, the SQL is just meaningless characters.
2. **Business Knowledge Primer** — for metrics whose meaning isn't intuitive, this adds industry common knowledge.
3. **SQL Code** — an actually runnable SQL query.
4. **Result Interpretation** — how to report back to the business once you have the data, which numbers are "healthy," and which are "red alerts."

> ⚠️ **Important reminder:** The data in these queries is fake, so the actual numerical values you get won't match real-world business exactly. **Focus on the methodology, not the specific numbers.**

---

## Company Background — Speed Run (3-minute version)

If you've forgotten the background in the ER document, here's a quick refresher:

- **StreamCast Media** is a U.S. podcast advertising platform serving 150+ podcast shows.
- **How it makes money:** Advertisers insert pre-roll / mid-roll / post-roll ads into shows → the platform takes a 30% cut → hosts keep 70%.
- **Core mechanism:** Every time a listener plays an episode, ad slots are auctioned in real time (RTB) → settled via second-price auction (Vickrey Auction).
- **Three-sided interests:** The platform wants high fill rate and high CPM; advertisers want low CPA and high ROI; hosts want high RPM.
- **Core tension:** Stuffing in more ads earns more revenue, but degrades the listener experience.

**Core metrics cheat sheet:**
- **CPM** = Cost per mille (per thousand impressions) — the unit price advertisers pay
- **RPM** = Revenue per mille (per thousand plays) — the net unit price the host earns
- **Fill Rate** = Ad slot fill rate
- **Completion Rate** = Ad completion rate
- **CPA** = Cost per acquisition

---

## Index of the 27 Queries

Organized into 6 business themes.

### Theme A: Platform Revenue Optimization

> Stakeholders: Platform Ops, Sales Strategy team, CFO
> Core question: How do we sell ads at a higher total price?

| # | Title | Role | Difficulty |
|---|------|------|------|
| 1 | Performance by Ad Slot Type | Platform Ops | Intermediate |
| 2 | Peak vs. Off-Peak Hour Fill Rate Analysis | Platform Analyst | Advanced |
| 3 | CPM Ranking by High-Value Listener Segment | Platform Strategy | Intermediate |
| 4 | Inventory Utilization by Day of Week | Platform Ops | Intermediate |
| 5 | Advertiser Budget Burn Alert | Platform Sales | Advanced |
| 6 | Identify Underpriced Ad Slots | Platform Strategy | Advanced |

### Theme B: Advertiser ROI

> Stakeholders: Advertisers, Account Executives (AEs)
> Core question: Is the advertiser's spend worth it?

| # | Title | Role | Difficulty |
|---|------|------|------|
| 7 | Single Campaign ROI Dashboard | Advertiser | Intermediate |
| 8 | Ad Creative Performance Comparison (A/B Testing) | Advertiser | Advanced |
| 9 | Audience Targeting Effectiveness Analysis | Advertiser | Advanced |
| 10 | Bid Amount vs. Win Rate Correlation | Advertiser | Intermediate |
| 11 | Cost per Completed View (CPCV) Analysis | Advertiser | Intermediate |
| 12 | Competitor Bidding Behavior Insights | Advertiser | Advanced |

### Theme C: Creator Monetization

> Stakeholders: Podcast hosts, Platform Content Partnerships BD
> Core question: How much can a host earn? How can they earn more?

| # | Title | Role | Difficulty |
|---|------|------|------|
| 13 | RPM Benchmarking by Show Category | Host | Intermediate |
| 14 | Deep-Dive Analysis of Episode Performance | Host | Intermediate |
| 15 | Host Monthly Revenue Trend Analysis | Host | Advanced |
| 16 | Content Optimization Recommendations (Duration / Publish Day) | Host | Advanced |

### Theme D: Listener Experience

> Stakeholders: Platform UX team, Retention team
> Core question: Don't drive the listeners away!

| # | Title | Role | Difficulty |
|---|------|------|------|
| 17 | Ad Fatigue Detection | Platform UX | Advanced |
| 18 | Skip Rate Analysis by Creative Attribute | Platform UX | Intermediate |
| 19 | Optimal Ad Frequency Recommendation | Platform UX | Advanced |
| 20 | Listener Segment Satisfaction Scoring | Platform UX | Advanced |

### Theme E: Auction Market Dynamics

> Stakeholders: Platform auction system team, Pricing strategy team
> Core question: Is the auction mechanism running healthily?

| # | Title | Role | Difficulty |
|---|------|------|------|
| 21 | Auction Competition Intensity Heat Map | Platform Analyst | Advanced |
| 22 | Second-Price Auction Mechanism Efficiency Verification | Platform Analyst | Intermediate |
| 23 | Budget Pacing Effectiveness | Platform Analyst | Advanced |
| 24 | Bid Adjustment Elasticity Analysis | Platform Analyst | Advanced |

### Theme F: Strategic Insights

> Stakeholders: Platform Leadership, Strategy team
> Core question: Where do we bet next quarter?

| # | Title | Role | Difficulty |
|---|------|------|------|
| 25 | Emerging Advertiser Industry Trends | Platform Strategy | Intermediate |
| 26 | Show Category Growth Forecast | Platform Strategy | Advanced |
| 27 | Listener Behavior Shift Detection | Platform Strategy | Advanced |

---

# Query Body

---

## Query 1: Performance by Ad Slot Type

**Business Context:**
StreamCast's VP of Monetization needs supporting data for the Q2 pricing strategy. **The industry "conventional wisdom"** is that mid-roll slots are the most valuable (high completion rate → advertisers want them more), so the base CPM is set at 1.67× the pre-roll price ($25 vs. $15). But the VP suspects that the real market may be even more bullish on mid-roll than the official pricing reflects — in other words, **is the floor set too low?** This query compares actual realized prices, completion rates, and skip rates across pre-roll / mid-roll / post-roll slots, answering the pricing question with data.

**Business Knowledge:**
- **Base CPM (floor price):** The platform-defined "minimum starting bid" for each ad slot type. Advertisers cannot bid below this.
- **eCPM (effective CPM):** The actual average sale price after the auction clears.
- If **eCPM is significantly > Base CPM**, the market is willing to pay much more than the floor → **the platform is leaving money on the table** (= raise the floor).

**Category:** Revenue Optimization
**Difficulty:** Intermediate
**Business Role:** Platform Ops

```sql
-- Compare actual market performance across the three slot types
SELECT
    ast.slot_type,
    ast.slot_name,
    ast.base_cpm_rate AS current_base_cpm,
    COUNT(ai.id) AS total_impressions,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_realized_cpm,
    ROUND(AVG(ai.winning_bid_cpm), 2) AS avg_winning_bid,
    ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN ai.was_skipped THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS skip_rate_pct,
    ROUND(AVG(ai.ad_duration_played_sec), 1) AS avg_duration_played_sec,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_revenue_usd
FROM ad_slot_template ast
JOIN episode_ad_slot eas ON ast.id = eas.slot_template_id
JOIN ad_impression ai ON eas.id = ai.ad_slot_id
GROUP BY ast.id, ast.slot_type, ast.slot_name, ast.base_cpm_rate
ORDER BY avg_realized_cpm DESC;
```

**Result Interpretation:**
Returns 3 rows (one per slot type). **Expected output (typical magnitudes in this dataset):**
- **Mid-roll** eCPM ~$31-34 (about +25 to +35% over the $25 floor), high completion rate → confirms "mid-roll is most valuable" and shows clear headroom to raise the floor.
- **Pre-roll** eCPM ~$18-20, decent completion rate → slightly above the $15 floor, performing steadily.
- **Post-roll** eCPM ~$9-10, lowest completion rate → reach is low, price hugs the $8 floor.

**How to report back to the business:** "Mid-roll's actual realized price is about 30% above the floor — recommend raising the floor from $25 to ~$30 to lift overall revenue. Post-roll is performing as expected near the floor — leave it alone."

---

## Query 2: Peak vs. Off-Peak Hour Fill Rate Analysis

**Business Context:**
The Ops Manager has noticed that **many ad slots in the early morning / late night go unsold** (i.e., low fill rate), meaning **wasted inventory = lost revenue**. At the same time, advertisers constantly complain that daytime peak CPMs are too expensive to win. She wants to know: **could we use "dynamic pricing" — lower the CPM floor in the early hours to attract small/mid advertisers to fill the gap?** This query looks at fill rate hour-by-hour across the day, identifying potential revenue from underutilized hours.

**Business Knowledge:**
- **Fill Rate** = Number of ad slots actually filled ÷ number of slots available
- A healthy fill rate is ≥ 90%. Below 70% means significant inventory waste.
- **Dynamic pricing** is a core strategy on Google AdSense and Meta's ad platforms — premium during peaks, discounted during troughs.

**Category:** Revenue Optimization
**Difficulty:** Advanced
**Business Role:** Platform Analyst

```sql
-- Analyze fill rate and revenue by hour of day to identify off-peak opportunities
WITH hourly_potential AS (
    SELECT
        CAST(strftime('%H', ps.session_start_time) AS INTEGER) AS hour_of_day,
        -- The denominator is "session-slot pairs" (one row per listened-to ad slot),
        -- NOT the deduplicated number of slot definitions —
        -- otherwise a slot played by N sessions would push fill_rate far above 100%.
        COUNT(eas.id) AS total_slots_available,
        COUNT(ai.id) AS slots_filled,
        ROUND(100.0 * COUNT(ai.id) / COUNT(eas.id), 1) AS fill_rate_pct,
        ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS revenue_generated
    FROM play_session ps
    JOIN podcast_episode pe ON ps.episode_id = pe.id
    JOIN episode_ad_slot eas ON pe.id = eas.episode_id
    LEFT JOIN ad_impression ai ON eas.id = ai.ad_slot_id
        AND ai.play_session_id = ps.id
    GROUP BY hour_of_day
)
SELECT
    hour_of_day,
    total_slots_available,
    slots_filled,
    (total_slots_available - slots_filled) AS unfilled_slots,
    fill_rate_pct,
    avg_cpm,
    revenue_generated,
    CASE
        WHEN fill_rate_pct < 70 THEN 'Off-Peak (Low Fill)'
        WHEN fill_rate_pct >= 70 AND fill_rate_pct < 85 THEN 'Moderate'
        ELSE 'Peak (High Demand)'
    END AS demand_tier,
    -- Estimate: how much extra revenue if fill rate is lifted to 90%
    ROUND((total_slots_available * 0.90 - slots_filled) * (avg_cpm / 1000.0), 2) AS potential_revenue_gain
FROM hourly_potential
ORDER BY hour_of_day;
```

**Result Interpretation:**
Returns 24 rows. Here, fill_rate is "**the share of heard ad slots that actually sold an ad**" (denominator is session-slot pairs, so it stays ≤ 100%):
- **Peak hours** (morning commute 7-9am, lunch 12-1pm, evening 6-10pm) → relatively high fill rate, also higher CPM.
- **Off-peak hours** (1-5am) → fill rate is low, with more empty inventory.
- `potential_revenue_gain` is **the most important column** — it estimates how much extra revenue we'd capture by pulling off-peak fill rate up to 90%.
- ⚠️ Note: many mid/post-roll slots aren't reached because the listener never gets that far, so the overall fill rate looks less than full — this is exactly the "inventory determined by listening progress" effect at work.

**Business Recommendation:** "Recommend lowering the CPM floor by 20-30% during 1-5am to attract budget-sensitive e-commerce advertisers. Estimated monthly upside: $XX,XXX."

---

## Query 3: CPM Ranking by High-Value Listener Segment

**Business Context:**
The Sales Director is preparing the Q2 pitch deck for SaaS and FinTech advertisers. He needs data to prove that **"our platform's Tech_Enthusiast listener segment is genuinely valuable"** — not just empty marketing claims. This query ranks listener segments by CPM, so we can tell advertisers directly with data: "If you want this high-quality audience, you have to pay more."

**Business Knowledge:**
- **Listener Segment:** Interest tags the platform assigns to listeners based on their listening history (e.g., Tech_Enthusiast / Health_Conscious).
- **Premium Audience:** These groups have high purchasing power and convert well, so advertisers will pay a premium to reach them.
- **Programmatic Guaranteed (PG):** Direct-signed "guaranteed targeted audience volume" deals between the platform and major advertisers — outside the open auction, with fixed pricing.

**Category:** Revenue Optimization
**Difficulty:** Intermediate
**Business Role:** Platform Strategy

```sql
-- Rank listener segments by which generate the most revenue
SELECT
    ls.segment_name,
    COUNT(DISTINCT l.id) AS listener_count,
    COUNT(ai.id) AS total_impressions,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm,
    ROUND(AVG(ai.winning_bid_cpm), 2) AS avg_winning_bid,
    ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_revenue_generated,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0) / COUNT(DISTINCT l.id), 2) AS revenue_per_listener
FROM listener_segment ls
JOIN listener l ON ls.listener_id = l.id
JOIN play_session ps ON l.id = ps.listener_id
JOIN ad_impression ai ON ps.id = ai.play_session_id
GROUP BY ls.segment_name
HAVING total_impressions >= 100  -- At least 100 impressions for statistical relevance
ORDER BY avg_cpm DESC
LIMIT 15;
```

**Result Interpretation:**
- **Tech_Enthusiast** and **Finance_Savvy** → CPM $25-35 (fiercely contested by SaaS/FinTech).
- **Fitness_Oriented** and **Health_Conscious** → CPM $20-28 (chased by health/consumer brands).
- `revenue_per_listener` tells Sales: "Each Tech_Enthusiast listener contributes $X to us per year, so the CAC ceiling for acquiring such listeners is $X × retention years."

---

## Query 4: Inventory Utilization by Day of Week

**Business Context:**
The Inventory Planning team wants to figure out **"why don't advertisers buy on weekends?"** Listener volume on weekends doesn't drop, but fill rate is significantly lower than weekdays (~80% vs. 95%). Should we run weekend promotions? This query produces a weekday/weekend comparison to inform pricing and sales strategy.

**Business Knowledge:**
- **B2B advertisers** prefer weekday placements (their target is business users, whose "minds are off work" on weekends).
- **Retail / e-commerce** typically buys ads Monday–Wednesday, since consumers don't make purchase decisions until later in the week even if they shop on weekends.
- **Weekend unfilled inventory** is actually an opportunity for DTC (Direct-to-Consumer) brands.

**Category:** Revenue Optimization
**Difficulty:** Intermediate
**Business Role:** Platform Ops

```sql
-- Analyze fill rate, CPM, and revenue by day of week
SELECT
    CASE CAST(strftime('%w', ps.session_start_time) AS INTEGER)
        WHEN 0 THEN 'Sunday'
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
    END AS day_of_week,
    CAST(strftime('%w', ps.session_start_time) AS INTEGER) AS day_num,
    -- Same as Query 2: denominator uses "session-slot pairs", not deduplicated slot definitions,
    -- to avoid fill_rate > 100%.
    COUNT(eas.id) AS total_slots,
    COUNT(ai.id) AS filled_slots,
    ROUND(100.0 * COUNT(ai.id) / COUNT(eas.id), 1) AS fill_rate_pct,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_revenue,
    COUNT(DISTINCT ps.listener_id) AS unique_listeners
FROM play_session ps
JOIN episode_ad_slot eas ON ps.episode_id = eas.episode_id
LEFT JOIN ad_impression ai ON eas.id = ai.ad_slot_id AND ps.id = ai.play_session_id
GROUP BY day_num
ORDER BY day_num;
```

**Result Interpretation:**
- Mon–Thu fill rate 85-95%, weekend 70-80% → clear weekend inventory waste.
- **Recommendation:** Offer a 15% CPM discount on Saturdays to attract retail/e-commerce advertisers wanting to "buy ahead of weekend promotions."

---

## Query 5: Advertiser Budget Burn Alert

**Business Context:**
**The Account Executive's (AE) core KPI is renewal rate.** When an advertiser's budget is about to run out, the AE must **proactively reach out 3 days in advance** to discuss renewal or budget top-up — otherwise the campaign auto-pauses → platform loses revenue + the advertiser churns. This query runs nightly to auto-generate the AE's daily work list.

**Business Knowledge:**
- **Account Manager (AE):** Owns a portfolio of key advertisers for renewals and growth.
- **Renewal:** Existing customers re-sign.
- **Upsell:** Existing customers add budget.
- **Pacing Burn Rate:** Budget consumption velocity, usually expressed as average daily spend.

**Category:** Revenue Optimization
**Difficulty:** Advanced
**Business Role:** Platform Sales

```sql
-- Identify campaigns at risk of budget exhaustion (auto-pause risk within 3 days)
-- Uses window_budget_usd (the budget actually deployed in this 60-day window, same order of magnitude as real delivery)
-- rather than total_budget_usd (advertiser-level commitment) — otherwise a single campaign spending tens of dollars
-- → days_until_exhaustion would be in the tens of thousands → never alert → query returns empty.
WITH campaign_spending AS (
    SELECT
        ac.id AS campaign_id,
        ac.campaign_name,
        a.company_name,
        a.account_manager_email,
        ac.window_budget_usd,
        ac.end_date,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS spent_to_date,
        ROUND(ac.window_budget_usd - SUM(ai.actual_charge_cpm / 1000.0), 2) AS remaining_budget,
        COUNT(ai.id) AS total_impressions,
        ROUND(COUNT(ai.id) * 1.0 /
            NULLIF((JULIANDAY('2026-06-21') - JULIANDAY(ac.start_date)), 0), 0) AS avg_daily_impressions,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0) /
            NULLIF((JULIANDAY('2026-06-21') - JULIANDAY(ac.start_date)), 0), 2) AS avg_daily_spend
    FROM ad_campaign ac
    JOIN advertiser a ON ac.advertiser_id = a.id
    LEFT JOIN ad_creative acr ON ac.id = acr.campaign_id
    LEFT JOIN ad_impression ai ON acr.id = ai.creative_id
    WHERE ac.end_date >= DATE('2026-06-21')  -- Active campaigns only
    GROUP BY ac.id, ac.campaign_name, a.company_name, a.account_manager_email, ac.window_budget_usd, ac.end_date
)
SELECT
    campaign_name,
    company_name,
    account_manager_email,
    window_budget_usd,
    spent_to_date,
    remaining_budget,
    ROUND(100.0 * spent_to_date / window_budget_usd, 1) AS budget_used_pct,
    avg_daily_spend,
    ROUND(remaining_budget / NULLIF(avg_daily_spend, 0), 1) AS days_until_exhaustion,
    CASE
        WHEN remaining_budget / NULLIF(avg_daily_spend, 0) <= 1 THEN '🚨 Urgent: < 1 day'
        WHEN remaining_budget / NULLIF(avg_daily_spend, 0) <= 3 THEN '🔴 High priority: 1-3 days'
        WHEN remaining_budget / NULLIF(avg_daily_spend, 0) <= 7 THEN '🟡 Medium priority: 3-7 days'
        ELSE '🟢 Low priority: >7 days'
    END AS urgency_level
FROM campaign_spending
WHERE remaining_budget > 0
    AND remaining_budget / NULLIF(avg_daily_spend, 0) <= 7
ORDER BY days_until_exhaustion ASC;
```

**Result Interpretation:**
- **🚨 Urgent** cases require the AE to call the same day — otherwise they'll pause tomorrow.
- **🔴 High priority** is the ideal upsell moment — the customer has seen the performance data but hasn't yet felt the budget constraint.
- Budget/spend uses `window_budget_usd` (budget deployed in this 60-day window), which matches actual delivery in magnitude — small absolute values are expected. **Focus on `budget_used_pct` and `days_until_exhaustion`.**
- **Business script (example):** "Your campaign has burned through ~90% of its window budget — at the current daily run rate, it will fully spend in about 1-2 days. ROI looks great. Recommend adding budget now to extend the flight."

---

## Query 6: Identify Underpriced Ad Slots

**Business Context:**
The Pricing Strategy team suspects that **the floor prices on certain popular shows' ad slots are too low**. The logic: if a slot consistently attracts 8-10 bidders and the winning bid is 2× the floor, the market is willing to pay far more → raise the floor. This query finds the slots with the highest "realized price / floor price" ratio as candidates for a price increase.

**Business Knowledge:**
- **Pricing Gap:** Realized price - Floor price. A larger gap means the floor is too low.
- **Bidders per Auction:** More bidders = fiercer competition.
- **Floor Price Lift:** Raising the floor directly lifts the winning bid, because bids below the floor get auto-excluded.

**Category:** Revenue Optimization
**Difficulty:** Advanced
**Business Role:** Platform Strategy

```sql
-- Identify ad slots where realized CPM far exceeds the floor
-- Key: impression-level metrics (imp_stats) DO NOT join the auction log, and auction-level metrics (bid_stats)
-- are computed separately — otherwise ad_auction_log's 2-6 rows per impression would inflate
-- total_impressions / missed_revenue by 2-6×.
WITH imp_stats AS (
    SELECT
        p.id AS podcast_id,
        p.podcast_name,
        p.category,
        ast.id AS slot_template_id,
        ast.slot_type,
        ast.base_cpm_rate,
        COUNT(ai.id) AS total_impressions,
        ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_realized_cpm,
        ROUND(AVG(ai.winning_bid_cpm), 2) AS avg_winning_bid
    FROM podcast p
    JOIN podcast_episode pe ON p.id = pe.podcast_id
    JOIN episode_ad_slot eas ON pe.id = eas.episode_id
    JOIN ad_slot_template ast ON eas.slot_template_id = ast.id
    JOIN ad_impression ai ON eas.id = ai.ad_slot_id
    GROUP BY p.id, p.podcast_name, p.category, ast.id, ast.slot_type, ast.base_cpm_rate
    HAVING COUNT(ai.id) >= 50
),
bid_stats AS (
    SELECT
        pe.podcast_id,
        eas.slot_template_id,
        COUNT(aal.id) * 1.0 / COUNT(DISTINCT aal.impression_id) AS avg_bidders_per_auction
    FROM ad_auction_log aal
    JOIN ad_impression ai ON aal.impression_id = ai.id
    JOIN episode_ad_slot eas ON ai.ad_slot_id = eas.id
    JOIN podcast_episode pe ON eas.episode_id = pe.id
    GROUP BY pe.podcast_id, eas.slot_template_id
)
SELECT
    s.podcast_name,
    s.category,
    s.slot_type,
    s.base_cpm_rate AS current_floor,
    s.avg_realized_cpm,
    s.avg_winning_bid,
    ROUND(b.avg_bidders_per_auction, 1) AS avg_bidders_per_auction,
    ROUND((s.avg_realized_cpm - s.base_cpm_rate), 2) AS pricing_gap,
    ROUND(100.0 * (s.avg_realized_cpm - s.base_cpm_rate) / s.base_cpm_rate, 1) AS underpriced_pct,
    ROUND((s.avg_realized_cpm - s.base_cpm_rate) * s.total_impressions / 1000.0, 2) AS missed_revenue_usd,
    CASE
        WHEN s.avg_realized_cpm > s.base_cpm_rate * 1.5 THEN '🚨 Severely underpriced: raise 30-50%'
        WHEN s.avg_realized_cpm > s.base_cpm_rate * 1.25 THEN '🟡 Moderately underpriced: raise 15-25%'
        WHEN s.avg_realized_cpm > s.base_cpm_rate * 1.1 THEN '🟢 Mildly underpriced: raise 5-10%'
        ELSE '✓ Priced fairly'
    END AS pricing_recommendation
FROM imp_stats s
JOIN bid_stats b ON s.podcast_id = b.podcast_id AND s.slot_template_id = b.slot_template_id
WHERE s.avg_realized_cpm > s.base_cpm_rate * 1.1
ORDER BY underpriced_pct DESC
LIMIT 20;
```

**Result Interpretation:**
- Tech-category mid-roll is typically **the most severely underpriced** (SaaS advertisers compete fiercely).
- Example: "AI Unplugged" mid-roll floor $25, realized $38, average 6.5 bidders → safely raise to $30-32 without losing volume.
- `missed_revenue_usd` quantifies the loss: "If we don't raise the floor, we lose $XX,XXX per month."

---

## Query 7: Single Campaign ROI Dashboard

**Business Context:**
SquareSpace ran $50K of podcast ads, and their Marketing Director needs to answer the CFO in the monthly review: **"Was the spend worth it?"** This query gives a complete, at-a-glance ROI view for a single campaign — spend, reach, completion rate, estimated conversions, and estimated CPA.

**Business Knowledge:**
- **Budget Utilization:** Actual spend / total budget. 100% = perfectly spent; > 100% = overspend (won't happen, the platform auto-caps); < 80% = budget can't be spent down (targeting too narrow or bids too low).
- **Estimated Conversion Rate:** Industry baseline: 2% of users who fully complete an ad become customers. This is the **industry rule of thumb**.
- **Target CPA:** The maximum customer acquisition cost the advertiser will accept. Below this = ROI positive.

**Category:** Advertiser ROI
**Difficulty:** Intermediate
**Business Role:** Advertiser

```sql
-- Single campaign comprehensive performance dashboard (ROI assessment)
SELECT
    ac.campaign_name,
    a.company_name AS advertiser,
    ac.start_date,
    ac.end_date,
    ac.window_budget_usd,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_spent_usd,
    ROUND(100.0 * SUM(ai.actual_charge_cpm / 1000.0) / ac.window_budget_usd, 1) AS budget_utilized_pct,
    COUNT(ai.id) AS total_impressions,
    SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) AS completed_impressions,
    ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
    SUM(CASE WHEN ai.was_skipped THEN 1 ELSE 0 END) AS skipped_impressions,
    ROUND(100.0 * SUM(CASE WHEN ai.was_skipped THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS skip_rate_pct,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm_paid,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0), 2) AS cost_per_completed_view,
    -- Estimated conversions (using 2% completed→converted baseline)
    ROUND(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) * 0.02, 0) AS estimated_conversions,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) * 0.02, 0), 2) AS estimated_cpa
FROM ad_campaign ac
JOIN advertiser a ON ac.advertiser_id = a.id
JOIN ad_creative acr ON ac.id = acr.campaign_id
JOIN ad_impression ai ON acr.id = ai.creative_id
WHERE ac.campaign_name = 'SquareSpace - Website Builder Promotion'  -- swap in the real campaign name
GROUP BY ac.id, ac.campaign_name, a.company_name, ac.start_date, ac.end_date, ac.window_budget_usd;
```

**Result Interpretation:**
- A single-row summary. **What to look at:** Completion rate (>75% is good) / CPCV (lower is better) / Estimated CPA vs. target_cpa.
- ⚠️ **Magnitude note:** This dataset samples 60 days, so a single campaign typically only delivers **hundreds to thousands of impressions** and the absolute spend is just a few to a few dozen dollars. `budget_utilized_pct` uses `window_budget_usd` (the budget deployed in this window), so it lands in a meaningful range — but still **focus on ratio metrics (completion rate / CPCV / CPA), not absolute dollars**.
- Example reading: "Completion rate ~80%, CPCV ~$0.02, estimated CPA (using 2% completed→converted) is well below target CPA → delivery efficiency is healthy, you can add budget."
- If you want **real conversions** instead of the 2% heuristic, switch to the `SUM(converted)` column (the dataset models clicks/conversions).

---

## Query 8: Ad Creative Performance Comparison (A/B Testing)

**Business Context:**
Nike is simultaneously running 15-second, 30-second, and 60-second versions of an ad creative as an A/B test. Their Media Director needs to decide: **"Which version should we scale up next?"** 15s has the highest completion rate but limited information; 60s is information-rich but often skipped. This query uses CPCV (cost per completed view) as a unified yardstick to give an objective recommendation.

**Business Knowledge:**
- **A/B Testing:** Running multiple creative versions concurrently to see which performs best.
- **Cost per Completion (CPCV):** = Total spend / completed plays. **Closer to true effectiveness than CPM**, because CPM includes the "noise" of incomplete plays.
- **Scale (scaling up):** Digital ad jargon for "ramping up volume" — shifting the winning creative's budget allocation from 20% to 80%.

**Category:** Advertiser ROI
**Difficulty:** Advanced
**Business Role:** Advertiser

```sql
-- Compare creative performance within a campaign
WITH creative_performance AS (
    SELECT
        acr.creative_name,
        acr.duration_sec,
        acr.has_call_to_action,
        COUNT(ai.id) AS total_impressions,
        SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) AS completed_impressions,
        ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
        ROUND(AVG(ai.ad_duration_played_sec), 1) AS avg_duration_played,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_cost,
        ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0), 2) AS cost_per_completion
    FROM ad_creative acr
    JOIN ad_campaign ac ON acr.campaign_id = ac.id
    JOIN ad_impression ai ON acr.id = ai.creative_id
    WHERE ac.campaign_name = 'Nike - Running Shoes Spring Launch'  -- swap in the real campaign name
    GROUP BY acr.id, acr.creative_name, acr.duration_sec, acr.has_call_to_action
)
SELECT
    creative_name,
    duration_sec,
    has_call_to_action,
    total_impressions,
    completed_impressions,
    completion_rate_pct,
    avg_duration_played,
    avg_cpm,
    total_cost,
    cost_per_completion,
    RANK() OVER (ORDER BY cost_per_completion ASC) AS efficiency_rank,
    CASE
        WHEN completion_rate_pct >= 85 AND cost_per_completion <= 0.02 THEN '🏆 Winner: scale up'
        WHEN completion_rate_pct >= 70 AND cost_per_completion <= 0.03 THEN '🟢 Good: keep testing'
        WHEN completion_rate_pct < 60 OR cost_per_completion > 0.04 THEN '🔴 Pause: poor performance'
        ELSE '🟡 Average: keep watching'
    END AS recommendation
FROM creative_performance
ORDER BY efficiency_rank;
```

**Result Interpretation:**
- **Common winner:** 30 seconds + CTA → completion rate 75-85%, CPCV $0.02-0.025.
- **15 seconds** completion rate 90%+ but low information density, weak conversions.
- **60 seconds** completion rate 60-70%, generally not worth it unless the product is complex (e.g., SaaS).

---

## Query 9: Audience Targeting Effectiveness Analysis

**Business Context:**
Robinhood (a FinTech company) is running tightly targeted ads at "ages 25-34, Tech_Enthusiast, California/New York," but the targeting premium pushes their CPM 30% above broad placement. They want to validate: **does that 30% premium actually deliver a 30% lift in performance?** This query breaks impressions into "fully matched / partially matched / unmatched" tiers and compares performance.

**Business Knowledge:**
- **Targeting:** Restricting ad delivery to a specific audience.
- **Targeting Premium:** Precision audiences cost more per unit.
- **Reach:** Tighter targeting → smaller addressable audience → budget may not be spendable.
- **Incremental Lift:** The additional performance gained from spending more.

**Category:** Advertiser ROI
**Difficulty:** Advanced
**Business Role:** Advertiser

```sql
-- Assess targeting effectiveness: compare "fully matched" vs. "unmatched" impression performance
WITH impression_targeting_match AS (
    SELECT
        ai.id AS impression_id,
        ac.campaign_name,
        ac.target_segment_age,
        ac.target_segment_geo,
        l.age_group,
        l.location_state,
        -- Use "comma-bracketed + LIKE" to test membership in comma-separated multi-value targeting,
        -- correctly supporting "25-34,35-44" / "US-CA,US-NY" (the old approach only compared the whole string).
        (CASE
            WHEN ac.target_segment_age IS NOT NULL
                 AND (',' || ac.target_segment_age || ',') LIKE ('%,' || l.age_group || ',%')
            THEN 1 ELSE 0
         END)
        +
        (CASE
            WHEN ac.target_segment_geo IS NOT NULL
                 AND (',' || ac.target_segment_geo || ',') LIKE ('%,US-' || l.location_state || ',%')
            THEN 1 ELSE 0
         END) AS targeting_match_score,
        ai.actual_charge_cpm,
        ai.was_completed,
        ai.was_skipped
    FROM ad_impression ai
    JOIN ad_creative acr ON ai.creative_id = acr.id
    JOIN ad_campaign ac ON acr.campaign_id = ac.id
    JOIN advertiser a ON ac.advertiser_id = a.id
    JOIN play_session ps ON ai.play_session_id = ps.id
    JOIN listener l ON ps.listener_id = l.id
    WHERE a.company_name = 'Robinhood'  -- swap in real advertiser (FinTech, with age + geo targeting)
)
SELECT
    campaign_name,
    CASE
        WHEN targeting_match_score = 0 THEN 'Unmatched (broad)'
        WHEN targeting_match_score = 1 THEN 'Partial match (1 criterion)'
        WHEN targeting_match_score >= 2 THEN 'Full match (2+ criteria)'
    END AS targeting_alignment,
    COUNT(impression_id) AS total_impressions,
    ROUND(AVG(actual_charge_cpm), 2) AS avg_cpm,
    ROUND(100.0 * SUM(CASE WHEN was_completed THEN 1 ELSE 0 END) / COUNT(impression_id), 1) AS completion_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN was_skipped THEN 1 ELSE 0 END) / COUNT(impression_id), 1) AS skip_rate_pct,
    ROUND(SUM(actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN was_completed THEN 1 ELSE 0 END), 0), 3) AS cost_per_completion
FROM impression_targeting_match
GROUP BY campaign_name, targeting_alignment
ORDER BY campaign_name, targeting_match_score DESC;
```

**Result Interpretation:**
- **Full match** should beat "unmatched" by 15-25% on completion rate and 20-35% lower skip rate.
- If **CPCV (full match) ≈ CPCV (unmatched)** → the targeting premium isn't earning its keep → recommend broadening targeting to lower costs.

---

## Query 10: Bid Amount vs. Win Rate Correlation

**Business Context:**
The advertiser's programmatic buying tool (DSP) does **bid shading** — placing the lowest bid that still wins. This query charts the "bid → win rate" curve to help the DSP algorithm locate the optimal bid level.

**Business Knowledge:**
- **Bid Shading:** Algorithmic bidding that, based on historical data, lowers the bid to hug the market clearing price — winning while saving money.
- **Marginal Cost / Marginal Win Rate:** How many percentage points of additional auctions do you win for each additional $1 bid?
- **Sweet Spot:** The bid range where marginal win rate is highest.

**Category:** Advertiser ROI
**Difficulty:** Intermediate
**Business Role:** Advertiser

```sql
-- Analyze the relationship between bid amount and win rate
WITH bid_buckets AS (
    SELECT
        campaign_id,
        CASE
            WHEN bid_cpm < 10 THEN '$0-10'
            WHEN bid_cpm < 15 THEN '$10-15'
            WHEN bid_cpm < 20 THEN '$15-20'
            WHEN bid_cpm < 25 THEN '$20-25'
            WHEN bid_cpm < 30 THEN '$25-30'
            ELSE '$30+'
        END AS bid_range,
        bid_cpm,
        won_auction
    FROM ad_auction_log
)
SELECT
    bid_range,
    COUNT(*) AS total_bids,
    SUM(CASE WHEN won_auction THEN 1 ELSE 0 END) AS auctions_won,
    ROUND(100.0 * SUM(CASE WHEN won_auction THEN 1 ELSE 0 END) / COUNT(*), 1) AS win_rate_pct,
    ROUND(AVG(bid_cpm), 2) AS avg_bid_in_range,
    ROUND(MIN(bid_cpm), 2) AS min_bid,
    ROUND(MAX(bid_cpm), 2) AS max_bid
FROM bid_buckets
GROUP BY bid_range
ORDER BY min_bid;
```

**Result Interpretation:**
- Low band ($0-10) → win rate <15% (below market clearing price).
- Mid band ($15-20) → win rate 40-60% (most efficient).
- High band ($30+) → win rate 85-95% but expensive.
- **Optimal bid:** The range where win rate climbs steeply per $1 increment (e.g., $18-22).

---

## Query 11: Cost per Completed View (CPCV) Analysis

**Business Context:**
HelloFresh (meal-kit e-commerce) has set: **"I'm willing to pay $0.05 per fully completed ad listen."** They want to analyze which shows have the lowest CPCV so they can shift budget toward them.

**Business Knowledge:**
- **CPCV (Cost per Completed View):** Closer to "true performance" than CPM, since incomplete plays don't count.
- **Quality Scoring:** A show's "ad monetization quality," driven by completion rate.
- **Budget Reallocation:** Standard industry practice — re-tune the budget across shows weekly based on CPCV.

**Category:** Advertiser ROI
**Difficulty:** Intermediate
**Business Role:** Advertiser

```sql
-- Compute CPCV to find the most efficient inventory sources
SELECT
    a.company_name AS advertiser,
    ac.campaign_name,
    p.podcast_name,
    p.category AS podcast_category,
    COUNT(ai.id) AS total_impressions,
    SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) AS completed_views,
    ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_cost_usd,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0), 4) AS cost_per_completed_view,
    CASE
        WHEN SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0) <= 0.03 THEN '🟢 Excellent: add budget'
        WHEN SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0) <= 0.05 THEN '🟡 Good: maintain'
        WHEN SUM(ai.actual_charge_cpm / 1000.0) / NULLIF(SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END), 0) <= 0.08 THEN '🟠 Average: monitor'
        ELSE '🔴 Poor: cut budget or pause'
    END AS efficiency_rating
FROM ad_impression ai
JOIN ad_creative acr ON ai.creative_id = acr.id
JOIN ad_campaign ac ON acr.campaign_id = ac.id
JOIN advertiser a ON ac.advertiser_id = a.id
JOIN play_session ps ON ai.play_session_id = ps.id
JOIN podcast_episode pe ON ps.episode_id = pe.id
JOIN podcast p ON pe.podcast_id = p.id
WHERE a.company_name = 'HelloFresh'  -- swap in real advertiser name
GROUP BY a.company_name, ac.campaign_name, p.podcast_name, p.category
HAVING total_impressions >= 5  -- 60-day sampling has few impressions per advertiser×show pair; threshold lowered so rows actually return
ORDER BY cost_per_completed_view ASC;
```

**Result Interpretation:**
- **High-engagement shows** (true crime / business) → CPCV $0.02-0.035 → add budget.
- **Low-engagement shows** (background music) → CPCV $0.06-0.10 → cut budget.

---

## Query 12: Competitor Bidding Behavior Insights

**Business Context:**
Strategic advertiser Coca-Cola wants **competitive intelligence**: Are Pepsi and Dr. Pepper bidding for the same podcast inventory? How high are they bidding? If Pepsi is bidding 20% higher than us, we either need to bid up or find differentiated inventory. This query decomposes auction participation by advertiser within the CPG (consumer packaged goods) vertical.

**Business Knowledge:**
- **Share of Voice (SOV):** The share of auctions won within the same vertical — reflects "voice share."
- **Competitive Intelligence:** B2B marketing intel.
- **Differentiated Inventory:** Inventory competitors aren't chasing (e.g., niche categories).

**Category:** Advertiser ROI
**Difficulty:** Advanced
**Business Role:** Advertiser

```sql
-- Analyze competitive bidding behavior within the same vertical
WITH competitor_bids AS (
    SELECT
        a.company_name AS advertiser,
        a.industry_vertical,
        aal.impression_id,
        aal.bid_cpm,
        aal.won_auction,
        aal.bid_rank
    FROM ad_auction_log aal
    JOIN ad_campaign ac ON aal.campaign_id = ac.id
    JOIN advertiser a ON ac.advertiser_id = a.id
    WHERE a.industry_vertical = 'CPG'  -- focus on the CPG vertical
)
SELECT
    advertiser,
    COUNT(DISTINCT impression_id) AS auctions_participated,
    COUNT(CASE WHEN won_auction THEN 1 END) AS auctions_won,
    ROUND(100.0 * COUNT(CASE WHEN won_auction THEN 1 END) / COUNT(DISTINCT impression_id), 1) AS win_rate_pct,
    ROUND(AVG(bid_cpm), 2) AS avg_bid_cpm,
    ROUND(AVG(CASE WHEN won_auction THEN bid_cpm END), 2) AS avg_winning_bid,
    ROUND(AVG(CASE WHEN bid_rank = 2 THEN bid_cpm END), 2) AS avg_second_place_bid,
    ROUND(MIN(bid_cpm), 2) AS min_bid,
    ROUND(MAX(bid_cpm), 2) AS max_bid
FROM competitor_bids
GROUP BY advertiser
HAVING auctions_participated >= 50
ORDER BY win_rate_pct DESC;
```

**Result Interpretation:**
- Coca-Cola 58% win rate / $22 avg; Pepsi 48% win rate / $19 avg → Coca-Cola is **outbidding competitors with money**.
- New entrant Olipop 35% win rate / $28 avg → willing to pay high prices but poorly targeted.

---

## Query 13: RPM Benchmarking by Show Category

**Business Context:**
The host of "Tech Explained" has an RPM of about $28 (the host nets $28 per 1,000 plays), but he doesn't know whether that's high or low. This query gives the average and range of RPM for similar shows so the host can see where they stand in the industry.
(Note: RPM is "host net revenue per 1,000 plays" — the order of magnitude is typically **tens of dollars**, not hundreds or thousands. Don't confuse it with "total monthly revenue.")

**Business Knowledge:**
- **RPM (Revenue Per Mille):** The host's perspective — how much the host nets per 1,000 plays.
- **Benchmarking:** Compare to peer shows — don't compare across categories (Tech vs. Comedy is meaningless).
- **Percentile:** P50 = median, P75 = "better than 75% of peers."

**Category:** Creator Monetization
**Difficulty:** Intermediate
**Business Role:** Host

```sql
-- Benchmark RPM by show category
WITH podcast_metrics AS (
    SELECT
        p.id AS podcast_id,
        p.podcast_name,
        p.category,
        COUNT(DISTINCT ps.id) AS total_play_sessions,
        COUNT(ai.id) AS total_ad_impressions,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_ad_revenue,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0) * 0.70, 2) AS creator_payout_70pct,
        ROUND((SUM(ai.actual_charge_cpm / 1000.0) * 0.70) / NULLIF(COUNT(DISTINCT ps.id), 0) * 1000, 2) AS rpm
    FROM podcast p
    JOIN podcast_episode pe ON p.id = pe.podcast_id
    JOIN play_session ps ON pe.id = ps.episode_id
    LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
    WHERE p.is_premium = 0
    GROUP BY p.id, p.podcast_name, p.category
    HAVING total_play_sessions >= 100
)
SELECT
    category,
    COUNT(podcast_id) AS podcasts_in_category,
    ROUND(AVG(rpm), 2) AS avg_rpm,
    ROUND(MIN(rpm), 2) AS min_rpm,
    ROUND(MAX(rpm), 2) AS max_rpm,
    ROUND(AVG(rpm) - MIN(rpm), 2) AS rpm_range,
    -- Note: SQLite has no native PERCENTILE_CONT; in production, switch to NTILE or compute externally
    ROUND(AVG(total_ad_revenue), 2) AS avg_total_revenue_per_podcast
FROM podcast_metrics
GROUP BY category
ORDER BY avg_rpm DESC;
```

**Result Interpretation:**
- RPM magnitude = **tens of dollars per 1,000 plays** (CPM ~$15-30 × ~1.5 ads per play × 70% rev-share) — not hundreds or thousands.
- **Technology / Business** are usually highest (SaaS/FinTech bid up CPM); **Comedy / Entertainment** tends to be lower (lower advertiser premium).
- The SQL returns avg / min / max ranges; since SQLite lacks PERCENTILE_CONT, true median/P75 must use NTILE or external computation. Hosts can use "my RPM vs. category max" as a rough gauge of how far they are from the top tier.

---

## Query 14: Deep-Dive Analysis of Episode Performance

**Business Context:**
The host wants to figure out **"what kind of content makes the most money."** For example, did the "ChatGPT Explained" episode earn 3× more than the others? If so, the next season should lean more into AI topics.

**Business Knowledge:**
- **Content Analytics:** Using data to guide content direction.
- **Halo Effect:** Hot-topic episodes get both traffic and high CPM — a double benefit.

**Category:** Creator Monetization
**Difficulty:** Intermediate
**Business Role:** Host

```sql
-- Rank episodes by revenue to identify monetization patterns
SELECT
    p.podcast_name,
    pe.episode_number,
    pe.title,
    pe.publish_date,
    pe.duration_seconds / 60 AS duration_minutes,
    COUNT(DISTINCT ps.id) AS total_plays,
    COUNT(ai.id) AS total_ad_impressions,
    ROUND(AVG(ps.completion_percentage), 1) AS avg_completion_pct,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS gross_ad_revenue,
    ROUND(SUM(ai.actual_charge_cpm / 1000.0) * 0.70, 2) AS creator_earnings_70pct,
    ROUND((SUM(ai.actual_charge_cpm / 1000.0) * 0.70) / NULLIF(COUNT(DISTINCT ps.id), 0) * 1000, 2) AS rpm
FROM podcast p
JOIN podcast_episode pe ON p.id = pe.podcast_id
JOIN play_session ps ON pe.id = ps.episode_id
LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
WHERE p.podcast_name = 'Tech Explained'
GROUP BY p.podcast_name, pe.episode_number, pe.title, pe.publish_date, pe.duration_seconds
ORDER BY rpm DESC
LIMIT 20;
```

**Result Interpretation:**
- Per-episode RPM is again in **tens of dollars per 1,000 plays**; the **relative differences** between episodes are what matter (e.g., a certain AI-topic episode has RPM ~$35, vs. a typical episode at ~$20).
- **Content strategy:** Which topics consistently produce higher RPM (usually AI/Tech) → double down next season.

---

## Query 15: Host Monthly Revenue Trend Analysis

**Business Context:**
The host wants to see the **monthly revenue growth trend**: Is MoM (Month-over-Month) growth 10%? Or flat? Does Q4 see a 25% CPM bump from the holiday surge?

**Business Knowledge:**
- **MoM (Month-over-Month):** Sequential — this month vs. last month.
- **YoY (Year-over-Year):** Annual — this month vs. the same month last year.
- **Q4 Seasonality:** November-December is the retail peak; every digital ad platform sees CPM rise 15-30%.

**Category:** Creator Monetization
**Difficulty:** Advanced
**Business Role:** Host

```sql
-- Monthly revenue trend + growth rate
WITH monthly_revenue AS (
    SELECT
        p.podcast_name,
        DATE(rs.settlement_date, 'start of month') AS month,
        SUM(rs.total_impressions) AS total_impressions,
        ROUND(SUM(rs.total_revenue_usd), 2) AS gross_revenue,
        ROUND(SUM(rs.podcast_payout_usd), 2) AS creator_earnings,
        ROUND(AVG(rs.avg_cpm), 2) AS avg_cpm,
        ROUND(AVG(rs.rpm), 2) AS avg_rpm,
        ROUND(AVG(rs.fill_rate), 3) AS avg_fill_rate
    FROM revenue_settlement rs
    JOIN podcast p ON rs.podcast_id = p.id
    WHERE p.podcast_name = 'Tech Explained'
    GROUP BY p.podcast_name, month
)
SELECT
    podcast_name,
    month,
    total_impressions,
    gross_revenue,
    creator_earnings,
    avg_cpm,
    avg_rpm,
    avg_fill_rate,
    LAG(creator_earnings) OVER (ORDER BY month) AS prev_month_earnings,
    ROUND(creator_earnings - LAG(creator_earnings) OVER (ORDER BY month), 2) AS earnings_change,
    ROUND(100.0 * (creator_earnings - LAG(creator_earnings) OVER (ORDER BY month)) /
        NULLIF(LAG(creator_earnings) OVER (ORDER BY month), 0), 1) AS growth_rate_pct
FROM monthly_revenue
ORDER BY month DESC;
```

**Result Interpretation:**
- Growing show: MoM 5-15%.
- Mature show: stable ±5%, with a Q4 peak.
- Declining show: investigate — is content getting stale? Are advertisers migrating?

---

## Query 16: Content Optimization Recommendations (Duration / Publish Day)

**Business Context:**
The host wants **data-driven content recommendations**. For example: do episodes longer than 45 minutes have 20% lower completion? Do Monday-published episodes get 30% more plays than Friday ones? This query slices by duration band + publish day to recommend the optimal combination.

**Business Knowledge:**
- **Duration Tradeoff:** Short episodes have high completion but few ad slots; long episodes have many ad slots but lower completion.
- **Publishing Cadence:** Industry best practice — release weekday mornings to catch commuting listeners.

**Category:** Creator Monetization
**Difficulty:** Advanced
**Business Role:** Host

```sql
-- Content optimization recommendation by duration bucket + publish day
WITH episode_analysis AS (
    SELECT
        pe.id AS episode_id,
        CASE
            WHEN pe.duration_seconds < 1200 THEN '<20 min'
            WHEN pe.duration_seconds < 1800 THEN '20-30 min'
            WHEN pe.duration_seconds < 2700 THEN '30-45 min'
            WHEN pe.duration_seconds < 3600 THEN '45-60 min'
            ELSE '>60 min'
        END AS duration_bucket,
        CASE CAST(strftime('%w', pe.publish_date) AS INTEGER)
            WHEN 0 THEN 'Sunday' WHEN 1 THEN 'Monday' WHEN 2 THEN 'Tuesday'
            WHEN 3 THEN 'Wednesday' WHEN 4 THEN 'Thursday'
            WHEN 5 THEN 'Friday' WHEN 6 THEN 'Saturday'
        END AS publish_day,
        COUNT(DISTINCT ps.id) AS total_plays,
        ROUND(AVG(ps.completion_percentage), 1) AS avg_completion_pct,
        COUNT(ai.id) AS total_impressions,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0) * 0.70, 2) AS creator_earnings,
        ROUND((SUM(ai.actual_charge_cpm / 1000.0) * 0.70) / NULLIF(COUNT(DISTINCT ps.id), 0) * 1000, 2) AS rpm
    FROM podcast_episode pe
    JOIN podcast p ON pe.podcast_id = p.id
    JOIN play_session ps ON pe.id = ps.episode_id
    LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
    WHERE p.podcast_name = 'Tech Explained'
    GROUP BY pe.id, duration_bucket, publish_day
)
SELECT
    duration_bucket,
    COUNT(episode_id) AS episodes,
    ROUND(AVG(total_plays), 0) AS avg_plays_per_episode,
    ROUND(AVG(avg_completion_pct), 1) AS avg_completion_pct,
    ROUND(AVG(rpm), 2) AS avg_rpm,
    ROUND(SUM(creator_earnings), 2) AS total_earnings,
    CASE
        WHEN AVG(rpm) >= (SELECT AVG(rpm) FROM episode_analysis) * 1.1 THEN '✓ Strong: keep this duration'
        WHEN AVG(rpm) <= (SELECT AVG(rpm) FROM episode_analysis) * 0.9 THEN '✗ Weak: consider changing'
        ELSE '- Average: leave unchanged'
    END AS recommendation
FROM episode_analysis
GROUP BY duration_bucket
ORDER BY avg_rpm DESC;
```

**Result Interpretation:**
- **30-45 min** typically has the highest RPM — long enough to fit mid-roll without driving listeners away.
- **<20 min** has the highest completion rate but few ad slots.
- **>60 min** completion drops to 60%, with empty slots in the back half.

---

## Query 17: Ad Fatigue Detection

**Business Context:**
The UX team suspects that **certain listeners are being bombarded by the same advertiser too many times**, breeding aversion and triggering compulsive ad-skipping — even churn risk. Example: a listener heard the Geico ad 8 times in two weeks — they may snap. This query identifies these high-risk listeners.

**Business Knowledge:**
- **Ad Fatigue:** The psychological aversion that builds from repeated exposure to the same ad.
- **Frequency Cap:** Limits the number of impressions of a single advertiser to a single listener (industry best practice: 3 per advertiser per week).
- **Churn Risk:** Aversion → stops opening the app → churn.

**Category:** Listener Experience
**Difficulty:** Advanced
**Business Role:** Platform UX

```sql
-- Identify listeners likely experiencing ad fatigue
WITH listener_ad_exposure AS (
    SELECT
        l.id AS listener_id,
        l.listener_uuid,
        a.company_name AS advertiser,
        COUNT(DISTINCT ps.id) AS sessions_with_this_advertiser,
        COUNT(ai.id) AS total_impressions_from_advertiser,
        ROUND(AVG(CASE WHEN ai.was_skipped THEN 1.0 ELSE 0.0 END), 2) AS skip_rate,
        MAX(ai.impression_time) AS last_impression_time,
        ROUND(JULIANDAY('2026-06-21') - JULIANDAY(MAX(ai.impression_time)), 1) AS days_since_last_ad
    FROM listener l
    JOIN play_session ps ON l.id = ps.listener_id
    JOIN ad_impression ai ON ps.id = ai.play_session_id
    JOIN ad_creative acr ON ai.creative_id = acr.id
    JOIN ad_campaign ac ON acr.campaign_id = ac.id
    JOIN advertiser a ON ac.advertiser_id = a.id
    WHERE ai.impression_time >= DATE('2026-06-21', '-14 days')
    GROUP BY l.id, l.listener_uuid, a.company_name
    HAVING total_impressions_from_advertiser >= 5
)
SELECT
    listener_uuid,
    advertiser,
    sessions_with_this_advertiser,
    total_impressions_from_advertiser,
    skip_rate,
    days_since_last_ad,
    CASE
        WHEN total_impressions_from_advertiser >= 12 AND skip_rate >= 0.7 THEN '🚨 Severe: block 30 days'
        WHEN total_impressions_from_advertiser >= 8 AND skip_rate >= 0.6 THEN '🔴 High: cut frequency by 50%'
        WHEN total_impressions_from_advertiser >= 5 AND skip_rate >= 0.5 THEN '🟡 Medium: cut frequency by 25%'
        ELSE '🟢 Normal'
    END AS fatigue_level
FROM listener_ad_exposure
WHERE skip_rate >= 0.5
ORDER BY total_impressions_from_advertiser DESC, skip_rate DESC
LIMIT 100;
```

**Result Interpretation:**
- **Severe cases:** Block that advertiser platform-wide for the listener for 30 days.
- **Platform action:** Global rule — "Max 3 impressions per advertiser per listener per 7 days."

---

## Query 18: Skip Rate Analysis by Creative Attribute

**Business Context:**
The UX team wants to publish a **"creative best practices guide"** for advertisers: does 60s have twice the skip rate of 30s? Do creatives without a CTA get skipped more? Once the data is in, the platform can publish "follow these guidelines and your ads will perform best."

**Business Knowledge:**
- **Creative Best Practices:** Guidelines the platform issues to advertisers on creative production.
- **CTA (Call to Action):** "Visit xxx.com now," "Order today and get $50 off" — these prompts.
- Industry consensus: **30 seconds with a CTA is the all-around optimal format**.

**Category:** Listener Experience
**Difficulty:** Intermediate
**Business Role:** Platform UX

```sql
SELECT
    acr.duration_sec,
    acr.has_call_to_action,
    COUNT(ai.id) AS total_impressions,
    SUM(CASE WHEN ai.was_skipped THEN 1 ELSE 0 END) AS skipped_impressions,
    ROUND(100.0 * SUM(CASE WHEN ai.was_skipped THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS skip_rate_pct,
    SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) AS completed_impressions,
    ROUND(100.0 * SUM(CASE WHEN ai.was_completed THEN 1 ELSE 0 END) / COUNT(ai.id), 1) AS completion_rate_pct,
    ROUND(AVG(ai.ad_duration_played_sec), 1) AS avg_seconds_listened,
    ROUND(AVG(ai.actual_charge_cpm), 2) AS avg_cpm_paid
FROM ad_creative acr
JOIN ad_impression ai ON acr.id = ai.creative_id
GROUP BY acr.duration_sec, acr.has_call_to_action
HAVING total_impressions >= 50
ORDER BY skip_rate_pct ASC;
```

**Result Interpretation:**
- 30s + CTA: skip rate 32-38%, completion rate 65-72% ← **best**.
- 60s no CTA: skip rate 58-68% ← **worst**.

---

## Query 19: Optimal Ad Frequency Recommendation

**Business Context:**
The strategy team has to decide **what to set the frequency cap to**. Is "max 5 ads per hour" too many? Will it drive listeners away? Too few would mean lost revenue? This query finds the inflection point on the "ad frequency → listener engagement" curve.

**Business Knowledge:**
- **Frequency Cap:** Standard industry practice for balancing revenue against experience.
- **Sweet Spot:** The inflection point where marginal revenue gain = marginal experience loss.
- **Diminishing Returns:** Each additional ad's revenue boost shrinks while the experience cost grows.

**Category:** Listener Experience
**Difficulty:** Advanced
**Business Role:** Platform UX

```sql
WITH listener_ad_frequency AS (
    SELECT
        l.id AS listener_id,
        COUNT(ps.id) AS total_sessions,
        COUNT(ai.id) AS total_ads_heard,
        ROUND(COUNT(ai.id) * 1.0 / NULLIF(COUNT(ps.id), 0), 2) AS ads_per_session,
        ROUND(AVG(ps.completion_percentage), 1) AS avg_episode_completion_pct,
        ROUND(AVG(CASE WHEN ai.was_skipped THEN 1.0 ELSE 0.0 END), 2) AS avg_ad_skip_rate,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS revenue_generated
    FROM listener l
    JOIN play_session ps ON l.id = ps.listener_id
    LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
    WHERE ps.session_start_time >= DATE('2026-06-21', '-30 days')
        AND l.is_premium_subscriber = 0
    GROUP BY l.id
    HAVING total_sessions >= 5
)
SELECT
    CASE
        WHEN ads_per_session < 2 THEN '0-2 ads/session'
        WHEN ads_per_session < 3 THEN '2-3 ads/session'
        WHEN ads_per_session < 4 THEN '3-4 ads/session'
        WHEN ads_per_session < 5 THEN '4-5 ads/session'
        ELSE '5+ ads/session'
    END AS frequency_tier,
    COUNT(listener_id) AS listener_count,
    ROUND(AVG(ads_per_session), 2) AS avg_ads_per_session,
    ROUND(AVG(avg_episode_completion_pct), 1) AS avg_completion_pct,
    ROUND(AVG(avg_ad_skip_rate), 2) AS avg_skip_rate,
    ROUND(AVG(revenue_generated), 2) AS avg_revenue_per_listener,
    ROUND(SUM(revenue_generated), 2) AS total_revenue_in_tier
FROM listener_ad_frequency
GROUP BY frequency_tier
ORDER BY avg_ads_per_session;
```

**Result Interpretation:**
- **Sweet spot: 2-4 ads/session** — revenue and experience balanced.
- 5+ ads: revenue rises only marginally while skip rate jumps above 55%.
- **Recommendation:** Cap frequency at 3-3.5 per session.

---

## Query 20: Listener Segment Satisfaction Scoring

**Business Context:**
The retention team needs to identify **which listener cohorts are churning**. If "Tech_Enthusiast" listeners suddenly have falling completion and rising skip rates, that may foreshadow churn. This query computes a "health score" for each segment.

**Business Knowledge:**
- **Composite Score:** Combine multiple metrics with weights into one score for ranking.
- **Cohort Retention:** Look at retention by group, not by individual.

**Category:** Listener Experience
**Difficulty:** Advanced
**Business Role:** Platform UX

```sql
WITH segment_engagement AS (
    SELECT
        ls.segment_name,
        COUNT(DISTINCT l.id) AS listener_count,
        COUNT(DISTINCT ps.id) AS total_sessions,
        ROUND(AVG(ps.completion_percentage), 1) AS avg_completion_pct,
        ROUND(COUNT(DISTINCT ps.id) * 1.0 / NULLIF(COUNT(DISTINCT l.id), 0), 1) AS sessions_per_listener,
        ROUND(AVG(CASE WHEN ai.was_skipped THEN 1.0 ELSE 0.0 END), 2) AS avg_ad_skip_rate,
        ROUND(AVG(l.total_listening_hours), 1) AS avg_listening_hours
    FROM listener_segment ls
    JOIN listener l ON ls.listener_id = l.id
    JOIN play_session ps ON l.id = ps.listener_id
    LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
    WHERE ps.session_start_time >= DATE('2026-06-21', '-30 days')
    GROUP BY ls.segment_name
    HAVING listener_count >= 50
)
SELECT
    segment_name,
    listener_count,
    sessions_per_listener,
    avg_completion_pct,
    avg_ad_skip_rate,
    avg_listening_hours,
    -- Satisfaction score: completion 40% + frequency 30% + ad tolerance 30%
    ROUND(
        (avg_completion_pct / 100.0) * 40 +
        (CASE WHEN sessions_per_listener >= 10 THEN 30
              WHEN sessions_per_listener >= 5 THEN 20
              ELSE 10 END) +
        ((1 - avg_ad_skip_rate) * 30),
    1) AS satisfaction_score,
    CASE
        WHEN (avg_completion_pct / 100.0) * 40 +
             (CASE WHEN sessions_per_listener >= 10 THEN 30 WHEN sessions_per_listener >= 5 THEN 20 ELSE 10 END) +
             ((1 - avg_ad_skip_rate) * 30) >= 75 THEN '🟢 Healthy'
        WHEN (avg_completion_pct / 100.0) * 40 +
             (CASE WHEN sessions_per_listener >= 10 THEN 30 WHEN sessions_per_listener >= 5 THEN 20 ELSE 10 END) +
             ((1 - avg_ad_skip_rate) * 30) >= 60 THEN '🟡 Monitor trend'
        ELSE '🔴 At risk: intervene'
    END AS segment_health
FROM segment_engagement
ORDER BY satisfaction_score DESC;
```

**Result Interpretation:**
- Healthy segments: Tech_Enthusiast, Finance_Savvy.
- At-risk segments: possibly Frequent_Traveler (less business travel) → kick off a dedicated retention campaign.

---

## Query 21: Auction Competition Intensity Heat Map

**Business Context:**
The Market Analyst team wants to visualize **the competition intensity across inventory types**. Tech-category mid-roll averages 8 bidders (brutal); Comedy-category post-roll only 2 (inventory undervalued).

**Business Knowledge:**
- **Seller's Market:** Scarce inventory, platform has the upper hand.
- **Buyer's Market:** Abundant inventory, advertisers have the upper hand.
- **Bid Spread:** Bid dispersion — wide = valuations diverge, auctions are efficient.

**Category:** Auction Dynamics
**Difficulty:** Advanced
**Business Role:** Platform Analyst

```sql
WITH auction_competition AS (
    SELECT
        p.category AS podcast_category,
        ast.slot_type,
        ai.id AS impression_id,
        COUNT(DISTINCT aal.campaign_id) AS bidder_count,
        MAX(aal.bid_cpm) AS highest_bid,
        MIN(aal.bid_cpm) AS lowest_bid,
        MAX(aal.bid_cpm) - MIN(aal.bid_cpm) AS bid_spread
    FROM ad_impression ai
    JOIN ad_auction_log aal ON ai.id = aal.impression_id
    JOIN episode_ad_slot eas ON ai.ad_slot_id = eas.id
    JOIN ad_slot_template ast ON eas.slot_template_id = ast.id
    JOIN play_session ps ON ai.play_session_id = ps.id
    JOIN podcast_episode pe ON ps.episode_id = pe.id
    JOIN podcast p ON pe.podcast_id = p.id
    GROUP BY p.category, ast.slot_type, ai.id
)
SELECT
    podcast_category,
    slot_type,
    COUNT(impression_id) AS total_auctions,
    ROUND(AVG(bidder_count), 1) AS avg_bidders_per_auction,
    ROUND(AVG(highest_bid), 2) AS avg_winning_bid,
    ROUND(AVG(lowest_bid), 2) AS avg_floor_bid,
    ROUND(AVG(bid_spread), 2) AS avg_bid_spread,
    CASE
        WHEN AVG(bidder_count) >= 6 THEN '🔥 Brutal: 6+ bidders (seller''s market)'
        WHEN AVG(bidder_count) >= 4 THEN '🟢 Strong: 4-5 bidders (balanced)'
        WHEN AVG(bidder_count) >= 2 THEN '🟡 Average: 2-3 bidders (buyer''s market)'
        ELSE '❄️ Weak: <2 bidders (inventory undervalued)'
    END AS competition_intensity
FROM auction_competition
GROUP BY podcast_category, slot_type
ORDER BY avg_bidders_per_auction DESC;
```

**Result Interpretation:**
- **Mid-roll** attracts the most bidders (the most sought-after slot by design) → mostly "🔥 Brutal (6+)" or "🟢 Strong"; combined with the highest eCPM, has the most headroom to raise prices.
- **Post-roll** attracts the fewest bidders → mostly "🟡 Average (2-3) buyer's market"; reach is low and sales can recruit DTC newcomers to fill the gap.
- Note: this dataset models bidder count based on slot demand (mid 4-8 / pre 2-6 / post 2-4), so "mid is most contested" and "mid is most valuable" tell a consistent story.

---

## Query 22: Second-Price Auction Mechanism Efficiency Verification

**Business Context:**
The Product team needs to verify **whether there are bugs in the second-price auction code**. In theory, the winner should pay "second-price + $0.01." If the average overcharge is much greater than $0.05, there's a bug overcharging → advertisers will complain.

**Business Knowledge:**
- **Vickrey Auction:** Second-price auction, proposed by 1996 Nobel laureate William Vickrey.
- **Truthful Bidding:** Second-price mechanics let advertisers "bid their true valuation" — since they don't pay more anyway.
- **Efficient Allocation:** Optimal resource allocation — the buyer who values the inventory most actually gets it.

**Category:** Auction Dynamics
**Difficulty:** Intermediate
**Business Role:** Platform Analyst

```sql
WITH auction_pricing AS (
    SELECT
        ai.id AS impression_id,
        MAX(CASE WHEN aal.bid_rank = 1 THEN aal.bid_cpm END) AS first_bid,
        MAX(CASE WHEN aal.bid_rank = 2 THEN aal.bid_cpm END) AS second_bid,
        ai.winning_bid_cpm,
        ai.actual_charge_cpm,
        CASE
            WHEN COUNT(DISTINCT aal.campaign_id) = 1 THEN 'Single_Bidder'
            ELSE 'Multi_Bidder'
        END AS auction_type
    FROM ad_impression ai
    JOIN ad_auction_log aal ON ai.id = aal.impression_id
    GROUP BY ai.id, ai.winning_bid_cpm, ai.actual_charge_cpm
)
SELECT
    auction_type,
    COUNT(impression_id) AS total_auctions,
    ROUND(AVG(first_bid), 2) AS avg_winning_bid,
    ROUND(AVG(second_bid), 2) AS avg_second_bid,
    ROUND(AVG(actual_charge_cpm), 2) AS avg_actual_charge,
    ROUND(AVG(first_bid - actual_charge_cpm), 2) AS avg_winner_savings,
    -- Only compute "overcharge" for multi-bidder auctions; single-bidder has no second price (second_bid is NULL) and isn't judged
    ROUND(AVG(CASE WHEN auction_type = 'Multi_Bidder' THEN actual_charge_cpm - second_bid END), 2) AS avg_overpayment_vs_second,
    ROUND(100.0 * AVG(first_bid - actual_charge_cpm) / NULLIF(AVG(first_bid), 0), 1) AS pct_savings_for_winner,
    CASE
        WHEN auction_type = 'Single_Bidder' THEN '— Single-bidder auction: no second price, overcharge not judged'
        WHEN AVG(actual_charge_cpm - second_bid) BETWEEN 0 AND 0.05 THEN '✓ Healthy: charged per second-price rule'
        WHEN AVG(actual_charge_cpm - second_bid) > 0.05 THEN '✗ Anomaly: overcharging!'
        ELSE '⚠️ Warning: check logic'
    END AS auction_health
FROM auction_pricing
GROUP BY auction_type;
```

**Result Interpretation:**
- Multi-bidder auctions: `avg_overpayment_vs_second` should be $0.01-0.02 (normal).
- Single-bidder auctions: no second price → charged at a 10% discount off the winning bid.

---

## Query 23: Budget Pacing Effectiveness

**Business Context:**
Advertisers use budget pacing to **spend their budget evenly over time**. The platform needs to assess algorithm performance: are any campaigns burning too fast (50% of budget in 10 days)? Or too slow (only 20% after 50 days)?

**Business Knowledge:**
- **Pacing Algorithm:** A core industry algorithm balancing "spend too early and run out" vs. "underspend and waste budget."
- **Pacing Variance:** Actual % spent - % time elapsed. > +15 = burning too fast; < -15 = burning too slow.

**Category:** Auction Dynamics
**Difficulty:** Advanced
**Business Role:** Platform Analyst

```sql
WITH campaign_pacing AS (
    SELECT
        ac.id AS campaign_id,
        ac.campaign_name,
        a.company_name,
        ac.start_date,
        ac.end_date,
        ac.window_budget_usd,
        (JULIANDAY(ac.end_date) - JULIANDAY(ac.start_date) + 1) AS total_days,
        (JULIANDAY('2026-06-21') - JULIANDAY(ac.start_date) + 1) AS days_elapsed,
        ROUND(100.0 * (JULIANDAY('2026-06-21') - JULIANDAY(ac.start_date) + 1) /
            (JULIANDAY(ac.end_date) - JULIANDAY(ac.start_date) + 1), 1) AS pct_time_elapsed,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS spent_to_date,
        -- Use window_budget_usd (window-deployed budget) to get a meaningful burn percentage,
        -- otherwise it's always ≈0% → everything flagged as "burning too slow"
        ROUND(100.0 * SUM(ai.actual_charge_cpm / 1000.0) / ac.window_budget_usd, 1) AS pct_budget_spent
    FROM ad_campaign ac
    JOIN advertiser a ON ac.advertiser_id = a.id
    LEFT JOIN ad_creative acr ON ac.id = acr.campaign_id
    LEFT JOIN ad_impression ai ON acr.id = ai.creative_id
    WHERE ac.start_date <= DATE('2026-06-21')
        AND ac.end_date >= DATE('2026-06-21')
    GROUP BY ac.id, ac.campaign_name, a.company_name, ac.start_date, ac.end_date, ac.window_budget_usd
)
SELECT
    campaign_name,
    company_name,
    total_days AS campaign_duration_days,
    days_elapsed,
    pct_time_elapsed,
    window_budget_usd,
    spent_to_date,
    pct_budget_spent,
    ROUND(pct_budget_spent - pct_time_elapsed, 1) AS pacing_variance,
    CASE
        WHEN pct_budget_spent > pct_time_elapsed + 15 THEN '⚠️ Burning too fast: risk of early exhaustion'
        WHEN pct_budget_spent > pct_time_elapsed + 8 THEN '↑ Slightly fast'
        WHEN pct_budget_spent < pct_time_elapsed - 15 THEN '⚠️ Burning too slow: budget won''t spend down'
        WHEN pct_budget_spent < pct_time_elapsed - 8 THEN '↓ Slightly slow'
        ELSE '✓ Pacing normal'
    END AS pacing_status
FROM campaign_pacing
WHERE days_elapsed >= 3
ORDER BY ABS(pct_budget_spent - pct_time_elapsed) DESC;
```

**Result Interpretation:**
- Burning too fast → reduce bid aggressiveness.
- Burning too slow → raise bids or broaden targeting.

---

## Query 24: Bid Adjustment Elasticity Analysis

**Business Context:**
Adobe wants to run a bid adjustment experiment: **raise bid from $20 to $24 (+20%) — how many more auctions does that win?** This query plots the "bid → win rate" elasticity curve.

**Business Knowledge:**
- **Elasticity:** Economics term — % change in output / % change in input.
- **Marginal Win Rate:** The additional win rate gained per $1 added to the bid.
- **Diminishing Returns:** Beyond a point, adding more money buys very little additional win rate.

**Category:** Auction Dynamics
**Difficulty:** Advanced
**Business Role:** Platform Analyst

```sql
WITH bid_performance_buckets AS (
    SELECT
        ac.advertiser_id,
        a.company_name,
        aal.campaign_id,
        CASE
            WHEN aal.bid_cpm < 15 THEN '$0-15'
            WHEN aal.bid_cpm < 20 THEN '$15-20'
            WHEN aal.bid_cpm < 25 THEN '$20-25'
            WHEN aal.bid_cpm < 30 THEN '$25-30'
            ELSE '$30+'
        END AS bid_bucket,
        ROUND(AVG(aal.bid_cpm), 2) AS avg_bid_in_bucket,
        COUNT(*) AS total_bids,
        SUM(CASE WHEN aal.won_auction THEN 1 ELSE 0 END) AS auctions_won,
        ROUND(100.0 * SUM(CASE WHEN aal.won_auction THEN 1 ELSE 0 END) / COUNT(*), 1) AS win_rate_pct
    FROM ad_auction_log aal
    JOIN ad_campaign ac ON aal.campaign_id = ac.id
    JOIN advertiser a ON ac.advertiser_id = a.id
    WHERE a.company_name = 'Adobe'
    GROUP BY ac.advertiser_id, a.company_name, aal.campaign_id, bid_bucket
)
SELECT
    company_name,
    bid_bucket,
    avg_bid_in_bucket,
    total_bids,
    auctions_won,
    win_rate_pct,
    LAG(win_rate_pct) OVER (ORDER BY avg_bid_in_bucket) AS prev_bucket_win_rate,
    ROUND(win_rate_pct - LAG(win_rate_pct) OVER (ORDER BY avg_bid_in_bucket), 1) AS win_rate_gain,
    ROUND((avg_bid_in_bucket - LAG(avg_bid_in_bucket) OVER (ORDER BY avg_bid_in_bucket)), 2) AS bid_increase,
    ROUND((win_rate_pct - LAG(win_rate_pct) OVER (ORDER BY avg_bid_in_bucket)) /
        NULLIF((avg_bid_in_bucket - LAG(avg_bid_in_bucket) OVER (ORDER BY avg_bid_in_bucket)), 0), 2) AS win_rate_elasticity
FROM bid_performance_buckets
ORDER BY avg_bid_in_bucket;
```

**Result Interpretation:**
- The most elastic band (~$22-24) = the most efficient bid-up zone.
- Beyond $28, elasticity drops sharply → adding more money has little effect.

---

## Query 25: Emerging Advertiser Industry Trends

**Business Context:**
The Sales Strategy team needs to find **the next wave of advertiser industries to prioritize**. Which industry's spend is climbing fast MoM (Month-over-Month)? Which is declining? This query identifies fast-growing verticals.
(Note: real businesses often look at QoQ (quarter-over-quarter), but this dataset only spans 60 days, so MoM is the only option — the methodology is identical.)

**Business Knowledge:**
- **MoM (Month-over-Month):** Sequential — this month vs. last month. (When the data window is large enough, swap in QoQ.)
- **Vertical:** The industry segment the advertiser belongs to.
- **Sales Resource Allocation:** Sales reps shifted toward high-growth verticals.

**Category:** Strategic Insights
**Difficulty:** Intermediate
**Business Role:** Platform Strategy

```sql
-- Note: this dataset spans only 60 days (across ~3 calendar months), so QoQ would all fall in the same quarter
-- → LAG returns NULL for all. Switched to **MoM**, which yields 2-3 comparison points in this 60-day window.
WITH monthly_spend AS (
    SELECT
        a.industry_vertical,
        DATE(ai.impression_time, 'start of month') AS month,
        ROUND(SUM(ai.actual_charge_cpm / 1000.0), 2) AS total_spend,
        COUNT(DISTINCT ac.advertiser_id) AS active_advertisers,
        COUNT(ai.id) AS total_impressions
    FROM ad_impression ai
    JOIN ad_creative acr ON ai.creative_id = acr.id
    JOIN ad_campaign ac ON acr.campaign_id = ac.id
    JOIN advertiser a ON ac.advertiser_id = a.id
    GROUP BY a.industry_vertical, month
)
SELECT
    industry_vertical,
    month AS current_month,
    total_spend AS current_month_spend,
    active_advertisers,
    LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month) AS prev_month_spend,
    ROUND(total_spend - LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month), 2) AS spend_change,
    ROUND(100.0 * (total_spend - LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month)) /
        NULLIF(LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month), 0), 1) AS growth_rate_pct,
    CASE
        WHEN 100.0 * (total_spend - LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month)) /
            NULLIF(LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month), 0) >= 50 THEN '🚀 Breakout: prioritize expansion'
        WHEN 100.0 * (total_spend - LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month)) /
            NULLIF(LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month), 0) >= 20 THEN '📈 High growth: add investment'
        WHEN 100.0 * (total_spend - LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month)) /
            NULLIF(LAG(total_spend) OVER (PARTITION BY industry_vertical ORDER BY month), 0) <= -20 THEN '📉 Declining: post-mortem'
        ELSE '➡️ Stable'
    END AS trend_status
FROM monthly_spend
WHERE month >= DATE('2026-06-21', '-6 months')
ORDER BY month DESC, growth_rate_pct DESC;
```

**Result Interpretation:**
- SaaS / FinTech typically 40-80% growth.
- AI Tools / Web3 and other emerging verticals may show 150%+.
- Declining verticals — distinguish macro factors (the entire industry is down) vs. platform-specific issues (a competitor took share).

---

## Query 26: Show Category Growth Forecast

**Business Context:**
The Content Partnerships team has to forecast **which show categories to sign next year**. Is Tech saturated? Is Mental Health the new blue ocean? This query projects 6-month-forward revenue levels based on historical trends.

**Business Knowledge:**
- **Compound Growth:** MoM × 6 rather than simple linear extrapolation.
- **Creator Recruitment:** The content BD team's "signing list" determines what the platform looks like 2 years from now.

**Category:** Strategic Insights
**Difficulty:** Advanced
**Business Role:** Platform Strategy

```sql
WITH monthly_category_revenue AS (
    SELECT
        p.category,
        DATE(rs.settlement_date, 'start of month') AS month,
        COUNT(DISTINCT p.id) AS podcast_count,
        SUM(rs.total_impressions) AS total_impressions,
        ROUND(SUM(rs.total_revenue_usd), 2) AS total_revenue,
        ROUND(AVG(rs.avg_cpm), 2) AS avg_cpm,
        ROUND(AVG(rs.fill_rate), 3) AS avg_fill_rate
    FROM revenue_settlement rs
    JOIN podcast p ON rs.podcast_id = p.id
    GROUP BY p.category, month
)
SELECT
    category,
    podcast_count,
    month AS latest_month,
    total_revenue AS current_month_revenue,
    LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month) AS prev_month_revenue,
    LAG(total_revenue, 2) OVER (PARTITION BY category ORDER BY month) AS two_months_ago_revenue,
    ROUND(100.0 * (total_revenue - LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month)) /
        NULLIF(LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month), 0), 1) AS mom_growth_pct,
    ROUND(AVG(100.0 * (total_revenue - LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month)) /
        NULLIF(LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month), 0))
        OVER (PARTITION BY category ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS three_month_avg_growth_pct,
    CASE
        WHEN AVG(100.0 * (total_revenue - LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month)) /
            NULLIF(LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month), 0))
            OVER (PARTITION BY category ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) >= 10 THEN '🎯 High priority: prioritize expansion'
        WHEN AVG(100.0 * (total_revenue - LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month)) /
            NULLIF(LAG(total_revenue, 1) OVER (PARTITION BY category ORDER BY month), 0))
            OVER (PARTITION BY category ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) >= 5 THEN '✓ Medium priority: maintain pipeline'
        ELSE '➡️ Stable: opportunistic signing'
    END AS recruitment_strategy
FROM monthly_category_revenue
WHERE month >= DATE('2026-06-21', '-6 months')
ORDER BY three_month_avg_growth_pct DESC;
```

**Result Interpretation:**
- High-growth categories: Tech / Finance 12-18% MoM → invest heavily in signing top shows.
- Mature categories: News 3-5% → no proactive push.

---

## Query 27: Listener Behavior Shift Detection

**Business Context:**
The Product Strategy team needs **early warning** of listener behavior shifts. Example: accelerated playback share suddenly rises 10pp → listeners want speed → should we build "auto-acceleration"? Smart speaker share rises → prioritize voice UX optimization.

**Business Knowledge:**
- **Behavior Shift Detection:** Statistical methods to detect significant KPI movements.
- **Product Roadmap Implications:** These shifts directly drive next quarter's product direction.

**Category:** Strategic Insights
**Difficulty:** Advanced
**Business Role:** Platform Strategy

```sql
WITH behavior_trends AS (
    SELECT
        DATE(ps.session_start_time, 'start of month') AS month,
        COUNT(DISTINCT ps.id) AS total_sessions,
        ROUND(AVG(ps.completion_percentage), 1) AS avg_completion_pct,
        ROUND(100.0 * SUM(CASE WHEN ps.playback_speed > 1.0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_accelerated_playback,
        ROUND(100.0 * SUM(CASE WHEN ps.device_type = 'mobile' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_mobile,
        ROUND(100.0 * SUM(CASE WHEN ps.device_type = 'smart_speaker' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_smart_speaker,
        ROUND(100.0 * SUM(CASE WHEN ps.device_type = 'desktop' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_desktop,
        ROUND(AVG(CASE WHEN ai.was_skipped THEN 1.0 ELSE 0.0 END), 2) AS avg_ad_skip_rate
    FROM play_session ps
    LEFT JOIN ad_impression ai ON ps.id = ai.play_session_id
    WHERE ps.session_start_time >= DATE('2026-06-21', '-6 months')
    GROUP BY month
)
SELECT
    month,
    total_sessions,
    avg_completion_pct,
    LAG(avg_completion_pct) OVER (ORDER BY month) AS prev_month_completion,
    ROUND(avg_completion_pct - LAG(avg_completion_pct) OVER (ORDER BY month), 1) AS completion_change,
    pct_accelerated_playback,
    LAG(pct_accelerated_playback) OVER (ORDER BY month) AS prev_month_accelerated,
    ROUND(pct_accelerated_playback - LAG(pct_accelerated_playback) OVER (ORDER BY month), 1) AS accelerated_change,
    pct_mobile,
    pct_smart_speaker,
    pct_desktop,
    avg_ad_skip_rate,
    CASE
        WHEN ABS(avg_completion_pct - LAG(avg_completion_pct) OVER (ORDER BY month)) >= 5 THEN '⚠️ Alert: completion rate shifted significantly'
        WHEN ABS(pct_accelerated_playback - LAG(pct_accelerated_playback) OVER (ORDER BY month)) >= 8 THEN '⚠️ Alert: accelerated-playback behavior shifted'
        WHEN ABS(avg_ad_skip_rate - LAG(avg_ad_skip_rate) OVER (ORDER BY month)) >= 0.1 THEN '⚠️ Alert: ad tolerance shifted'
        ELSE '✓ Stable'
    END AS behavior_alert
FROM behavior_trends
ORDER BY month DESC;
```

**Result Interpretation:**
- Accelerated playback 28% → 38% (+10pp) → Product should consider auto-acceleration features.
- Smart speakers 18% → 26% → voice UX optimization moves up in priority.
- Skip rate 0.42 → 0.53 (+11pp) → platform-wide ad fatigue → emergency frequency reduction.

---

# Summary: Core Mental Models the Intern Should Master

After reading these 27 queries, you should have internalized:

### 1. The three-sided interest asymmetry

| Role | Wants | Fears |
|------|------|--------|
| Platform | Big revenue | Listener churn, advertiser pullback |
| Advertiser | High conversion / low CPA | Money spent, no results |
| Host | High RPM | Platform taking too much, listeners leaving |
| Listener | No ads / good experience | Annoying / repetitive ads |

### 2. Core trade-offs that never go away

- **Fill rate vs. price:** Sell out and you've priced too low; don't sell out and inventory is wasted.
- **Ad frequency vs. listener experience:** More ads = more revenue; too many = more skips.
- **Precise targeting vs. reach:** Too narrow and budget can't be spent; too broad and money is wasted.

### 3. The three basic moves of data analysis

1. **Diagnose** — What's the current state? Q1, Q2, Q4.
2. **Benchmark** — How do we compare to peers? Q13.
3. **Forecast** — Where are things heading? Q15, Q26.

### 4. Technical language vs. business language

| Technical | Business (how to phrase it for a PM / boss) |
|---------|--------------------------------------|
| "avg_realized_cpm is 50% above base_cpm_rate" | "The market is willing to pay far above the floor for this slot — recommend raising prices by 30%" |
| "fill_rate is 65%" | "1/3 of early-morning slots go unsold — we're losing $X thousand per day" |
| "win_rate_elasticity = 4.6 at $20" | "At a $20 bid, each additional $1 wins us 4.6% more auctions" |

---

**Version:** v1.0
**Last updated:** 2026-06-21

> 💡 **Next steps:** Treat this document as a dictionary you reference repeatedly. Every time you complete an ad-hoc data request, come back and look at a similar query — **reuse + adapt** is 10× faster than writing from scratch.
