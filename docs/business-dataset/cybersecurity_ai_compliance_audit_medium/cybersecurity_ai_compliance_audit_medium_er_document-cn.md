# 网络安全 - AI合规审计系统

## 业务背景

本数据集模拟企业级 AI 合规审计系统，面向在生产环境部署 AI/ML 模型的组织。该系统帮助企业追踪和管理 AI 系统的合规性，包括 NIST AI RMF、GDPR、HIPAA 等框架的合规控制措施，以及 AI 模型的风险评估、安全事件管理和整改行动工作流。

主要用户包括 AI 安全工程师、合规审计师、MLOps 工程师和风险管理人员。这些数据可用于构建合规仪表盘、生成审计报告、追踪风险缓解进度，以及进行安全事件分析。

## 复杂度级别: Medium

- **表数量:** 11 个表
- **总记录数:** ~1,399 行
- **关系类型:** 多个 1:N 外键关系，1 个 M:N 桥接表（`model_control_assessment`），含枚举表和可选外键

## 时间锚点说明

为避免数据集"时间过期"导致 SQL 查询失去判别力（例如 Query 19 用 `julianday('now')` 与历史快照日期对比），所有日期字段均在生成器运行时刻基于 `datetime.now()` 动态回推。这意味着每次重新运行生成器时绝对日期会更新，但与"今天"的相对偏移保持一致。

---

## 虚构公司画像

**Sentinel AI Governance**（简称 "Sentinel"）是一家虚构的北美 SaaS 公司，为在生产环境部署 AI/ML 模型的中大型企业提供 **AI 合规审计与治理平台**。Sentinel 同时充当客户内部"AI 合规中枢"的角色 —— 把分散在 MLOps 工具、安全工单系统、合规电子表格里的"模型 × 控制项 × 证据 × 整改"信息整合到一个数据底座上，让 CISO 季度汇报、Compliance Auditor 框架审计、Risk Manager 整改追踪都能基于同一份事实数据进行。

| 维度 | 设定 |
|------|------|
| 客户画像 | 银行（受 SR 11-7 与 GDPR 约束）、医院与保险（HIPAA）、SaaS 公司（SOC 2 Type II） |
| 客户规模 | 中大型企业，部署 30–200 个生产 AI 模型 |
| 平台定位 | "Compliance Single Source of Truth" —— 不替代 MLOps / SIEM，而是聚合证据 |
| 监管覆盖 | NIST AI RMF、GDPR、HIPAA、OWASP AI Top 10、ISO 27001、SOC 2 |
| 数据时间范围 | 过去 ~18 个月的历史活动 + 当前正在进行的事件与整改 |

本数据集模拟 Sentinel 平台上**单一客户租户**的快照：30 名内部用户、50 个被治理的 AI 模型、6 个合规框架下的 100 个控制项、对这些模型做过的评估与发现的事件、以及对应的整改进度。

> **规模澄清:** 上表中"客户规模 30-200 个生产模型"描述的是 Sentinel 这家虚构公司的**客户画像区间**,不是本数据集自身的规模。本数据集模拟的是这个区间**下端**的一个单租户快照（50 模型，其中约 12 个 `production` 环境）—— 对应一家刚开始 AI 治理的中型企业，或大企业的某个事业部。

---

## 业务驱动力与监管背景

为什么 2024–2026 是 AI 合规审计需求爆发期？把背景一次性说清楚，有助于理解本数据集对应真实世界什么需求：

- **NIST AI RMF 1.0**（2023-01 发布）成为美国监管 AI 风险的事实参考框架，明确要求"风险识别 → 评估 → 缓解 → 治理"全链路留痕。
- **欧盟 AI Act**（2024 通过、2026 起分阶段生效）要求高风险 AI 系统留存技术文档、风险评估、上市后监测记录。
- **加州 SB 1047**（2024 关于前沿模型安全的提案）触发美国大企业内部"合规先行"压力。
- **SR 11-7**（美联储与 OCC 模型风险管理指引）原本只覆盖银行的统计模型，但 LLM 进入信贷与反欺诈链路后，被监管机构延伸解读到 AI 模型。
- **GDPR Article 22**（自动化决策的解释权）+ **HIPAA**（医疗数据保护）共同把"模型对个人数据的处理"纳入审计范围。
- **SOC 2 Type II**（持续运营有效性审计）对 SaaS 公司的 AI 模型审计留痕提出了具体要求。

这些监管堆积起来的直接结果：每家中大型企业都需要一个"中心账本"来回答 "**哪个模型，在哪个控制项下，被谁评估过，结论是什么，证据在哪里**" —— 这就是 `model_control_assessment` 桥接表存在的根本原因，也是本数据集的设计核心。

---

## 角色画像（Personas）

数据集中的 8 个 `user.role` 可以按"决策层级 × 关心维度"映射到 5 类 persona。每类 persona 有自己的日常活动、关心的 KPI 与最常用的查询编号：

| Persona | 包含的 role | 日常活动 | 关心的指标 | 常用查询 |
|---------|-----------|---------|----------|---------|
| **Executive / C-Level**<br/>(CISO / CTO) | （非 user 表角色，由汇报关系映射） | 季度董事会汇报、监管沟通、预算决策 | 高风险模型占比、未关闭 CRITICAL 事件、整体合规率 | Q1, Q17, Q20 |
| **Compliance Manager** | Compliance Auditor (管理职) | 框架审计进度、覆盖率追踪、向 CIO 汇报 | Coverage Rate、Compliance Rate、Audit Coverage Gap | Q2, Q14, Q19 |
| **Risk Manager** | Risk Manager | 风险评分管理、整改决策、单点风险识别 | NOT_STARTED 高风险数、模型所有者集中度 | Q3, Q11 |
| **Operations / Frontline** | MLOps Engineer、DevOps Engineer、Compliance Auditor (执行职) | 每日整改跟进、逾期催办、晨会站会 | 高优先级待办、逾期天数、完成率 | Q5, Q8, Q9, Q13, Q18 |
| **Analyst / Investigator** | Security Analyst、Data Scientist、Product Manager | 事件趋势分析、根因调查、跨实体取证 | 事件月度趋势、type×severity 矩阵、用户操作时间线 | Q4, Q6, Q10, Q12, Q15, Q16 |
| **HR / Org** | 部门管理者（外部接口） | 账户清理、活跃度评估 | 部门活跃率 | Q7 |

> **注：** "Executive" 不是 `user.role` 中的枚举值，而是由汇报关系隐含的高层角色，本数据集中通过查询而非数据建模表达。

---

## 能力矩阵（Capability Matrix）

本数据集支持以下 7 大类分析能力。每个能力涉及若干表，构成一条独立的"问题链路"：

| 能力 | 业务问题示例 | 涉及的表 |
|------|------------|---------|
| **合规仪表盘** | "高风险模型占比、未缓解风险数、未关闭事件、逾期整改" | ai_model, risk_assessment, security_incident, remediation_action, control_status |
| **框架合规度评估** | "NIST AI RMF 评估覆盖了多少控制项？合规率多少？" | compliance_framework, compliance_control, model_control_assessment |
| **风险评分链路** | "哪些模型的 risk_score 最高？平均 likelihood × impact × weight 是多少？" | ai_model, risk_assessment, risk_category |
| **事件响应工作流** | "事件 MTTR、type×severity 分布、根因分析" | security_incident, remediation_action, control_status |
| **整改追踪** | "整改完成率、逾期清单、负责人工作量" | remediation_action, control_status, compliance_control, user |
| **审计取证** | "某用户做过哪些操作？某实体何时被谁修改？" | audit_log, user, ai_model |
| **模型治理** | "模型注册到首次审计周期、长期未审计的模型" | ai_model, model_control_assessment, user |

---

## 时间分层（Temporal Layers）

数据集中的时间数据可以按"历史—当前—未来窗口"分为三层。理解这三层有助于设计查询：

| 层 | 时间窗口 | 包含的实体 | 典型查询 |
|---|---------|---------|---------|
| **历史基线** | 距今 12–18 个月 | 已 RESOLVED/CLOSED 的事件、已 COMPLETED 的整改、历史评估 | Q4 (月度趋势), Q8 (MTTR) |
| **当前活跃** | 距今 0–6 个月 | OPEN/INVESTIGATING/CONTAINED 事件、IN_PROGRESS/PENDING 整改、近期评估 | Q3, Q9, Q13, Q20 |
| **未审计窗口** | 距今 6+ 个月或 NULL | 长期未审计的活跃模型 | Q19 |
| **未来计划** | 距今 +1～90 天 | remediation_action.due_date 之后未到期、next_review_date | Q9 (days_until_due) |

由于动态时间锚点机制，每次重跑生成器，这三层会整体向"今天"滑动，但相对结构保持不变。

---

## KPI 字典

下表是 Sentinel 平台的核心 KPI。每个 KPI 写明：公式（用数据集中的实际字段）、业务解读、对应的 SQL 查询编号：

| KPI | 公式 | 解读 | 对应查询 |
|-----|------|------|---------|
| **Assessment Coverage Rate** | `COUNT(DISTINCT mca.control_id) / COUNT(DISTINCT cc.id)` | 框架下已评估控制项占比，衡量"审计是否做完" | Q14 |
| **Compliance Rate**<br/>(applicable scope) | `SUM(status=COMPLIANT) / SUM(status != NOT_APPLICABLE)` | 在适用范围内的合规健康度。**分母排除 NOT_APPLICABLE** | Q14 |
| **Audit Coverage Gap** | `COUNT(active_models WHERE last_audit_date IS NULL OR julianday('now') - julianday(last_audit_date) > 180)` | 长期未审计的活跃模型数。健康值应 < 30% | Q19 |
| **MTTR** (Mean Time To Resolve) | `AVG((julianday(resolved_at) - julianday(reported_at)) * 24)` 小时 | 事件平均解决时间，关键 SLA 指标 | Q8 |
| **Remediation Completion Rate** | `SUM(status_id=3) / COUNT(*)` | 整改完成率，运营 KPI | Q5 |
| **High-Risk Model Share** | `COUNT(risk_tier IN ('CRITICAL','HIGH')) / COUNT(*)` 活跃模型 | 高风险模型占比，董事会指标 | Q1, Q17, Q20 |
| **Risk Score** | `likelihood_score × impact_score × severity_weight` | 单条评估的综合风险评分（取值 0.9 ~ 45） | Q3, Q6, Q11, Q17 |
| **Overdue Remediation Count** | `COUNT(due_date < date('now') AND is_terminal=0)` | 逾期整改数，每周向管理层汇报 | Q13, Q20 |
| **Open Incident Count** | `COUNT(status NOT IN ('RESOLVED','CLOSED'))` | 未关闭事件数 | Q20 |
| **Owner Concentration Risk** | `单个 owner 名下 CRITICAL+HIGH 模型数` | 模型所有者的单点风险 | Q11 |
| **Assignee Workload** | `COUNT(*) PER assigned_to_id` | 整改负责人分配数，衡量是否过载 | Q18 |

---

## 数字快照（实际分布参考）

本数据集 1,399 行实际分布的关键数字（基于固定 RANDOM_SEED=42，实际值随重跑略有 ±5% 波动）：

### 实体规模

| 实体 | 行数 | 备注 |
|------|------|------|
| 合规框架 | 6 | NIST AI RMF / GDPR / HIPAA / OWASP_AI / ISO 27001 / SOC 2 |
| 风险类别 | 8 | 含 ADVERSARIAL（权重最高 1.8）、EXPLAINABILITY（最低 0.9） |
| 用户 | 30 | 跨 8 个 role / 6 个 department |
| AI 模型 | 50 | 其中 ~12 个 `production` 环境 |
| 合规控制项 | 100 | 分布在 6 个框架下，覆盖 6 个 category |
| 风险评估 | 200 | 平均每个模型 ~4 条 risk_assessment |
| 模型×控制项评估 (MCA) | 300 | 覆盖 100 个控制项中的 ~94 个，所有 (model,control) 对唯一 |
| 审计日志 | 500 | 跨 11 个 action_type，多态指向 8 个 entity_type |
| 安全事件 | 80 | 跨 8 个 incident_type、4 档 severity |
| 整改行动 | 120 | 60% 由事件触发、40% 由风险评估触发，**XOR 严格** |

### 关键比率（参考值）

| 指标 | 实际范围 | 设计目标 |
|------|---------|---------|
| 高风险模型占比 | ~30–40% | 加权分布预期 40% (HIGH+CRITICAL) |
| Query 19 命中率（需审计模型） | ~20–25% | 设计目标 20–30%，保留判别力 |
| Compliance Rate（按框架） | ~45–65% | 反映"发现问题多 vs 整改健康" |
| MCA NOT_APPLICABLE 占比 | ~9–10% | 加权 10% |
| 整改完成率 | ~18–20% | 5 状态均匀分布下的 COMPLETED 占比 |
| 已 RESOLVED+CLOSED 事件占比 | ~40% | 均匀分布的 2/5 = 40%（接受为简化） |
| 互斥规则违例 | 0 | XOR 严格保证 |
| 时序违例 | 0 | 跨表派生强约束 |

### 时间跨度（动态锚点下的典型分布）

| 字段 | 分布 |
|------|------|
| user.created_at | 距今 2 个月 – 2 年 |
| ai_model.created_at | 距今 1 个月 – 1.5 年 |
| security_incident.reported_at | 距今 0 – 12 个月 |
| risk_assessment.assessed_at | 距今 0 – 12 个月 |
| remediation_action.created_at | 上游事件/评估之后 + 1–30 天 |
| remediation_action.completed_at | 始终 ≤ NOW（双重夹回保证） |

---

## 典型业务场景（用户故事）

下面 5 个场景把数据集"放回"真实日常工作流，帮助理解为什么 11 张表的组合能支撑这些场景：

### 场景 1：周一晨会 — 运营经理
"这周有多少整改逾期？谁负责得最多？高优先级里有什么紧急的？"
→ Query 13（逾期清单）+ Query 18（负责人工作量）+ Query 9（高优先级未完成）

### 场景 2：季度董事会 — CISO 汇报
"我们高风险模型占比多少？CRITICAL 事件有多少没关？未来 6 个月合规风险敞口在哪里？"
→ Query 20（关键指标仪表盘）+ Query 1（高风险概览）+ Query 17（生产环境风险汇总）

### 场景 3：新框架上线 — Compliance Manager
"我们对 NIST AI RMF 的控制项评估覆盖了多少？合规率多少？哪些控制项还没评估？"
→ Query 14（框架覆盖率与符合率）+ Query 2（框架控制项分布）+ Query 19（审计覆盖检查）

### 场景 4：事件响应 — Security Analyst
"上个月 PROMPT_INJECTION 事件多少？平均多久解决？事件类型与严重度的关系？"
→ Query 4（月度趋势）+ Query 8（MTTR）+ Query 15（type×severity 交叉）

### 场景 5：合规取证 — Compliance Auditor
"用户 ID=5 上个月做了哪些操作？是否有未授权的 EXPORT？" + "未缓解的高风险评估有哪些？"
→ Query 16（用户操作追踪）+ Query 10（操作类型分布）+ Query 3（未缓解高风险）

---

## 实体关系图

```mermaid
erDiagram
    COMPLIANCE_FRAMEWORK ||--o{ COMPLIANCE_CONTROL : "定义"
    RISK_CATEGORY ||--o{ RISK_ASSESSMENT : "分类"
    CONTROL_STATUS ||--o{ REMEDIATION_ACTION : "追踪"
    USER ||--o{ AI_MODEL : "拥有"
    USER ||--o{ RISK_ASSESSMENT : "执行"
    USER ||--o{ AUDIT_LOG : "生成"
    USER ||--o{ SECURITY_INCIDENT : "报告"
    USER ||--o{ REMEDIATION_ACTION : "负责"
    USER ||--o{ MODEL_CONTROL_ASSESSMENT : "评估"
    AI_MODEL ||--o{ RISK_ASSESSMENT : "被评估"
    AI_MODEL ||--o{ AUDIT_LOG : "被记录"
    AI_MODEL ||--o{ SECURITY_INCIDENT : "受影响"
    AI_MODEL ||--o{ MODEL_CONTROL_ASSESSMENT : "受评估"
    COMPLIANCE_CONTROL ||--o{ MODEL_CONTROL_ASSESSMENT : "被评估"
    SECURITY_INCIDENT ||--o{ REMEDIATION_ACTION : "触发"
    RISK_ASSESSMENT ||--o{ REMEDIATION_ACTION : "触发"
    COMPLIANCE_CONTROL ||--o{ REMEDIATION_ACTION : "实施"

    COMPLIANCE_FRAMEWORK {
        int id PK
        string code UK
        string name
        text description
        string version
        datetime effective_date
    }

    RISK_CATEGORY {
        int id PK
        string code UK
        string name
        float severity_weight
        text description
    }

    CONTROL_STATUS {
        int id PK
        string code UK
        string name
        boolean is_terminal
    }

    USER {
        int id PK
        string email UK
        string full_name
        string role
        string department
        boolean is_active
        datetime created_at
    }

    AI_MODEL {
        int id PK
        string model_name
        string version
        string model_type
        string deployment_env
        int owner_id FK
        string risk_tier
        text description
        datetime created_at
        datetime last_audit_date
        boolean is_active
    }

    COMPLIANCE_CONTROL {
        int id PK
        string control_id UK
        int framework_id FK
        string name
        text description
        string category
        string priority
    }

    RISK_ASSESSMENT {
        int id PK
        int ai_model_id FK
        int risk_category_id FK
        int assessor_id FK
        int likelihood_score
        int impact_score
        float risk_score
        string mitigation_status
        text findings
        datetime assessed_at
    }

    MODEL_CONTROL_ASSESSMENT {
        int id PK
        int ai_model_id FK
        int control_id FK
        int assessor_id FK
        string compliance_status
        text evidence_summary
        datetime assessed_at
        datetime next_review_date
    }

    AUDIT_LOG {
        int id PK
        datetime timestamp
        int user_id FK
        int ai_model_id FK
        string action_type
        string entity_type
        int entity_id
        text details
        string ip_address
    }

    SECURITY_INCIDENT {
        int id PK
        string incident_id UK
        int ai_model_id FK
        int reported_by_id FK
        string incident_type
        string severity
        string status
        text description
        text root_cause
        datetime reported_at
        datetime resolved_at
    }

    REMEDIATION_ACTION {
        int id PK
        int incident_id FK
        int risk_assessment_id FK
        int control_id FK
        int assigned_to_id FK
        int status_id FK
        string title
        text description
        datetime due_date
        datetime created_at
        datetime completed_at
    }
```

---

## 表定义

### 1. compliance_framework

**描述:** 合规框架参考表，存储 NIST AI RMF、GDPR、HIPAA 等治理 AI 系统的合规标准。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 框架简码（如 NIST_AI_RMF） |
| name | VARCHAR(100) | NOT NULL | 框架全称 |
| description | TEXT | | 详细描述 |
| version | VARCHAR(20) | | 框架版本 |
| effective_date | DATETIME | | 生效日期 |

**外键:** 无

**完整枚举（6 条）:**

| id | code | 中文名 |
|----|------|-------|
| 1 | NIST_AI_RMF | NIST AI 风险管理框架 |
| 2 | GDPR | 欧盟通用数据保护条例 |
| 3 | HIPAA | 美国健康保险流通与责任法 |
| 4 | OWASP_AI | OWASP AI 安全 Top 10 |
| 5 | ISO_27001 | ISO/IEC 27001 信息安全 |
| 6 | SOC2 | SOC 2 Type II 审计标准 |

**简化说明（已知偏差）:** 真实世界中同一控制项可同时映射到多个框架（如 NIST AC-2 同时满足 ISO 27001）。Medium 复杂度下我们将 `compliance_control.framework_id` 简化为 1:N（每个控制只归属一个框架）。如要建模 M:N 框架映射，可独立扩展。

---

### 2. risk_category

**描述:** AI 系统风险类别枚举表，定义各类风险及其严重程度权重。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(30) | UNIQUE, NOT NULL | 类别代码 |
| name | VARCHAR(100) | NOT NULL | 类别名称 |
| severity_weight | FLOAT | NOT NULL | 风险评分权重（0.9-1.8） |
| description | TEXT | | 类别描述 |

**外键:** 无

**完整枚举（8 条）:**

| id | code | name | severity_weight |
|----|------|------|-----------------|
| 1 | DATA_PRIVACY | Data Privacy Violation | 1.5 |
| 2 | MODEL_BIAS | Algorithmic Bias | 1.3 |
| 3 | ADVERSARIAL | Adversarial Attack | 1.8 |
| 4 | DATA_DRIFT | Data Drift | 1.0 |
| 5 | MODEL_INVERSION | Model Inversion Attack | 1.6 |
| 6 | PROMPT_INJECTION | Prompt Injection | 1.7 |
| 7 | SUPPLY_CHAIN | Supply Chain Vulnerability | 1.4 |
| 8 | EXPLAINABILITY | Lack of Explainability | 0.9 |

---

### 3. control_status

**描述:** 控制措施状态枚举表，用于追踪整改行动进度。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| code | VARCHAR(20) | UNIQUE, NOT NULL | 状态代码 |
| name | VARCHAR(50) | NOT NULL | 显示名称 |
| is_terminal | BOOLEAN | DEFAULT FALSE | 是否为终态 |

**外键:** 无

**完整枚举（5 条）:**

| id | code | name | is_terminal |
|----|------|------|-------------|
| 1 | PENDING | Pending Review | false |
| 2 | IN_PROGRESS | In Progress | false |
| 3 | COMPLETED | Completed | true |
| 4 | DEFERRED | Deferred | false |
| 5 | CANCELLED | Cancelled | true |

---

### 4. user

**描述:** 系统用户表，包括审计师、工程师、管理人员等不同角色。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| email | VARCHAR(100) | UNIQUE, NOT NULL | 用户邮箱 |
| full_name | VARCHAR(100) | NOT NULL | 全名 |
| role | VARCHAR(50) | NOT NULL | 职位角色 |
| department | VARCHAR(50) | NOT NULL | 所属部门 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否活跃 |
| created_at | DATETIME | NOT NULL | 创建时间 |

**外键:** 无

**完整角色枚举（8 个）:**
- AI Security Engineer（AI安全工程师 / Engineering）
- Compliance Auditor（合规审计师 / Compliance）
- Data Scientist（数据科学家 / Data Science）
- MLOps Engineer（MLOps工程师 / Engineering）
- Risk Manager（风险经理 / Risk Management）
- Security Analyst（安全分析师 / Security）
- Product Manager（产品经理 / Product）
- DevOps Engineer（DevOps工程师 / Engineering）

**完整 department 枚举（6 个）:** `Engineering`, `Compliance`, `Data Science`, `Risk Management`, `Security`, `Product`。
（角色 → 部门是 N:1 映射：Engineering 容纳 3 个角色 [AI Security Engineer / MLOps Engineer / DevOps Engineer]，其余部门各对应 1 个角色。Query 7 按 `department` 分组时实际只有 6 个桶。）

**示例数据:**

| id | email | full_name | role | department |
|----|-------|-----------|------|------------|
| 1 | john.doe@example.com | John Doe | AI Security Engineer | Engineering |
| 2 | jane.smith@example.com | Jane Smith | Compliance Auditor | Compliance |

---

### 5. ai_model

**描述:** AI/ML 模型注册表，记录组织内部署或开发中的所有 AI 模型。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| model_name | VARCHAR(100) | NOT NULL | 模型名称 |
| version | VARCHAR(20) | NOT NULL | 语义化版本号 |
| model_type | VARCHAR(50) | NOT NULL | 模型类型（分类、LLM等） |
| deployment_env | VARCHAR(30) | NOT NULL | 部署环境 |
| owner_id | INTEGER | FK → user.id | 模型负责人 |
| risk_tier | VARCHAR(20) | NOT NULL | 风险等级 |
| description | TEXT | | 模型描述 |
| created_at | DATETIME | NOT NULL | 注册日期 |
| last_audit_date | DATETIME | | 最近审计日期 |
| is_active | BOOLEAN | DEFAULT TRUE | 是否激活 |

**外键:**
- `owner_id` → `user.id`

**deployment_env 枚举:** `production`, `staging`, `development`, `canary`（注意全小写，SQL 比较需大小写一致）

**model_type 枚举:** `Classification`, `Regression`, `NLP`, `Computer Vision`, `Recommendation`, `Anomaly Detection`, `LLM`, `Embedding`

**示例数据:**

| id | model_name | version | model_type | risk_tier | deployment_env |
|----|------------|---------|------------|-----------|----------------|
| 1 | FraudDetector_XYZ | v2.1.15 | Classification | HIGH | production |
| 2 | ChatBot_ABC | v1.0.5 | LLM | CRITICAL | staging |

---

### 6. compliance_control

**描述:** 合规控制措施表，映射到具体框架的控制要求。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| control_id | VARCHAR(30) | UNIQUE, NOT NULL | 控制措施 ID |
| framework_id | INTEGER | FK → compliance_framework.id | 所属框架 |
| name | VARCHAR(200) | NOT NULL | 控制措施名称 |
| description | TEXT | | 详细描述 |
| category | VARCHAR(50) | NOT NULL | 分类 |
| priority | VARCHAR(20) | NOT NULL | 优先级 |

**外键:**
- `framework_id` → `compliance_framework.id`

**完整 category 枚举（6 个）:**
- Governance（治理）
- Data Management（数据管理）
- Model Development（模型开发）
- Deployment（部署）
- Monitoring（监控）
- Incident Response（事件响应）

**完整 priority 枚举（4 档）:** `P1-Critical`, `P2-High`, `P3-Medium`, `P4-Low`

**示例数据:**

| id | control_id | framework_id | name | category | priority |
|----|------------|--------------|------|----------|----------|
| 1 | NIST-GOV-001 | 1 | Implement automated validation for AI model inputs | Governance | P1-Critical |
| 2 | GDPR-DAT-002 | 2 | Establish continuous monitoring for model performance | Data Management | P2-High |

---

### 7. risk_assessment

**描述:** AI 模型风险评估记录表，记录各类风险的评估结果。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| ai_model_id | INTEGER | FK → ai_model.id | 被评估模型 |
| risk_category_id | INTEGER | FK → risk_category.id | 风险类别 |
| assessor_id | INTEGER | FK → user.id | 评估人员 |
| likelihood_score | INTEGER | NOT NULL | 可能性评分（1-5） |
| impact_score | INTEGER | NOT NULL | 影响程度评分（1-5） |
| risk_score | FLOAT | NOT NULL | 综合风险评分 |
| mitigation_status | VARCHAR(30) | NOT NULL | 缓解状态 |
| findings | TEXT | | 评估发现 |
| assessed_at | DATETIME | NOT NULL | 评估日期 |

**外键:**
- `ai_model_id` → `ai_model.id`
- `risk_category_id` → `risk_category.id`
- `assessor_id` → `user.id`

**风险评分公式:** `risk_score = likelihood_score * impact_score * severity_weight`

**完整 mitigation_status 枚举（5 个）:** `NOT_STARTED`, `IN_PROGRESS`, `MITIGATED`, `ACCEPTED`, `TRANSFERRED`

**findings 示例:**
- `Model shows elevated risk in edge case handling scenarios requiring attention.`
- `Assessment identified compliance gap related to data preprocessing that needs mitigation.`
- `Review found potential bias patterns affecting inference pipeline components.`
- `Analysis detected vulnerability in access controls requiring control implementation.`

**示例数据:**

| id | ai_model_id | risk_category_id | likelihood_score | impact_score | risk_score | mitigation_status |
|----|-------------|------------------|------------------|--------------|------------|-------------------|
| 1 | 5 | 3 | 4 | 5 | 36.0 | IN_PROGRESS |
| 2 | 12 | 1 | 2 | 3 | 9.0 | MITIGATED |

---

### 8. model_control_assessment

**描述:** 模型 × 控制项的合规评估桥接表（M:N）。合规审计师为每个适用控制项评估每个模型，记录"该模型在该控制项上是否符合"的评估结论、证据摘要、评估时间与下次复审日期。这是 AI 合规审计场景的核心动作记录，使"模型—控制项符合性"成为一等查询对象。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| ai_model_id | INTEGER | FK → ai_model.id, NOT NULL | 被评估模型 |
| control_id | INTEGER | FK → compliance_control.id, NOT NULL | 被评估的控制项 |
| assessor_id | INTEGER | FK → user.id, NOT NULL | 评估人员 |
| compliance_status | VARCHAR(30) | NOT NULL | 符合性结论 |
| evidence_summary | TEXT | | 证据摘要（指向真实系统中证据链的概要） |
| assessed_at | DATETIME | NOT NULL | 评估时间 |
| next_review_date | DATETIME | | 计划下次复审时间 |

**外键:**
- `ai_model_id` → `ai_model.id`
- `control_id` → `compliance_control.id`
- `assessor_id` → `user.id`

**完整 compliance_status 枚举（4 个）:**
- `COMPLIANT`（符合，50%）
- `PARTIALLY_COMPLIANT`（部分符合，25%）
- `NON_COMPLIANT`（不符合，15%）
- `NOT_APPLICABLE`（不适用，10%）

**唯一性约束（生成器保证，未在 schema 中声明）:** 同一 `(ai_model_id, control_id)` 配对在一次生成中至多出现一次。实务系统通常会加 UNIQUE(ai_model_id, control_id, assessed_at) 复合约束以支持历史评估，本数据集为简化未加。

**示例数据:**

> ⚠️ 下方日期是文档撰写时的占位符（约定为相对"今天"约 3-4 个月前）。由于数据集采用**动态时间锚点**（生成器运行时 `datetime.now()`），sqlite 中的实际日期会随生成时间整体平移；表格用于展示**字段结构与数据形态**，不与生成的 sqlite 一一对应。

| id | ai_model_id | control_id | compliance_status | assessed_at | next_review_date |
|----|-------------|------------|-------------------|-------------|------------------|
| 1 | 12 | 35 | COMPLIANT | 2026-03-12 | 2026-09-08 |
| 2 | 7 | 18 | PARTIALLY_COMPLIANT | 2026-02-01 | 2026-08-15 |

---

### 9. audit_log

**描述:** 系统审计日志表，记录所有合规相关操作的完整追踪。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| timestamp | DATETIME | NOT NULL | 操作时间 |
| user_id | INTEGER | FK → user.id | 操作用户 |
| ai_model_id | INTEGER | FK → ai_model.id, NULLABLE | 关联模型 |
| action_type | VARCHAR(50) | NOT NULL | 操作类型 |
| entity_type | VARCHAR(50) | NOT NULL | 实体类型（多态） |
| entity_id | INTEGER | | 实体 ID（多态外键，无 schema 约束） |
| details | TEXT | | 操作详情 |
| ip_address | VARCHAR(45) | | 客户端 IP |

**外键:**
- `user_id` → `user.id`
- `ai_model_id` → `ai_model.id`（可空）

**多态 (entity_type, entity_id) 字段说明:** 这是**有意的多态引用**。`entity_id` 没有 schema 级 FK 约束，因为不同的 `entity_type` 指向不同的表。生成器保证 `entity_id` 落在对应表的真实 id 范围内（例如 `entity_type='USER'` 时 `entity_id ∈ [1, 30]`），从而支持手工按 `(entity_type, entity_id)` join 回真实记录。`entity_type='REPORT'` 是合成类型（无对应表），仅作为"导出报告"操作的标识，其 `entity_id` 取 1-50 的合成范围。

**完整 action_type 枚举（11 个）:** `CREATE`, `UPDATE`, `DELETE`, `VIEW`, `EXPORT`, `APPROVE`, `REJECT`, `DEPLOY`, `ROLLBACK`, `ASSESS`, `REMEDIATE`

**完整 entity_type 枚举（8 个）:** `AI_MODEL`, `RISK_ASSESSMENT`, `COMPLIANCE_CONTROL`, `SECURITY_INCIDENT`, `REMEDIATION_ACTION`, `USER`, `MODEL_CONTROL_ASSESSMENT`, `REPORT`

**ip_address 说明:** 字段宽度 VARCHAR(45) 预留给 IPv6（含 IPv4-mapped 形式），但当前生成器仅产生 IPv4 字符串（`fake.ipv4()`），所有值长度 ≤ 15。

**时序约束:** `timestamp` 严格晚于 `user.created_at`；若 `ai_model_id` 非空，则也严格晚于该 `ai_model.created_at`。

**示例数据:**

> ⚠️ 下方日期是文档撰写时的占位符。由于数据集采用**动态时间锚点**（生成器运行时 `datetime.now()`），sqlite 中的实际日期会随生成时间整体平移；表格用于展示**字段结构与数据形态**，不与生成的 sqlite 一一对应。

| id | timestamp | user_id | action_type | entity_type | details |
|----|-----------|---------|-------------|-------------|---------|
| 1 | 2026-05-15 10:30:00 | 5 | CREATE | AI_MODEL | User performed create on ai model record |
| 2 | 2026-05-15 14:22:00 | 3 | ASSESS | RISK_ASSESSMENT | Action assess completed for risk assessment entity |

---

### 10. security_incident

**描述:** AI 系统安全事件表，记录攻击、泄露等安全问题。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| incident_id | VARCHAR(30) | UNIQUE, NOT NULL | 事件编号（年份取自 reported_at.year） |
| ai_model_id | INTEGER | FK → ai_model.id | 受影响模型 |
| reported_by_id | INTEGER | FK → user.id | 报告人 |
| incident_type | VARCHAR(50) | NOT NULL | 事件类型 |
| severity | VARCHAR(20) | NOT NULL | 严重程度 |
| status | VARCHAR(30) | NOT NULL | 当前状态 |
| description | TEXT | NOT NULL | 事件描述 |
| root_cause | TEXT | | 根因分析（仅 RESOLVED/CLOSED 时填写） |
| reported_at | DATETIME | NOT NULL | 报告时间 |
| resolved_at | DATETIME | | 解决时间 |

**外键:**
- `ai_model_id` → `ai_model.id`
- `reported_by_id` → `user.id`

**完整 incident_type 枚举（8 个）:**
- ADVERSARIAL_ATTACK（对抗攻击）
- DATA_BREACH（数据泄露）
- PROMPT_INJECTION（提示注入）
- MODEL_THEFT（模型盗窃）
- UNAUTHORIZED_ACCESS（未授权访问）
- DATA_POISONING（数据投毒）
- API_ABUSE（API滥用）
- INSIDER_THREAT（内部威胁）

**完整 status 枚举（5 个）:** `OPEN`, `INVESTIGATING`, `CONTAINED`, `RESOLVED`, `CLOSED`

**incident_id 格式:** `INC-{YYYY}-{NNNN}`，其中 `YYYY` 取自 `reported_at.year`（不再硬编码 2023）。

**示例数据:**

| id | incident_id | ai_model_id | incident_type | severity | status |
|----|-------------|-------------|---------------|----------|--------|
| 1 | INC-2026-0001 | 12 | PROMPT_INJECTION | HIGH | INVESTIGATING |
| 2 | INC-2026-0002 | 5 | ADVERSARIAL_ATTACK | CRITICAL | RESOLVED |

---

### 11. remediation_action

**描述:** 整改行动表，用于跟踪安全事件或风险发现的修复措施。

| 列名 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK | 主键 |
| incident_id | INTEGER | FK → security_incident.id, NULLABLE | 关联事件 |
| risk_assessment_id | INTEGER | FK → risk_assessment.id, NULLABLE | 关联评估 |
| control_id | INTEGER | FK → compliance_control.id | 实施的控制措施 |
| assigned_to_id | INTEGER | FK → user.id | 负责人 |
| status_id | INTEGER | FK → control_status.id | 当前状态 |
| title | VARCHAR(200) | NOT NULL | 行动标题 |
| description | TEXT | | 行动详情 |
| due_date | DATETIME | NOT NULL | 截止日期 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| completed_at | DATETIME | | 完成时间 |

**外键:**
- `incident_id` → `security_incident.id`（可空）
- `risk_assessment_id` → `risk_assessment.id`（可空）
- `control_id` → `compliance_control.id`
- `assigned_to_id` → `user.id`
- `status_id` → `control_status.id`

**严格互斥规则:** `incident_id` 与 `risk_assessment_id` **恰好一个非空**（XOR）。即：每条整改行动必须关联一个上游（事件或风险评估）且只能关联一个，不能两者都空，也不能两者都非空。

**示例数据:**

| id | incident_id | risk_assessment_id | control_id | title | status_id |
|----|-------------|-------------------|------------|-------|-----------|
| 1 | 5 | NULL | 12 | Implement input validation to address identified vulnerability | 2 |
| 2 | NULL | 23 | 8 | Configure automated scanning monitoring for early detection | 3 |

---

## 数据生成规则

### 业务逻辑约束

1. **风险评分计算:** `risk_score = likelihood_score * impact_score * severity_weight`
2. **时间顺序:**
   - `reported_at < resolved_at`（已解决的事件）
   - `ai_model.created_at > owner.created_at`
   - `risk_assessment.assessed_at > ai_model.created_at`
   - `model_control_assessment.assessed_at > ai_model.created_at`
   - `security_incident.reported_at > ai_model.created_at`
   - `audit_log.timestamp > user.created_at`（操作者已存在）
   - `audit_log.timestamp > ai_model.created_at`（若引用模型）
3. **完成逻辑:** 仅当 `status_id = 3`（COMPLETED）时设置 `completed_at`
4. **互斥性（XOR）:** `remediation_action.incident_id` 与 `risk_assessment_id` 恰好一个非空
5. **外键完整性:** 所有外键必须引用有效的父记录
6. **多态字段 entity_id:** 与 `entity_type` 联动，落在目标表的 id 范围内（无 schema FK 约束）
7. **incident_id 年份:** 从 `reported_at.year` 派生，跨年事件自动获得正确年份前缀

### 分布规则

| 字段 | 分布 |
|------|------|
| ai_model.risk_tier | 加权: HIGH(30%), MEDIUM(35%), LOW(25%), CRITICAL(10%) |
| security_incident.severity | 加权: CRITICAL(10%), HIGH(25%), MEDIUM(40%), LOW(25%) |
| ai_model.is_active | 85% true, 15% false |
| user.is_active | 90% true, 10% false |
| risk_assessment.mitigation_status | 均匀分布于 5 个状态（NOT_STARTED / IN_PROGRESS / MITIGATED / ACCEPTED / TRANSFERRED） |
| model_control_assessment.compliance_status | 加权: COMPLIANT(50%), PARTIALLY_COMPLIANT(25%), NON_COMPLIANT(15%), NOT_APPLICABLE(10%) |
| ai_model.last_audit_date | 20% NULL（从未审计）+ 在已审计模型中，年龄 ≥ 220 天的有 50% 概率被标为 stale（>180 天前），其余为 recent（≤180 天） |
| security_incident.status | 5 个状态均匀分布（接受为简化；实务通常 RESOLVED+CLOSED 占 60-80%） |
| audit_log.ai_model_id | 70% 非空, 30% 与具体模型无关 |
| remediation_action.incident_id vs risk_assessment_id | 60% 关联事件, 40% 关联风险评估 |

### Faker 生成策略

| 字段模式 | Faker 方法 / 策略 |
|----------|------------------|
| email | `fake.unique.email()` |
| full_name | `fake.name()` |
| ip_address | `fake.ipv4()`（仅 IPv4，字段宽度 VARCHAR(45) 为 IPv6 预留） |
| description | `fake.paragraph(nb_sentences=2)` |
| findings | 模板化随机组合（见上方 findings 示例） |
| evidence_summary | 模板化随机组合（method × artifact） |
| model_name | 前缀 + `fake.lexify('???').upper()` |

---

## 文件清单

| 序号 | 文件名 | 表名 | 行数 | 依赖 |
|------|--------|------|------|------|
| 01 | 01_compliance_framework.tsv | compliance_framework | 6 | 无 |
| 02 | 02_risk_category.tsv | risk_category | 8 | 无 |
| 03 | 03_control_status.tsv | control_status | 5 | 无 |
| 04 | 04_user.tsv | user | 30 | 无 |
| 05 | 05_ai_model.tsv | ai_model | 50 | user |
| 06 | 06_compliance_control.tsv | compliance_control | 100 | compliance_framework |
| 07 | 07_risk_assessment.tsv | risk_assessment | 200 | ai_model, risk_category, user |
| 08 | 08_model_control_assessment.tsv | model_control_assessment | 300 | ai_model, compliance_control, user |
| 09 | 09_audit_log.tsv | audit_log | 500 | user, ai_model |
| 10 | 10_security_incident.tsv | security_incident | 80 | ai_model, user |
| 11 | 11_remediation_action.tsv | remediation_action | 120 | security_incident, risk_assessment, compliance_control, user, control_status |

**总记录数:** ~1,399 行

### TSV 文件契约

如果绕过 SQLite 直接消费 TSV 文件（例如导入其它数据库或用 polars/pandas 读取），需要了解以下隐含约定（由生成器中 `polars.DataFrame.write_csv(..., separator="\t")` 决定）：

| 维度 | 约定 |
|------|------|
| 编码 | UTF-8（无 BOM） |
| 字段分隔符 | tab (`\t`) |
| 行分隔符 | LF (`\n`) |
| 表头 | 第一行；列名与本 ER 文档表定义一致 |
| NULL 表示 | 空字符串（例如 `nullable=True` 的字段没有值时写成空） |
| 布尔类型 | 字符串 `true` / `false`（小写） |
| 日期时间 | ISO 8601 字符串，例如 `2026-06-20T15:30:00`（精确到秒） |
| 浮点数 | 普通十进制字符串（如 `36.0`，不使用科学计数法） |
| 加载顺序 | 严格按文件名前缀 01..11 的拓扑序，否则 FK 约束失败 |

下游消费时需要将空字符串自行视作 NULL（生成器加载到 SQLite 时也做了同样的转换）。

---

## 数据库 Schema (SQLite DDL)

```sql
-- 自动生成的 DDL 供参考
CREATE TABLE compliance_framework (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    version VARCHAR(20),
    effective_date DATETIME
);

CREATE TABLE risk_category (
    id INTEGER PRIMARY KEY,
    code VARCHAR(30) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    severity_weight FLOAT NOT NULL,
    description TEXT
);

CREATE TABLE control_status (
    id INTEGER PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(50) NOT NULL,
    is_terminal BOOLEAN DEFAULT FALSE
);

CREATE TABLE user (
    id INTEGER PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role VARCHAR(50) NOT NULL,
    department VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME NOT NULL
);

CREATE TABLE ai_model (
    id INTEGER PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    version VARCHAR(20) NOT NULL,
    model_type VARCHAR(50) NOT NULL,
    deployment_env VARCHAR(30) NOT NULL,
    owner_id INTEGER NOT NULL REFERENCES user(id),
    risk_tier VARCHAR(20) NOT NULL,
    description TEXT,
    created_at DATETIME NOT NULL,
    last_audit_date DATETIME,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE compliance_control (
    id INTEGER PRIMARY KEY,
    control_id VARCHAR(30) UNIQUE NOT NULL,
    framework_id INTEGER NOT NULL REFERENCES compliance_framework(id),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    category VARCHAR(50) NOT NULL,
    priority VARCHAR(20) NOT NULL
);

CREATE TABLE risk_assessment (
    id INTEGER PRIMARY KEY,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    risk_category_id INTEGER NOT NULL REFERENCES risk_category(id),
    assessor_id INTEGER NOT NULL REFERENCES user(id),
    likelihood_score INTEGER NOT NULL,
    impact_score INTEGER NOT NULL,
    risk_score FLOAT NOT NULL,
    mitigation_status VARCHAR(30) NOT NULL,
    findings TEXT,
    assessed_at DATETIME NOT NULL
);

CREATE TABLE model_control_assessment (
    id INTEGER PRIMARY KEY,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    control_id INTEGER NOT NULL REFERENCES compliance_control(id),
    assessor_id INTEGER NOT NULL REFERENCES user(id),
    compliance_status VARCHAR(30) NOT NULL,
    evidence_summary TEXT,
    assessed_at DATETIME NOT NULL,
    next_review_date DATETIME
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    user_id INTEGER NOT NULL REFERENCES user(id),
    ai_model_id INTEGER REFERENCES ai_model(id),
    action_type VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id INTEGER,
    details TEXT,
    ip_address VARCHAR(45)
);

CREATE TABLE security_incident (
    id INTEGER PRIMARY KEY,
    incident_id VARCHAR(30) UNIQUE NOT NULL,
    ai_model_id INTEGER NOT NULL REFERENCES ai_model(id),
    reported_by_id INTEGER NOT NULL REFERENCES user(id),
    incident_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL,
    description TEXT NOT NULL,
    root_cause TEXT,
    reported_at DATETIME NOT NULL,
    resolved_at DATETIME
);

CREATE TABLE remediation_action (
    id INTEGER PRIMARY KEY,
    incident_id INTEGER REFERENCES security_incident(id),
    risk_assessment_id INTEGER REFERENCES risk_assessment(id),
    control_id INTEGER NOT NULL REFERENCES compliance_control(id),
    assigned_to_id INTEGER NOT NULL REFERENCES user(id),
    status_id INTEGER NOT NULL REFERENCES control_status(id),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    due_date DATETIME NOT NULL,
    created_at DATETIME NOT NULL,
    completed_at DATETIME
);
```

---

## 已知简化（Medium 复杂度下的取舍）

为保持 Medium 复杂度的边界，下列实体未建模，列出供未来 High 复杂度版本参考：

- **证据/附件实体 (evidence/attachment)**：当前用 `model_control_assessment.evidence_summary` 文本字段承载证据摘要。真实系统通常会有独立表存储文件、URL、上传人、哈希等。
- **training_dataset / model_artifact**：训练数据集与模型工件追溯（NIST AI RMF 部分控制项需要）。
- **data_subject / consent**：GDPR/HIPAA 的数据主体与同意记录。
- **organization / team 层级**：当前仅有 user.department 字符串，没有层级结构。
- **同一控制项映射多个框架（M:N）**：当前 `compliance_control.framework_id` 为 1:N 简化。
