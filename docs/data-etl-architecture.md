# 数据 ETL 架构：Verification 与清洗

日期：2026-12-24。FongFong 第三个核心任务：数据下载后做 verification 与清洗，原始数据很脏；为 RSI 系统写 data ETL 架构。
上游依据：design-v2.md（双时钟 §3.3、字段注册表 §4.3、licence §3.4）、data-universe-plan.md、warehouse/README.md。
首版实现：`repo/src/data/etl/`（contracts / validate / clean / pipelines / registry / cli），测试 `repo/tests/test_etl.py`。

## 0. 原则

1. **Raw 不可变**：下载原样落盘，永不修改、永不覆盖。清洗错了重跑管线，不改 raw。
2. **双时钟**：每行带 `event_time`（事实所指时刻）、`market_available_at`（市场最早可知）、`corpus_available_at`（我们 ingest 时刻）。回测可见集 = `{market_available_at <= decision_time}`，同事件多版本取当时最新 revision。corpus 时钟只用于审计回填选择偏差，永不放宽可见性。
3. **缺失显式化，禁填充**：不填 0、不填均值、不前向填充冒充观测。哨兵值转 NaN + flag 列；缺失本身是信号（缺失指示 + 距上次事件天数 + 覆盖计数，由评估器按注册表元数据自动附带）。
4. **失败隔离，不静默丢弃**：行级脏数据进 quarantine 区带原因码；表级失败（schema 不符、PIT 泄漏）阻断 staging → curated 晋升。
5. **契约先行**：每张 curated 表有冻结的 TableContract（schema/主键/时钟/licence）；改契约 = 版本 +1，旧版历史可复现。
6. **licence 随行**：每行带 `licence_class`（green/amber/red）；red 只进研究隔离命名空间，lineage 不得串入生产特征。

## 1. 分层

```
raw/          原样快照，路径含来源+revision/日期，manifest 记 sha256
  │  下载管线（HF/GitHub/vendor/官方），pin revision，旧快照保留
staging/      清洗中间层：类型/单位/实体解析/去重，契约校验前
  │  verification 门：schema / 主键 / PIT / 覆盖率 / 漂移
curated/      PIT 面板：统一双时钟 + lineage 列，parquet 分区
  │  字段准入（只查质量不查收益）→ 字段注册表
features/     DSL 字段落表：带 model/prompt/schema 版本键（文本打分）
quarantine/   隔离区：脏行 + 原因码 + 报告，人工/规则修复后重入 staging
reports/      每表每批次 ValidationReport JSON（覆盖率/隔离原因/门结果）
```

目录现状：`warehouse/raw|curated|features` 已建；本版新增 `warehouse/quarantine/`、`warehouse/reports/`。staging 目前在内存中完成（单机 pandas），数据量到 fundamentals 全量（97.9M facts）时 staging 落盘分区，接口不变。

## 2. 每层契约

### 2.1 Raw 契约
- 路径：`raw/<source>/<dataset>/<revision8|vintage-date>/...`
- manifest：文件清单 + sha256 + 下载日期 + 来源 URL + licence；完整性门 `repo/src/data/warehouse_ingest.py` 校验清单/行数/分区连续性/knowledge_date 非空率。
- 快照类（FINRA、预期）：append-only，同日重抓加后缀并存，永不覆盖——官方会静默修正历史，vintage 即证据。

### 2.2 Curated 契约（TableContract）
每表声明：列名/类型族（string/float/int/bool/datetime）/可空/单位、主键、时钟列名、licence_class、来源。
每行强制 lineage 列：

| 列 | 语义 |
|---|---|
| event_time | 事实所指时刻（valid time） |
| market_available_at | 市场最早可知时刻（回测可见性唯一依据） |
| corpus_available_at | 我们 ingest 时刻（审计时钟） |
| source_dataset / source_revision | 来源与 pin 的 revision/vintage |
| etl_version | 清洗管线版本 |
| licence_class | green/amber/red |

主键含 `corpus_available_at`（或 revision），使同一事实的多版本共存；`pit_asof()` 是回测唯一 sanctioned 读路径：按 market 时钟过滤 + 每 key 取当时最新版。

### 2.3 Features 契约
- 字段先入注册表（§6）才可被 DSL 引用；文本打分字段带 (model, prompt, schema) 版本键，模型升级不重打历史。
- 特征表主键：(security_id, decision_date, field_name, field_version)。

## 3. 双时钟规则（各类数据源）

沿 design-v2 §3.3，ETL 负责把规则编码进管线，拿不到精确时刻就保守取整到下一交易时段并存精度位：

| 数据 | event_time | market_available_at |
|---|---|---|
| SEC filing | period_end / 事件日 | EDGAR acceptance 秒级；17:30 ET 后顺延次日 |
| 13F | 季末持仓日 | filing date（非季末）；ZipLime 多为 EOD fallback，晚 ≤1 天，安全 |
| Form 4 | 交易日 | acceptance 时刻 |
| 8-K | 事件日 | acceptance 秒级 |
| FINRA short interest | settlement date | 结算后第 7 个工作日发布（Rule 4560），约 18:00 ET |
| 分析师预期快照 | 快照时点 | 快照时点（前向积累，无历史回填宣称） |
| 新闻 | 发布时间 | publish + 渠道延迟 + embargo |
| 研报/专家会 | 报告日 | 无时刻者次日开盘；语料 ingest 时刻只进 corpus 时钟 |
| 价格日频 | 交易日 | 当日收盘后；复权因子按 ex-date 之后才可知 |

PIT 门检查（`validate.check_pit`）：market 时钟不得早于 event_time（预定事件须把 event_time 设为公告时刻）；market 时钟不得晚于 ingest 时刻（未来行）；corpus 早于 market 超过 1 天记警告（私有渠道数据须显式标记，不是市场数据）。

## 4. 清洗规则目录

### 4.1 类型/单位/币种
- 计数类用 nullable Int64（分析师家数、股数），禁止 float 冒充整数后被当连续变量。
- 金额统一 USD 原值 + 单位列声明；XBRL facts 带 unit 与 scale，标准化 tag 白名单外不入 curated。
- 百分比统一声明口径（percent 8.83 vs ratio 0.0883），契约 unit 字段写死，管线不猜。
- 空字符串 flag（FINRA revisionFlag=''）转 bool 列，不留 ''/null 混杂。

### 4.2 重复与修正案
- 同 vintage 内真重复：按主键去重保留最新 revision，计数入报告。
- 跨 vintage 修正（FINRA revisionFlag=R、13F amendment、XBRL restatement）：全部保留为多版本行，pit_asof 按决策时刻取版；禁止 update in place。
- 修正案 lineage 字段（amends_accession 等）原样保留，清洗不压扁。

### 4.3 实体解析（ticker/CIK/CUSIP）
- 内部主键 security_id，ticker 只是带有效期的别名。ticker 规范化：大写、去空白、类别股分隔符统一为 '.'（BRK/B→BRK.B）；不符合 ticker 形态者置 NaN 并隔离或标记。
- 解析级联 precision-first：security-master 别名表（ticker 有效区间）→ CUSIP map → 嵌入候选 → LLM 只裁决歧义；低于置信门记 unresolved 计数，禁止默认可信。
- ticker 复用（退市后代码被新公司占用）靠有效区间切分，禁止用今日 ticker 表回填历史。
- 无 ticker 的 filer（基金/信托，security-master 中 4,530/23,668）保留行 + `has_ticker=False`，不丢弃——universe L0 登记口径需要它们。

### 4.4 复权口径（价格层，采购后启用）
- 未复权价 + split/dividend 调整因子分开存；复权价是派生列，注明复权基准日。
- 回测收益用 total-return 口径时，调整因子只能用 decision_time 前已 ex-date 的公司行动；用未来拆股因子回填历史价格 = PIT 泄漏，PIT 门专项检查。
- 退市收益单独字段，缺失显式标记，禁止用 0 或最后价填充（survivorship 偏差主源）。

### 4.5 异常值与停牌/退市
- 哨兵值目录 per dataset（FINRA days_to_cover=999.99 等）：转 NaN + censored flag。
- 物理不可能值隔离：负股数、负成交量、eps_low>eps_high、revenue consensus ≤0。
- 极端但可能值（days_to_cover>100、change_pct 极端）保留原值，winsorize 是因子层的事，ETL 不动分布。
- 停牌/退市：universe 保留死者，last_seen/is_active 标记；价格缺失与停牌区分（no_trade flag vs missing）。

### 4.6 缺失显式化
- 源不提供的字段（如 Yahoo rev_up/down_90d 100% null）不进 curated 契约，报告里登记"源不提供"，禁止留全空列假装有数据。
- 部分缺失保留 NaN + 覆盖率登记；字段覆盖率进注册表，稀疏字段自动附缺失指示。

## 5. Verification 门

每批次产出 ValidationReport（JSON 落 reports/），门不过不晋升：

1. **完整性门**（raw）：manifest vs 磁盘、parquet 可读、分区连续性、knowledge_date 非空率（warehouse_ingest.py）。
2. **Schema 门**：列齐全、类型族匹配、非空约束。
3. **主键门**：主键唯一（多版本靠 corpus 时钟区分）。
4. **PIT 门**：双时钟一致性（§3），未来行零容忍。
5. **覆盖率报告**：逐列 null 率、分组计数；逐字段覆盖率表是注册表准入与 design 评分的欠账交付物。
6. **对账抽查**：升级 revision 时抽 20 事实对 EDGAR 原始 filing 对账（ZipLime 首审 6/6 精确一致为基线）；数值不一致即阻断升级。
7. **分布漂移**：与上一 vintage 比中位数/IQR 漂移与 null 率变化，超阈值报警（供应商 restatement 或管线断裂信号）。
8. **时间旅行测试**：pit_asof 在历史决策时刻的可见集抽查——未来字段作弊版 IC 应显著更高，否则正常版已泄漏（与评估器安慰剂同批）。

## 6. 与评估器/DSL 字段注册表的接口

- `registry.FieldSpec`：字段名、来源表、家族、单位、方向、PIT 滞后、实测覆盖率、licence_class、稀疏标记、实体链接 precision。
- 准入只查质量不查收益：red licence 不进生产注册表；实体链接 precision <0.95 不入册；覆盖率必须实测。
- 注册表版本化：新增字段 = 版本 +1 + 安慰剂重跑 + 双臂同时获得（design-v2 §4.2），季内冻结。
- 评估器读 curated 只经 pit_asof；DSL 字段白名单 = 注册表当前版本，未来字段在文法层不存在。

## 7. 已观测脏数据清单（真实快照，2026-12-24）

| 数据集 | 脏问题 | 处理 |
|---|---|---|
| FINRA 2026-11-30 | days_to_cover 哨兵 999.99；>100 共 4,482 行 | 转 NaN + censored flag |
| FINRA | avg_daily_volume=0 共 2,901 行（无流动性），days_to_cover 无意义 | adv_zero flag + days_to_cover 置 NaN |
| FINRA | revisionFlag 'R' 2 行、stockSplitFlag 'S' 95 行、其余空字符串 | 转 bool 列；修正行保留多版本 |
| FINRA | OTC 9,461 与上市股混杂 | is_listed 标记，universe 分层过滤 |
| 预期快照 | rev_up/down_90d 100% null（源不提供） | 不入契约，报告登记 |
| 预期快照 | eps_low>eps_high 2 行；rev_avg≤0 6 行 | quarantine 带原因码（首跑隔离 8/2,008） |
| 预期快照 | 分析师家数 float 型、period_end null 4 行 | Int64 转换；null 保留显式 |
| security-master | primary_ticker 缺 4,530/23,668；exchange 缺 15,765 且只有当前快照无历史；sic 缺 6,740 | has_ticker flag 保留行；exchange 不作 PIT 字段用 |
| security-master | cusip_map cik 缺 35,000/75,797，含 TEST 证券（CLOSEOUT TEST） | 实体解析置信门；测试证券黑名单 |
| ZipLime 13F | knowledge_date 99.84% EOD fallback；features issuer_cik 缺 32.9% | PIT 安全（晚 ≤1 天）；cik 缺失行实体解析单独通道 |
| ZipLime fundamentals | period_end 归一到月末；accepted_at 分钟向上取整 | event_time 用归一值并注明；时钟保守方向可接受 |
| ZipLime insider | 当前 revision 缺 transactions 主数据 | 不依赖，等恢复或 SEC 官方自建；完整性门应能检出此类"宣称 vs 实际"缺口 |

## 8. 增量更新与回填

- 增量：新 vintage/revision 下载到新目录 → 清洗 → verification 门 → curated 追加新版本行（旧版保留）→ 覆盖率/漂移报告 → 注册表覆盖率刷新（不改字段集）。
- 回填：历史分区补下同流程；回填数据的 corpus 时钟 = 实际 ingest 时刻，market 时钟按 §3 规则——双时钟差即回填深度，审计选择偏差的依据。
- 快照类（预期/FINRA）不可回填：错过即永久缺失，cron 循环到期必跑。
- 升级 pin 流程：新 revision → 对账抽查 20 事实 → 更新 pins.yaml → 下载 → 完整性门 → curated 切换；旧 revision 目录保留至新版验证通过后一个周期。

## 9. 首版实现状态（2026-12-24）

`repo/src/data/etl/`：
- `contracts.py` TableContract/ColumnSpec/lineage 列定义
- `validate.py` schema/主键/PIT 门、pit_asof、覆盖率、漂移、quarantine 切分
- `clean.py` ticker 规范化、哨兵转 NaN、去重、lineage 注入
- `pipelines.py` FINRA / 预期快照 / security-master 三条清洗管线
- `registry.py` 字段注册表与准入检查
- `cli.py` 一键跑：curated/quarantine/reports 落 warehouse

首跑真实数据：FINRA 22,555 行全过门；预期 2,008 行隔离 8 行；security-master 23,668 行全过门。测试 32 项全绿（含原评估器测试）。

## 10. Astra 接手点

1. fundamentals/13F/8-K/insider 全量管线（staging 落盘分区、XBRL tag 白名单、股本 PIT 验收）。
2. 价格面板管线（采购后）：复权因子 PIT、退市收益、停牌标记。
3. 实体解析级联实现 + 金标集（500–1,000 篇分层标注，precision ≥0.95 验收）。
4. 语料双时钟审计五项 + 文本打分落表（版本键、证据 span）。
5. 逐字段覆盖率表自动生成 → 注册表准入流水线。
6. quarantine 修复工作流（原因码统计 → 规则补充 → 重入 staging）。
