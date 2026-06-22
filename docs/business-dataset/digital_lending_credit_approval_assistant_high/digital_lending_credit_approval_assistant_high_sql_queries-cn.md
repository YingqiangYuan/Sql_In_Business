# 数字借贷 - AI智能信贷审批助手 SQL 查询参考

## 概述

本文档提供 **20 个面向业务的 SQL 查询**，针对 `digital_lending_credit_approval_assistant_high` 数据集设计。每个查询都解决一个借贷运营中相关人员可能提出的实际问题。

**使用场景：**
- **Text-to-SQL 演示**：训练 LLM 将自然语言转换为这些 SQL 模式
- **Agent 工具调用**：作为 LLM Agent 的工具定义
- **面试展示**：展示对金融数据分析的理解

---

## 查询索引

| 编号 | 标题 | 业务角色 | 分类 | 难度 |
|------|------|----------|------|------|
| 1 | 每日批准率趋势 | 高管 | 聚合 + 日期 | 中级 |
| 2 | 产品绩效仪表板 | 经理 | 聚合 + 连接 | 基础 |
| 3 | 本周高风险申请 | 运营 | 连接 + 过滤 | 基础 |
| 4 | 审批员工作量分布 | 经理 | 聚合 | 基础 |
| 5 | 按决策的信用分分布 | 分析师 | 窗口函数 | 中级 |
| 6 | 热门拒绝原因 | 分析师 | 聚合 + 字符串 | 中级 |
| 7 | 平均决策时间 | 运营 | 聚合 + 日期 | 中级 |
| 8 | 各渠道收入 | 财务 | 聚合 + 连接 | 基础 |
| 9 | 欺诈标记解决率 | 运营 | 聚合 | 基础 |
| 10 | 相似案例查询 | Agent | 子查询 + 连接 | 中级 |
| 11 | 规则触发频率 | 分析师 | 聚合 + 连接 | 中级 |
| 12 | 收入验证缺口 | 经理 | CTE + 连接 | 高级 |
| 13 | 各产品 DTI 分析 | 分析师 | 窗口函数 | 高级 |
| 14 | 申请漏斗转化 | 高管 | CTE | 高级 |
| 15 | 各州贷款量 | 财务 | 聚合 + 连接 | 基础 |
| 16 | 文件验证积压 | 运营 | 过滤 + 连接 | 基础 |
| 17 | AI 置信度与实际结果 | 分析师 | 连接 + 聚合 | 中级 |
| 18 | 环比增长 | 高管 | 窗口函数 | 高级 |
| 19 | 重复申请人分析 | 分析师 | 子查询 | 中级 |
| 20 | 风控规则有效性 | 分析师 | CTE + 连接 | 高级 |

---

## 查询详情

### 查询 1：每日批准率趋势

**业务背景：**
首席风险官审查每日批准率，监控审批团队是否过于宽松或严格。突然的变化可能表明政策偏移、系统问题或市场变化。这个指标在每日站会和高管仪表板中跟踪。

**分类**：聚合 + 日期分析
**难度**：中级
**业务角色**：高管（CRO、CEO）

```sql
-- 过去30天的每日批准率
SELECT
    DATE(decision_at) AS decision_date,
    COUNT(*) AS total_decisions,
    SUM(CASE WHEN is_approved = 1 THEN 1 ELSE 0 END) AS approved_count,
    ROUND(100.0 * SUM(CASE WHEN is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate_pct
FROM approval_decision
WHERE decision_at >= DATE('now', '-30 days')
GROUP BY DATE(decision_at)
ORDER BY decision_date DESC;
```

**预期结果说明：**
返回每日的决策总数、批准数和批准百分比。健康的借贷业务通常显示 55-65% 的批准率。显著的日间变化（>10%）需要调查。

---

### 查询 2：产品绩效仪表板

**业务背景：**
产品经理需要了解哪些贷款产品在量、批准率和平均贷款金额方面表现良好。这有助于产品策略、定价决策和营销预算分配。

**分类**：聚合 + 连接
**难度**：基础
**业务角色**：经理（产品经理）

```sql
-- 贷款产品绩效摘要
SELECT
    p.name AS product_name,
    COUNT(la.id) AS application_count,
    SUM(CASE WHEN s.code = 'APPROVED' OR s.code = 'FUNDED' THEN 1 ELSE 0 END) AS approved_count,
    ROUND(100.0 * SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate,
    ROUND(AVG(la.requested_amount), 2) AS avg_requested_amount,
    ROUND(AVG(la.approved_amount), 2) AS avg_approved_amount
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
JOIN application_status s ON la.status_id = s.id
GROUP BY p.id, p.name
ORDER BY application_count DESC;
```

**预期结果说明：**
显示每个产品的量、批准率和平均金额。个人贷款通常量最高但金额较低。房贷量较低但金额最高。

---

### 查询 3：本周高风险申请

**业务背景：**
风险运营经理每天开始时都会审查需要立即关注的高风险申请。这些由自动系统标记，需要在处理前进行人工审核。遗漏这些可能导致欺诈损失或合规问题。

**分类**：连接 + 过滤
**难度**：基础
**业务角色**：运营（风险运营经理）

```sql
-- 本周需要审核的高风险申请
SELECT
    la.application_number,
    a.first_name || ' ' || a.last_name AS applicant_name,
    p.name AS product_name,
    la.requested_amount,
    ad.risk_score,
    rl.name AS risk_level,
    ad.ai_recommendation,
    la.submitted_at
FROM loan_application la
JOIN approval_decision ad ON la.id = ad.application_id
JOIN risk_level rl ON ad.risk_level_id = rl.id
JOIN applicant a ON la.applicant_id = a.id
JOIN loan_product p ON la.product_id = p.id
JOIN application_status s ON la.status_id = s.id
WHERE rl.code IN ('HIGH', 'VERY_HIGH')
  AND s.code IN ('PENDING', 'IN_REVIEW')
  AND la.submitted_at >= DATE('now', '-7 days')
ORDER BY ad.risk_score DESC
LIMIT 20;
```

**预期结果说明：**
列出待处理的高风险申请，包括申请人信息、申请金额、风险分数和 AI 建议。运营人员用此来优先处理审核队列。

---

### 查询 4：审批员工作量分布

**业务背景：**
运营总监需要确保审批工作量在团队中均匀分布。分布不均会导致倦怠、延迟和决策不一致。这个查询有助于人员配置和工作流程优化。

**分类**：聚合
**难度**：基础
**业务角色**：经理（运营总监）

```sql
-- 人工决策的审批员工作量
SELECT
    ad.reviewer_id AS underwriter,
    COUNT(*) AS total_reviews,
    SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) AS approvals,
    SUM(CASE WHEN ad.is_approved = 0 THEN 1 ELSE 0 END) AS declines,
    ROUND(100.0 * SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate
FROM approval_decision ad
JOIN decision_type dt ON ad.decision_type_id = dt.id
WHERE dt.is_auto = 0
  AND ad.reviewer_id IS NOT NULL
GROUP BY ad.reviewer_id
ORDER BY total_reviews DESC;
```

**预期结果说明：**
显示每个审批员的审核总数和批准率。审批员之间批准率的显著差异可能表明需要培训或政策执行不一致。

---

### 查询 5：按决策的信用分分布

**业务背景：**
信用风险分析师想要了解批准与拒绝申请的信用分分布。这有助于验证信用政策是否按预期运行，并识别是否有优质信用被拒绝的边缘情况。

**分类**：窗口函数
**难度**：中级
**业务角色**：分析师（信用风险分析师）

```sql
-- 按审批决策的信用分百分位数
SELECT
    CASE WHEN ad.is_approved = 1 THEN '批准' ELSE '拒绝' END AS decision,
    COUNT(*) AS count,
    MIN(cr.fico_score) AS min_score,
    ROUND(AVG(cr.fico_score), 0) AS avg_score,
    MAX(cr.fico_score) AS max_score
FROM loan_application la
JOIN approval_decision ad ON la.id = ad.application_id
JOIN applicant a ON la.applicant_id = a.id
JOIN credit_report cr ON a.id = cr.applicant_id
WHERE cr.bureau = 'Experian'  -- 使用一个征信机构保持一致性
GROUP BY ad.is_approved
ORDER BY decision;
```

**预期结果说明：**
显示按审批决策分开的信用分统计。批准的申请应该有明显更高的平均分。如果重叠太大，可能需要调整信用政策。

---

### 查询 6：热门拒绝原因

**业务背景：**
合规官和产品经理需要了解申请被拒绝的原因。这有助于识别政策是否过于严格、是否有文档问题，或者某些客户群体是否服务不足。

**分类**：聚合 + 字符串处理
**难度**：中级
**业务角色**：分析师（合规分析师）

```sql
-- 热门拒绝原因分析
WITH decline_reasons AS (
    SELECT
        ad.application_id,
        ad.decline_codes,
        ad.decision_reason
    FROM approval_decision ad
    WHERE ad.is_approved = 0
      AND ad.decline_codes IS NOT NULL
)
SELECT
    decline_codes,
    COUNT(*) AS occurrence_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM decline_reasons), 2) AS pct_of_declines
FROM decline_reasons
GROUP BY decline_codes
ORDER BY occurrence_count DESC
LIMIT 10;
```

**预期结果说明：**
列出最常见的拒绝代码组合。高 DTI 和低信用分通常占主导。异常模式（如高欺诈标记）需要调查。

---

### 查询 7：平均决策时间

**业务背景：**
客户体验团队将决策时间作为关键指标跟踪。更快的决策导致更高的转化率和客户满意度。这个查询有助于识别审批流程中的瓶颈。

**分类**：聚合 + 日期计算
**难度**：中级
**业务角色**：运营（客户体验经理）

```sql
-- 按产品和渠道的平均提交到决策时间
SELECT
    p.name AS product_name,
    la.channel,
    COUNT(*) AS decision_count,
    ROUND(AVG(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS avg_hours_to_decision,
    ROUND(MIN(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS min_hours,
    ROUND(MAX(
        (JULIANDAY(la.decision_at) - JULIANDAY(la.submitted_at)) * 24
    ), 2) AS max_hours
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
WHERE la.decision_at IS NOT NULL
GROUP BY p.name, la.channel
ORDER BY product_name, avg_hours_to_decision;
```

**预期结果说明：**
按产品和渠道显示平均决策时间（小时）。网页/移动端应该比网点更快。个人贷款应该比房贷更快。时间长表明流程有问题。

---

### 查询 8：各渠道收入预测

**业务背景：**
财务团队需要按获客渠道预测利息收入，用于预算和营销投资回报分析。这有助于将营销支出分配到最有利可图的渠道。

**分类**：聚合 + 连接
**难度**：基础
**业务角色**：财务（FP&A 分析师）

```sql
-- 按渠道的预计月利息收入
SELECT
    la.channel,
    COUNT(*) AS funded_loans,
    SUM(la.approved_amount) AS total_funded_amount,
    ROUND(AVG(la.approved_interest_rate), 2) AS avg_rate,
    ROUND(SUM(la.monthly_payment), 2) AS total_monthly_payment,
    ROUND(SUM(la.monthly_payment * 12 * (la.approved_interest_rate / 100)), 2) AS est_annual_interest
FROM loan_application la
JOIN application_status s ON la.status_id = s.id
WHERE s.code = 'FUNDED'
  AND la.approved_amount IS NOT NULL
GROUP BY la.channel
ORDER BY total_funded_amount DESC;
```

**预期结果说明：**
按渠道显示放款量和预估利息收入。网页通常在量上领先，但网点可能有更高的平均贷款规模。

---

### 查询 9：欺诈标记解决率

**业务背景：**
欺诈运营经理跟踪欺诈标记的解决速度。未解决的标记会造成运营积压并延迟放款。高解决率和低误报率表明有效的欺诈检测。

**分类**：聚合
**难度**：基础
**业务角色**：运营（欺诈运营经理）

```sql
-- 按类型的欺诈标记解决指标
SELECT
    flag_type,
    severity,
    COUNT(*) AS total_flags,
    SUM(CASE WHEN is_resolved = 1 THEN 1 ELSE 0 END) AS resolved_count,
    ROUND(100.0 * SUM(CASE WHEN is_resolved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS resolution_rate,
    ROUND(AVG(
        CASE WHEN is_resolved = 1
        THEN JULIANDAY(resolved_at) - JULIANDAY(flagged_at)
        ELSE NULL END
    ), 2) AS avg_days_to_resolve
FROM fraud_flag
GROUP BY flag_type, severity
ORDER BY total_flags DESC;
```

**预期结果说明：**
按类型和严重程度显示欺诈标记计数和解决率。严重标记应该有最高的解决率。高严重性标记的解决时间长表明人员配置问题。

---

### 查询 10：Agent 相似案例查询

**业务背景：**
当 AI Agent 审查新申请时，它会查询相似的历史案例以提供上下文。这帮助审批员了解类似申请是如何处理的以及结果如何。

**分类**：子查询 + 连接
**难度**：中级
**业务角色**：Agent（AI 信贷助手）

```sql
-- 为给定申请查找相似的历史案例
-- 将 :application_id 替换为实际 ID
SELECT
    sc.similarity_score,
    similar_la.application_number AS similar_app_number,
    p.name AS product_name,
    similar_la.requested_amount,
    CASE WHEN ad.is_approved = 1 THEN '批准' ELSE '拒绝' END AS outcome,
    ad.decision_reason,
    cr.fico_score,
    sc.matching_factors
FROM similar_case sc
JOIN loan_application similar_la ON sc.similar_application_id = similar_la.id
JOIN approval_decision ad ON similar_la.id = ad.application_id
JOIN loan_product p ON similar_la.product_id = p.id
JOIN applicant a ON similar_la.applicant_id = a.id
JOIN credit_report cr ON a.id = cr.applicant_id
WHERE sc.source_application_id = 1  -- 替换为实际申请 ID
  AND cr.bureau = 'Experian'
ORDER BY sc.similarity_score DESC
LIMIT 5;
```

**预期结果说明：**
返回最相似的 5 个历史申请及其结果。Agent 用此来说："我找到了 5 个相似案例——4 个在类似信用档案下被批准。"

---

### 查询 11：规则触发频率分析

**业务背景：**
风险政策分析师审查哪些规则触发最频繁，以了解政策是否校准正确。从不触发的规则可能已过时。总是触发的规则可能过于宽泛。

**分类**：聚合 + 连接
**难度**：中级
**业务角色**：分析师（风险政策分析师）

```sql
-- 规则触发频率和影响
SELECT
    rr.rule_code,
    rr.name AS rule_name,
    rr.category,
    rr.severity,
    COUNT(*) AS total_evaluations,
    SUM(CASE WHEN re.triggered = 1 THEN 1 ELSE 0 END) AS times_triggered,
    ROUND(100.0 * SUM(CASE WHEN re.triggered = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS trigger_rate
FROM rule_evaluation re
JOIN risk_rule rr ON re.rule_id = rr.id
GROUP BY rr.id, rr.rule_code, rr.name, rr.category, rr.severity
ORDER BY times_triggered DESC;
```

**预期结果说明：**
显示每个规则的触发频率。强制拒绝规则应该有较低的触发率（<10%）。警告规则可能有较高的触发率（15-30%）。触发率为 0% 或 100% 的规则需要审查。

---

### 查询 12：收入验证缺口分析

**业务背景：**
合规要求对超过一定阈值的贷款进行收入验证。这个查询识别应该验证收入但没有验证的申请，标记潜在的合规缺口。

**分类**：CTE + 连接
**难度**：高级
**业务角色**：经理（合规经理）

```sql
-- 可能需要收入验证的申请
WITH verification_required AS (
    SELECT
        la.id AS application_id,
        la.application_number,
        la.requested_amount,
        ei.is_verified,
        ei.annual_income,
        p.name AS product_name
    FROM loan_application la
    JOIN applicant a ON la.applicant_id = a.id
    JOIN employment_info ei ON a.id = ei.applicant_id
    JOIN loan_product p ON la.product_id = p.id
    JOIN application_status s ON la.status_id = s.id
    WHERE la.requested_amount > 50000
      AND s.code IN ('APPROVED', 'FUNDED')
)
SELECT
    product_name,
    COUNT(*) AS total_high_value,
    SUM(CASE WHEN is_verified = 1 THEN 1 ELSE 0 END) AS verified_count,
    SUM(CASE WHEN is_verified = 0 THEN 1 ELSE 0 END) AS unverified_count,
    ROUND(100.0 * SUM(CASE WHEN is_verified = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS verification_gap_pct
FROM verification_required
GROUP BY product_name
ORDER BY verification_gap_pct DESC;
```

**预期结果说明：**
显示未经收入验证批准的高价值贷款百分比。合规要求某些产品低于 5%。更高的比率需要整改。

---

### 查询 13：各产品 DTI 分析及百分位数

**业务背景：**
风险分析师需要了解 DTI 分布以设置适当的阈值。这有助于识别某些产品是否吸引了过度杠杆的借款人并需要政策调整。

**分类**：窗口函数
**难度**：高级
**业务角色**：分析师（信用风险分析师）

```sql
-- 按产品的 DTI 分布分析
SELECT
    p.name AS product_name,
    COUNT(*) AS app_count,
    ROUND(AVG(la.debt_to_income_ratio), 2) AS avg_dti,
    ROUND(MIN(la.debt_to_income_ratio), 2) AS min_dti,
    ROUND(MAX(la.debt_to_income_ratio), 2) AS max_dti,
    SUM(CASE WHEN la.debt_to_income_ratio <= 30 THEN 1 ELSE 0 END) AS dti_under_30,
    SUM(CASE WHEN la.debt_to_income_ratio > 30 AND la.debt_to_income_ratio <= 43 THEN 1 ELSE 0 END) AS dti_30_to_43,
    SUM(CASE WHEN la.debt_to_income_ratio > 43 THEN 1 ELSE 0 END) AS dti_over_43
FROM loan_application la
JOIN loan_product p ON la.product_id = p.id
WHERE la.debt_to_income_ratio IS NOT NULL
GROUP BY p.name
ORDER BY avg_dti DESC;
```

**预期结果说明：**
按产品显示 DTI 分布区间。合格房贷要求 DTI 低于 43%。超过 43% 的高百分比表明政策违规或例外。

---

### 查询 14：申请漏斗转化

**业务背景：**
高管层跟踪申请漏斗以了解申请人在哪里流失。这是投资者报告和运营改进计划的关键指标。

**分类**：CTE
**难度**：高级
**业务角色**：高管（CEO、COO）

```sql
-- 申请漏斗分析
WITH status_counts AS (
    SELECT
        s.code AS status_code,
        s.name AS status_name,
        COUNT(*) AS count
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY s.id, s.code, s.name
),
total_apps AS (
    SELECT SUM(count) AS total FROM status_counts
)
SELECT
    sc.status_name,
    sc.count,
    ROUND(100.0 * sc.count / ta.total, 2) AS pct_of_total,
    CASE sc.status_code
        WHEN 'PENDING' THEN '阶段1：待审核'
        WHEN 'IN_REVIEW' THEN '阶段2：审核中'
        WHEN 'APPROVED' THEN '阶段3：已批准'
        WHEN 'FUNDED' THEN '阶段4：已放款'
        WHEN 'DECLINED' THEN '退出：已拒绝'
        WHEN 'CANCELLED' THEN '退出：已取消'
        ELSE '其他'
    END AS funnel_stage
FROM status_counts sc
CROSS JOIN total_apps ta
ORDER BY
    CASE sc.status_code
        WHEN 'PENDING' THEN 1
        WHEN 'IN_REVIEW' THEN 2
        WHEN 'APPROVED' THEN 3
        WHEN 'FUNDED' THEN 4
        ELSE 5
    END;
```

**预期结果说明：**
显示每个阶段的申请数量。健康的漏斗可能显示：5% 待审核，5% 审核中，35% 已批准，10% 已放款，25% 已拒绝，10% 已取消，5% 已过期。

---

### 查询 15：各州贷款量

**业务背景：**
财务和合规团队需要按州跟踪贷款量，用于监管报告和地理风险集中度分析。某些州有特定的贷款法规。

**分类**：聚合 + 连接
**难度**：基础
**业务角色**：财务（监管报告分析师）

```sql
-- 按州的贷款量
SELECT
    a.state,
    COUNT(la.id) AS application_count,
    SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approved_count,
    SUM(la.approved_amount) AS total_approved_amount,
    ROUND(AVG(la.approved_amount), 2) AS avg_loan_amount
FROM loan_application la
JOIN applicant a ON la.applicant_id = a.id
JOIN application_status s ON la.status_id = s.id
WHERE a.state IS NOT NULL
GROUP BY a.state
ORDER BY total_approved_amount DESC
LIMIT 15;
```

**预期结果说明：**
按贷款量显示前 15 个州。大州（CA、TX、FL、NY）通常占主导。一个州集中度 >25% 可能表明地理风险。

---

### 查询 16：文件验证积压

**业务背景：**
运营团队需要跟踪文件验证积压以确保及时处理。文件验证延迟直接影响放款时间和客户满意度。

**分类**：过滤 + 连接
**难度**：基础
**业务角色**：运营（文件处理经理）

```sql
-- 待验证的文件
SELECT
    d.doc_type,
    COUNT(*) AS pending_count,
    MIN(d.uploaded_at) AS oldest_upload,
    ROUND(AVG(JULIANDAY('now') - JULIANDAY(d.uploaded_at)), 1) AS avg_days_pending
FROM document d
JOIN loan_application la ON d.application_id = la.id
JOIN application_status s ON la.status_id = s.id
WHERE d.verification_status = 'pending'
  AND s.code IN ('PENDING', 'IN_REVIEW')
GROUP BY d.doc_type
ORDER BY pending_count DESC;
```

**预期结果说明：**
按类型显示文件验证积压。收入证明和银行对账单通常队列最长。待处理超过 3 天的文件需要加急处理。

---

### 查询 17：AI 置信度与实际结果

**业务背景：**
数据科学团队通过比较置信度分数与实际结果来评估 AI 模型性能。这有助于识别模型是否需要重新校准，并建立对 AI 建议的信任。

**分类**：连接 + 聚合
**难度**：中级
**业务角色**：分析师（数据科学 / ML 工程师）

```sql
-- AI 置信度分数准确性分析
SELECT
    CASE
        WHEN ad.ai_confidence < 0.7 THEN '低 (<70%)'
        WHEN ad.ai_confidence < 0.85 THEN '中 (70-85%)'
        ELSE '高 (>85%)'
    END AS confidence_bucket,
    COUNT(*) AS total_decisions,
    SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) AS approvals,
    ROUND(100.0 * SUM(CASE WHEN ad.is_approved = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS approval_rate,
    ROUND(AVG(ad.ai_confidence), 3) AS avg_confidence
FROM approval_decision ad
WHERE ad.ai_confidence IS NOT NULL
GROUP BY confidence_bucket
ORDER BY avg_confidence;
```

**预期结果说明：**
显示批准率如何与 AI 置信度相关。高置信度建议应该有明确的结果（批准建议的高批准率）。不一致表明模型漂移。

---

### 查询 18：环比申请增长

**业务背景：**
高管层跟踪环比增长以了解业务轨迹。这个指标向董事会和投资者报告。连续增长下降会触发战略审查。

**分类**：窗口函数
**难度**：高级
**业务角色**：高管（CEO、CFO）

```sql
-- 环比申请和批准增长
WITH monthly_stats AS (
    SELECT
        strftime('%Y-%m', submitted_at) AS month,
        COUNT(*) AS applications,
        SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approvals,
        SUM(approved_amount) AS approved_volume
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY strftime('%Y-%m', submitted_at)
)
SELECT
    month,
    applications,
    approvals,
    approved_volume,
    LAG(applications) OVER (ORDER BY month) AS prev_month_apps,
    ROUND(100.0 * (applications - LAG(applications) OVER (ORDER BY month)) /
          LAG(applications) OVER (ORDER BY month), 2) AS app_growth_pct,
    ROUND(100.0 * (approved_volume - LAG(approved_volume) OVER (ORDER BY month)) /
          LAG(approved_volume) OVER (ORDER BY month), 2) AS volume_growth_pct
FROM monthly_stats
ORDER BY month DESC
LIMIT 12;
```

**预期结果说明：**
显示过去 12 个月的环比增长率。健康增长是 5-15% 环比。连续 2 个月以上负增长需要战略审查。

---

### 查询 19：重复申请人分析

**业务背景：**
营销和风险团队想要了解重复申请人行为。重复客户获客成本较低，但也可能表明提高风险的信用寻求行为。

**分类**：子查询
**难度**：中级
**业务角色**：分析师（营销分析师）

```sql
-- 重复申请人分析
WITH applicant_apps AS (
    SELECT
        applicant_id,
        COUNT(*) AS application_count,
        MIN(submitted_at) AS first_app,
        MAX(submitted_at) AS last_app,
        SUM(CASE WHEN s.code IN ('APPROVED', 'FUNDED') THEN 1 ELSE 0 END) AS approved_count
    FROM loan_application la
    JOIN application_status s ON la.status_id = s.id
    GROUP BY applicant_id
)
SELECT
    CASE
        WHEN application_count = 1 THEN '单次申请'
        WHEN application_count = 2 THEN '2次申请'
        WHEN application_count >= 3 THEN '3次及以上申请'
    END AS applicant_type,
    COUNT(*) AS applicant_count,
    SUM(application_count) AS total_applications,
    ROUND(AVG(approved_count * 1.0 / application_count), 2) AS avg_approval_rate
FROM applicant_apps
GROUP BY applicant_type
ORDER BY applicant_count DESC;
```

**预期结果说明：**
按申请频率显示申请人分布。大多数应该是单次申请人。3 次及以上申请的高比例可能表明信用寻求或产品适配不佳。

---

### 查询 20：风控规则有效性分析

**业务背景：**
风险政策团队需要评估规则是否有效预测风险。触发但与实际拒绝不相关的规则可能需要调整。这个分析为年度政策审查提供信息。

**分类**：CTE + 连接
**难度**：高级
**业务角色**：分析师（风险政策分析师）

```sql
-- 评估规则有效性：触发的规则是否与拒绝相关？
WITH rule_outcomes AS (
    SELECT
        re.rule_id,
        rr.rule_code,
        rr.name AS rule_name,
        rr.severity,
        re.triggered,
        ad.is_approved
    FROM rule_evaluation re
    JOIN risk_rule rr ON re.rule_id = rr.id
    JOIN loan_application la ON re.application_id = la.id
    JOIN approval_decision ad ON la.id = ad.application_id
)
SELECT
    rule_code,
    rule_name,
    severity,
    SUM(CASE WHEN triggered = 1 THEN 1 ELSE 0 END) AS triggered_count,
    SUM(CASE WHEN triggered = 1 AND is_approved = 0 THEN 1 ELSE 0 END) AS triggered_and_declined,
    ROUND(100.0 * SUM(CASE WHEN triggered = 1 AND is_approved = 0 THEN 1 ELSE 0 END) /
          NULLIF(SUM(CASE WHEN triggered = 1 THEN 1 ELSE 0 END), 0), 2) AS decline_rate_when_triggered,
    SUM(CASE WHEN triggered = 0 AND is_approved = 0 THEN 1 ELSE 0 END) AS not_triggered_but_declined
FROM rule_outcomes
GROUP BY rule_id, rule_code, rule_name, severity
HAVING triggered_count > 0
ORDER BY triggered_count DESC;
```

**预期结果说明：**
显示规则触发与拒绝之间的相关性。强制拒绝规则在触发时应该有 >90% 的拒绝率。低相关性（<50%）表明规则没有预测性，需要审查。

---

## 查询分类汇总

| 分类 | 数量 | 查询编号 |
|------|------|----------|
| 聚合查询 | 5 | 2, 4, 8, 9, 15 |
| 连接操作 | 5 | 2, 3, 10, 11, 17 |
| 窗口函数 | 3 | 5, 13, 18 |
| 日期时间分析 | 3 | 1, 7, 8 |
| 子查询/CTE | 4 | 10, 12, 14, 20 |

## 业务角色覆盖

| 角色 | 数量 | 查询编号 |
|------|------|----------|
| 高管（C级） | 3 | 1, 14, 18 |
| 经理 | 4 | 2, 4, 12, 16 |
| 分析师 | 7 | 5, 6, 11, 13, 17, 19, 20 |
| 运营 | 4 | 3, 7, 9, 16 |
| 财务 | 2 | 8, 15 |

## 难度分布

| 难度 | 数量 | 查询编号 |
|------|------|----------|
| 基础 | 7 | 2, 3, 4, 8, 9, 15, 16 |
| 中级 | 8 | 1, 5, 6, 7, 10, 11, 17, 19 |
| 高级 | 5 | 12, 13, 14, 18, 20 |

---

## 备注

- 所有查询使用 SQLite 3.x 语法编写
- 查询可以稍作修改后用于 PostgreSQL/MySQL
- 日期函数使用 SQLite 的 `DATE()`、`JULIANDAY()` 和 `strftime()` 函数
- 生产环境使用时，请在频繁过滤的列上添加适当的索引
- 查询 10 需要参数（`:application_id`）——测试时请替换为实际值
