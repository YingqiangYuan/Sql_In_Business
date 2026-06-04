# 事前授权运营 — 实体关系文档

**数据集:** `health_insurance_prior_authorization_high`
**行业:** 健康保险 (3.3.2)
**业务场景:** 事前授权 (Prior Authorization, PA) 运营
**复杂度:** 高
**参考日期 (TODAY):** 在生成时通过 `date.today()` 解析(生成器会把所有时间戳锚定到运行当天,所以 `DATE('now', '-N days')` 查询永远能拿到当天附近的数据)。
**历史窗口:** 截至 TODAY 的 12 个月。

---

## 业务背景

### 公司介绍

**Meridian Health Plan** 是一家虚构的区域性健康保险支付方,总部位于德州奥斯汀。它在 ACA 个险交易所销售 **Bronze / Silver / Gold / Platinum** 四个金属层级的保险产品,涵盖三个产品线(**HMO / PPO / EPO**),实际生产规模约为 25 万名会员。**本数据集是一份刻意做小的分析样本,仅 400 名会员**,从生产业务簿中抽取,覆盖 12 个月的 PA 运营历史。样本小是为了让查询结果数字直观可读;生产规模下的故事逻辑依然成立。

事前授权(PA)是 Meridian 的核心运营职能:医疗服务提供方(provider)在执行指定操作或开具高价药前需提交授权请求,Meridian 的审核团队按监管规定的处理时限做出决定。

### 本数据集代表什么

本数据集是一份 **支付方侧的运营数据集市**,而非某 SaaS 厂商的 AI 模型评测日志。每一张表都对应 Meridian PA 业务里的一个真实环节 — 从会员的保险计划、provider 的网络状态、PA 请求本身,到请求携带的结构化临床条目、非结构化临床笔记、抽取出的事实、决定本身、所应用的政策、由此引发的申诉,直至服务执行后的下游理赔单。

### 运营流程

```
1. Provider 提交 PA 请求                  (pa_requests)
2. 请求携带诊断 + 操作编码                (request_clinical_items + clinical_notes)
3. 临床审核员抽取关键事实                  (extracted_clinical_facts)
4. 审核员对照支付方政策做决定              (pa_decisions, applied_policy_id)
5. 如被拒,会员或 provider 可提起申诉      (appeals, appeal_letters)
6. 如批准且实际开展了服务,生成下游 claim  (claims)
```

### 本数据集能回答的分析问题

* 按紧急度划分的 PA 请求量、状态构成、处理时限 SLA 合规率。
* 按金属层级、专科、网络状态、审核员角色、临床类别划分的批准率 / 拒绝率。
* 高频拒绝码(基于结构化 CARC/RARC,而非自由文本理由)。
* 授权到理赔的转化率与金额敞口(即"已批准但未使用"的漏损)。
* 申诉量、多级申诉流程走向、推翻率。
* 审核员产能(auto_rule 引擎 vs 临床审核员 vs 医疗主任)。
* 保障期空档、会员体验、政策版本变更。

---

## 实体关系图

```mermaid
erDiagram
    plans            ||--o{ members              : "enrolls"
    members          ||--o{ pa_requests          : "submits"
    providers        ||--o{ pa_requests          : "initiates"
    pa_requests      ||--o{ request_clinical_items : "carries"
    pa_requests      ||--o{ clinical_notes       : "includes"
    pa_requests      ||--o{ extracted_clinical_facts : "yields"
    pa_requests      ||--o| pa_decisions         : "is_decided_by"
    reviewers        ||--o{ pa_decisions         : "decides"
    payer_policies   ||--o{ pa_decisions         : "applied_in"
    service_catalog  ||--o{ request_clinical_items : "referenced_by"
    pa_decisions     ||--o{ appeals              : "challenged_by"
    appeals          ||--o| appeal_letters       : "documented_by"
    pa_decisions     ||--o{ claims               : "authorizes"
    members          ||--o{ claims               : "incurs"
    sla_config       ||..|| pa_requests          : "rates_urgency_for"

    plans {
        string  plan_id PK
        string  plan_name
        string  metal_tier
        string  product_line
        string  network_type
        int     deductible_usd
        int     out_of_pocket_max_usd
        int     monthly_premium_usd
    }

    members {
        string   member_id PK
        string   first_name
        string   last_name
        date     date_of_birth
        string   gender
        string   state
        string   plan_id FK
        date     plan_start_date
        date     plan_end_date
        datetime created_at
    }

    providers {
        string  npi PK
        string  provider_name
        string  provider_type
        string  specialty
        string  tax_id
        bool    in_network
    }

    reviewers {
        string  reviewer_id PK
        string  reviewer_name
        string  role
        string  department
        date    hired_date
        bool    active
    }

    service_catalog {
        string  service_code PK
        string  code_type    PK
        string  description
        string  category
        int     avg_billed_amount_usd
    }

    sla_config {
        string  urgency PK
        int     sla_hours
        string  regulatory_basis
    }

    payer_policies {
        string  policy_id PK
        string  policy_name
        string  category
        text    cpt_codes_json
        text    icd10_codes_json
        string  applies_to_metal_tier
        date    effective_date
        date    expiry_date
        text    document_s3_key
        int     version
    }

    pa_requests {
        string   request_id PK
        string   member_id FK
        string   provider_npi FK
        datetime submitted_at
        string   urgency
        string   status
        text     raw_request_text
        string   source_channel
        datetime updated_at
    }

    request_clinical_items {
        string  item_id PK
        string  request_id FK
        string  service_code FK
        string  code_type    FK
        bool    is_primary
        int     sequence_num
    }

    clinical_notes {
        string   note_id PK
        string   request_id FK
        string   note_type
        text     note_content
        date     note_date
        string   authored_by
        datetime created_at
    }

    extracted_clinical_facts {
        string   fact_id PK
        string   request_id FK
        string   fact_category
        string   fact_key
        text     fact_value
        text     evidence_source
        float    confidence
        datetime extracted_at
    }

    pa_decisions {
        string   decision_id PK
        string   request_id FK
        string   decision
        string   decision_reason_code
        text     decision_reason_text
        text     criteria_met_json
        text     denial_codes_json
        float    confidence_score
        string   reviewer_id FK
        string   applied_policy_id FK
        datetime decided_at
        float    tat_hours
        bool     sla_breached
    }

    appeals {
        string   appeal_id PK
        string   decision_id FK
        string   appeal_level
        int      level_number
        bool     is_external_review
        datetime submitted_at
        datetime resolved_at
        string   outcome
        bool     overturned
        string   requested_by
    }

    appeal_letters {
        string   letter_id PK
        string   appeal_id FK
        text     letter_content
        datetime generated_at
        string   review_status
        string   reviewed_by
    }

    claims {
        string   claim_id PK
        string   decision_id FK
        string   member_id FK
        date     service_date
        datetime submitted_at
        float    billed_amount_usd
        float    allowed_amount_usd
        float    paid_amount_usd
        float    member_responsibility_usd
        string   claim_status
    }
```

---

## 表定义

### 参考维度表

#### 1. `plans`
保险计划目录。每个计划通过金属层级、产品线、网络类型加上 ACA 风格的标准费用结构来标识。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| plan_id | VARCHAR(20) | PRIMARY KEY | 例如 `PLAN-GOL-PPO-007` |
| plan_name | VARCHAR(120) | NOT NULL | 可读名称 |
| metal_tier | VARCHAR(20) | NOT NULL | `Bronze` / `Silver` / `Gold` / `Platinum` |
| product_line | VARCHAR(10) | NOT NULL | `HMO` / `PPO` / `EPO` |
| network_type | VARCHAR(20) | NOT NULL | `Closed` / `Open` / `Restricted` |
| deductible_usd | INTEGER | NOT NULL | 年度自付门槛 |
| out_of_pocket_max_usd | INTEGER | NOT NULL | 年度自付上限 |
| monthly_premium_usd | INTEGER | NOT NULL | 会员月保费 |

#### 2. `providers`
提交 PA 请求的医疗服务提供方(医生、医院、手术中心、诊所)。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| npi | VARCHAR(10) | PRIMARY KEY | 国家提供方标识符 |
| provider_name | VARCHAR(200) | NOT NULL | 提供方或机构名 |
| provider_type | VARCHAR(50) | | Physician / Hospital / Specialist / Clinic / Surgical Center |
| specialty | VARCHAR(50) | | 受控列表(10 个专科) |
| tax_id | VARCHAR(20) | | 税务识别号 |
| in_network | BOOLEAN | | ~85% 为网络内 |

#### 3. `reviewers`
被授权对 PA 请求做决定的内部员工(或自动化规则引擎)。`role` 枚举支撑自动化率、医疗主任升级率等 BI 维度。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| reviewer_id | VARCHAR(20) | PRIMARY KEY | 例如 `REV-0017` |
| reviewer_name | VARCHAR(200) | NOT NULL | 人名,或类似 `AUTO_RULE_ENGINE_v3.2` 的标识 |
| role | VARCHAR(30) | NOT NULL | `auto_rule` / `clinical_reviewer` / `medical_director` / `external_reviewer` |
| department | VARCHAR(60) | | Medical / Pharmacy / Behavioral / Specialty / Appeals / Automation |
| hired_date | DATE | | 入职日期 |
| active | BOOLEAN | | ~92% 在职 |

#### 4. `service_catalog`
PA 业务用到的 CPT / ICD-10 / HCPCS 编码主数据。复合主键 `(service_code, code_type)`。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| service_code | VARCHAR(20) | PRIMARY KEY (第 1 部分) | 例如 `27447`、`M17.11`、`J1745` |
| code_type | VARCHAR(10) | PRIMARY KEY (第 2 部分) | `CPT` / `ICD10` / `HCPCS` |
| description | TEXT | NOT NULL | 临床描述 |
| category | VARCHAR(40) | NOT NULL | `orthopedic` / `oncology` / `cardiac` / `behavioral_health` / `imaging` / `pharmacy` / `general_surgery` / `gastroenterology` / `pain_management` |
| avg_billed_amount_usd | INTEGER | | 典型计费金额(ICD-10 诊断码为 0) |

#### 5. `sla_config`
按紧急度划分的处理时限静态字典。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| urgency | VARCHAR(20) | PRIMARY KEY | `routine` / `urgent` / `emergent` |
| sla_hours | INTEGER | NOT NULL | 336 / 72 / 2 |
| regulatory_basis | VARCHAR(120) | | CMS 监管依据文本 |

#### 6. `payer_policies`
驱动决定的覆盖政策。每条政策列出其适用的操作编码(CPT 和 HCPCS — 药品 / DME 的 J 类码与 CPT 共存于同一 JSON 数组中)及适用的 ICD-10 编码,并可按金属层级限定。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| policy_id | VARCHAR(50) | PRIMARY KEY | 例如 `POL-CAR-0014` |
| policy_name | TEXT | NOT NULL | 可读标题 |
| category | VARCHAR(40) | NOT NULL | 取自 `service_catalog.category`(orthopedic、oncology...)— 显式存列,查询无需再解析 `policy_id` |
| cpt_codes_json | TEXT | | 政策覆盖的操作编码 JSON 数组(CPT **和** HCPCS),用 `json_each` 展开 |
| icd10_codes_json | TEXT | | ICD-10 编码 JSON 数组 |
| applies_to_metal_tier | VARCHAR(20) | | NULL 表示所有层级通用 |
| effective_date | DATE | | 政策生效日 |
| expiry_date | DATE | | 政策失效日 |
| document_s3_key | TEXT | | 政策 PDF 在 S3 的路径 |
| version | INTEGER | | 政策版本号(1–5) |

---

### 会员侧实体

#### 7. `members`
保险会员。保障期对齐使得 ~95% 的会员在 TODAY 仍处于有效投保状态。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| member_id | VARCHAR(20) | PRIMARY KEY | 例如 `MEM000123` |
| first_name | VARCHAR(100) | NOT NULL | |
| last_name | VARCHAR(100) | NOT NULL | |
| date_of_birth | DATE | NOT NULL | |
| gender | VARCHAR(1) | | `M` / `F` / `U`,分布 49 / 49 / 2 |
| state | VARCHAR(2) | NOT NULL | 居住州 — Meridian 在 5 个州销售(TX 70%、OK 8%、LA 8%、AR 7%、NM 7%) |
| plan_id | VARCHAR(20) | FK → plans.plan_id | |
| plan_start_date | DATE | | |
| plan_end_date | DATE | | 在职会员 > TODAY |
| created_at | TIMESTAMP | | 与 plan_start_date 00:00 一致 |

---

### PA 运营表

#### 8. `pa_requests`
主要的授权请求表。`status` 与 `pa_decisions` 行的存在性(及取值)保持一致(见下方 *业务逻辑约束*)。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| request_id | VARCHAR(36) | PRIMARY KEY | UUID 以 TEXT 存储(SQLite 无原生 UUID 类型) |
| member_id | VARCHAR(20) | FK → members.member_id | |
| provider_npi | VARCHAR(10) | FK → providers.npi | |
| submitted_at | TIMESTAMP | NOT NULL | 落在会员保障期内 |
| urgency | VARCHAR(20) | NOT NULL | `routine` (70%) / `urgent` (25%) / `emergent` (5%) |
| status | VARCHAR(30) | NOT NULL | `pending` / `in_review` / `approved` / `denied` / `pended` / `appealed` / `withdrawn` |
| raw_request_text | TEXT | | 自由文本请求负载 |
| source_channel | VARCHAR(20) | | `portal` (45%) / `ehr_api` (30%) / `fax` (20%) / `phone` (5%) |
| updated_at | TIMESTAMP | | 最近更新时间 |

#### 9. `request_clinical_items`
挂载在请求上的 ICD-10、CPT、HCPCS 行项。通过复合 `(service_code, code_type)` 引用 `service_catalog`。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| item_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| service_code | VARCHAR(20) | FK → service_catalog.service_code | |
| code_type | VARCHAR(10) | FK → service_catalog.code_type | |
| is_primary | BOOLEAN | DEFAULT FALSE | 首条 ICD-10 + 首条 CPT/HCPCS |
| sequence_num | INTEGER | | 从 1 开始的顺序号 |

#### 10. `clinical_notes`
非结构化的医师文档。强制 `note_date <= submitted_at`。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| note_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| note_type | VARCHAR(50) | | `physician_letter` / `lab_results` / `imaging_report` / `treatment_history` / `referral` |
| note_content | TEXT | NOT NULL | 真实感的模板化内容 |
| note_date | DATE | | ≤ submitted_at,且在提交前 180 天内 |
| authored_by | VARCHAR(200) | | 医师姓名 |
| created_at | TIMESTAMP | | |

#### 11. `extracted_clinical_facts`
由前端分诊环节从非结构化笔记中抽取的结构化键值事实。仅为有(或将有)决定的请求生成(即 status 不在 `pending` / `in_review` / `withdrawn` 之列)。抽取在提交后 4 小时内完成。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| fact_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id | |
| fact_category | VARCHAR(50) | NOT NULL | `prior_treatment` / `diagnosis_confirmed` / `functional_status` / `lab_result` / `contraindication` / `duration_of_condition` / `medication_history` |
| fact_key | VARCHAR(200) | NOT NULL | 例如 `conservative_treatment_duration` |
| fact_value | TEXT | NOT NULL | |
| evidence_source | TEXT | | 支撑该事实的笔记摘录 |
| confidence | FLOAT | | 0.70 – 0.99 |
| extracted_at | TIMESTAMP | | 距 `submitted_at` 5–240 分钟,不超过 TODAY |

#### 12. `pa_decisions`
**每个请求恰好一个决定**(1:1,由 `UNIQUE(request_id)` 约束保证)。仅当请求达到终态或近终态时才存在该行。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| decision_id | VARCHAR(36) | PRIMARY KEY | |
| request_id | VARCHAR(36) | FK → pa_requests.request_id, UNIQUE | |
| decision | VARCHAR(20) | NOT NULL | `approved` / `denied` / `pended` / `partial_approved` / `escalated` |
| decision_reason_code | VARCHAR(50) | | 主导拒绝码(CARC)或 `PARTIAL` |
| decision_reason_text | TEXT | NOT NULL | 短可读标签(≤ 1 句) |
| criteria_met_json | TEXT | | JSON 对象:3–6 个准则键映射到 true / false |
| denial_codes_json | TEXT | | CARC/RARC 码 JSON 数组(非拒绝时为 NULL) |
| confidence_score | FLOAT | | 0.55 – 0.99,`pended` / `escalated` 偏低 |
| reviewer_id | VARCHAR(20) | FK → reviewers.reviewer_id | |
| applied_policy_id | VARCHAR(50) | FK → payer_policies.policy_id | 未匹配任何政策时为 NULL |
| decided_at | TIMESTAMP | NOT NULL | ≥ submitted_at,≤ TODAY |
| tat_hours | FLOAT | NOT NULL | 物化处理时长(decided_at − submitted_at,单位小时)。SLA 查询无需再算 JULIANDAY。 |
| sla_breached | BOOLEAN | NOT NULL | 当 `tat_hours > sla_config.sla_hours`(按请求紧急度)时为 TRUE。物化字段。 |

#### 13. `appeals`
针对拒绝决定发起的申诉 **流程**。一个拒绝可能对应该表的最多三行,代表三个申诉层级。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| appeal_id | VARCHAR(36) | PRIMARY KEY | |
| decision_id | VARCHAR(36) | FK → pa_decisions.decision_id | 永远引用一个拒绝 |
| appeal_level | VARCHAR(20) | NOT NULL | 可读标签:`1` / `2` / `external` |
| level_number | INTEGER | NOT NULL | `1`(第一次内审)/ `2`(第二次内审)/ `3`(外部审查),可排序 |
| is_external_review | BOOLEAN | NOT NULL | `level_number = 3`(独立审查机构 IRO)时为 TRUE |
| submitted_at | TIMESTAMP | NOT NULL | 上一步解决后 3–30 天 |
| resolved_at | TIMESTAMP | | 未结案时为 NULL |
| outcome | VARCHAR(20) | NOT NULL | `upheld`(维持)/ `overturned`(推翻)/ `pending`(待定) |
| overturned | BOOLEAN | | `outcome = 'overturned'` 的便捷布尔 |
| requested_by | VARCHAR(30) | | `member`(~30%)/ `provider`(~70%) |

#### 14. `appeal_letters`
生成的申诉信件 — 每条 appeal 对应一封信。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| letter_id | VARCHAR(36) | PRIMARY KEY | |
| appeal_id | VARCHAR(36) | FK → appeals.appeal_id | |
| letter_content | TEXT | NOT NULL | |
| generated_at | TIMESTAMP | | |
| review_status | VARCHAR(20) | | `draft` / `sent` / `accepted` / `rejected` |
| reviewed_by | VARCHAR(200) | | 终审定稿的审核员 |

#### 15. `claims`
服务实际开展后的下游保险理赔单。批准(或部分批准)决定中 ~60% 转化为 claim。

| 字段 | 类型 | 约束 | 说明 |
|---|---|---|---|
| claim_id | VARCHAR(36) | PRIMARY KEY | |
| decision_id | VARCHAR(36) | FK → pa_decisions.decision_id | |
| member_id | VARCHAR(20) | FK → members.member_id | |
| service_date | DATE | | 介于决定日期与 TODAY-1 之间 |
| submitted_at | TIMESTAMP | | service_date 之后 0–14 天 |
| billed_amount_usd | FLOAT | | CPT 级别平均计费 × 抖动后求和 |
| allowed_amount_usd | FLOAT | | 计划允许金额(计费金额的 55–92%) |
| paid_amount_usd | FLOAT | | 允许金额 − 会员自付 |
| member_responsibility_usd | FLOAT | | 共付 + 自付 + 共保 |
| claim_status | VARCHAR(20) | | `paid`(85%)/ `pending`(10%)/ `denied`(5%) |

---

## 数据生成规则

### 业务逻辑约束(强制)

1. **时间一致性**
   - `members.plan_end_date > members.plan_start_date`。
   - `pa_requests.submitted_at` 落在 `[plan_start_date, plan_end_date)` 内。
   - `clinical_notes.note_date <= DATE(pa_requests.submitted_at)`。
   - `pa_decisions.decided_at >= pa_requests.submitted_at`,90% 命中 SLA 窗口,10% 是 breach 长尾。
   - `claims.service_date >= pa_decisions.decided_at`。
   - `appeals.submitted_at >= pa_decisions.decided_at`。

2. **引用完整性**
   - 每个外键都能解析到有效父行。
   - `pa_decisions.request_id` 是 **UNIQUE**(与请求 1:1)。
   - `appeals` 只引用 `decision = 'denied'` 的 `pa_decisions` 行。
   - `claims` 只引用 `decision IN ('approved', 'partial_approved')` 的 `pa_decisions` 行。
   - `pa_decisions.applied_policy_id` 仅在以下条件全部满足时填充:请求至少有一个 CPT 码出现在政策的 `cpt_codes_json` 中、政策在 `decided_at` 当日处于生效期、政策的层级限定(若有)与会员所在 plan 的层级匹配。

3. **状态 ↔ 决定一致性**
   | pa_requests.status | 是否有 decision 行? | pa_decisions.decision |
   |---|---|---|
   | `pending`     | 否  | — |
   | `in_review`   | 否  | — |
   | `withdrawn`   | 否  | — |
   | `approved`    | 是 | `approved`(90%)或 `partial_approved`(10%) |
   | `denied`      | 是 | `denied` |
   | `pended`      | 是 | `pended`(75%)或 `escalated`(25%) |
   | `appealed`    | 是 | `denied`(原始决定) |

4. **真实分布(实际生成数据上观测到的)**
   - `pa_requests.status` 构成:approved ~55%、denied ~20%、pended ~6%、pending ~6%、in_review ~5%、appealed ~5%、withdrawn ~4%。状态权重按层级倾斜(Bronze 偏拒、Platinum 偏批);生成器额外预留约 70 条 `pending` / `in_review` 状态的"在途请求"(50 routine + 15 urgent + 5 emergent),让开放队列指标有可观测的样本量。
   - `pa_decisions.decision` 构成(按已决定请求计):approved ~59%、denied ~27%、partial_approved ~6%、pended ~5%、escalated ~2%。
   - 按金属层级的批准率:Bronze ~50%、Silver ~61%、Gold ~68%、Platinum ~84%。
   - 会员自付占比(% of allowed):Bronze ~30%、Silver ~24%、Gold ~17%、Platinum ~13%。
   - 85% 的 provider 为网络内。
   - 92% 的 reviewer 在职。
   - 性别:49% M / 49% F / 2% U。
   - 紧急度:70% routine / 25% urgent / 5% emergent。
   - 会员和 provider 的请求量服从 3 桶 Pareto 分布:顶部 10% 的会员承担约 25% 的请求;顶部 10% 的 provider 同样约 25%。

5. **申诉流程**
   - 约 60% 的拒绝决定会触发至少一次申诉(`status = 'appealed'` 的请求强制触发,另外 50% 的未打标拒绝随机进入申诉漏斗)。
   - **有效升级率**(经过被推翻、待定等链路短路扣减后):约 25-30% 的 L1 申诉抵达 L2,约 25-35% 的 L2 抵达外部审查(独立审查机构 IRO,在数据里以 `level_number = 3` 且 `is_external_review = TRUE` 表示)。内部升级闸门以 50/50 概率触发,但约 35% 的 L1 案被推翻、5-10% 仍在 pending — 两者都会在抵达 L2 前结束链路(L2 至 external 同理)。
   - 各层级推翻率:L1 ~35%、L2 ~25%、外部 ~25%。

6. **理赔转化**
   - 批准(或部分批准)决定中 ~60% 会转化为 claim(其余即"漏损")。
   - **建模简化**:本数据集每条已转化的授权只生成 1 条 claim。真实业务中一条"PT 12 周"之类的长期治疗授权会产生多条 claim;为了让 BI 表面简洁,这里把 1:N 折叠成 1:1。
   - Provider 类型影响计费金额:Hospital ×1.5、Surgical Center ×1.8、Clinic ×0.7、Physician ×1.0、Specialist ×1.1。
   - Claim 状态:paid 85% / pending 10% / denied 5%。

7. **SLA 配置**
   - Routine:336 小时(14 天,CMS 标准)。
   - Urgent:72 小时(CMS 加急)。
   - Emergent:2 小时(内部 SLA)。

### 存储约定(SQLite 专属)

SQLite 没有原生 ARRAY、JSONB 或 UUID 类型。生成器约定:

- **UUID** 以 `VARCHAR(36)`(规范带连字符形式)存储。
- **JSON 数组 / 对象**(`denial_codes_json`、`criteria_met_json`、`cpt_codes_json`、`icd10_codes_json`)以 `TEXT` 存储紧凑 JSON 文档。需要展开时用 `json_each(column)`:

  ```sql
  SELECT je.value AS cpt_code, COUNT(*) AS n
  FROM payer_policies pp, json_each(pp.cpt_codes_json) je
  GROUP BY je.value;
  ```

- **布尔值**由 SQLAlchemy `Boolean` 类型映射为 `INTEGER`(0 / 1)。

### 确定性

所有生成器都设了种子(`Faker.seed(42)`、`random.seed(42)`)。同一天内重新生成可产出字节一致的 TSV 文件。

---

## 文件清单

生成的文件位于 `dataset/health_insurance_prior_authorization_high/`:

### 数据文件 (TSV)

| # | 文件名 | 表 | 行数 | 依赖 |
|---|---|---|---|---|
| 01 | `01_plans.tsv` | plans | 12 | — |
| 02 | `02_providers.tsv` | providers | 150 | — |
| 03 | `03_reviewers.tsv` | reviewers | 30 | — |
| 04 | `04_service_catalog.tsv` | service_catalog | 100 | — |
| 05 | `05_sla_config.tsv` | sla_config | 3 | — |
| 06 | `06_payer_policies.tsv` | payer_policies | 50 | service_catalog |
| 07 | `07_members.tsv` | members | 400 | plans |
| 08 | `08_pa_requests.tsv` | pa_requests | 700 | members, providers |
| 09 | `09_request_clinical_items.tsv` | request_clinical_items | ~2,300 | pa_requests, service_catalog, providers |
| 10 | `10_clinical_notes.tsv` | clinical_notes | ~1,380 | pa_requests |
| 11 | `11_extracted_clinical_facts.tsv` | extracted_clinical_facts | ~1,980 | pa_requests |
| 12 | `12_pa_decisions.tsv` | pa_decisions | ~670 | pa_requests, reviewers, payer_policies |
| 13 | `13_appeals.tsv` | appeals | ~85 | pa_decisions |
| 14 | `14_appeal_letters.tsv` | appeal_letters | ~85 | appeals |
| 15 | `15_claims.tsv` | claims | ~255 | pa_decisions, members, providers |

**总行数(近似):** ~8,200

### 其他文件

- `health_insurance_prior_authorization_high_data_generator.py` — 生成器脚本
- `health_insurance_prior_authorization_high.sqlite` — SQLite 数据库
- `health_insurance_prior_authorization_high_er_document.md` — ER 文档(英文版)
- `health_insurance_prior_authorization_high_er_document-cn.md` — 本文档(中文版)
- `health_insurance_prior_authorization_high_sql_queries.md` — 30 个业务 SQL 查询(英文版)
- `health_insurance_prior_authorization_high_sql_queries-cn.md` — 同上中文版

---

## 使用示例

### 加载数据库

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

engine = create_engine("sqlite:///health_insurance_prior_authorization_high.sqlite")
```

### 按金属层级看批准率

```sql
SELECT pl.metal_tier,
       COUNT(*)                                                          AS total_decisions,
       SUM(CASE WHEN d.decision = 'approved' THEN 1 ELSE 0 END)          AS approved,
       ROUND(100.0 * SUM(CASE WHEN d.decision = 'approved' THEN 1 ELSE 0 END)
                  / COUNT(*), 2)                                         AS approval_rate_pct
FROM pa_decisions d
JOIN pa_requests r ON d.request_id = r.request_id
JOIN members     m ON r.member_id  = m.member_id
JOIN plans       pl ON m.plan_id   = pl.plan_id
GROUP BY pl.metal_tier
ORDER BY approval_rate_pct DESC;
```

### 高频拒绝码(结构化)

```sql
SELECT je.value AS denial_code, COUNT(*) AS occurrences
FROM pa_decisions d, json_each(d.denial_codes_json) je
WHERE d.denial_codes_json IS NOT NULL
GROUP BY je.value
ORDER BY occurrences DESC;
```

### 申诉推翻率

```sql
SELECT appeal_level,
       COUNT(*)                                       AS total_resolved,
       SUM(CASE WHEN overturned THEN 1 ELSE 0 END)    AS overturned,
       ROUND(100.0 * SUM(CASE WHEN overturned THEN 1 ELSE 0 END)
                  / COUNT(*), 1)                      AS overturn_rate_pct
FROM appeals
WHERE outcome <> 'pending'
GROUP BY appeal_level;
```

---

## 数据质量说明

- **可复现性** — `faker` 与 `random` 均使用种子 42。同一天内重新生成产出的 TSV 字节一致;跨天重生成因 TODAY 移动,各行的具体内容会变,但行数和分布保持在同一档位。
- **时间锚点** — 所有时间戳锚定到生成时刻的 `date.today()`。使用 `DATE('now', '-N days')` 的 SQL 查询永远能拿到数据,因为每次重生成都会把数据重新对准当天。
- **真实感** — 临床编码(CPT、ICD-10、HCPCS)与拒绝码(CO-97、N-130 等)均为真实世界标识符。
- **完整性** — 必填列无 NULL;可空列在表定义里逐列说明。
- **内部一致性** — 文档声明的每一项不变量在生成后都做了校验;参见 `_sql_queries.md` 中的合规性检查类查询。

---

**ER 文档完**
