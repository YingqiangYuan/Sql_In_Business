# Search Ads 360 智能分析 Agent - SQL 查询参考

本文档提供 Text-to-SQL Agent 的参考查询示例，覆盖常见业务场景。

---

## 1. 基础查询

### 1.1 查询所有广告主信息

```sql
-- 自然语言: "列出所有广告主的基本信息"
SELECT
    a.advertiser_code,
    a.company_name,
    i.name AS industry,
    a.company_size,
    a.monthly_spend_tier,
    a.primary_goal,
    a.account_status
FROM advertiser a
JOIN industry i ON a.industry_id = i.id
ORDER BY a.id;
```

### 1.2 查询代理商管理的客户

```sql
-- 自然语言: "金牌代理商管理了哪些客户？"
SELECT
    ag.agency_name,
    ag.tier_level,
    a.company_name AS client_name,
    i.name AS industry,
    ac.fee_percentage,
    ac.contract_start
FROM agency ag
JOIN agency_client ac ON ag.id = ac.agency_id
JOIN advertiser a ON ac.advertiser_id = a.id
JOIN industry i ON a.industry_id = i.id
WHERE ag.tier_level = 'Gold'
    AND ac.is_active = 1
ORDER BY ag.agency_name, a.company_name;
```

### 1.3 查询广告系列层级结构

```sql
-- 自然语言: "查看广告系列及其广告组数量"
SELECT
    c.campaign_code,
    c.campaign_name,
    c.campaign_type,
    c.status,
    COUNT(ag.id) AS ad_group_count
FROM campaign c
LEFT JOIN ad_group ag ON c.id = ag.campaign_id
GROUP BY c.id, c.campaign_code, c.campaign_name, c.campaign_type, c.status
ORDER BY ad_group_count DESC
LIMIT 20;
```

---

## 2. 效果分析查询

### 2.1 广告系列效果汇总

```sql
-- 自然语言: "上周花费最多的5个广告系列是哪些？"
SELECT
    c.campaign_name,
    a.company_name AS advertiser,
    SUM(ds.impressions) AS total_impressions,
    SUM(ds.clicks) AS total_clicks,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY total_cost DESC
LIMIT 5;
```

### 2.2 按设备类型分析效果

```sql
-- 自然语言: "移动端和桌面端的转化成本差异有多大？"
SELECT
    d.name AS device,
    SUM(ds.impressions) AS impressions,
    SUM(ds.clicks) AS clicks,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas
FROM daily_stats ds
JOIN device d ON ds.device_id = d.id
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY d.id, d.name
ORDER BY cost DESC;
```

### 2.3 按行业分析广告效果

```sql
-- 自然语言: "各行业的平均CPA是多少？"
SELECT
    i.name AS industry,
    COUNT(DISTINCT a.id) AS advertiser_count,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS avg_cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS avg_roas
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
JOIN industry i ON a.industry_id = i.id
WHERE ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY i.id, i.name
ORDER BY total_cost DESC;
```

### 2.4 效果趋势分析

```sql
-- 自然语言: "过去两周的每日花费和转化趋势"
SELECT
    ds.report_date,
    SUM(ds.impressions) AS impressions,
    SUM(ds.clicks) AS clicks,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY ds.report_date
ORDER BY ds.report_date;
```

---

## 3. 出价策略分析

### 3.1 各出价策略效果对比

```sql
-- 自然语言: "不同出价策略的转化效果如何？"
SELECT
    bst.name AS strategy_type,
    bst.is_automated,
    COUNT(DISTINCT c.id) AS campaign_count,
    ROUND(SUM(ds.cost), 2) AS total_cost,
    ROUND(SUM(ds.conversions), 2) AS total_conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS avg_cpa,
    ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS avg_roas
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
JOIN bid_strategy_type bst ON bs.strategy_type_id = bst.id
WHERE ds.report_date >= DATE('2026-06-01', '-30 days')
GROUP BY bst.id, bst.name, bst.is_automated
ORDER BY total_cost DESC;
```

### 3.2 目标CPA达成分析

```sql
-- 自然语言: "哪些广告系列的CPA超过了目标值？"
WITH campaign_performance AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        bs.target_cpa,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversions), 2) AS total_conversions,
        ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS actual_cpa
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE bs.target_cpa IS NOT NULL
        AND ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, bs.target_cpa
)
SELECT
    company_name,
    campaign_name,
    target_cpa,
    actual_cpa,
    ROUND((actual_cpa - target_cpa) / target_cpa * 100, 1) AS over_target_pct,
    total_cost,
    total_conversions
FROM campaign_performance
WHERE actual_cpa > target_cpa
ORDER BY over_target_pct DESC
LIMIT 20;
```

### 3.3 目标ROAS达成分析

```sql
-- 自然语言: "ROAS低于目标的广告系列有哪些？"
WITH campaign_roas AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        bs.target_roas,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversion_value), 2) AS total_value,
        ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS actual_roas
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    JOIN bid_strategy bs ON c.bid_strategy_id = bs.id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE bs.target_roas IS NOT NULL
        AND ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, bs.target_roas
)
SELECT
    company_name,
    campaign_name,
    target_roas,
    actual_roas,
    ROUND((target_roas - actual_roas) / target_roas * 100, 1) AS below_target_pct,
    total_cost,
    total_value
FROM campaign_roas
WHERE actual_roas < target_roas
ORDER BY below_target_pct DESC
LIMIT 20;
```

---

## 4. 展示份额分析

### 4.1 因预算损失的展示份额

```sql
-- 自然语言: "哪些广告系列因预算限制损失了超过20%的展示份额？"
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(ds.impression_share), 1) AS avg_impr_share,
    ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_budget,
    ROUND(AVG(ds.lost_is_rank), 1) AS avg_lost_rank,
    ROUND(SUM(ds.cost), 2) AS total_cost
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
HAVING AVG(ds.lost_is_budget) > 20
ORDER BY avg_lost_budget DESC
LIMIT 20;
```

### 4.2 页首展示份额分析

```sql
-- 自然语言: "页首展示份额最高的广告系列"
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(AVG(ds.search_abs_top_is), 1) AS avg_abs_top_is,
    ROUND(AVG(ds.search_top_is), 1) AS avg_top_is,
    ROUND(SUM(ds.clicks) * 100.0 / NULLIF(SUM(ds.impressions), 0), 2) AS ctr_pct,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY avg_abs_top_is DESC
LIMIT 20;
```

---

## 5. 关键词分析

### 5.1 质量得分分布

```sql
-- 自然语言: "质量得分低于6的关键词有多少？"
SELECT
    k.quality_score,
    COUNT(*) AS keyword_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM keyword WHERE status = 'Enabled'), 2) AS percentage
FROM keyword k
WHERE k.status = 'Enabled'
GROUP BY k.quality_score
ORDER BY k.quality_score;
```

### 5.2 高花费低质量关键词

```sql
-- 自然语言: "哪些关键词质量得分低但花费高？"
-- 注意: daily_stats 目前只存储 Campaign 级别数据，此查询为示例
SELECT
    k.keyword_text,
    mt.name AS match_type,
    k.quality_score,
    k.expected_ctr,
    k.ad_relevance,
    k.landing_page_exp,
    k.max_cpc
FROM keyword k
JOIN match_type mt ON k.match_type_id = mt.id
WHERE k.status = 'Enabled'
    AND k.quality_score < 6
    AND k.max_cpc > 5
ORDER BY k.max_cpc DESC
LIMIT 30;
```

### 5.3 匹配类型分布

```sql
-- 自然语言: "各匹配类型的关键词数量分布"
SELECT
    mt.name AS match_type,
    COUNT(*) AS keyword_count,
    ROUND(AVG(k.quality_score), 1) AS avg_quality_score,
    ROUND(AVG(k.max_cpc), 2) AS avg_max_cpc
FROM keyword k
JOIN match_type mt ON k.match_type_id = mt.id
WHERE k.status = 'Enabled'
GROUP BY mt.id, mt.name
ORDER BY keyword_count DESC;
```

---

## 6. 搜索词分析

### 6.1 高转化搜索词

```sql
-- 自然语言: "转化率最高的搜索词有哪些？"
SELECT
    str.search_term,
    k.keyword_text AS matched_keyword,
    str.match_type_used,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost,
    ROUND(SUM(str.conversions), 2) AS conversions,
    ROUND(SUM(str.conversions) * 100.0 / NULLIF(SUM(str.clicks), 0), 2) AS conv_rate_pct
FROM search_term_report str
JOIN keyword k ON str.keyword_id = k.id
WHERE str.report_date >= DATE('2026-06-01', '-7 days')
    AND str.clicks > 0
GROUP BY str.search_term, k.keyword_text, str.match_type_used
HAVING SUM(str.conversions) > 0
ORDER BY conv_rate_pct DESC
LIMIT 30;
```

### 6.2 高花费无转化搜索词

```sql
-- 自然语言: "哪些搜索词花费高但没有转化？建议添加为否定关键词"
-- 只看尚未处理 (added_excluded='None') 的搜索词, 避免重复推荐已处理过的
SELECT
    str.search_term,
    k.keyword_text AS matched_keyword,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost
FROM search_term_report str
JOIN keyword k ON str.keyword_id = k.id
WHERE str.report_date >= DATE('2026-06-01', '-14 days')
    AND str.added_excluded = 'None'
GROUP BY str.search_term, k.keyword_text
HAVING SUM(str.conversions) = 0 AND SUM(str.cost) > 50
ORDER BY cost DESC
LIMIT 30;
```

### 6.3 搜索词到关键词匹配分析

```sql
-- 自然语言: "广泛匹配触发的搜索词效果如何？"
SELECT
    str.match_type_used,
    COUNT(DISTINCT str.search_term) AS unique_terms,
    SUM(str.impressions) AS impressions,
    SUM(str.clicks) AS clicks,
    ROUND(SUM(str.cost), 2) AS cost,
    ROUND(SUM(str.conversions), 2) AS conversions,
    ROUND(SUM(str.cost) / NULLIF(SUM(str.conversions), 0), 2) AS cpa
FROM search_term_report str
WHERE str.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY str.match_type_used
ORDER BY cost DESC;
```

---

## 7. 归因分析

### 7.1 不同归因模型下的渠道价值

```sql
-- 自然语言: "分析不同归因模型下各渠道的价值 (credit × 转化价值)"
-- 价值 = 归因 credit × conversion.conversion_value (KPI §11.6 口径)
SELECT
    ch.name AS channel,
    ROUND(SUM(ap.last_click_credit * c.conversion_value), 2) AS last_click,
    ROUND(SUM(ap.first_click_credit * c.conversion_value), 2) AS first_click,
    ROUND(SUM(ap.linear_credit * c.conversion_value), 2) AS linear,
    ROUND(SUM(ap.time_decay_credit * c.conversion_value), 2) AS time_decay,
    ROUND(SUM(ap.position_credit * c.conversion_value), 2) AS position,
    ROUND(SUM(ap.data_driven_credit * c.conversion_value), 2) AS data_driven
FROM attribution_path ap
JOIN conversion c ON ap.conversion_id = c.id
JOIN channel ch ON ap.channel_id = ch.id
GROUP BY ch.id, ch.name
ORDER BY last_click DESC;
```

### 7.2 转化路径长度分析

```sql
-- 自然语言: "用户平均需要多少次触点才会转化？"
SELECT
    path_length,
    COUNT(*) AS conversion_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 2) AS percentage
FROM (
    SELECT
        conversion_id,
        MAX(touchpoint_order) AS path_length
    FROM attribution_path
    GROUP BY conversion_id
) path_lengths
GROUP BY path_length
ORDER BY path_length;
```

### 7.3 首次触点 vs 末次触点渠道分析

```sql
-- 自然语言: "首次触点和末次触点的渠道分布有何差异？"
WITH first_touch AS (
    SELECT
        conversion_id,
        channel_id
    FROM attribution_path
    WHERE touchpoint_order = 1
),
last_touch AS (
    SELECT
        ap.conversion_id,
        ap.channel_id
    FROM attribution_path ap
    INNER JOIN (
        SELECT conversion_id, MAX(touchpoint_order) AS max_order
        FROM attribution_path
        GROUP BY conversion_id
    ) max_touch ON ap.conversion_id = max_touch.conversion_id
        AND ap.touchpoint_order = max_touch.max_order
)
SELECT
    ch.name AS channel,
    COUNT(DISTINCT ft.conversion_id) AS first_touch_count,
    COUNT(DISTINCT lt.conversion_id) AS last_touch_count,
    ROUND(COUNT(DISTINCT ft.conversion_id) * 100.0 /
        (SELECT COUNT(DISTINCT conversion_id) FROM first_touch), 2) AS first_touch_pct,
    ROUND(COUNT(DISTINCT lt.conversion_id) * 100.0 /
        (SELECT COUNT(DISTINCT conversion_id) FROM last_touch), 2) AS last_touch_pct
FROM channel ch
LEFT JOIN first_touch ft ON ch.id = ft.channel_id
LEFT JOIN last_touch lt ON ch.id = lt.channel_id
GROUP BY ch.id, ch.name
ORDER BY first_touch_count DESC;
```

### 7.4 转化前的平均时间

```sql
-- 自然语言: "用户从首次接触到转化平均需要多长时间？"
SELECT
    ch.name AS first_touch_channel,
    ROUND(AVG(ap.hours_before_conv), 1) AS avg_hours_to_conversion,
    ROUND(AVG(ap.days_before_conv), 1) AS avg_days_to_conversion,
    COUNT(DISTINCT ap.conversion_id) AS conversion_count
FROM attribution_path ap
JOIN channel ch ON ap.channel_id = ch.id
WHERE ap.touchpoint_order = 1
GROUP BY ch.id, ch.name
ORDER BY avg_hours_to_conversion DESC;
```

---

## 8. 预算分析

### 8.1 预算使用情况

```sql
-- 自然语言: "各广告系列的预算使用率是多少？"
WITH budget_usage AS (
    SELECT
        c.id AS campaign_id,
        c.campaign_name,
        a.company_name,
        cb.daily_budget,
        ROUND(SUM(ds.cost) / COUNT(DISTINCT ds.report_date), 2) AS avg_daily_spend
    FROM campaign c
    JOIN advertiser a ON c.advertiser_id = a.id
    -- 取参考日当天生效的那一条预算 (历史化区间匹配), 避免一对多扇出
    JOIN campaign_budget cb ON c.id = cb.campaign_id
        AND cb.effective_date_start <= DATE('2026-06-01')
        AND (cb.effective_date_end IS NULL OR cb.effective_date_end > DATE('2026-06-01'))
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    GROUP BY c.id, c.campaign_name, a.company_name, cb.daily_budget
)
SELECT
    campaign_name,
    company_name,
    daily_budget,
    avg_daily_spend,
    ROUND(avg_daily_spend / daily_budget * 100, 1) AS budget_usage_pct
FROM budget_usage
ORDER BY budget_usage_pct DESC
LIMIT 20;
```

### 8.2 预算不足的广告系列

```sql
-- 自然语言: "哪些广告系列预算可能不足？"
SELECT
    c.campaign_name,
    a.company_name,
    cb.daily_budget,
    ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_is_budget,
    ROUND(SUM(ds.cost) / COUNT(DISTINCT ds.report_date), 2) AS avg_daily_spend
FROM campaign c
JOIN advertiser a ON c.advertiser_id = a.id
-- 取参考日当天生效的那一条预算 (历史化区间匹配), 避免一对多扇出
JOIN campaign_budget cb ON c.id = cb.campaign_id
    AND cb.effective_date_start <= DATE('2026-06-01')
    AND (cb.effective_date_end IS NULL OR cb.effective_date_end > DATE('2026-06-01'))
JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    AND c.status = 'Enabled'
GROUP BY c.id, c.campaign_name, a.company_name, cb.daily_budget
HAVING AVG(ds.lost_is_budget) > 20
ORDER BY avg_lost_is_budget DESC
LIMIT 20;
```

---

## 9. 综合诊断查询

### 9.1 广告主健康度检查

```sql
-- 自然语言: "给我一个广告主的全面健康度报告"
WITH advertiser_metrics AS (
    SELECT
        a.id AS advertiser_id,
        a.company_name,
        i.name AS industry,
        COUNT(DISTINCT c.id) AS campaign_count,
        ROUND(SUM(ds.cost), 2) AS total_cost,
        ROUND(SUM(ds.conversions), 2) AS total_conversions,
        ROUND(SUM(ds.conversion_value), 2) AS total_value,
        ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
        ROUND(SUM(ds.conversion_value) / NULLIF(SUM(ds.cost), 0), 2) AS roas,
        ROUND(AVG(ds.impression_share), 1) AS avg_impr_share,
        ROUND(AVG(ds.lost_is_budget), 1) AS avg_lost_budget
    FROM advertiser a
    JOIN industry i ON a.industry_id = i.id
    JOIN campaign c ON a.id = c.advertiser_id
    JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
    WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
        AND a.account_status = 'Active'
    GROUP BY a.id, a.company_name, i.name
)
SELECT
    company_name,
    industry,
    campaign_count,
    total_cost,
    total_conversions,
    cpa,
    roas,
    avg_impr_share,
    avg_lost_budget,
    CASE
        WHEN roas >= 4 AND avg_lost_budget < 10 THEN 'Healthy'
        WHEN roas >= 2 AND avg_lost_budget < 30 THEN 'Moderate'
        ELSE 'Needs Attention'
    END AS health_status
FROM advertiser_metrics
ORDER BY total_cost DESC
LIMIT 20;
```

### 9.2 优化机会识别

```sql
-- 自然语言: "识别需要优化的广告系列"
SELECT
    c.campaign_name,
    a.company_name,
    c.status,
    ROUND(SUM(ds.cost), 2) AS cost,
    ROUND(SUM(ds.conversions), 2) AS conversions,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0), 2) AS cpa,
    ROUND(AVG(ds.lost_is_budget), 1) AS lost_budget,
    ROUND(AVG(ds.lost_is_rank), 1) AS lost_rank,
    CASE
        WHEN AVG(ds.lost_is_budget) > 20 THEN 'Increase Budget'
        WHEN AVG(ds.lost_is_rank) > 30 THEN 'Improve Bids/Quality'
        WHEN SUM(ds.conversions) = 0 AND SUM(ds.cost) > 100 THEN 'Review Targeting'
        WHEN SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0) > 200 THEN 'Optimize CPA'
        ELSE 'Monitor'
    END AS recommendation
FROM campaign c
JOIN advertiser a ON c.advertiser_id = a.id
JOIN daily_stats ds ON c.id = ds.entity_id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
    AND c.status = 'Enabled'
GROUP BY c.id, c.campaign_name, a.company_name, c.status
HAVING cost > 100
ORDER BY cost DESC
LIMIT 30;
```

---

## 10. Agent 场景查询

### 10.1 诊断CPA上涨原因

```sql
-- 自然语言: "为什么我的转化成本上周涨了这么多？"
-- 第一步: 确认CPA变化
WITH weekly_cpa AS (
    SELECT
        CASE
            WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN 'This Week'
            ELSE 'Last Week'
        END AS period,
        SUM(ds.cost) AS cost,
        SUM(ds.conversions) AS conversions,
        SUM(ds.cost) / NULLIF(SUM(ds.conversions), 0) AS cpa
    FROM daily_stats ds
    WHERE ds.entity_type = 'Campaign'
        AND ds.report_date >= DATE('2026-06-01', '-14 days')
    GROUP BY period
)
SELECT
    period,
    ROUND(cost, 2) AS cost,
    ROUND(conversions, 2) AS conversions,
    ROUND(cpa, 2) AS cpa
FROM weekly_cpa
ORDER BY period DESC;

-- 第二步: 分析CPC变化
SELECT
    CASE
        WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN 'This Week'
        ELSE 'Last Week'
    END AS period,
    ROUND(SUM(ds.cost) / NULLIF(SUM(ds.clicks), 0), 2) AS avg_cpc,
    ROUND(SUM(ds.clicks) / NULLIF(SUM(ds.impressions), 0) * 100, 2) AS ctr_pct,
    ROUND(SUM(ds.conversions) / NULLIF(SUM(ds.clicks), 0) * 100, 2) AS conv_rate_pct
FROM daily_stats ds
WHERE ds.entity_type = 'Campaign'
    AND ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY period
ORDER BY period DESC;

-- 第三步: 识别CPA上涨最多的广告系列
SELECT
    c.campaign_name,
    ROUND(SUM(CASE WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN ds.cost ELSE 0 END) /
        NULLIF(SUM(CASE WHEN ds.report_date >= DATE('2026-06-01', '-7 days') THEN ds.conversions ELSE 0 END), 0), 2) AS this_week_cpa,
    ROUND(SUM(CASE WHEN ds.report_date < DATE('2026-06-01', '-7 days') THEN ds.cost ELSE 0 END) /
        NULLIF(SUM(CASE WHEN ds.report_date < DATE('2026-06-01', '-7 days') THEN ds.conversions ELSE 0 END), 0), 2) AS last_week_cpa
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
WHERE ds.report_date >= DATE('2026-06-01', '-14 days')
GROUP BY c.id, c.campaign_name
HAVING this_week_cpa > last_week_cpa * 1.2
ORDER BY (this_week_cpa - last_week_cpa) DESC
LIMIT 10;
```

### 10.2 归因模型对比分析

```sql
-- 自然语言: "帮我分析一下不同归因模型下的渠道价值"
SELECT
    ch.name AS channel,
    ROUND(SUM(ap.last_click_credit * c.conversion_value), 2) AS last_click_value,
    ROUND(SUM(ap.first_click_credit * c.conversion_value), 2) AS first_click_value,
    ROUND(SUM(ap.linear_credit * c.conversion_value), 2) AS linear_value,
    ROUND(SUM(ap.data_driven_credit * c.conversion_value), 2) AS data_driven_value,
    ROUND((SUM(ap.first_click_credit * c.conversion_value) -
           SUM(ap.last_click_credit * c.conversion_value)) /
        NULLIF(SUM(ap.last_click_credit * c.conversion_value), 0) * 100, 1) AS first_vs_last_diff_pct
FROM attribution_path ap
JOIN conversion c ON ap.conversion_id = c.id
JOIN channel ch ON ap.channel_id = ch.id
GROUP BY ch.id, ch.name
ORDER BY data_driven_value DESC;

-- 洞察: 如果首次点击价值远高于末次点击，说明该渠道在用户决策早期发挥重要作用
```

---

## 11. 使用说明

### 11.1 数据库连接

```python
import sqlite3
import pandas as pd

# 连接数据库
conn = sqlite3.connect('search_ads_360_agent_large.sqlite')

# 执行查询
df = pd.read_sql_query("SELECT * FROM advertiser LIMIT 10", conn)
print(df)

conn.close()
```

### 11.2 Text-to-SQL 示例

用户输入: "上周花费最多的广告系列是什么？"

Agent 生成的 SQL:
```sql
SELECT
    c.campaign_name,
    a.company_name,
    ROUND(SUM(ds.cost), 2) AS total_cost
FROM daily_stats ds
JOIN campaign c ON ds.entity_id = c.id AND ds.entity_type = 'Campaign'
JOIN advertiser a ON c.advertiser_id = a.id
WHERE ds.report_date >= DATE('2026-06-01', '-7 days')
GROUP BY c.id, c.campaign_name, a.company_name
ORDER BY total_cost DESC
LIMIT 5;
```

---

## 12. 注意事项

1. **固定参考日 (重要)**: 本数据集是**冻结快照**, 数据末日 = `2026-06-01` (daily_stats / search_term_report / conversion 的最大日期均为此日)。所有时间过滤**必须以 `DATE('2026-06-01', ...)` 为基准**, **不要用 `DATE('now', ...)`** —— 真实当前日期已晚于数据末日, 用 `'now'` 会让时间窗整体落在数据之后, 返回空结果。
2. **NULL 处理**: 使用 `NULLIF()` 避免除零错误
3. **性能优化**: 对于大数据量查询，建议添加适当的 WHERE 条件限制时间范围
4. **实体类型**: `daily_stats` 表使用 `entity_type` 字段区分不同层级的数据, JOIN 时必须显式带 `entity_type='Campaign'`
5. **预算历史化**: `campaign_budget` 是 SCD2, JOIN 时需用 `effective_date_start <= 基准日 AND (effective_date_end IS NULL OR effective_date_end > 基准日)` 区间匹配, 否则会一对多扇出
6. **搜索词优化标记**: `search_term_report.added_excluded` 取值 `'None'` (未处理) / `'Added'` / `'Excluded'`, "未处理"是字面量字符串 `'None'` 而非 SQL NULL
