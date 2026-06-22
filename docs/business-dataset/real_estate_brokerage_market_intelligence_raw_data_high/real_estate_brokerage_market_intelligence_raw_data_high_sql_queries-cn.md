# Crestline 房地产经纪 — 市场情报原始数据：SQL 查询参考

## 概览

本文档提供 **20 条业务导向的 SQL 查询**，针对 `real_estate_brokerage_market_intelligence_raw_data_high` 数据集（23 张表、~328K 行）设计。每条查询回答一个 Crestline Realty stakeholder（高管、经理、分析师、agent、运营）会真实问出来的现实问题。所有查询都直接在 SQLite 数据库上跑得通，同时作为数据集分析保真度的**验收测试**。

**关于日期**：所有时间窗口查询使用字面量 `'2026-06-05'`（数据集的有效"当前日期"）而不是 `date('now')`，这样无论何时运行结果都可重现。在 Redshift/Postgres 上把日期换成 `current_date - interval '12 months'` 即可。

---

## 查询索引

| # | 标题 | 业务角色 | 类别 | 难度 |
|---|-------|---------------|----------|------------|
| 1 | 按 market 的月度成交量 | 高管 | 聚合 | Basic |
| 2 | 按 ZIP × 房型的中位成交价 | 分析师 | 窗口函数 | Intermediate |
| 3 | GCI 前 10 名 Agent（trailing 12 个月） | 经理 | Join + 聚合 | Basic |
| 4 | 按市场温度的 Days-on-Market 分布 | 分析师 | 聚合 | Basic |
| 5 | 需要关注的陈旧 Active Listings | 运营 | 过滤 + 日期 | Intermediate |
| 6 | 销量同比变化 | 高管 | 窗口函数 | Intermediate |
| 7 | Agent 活动到成交率漏斗 | 经理 | CTE + Join | Advanced |
| 8 | 买方-Listing 匹配候选 | 运营 | Join + 过滤 | Intermediate |
| 9 | 按 market 的 Sale-to-List 比率趋势 | 分析师 | 日期聚合 | Intermediate |
| 10 | Office 业绩计分卡 | 经理 | 多 Join 聚合 | Intermediate |
| 11 | 降价次数最多的 Listings | 分析师 | 子查询 | Intermediate |
| 12 | 抵押贷款利率 vs 成交量相关性 | 分析师 | 跨域 Join | Advanced |
| 13 | 销售管道按 Stage 的速率 | 经理 | 聚合 | Basic |
| 14 | 失单原因分析 | 经理 | 聚合 + 过滤 | Basic |
| 15 | Agent 资历 vs 佣金收入 | 分析师 | CTE + 日期计算 | Advanced |
| 16 | 重复 Contact 检测 | 运营 | 自连接 + GROUP BY | Intermediate |
| 17 | 成交价高于 Zillow ZHVI 的房产 | 分析师 | 跨域 Join | Advanced |
| 18 | 未来 30 天佣金 Payout 预测 | 财务 | 过滤 + 聚合 | Basic |
| 19 | 在售 Listing 的买方需求压力 | 运营 | Join + 聚合 | Intermediate |
| 20 | Crestline 按 Zip 的市场份额趋势 | 高管 | 窗口函数 | Advanced |

---

## 查询详情

### Query 1：按 Market 的月度成交量

**业务背景：**
Sarah Mitchell（运营 VP）每周领导层会议都用同一张图开场：在 Crestline 跟踪的 MLS 市场，过去 12 个月每月成交多少套房子，按 market 拆分？"2024 比 2023 跌 28%"的叙事就是从这条查询里来的，也是新 Market Pulse dashboard 必须最先做对的事。如果这个数错了，其他分析都没意义。

**类别：** 聚合
**难度：** Basic
**业务角色：** 高管

```sql
SELECT
    m.market_code,
    strftime('%Y-%m', s.CLOSE_DT) AS year_month,
    COUNT(*) AS sold_count,
    ROUND(SUM(s.SALE_PRICE) / 1e6, 1) AS gtv_millions
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN geo_city ci ON z.city_id = ci.city_id
JOIN geo_county co ON ci.county_id = co.county_id
JOIN geo_market m ON co.market_id = m.market_id
WHERE s.CLOSE_DT >= date('2025-07-01')
GROUP BY m.market_code, year_month
ORDER BY year_month, m.market_code;
```

**预期结果：**
~36 行（12 月 × 3 market）。Bay Area GTV 最高，PNW 最低。2025-26 相对 2024 谷底应有小幅回升。用于驱动高管头部 KPI。

---

### Query 2：按 ZIP × 房型的中位成交价

**业务背景：**
"94102 三居室 condo 这季度中位价多少？" — 这是 agent 问得最多的问题。Emily Zhang 的分析师团队目前靠 ad-hoc notebook 回答。Market Pulse dashboard 的下钻视图需要对每个 ZIP × property-type 单元格都算这个数，NL Query 层在 agent 输入自然语言版本时也得能产出等价 SQL。

**类别：** 窗口函数
**难度：** Intermediate
**业务角色：** 分析师

```sql
WITH ranked AS (
    SELECT
        z.zip5,
        p.PROPERTY_TYPE,
        s.SALE_PRICE,
        ROW_NUMBER() OVER (PARTITION BY z.zip5, p.PROPERTY_TYPE ORDER BY s.SALE_PRICE) AS rn,
        COUNT(*) OVER (PARTITION BY z.zip5, p.PROPERTY_TYPE) AS cnt
    FROM mls_sold_transaction s
    JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE s.CLOSE_DT >= date('2026-01-01')
      AND s.CLOSE_DT <  date('2026-07-01')
)
SELECT zip5, PROPERTY_TYPE, SALE_PRICE AS median_price, cnt AS n_sold
FROM ranked
WHERE rn = (cnt + 1) / 2
ORDER BY zip5, PROPERTY_TYPE;
```

**预期结果：**
~180 行（60 zip × 约 3 个数据足够的房型）。每个单元格显示中位成交价 + 样本数。`n_sold < 5` 的单元格在 dashboard 上应标记为低置信度。

---

### Query 3：GCI 前 10 名 Agent（Trailing 12 个月）

**业务背景：**
Rachel Torres（Bay Area Regional Manager）季度跑一次"总裁俱乐部"排名。Agent Scorecard dashboard 必须能呈现过去 12 个月的 top earners — Crestline 给公司 top 10 发奖金，这个名单直接驱动薪酬。这条查询也嵌入了自动化的周报，发给所有 manager。

**类别：** Join + 聚合
**难度：** Basic
**业务角色：** 经理

```sql
SELECT
    a.Id              AS agent_id,
    a.First_Name__c || ' ' || a.Last_Name__c AS agent_name,
    a.Tier__c,
    o.Name            AS office,
    COUNT(DISTINCT cs.Transaction_Id__c) AS deal_count,
    ROUND(SUM(cs.Agent_Take__c), 0)      AS gci_usd
FROM crm_commission_split cs
JOIN crm_agent a ON cs.Agent_Id__c = a.Id
JOIN crm_office o ON a.Office_Id__c = o.Id
WHERE cs.Payout_Date__c >= date('2026-06-05', '-12 months')
GROUP BY a.Id
ORDER BY gci_usd DESC
LIMIT 10;
```

**预期结果：**
10 行，全部（或几乎全部）SENIOR 等级、入职日 2018-2020（tenure-weighted Pareto 的效果）。大致范围：单一 top earner $1.4M-$2.2M；其余 $250K-$900K。查询依赖 `crm_commission_split`（其 `Agent_Id__c` 设置为每笔交易的 opportunity owner）与 `crm_agent`、`crm_office` 关联。注意：**本查询过滤的是过去 12 个月**；如果想要每个 agent 全期累计 GCI，看 Query 15（数值是这里的 ~3-4 倍，因为窗口覆盖 3.4 年）。

---

### Query 4：按市场温度的 Days-on-Market 分布

**业务背景：**
竞争力定位 AI agent（Module 4）需要按市场温度校准 DOM baseline 来标记陈旧 listing。这条查询给 John Doe 提供分布，AI agent 的"stale listing"阈值（DOM > 中位数 × 1.5）就是基于此计算的。同时也是数据质量冒烟测试：HOT zip 的 DOM 必须比 COOL zip 短。

**类别：** 聚合
**难度：** Basic
**业务角色：** 分析师

```sql
SELECT
    z.temperature,
    COUNT(*)                       AS n_sold,
    ROUND(AVG(l.DOM), 1)           AS avg_dom,
    MIN(l.DOM)                     AS min_dom,
    MAX(l.DOM)                     AS max_dom
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
WHERE l.STATUS_CD = 'SLD'
GROUP BY z.temperature
ORDER BY avg_dom;
```

**预期结果：**
3 行。HOT zip 平均 DOM ~13 天，STABLE ~41，COOL ~87。如果顺序错了，说明数据生成器漂移了。

---

### Query 5：需要关注的陈旧 Active Listings

**业务背景：**
Rachel Torres 每天早上问："我手下 agent 哪些 active listing 在市场上挂太久了？" Market Pulse dashboard 的"Stale Listings" widget 显示这个列表，按"相对 zip 中位 DOM 超出多少"排序。名字反复出现在这个列表上的 agent 会被 Slack 提醒考虑降价或重新营销。

**类别：** 过滤 + 日期算术
**难度：** Intermediate
**业务角色：** 运营

```sql
WITH zip_median_dom AS (
    SELECT
        z.zip_id,
        ROUND(AVG(l.DOM), 0) AS median_dom_proxy
    FROM mls_listing l
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE l.STATUS_CD = 'SLD'
    GROUP BY z.zip_id
)
SELECT
    l.MLS_NUMBER,
    p.STREET_NUM || ' ' || p.STREET_NAME AS address,
    p.CITY,
    z.zip5,
    l.LIST_PRICE,
    CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) AS days_active,
    zmd.median_dom_proxy
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN zip_median_dom zmd ON z.zip_id = zmd.zip_id
WHERE l.STATUS_CD = 'ACT'
  AND CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) > zmd.median_dom_proxy * 1.5
ORDER BY days_active DESC
LIMIT 25;
```

**预期结果：**
~10-30 个陈旧 listing，集中在 COOL zip。名字反复出现的 agent 标记为需要培训。

---

### Query 6：销量同比变化

**业务背景：**
董事会季度投资人 deck 总用这张图开场：每个 market YoY 趋势如何？这条查询计算图表的底层数据。Crestline 的叙事 — 2024 跌 22-28% 然后复苏 — 必须能从这条查询精确重现，让领导层和投资人看到一致的数字。

**类别：** 窗口函数
**难度：** Intermediate
**业务角色：** 高管

```sql
WITH yearly AS (
    SELECT
        m.market_code,
        CAST(strftime('%Y', s.CLOSE_DT) AS INTEGER) AS year,
        COUNT(*) AS sold_count,
        ROUND(SUM(s.SALE_PRICE) / 1e6, 1) AS gtv_millions
    FROM mls_sold_transaction s
    JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    JOIN geo_city ci ON z.city_id = ci.city_id
    JOIN geo_county co ON ci.county_id = co.county_id
    JOIN geo_market m ON co.market_id = m.market_id
    GROUP BY m.market_code, year
)
SELECT
    market_code,
    year,
    sold_count,
    LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year) AS prior_year,
    ROUND(100.0 * (sold_count - LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year))
          / LAG(sold_count) OVER (PARTITION BY market_code ORDER BY year), 1) AS yoy_pct
FROM yearly
ORDER BY market_code, year;
```

**预期结果：**
12 行（3 market × 4 年）。2024 在所有 market 应显示 -22% 到 -28%。2025 应显示部分复苏。

---

### Query 7：Agent 活动到成交率漏斗

**业务背景：**
Marcus Rivera（Tech Lead）怀疑有些资深 agent 成交多不是因为他们 close 得更好，而是因为他们的外联次数多 5 倍。这条查询计算 per-agent 漏斗：activities → opportunities → closed wons，让 manager 判断 agent 的生产力问题是在漏斗顶端（活动量）还是底端（转化率）。用在 1-on-1 上。

**类别：** CTE + 多 Join
**难度：** Advanced
**业务角色：** 经理

```sql
WITH activity_stats AS (
    SELECT Agent_Id__c, COUNT(*) AS n_activities
    FROM crm_agent_activity
    WHERE Activity_Date__c >= date('2026-06-05', '-12 months')
    GROUP BY Agent_Id__c
),
opp_stats AS (
    SELECT Owner_Agent_Id__c AS agent_id,
           COUNT(*) AS n_opps,
           SUM(CASE WHEN StageName = 'Closed Won' THEN 1 ELSE 0 END) AS n_won
    FROM crm_opportunity
    WHERE CreatedDate >= date('2026-06-05', '-12 months')
    GROUP BY Owner_Agent_Id__c
)
SELECT
    a.First_Name__c || ' ' || a.Last_Name__c AS agent_name,
    a.Tier__c,
    COALESCE(act.n_activities, 0) AS activities_12m,
    COALESCE(o.n_opps, 0)         AS opportunities_12m,
    COALESCE(o.n_won, 0)          AS closed_won_12m,
    CASE WHEN o.n_opps > 0
         THEN ROUND(100.0 * o.n_won / o.n_opps, 1)
         ELSE NULL END AS close_rate_pct
FROM crm_agent a
LEFT JOIN activity_stats act ON a.Id = act.Agent_Id__c
LEFT JOIN opp_stats o ON a.Id = o.agent_id
WHERE a.IsActive__c = 1
ORDER BY closed_won_12m IS NULL, closed_won_12m DESC
LIMIT 20;
```

**预期结果：**
20 个 active agent 的完整漏斗。Top performer 应同时展示高活动量 AND 高成交率；中等 tier 通常活动量还可以但成交率较低。

---

### Query 8：买方-Listing 匹配候选

**业务背景：**
房源-客户匹配功能（Module 3 REQ-12）在 embedding-based recommender 构建之前需要一个仅靠 SQL 的快速基线。对每个有偏好的 active 买家，找符合的 listing：价格范围、卧室数、偏好 ZIP。这条查询也成为 Streamlit recommender 的测试 fixture — 其结果是 embedding 模型必须重现的"显然正确"的匹配。

**类别：** Join + 过滤
**难度：** Intermediate
**业务角色：** 运营

```sql
SELECT
    c.Id              AS contact_id,
    c.FirstName || ' ' || c.LastName AS buyer_name,
    c.Preferred_Min_Price__c,
    c.Preferred_Max_Price__c,
    c.Preferred_Bed_Count__c,
    c.Preferred_Zip__c,
    l.MLS_NUMBER,
    l.LIST_PRICE,
    p.BED_COUNT,
    p.ZIP
FROM crm_contact c
JOIN mls_property p
  ON p.ZIP = c.Preferred_Zip__c
 AND p.BED_COUNT = c.Preferred_Bed_Count__c
JOIN mls_listing l
  ON l.PROPERTY_ID = p.PROPERTY_ID
 AND l.STATUS_CD = 'ACT'
 AND l.LIST_PRICE BETWEEN c.Preferred_Min_Price__c AND c.Preferred_Max_Price__c
WHERE c.Contact_Type__c IN ('Buyer', 'Both')
  AND c.Preferred_Min_Price__c IS NOT NULL
ORDER BY c.Id, l.LIST_PRICE
LIMIT 50;
```

**预期结果：**
买家-listing 配对列表，每条都满足所有标准。大部分买家有 0-3 个匹配；少数有很多。Recommender 用这些作为"必须包含"集合。

---

### Query 9：按 Market 的 Sale-to-List 比率趋势（季度）

**业务背景：**
SLR 是市场升温/降温的最佳前瞻指标。SLR 涨到 1.0 以上时正在出现 bidding war；跌到 0.97 以下时卖家在让步。竞争力定位 AI agent 把每个 market 的 SLR 趋势作为关键输入之一。这条查询也喂给 Market Pulse dashboard 的"市场温度"仪表。

**类别：** 日期聚合
**难度：** Intermediate
**业务角色：** 分析师

```sql
SELECT
    m.market_code,
    strftime('%Y', s.CLOSE_DT) || '-Q' || ((CAST(strftime('%m', s.CLOSE_DT) AS INTEGER) + 2) / 3) AS quarter,
    COUNT(*) AS n_sold,
    ROUND(AVG(s.LIST_TO_SALE_RATIO), 4) AS avg_slr
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN geo_city ci ON z.city_id = ci.city_id
JOIN geo_county co ON ci.county_id = co.county_id
JOIN geo_market m ON co.market_id = m.market_id
GROUP BY m.market_code, quarter
ORDER BY m.market_code, quarter;
```

**预期结果：**
~42 行（3 market × 14 季度）。Bay Area 应持续是最高 SLR（竞争最激烈）。所有 market 应在 1.00 附近波动，季度变化幅度 ~3-4 分。

---

### Query 10：Office 业绩计分卡

**业务背景：**
每个月末，Sarah Mitchell 要看 office-by-office 计分卡：每个办公室的 agent 数、成交数、GCI、平均成交价。驱动扩张决策（要不要在 Bellevue 再开一家？）和人员规划。目前由 Emily 手工出，这条查询是替代她 Excel 的真相来源。

**类别：** 多 Join 聚合
**难度：** Intermediate
**业务角色：** 经理

```sql
SELECT
    o.Name AS office,
    COUNT(DISTINCT a.Id) AS agent_count,
    COUNT(DISTINCT cs.Transaction_Id__c) AS deal_count,
    ROUND(SUM(cs.Agent_Take__c + cs.Company_Take__c) / 1e6, 2) AS gross_commission_millions,
    ROUND(AVG(t.Sale_Price__c) / 1000, 0) AS avg_sale_price_k
FROM crm_office o
LEFT JOIN crm_agent a ON a.Office_Id__c = o.Id AND a.IsActive__c = 1
LEFT JOIN crm_commission_split cs ON cs.Agent_Id__c = a.Id
    AND cs.Payout_Date__c >= date('2026-06-05', '-12 months')
LEFT JOIN crm_transaction t ON cs.Transaction_Id__c = t.Id
GROUP BY o.Id
ORDER BY gross_commission_millions IS NULL, gross_commission_millions DESC;
```

**预期结果：**
8 行（每办公室一行）。Bay Area office 因价格点更高通常 GCI 领先。查询揭露哪些 office 相对其 agent 数表现超预期。

---

### Query 11：降价次数最多的 Listings

**业务背景：**
降价 3 次以上的 listing 是初始定价错误的强信号。Emily 想知道哪些 Crestline-listed 房产反复出现这种情况，以便复盘背后的定价方法论。这也喂给 AI agent 的"overpriced 检测器"（Module 4 REQ-13）。

**类别：** 子查询
**难度：** Intermediate
**业务角色：** 分析师

```sql
SELECT
    l.MLS_NUMBER,
    l.LIST_PRICE AS original_price,
    (SELECT COUNT(*) FROM mls_listing_event_history h
     WHERE h.LISTING_ID = l.LISTING_ID AND h.EVENT_TYPE = 'PRICE_CHANGE') AS n_reductions,
    l.STATUS_CD,
    l.DOM
FROM mls_listing l
WHERE (SELECT COUNT(*) FROM mls_listing_event_history h
       WHERE h.LISTING_ID = l.LISTING_ID AND h.EVENT_TYPE = 'PRICE_CHANGE') >= 3
ORDER BY n_reductions DESC, l.DOM DESC
LIMIT 20;
```

**预期结果：**
~20 个降价 3 次的 listing（生成器最大值）。大部分应同时有较高 DOM，确认"反复降价"与"卖得慢"之间的相关性。

---

### Query 12：抵押贷款利率 vs 销售量相关性

**业务背景：**
CEO 那句"高利率杀死了 2024 的交易量"需要证据。这条查询按月把 Freddie Mac 抵押数据与成交量 join 起来，让分析师可视化检查反向关系。也是一个跨域完整性检查，验证生成器里嵌入的宏观叙事确实反映在数据里。

**类别：** 跨域 Join + CTE
**难度：** Advanced
**业务角色：** 分析师

```sql
WITH monthly_sold AS (
    SELECT
        strftime('%Y-%m', CLOSE_DT) AS year_month,
        COUNT(*) AS sold_count
    FROM mls_sold_transaction
    GROUP BY year_month
),
monthly_rate AS (
    SELECT
        strftime('%Y-%m', Week_End_Date) AS year_month,
        AVG(Rate_30Y_Fixed) AS avg_rate
    FROM ext_freddie_mac_mortgage_rate
    GROUP BY year_month
)
SELECT
    s.year_month,
    s.sold_count,
    ROUND(r.avg_rate, 3) AS avg_30y_rate
FROM monthly_sold s
JOIN monthly_rate r ON s.year_month = r.year_month
ORDER BY s.year_month;
```

**预期结果：**
~42 个月度行。可视化为双轴线图：利率上升进入 2023 末期，成交量在 2024 下沉。

---

### Query 13：销售管道按 Stage 的速率

**业务背景：**
Rachel Torres 想知道机会卡在哪里。统计每个管道 stage 当前有多少机会能暴露瓶颈 — 比如太多"Under Contract"但成交少，意味着 deal 被 inspection 问题搞砸了，促使 manager 干预。在 Agent Scorecard 上以漏斗图形式呈现。

**类别：** 聚合
**难度：** Basic
**业务角色：** 经理

```sql
SELECT
    StageName,
    COUNT(*)                  AS opp_count,
    ROUND(AVG(Amount) / 1000, 0) AS avg_amount_k,
    ROUND(SUM(Amount) / 1e6, 1)  AS total_pipeline_millions
FROM crm_opportunity
WHERE CreatedDate >= date('2026-06-05', '-6 months')
GROUP BY StageName
ORDER BY
    CASE StageName
        WHEN 'Lead' THEN 1 WHEN 'Qualified' THEN 2 WHEN 'Showing' THEN 3
        WHEN 'Offer' THEN 4 WHEN 'Under Contract' THEN 5
        WHEN 'Closed Won' THEN 6 WHEN 'Closed Lost' THEN 7
    END;
```

**预期结果：**
7 行按管道顺序。漏斗从 Lead → Closed Won 如预期收窄。

---

### Query 14：失单原因分析

**业务背景：**
我们为什么在丢 deal？Sarah 想要 lost opportunity 的 top 原因，让公司系统性解决每一个（比如"被竞品赢走"占多数 = 市场定位问题；"贷款下不来"占多数 = 合作银行问题）。

**类别：** 聚合 + 过滤
**难度：** Basic
**业务角色：** 经理

```sql
SELECT
    Lost_Reason__c,
    COUNT(*) AS lost_count,
    ROUND(AVG(Amount) / 1000, 0) AS avg_lost_amount_k
FROM crm_opportunity
WHERE StageName = 'Closed Lost'
  AND Lost_Reason__c IS NOT NULL
GROUP BY Lost_Reason__c
ORDER BY lost_count DESC;
```

**预期结果：**
~6 行原因按频率排序。用于根因行动规划。

---

### Query 15：Agent 资历 vs 佣金收入

**业务背景：**
HR 想验证"资历越深的 agent 收入越高"这一假设，再批准新的 tier-based 佣金结构。这条查询把 active agent 按年限分桶，计算他们的平均 GCI，用经验数据展示这层关系。驱动薪酬政策。

**类别：** CTE + 日期计算
**难度：** Advanced
**业务角色：** 分析师

```sql
WITH agent_gci AS (
    SELECT
        a.Id,
        CAST((julianday('2026-06-05') - julianday(a.Hire_Date__c)) / 365.25 AS INTEGER) AS tenure_years,
        a.Tier__c,
        COALESCE(SUM(cs.Agent_Take__c), 0) AS gci
    FROM crm_agent a
    LEFT JOIN crm_commission_split cs ON cs.Agent_Id__c = a.Id
    WHERE a.IsActive__c = 1
    GROUP BY a.Id
)
SELECT
    CASE
        WHEN tenure_years < 2 THEN '0-1 yr'
        WHEN tenure_years < 4 THEN '2-3 yr'
        WHEN tenure_years < 6 THEN '4-5 yr'
        ELSE '6+ yr'
    END AS tenure_bucket,
    COUNT(*) AS agent_count,
    ROUND(AVG(gci), 0) AS avg_gci,
    ROUND(MAX(gci), 0) AS max_gci
FROM agent_gci
GROUP BY tenure_bucket
ORDER BY MIN(tenure_years);
```

**预期结果：**
4 个 tenure 桶 — 这里是**每个 agent 全期累计 GCI**（不像 Query 3 是 12 个月），所以绝对金额比 Q3 报的大约高 3-4 倍。seed=42 生成的大致区间：

| 桶 | 平均 GCI | 最大 GCI |
|---|---|---|
| 0-1 年 | ~$150-200K | ~$300-450K |
| 2-3 年 | ~$220-280K | ~$350-450K |
| 4-5 年 | ~$250-330K | ~$500-650K |
| 6+ 年 | **~$550-700K** | **~$3M-$4M** |

规律：均值单调上升 + `max GCI` 拉开大差距（6+ 年的最大值是 0-1 年最大值的 ~8-10 倍）。这是两层效应叠加 — (a) tenure-weighted opportunity Pareto 让资深 agent 拿更多 deal；(b) tier 分阶的 `Commission_Split_Pct__c` 让他们从每笔 deal 拿到更大比例。两者结合，用经验数据验证了 tier 薪酬结构。

---

### Query 16：重复 Contact 检测

**业务背景：**
Crestline 的 CRM 多年累积了重复记录 — 同一个买家被不同 agent 在不同 open house 抓取。dbt staging 层在构建 Customer Intelligence Mart 之前必须去重。这条查询识别可能的重复（同 email + 不同 Id），方便合并。

**类别：** 自连接 / GROUP BY
**难度：** Intermediate
**业务角色：** 运营

```sql
SELECT
    Email,
    COUNT(*) AS occurrences,
    GROUP_CONCAT(Id, '; ') AS contact_ids,
    GROUP_CONCAT(FirstName || ' ' || LastName, ' | ') AS name_variants
FROM crm_contact
WHERE Email IS NOT NULL
GROUP BY Email
HAVING COUNT(*) > 1
ORDER BY occurrences DESC, Email
LIMIT 25;
```

**预期结果：**
~100-150 个 email 出现在多条 contact 记录里。`name_variants` 列显示拼写微差 — 正是去重逻辑要处理的情况。

---

### Query 17：成交价高于 Zillow ZHVI 的房产

**业务背景：**
竞争力定位 AI 把 Zillow ZHVI 作为市场级别公允价值 baseline。这条查询识别成交月份显著高于本 zip ZHVI 的房产 — 这些是"超市场价"成交，可能意味着 micro-market 火热或房产有特殊卖点。AI agent 用这个列表作为定价能力的正样本。

**类别：** 跨域 Join
**难度：** Advanced
**业务角色：** 分析师

```sql
SELECT
    z.zip5,
    s.CLOSE_DT,
    s.SALE_PRICE,
    zh.ZHVI                                  AS zillow_zhvi,
    ROUND(100.0 * (s.SALE_PRICE - zh.ZHVI) / zh.ZHVI, 1) AS pct_above_zhvi
FROM mls_sold_transaction s
JOIN mls_listing l ON s.LISTING_ID = l.LISTING_ID
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
JOIN ext_zillow_home_value_index zh
  ON zh.zip_id = z.zip_id
 AND zh.Date = date(s.CLOSE_DT, 'start of month')
WHERE s.SALE_PRICE > zh.ZHVI * 1.15
ORDER BY pct_above_zhvi DESC
LIMIT 25;
```

**预期结果：**
~25 笔比 ZHVI 高出 15%+ 的离群成交。绝大多数来自 HOT zip（94301、90210 等）。

---

### Query 18：未来 30 天佣金 Payout 预测

**业务背景：**
财务需要预测现金流出：未来 30 天有多少佣金要 payout、给谁？Treasury 用这个规划运营资金。Controller 每周跑一次，与 `crm_agent` join 出来组成 payroll 预览。

**类别：** 过滤 + 聚合
**难度：** Basic
**业务角色：** 财务

```sql
SELECT
    cs.Payout_Date__c,
    COUNT(*) AS payout_count,
    ROUND(SUM(cs.Agent_Take__c), 0) AS total_to_agents,
    ROUND(SUM(cs.Company_Take__c), 0) AS total_to_company
FROM crm_commission_split cs
WHERE cs.Payout_Date__c BETWEEN date('2026-06-05') AND date('2026-06-05', '+30 days')
GROUP BY cs.Payout_Date__c
ORDER BY cs.Payout_Date__c;
```

**预期结果：**
未来 30 天的每日 payout 排程。财务团队用来确认银行账户资金水平。注意：数据集有效日期是 2026-06-05，这个 30 天向前窗口只会显示 5 月底 / 6 月初成交的 deal 的 payout — 通常是稀疏窗口（10-20 行）。如果换到成交更密集的时段（如 9 月初跑），自然会显示更密的 payout 排程。

---

### Query 19：在售 Listing 的买方需求压力

**业务背景：**
Module 4 第 6-8 步（机会识别，REQ-15）需要每个 listing 的**买方需求压力评分**，让 AI agent 能标记"高需求但定价稍偏高"（很多看房但没出价 — 暗示价格刚刚超 buyer 心理）vs"需求弱"（看房少 — 需要营销干预）。这条查询使用新的 `mls_listing_showing` 表（可与 `ext_zillow_market_temperature` 联合获得 context）计算每个 active listing 的需求快照。

**类别：** Join + 聚合
**难度：** Intermediate
**业务角色：** 运营

```sql
SELECT
    l.MLS_NUMBER,
    p.STREET_NUM || ' ' || p.STREET_NAME AS address,
    z.zip5,
    z.temperature                    AS zip_temperature,
    l.LIST_PRICE,
    CAST(julianday('2026-06-05') - julianday(l.LIST_DT) AS INTEGER) AS days_on_market,
    COUNT(s.SHOWING_ID)              AS total_showings,
    SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) AS offers_received,
    CASE
        WHEN COUNT(s.SHOWING_ID) >= 5 AND SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) = 0
            THEN 'HIGH_INTEREST_NO_OFFER (price slightly high?)'
        WHEN COUNT(s.SHOWING_ID) < 2
            THEN 'LOW_DEMAND (needs marketing intervention)'
        WHEN SUM(CASE WHEN s.Resulted_In_Offer__c = 1 THEN 1 ELSE 0 END) > 0
            THEN 'OFFERS_RECEIVED'
        ELSE 'NORMAL_FUNNEL'
    END AS demand_signal
FROM mls_listing l
JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
JOIN geo_zip_code z ON p.zip_id = z.zip_id
LEFT JOIN mls_listing_showing s ON s.LISTING_ID = l.LISTING_ID
WHERE l.STATUS_CD = 'ACT'
GROUP BY l.LISTING_ID
HAVING days_on_market > 7
ORDER BY days_on_market DESC, total_showings DESC
LIMIT 30;
```

**预期结果：**
最多 30 行（LIMIT 限制）— 按 days-on-market 降序的 active listing 及其需求快照。`demand_signal` 列直接喂给 AI agent 的推荐引擎：`HIGH_INTEREST_NO_OFFER` 是降价候选；`LOW_DEMAND` 需要改营销。去掉 LIMIT 可看到全集（通常 400-800 个 active listing）。

---

### Query 20：Crestline 按 Zip 的市场份额趋势（YoY）

**业务背景：**
CEO 给董事会的叙事（"我们在 HOT 子市场份额在增长"）目前是道听途说 — 没人真正算过 Crestline 在 MLS 挂牌库存中按 zip 跨年的实际份额。这条查询出 cohort：对每个 (zip × year)，所有挂牌中有多少比例是 Crestline 品牌的，YoY 变化多少？驱动办公室扩张和 agent 招聘的战略决策。

**类别：** 窗口函数
**难度：** Advanced
**业务角色：** 高管

```sql
WITH zip_year AS (
    SELECT
        z.zip5,
        z.temperature,
        CAST(strftime('%Y', l.LIST_DT) AS INTEGER) AS year,
        COUNT(*) AS total_listings,
        SUM(CASE WHEN l.IS_CRESTLINE_LISTING = 1 THEN 1 ELSE 0 END) AS crestline_listings
    FROM mls_listing l
    JOIN mls_property p ON l.PROPERTY_ID = p.PROPERTY_ID
    JOIN geo_zip_code z ON p.zip_id = z.zip_id
    WHERE l.LIST_DT >= '2023-01-01'
    GROUP BY z.zip5, z.temperature, year
)
SELECT
    zip5,
    temperature,
    year,
    total_listings,
    crestline_listings,
    ROUND(100.0 * crestline_listings / total_listings, 1) AS crestline_share_pct,
    ROUND(100.0 * crestline_listings / total_listings, 1)
      - LAG(ROUND(100.0 * crestline_listings / total_listings, 1))
          OVER (PARTITION BY zip5 ORDER BY year) AS share_change_pts
FROM zip_year
ORDER BY zip5, year;
```

**预期结果：**
~240 行（60 zip × 4 年）。`share_change_pts` 列显示 Crestline 挂牌份额的同比变化。关注 HOT zip 中 Crestline 持续增长份额（正趋势）vs COOL zip 中竞争对手反超的地方。

---

## 查询类别汇总

| 类别 | 数量 | 查询号 |
|----------|-------|---------------|
| 聚合 | 7 | 1, 3, 4, 13, 14, 18, 19 |
| Join 操作 | 3 | 8, 10, 19 |
| 窗口函数 | 3 | 2, 6, 20 |
| 日期/时间分析 | 3 | 5, 9, 12 |
| 子查询/CTE | 4 | 7, 11, 15, 17 |
| 模式/文本匹配 | 1 | 16 |

（注：有些查询会出现在多个类别 — 比如 Q19 既是 Join 也是聚合。汇总数大于 20。）

## 业务角色覆盖

| 角色 | 数量 | 查询号 |
|------|-------|---------------|
| 高管 / C-Level | 3 | 1, 6, 20 |
| 经理 | 5 | 3, 7, 10, 13, 14 |
| 分析师 | 7 | 2, 4, 9, 11, 12, 15, 17 |
| 运营 | 4 | 5, 8, 16, 19 |
| 财务 | 1 | 18 |

## 难度分布

| 难度 | 数量 | 查询号 |
|------------|-------|---------------|
| Basic | 6 | 1, 3, 4, 13, 14, 18 |
| Intermediate | 9 | 2, 5, 6, 8, 9, 10, 11, 16, 19 |
| Advanced | 5 | 7, 12, 15, 17, 20 |

---

## 备注

- 所有查询用 **SQLite 3.x 语法**写，在生成的 `.sqlite` 文件上测试通过。日期过滤用字面量 `'2026-06-05'`（数据集的有效当前日期）而不是 `date('now')`，这样无论何时运行都返回非空结果。在 Redshift/Postgres 上换成 `current_date - interval '12 months'` 即可。
- TSV 文件名里的数字表示**表加载顺序**（拓扑排序）— 与这里的查询编号无关。
- 数据集的有效 `CURRENT_DATE = 2026-06-05`。所有时间窗口查询都明确引用这个日期，保持结果可重现。
- 所有 `JOIN` 路径保持引用完整性。如果某条查询在你预期有数据时返回 0 行，检查日期过滤 — 数据集大部分活动发生在 2023-2026，不是"现在"。
