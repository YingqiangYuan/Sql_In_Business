# 媒体行业 - 播客广告经济学 (Podcast Advertising Economics)

> **数据集:** `media_podcast_ad_economics_high`
> **复杂度:** 高 (13 张表, ~70,000+ 行)
> **生成方:** Fake Data Generator Agent
> **参考"今天":** 2026-06-21 (数据覆盖最近 60 天的业务运营)

---

## 目录

1. [给实习生的话:你将要做什么](#1-给实习生的话你将要做什么)
2. [业务背景:StreamCast Media 是一家什么样的公司](#2-业务背景streamcast-media-是一家什么样的公司)
3. [播客广告业务入门 (Podcast Ad 101)](#3-播客广告业务入门-podcast-ad-101)
4. [核心业务指标科普 (Business Metrics 101)](#4-核心业务指标科普-business-metrics-101)
5. [三方角色与利益分配](#5-三方角色与利益分配)
6. [数据集概览](#6-数据集概览)
7. [实体关系图](#7-实体关系图)
8. [表定义](#8-表定义)
9. [核心业务关系与数据流](#9-核心业务关系与数据流)
10. [KPI 字典](#10-kpi-字典)
11. [BI 主题域与仪表盘蓝图](#11-bi-主题域与仪表盘蓝图)
12. [文件清单](#12-文件清单)

---

## 1. 给实习生的话:你将要做什么

如果你是第一次接触 **数字广告 / 程序化广告 / 播客行业** 的实习生,先把这一节看完再读后面的内容。不熟悉业务的人直接看数据库表,会觉得每个字段都"看得懂英文但不懂用来干嘛"。这一节会帮你建立心智模型。

**这个数据集的本质是什么?**
这是 StreamCast Media (一家虚构的播客广告平台,可类比 Spotify 旗下的 Megaphone、或 Acast、Art19) 在过去 60 天的全量业务数据。表里既有 **业务运营数据** (谁听了什么播客、谁投了什么广告、广告卖了多少钱),也有 **支撑数据分析的明细** (每一次广告竞价的所有出价、每个听众的人群标签、每天每档节目的分成结算)。

**你作为实习生,在公司里的角色定位**
你是 **商业智能分析师 (Business Intelligence Analyst) / 数据分析师 (Data Analyst) 实习生**,直接汇报给 Revenue Operations (营收运营) 团队的经理。你的日常工作有三类:

1. **响应业务方的 ad-hoc 提数请求** — 例如销售总监问"上周技术类播客的 mid-roll 广告的实际 CPM 是多少",你写 SQL 拉数据。
2. **维护和优化常规仪表盘** — 例如每天早上 9 点要刷新的"广告库存填充率监控板",出问题时你要排查。
3. **做专题分析报告** — 例如 Q3 战略会前,CFO 要求一份"哪些广告主有流失风险" 的预警报告,你独立完成分析、出洞察、给建议。

**你不需要会的:** 你不需要懂广告投放算法本身怎么写、也不需要懂播客制作。

**你必须会的:** 你必须把每个业务指标都讲得清清楚楚 — "CPM 高 = 公司赚得多,但听众体验可能差" 这种 trade-off 你要张口就来。

---

## 2. 业务背景:StreamCast Media 是一家什么样的公司

### 2.1 公司一句话画像

**StreamCast Media** 是一家美国的 **程序化播客广告平台 (Programmatic Podcast Ad Platform)**。它本身 **不生产播客内容**,而是为 150+ 档独立播客节目提供 **广告变现的技术服务和销售渠道**。它的对标公司:Spotify 旗下的 Megaphone、Acast、Art19、Audacy。

简单类比:你可以把 StreamCast 理解为 **"播客界的字节穿山甲 / Google AdSense / Facebook Audience Network"** — 它是个 **中间平台**,一头连着 **流量供给侧 (播客主播)**,一头连着 **广告需求侧 (品牌方)**,撮合双方做广告交易并抽佣。

### 2.2 商业模式:它是怎么赚钱的?

StreamCast 的核心收入是 **广告抽佣**,具体运作流程:

```
1. 广告主在 StreamCast 平台充值预算,设置投放目标 (例如"投 25-34 岁旧金山的科技播客听众")
        │
        ▼
2. 听众打开 App 收听播客,播放到广告位 (pre-roll / mid-roll / post-roll)
        │
        ▼
3. 平台在 50 毫秒内发起实时竞价 (RTB),所有匹配的广告主竞价出 CPM 价格
        │
        ▼
4. 出价最高者赢得广告位 (但实际只付第二高价 +$0.01 — 这叫"二价拍卖")
        │
        ▼
5. 广告插入到播客流中播放给听众
        │
        ▼
6. 平台向广告主收费,扣除 30% 的平台佣金,剩余 70% 按周/月结算给播客主播
```

**收入公式 (核心要记住):**

```
平台日收入 = SUM(广告曝光数) × 实际 CPM ÷ 1000 × 30% 平台佣金率
节目主分成 = 同样的总额 × 70%
```

### 2.3 业务的核心难题

播客广告生意的几个 **永恒矛盾**,是数据分析最有价值的发力点:

| 矛盾 | 拉力 A | 拉力 B | 数据如何帮助 |
|------|--------|--------|--------------|
| 收入 vs 体验 | 多塞广告 → 收入多 | 多塞广告 → 听众烦 → 流失 | 找出每集塞几个广告 ROI 最高的甜蜜点 |
| 填充率 vs 单价 | CPM 卖高 → 单次曝光赚多 | CPM 卖高 → 广告主嫌贵不买 → 库存空置 | 动态定价:旺时高价、淡时低价 |
| 精准 vs 规模 | 投定向人群 → 转化率高 | 投定向人群 → 触达量小 → 难花完预算 | 衡量定向溢价是否真的带来等量回报 |
| 平台 vs 创作者 | 平台抽 30% | 创作者要 70% 分成够养活自己 | 帮主播看清"哪类内容 RPM 高" |

---

## 3. 播客广告业务入门 (Podcast Ad 101)

在你看任何表之前,先理解这 5 个最基础的概念。如果这 5 个概念你能复述给别人听,后面的数据全部可以秒懂。

### 3.1 三种广告位 (Ad Slot 类型)

播客的广告插槽有标准化的三种:

| 位置 | 中文叫法 | 典型时长 | 听众完播率 | 基础 CPM | 为什么这么值钱? |
|------|---------|---------|------------|----------|----------------|
| **Pre-roll** | 片头广告 | 15-30 秒 | ~88% | $15 | 听众刚打开,注意力最集中 |
| **Mid-roll** | 中插广告 | 30-60 秒 | ~95% | **$25** (最贵) | 听众已经投入了,不会为了跳广告而放弃后半集 |
| **Post-roll** | 片尾广告 | 15-30 秒 | ~42% | $8 (最便宜) | 很多人听完正片就关掉了,触达率最低 |

**业务洞察:** 为什么 Mid-roll 最值钱?因为 **完播率最高、广告主的信息传递最完整**。这是这门生意里最值钱的库存。

### 3.2 实时竞价 (RTB, Real-Time Bidding)

**RTB 是什么?** 每当一个听众即将播放到广告位的那一瞬间 (典型时长 50-100 毫秒),平台会:

1. **打包听众画像** — 年龄、地区、兴趣标签、听过什么节目
2. **广播给所有可能感兴趣的广告主** (campaign)
3. **每个广告主决定:出不出价?出多少?**
4. **价高者得**,广告插入播放

这是 **完全自动化** 的,人不参与每一笔交易。

### 3.3 第二价格拍卖 (Second-Price Auction / Vickrey Auction)

这是 **整个数字广告行业的核心机制**,你必须搞懂:

- **场景:** 5 个广告主同时竞价同一个广告位
- **报价:** A 出 $30 / B 出 $25 / C 出 $20 / D 出 $15 / E 出 $10
- **赢家:** A (出价最高)
- **实付:** **$25.01** (第二名的价 + $0.01),不是 $30!

**为什么这么设计?** 让广告主 **如实出自己心理价位**,而不用费心去算"我该比第二名出高多少"。这是诺贝尔奖级的机制设计,理论上能让市场达到最优效率。

**作为数据分析师你要关注:** 平台是不是 **真的** 按第二价格收费?有没有 bug 导致超收?这是 `ad_impression.winning_bid_cpm` vs `ad_impression.actual_charge_cpm` 字段的意义。

### 3.4 程序化广告投放 (DAI, Dynamic Ad Insertion)

**DAI 是什么?** 老式播客是把广告 **录死在音频文件里** 的 — 三年前的节目重听一遍,广告还是三年前那个,广告主也没法再给钱。

**动态广告插入 (DAI) 革命:** 广告位是 **空白占位符**,听众每次播放时 **实时插入当下竞价赢得的广告**。同一集节目,A 听众听到的可能是耐克广告,B 听众听到的是麦当劳广告。这让 **老节目持续变现**、**广告投放可定向**、**库存可二次销售**,是这门生意的技术底座。

### 3.5 三方关系链

```
[广告主]            [StreamCast 平台]            [播客主播]            [听众]
  ↓                       ↑                         ↓                  ↓
预算 $$$  →  竞价撮合 + 抽佣 30%  →  分成 70%  ←  注意力 + 收听时长
```

平台两头都要伺候好:广告主 (花钱方) 和 主播 (流量方),听众体验是 **共同的护城河**。

---

## 4. 核心业务指标科普 (Business Metrics 101)

下面这些英文缩写,是数字广告行业的"普通话"。**所有的会议、PPT、邮件都用这些词**。第一次看不懂没关系,但你必须背下来。

### 4.1 价格类指标 — "广告卖多少钱?"

| 指标 | 全称 | 计算公式 | 业务含义 | 谁关心? |
|------|------|---------|----------|---------|
| **CPM** | Cost Per Mille (千次曝光成本) | 广告主付费 ÷ 曝光次数 × 1000 | 每 1000 次广告播放 **广告主付多少钱**。是 **广告主视角的支出单价**,也是 **平台视角的售价**。 | 销售、广告主、CFO |
| **eCPM** | effective CPM | 实际收入 ÷ 总曝光数 × 1000 | "真实落地的 CPM",混合了赢拍价 + 第二价格折扣后的 **实际平均售价** | RevOps、平台分析师 |
| **RPM** | Revenue Per Mille (千次播放收入) | **主播净收入** ÷ 节目播放次数 × 1000 | 一档节目每 1000 次播放能让 **主播** 拿到多少分成 (扣除 30% 平台佣金后) | 播客主播本人 |
| **Base CPM** | 基础 CPM | (查表 `ad_slot_template.base_cpm_rate`) | 广告位的 **底价**,广告主出价不能低于这个数 | 平台定价策略团队 |

**CPM 和 RPM 的关系 — 实习生最容易混的一点:**

```
平台对外卖广告:    CPM = $20  ← 广告主付的价
扣 30% 平台费:    -$6
主播分到 70%:    = $14
按播放数算:       RPM = $14 / (典型每次播放 1.5 个广告) ≈ $9.3 per 1000 plays
```

CPM 是 **广告位价格**,RPM 是 **节目变现效率**。一档节目可以靠 **多塞广告**让 RPM 升高 (但听众烦),也可以靠 **提高听众质量** (吸引更高 CPM 的广告主) 提升 RPM (听众体验不受损)。后者是 **正解**。

### 4.2 效果类指标 — "广告有没有效?"

| 指标 | 全称 | 公式 | 业务含义 |
|------|------|------|----------|
| **Completion Rate** | 完播率 | 听完整个广告的次数 ÷ 总曝光数 | 听众有没有真的听完?反映广告内容质量 + 听众粘性 |
| **Skip Rate** | 跳过率 | 中途快进掉广告的次数 ÷ 总曝光数 | 越高越说明广告烦人,也说明节目无快进音轨 |
| **CTR** | Click-Through Rate (点击率) | 点击广告链接次数 ÷ 曝光数 | 播客广告 CTR 较低 (~0.5-1.5%),因为听众多在开车/做家务 |
| **Conversion Rate** | 转化率 | 实际下单/注册数 ÷ 曝光数 | 终极指标,但归因复杂 (听众听了广告 → 几天后才下单) |

### 4.3 投资回报类指标 — "广告主赚不赚?"

| 指标 | 全称 | 公式 | 业务含义 |
|------|------|------|----------|
| **CPA** | Cost Per Acquisition (单次获客成本) | 广告总花费 ÷ 获得的新客户数 | 广告主最关心的最终 KPI:"花 X 块买一个客户" |
| **CPCV** | Cost Per Completed View (单次完整观看成本) | 广告总花费 ÷ 完整听完广告的次数 | 比 CPM 更严格 — 没听完的不算,所以 CPCV 通常 > CPM/1000 |
| **ROAS** | Return On Ad Spend (广告支出回报率) | 广告带来的营收 ÷ 广告花费 | "花 1 块广告费,赚回几块钱?" ROAS = 3 是 SaaS 业内的健康线 |
| **LTV** | Customer Lifetime Value (客户终身价值) | 单客户在留存期内累计贡献的营收 | 用来判断 CPA 划不划算 (LTV / CPA > 3 通常安全) |

### 4.4 库存运营类指标 — "广告位有没有卖出去?"

| 指标 | 全称 | 公式 | 业务含义 |
|------|------|------|----------|
| **Fill Rate** | 填充率 | 实际播出广告的次数 ÷ 可用广告位次数 | "广告位有没有空着?" 业内健康值 90%+ |
| **Sell-Through Rate** | 售出率 | 同 Fill Rate,语境略偏销售方 | 销售用,关注库存是否被"消化"掉 |
| **Inventory** | 广告库存 | 给定时间段内可投放广告位的总数 | 平台的"货架"。库存 = 听众播放次数 × 每集广告位数 |
| **Win Rate** | 赢拍率 | 广告主赢拍数 ÷ 总参与拍卖数 | 广告主视角:我出价 100 次,赢了几次?用来调节出价策略 |

### 4.5 拍卖市场类指标 — "市场竞争激烈不?"

| 指标 | 含义 | 业务用法 |
|------|------|----------|
| **Bidders per Auction** | 每场拍卖的参与者数量 | 平均 6+ 个出价者 = "卖方市场" (StreamCast 占优);< 2 = "买方市场" (库存被低估) |
| **Bid Spread** | 出价分散度 (最高 - 最低) | 越大说明广告主对该库存的估值越分歧 → 拍卖机制越有用 |
| **Audience Match Score** | 定向匹配度 (0-1) | 听众多大程度上符合广告主设置的人群定向条件 |

### 4.6 听众/参与类指标

| 指标 | 含义 |
|------|------|
| **DAU/MAU** | 日活/月活听众数 |
| **Listening Hours** | 收听时长 (总/人均) |
| **Subscriber Count** | 订阅听众数 (区别于一次性听众) |
| **Churn Rate** | 流失率 |
| **Ad Frequency** | 广告频次 — 一个听众一天 / 一周内被同一广告主轰炸了几次 |
| **Ad Fatigue** | 广告疲劳 — 同一听众听同一广告太多次后,产生反感、跳过率上升的现象 |

---

## 5. 三方角色与利益分配

| 角色 | 在数据集里的表 | 利益诉求 | 典型分析问题 |
|------|---------------|----------|--------------|
| **平台 StreamCast** | (一切表汇总成 `revenue_settlement`) | 最大化抽佣总额,同时维持长期生态健康 | "如何提高 fill rate"、"哪些库存被低估应该提价" |
| **广告主 Advertiser** | `advertiser`, `ad_campaign`, `ad_creative` | 用最少的钱换最多的转化 (CPA 最低) | "我的素材 A 和 B 哪个效果好"、"该提高出价吗" |
| **播客主播 Podcast Creator** | `podcast`, `podcast_episode` (映射到 `revenue_settlement`) | 最大化 RPM、内容创作自由 | "我的节目 RPM 跟同行比怎么样"、"哪类选题最赚钱" |
| **听众 Listener** | `listener`, `listener_segment`, `play_session` | 免费听到优质内容,不被广告烦扰 | (平台代表听众视角分析) "广告频次到几次以上听众开始流失" |

收入分成铁律:**平台 30% / 主播 70%** (Spotify、Acast 等行业惯例)。

---

## 6. 数据集概览

### 6.1 关键统计

| 指标 | 值 |
|------|-----|
| 表总数 | 13 |
| 总行数 | ~120,000+ |
| 外键关系 | 14 |
| 数据时间跨度 | 最近 60 天 |
| SQLite 数据库 | `media_podcast_ad_economics_high.sqlite` |

### 6.2 各表行数 (按拓扑顺序)

| # | 表名 | 行数级别 | 类型 | 作用 |
|---|------|---------|------|------|
| 01 | `podcast` | ~50 | 主数据 | 播客节目元信息 |
| 02 | `podcast_episode` | ~200 | 主数据 | 每集元信息 |
| 03 | `ad_slot_template` | 3 | 字典表 | pre/mid/post-roll 三种广告位模板 |
| 04 | `episode_ad_slot` | ~600 | 关系 | 每集具体的广告位实例 |
| 05 | `advertiser` | 40 | 主数据 | 广告主公司 |
| 06 | `ad_campaign` | ~98 | 主数据 | 广告主的投放活动 (curated 品牌各 3 个) |
| 07 | `ad_creative` | ~244 | 主数据 | 广告音频素材 (每 campaign 2-3 个) |
| 08 | `listener` | 5,000 | 主数据 | 匿名听众画像 |
| 09 | `listener_segment` | ~10,000 | 关系 | 听众的兴趣 / 行为标签 |
| 10 | `play_session` | ~15,000 | 事件 | 听众一次收听会话 |
| 11 | `ad_impression` | ~15,000-30,000 | 事件 | **核心变现表** — 每次广告曝光 |
| 12 | `ad_auction_log` | ~50,000-130,000 | 事件 | 拍卖日志 (每次曝光对应 2-6 条出价) |
| 13 | `revenue_settlement` | ~1,500-2,500 | 汇总 | 每天每节目的收入结算 (仅含有曝光的节目×日) |

### 6.3 关键事件级表 (Event-level Tables)

**事件级表** 指的是 **每行代表一个动作发生** 的表,这些是写 SQL 时最容易出错也最有价值的表:

- `play_session`:每次收听
- `ad_impression`:每次广告曝光 (= 一次收入入账)
- `ad_auction_log`:每次出价 (一次曝光对应多条出价,只有一个赢家)

---

## 7. 实体关系图

```mermaid
erDiagram
    podcast ||--o{ podcast_episode : "有多集"
    podcast ||--o{ revenue_settlement : "每日结算"
    podcast_episode ||--o{ episode_ad_slot : "包含广告位"
    podcast_episode ||--o{ play_session : "被收听"
    ad_slot_template ||--o{ episode_ad_slot : "类型定义"
    episode_ad_slot ||--o{ ad_impression : "产生曝光"
    advertiser ||--o{ ad_campaign : "运营投放"
    ad_campaign ||--o{ ad_creative : "包含素材"
    ad_campaign ||--o{ ad_auction_log : "参与竞价"
    ad_creative ||--o{ ad_impression : "实际投放"
    listener ||--o{ listener_segment : "归属标签"
    listener ||--o{ play_session : "发起收听"
    play_session ||--o{ ad_impression : "触发广告曝光"
    ad_impression ||--o{ ad_auction_log : "产生拍卖日志"

    podcast {
        int id PK
        string podcast_name
        string category "节目分类(科技/商业/健康等)"
        string host_name
        date launch_date
        int avg_episode_duration_min
        int subscriber_count "订阅数"
        float avg_completion_rate "平均完播率"
        string target_audience_age
        boolean is_premium "是否会员专享(无广告)"
    }

    podcast_episode {
        int id PK
        int podcast_id FK
        int episode_number
        string title
        datetime publish_date
        int duration_seconds
        text description
        int total_plays_to_date "累计播放数"
    }

    ad_slot_template {
        int id PK
        string slot_type UK "pre_roll/mid_roll/post_roll"
        string slot_name
        int typical_duration_sec
        float base_cpm_rate "基础CPM底价"
        float avg_completion_rate
    }

    episode_ad_slot {
        int id PK
        int episode_id FK
        int slot_template_id FK
        int position_seconds "插入位置(秒)"
        int max_duration_sec
    }

    advertiser {
        int id PK
        string company_name
        string industry_vertical "广告主所属行业"
        string account_manager_email
        date onboarding_date
        decimal total_budget_usd
        float avg_cpa_target "目标CPA"
        text competitor_exclusion_list
    }

    ad_campaign {
        int id PK
        int advertiser_id FK
        string campaign_name
        date start_date
        date end_date
        decimal total_budget_usd
        decimal window_budget_usd "本60天窗口部署预算"
        decimal daily_budget_cap_usd "每日预算上限"
        int target_impressions
        float max_bid_cpm "最高出价CPM"
        string target_segment_age "人群年龄定向"
        string target_segment_geo "地域定向"
        string target_podcast_category "节目类型定向"
    }

    ad_creative {
        int id PK
        int campaign_id FK
        string creative_name
        int duration_sec
        string audio_file_url
        text script_text "广告文案"
        boolean has_call_to_action "是否含行动号召"
        date created_date
        date expiry_date
    }

    listener {
        int id PK
        string listener_uuid UK
        string age_group
        string gender
        string location_state
        string location_metro
        date first_listen_date
        float total_listening_hours
        float avg_ad_skip_rate "平均广告跳过率"
        boolean is_premium_subscriber "是否会员(免广告)"
    }

    listener_segment {
        int id PK
        int listener_id FK
        string segment_name "Tech_Enthusiast/Fitness_Oriented..."
        float segment_score "置信度0-1"
        date assigned_date
    }

    play_session {
        int id PK
        int listener_id FK
        int episode_id FK
        datetime session_start_time
        datetime session_end_time
        int total_play_duration_sec
        float completion_percentage
        string device_type "mobile/desktop/smart_speaker"
        float playback_speed "1x/1.5x/2x"
    }

    ad_impression {
        int id PK
        int play_session_id FK
        int ad_slot_id FK
        int creative_id FK
        datetime impression_time
        float winning_bid_cpm "赢拍价"
        float actual_charge_cpm "实际收费(第二价+0.01)"
        int ad_duration_played_sec
        boolean was_skipped
        int skip_after_seconds
        boolean was_completed
        boolean was_clicked "听众是否点击广告链接"
        boolean converted "是否产生转化(注册/下单)"
    }

    ad_auction_log {
        int id PK
        int impression_id FK
        int campaign_id FK
        float bid_cpm
        int bid_rank "排名1=赢家"
        boolean won_auction
        datetime bid_time
        float audience_match_score "受众匹配度0-1"
    }

    revenue_settlement {
        int id PK
        date settlement_date
        int podcast_id FK
        int total_impressions
        decimal total_revenue_usd "总收入"
        decimal platform_fee_usd "平台30%抽成"
        decimal podcast_payout_usd "主播70%分成"
        float rpm "Revenue per 1000 plays"
        float avg_cpm
        float fill_rate
    }
```

---

## 8. 表定义

下面按业务语义把 13 张表分成 4 组讲解:**内容侧 / 广告主侧 / 用户侧 / 财务侧**。

### 8.A 内容侧 (Content Supply) — 节目与广告位

#### 8.1 `podcast` — 播客节目

**业务定位:** 平台上的内容资产清单。一档节目 = 一个"出版物",有固定主持人、固定调性。

| 列 | 类型 | 业务说明 |
|----|------|---------|
| id | INTEGER PK | 主键 |
| podcast_name | STRING(150) | 节目名称 |
| category | STRING(50) | 内容分类 (Technology/Business/Health/True Crime 等) |
| host_name | STRING(100) | 主持人 |
| launch_date | DATE | 节目首播日期 |
| avg_episode_duration_min | INTEGER | 平均每集时长 (分钟) |
| subscriber_count | INTEGER | 订阅数,粗略反映节目体量 |
| avg_completion_rate | FLOAT | 平均完播率 — 听众听完整集的比例 |
| target_audience_age | STRING(20) | 目标年龄段 (18-24, 25-34...) |
| is_premium | BOOLEAN | 是否会员专享 (true = 无广告,不产生 ad_impression) |

**业务规则:**
- **会员专享节目** (`is_premium = true`) 占 10-15%,**不产生任何广告收入**,但能给平台带订阅费 (本数据集未建模订阅费部分)
- 完播率高的节目 → 广告主愿意出更高 CPM
- 分类决定广告主的定向竞争激烈度 (Tech > News > Comedy)

---

#### 8.2 `podcast_episode` — 单集节目

**业务定位:** 每一集就是一个独立的"广告位载体"。

| 列 | 类型 | 业务说明 |
|----|------|---------|
| id | INTEGER PK | |
| podcast_id | INTEGER FK | 所属节目 |
| episode_number | INTEGER | 集号 |
| title | STRING(200) | 标题 — 实际工作中标题里的关键词很有价值 (例如 "ChatGPT" 类标题 RPM 通常高) |
| publish_date | DATETIME | 发布时间 |
| duration_seconds | INTEGER | 时长 (秒) |
| description | TEXT | 简介 |
| total_plays_to_date | INTEGER | 累计播放数 — 反映这一集的"长尾"价值 |

**业务规则:**
- 单集时长 > 20 分钟才会有 **mid-roll** 广告位 (短集塞不下)
- 单集时长决定广告位数量:< 20 分钟 = 2 个 (pre + post),> 20 分钟 = 3 个 (pre + mid + post)

---

#### 8.3 `ad_slot_template` — 广告位模板 (字典表)

**业务定位:** 整个平台只有 3 种标准化广告位类型。

| slot_type | 中文 | 典型时长 | 基础 CPM | 行业完播率 |
|-----------|------|---------|----------|------------|
| `pre_roll` | 片头 | 30 秒 | $15 | 88% |
| `mid_roll` | 中插 | 60 秒 | **$25** | **95%** (最贵!) |
| `post_roll` | 片尾 | 30 秒 | $8 | 42% |

**为什么 mid-roll 最值钱?** 听众已经投入 10+ 分钟,**沉没成本** 让他们不会因为广告就放弃后半集。所以 **mid-roll 是整个生意里最赚钱的库存**,平台、主播、广告主全都盯着它。

---

#### 8.4 `episode_ad_slot` — 单集广告位实例

**业务定位:** 把"广告位模板"应用到具体某一集,生成实际可竞价的库存单元。

| 列 | 类型 | 业务说明 |
|----|------|---------|
| id | INTEGER PK | |
| episode_id | INTEGER FK | 所属单集 |
| slot_template_id | INTEGER FK | 引用 `ad_slot_template` |
| position_seconds | INTEGER | 插入位置 (从单集开头算的秒数) |
| max_duration_sec | INTEGER | 这个位置最长允许多久的广告 |

**业务规则:**
- pre_roll 永远 `position_seconds = 0`
- mid_roll 位于单集时长的中点附近
- post_roll 在结尾前 30 秒

---

### 8.B 广告主侧 (Demand Side) — 广告主 / 活动 / 素材

#### 8.5 `advertiser` — 广告主

**业务定位:** 在平台开户的品牌方。例如 Nike、Coca-Cola、SquareSpace 这类公司。

| 列 | 类型 | 业务说明 |
|----|------|---------|
| id | INTEGER PK | |
| company_name | STRING(150) | 公司名 |
| industry_vertical | STRING(50) | 所属行业 (E-commerce/FinTech/SaaS/CPG/Automotive/Healthcare 等) |
| account_manager_email | STRING(100) | StreamCast 内部对应的客户经理 (AE) |
| onboarding_date | DATE | 入驻日期 |
| total_budget_usd | DECIMAL(12,2) | 在平台的总预算承诺 |
| avg_cpa_target | FLOAT | 广告主自己设定的目标 CPA (单次获客成本) |
| competitor_exclusion_list | TEXT | 竞品屏蔽名单 (例如 Coca-Cola 要求不和 Pepsi 出现在同一集) |

**业务规则:**
- 大客户 1 个 advertiser 可以同时跑 1-3 个 campaign
- 预算耗尽自动暂停所有 campaign

---

#### 8.6 `ad_campaign` — 广告活动 (核心)

**业务定位:** 广告主发起的一次具体投放活动,有目标人群、预算、时间窗口。

| 列 | 类型 | 业务说明 |
|----|------|---------|
| id | INTEGER PK | |
| advertiser_id | INTEGER FK | 所属广告主 |
| campaign_name | STRING(150) | 活动名 (如 "Nike - Running Shoes Spring Launch") |
| start_date / end_date | DATE | 投放时间窗 |
| total_budget_usd | DECIMAL(10,2) | 活动总预算 (lifetime/headline 量级,广告主级承诺) |
| window_budget_usd | DECIMAL(10,2) | **本 60 天窗口实际部署的预算** (与窗口真实交付同量级)。预算消耗/pacing 类查询 (Q5/Q7/Q23) 用这个,而非 total_budget_usd — 否则在 60 天采样下消耗率恒≈0%、Q5 永远空集 |
| daily_budget_cap_usd | DECIMAL(8,2) | 每日花费上限 (防止预算一天烧完) |
| target_impressions | INTEGER | 目标曝光数 |
| max_bid_cpm | FLOAT | 最高出价 — 拍卖时不会出超过这个数 |
| target_segment_age | STRING | 年龄定向 (例 "25-34,35-44") |
| target_segment_geo | STRING | 地域定向 (例 "US-CA,US-NY") |
| target_podcast_category | STRING | 节目类型定向 |

**业务规则 — Budget Pacing (预算调配):**
拍卖系统会自动 **均匀消耗预算**。例如 30 天 $30K 预算,理想日均 $1K。系统会根据 "已花百分比 vs 已过百分比" 动态调节出价激进度。

---

#### 8.7 `ad_creative` — 广告素材

**业务定位:** 实际播给听众的音频文件 (15/30/60 秒)。一个 campaign 通常有 2-3 个素材做 A/B 测试。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| campaign_id | FK |
| creative_name | 例如 "Creative A - 30s with CTA" |
| duration_sec | 15/30/60 秒 |
| audio_file_url | CDN 音频地址 |
| script_text | 文案 |
| has_call_to_action | 是否包含"访问网站/扫码"等 CTA |
| created_date / expiry_date | 素材生命周期 |

**业务知识:** 行业经验是 **30 秒带 CTA** 的素材综合 ROI 最优 — 15 秒太短信息不够,60 秒太长被跳过率高。

---

### 8.C 听众侧 (Supply Side) — 听众 / 标签 / 收听会话

#### 8.8 `listener` — 听众画像

**业务定位:** 匿名化的听众档案。注意,在隐私合规框架下,平台只能用 UUID 标识,不能用真实身份。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| listener_uuid | 匿名 UUID |
| age_group | 年龄段 |
| gender | 性别 (可空) |
| location_state | 美国州代码 |
| location_metro | 大都市区 |
| first_listen_date | 首次收听日期 |
| total_listening_hours | 累计听了多少小时 — 反映粘性 |
| avg_ad_skip_rate | **该听众的"广告耐受度"**,0-1,越高越爱跳广告 |
| is_premium_subscriber | 会员 = 不投广告 = 平台拿不到广告收入 (但有订阅费) |

**业务关键:** `is_premium_subscriber = True` 的听众的所有收听 **完全不产生 ad_impression**。

---

#### 8.9 `listener_segment` — 听众兴趣标签

**业务定位:** 实现 **人群定向广告** 的核心。一个听众可以同时归属 1-3 个标签。

例:
- 听众 #123 → `Tech_Enthusiast` (置信 0.9) + `Finance_Savvy` (置信 0.7)
- 这个听众的广告位会被 SaaS 公司、FinTech 公司共同竞价,溢价 30-50%

常见标签:Tech_Enthusiast, Fitness_Oriented, Finance_Savvy, Early_Adopter, Foodie, Parent, Pet_Owner, Gamer 等。

---

#### 8.10 `play_session` — 收听会话

**业务定位:** **核心事件表 1** — 每一次听众点开播放都生成一行。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| listener_id / episode_id | 谁听了什么 |
| session_start_time / end_time | 会话起止 |
| total_play_duration_sec | 实际播放秒数 (可能 < 单集时长) |
| completion_percentage | 完播率百分比 |
| device_type | mobile / desktop / smart_speaker |
| playback_speed | 1.0x / 1.5x / 2x 倍速 |

**重要规则:** 听众可能没听完整集 → 后面的 mid-roll/post-roll 没机会播 → `ad_impression` 不会生成对应记录。这就是 **"播放进度决定库存触达"** 的物理规律。

---

### 8.D 财务侧 (Monetization) — 曝光 / 拍卖 / 结算

#### 8.11 `ad_impression` — 广告曝光 (核心收入表)

**业务定位:** **这张表是整个数据集最重要的表**。每一行 = 一次广告播给一个听众 = 一笔收入入账。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| play_session_id | 所属收听会话 |
| ad_slot_id | 哪个广告位 |
| creative_id | 播了哪条素材 |
| impression_time | 何时播的 |
| winning_bid_cpm | **赢拍出价** (第一名的出价) |
| actual_charge_cpm | **实际收费** (= 第二名出价 + $0.01) |
| ad_duration_played_sec | 听众听了几秒 |
| was_skipped | 有没有快进掉 |
| skip_after_seconds | 第几秒被跳的 |
| was_completed | 有没有完整听完 |
| was_clicked | 听众有没有点击广告链接 (播客 CTR 较低, ~0.5-1.5%, 仅完播的曝光才可能点击) |
| converted | 点击后有没有产生转化 (注册/下单), 约 15% 的点击会转化 |

> **不变式:** 会员听众 (`listener.is_premium_subscriber = true`) 与会员专享节目 (`podcast.is_premium = true`) **都不产生任何 ad_impression**。所以本表里出现的每一行,其听众和节目一定都是非会员/含广告的。

**收入计算:**

```
单笔收入 USD = actual_charge_cpm / 1000

平台日总收入 = SUM(actual_charge_cpm) / 1000 当天所有 ad_impression
```

---

#### 8.12 `ad_auction_log` — 拍卖日志

**业务定位:** 每一次 ad_impression 背后,**所有参与竞价的出价记录** (一次曝光产生 2-6 条日志,只有 1 条 `won_auction = true`)。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| impression_id | 关联到 ad_impression |
| campaign_id | 出价的广告活动 |
| bid_cpm | 这次出价的金额 |
| bid_rank | 排名 (1 = 赢家) |
| won_auction | 是否赢 |
| bid_time | 出价时间戳 |
| audience_match_score | 听众和该 campaign 定向条件的匹配度 (0-1) |

**这张表为什么重要?** 它能回答 **"市场竞争激烈程度"** — 平均一次拍卖几个人抢?谁出价最稳?第二名和第一名差距多大?这些是平台定价策略团队的必备弹药。

---

#### 8.13 `revenue_settlement` — 收入结算

**业务定位:** 把 `ad_impression` 按 "节目 × 日期" 维度聚合,生成每天每节目的结算单。这是 **付主播分成** 的依据,也是平台每日财务汇报的基础。

| 列 | 业务说明 |
|----|---------|
| id | PK |
| settlement_date | 结算日期 |
| podcast_id | 节目 |
| total_impressions | 当日总曝光 (= 当日该节目所有 ad_impression 计数) |
| total_revenue_usd | 总收入 (= SUM(actual_charge_cpm) / 1000) |
| platform_fee_usd | 平台 30% 抽成 |
| podcast_payout_usd | 主播 70% 分成 |
| rpm | 当日 RPM = (主播 70% 净收入 / 当日播放数) × 1000 |
| avg_cpm | 当日 **曝光加权 eCPM** = total_revenue / total_impressions × 1000 (等价于 AVG(actual_charge_cpm)) |
| fill_rate | 当日填充率 = 已成交广告位 / 可触达广告位 (恒 ≤ 1.0) |

**业务规则:**
- 本表是 `ad_impression` 按 "节目 × 日期" 的**真实聚合**,不是独立随机值 — 所以 `revenue_settlement` 的口径与直接在 `ad_impression` 上现算的 eCPM/RPM 完全一致。
- **会员专享节目** (`is_premium = true`) 不含广告 → 没有曝光 → **不会出现在本表中** (没有任何结算行)。
- 只有产生过曝光的 "节目 × 日期" 才有结算行 (当天没卖出广告就不入账)。

> ⚠️ **两套 fill_rate 口径(写 SQL 时注意)**:本表的 `fill_rate` 分母是"听众**实际触达到**的广告位"(未播放到的 mid/post-roll 不计入分母)。而 SQL Query 2/Query 4 现算的 `fill_rate` 分母是"**全部会话-广告位对**"(含听众没听到的位)。两者都 ≤100% 但口径不同、数值会不一样:settlement 偏高(只看能触达的库存有没有卖出),Q2/Q4 偏低(把没听到的库存也算作"未填充")。跨查询对比时务必说明用的是哪一套。

---

## 9. 核心业务关系与数据流

### 9.1 一次广告变现的完整链路 (端到端)

```
[听众 listener]
    │ 1. 打开节目 → 创建 play_session
    ▼
[收听会话 play_session]
    │ 2. 播放到 pre_roll 位置 (position_seconds = 0)
    ▼
[广告位 episode_ad_slot]
    │ 3. 触发拍卖
    ▼
[拍卖 ad_auction_log] (2-6 条出价)
    │ 4. 选出赢家 (bid_rank=1, won_auction=True)
    ▼
[广告曝光 ad_impression]
    │ 5. 收费 = 第二价 + $0.01,记录 actual_charge_cpm
    ▼
[每日聚合 → revenue_settlement]
    │ 6. 当日所有 impression 按 podcast 聚合
    ▼
[平台收入 30% / 主播分成 70%]
```

### 9.2 关键 JOIN 路径速查

**从 ad_impression 反查节目分类 (最常用):**

```sql
ad_impression
  → play_session (via play_session_id)
  → podcast_episode (via episode_id)
  → podcast (via podcast_id)  -- 取 category
```

**从 ad_impression 反查广告主行业:**

```sql
ad_impression
  → ad_creative (via creative_id)
  → ad_campaign (via campaign_id)
  → advertiser (via advertiser_id)  -- 取 industry_vertical
```

**从 ad_impression 反查听众标签:**

```sql
ad_impression
  → play_session
  → listener
  → listener_segment  -- 取 segment_name
```

---

## 10. KPI 字典

按主题域整理。每个 KPI 注明 **公式 + 业务含义 + 谁关心**。

### 10.1 平台变现 KPI

| KPI | 公式 | 业务含义 | 关注人 |
|-----|------|---------|--------|
| **Total Revenue** | `SUM(ad_impression.actual_charge_cpm) / 1000` | 平台广告总收入 (主播 + 平台一起) | CFO, RevOps |
| **Platform Net Revenue** | `Total Revenue × 30%` | 平台净收入 (扣完分成后) | CFO |
| **Creator Payout** | `Total Revenue × 70%` | 主播分成总额 | Finance |
| **Avg CPM (eCPM)** | `AVG(actual_charge_cpm)` | 实际成交均价 | Sales, RevOps |
| **Fill Rate** | `COUNT(ad_impression) / COUNT(episode_ad_slot × eligible play_session)` | 库存填充率 | Operations |
| **RPM** | `(Creator Payout / play_session count) × 1000` | 主播视角变现效率 | Podcast Creator |

### 10.2 广告主表现 KPI

| KPI | 公式 | 业务含义 | 关注人 |
|-----|------|---------|--------|
| **Spend** | `SUM(actual_charge_cpm) / 1000` (per campaign) | campaign 已花金额 | Advertiser |
| **Budget Utilization %** | `Spend / window_budget_usd × 100` | 预算消耗率 (用窗口部署预算,口径才有意义) | Account Manager |
| **Impressions Delivered** | `COUNT(ad_impression)` per campaign | 已交付曝光数 | Advertiser |
| **Completion Rate** | `SUM(was_completed) / COUNT(*)` | 完播率 | Advertiser, UX |
| **Skip Rate** | `SUM(was_skipped) / COUNT(*)` | 跳过率 | Advertiser, UX |
| **Cost per Completed View (CPCV)** | `Spend / completed_impressions` | 单次完整收听成本 | Advertiser |
| **CTR** | `SUM(was_clicked) / COUNT(*)` | 点击率 (`ad_impression.was_clicked` 已建模) | Advertiser |
| **Conversion Rate** | `SUM(converted) / COUNT(*)` | 转化率 (`ad_impression.converted` 已建模) | Advertiser, Marketing |
| **CPA** | `Spend / SUM(converted)` | 单次获客成本 (用真实转化数,SUM(converted)=0 时为 NULL) | Advertiser, Marketing Director |
| **Win Rate** | `SUM(won_auction) / COUNT(*)` (per campaign) | 拍卖赢拍率 | Advertiser DSP |
| **Targeting Match Lift** | `Full Match CTR / No Match CTR` | 精准定向的效果提升 (按定向匹配档位分组算 CTR) | Advertiser |

### 10.3 主播 / 节目 KPI

| KPI | 公式 | 业务含义 |
|-----|------|---------|
| **Plays per Episode** | `COUNT(play_session) per episode` | 单集播放数 |
| **Avg Completion %** | `AVG(play_session.completion_percentage)` | 节目粘性 |
| **Subscriber Count** | `podcast.subscriber_count` | 订阅数 |
| **Daily RPM** | `revenue_settlement.rpm` | 主播每日变现效率 |
| **Category RPM Benchmark** | category 内 RPM 的中位数 / 75 分位 | 同行对标 |

### 10.4 拍卖市场 KPI

| KPI | 公式 | 业务含义 |
|-----|------|---------|
| **Avg Bidders per Auction** | `COUNT(ad_auction_log) / COUNT(DISTINCT impression_id)` | 市场竞争激烈度 |
| **Bid Spread** | `MAX(bid_cpm) - MIN(bid_cpm)` per auction | 估值分歧度 |
| **Winner's Savings** | `winning_bid_cpm - actual_charge_cpm` | 第二价机制节省的钱 |
| **Second-Price Premium** | `actual_charge_cpm - second_bid` | 二价机制的超收 (应≈$0.01) |

### 10.5 听众体验 KPI

| KPI | 公式 | 业务含义 |
|-----|------|---------|
| **Ad Frequency** | `COUNT(ad_impression) / unique_listener` per period | 单听众广告频次 |
| **Ad Fatigue Score** | 同广告主曝光数 × skip_rate | 广告疲劳分 |
| **Premium Conversion Rate** | `is_premium_subscriber / total listener` | 会员订阅率 |

---

## 11. BI 主题域与仪表盘蓝图

### 11.1 6 个 BI 主题域

| 主题域 | 核心问题 | 主要表 | 关键 KPI |
|--------|---------|--------|---------|
| **A. 平台收入优化** | "如何赚更多?填充率 / CPM / 库存利用率" | revenue_settlement, ad_impression, episode_ad_slot | Fill Rate, eCPM, Revenue/Day |
| **B. 广告主 ROI** | "广告主投得值不值?" | ad_campaign, ad_impression, ad_creative | CPM, Completion Rate, CPCV, CPA |
| **C. 主播变现** | "主播能拿多少?如何拿更多?" | revenue_settlement, podcast, podcast_episode | RPM, Plays, Payout |
| **D. 听众体验** | "广告会不会把听众气走?" | listener, play_session, ad_impression | Skip Rate, Ad Frequency, Fatigue |
| **E. 拍卖市场动态** | "市场竞争如何?定价合理吗?" | ad_auction_log, ad_impression, ad_campaign | Bidders/Auction, Bid Spread, Win Rate |
| **F. 战略洞察** | "下一个季度该押注哪里?" | 多表 (趋势分析) | YoY Growth, Vertical Trends |

### 11.2 推荐仪表盘列表 (示例)

**L3 战略层 (CEO/CMO/CFO 每周看一次):**
- 周度营收趋势 + YoY 对比
- 广告主行业占比变化
- 内容分类 RPM 排行

**L2 运营层 (经理每天看):**
- 当日 Fill Rate 监控板
- 广告主预算消耗预警
- 大客户 campaign 健康度
- 单广告主广告频次告警 (反疲劳)

**L1 分析层 (分析师按需查询):**
- 一次性 ad-hoc 提数请求 — 这就是你做的最多的事

---

## 12. 文件清单

| 文件 | 用途 |
|------|------|
| `media_podcast_ad_economics_high_data_generator.py` | 数据生成脚本 (Python + Polars + SQLAlchemy) |
| `media_podcast_ad_economics_high_er_document.md` | 英文版 ER 文档 |
| `media_podcast_ad_economics_high_er_document-cn.md` | **本文档** (中文版,含业务背景科普) |
| `media_podcast_ad_economics_high_sql_queries.md` | 英文版 SQL 查询参考 |
| `media_podcast_ad_economics_high_sql_queries-cn.md` | 中文版 SQL 查询参考 (含业务情景说明) |
| `media_podcast_ad_economics_high.sqlite` | SQLite 数据库 |
| `data/01_podcast.tsv` ~ `13_revenue_settlement.tsv` | 13 张 TSV 文件 (按拓扑顺序编号) |

---

## 附录:常见业务术语速查表

| 缩写 | 全称 | 中文 | 一句话 |
|------|------|------|--------|
| CPM | Cost Per Mille | 千次曝光成本 | 广告主付 X 元买 1000 次广告播放 |
| RPM | Revenue Per Mille | 千次播放收入 | 主播每 1000 次节目播放赚 X 元 |
| CPA | Cost Per Acquisition | 单次获客成本 | 花 X 元拉一个新客户 |
| CPCV | Cost Per Completed View | 单次完整观看成本 | 花 X 元让一个人完整听完广告 |
| CTR | Click-Through Rate | 点击率 | 1000 次曝光中有几次被点击 |
| CTA | Call To Action | 行动号召 | 广告里的"立即下单 / 访问官网" |
| RTB | Real-Time Bidding | 实时竞价 | 50 毫秒内完成的自动化广告拍卖 |
| DAI | Dynamic Ad Insertion | 动态广告插入 | 播放时实时插广告 (老节目可二次变现) |
| DSP | Demand-Side Platform | 需求方平台 | 广告主用的程序化采购工具 |
| SSP | Supply-Side Platform | 供给方平台 | 媒体方用的程序化售卖工具 (StreamCast 是 SSP) |
| eCPM | effective CPM | 实际 CPM | 综合多种定价后的真实平均成交价 |
| ROAS | Return On Ad Spend | 广告支出回报 | 花 1 元广告赚回几元 |
| LTV | Lifetime Value | 客户终生价值 | 一个客户终生贡献多少钱 |
| DAU/MAU | Daily/Monthly Active Users | 日活/月活 | 活跃用户规模 |
| Fill Rate | — | 填充率 | 广告位有没有空着 |
| Pre/Mid/Post-roll | — | 片头/中插/片尾广告 | 三种广告位置 |
| Frequency Cap | — | 频次封顶 | 限制单用户一段时间看广告的次数 |
| Brand Safety | — | 品牌安全 | 防止广告出现在不当内容旁边 |
| First-Price / Second-Price Auction | — | 一价/二价拍卖 | 二价更常用,机制设计最优 |

---

**版本:** v1.0
**最后更新:** 2026-06-21
