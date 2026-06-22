# 数字借贷 - AI智能信贷审批助手

## 业务背景

本数据集模拟了一个**数字借贷平台的智能信贷审批系统**。当贷款申请提交后，AI Agent 会自动：
1. 从征信机构获取申请人的信用报告
2. 根据申请数据评估风控规则
3. 查找相似的历史案例作为参考
4. 为人工审批员生成审批建议

**目标用户：**
- **Text-to-SQL 演示**：业务分析师查询"过去30天各产品的拒绝率是多少？"
- **LLM Agent 演示**：AI助手帮助审批员检索相关数据并生成洞察
- **RAG 演示**：检索相似历史案例和风控策略文档

**Capital One 面试相关性：**
- 信用决策是 Capital One 的核心业务能力
- 展示对 LLM + Agent + 工具调用模式的理解
- 展现金融服务领域的真实数据建模能力

## 复杂度级别：高

- **表数量**：18 张表
- **总记录数**：~5,000+ 行
- **关系类型**：10+ 个外键关系，支持复杂 JOIN 和窗口函数

---

## 实体关系图

```mermaid
erDiagram
    %% 枚举表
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

    %% 核心业务表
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

    %% 审批流程表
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

    %% 扩展表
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

    %% 关系
    applicant ||--o{ credit_report : "拥有"
    applicant ||--o| employment_info : "拥有"
    applicant ||--o{ loan_application : "提交"

    employment_type ||--o{ employment_info : "分类"

    loan_product ||--o{ loan_application : "提供"
    loan_purpose ||--o{ loan_application : "描述"
    application_status ||--o{ loan_application : "跟踪"

    loan_application ||--o{ rule_evaluation : "触发"
    loan_application ||--o| approval_decision : "接收"
    loan_application ||--o{ approval_history : "记录"
    loan_application ||--o{ document : "需要"
    loan_application ||--o{ fraud_flag : "可能有"
    loan_application ||--o{ similar_case : "关联"

    risk_rule ||--o{ rule_evaluation : "评估"
    decision_type ||--o{ approval_decision : "分类"
    risk_level ||--o{ approval_decision : "评级"

    application_status ||--o{ approval_history : "从"
    application_status ||--o{ approval_history : "到"
```

---

## 表定义

### 1. application_status（申请状态）

**描述**：贷款申请生命周期状态枚举

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 状态代码（PENDING, IN_REVIEW, APPROVED 等） |
| name | VARCHAR(50) | NOT NULL | 可读的状态名称 |
| description | TEXT | | 状态含义的详细描述 |

**示例数据：**

| id | code | name | description |
|----|------|------|-------------|
| 1 | PENDING | 待审核 | 申请已提交，等待初审 |
| 2 | IN_REVIEW | 审核中 | 申请正在被审批员审核 |
| 3 | APPROVED | 已批准 | 申请已批准，等待放款 |
| 4 | DECLINED | 已拒绝 | 申请被拒绝 |

---

### 2. employment_type（雇佣类型）

**描述**：用于收入评估的雇佣状态类型

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 雇佣类型代码 |
| name | VARCHAR(50) | NOT NULL | 雇佣类型名称 |

**示例数据：**

| id | code | name |
|----|------|------|
| 1 | FULL_TIME | 全职员工 |
| 2 | SELF_EMPLOYED | 自雇 |
| 3 | RETIRED | 退休 |

---

### 3. loan_purpose（贷款用途）

**描述**：用于分类和合规的贷款用途枚举

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(30) | UNIQUE, NOT NULL | 用途代码 |
| name | VARCHAR(100) | NOT NULL | 用途名称 |
| description | TEXT | | 详细说明 |

**示例数据：**

| id | code | name | description |
|----|------|------|-------------|
| 1 | HOME_PURCHASE | 购房 | 购买自住房产 |
| 5 | DEBT_CONSOLIDATION | 债务整合 | 整合多笔债务 |

---

### 4. decision_type（决策类型）

**描述**：审批决策类型（自动 vs 人工）

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(30) | UNIQUE, NOT NULL | 决策类型代码 |
| name | VARCHAR(50) | NOT NULL | 决策类型名称 |
| is_auto | BOOLEAN | NOT NULL | 是否为自动决策 |

**示例数据：**

| id | code | name | is_auto |
|----|------|------|---------|
| 1 | AUTO_APPROVE | 自动批准 | true |
| 3 | MANUAL_APPROVE | 人工批准 | false |

---

### 5. risk_level（风险等级）

**描述**：基于风险评分的风险分类等级

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 风险等级代码 |
| name | VARCHAR(50) | NOT NULL | 风险等级名称 |
| score_min | INTEGER | NOT NULL | 该等级的最低分 |
| score_max | INTEGER | NOT NULL | 该等级的最高分 |
| color | VARCHAR(20) | | UI 显示颜色 |

**示例数据：**

| id | code | name | score_min | score_max | color |
|----|------|------|-----------|-----------|-------|
| 1 | VERY_LOW | 极低风险 | 0 | 200 | green |
| 4 | HIGH | 高风险 | 601 | 800 | orange |

---

### 6. loan_product（贷款产品）

**描述**：可用的贷款产品及其条款和资格要求

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 产品代码 |
| name | VARCHAR(100) | NOT NULL | 产品名称 |
| description | TEXT | | 产品描述 |
| min_amount | FLOAT | NOT NULL | 最低贷款金额 |
| max_amount | FLOAT | NOT NULL | 最高贷款金额 |
| min_term_months | INTEGER | NOT NULL | 最短贷款期限 |
| max_term_months | INTEGER | NOT NULL | 最长贷款期限 |
| base_interest_rate | FLOAT | NOT NULL | 基准年利率（%） |
| min_credit_score | INTEGER | NOT NULL | 最低 FICO 信用分要求 |
| is_active | BOOLEAN | DEFAULT true | 产品是否在售 |
| created_at | DATETIME | | 产品创建时间 |

**示例数据：**

| id | code | name | min_amount | max_amount | base_interest_rate | min_credit_score |
|----|------|------|------------|------------|-------------------|------------------|
| 1 | MORTGAGE_30Y | 30年固定利率房贷 | 50000 | 2000000 | 6.5 | 620 |
| 5 | PERSONAL | 个人贷款 | 1000 | 50000 | 9.99 | 640 |

---

### 7. risk_rule（风控规则）

**描述**：用于自动决策的风险评估规则

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| rule_code | VARCHAR(30) | UNIQUE, NOT NULL | 规则标识符 |
| name | VARCHAR(200) | NOT NULL | 规则名称 |
| description | TEXT | | 规则说明 |
| category | VARCHAR(50) | | 规则类别（信用/收入/欺诈/合规） |
| severity | VARCHAR(20) | | 规则严重程度（提示/警告/强制拒绝） |
| condition_sql | TEXT | | 类 SQL 条件表达式 |
| action | VARCHAR(50) | | 触发时的动作（标记/减额/拒绝） |
| is_active | BOOLEAN | DEFAULT true | 规则是否启用 |
| version | INTEGER | DEFAULT 1 | 规则版本号 |
| created_at | DATETIME | | 规则创建时间 |
| updated_at | DATETIME | | 最后更新时间 |

**示例数据：**

| id | rule_code | name | category | severity | action |
|----|-----------|------|----------|----------|--------|
| 1 | CREDIT_SCORE_MIN | 最低信用分检查 | credit | hard_stop | reject |
| 6 | DTI_MAX | 最高债务收入比 | income | hard_stop | reject |
| 10 | VELOCITY_CHECK | 申请频率检查 | fraud | warning | flag |

---

### 8. applicant（申请人）

**描述**：贷款申请人的个人信息

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| ssn_last4 | VARCHAR(4) | NOT NULL | SSN 后 4 位 |
| first_name | VARCHAR(50) | NOT NULL | 名 |
| last_name | VARCHAR(50) | NOT NULL | 姓 |
| email | VARCHAR(255) | NOT NULL | 电子邮箱 |
| phone | VARCHAR(20) | | 电话号码 |
| date_of_birth | DATE | NOT NULL | 出生日期 |
| address_line1 | VARCHAR(255) | | 街道地址 |
| address_line2 | VARCHAR(255) | | 公寓/套房 |
| city | VARCHAR(100) | | 城市 |
| state | VARCHAR(2) | | 美国州代码 |
| zip_code | VARCHAR(10) | | 邮政编码 |
| created_at | DATETIME | | 记录创建时间 |

**外键**：无

**示例数据：**

| id | first_name | last_name | email | state | date_of_birth |
|----|------------|-----------|-------|-------|---------------|
| 1 | John | Smith | jsmith@email.com | CA | 1985-03-15 |
| 2 | Sarah | Johnson | sjohnson@email.com | TX | 1990-07-22 |

---

### 9. credit_report（信用报告）

**描述**：包含 FICO 分数和信用历史的征信报告

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | 关联的申请人 |
| bureau | VARCHAR(20) | NOT NULL | 征信机构（Experian/Equifax/TransUnion） |
| fico_score | INTEGER | NOT NULL | FICO 信用分（300-850） |
| total_accounts | INTEGER | | 信用账户总数 |
| open_accounts | INTEGER | | 当前开放账户数 |
| total_balance | FLOAT | | 未偿还余额总额 |
| total_credit_limit | FLOAT | | 可用信用总额 |
| utilization_ratio | FLOAT | | 信用利用率（0-100%） |
| delinquent_accounts | INTEGER | | 逾期账户数 |
| public_records | INTEGER | | 破产、判决等公共记录 |
| inquiries_last_6mo | INTEGER | | 近 6 个月信用查询次数 |
| oldest_account_age_months | INTEGER | | 最老账户年龄 |
| report_date | DATETIME | NOT NULL | 报告获取时间 |
| raw_data | TEXT | | 原始 JSON 响应 |

**外键：**
- `applicant_id` → `applicant.id`

**示例数据：**

| id | applicant_id | bureau | fico_score | utilization_ratio | delinquent_accounts |
|----|--------------|--------|------------|-------------------|---------------------|
| 1 | 1 | Experian | 742 | 23.5 | 0 |
| 2 | 1 | Equifax | 738 | 24.1 | 0 |
| 3 | 2 | TransUnion | 651 | 67.2 | 1 |

---

### 10. employment_info（就业信息）

**描述**：申请人的就业和收入信息

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | 关联的申请人 |
| employment_type_id | INTEGER | FK → employment_type.id, NOT NULL | 雇佣类型 |
| employer_name | VARCHAR(200) | | 当前雇主 |
| job_title | VARCHAR(100) | | 职位 |
| annual_income | FLOAT | NOT NULL | 申报年收入 |
| monthly_income | FLOAT | NOT NULL | 月收入（年收入/12） |
| employment_start_date | DATE | | 当前雇主入职日期 |
| is_verified | BOOLEAN | DEFAULT false | 收入是否已验证 |
| verification_date | DATETIME | | 验证时间 |
| verification_method | VARCHAR(50) | | 验证方式 |

**外键：**
- `applicant_id` → `applicant.id`
- `employment_type_id` → `employment_type.id`

**示例数据：**

| id | applicant_id | employer_name | annual_income | is_verified | verification_method |
|----|--------------|---------------|---------------|-------------|---------------------|
| 1 | 1 | Google LLC | 185000.00 | true | paystub |
| 2 | 2 | 自雇 | 72000.00 | true | tax_return |

---

### 11. loan_application（贷款申请）

**描述**：包含所有请求详情的贷款申请核心表

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_number | VARCHAR(20) | UNIQUE, NOT NULL | 唯一申请编号 |
| applicant_id | INTEGER | FK → applicant.id, NOT NULL | 申请人 |
| product_id | INTEGER | FK → loan_product.id, NOT NULL | 贷款产品 |
| purpose_id | INTEGER | FK → loan_purpose.id, NOT NULL | 贷款用途 |
| status_id | INTEGER | FK → application_status.id, NOT NULL | 当前状态 |
| requested_amount | FLOAT | NOT NULL | 申请金额 |
| requested_term_months | INTEGER | NOT NULL | 申请期限 |
| approved_amount | FLOAT | | 最终批准金额 |
| approved_term_months | INTEGER | | 最终批准期限 |
| approved_interest_rate | FLOAT | | 最终年利率 |
| monthly_payment | FLOAT | | 计算的月还款额 |
| debt_to_income_ratio | FLOAT | | 债务收入比（%） |
| channel | VARCHAR(20) | | 申请渠道（网页/移动端/网点） |
| ip_address | VARCHAR(45) | | 申请 IP 地址 |
| device_fingerprint | VARCHAR(100) | | 设备标识 |
| submitted_at | DATETIME | NOT NULL | 提交时间 |
| decision_at | DATETIME | | 决策时间 |
| funded_at | DATETIME | | 放款时间 |
| created_at | DATETIME | | 记录创建时间 |

**外键：**
- `applicant_id` → `applicant.id`
- `product_id` → `loan_product.id`
- `purpose_id` → `loan_purpose.id`
- `status_id` → `application_status.id`

**示例数据：**

| id | application_number | applicant_id | product_id | requested_amount | status_id | channel |
|----|--------------------|--------------|------------|------------------|-----------|---------|
| 1 | APP20240101000001 | 1 | 5 | 25000.00 | 3 | web |
| 2 | APP20240115000002 | 2 | 3 | 35000.00 | 4 | mobile |

---

### 12. rule_evaluation（规则评估）

**描述**：每个申请的风控规则评估记录

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | 被评估的申请 |
| rule_id | INTEGER | FK → risk_rule.id, NOT NULL | 被评估的规则 |
| triggered | BOOLEAN | NOT NULL | 是否满足规则条件 |
| trigger_value | VARCHAR(255) | | 触发规则的实际值 |
| threshold_value | VARCHAR(255) | | 规则阈值 |
| evaluated_at | DATETIME | NOT NULL | 评估时间 |

**外键：**
- `application_id` → `loan_application.id`
- `rule_id` → `risk_rule.id`

**示例数据：**

| id | application_id | rule_id | triggered | trigger_value | threshold_value |
|----|----------------|---------|-----------|---------------|-----------------|
| 1 | 1 | 1 | false | 742 | 640 |
| 2 | 2 | 6 | true | 47.2 | 43.0 |

---

### 13. approval_decision（审批决策）

**描述**：包含 AI 建议的最终审批决策

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | 申请 |
| decision_type_id | INTEGER | FK → decision_type.id, NOT NULL | 自动 vs 人工 |
| risk_level_id | INTEGER | FK → risk_level.id, NOT NULL | 风险分类 |
| risk_score | INTEGER | | 计算的风险分（0-1000） |
| is_approved | BOOLEAN | NOT NULL | 最终决策 |
| decision_reason | TEXT | | 决策说明 |
| decline_codes | VARCHAR(255) | | 逗号分隔的拒绝原因代码 |
| reviewer_id | VARCHAR(50) | | 人工审批员（如为人工） |
| ai_recommendation | TEXT | | AI Agent 的建议文本 |
| ai_confidence | FLOAT | | AI 置信度（0-1） |
| decision_at | DATETIME | NOT NULL | 决策时间 |

**外键：**
- `application_id` → `loan_application.id`
- `decision_type_id` → `decision_type.id`
- `risk_level_id` → `risk_level.id`

**示例数据：**

| id | application_id | is_approved | ai_recommendation | ai_confidence |
|----|----------------|-------------|-------------------|---------------|
| 1 | 1 | true | 基于良好的信用历史和稳定收入，建议以标准利率批准。 | 0.92 |
| 2 | 2 | false | DTI 比率较高但还款记录优秀。建议拒绝。 | 0.78 |

---

### 14. approval_history（审批历史）

**描述**：申请状态流转的审计追踪

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | 申请 |
| from_status_id | INTEGER | FK → application_status.id | 原状态 |
| to_status_id | INTEGER | FK → application_status.id, NOT NULL | 新状态 |
| action | VARCHAR(50) | NOT NULL | 执行的操作 |
| actor_type | VARCHAR(20) | | 操作者类型（系统/Agent/人工） |
| actor_id | VARCHAR(50) | | 操作者标识 |
| notes | TEXT | | 附加说明 |
| created_at | DATETIME | | 流转时间 |

**外键：**
- `application_id` → `loan_application.id`
- `from_status_id` → `application_status.id`
- `to_status_id` → `application_status.id`

---

### 15. similar_case（相似案例）

**描述**：预计算的相似历史案例，供 Agent 检索

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| source_application_id | INTEGER | FK → loan_application.id, NOT NULL | 当前申请 |
| similar_application_id | INTEGER | FK → loan_application.id, NOT NULL | 相似的历史申请 |
| similarity_score | FLOAT | NOT NULL | 相似度分数（0-1） |
| matching_factors | TEXT | | JSON：匹配的因素 |
| computed_at | DATETIME | NOT NULL | 计算时间 |

**外键：**
- `source_application_id` → `loan_application.id`
- `similar_application_id` → `loan_application.id`

---

### 16. document（申请材料）

**描述**：随申请上传的支持文件

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | 申请 |
| doc_type | VARCHAR(50) | NOT NULL | 文档类型（收入证明、身份证等） |
| file_name | VARCHAR(255) | NOT NULL | 原始文件名 |
| file_size_bytes | INTEGER | | 文件大小 |
| mime_type | VARCHAR(50) | | MIME 类型 |
| ocr_extracted_text | TEXT | | OCR 提取的文本 |
| verification_status | VARCHAR(20) | | 待验证/已验证/已拒绝 |
| uploaded_at | DATETIME | NOT NULL | 上传时间 |
| verified_at | DATETIME | | 验证时间 |

**外键：**
- `application_id` → `loan_application.id`

---

### 17. fraud_flag（欺诈标记）

**描述**：申请的欺诈检测警报

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| application_id | INTEGER | FK → loan_application.id, NOT NULL | 被标记的申请 |
| flag_type | VARCHAR(50) | NOT NULL | 类型（身份/收入/地址/设备/频率） |
| severity | VARCHAR(20) | NOT NULL | 严重程度（低/中/高/严重） |
| description | TEXT | NOT NULL | 标记说明 |
| evidence | TEXT | | JSON 格式的证据详情 |
| is_resolved | BOOLEAN | DEFAULT false | 是否已解决 |
| resolution_notes | TEXT | | 解决方式说明 |
| flagged_at | DATETIME | NOT NULL | 标记时间 |
| resolved_at | DATETIME | | 解决时间 |

**外键：**
- `application_id` → `loan_application.id`

---

### 18. audit_log（审计日志）

**描述**：用于合规的系统级审计追踪

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| entity_type | VARCHAR(50) | NOT NULL | 实体类型（申请/申请人/决策） |
| entity_id | INTEGER | NOT NULL | 实体 ID |
| action | VARCHAR(50) | NOT NULL | 操作（创建/更新/查看/批准/拒绝） |
| actor_type | VARCHAR(20) | NOT NULL | 操作者类型（系统/Agent/人工/API） |
| actor_id | VARCHAR(50) | | 操作者标识 |
| old_value | TEXT | | 原值（JSON） |
| new_value | TEXT | | 新值（JSON） |
| ip_address | VARCHAR(45) | | 请求 IP |
| user_agent | VARCHAR(500) | | 浏览器/客户端信息 |
| created_at | DATETIME | | 日志时间 |

---

## 数据生成规则

### 业务逻辑约束

1. **信用分范围**：FICO 分数 300-850，符合真实分布（中位数约 700）
2. **DTI 计算**：debt_to_income_ratio = (月债务 / 月收入) * 100
3. **审批逻辑**：
   - 整体约 60% 批准率
   - 低风险档案自动批准（FICO > 720，DTI < 35%）
   - 边界案例人工审核
4. **时间顺序**：submitted_at < decision_at < funded_at
5. **产品-用途对应**：房贷对应购房/再融资，车贷对应购车等
6. **状态分布**：约 40% 批准，25% 拒绝，10% 已放款，其余为各种状态

### Faker 生成策略

| 字段模式 | Faker 方法 | 备注 |
|----------|------------|------|
| email | `fake.unique.email()` | 每个申请人唯一 |
| phone | `fake.phone_number()` | 美国格式 |
| name | `fake.first_name()`, `fake.last_name()` | 分开的字段 |
| address | `fake.street_address()` | 完整街道地址 |
| state | 从 US_STATES 列表随机 | 2位州代码 |
| date (过去) | `fake.date_between('-2y', 'today')` | 过去 2 年 |
| datetime | `fake.date_time_between('-18m', 'now')` | 过去 18 个月 |
| amount | `random.uniform(min, max)` | 产品特定范围 |
| credit_score | `random.randint(520, 820)` | 符合真实分布 |

---

## 文件清单

| 序号 | 文件名 | 表名 | 行数 | 依赖 |
|------|--------|------|------|------|
| 01 | 01_application_status.tsv | application_status | 7 | 无 |
| 02 | 02_employment_type.tsv | employment_type | 7 | 无 |
| 03 | 03_loan_purpose.tsv | loan_purpose | 11 | 无 |
| 04 | 04_decision_type.tsv | decision_type | 5 | 无 |
| 05 | 05_risk_level.tsv | risk_level | 5 | 无 |
| 06 | 06_loan_product.tsv | loan_product | 8 | 无 |
| 07 | 07_risk_rule.tsv | risk_rule | 16 | 无 |
| 08 | 08_applicant.tsv | applicant | 500 | 无 |
| 09 | 09_credit_report.tsv | credit_report | ~800 | applicant |
| 10 | 10_employment_info.tsv | employment_info | 500 | applicant, employment_type |
| 11 | 11_loan_application.tsv | loan_application | 800 | applicant, loan_product, loan_purpose, application_status |
| 12 | 12_rule_evaluation.tsv | rule_evaluation | ~8000 | loan_application, risk_rule |
| 13 | 13_approval_decision.tsv | approval_decision | 800 | loan_application, decision_type, risk_level |
| 14 | 14_approval_history.tsv | approval_history | ~2500 | loan_application, application_status |
| 15 | 15_similar_case.tsv | similar_case | 1000 | loan_application |
| 16 | 16_document.tsv | document | ~2000 | loan_application |
| 17 | 17_fraud_flag.tsv | fraud_flag | ~80 | loan_application |
| 18 | 18_audit_log.tsv | audit_log | 2000 | 无（通过 type/id 引用实体） |

**总计**：18 张表，约 18,000+ 行数据

---

## 数据库 Schema（SQLite DDL）

```sql
-- 枚举表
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

-- 核心业务表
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

-- 审批流程表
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

-- 扩展表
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
