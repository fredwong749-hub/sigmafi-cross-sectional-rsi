# SigmaFi Cross-Sectional RSI 系统设计 v2（终局方案完整 Spec）

- 日期：2026-12-24
- 状态：**终局选型定版**。取代 `architecture-v1.md` 作为建设与第一季运行的依据；v1 保留为历史版本与差异对照（见 §14）。
- 依据：`architecture-v1.md`、`design-rubric.md` v1.0（冻结，SHA-256 `dc3db6ee916aa1a5bd70519cbade4424d7d3e56f6e5263fe468654ad55778c02`，源:`design-scores-gen2.md`）、`design-scores-gen0/1/2.md`、`design-variants-gen2-e.md`（G2-A/B/C）、`design-variants-gen2-f.md`（G2-D/E/F）、`data-universe-plan.md`、`llm-division-plan.md`、`survey-synthesis.md`。Gen0/Gen1 变体细节经三代评分文件引用，未逐字复述处以评分文件所引口径为准。
- 数字标注：`[源:文件名]` = 材料已有数字；`[计算]` = 由材料数字直接算术；`[估计]` = 工程估计或季前须预登记冻结的设计参数，非实测、非厂商报价；`[设计决定]` = 本 spec 在材料未定处做的选择，季前冻结后不得季内更改。价格均为 2026-12-24 调研量级，签约/执行前复核。

---

## 0. 终局组合（一页定版）

三代纸面设计已收敛、评分已饱和：最高分 Gen0→Gen1→Gen2 为 84.2→84.2→84.2，合并 Pareto 前沿只有 3 个不同向量（顶部向量 84.2、G1-D 83.2、V4 82.9），TOP 与 G1-D 差 1.0 分 < 2 分并列阈值，权重 ±30% 扰动下 G1-D 两次名义居首 [源:design-scores-gen2.md]。**继续生成纸面变体无预期收益；未决的是三个经验问题**——(i) islands/archive/bandit 组织是否跑赢极简臂；(ii) 文本字段/事件守卫的表达力增量是否存在；(iii) 残差边际定价是否有增量预测力 [源:design-scores-gen2.md §5]。v2 的全部结构就是：**一季只回答主问题 (i)，问题 (iii) 以影子搭载，问题 (ii) 排队条件触发，文本前向积累并行但不污染主问题归因。**

### 0.1 第一季运行形态（立即执行）

| 角色 | 方案 | 内容 |
|---|---|---|
| **主臂** | **G2-A**（3 islands 减法版） | G1-F 砍到 3 islands / 27 格 archive，去填格 bandit 保留；同分三者中人周带内最低、单岛预算最厚 [源:design-scores-gen2.md §6.1] |
| **对照臂** | **G1-D**（极简 + 休眠池） | 单路径爬山 + K=12 stepping-stone 休眠池，只在重启取种 [源:design-scores-gen1.md] |
| **运行协议** | **G2-D 双臂协议** | 同一季度总封顶 1,000 事件、固定切分主臂 560 / 对照臂 372 候选、合并 N 披露、信息隔离、参照书冻结、预登记三区判据 [源:design-variants-gen2-f.md §G2-D] |
| **影子账本** | **G2-C 残差影子**挂两臂 | 每候选对冻结参照书+风格残差化、残差 LCB 只记账不进适应度/入格/奖励/晋升/反馈；季末五门预登记判别 [源:design-variants-gen2-e.md §G2-C] |
| **免费影子** | 固定配额反事实记账 | 主臂 bandit 实际分配 vs 固定轮转反事实分配的分歧度逐轮记录，零候选预算，只记分歧不作判据 [源:design-scores-gen2.md §6.1；design-variants-gen2-f.md §G2-F.15 第 3 级纪律] |
| **并行非搜索事项** | 文本前向积累 + 法务定性 + 双时钟审计 + 覆盖图谱 + 字段库存盘点 | 时间不可回补、与选型无关，立即启动；**本季字段注册表两臂同权且不含文本字段包**——把文本塞进任一臂都会使对照变成双变量 [源:design-scores-gen2.md §6.1] |

选 G2-A 而非 G1-F 作主臂的理由写死：双臂切分下主臂 560 候选摊到 3 岛 ≈187 次/岛/季 [计算:560/3]，高于 G1-F 单跑的约 157 次/岛 [源:design-variants-gen2-e.md §G2-A]；若以 G1-F（6 岛）作主臂则每岛仅约 93 次/季 [计算:560/6]，测到的主要是摊薄而非组织 [源:design-scores-gen2.md §6.1；design-variants-gen2-f.md §G2-D.12.2]。终局选型要的是胜出形态，不是 6 岛原形态的辩护。

### 0.2 探针排队（第二季起，条件触发，不预先全开）

| 探针 | 触发条件 | 形态 |
|---|---|---|
| **G2-E 文本直入** | 第一季判读后（无论胜出臂是谁）+ 法务/双时钟审计/库存盘点三查通过 | ≤8 个冻结文本字段直入胜出臂注册表，无 island、无 schema 搜索；消融记账 ≤30 次/季，判据沿 G2-E.15 [源:design-scores-gen2.md §6.2] |
| **G2-B 守卫** | G1-C 探针（或胜出臂内等价守卫草案配比试运行）给出非负信号后 | `guard` 只开放胜出臂的事件型 island（G2-A 形态下即事件/文本一岛，比原案两岛更窄），岛内匹配比较沿 G2-B.4 [源:design-scores-gen2.md §6.2] |
| **G2-F 删 bandit** | 主臂胜出且归因指纹成立时 | 第二季单变量测 G2-A 固定配额版（3 岛固定轮转），不可区分默认固定；对照臂胜出/默认极简则 bandit 问题随 islands 一并关闭 [源:design-scores-gen2.md §6.2] |
| **残差定价启用** | 影子五门全过 | 残差项小权重（≤0.3 [估计]）只进晋升合成的新变体，入格与 bandit 不变 [源:design-variants-gen2-e.md §G2-C.4] |

明确不做（探针触发前一律不进入）：新的组织层交叉（islands×残差进适应度、sleeve 化文本、schema 变异搜索、代码中心 V2 重启）[源:design-scores-gen2.md §7]。三轮证据一致：机制叠加先于证据的代价已被 Gen1 的 G1-B/G1-E 与 Gen2 交叉负增量三度证明 [源:design-scores-gen1.md §6.3；design-scores-gen2.md §5]。

### 0.3 建设顺序与人周

G1-D 地基先行（8.5–13.5 人周跑通数据层/评估器/账本/安慰剂校准 [源:design-scores-gen1.md]），主臂与隔离/判据仪表在同一地基上补建；从零总人周约 G2-D 的 20.5–29 减 G2-A 节省 0.5–1、加影子 3.5–4（可后置）[源:design-scores-gen2.md §6.1]，即约 23–32.5 人周 [计算]，影子后置时约 19.5–28.5 人周 [计算]。影子引擎若排期紧张可后建——参照书快照与候选信号全量归档季初做好、判别标准已预登记，季后补算不污染本季选择；但补算前不得按 validation 标签改判据 [源:design-scores-gen2.md §6.1]。Phase 0 安慰剂校准（1,000 随机表达式入围率 <1% [源:architecture-v1.md]）先于 LLM 环，两臂共享。

注：人周口径是三轮评分最大的噪声源（同一设计 G1-A 估 25–35、G1-F 估 18.5–25 [源:design-scores-gen1.md §7]），排期前须同口径复核（见 §16）。

---

## 1. 定位与 KPI

### 1.1 定位

- **目标形态**：周频调仓、5 交易日持有、横截面多空（或多头倾斜先行）的可解释因子策略；决策时钟信号截止周五 16:00 ET、执行下一交易日、持有 5 交易日 [源:design-variants-gen2-e.md §0；data-universe-plan.md §1.3]。
- **LLM 是受约束的研究提案者，不是交易者**；确定性评估器是唯一裁判；组合权重由确定性规则/优化器定，LLM 不碰权重数值 [源:architecture-v1.md；llm-division-plan.md §2]。
- **系统是 research-signal layer，不是执行场所**：fundamental research 系统同理（research only 不下单、无交易 API [源:architecture-v1.md]）。实盘执行（券商、借券渠道）是 paper 通过后的独立决策，见 §13/§16。
- **证据基线（不许忘）**：生成效率证据中强，净 alpha 公开证据薄弱；没有任何已发表系统同时满足四关；独立审计中 RD-Agent(Q) cutoff 后 12 个结果 0 个过门槛，QuantaAlpha 头条 IR 由 3.33 修订至 0.65 [源:survey-synthesis.md；design-rubric.md §0]。龙头公开口径一致：AI 是研究操作系统，瓶颈在评估；Man Numeric AlphaGPT 数十信号经投资委员会批准实盘、无 PnL 披露、自承不能无人监督 [源:survey-synthesis.md]。

### 1.2 KPI

**主 KPI = 通过四关的因子数**，不是回测 Sharpe [源:architecture-v1.md]：

1. **PIT 关**：双时钟审计通过的字段、as-of join、时间旅行测试；
2. **扣成本/借券关**：适应度只用净值（半价差+平方根冲击+逐股借券）；
3. **多重检验关**：append-only 账本全计数、DSR/PBO/BH-FDR 门槛；
4. **cutoff 后样本关**：validation + paper ≥3 个月 + holdout（提案/打分模型最晚 cutoff + 6 个月缓冲之后，现阵容约 2027 年 4 月之后 [源:llm-division-plan.md §8.2]）。

第一季的 KPI 不是因子数本身，而是**判读质量**：双臂对照三区判据是否按预登记执行、影子五门是否可判读、安慰剂校准是否通过、账本/隔离是否零泄漏。因子产出（H/h/S/s，定义见 §11.3）是判读输入，不是季内优化目标——季内任何「为了多产因子」改判据/改切分/改门槛的动作都使本季证据作废。

### 1.3 非目标（第一季明确不做）

- 不下单、不接执行通道、不定 AUM 规模（数据层按 $10M/$50M/$200M 三档预计算容量曲线 [源:data-universe-plan.md §1.4]，AUM 待 FongFong 确认）；
- 不做文本 schema 搜索、不建文本 island/sleeve、文本字段不进注册表；
- 不开守卫原语、不删 bandit、不把残差进适应度（均为条件探针，§12）；
- 不扩 universe（双臂季不得与 universe 切换季重合 [源:design-variants-gen2-f.md §G2-D.7]）；
- 不采购机构级数据（预期 PIT $25K+/年量级 [源:data-universe-plan.md] 等边际贡献验证后触发）；
- 不生成 Gen3 纸面变体 [源:design-scores-gen2.md §7]。

---

## 2. 系统总览

```
共享地基（只建一份，两臂共用）
  数据层/PIT 面板/实体解析 ── 字段注册表（两臂同权，季内冻结，无文本字段包）
  强评估器（级联档位开关） ── DSL 编译器 ── 种子因子库 ── 安慰剂校准
  试验账本（arm 标签，append-only） ── 预算控制器（总封顶 1,000）
  双臂隔离层 ── 对照判据仪表（确定性程序） ── 残差影子账本（季内不可读）
        │
        ├─ 主臂 G2-A：bandit 分配 20/轮 → 3 islands
        │    便宜档草案 60–100/轮 → 预筛（不计试验）→ 旗舰精修假设 JSON+AST
        │    → 异源审查（不计试验）→ 级联评估（计试验）→ 27 格 archive 更新
        │    → bandit 后验更新（去填格奖励）→ validation 里程碑门（计数）
        │
        ├─ 对照臂 G1-D：incumbent → 12 变异/代 → 异源审查（不计试验）
        │    → 强评估器全评估（计试验）→ 晋升判定 → K=12 休眠池维护
        │    → validation 门（计数）→ 重启时池取种（事件入账）
        │
        ├─ 影子支路（单向无回边）：每候选信号（判定锁定后）
        │    → 残差化（冻结参照书+风格）→ 影子账本 → 季末五门判别
        │
        └─ 并行支路（不进搜索）：文本前向积累/法务/双时钟审计/覆盖图谱/库存盘点
             预期 consensus 周频快照、FINRA vintage、ZipLime revision pin（时间敏感三件套）

  季度末：判据仪表出判读表 → 人按预登记判据做选型决定
          两臂晋升因子合并入书（相关性门复核，不回写对照结论）
```

组件清单（共享/主臂/对照臂/影子）沿 G2-D.1 + G2-A.1 + G2-C.1 [源:design-variants-gen2-f.md；design-variants-gen2-e.md]，新增组件只有双臂隔离层、对照判据仪表、残差影子三件（残差化引擎/冻结参照书快照/影子账本）。明确不含：跨臂迁移/重组、跨臂 bandit（配额固定切分，不按表现调剂）、季中合并两臂书、因子书管理器、组合双求解、书缺口诊断反馈 [源:design-variants-gen2-f.md §G2-D.1；design-variants-gen2-e.md §G2-C]。

版本化状态：每候选的完整配置 = 因子 AST + 假设 JSON + 组合/评估规则 + evaluator 版本 + 文法版本 + 数据快照 ID + 账本位置 + 模型/prompt/schema 版本 [源:architecture-v1.md；llm-division-plan.md §8.1]，git 管理，可完整重放。

---

## 3. 数据层

要点引 `data-universe-plan.md`，本节只写与第一季建设直接相关的定版结论；字段级来源/licence/PIT 时钟以该文件 §2/§5 为准。**已知缺项明示**：逐字段覆盖率表三轮评分均缺失，补齐前数据可得性无资格评 4.5 以上 [源:design-scores-gen2.md §8]——这是 data team 到位后的第一批交付物之一（§16）。

### 3.1 Universe 口径分层（防 survivorship 的分母纪律）

「5,000–6,000 只」对应上市公司/普通股证券，不是 13K 证券登记行数；所有覆盖率报告必须注明分母层 [源:data-universe-plan.md §1.1]：

| 层 | 定义 | 量级 |
|---|---|---|
| L0 证券登记全集 | Nasdaq Symbol Directory 全部非测试证券 | 约 13,155–13,299 行 [源:data-universe-plan.md] |
| L1 上市公司全集 | 有普通股/存托股的公司（含 REIT/SPAC/合伙，不含 ETF/CEF/优先股/warrant/unit） | 约 5,450 家 [源:data-universe-plan.md] |
| L2 研究截面 | L1 中通过 PIT 资格规则的证券级截面（含已退市历史成员、双重股权按证券计） | 当前时点估计 5,500–6,000 只 [估计，源:data-universe-plan.md] |
| L3 可交易子集 | L2 中通过流动性/价格/借券门槛者 | 估计 1,500–3,000 只，随 AUM [估计，源:data-universe-plan.md] |
| L4 核心文本池 | 现有 fundamental research 系统 breadth | 234 只 [源:architecture-v1.md] |

证券类型决策（研究截面/可交易）沿 data-universe-plan §1.2：国内普通股与上市 ADR 纳入（ADR 打 `foreign_private_issuer` 标记、覆盖率分开报）；OTC、ETF/ETN（单独基准层）、CEF、优先股/warrant/unit、de-SPAC 前 SPAC 不纳入截面；de-SPAC 后打 `ex_spac` 标记+季节性门槛；REIT/BDC/MLP 纳入但结构内标准化；双重股权证券级两行、默认只交易流动性较好一类；微盘/仙股进 L2 不进 L3。

PIT 成分规则：每证券 `listed_from/listed_to`（含退市原因）；L2 资格每周 PIT 计算（交易所上市普通股/ADS、上市满 20 个交易日 [估计参数]、过去 60 日至少 40 日有成交、未处于破产/退市通知生效状态）；退市证券退市周仍留截面并计退市收益，历史特征行禁止删除；**指数成分不作 universe 定义**，只作特征/审计对照/拥挤参照 [源:data-universe-plan.md §1.3]。用今天的名单回测过去是头号禁止事项。

### 3.2 数据源定版（234 只零采购起步）

核心赌注五条 [源:data-universe-plan.md §0]：(1) SEC 层免费全覆盖（ZipLime 家族 Apache-2.0 + EDGAR 官方 bulk 自建增量，单维护者风险以 pin revision/自存快照/对账缓解）；(2) 价格必须买（无 survivorship-free 且 licence 可商用的免费全市场面板，Yahoo 退市实测 87.4% 无序列 [源:survey-synthesis.md]；扩围时 Sharadar SEP 商业版与 EODHD 商业版 $399–499/月起二选一）；(3) 尾部 alpha 来自强制申报不来自文本密度；(4) 预期修正与 borrow 先自建快照后采购；(5) universe 自建不买指数成分当股票池。

| 数据类 | 主源（第一季） | 缺口/采购触发 |
|---|---|---|
| 价格 PV | 已有 Databento/ThetaData/Tiger；原型 Tiingo Commercial $50/月 [源:data-universe-plan.md] | 扩 2,734 只前 Sharadar SEP 商业（询价）vs EODHD 商业 $399–499/月二选一；退市覆盖/复权完整性待审计 |
| 基本面 | ZipLime company-fundamentals（16,206 公司、97.9M facts、2009–2026、as-reported PIT [源:survey-synthesis.md]）+ EDGAR XBRL 对账 | XBRL 标准化质量抽查后定字段白名单；股本 PIT 单独验收；基本面可用窗锚定约 2010 年后 |
| 13F / Insider / 8-K | ZipLime 三集（13F 2013–2026 带修正 lineage；Form 4 全量 2006–2026；8-K 1.76M 篇 item 级、秒级 knowledge_date [源:survey-synthesis.md]）+ SEC 官方 bulk 退路 | CUSIP→security_id 映射自建；8-K 历史全文按 accession 自采（BeanCounter/EDGAR） |
| Short interest | FINRA 官方半月文件，自存 vintage（已启动，2026-11-30 期 22,555 symbol 实测 [源:data-universe-plan.md]） | 半月慢、静默修订、FINRA 条款限制——法务清单首项；可用日=发布日非结算日 |
| Borrow | 无免费日频源；过渡用 short interest 分位+日 short volume+fails 做拥挤代理，fee 分层保守假设（1%/5%/20% 年化三档 [估计]）+敏感性 [源:data-universe-plan.md §2.9] | ORTEX $49–149/月平台起/bulk 询价、S3 机构询价（合同写清 PIT 版）；多空定版+paper 前触发。**代理口径的净 Sharpe 禁止当实盘预期** |
| 分析师预期 | 自建周频 consensus 快照（立刻开始）+ DoltHub 日频快照（licence 待法务，只作研究/审计） | FactSet/I/B/E/S $25K–100K+/年 [源:data-universe-plan.md]，修正因子验证显著后触发 |
| 新闻/Transcripts | 已有语料（news 479K、earnings call 7.7K [源:data-universe-plan.md]）+ 已有 Benzinga（licence 范围待确认） | 公开集全 B 级（FNSPID CC BY-NC、defeatbeta licence 冲突）只作研究验证不进生产；生产 feed 询价触发条件见 data-universe-plan §2.6/2.7 |
| 期权 | 已有 ThetaData（档位/商用 licence 须核）只落衍生特征行 | ORATS API $199–899/月或 EOD 文件 $599 一次（商用条款须核）[源:data-universe-plan.md]；排在 PV/基本面/事件层之后 |
| 种子/安慰剂 | OpenSourceAP/CrossSection（212 predictors + 114 placebos，CC BY 4.0）+ tidy-finance factor-library（CC0）[源:survey-synthesis.md] | 现成可用，无采购 |
| 行业分类 | ZipLime industry-classification（SIC→NAICS 派生、带日期 spans） | GICS 无免费 PIT 版，报告注明差异 |

落库口径写死：三列价格 raw/split-adjusted/total-return-adjusted + 公司行动表（announcement/ex/record/pay 四日分开；ZipLime corporate-actions 无 ex-date，须价格源/Databento 补）；复权价只能算收益不能当历史价格层特征；市值=当时未复权价×当时股本；退市收益按对价处理、绩效型退市 haircut 做 −100%/−30%/0% 三档敏感性、禁止默认 0 [源:data-universe-plan.md §2.1]。日频足够算 ADV/波动/Amihud/Corwin-Schultz/Roll，分钟只抽样校准滑点 [源:survey-synthesis.md]。

### 3.3 双时钟与审计（Phase 0 第一件事）

每条记录四个时间：`event_time/valid_time`、`market_available_at`（publish+渠道延迟+embargo）、`ingested_at`（corpus_available_at）、`vintage_at`（供应商交付版本，永不覆盖）[源:data-universe-plan.md §4.1]。查询语义写死：决策时刻 t 可见集 = `{market_available_at <= t}`，同事件多版本取当时最新 revision，禁止 update in place。各类可用时刻规则（SEC=EDGAR acceptance 秒级、17:30 ET 后顺延；13F=filing date 非季末；Form 4=acceptance；short interest=FINRA 发布日；预期=快照时点；transcripts 日级=report_date+1 交易日；无时刻研报=次日开盘）沿 data-universe-plan §4.1，拿不到精确时刻就保守取整到下一交易时段并存精度位。

语料回填选择偏差是头号风险：766,297 docs / 5.6B tokens（News 62.5%、Research 21.7%、Expert call 7.5%、Email/OneNote 6.1%、Earnings call 1.0%、SEC 0.8%，平均 7,308 tokens/doc [源:architecture-v1.md]），2024–2026 文档 2026-08 才 ingest。无条件全量回填则 market 时钟回测合法；按今日名单/主题条件收录则历史 IC 虚高不可测。五项审计（覆盖曲线、死者检查、外部母体对照、收录溯源、双时钟敏感性）完成前历史文本 IC 一律标「探索性」；**Email/OneNote 恒按条件收录处理，只做前向积累，不进历史回测** [源:architecture-v1.md；data-universe-plan.md §4.1]。

存储分层：Bronze 原始整包 append-only + manifest（来源/fetched_at/sha256/行数）；Silver bitemporal 规范表 Parquet+DuckDB、as-of join 是唯一允许的时间连接；Gold 周频特征面板一行=(decision_ts, security_id)、evaluator 只读 gold 快照、特征定义版本化 [源:data-universe-plan.md §4.2]。规模量级：全市场 PV 日面板约 20.8M 行（5,500 只×252×15 年 [计算，源:data-universe-plan.md §4.3]）、Gold 周面板全市场约 4.29M 行——瓶颈从来不是存储，是 PIT 正确性。无人值守同步需要 service credential（fundamental 系统 Data API 目前只有浏览器 session、无 API keys [源:architecture-v1.md]），扩围前工程前置项。

质量审计固定动作：覆盖矩阵周报（流动性层×信号家族非缺失率，地基层 <100% 或强制申报层 <95% 报警并阻断 gold 发布）、死者检查、对账抽查（基本面抽 100 家、价格抽样日逐行）、时间旅行测试进 CI、修订监控、缺失归因 [源:data-universe-plan.md §4.5]。覆盖目标形态：PV+上市状态+公司行动 L2 全体 100%；基本面/8-K/insider/13F ≥95% 有「有值或显式无事件」状态（无事件≠缺失）；预期/文本/期权不设全覆盖目标、设「缺失可解释」目标 [源:data-universe-plan.md §1.5]。

### 3.4 实体解析与永久 ID

三层实体自建 surrogate 主键，外部 ID 只作带有效区间的属性：Issuer（CIK/LEI/历史名）、Security（FIGI/CUSIP/ISIN）、Listing（ticker+交易所+上市区间）；**禁止 ticker 做主键**，同一 ticker 复用=两行 listing；(ticker, date) 查询返回 0 或 >1 个 security 是审计报警 [源:data-universe-plan.md §3.1]。骨架 ZipLime security-master（23,553 filers、ticker 有效区间 1960–2026 [源:survey-synthesis.md]）+ OpenFIGI 免费映射 + EDGAR/Form 25 事件锚；历史映射层自建是既定路线。

语料对接级联 precision-first：别名表词典匹配 → 嵌入候选 → LLM 只裁决歧义（结构化输出选择+置信度+角色 subject/mentioned/competitor）→ 置信门（低于阈值记 unresolved 计数）；Company 字段约 50% 完整率先抽查准确率再作弱标签种子，禁止默认可信；解析器升级=新版本行旧行保留 [源:data-universe-plan.md §3.2]。金标：按 source×语言×公司规模分层抽 500–1,000 篇人工标注，验收 precision ≥0.95、recall ≥0.90（大盘英文名），中文别名/小盘单独报 [源:data-universe-plan.md §3.2]；厂商 tickerization F1 0.956 是 100 篇共识金标自测，只作量级参考 [源:design-rubric.md §3]。

### 3.5 Licence 纪律

licence 按用途判定（内部研究/生产交易信号/对外再分发/模型训练四种权利），每 silver 字段带 `licence_class`（green/amber/red）；**生产模式只允许 green + 已法务确认的 amber 字段，red 只存在于研究隔离命名空间、结论标注 licence 条件、禁止 lineage 串入生产特征**（含用 red 数据训练的打分模型给生产打分）[源:data-universe-plan.md §5]。Green：SEC EDGAR 原始、ZipLime、BeanCounter/PleIAs、OSAP/tidy-finance、OpenFIGI、官方另类源。Amber 待法务：FINRA（清单首项）、已有语料/Benzinga 授权范围、ThetaData/Databento 现有档位、CUSIP 映射内部使用、Nasdaq Directory 内部快照。Red（生产禁用）：defeatbeta、FNSPID 等非商用集、Yahoo/Stooq/HF 转存价格、个人版 licence 数据、WRDS 衍生 link 表与 CRSP/Compustat 转存集 [源:data-universe-plan.md §5；design-rubric.md H7]。

### 3.6 Fundamental research 系统整合（第一季定位）

系统实况：AI 辅助 equity research + 策略评估平台，research only；11 条冻结版本化 strategy lines（含 Deep view 与仅 market data 的 Deep view blind twin ablation）、约 169 datasets、breadth 234 只、Data API 可导出但无 service credential、strategy scores 公式未文档化 [源:architecture-v1.md]。

第一季整合方式 [设计决定，服从 §0.1 文本不进注册表]：

- 按 line 节奏拉 signals/scores/features 前向落表，key=(line, frozen version, decision timestamp, symbol) 保 PIT；**本季不进字段注册表、不做收益评估**（评估即看收益、即占试验预算并污染双臂归因）；
- Deep view vs blind twin 的差 = 基本面研究层增量，是第二季文本字段包的候选来源之一，届时按 5 交易日 forward return 重新评估 IC/成本，不沿用 line 原窗口判分 [源:architecture-v1.md]；
- 历史 score 若由当前 LLM 知识生成则回测污染：历史只当假设生成器，前向积累+paper 验证，污染边界按 version 冻结时点切 [源:architecture-v1.md]；
- 待补：score 公式文档化、service credential、面板 PIT 质量（复权/退市/当时股本）与借券数据有无的确认 [源:architecture-v1.md 待确认]。

### 3.7 时间敏感动作（不等 data team、不等选型）

预期 consensus 周频快照、FINRA vintage cron 化、ZipLime revision pin+对账抽查 [源:survey-synthesis.md；data-universe-plan.md §6 阶段 A]；附带文本前向积累、法务送审、双时钟审计、覆盖图谱、字段库存盘点。快照类数据「不开始就没有历史」，晚一周开始就少一周 revision 历史且无法回补 [源:data-universe-plan.md §2.10]。

---

## 4. 因子 DSL 与假设协议

### 4.1 假设优先协议

LLM 每代输出结构化 JSON——经济机制、DSL 表达式、预期符号、预期期限/衰减、失效条件、与已知因子预期相关性、引用的相关失败条目及本次如何不同；评估前锁定，事后改故事 = 新试验计数 [源:architecture-v1.md；llm-division-plan.md §7.1]。没引用相关失败条目或差异说明为空 → 异源审查直接 revise [源:llm-division-plan.md §7.1]。

### 4.2 DSL 受限文法（第一季冻结版）

- 字段白名单：每字段带单位/方向/PIT 滞后/覆盖率/licence_class 元数据；未来字段在文法层不存在；无 ticker 字面量 [源:architecture-v1.md；llm-division-plan.md §8.2]；
- 窗口离散集合 {5,21,63,126,252}；rank/zscore/中性化为原语；
- **AST 节点 ≤15、字段 ≤3、自由参数 ≤2、交互 ≤1** [源:architecture-v1.md]；
- 第一季**无 guard 原语、无 resid 原语、无任意 Python**（守卫是条件探针 §12.2；`resid(x,book)` 仅影子引擎内部 [源:design-variants-gen2-e.md §G2-C.1]；代码中心 V2 已淘汰、重启条件未触发 [源:design-scores-gen0.md]）；
- AlphaAgent 三重正则（AST 原创性+假设对齐+复杂度）作预筛/审查层 + 数值相关性门（与因子库 |ρ|>0.7 视为变体）[源:architecture-v1.md]；
- 家族/island 归属由字段集确定性判定、不由 LLM 自报（防改标签）；跨 island 重组产物按主字段集判定，平局按季前入 git 的字段优先级表 [源:design-variants-gen2-e.md §G2-A.3]；
- 稀疏字段缺失指示由评估器按注册表元数据自动附带、不占字段名额，禁止缺失填 0/均值填充；缺失用「缺失指示+距上次事件天数+覆盖计数」表达 [源:design-variants-gen2-f.md §G2-E.3；data-universe-plan.md §0]；
- 文法/注册表变更 = 预算事件：人批准、版本号+1、安慰剂重跑；季内字段集冻结，新增字段两臂同时获得并披露，否则字段差异冒充组织差异 [源:design-variants-gen2-f.md §G2-D.3]。

### 4.3 字段注册表（第一季构成）

两臂同权、同一版本、季内冻结。构成 = 结构化字段全集（PV/基本面/8-K 事件/insider/13F/short/预期快照已积累部分/期权衍生中已过准入者）+ 种子因子派生字段。**不含**：文本落表字段包（G2-E 探针对象）、fundamental research scores、Email/OneNote 任何历史字段、red licence 字段、未过双时钟审计的历史文本值。主臂每 island 的字段白名单子集 = 其两个原子家族白名单的并集（§6.1）；对照臂无家族标签要求、全注册表可用 [源:design-variants-gen2-f.md §G2-D.3]——此不对称是处理束的一部分，判读时明示（§11.3）。

字段准入（入注册表前一次性检查，只查质量不查收益）：PIT 时钟登记、licence_class、覆盖率登记、实体链接置信（文本类字段未来适用）[源:design-variants-gen2-f.md §G2-E.1]。未过准入不入册，实际入册清单季前冻结披露。

### 4.4 种子因子库

价值/动量/质量/投资/低波/修正/文本/流动性/做空各 3–6 个经典定义 [源:architecture-v1.md]，来源 OSAP 212 predictors + tidy-finance 179 特征 [源:survey-synthesis.md]，作爬山起点、拥挤参照、参照书填充（§6.4）与安慰剂量级回放；FF5+动量做暴露归因基准。种子回放量级与文献一致是 Phase 0 验收项 [源:architecture-v1.md]。

---

## 5. 评估器与阈值

评估器先建、后接 LLM [源:architecture-v1.md]。评估器/适应度/阈值/成本参数对一切 LLM 只读或不可达；改动须人批准、版本号+1、重跑安慰剂校准，修改前已评估候选按旧版本记账不重算 [源:llm-division-plan.md §2.2]。

### 5.1 指标（周频/5 日口径）

- Rank IC（5 日 forward return）、ICIR、t_NW（周频非重叠 + Newey-West L=4；日频采样评估虚高 t 约 √5 倍，禁用为主指标 [源:architecture-v1.md]）；
- 五分位单调性、衰减曲线 IC(h)、体制条件 IC、暴露归因（FF5+动量）、边际 IR 增量；
- 核心池/扩展池双报 IC（防头部冒充全市场）；研究截面/可交易子集双报（防尾部统计显著冒充可交易边际）；
- 毛/净双报，适应度只用净值。

组合构造（评估口径）[设计决定，Phase 0 冻结]：可交易子集内 rank 加权多空（顶/底分位），周频调仓、下一交易日 VWAP 执行、持有 5 交易日；多头倾斜口径作次报告。LLM 不碰权重数值。AUM 三档（$10M/$50M/$200M [源:data-universe-plan.md §1.4]）净 Sharpe 分档报告，容量曲线随 AUM 确认后收敛为单档。

### 5.2 成本模型（进适应度，不是事后报告）

半价差 + 平方根冲击 `Y·σ·√(Q/ADV)`（Y≈0.5）+ 逐股借券费 [源:architecture-v1.md]。量级锚：周换手 50% + 10bp/美元 = 5.2%/年拖累 [源:architecture-v1.md]——比 LLM 账单大几个数量级，换手纪律是算术不是偏好。借券费 >10% 年化默认禁空；borrow 真实数据接通前用 §3.2 代理分层+敏感性，报告明示假设口径。仓位上限与成本模型共用同一组数：`max_position = min(组合权重上限 × AUM, participation_cap × ADV60)`，participation_cap 暂定 10% [估计，源:data-universe-plan.md §1.4]。

流动性分层（参数 [估计]，首周真实面板 ADV/价差分布校准后冻结，校准前不许用分层结果汇报 IC）[源:data-universe-plan.md §1.4]：T1 ADV60 ≥$20M 全仓位上限；T2 $5M–20M 参与率缩放；T3 $1M–5M 小仓位/多头优先、空头须 borrow 达标；T4 $0.2M–1M 研究截面 only；T5 <$0.2M 登记层。附加价格/价差条件见 data-universe-plan §1.4 表。

### 5.3 接受阈值（工程建议起点，安慰剂校准后冻结）

| 关卡 | 入围 | 上线候选 |
|---|---|---|
| Mean IC (5d) | ≥0.018 | 符号一致 |
| ICIR（周） | ≥0.20 | ≥0.20 |
| t_NW | ≥3.5 | ≥4.0 或 DSR ≥0.99 |
| 净 Sharpe | ≥0.6 | ≥0.5 + paper ≥3 个月 |
| 周单边换手 | <50% | 与成本模型一致 |
| 成本占毛收益 | <50% | <50% |
| PBO（整批） | <0.35 | <0.2 |

[源:architecture-v1.md，工程建议起点] 多重检验门：DSR ≥0.95 入围 / ≥0.99 上线候选；PBO >0.5 整批拒绝；BH-FDR q=0.10 批量筛选；Bonferroni 双侧 z：N=600→3.93、N=1,000→4.06、N=2,000→4.21、N=10,000→4.57 [源:architecture-v1.md；llm-division-plan.md §6.1]。DSR/PBO 计算口径（样本窗、整批定义、书版本序列处理）须在安慰剂校准时预登记冻结——此口径未展开是 Gen1 对 G1-B 的扣分项，本 spec 将其列为 Phase 0 交付物（§16），未冻结前不得启动 LLM 环。

### 5.4 级联评估与反馈限流

主臂级联：合法性 → 相关性门 → train IC → 全成本/借券/体制 → validation 里程碑门（只回通过/未通过）；每轮恰好 20 个候选进入评估 = 20 次试验记账 [源:llm-division-plan.md §3]。对照臂无级联、全评估（12 候选/代）——无级联选择偏差是其防御特征 [源:design-scores-gen0.md V6]，级联 vs 全评估差异属处理束，判读明示。

预筛与异源审查不看收益、不计试验，但淘汰率监控入账（防审查变隐性选择压力）；**一旦预筛偷看 train IC，被筛掉草案也必须计数，级联优势消失，严禁** [源:llm-division-plan.md §3]。反馈分档、限流：每轮/代至多 20 个候选获反馈，只回结构化分档（ic_bin/icir_bin/turnover_bin/cost_share_bin/失败码），永不回原始收益、逐股明细、精确指标；validation 只回通过/未通过（Thresholdout 式）[源:llm-division-plan.md §7.2]。

### 5.5 隔离三层与审计评估器

1. **数据 PIT**：bitemporal + as-of join，时间旅行测试进 CI；
2. **样本**：train（聚合分档反馈）/ validation（里程碑门，只回通过/未通过）/ holdout（封存、人触发、查看计数，起点最晚 cutoff+6 个月，现阵容约 2027 年 4 月之后）；
3. **模型记忆**：匿名孪生对照常开、DSL 无 ticker 字面量、提案上下文不给公司名清单、反馈限流 [源:architecture-v1.md；llm-division-plan.md §8.2]。

审计评估器（不同成本假设/不同样本/匿名孪生）永不进奖励、永不回反馈，只监控与主评估器差距斜率；差距扩大 = Goodhart 报警、人介入 [源:llm-division-plan.md §7.2；survey-synthesis.md]。

### 5.6 安慰剂校准（先于 LLM 环，Phase 0 验收门）

1,000 随机 DSL 表达式跑全流水线，入围率须 <1%；标签打乱 IC 以 0 为中心；未来字段作弊版 IC 应显著更高（否则正常版已泄漏）；种子因子回放量级与文献一致 [源:architecture-v1.md]。OSAP 114 placebos 作现成安慰剂集 [源:survey-synthesis.md]。残差影子的安慰剂标准化（随机表达式残差 LCB 分布落账）同批完成 [源:design-variants-gen2-e.md §G2-C.4]。安慰剂集单独标注、不占季度封顶，但进累计 N 披露 [源:design-variants-gen2-f.md §G2-D.7]。校准不过 → 不启动搜索，先修评估器/数据层。

### 5.7 失败码与失败记忆

硬失败码：`SIGN_FLIP / NONMONOTONE / COST_EATEN / BORROW_ILLUSION / EXPOSURE_PROXY / REGIME_LOTTERY / TAIL_DRIVEN / TOO_CORRELATED`（另 `COVERAGE_PROXY`、`DSL_ILLEGAL / REVIEW_REJECT / DUPLICATE_AST` 为预筛/审查层）[源:architecture-v1.md；llm-division-plan.md §7.1]。硬约束违反即淘汰记失败码。

失败记忆程序化：条目由程序从评估报告抽取（trial_id/谱系/变异/假设/失败码/分档指标/提案模型版本），LLM 自由反思不入库（ExpeL 消融 39→29 [源:survey-synthesis.md]）；GEPA 式诊断只作标注 unverified 的假设附件。检索按结构相似（家族/字段集/AST 子树/失败码）不按语义相似 [源:llm-division-plan.md §7.1]。两臂失败记忆分区隔离（§8.3）。

---

## 6. 搜索组织：archive / islands / bandit / 休眠池 / 影子

### 6.1 主臂 G2-A：3 islands

合并映射季前预冻结、季内不许按结果重配对（换配对=新变体新配置版本）[源:design-variants-gen2-e.md §G2-A]：

| Island | 合并的原子家族 | 配对理由 |
|---|---|---|
| 价值/质量 | 价值/质量 + 低波/防御复合 | 慢变特征型信号，换手档分布相近 |
| 动量/修正 | 动量/修正 + 微结构/做空 | 市场动态/定位型，对交易摩擦最敏感 |
| 事件/文本 | 文本事件 + SEC 强制申报事件（8-K/insider/13F） | 离散到达型，尾部覆盖互补（SEC 尾部有覆盖、文本尾部稀疏） |

配对本身是设计估计 [估计]。**不删任何信号家族的字段**：原子家族以子家族标签作元数据保留，仅供诊断分解，不作 archive 维度、不作 bandit 臂、不参与入格比较；**不设子家族保底**（保底即取消减法实验），子家族被挤出只能监控记录、不能季内干预 [源:design-variants-gen2-e.md §G2-A.1]。岛内两子家族字段可自由组合（仍受交互 ≤1、字段 ≤3）；跨 island 组合只能经迁移/重组算子。跨岛配对数 C(3,2)=3 对（6 岛为 15 对 [计算]），迁移多样性收窄是明示代价。

### 6.2 Archive（MAP-Elites，27 格）

家族（3）× 周单边换手档（3：<20%、20–50%、>50%）× 与现有书相关性档（3：|ρ|<0.3、0.3–0.7、0.7–0.85；|ρ|>0.85 不入格）= **27 格** [计算，源:design-variants-gen2-e.md §G2-A.5]。每格 elite + ≤2 Pareto 候选（净 IR/换手/相关性/复杂度四维），活跃上限 81 [计算:27×3]。父代采样质量正比、子代数反比；弱 island 周期重置（父代池回退种子因子+该家族最优格 elite）；填格率/空格子分布/子家族 elite 占比只记录汇报，不进奖励、不触发季内配置变更。换手 >50% 格 elite 只作父代、禁止直接晋升。相关性档参照的「现有书」季初冻结快照、两臂共用（§7.2），archive 坐标按 universe 阶段实测重算、阶段切换重评估计数入硬顶（主臂上限 ≤81 次，约 4.1 轮候选额度 [计算]）。

### 6.3 Bandit 调度（去填格奖励，保留）

Thompson sampling、轮级聚合更新、3 臂。每轮 20 配额，下限 1/岛、上限 8/岛（不因岛数减半放宽——放宽是第二个变量）；探索下限税 3/20=15% [计算]（6 岛为 30%），每轮可自由集中配额 17 个 [计算]。

奖励公式（G1-F 定版，逐字沿用）[源:design-variants-gen2-e.md §0]：

```
奖励 = (2.0 × 全局晋升数 + 1.0 × Σ 入格质量 q_i) / 该 island 配额
q_i = clip((LCB_i − max(LCB_格incumbent, 0)) / s, 0, 1)，s ≈ 0.10 IR 单位 [估计，安慰剂校准后冻结]
填格只记录不奖励；晋升候选不重复计 q；空格子 incumbent 视为 LCB_floor = 0
```

bandit 只定配额、不定接受。格子减半使 q 更常面对真实 incumbent 而非地板，q 分布系统性下移是减法作用机制本身；s 不因格子减半重校（重校=第二变量），q 分布位移作诊断量记录 [源:design-variants-gen2-e.md §G2-A.4]。固定配额反事实分配逐轮影子记账（§0.1），只记分歧度。

### 6.4 对照臂 G1-D：单路径 + 休眠池

单路径爬山、唯一 incumbent、12 变异/代、无级联全评估、挑战者臂关闭。K=12 休眠池 [估计]：入池须 LCB>0 且结构不同（|ρ|≤0.5 / Jaccard≤0.5 [估计]）且居前；池对提案侧不可见（防为入池构造「不同但无用」）；只在重启（连续 30 代无接受或与种子库相关 >0.85）时取种，重启不重置计数、全局晋升门不降格；池维护/取种只用已计数评估指标、事件入账披露 [源:design-scores-gen1.md G1-D；design-variants-gen2-f.md §G2-D]。池规则由确定性程序执行，Chloe 不做入池判断。

### 6.5 变异算子（两臂）

主臂：island 内一次一变量（字段替换/窗口/变换/加删因子/交互开关/中性化切换/新假设）、跨 island 迁移/重组、大跳、GEPA 式 trace 诊断（unverified 不入库）；迁移/重组产物与普通候选同等计数、同等过门。连续 30 代无接受或与种子库相关 >0.85 按 island 触发大跳/重启、计数不重置——重启粒度随 3 岛变粗，子家族无接受时长只监控不触发 [源:design-variants-gen2-e.md §G2-A.4]。对照臂：仅一次一变量，大跳只在重启（池种子或人工换种子）[源:design-variants-gen2-f.md §G2-D.6]。种子检索 Bayesian（质量先验×新颖度，AlphaPROBE 式）选父代+相关失败条目 [源:llm-division-plan.md §3]。

### 6.6 残差影子账本 G2-C（挂两臂）

定义性约束：残差指标对主环路全部影响为零——不进适应度/入格/bandit 奖励/晋升/提案反馈/失败记忆/诊断；任何残差数值进入上述通道即影子泄漏，该季判别分析作废并披露 [源:design-variants-gen2-e.md §G2-C]。

- **残差化引擎**：每周横截面把候选信号对冻结参照书复合信号+风格暴露（FF5+动量+规模/波动档，季前预冻结，改集=新版本+安慰剂重校）截面回归残差化，产出残差信号与残差 Rank IC 序列；可交易子集执行、研究截面/可交易子集双报，主预测变量取可交易子集口径残差 LCB [设计，源:design-variants-gen2-e.md §G2-C.9]；
- **冻结参照书快照**：季初一次性冻结 = 种子书（经典因子+FF5/动量基准填充至 15–20 个 [估计]）叠加季初已晋升因子（如有），复合规则确定性产出并版本化；**季内不更新**，下一季新快照新版本、跨季按书版本分层不拼接；
- **影子账本**：append-only，与主账本分开存储分开权限；记录 trial_id+书快照版本+evaluator 版本+universe 阶段+残差 Mean IC/ICIR/t_NW（周频非重叠+NW L=4）+残差 LCB（既有 LCB 算子，不引入新参数）+与参照书原始相关+风格暴露增量+时间戳。季内仅确定性程序写入，无任何角色（人/LLM/Chloe 汇报）可读候选级数值；季末判别窗口人触发开启、开启事件入主账本披露；提案上下文/失败记忆/诊断三处字段白名单排除影子字段，访问日志审计；
- **时序**：影子计算在该候选入格/晋升判定锁定之后执行并打时间戳；失败/超时标 `SHADOW_MISSING` 计入覆盖率，不阻塞主环路；单候选超时上限 Phase 0 定标 [估计]；
- **两臂适配** [设计决定]：影子覆盖两臂全部已评估候选；判别分析基线模型含 arm 指示变量（防臂间产出率差异冒充残差增量）；稳健性留一法按组执行（3 islands + 对照臂共 4 组，见 §11.4）。提案侧知晓影子存在但无数值反馈、无奖励关联——刷残差指标无收益通道，MMC gaming 激励被结构性切断 [源:design-variants-gen2-e.md §G2-C.3]。

---

## 7. 适应度与接受

### 7.1 适应度

**适应度 = LCB_net_IR（扣成本、扣多重检验的下置信界）− 拥挤/复杂度/换手/暴露/成本占比惩罚** [源:architecture-v1.md]。LCB 构造（净 IR 估计 − k×SE_NW，k 值与惩罚权重）Phase 0 安慰剂校准后冻结 [设计决定]，冻结前不得启动搜索。硬约束违反即淘汰记失败码（§5.7）。judge/异源审查分数不进适应度；bandit 奖励只定配额；残差指标不进适应度（影子）。

### 7.2 两级接受与参照书冻结

- **主臂入格**：适应度 > 格 incumbent + ε 且无硬失败码；换手 >50% 格 elite 只作父代禁止直接晋升；
- **全局晋升**（两臂同门）：§5.3 阈值全表 + |ρ|≤0.7（对参照书及臂内已晋升候选互查）+ validation 门通过；
- **对照臂**：晋升 = 适应度超 incumbent + ε 且过全局门；validation 失败回滚入账；
- **参照书冻结**：archive 相关性档与晋升相关性门所参照的「现有书」季初冻结同一快照、两臂共用，季内任一臂晋升不更新参照书（防先晋升臂抬高另一臂门槛的臂间干扰）[源:design-variants-gen2-f.md §G2-D.4]。注意此「参照书」与影子参照书（§6.6）同源快照、不同用途，版本号分别登记；
- **跨臂重复候选**：账本以 AST 规范化哈希查重复；重复评估照常计数，晋升/入围只记首次提出臂，重复臂记重复事件并在判读表披露 [源:design-variants-gen2-f.md §G2-D.4]；
- **上线候选**（季后、与组织判读分离）：DSR ≥0.99 或 t_NW ≥4.0、净 Sharpe ≥0.5、paper ≥3 个月、holdout 终审（cutoff+6 个月后样本）、真实 borrow 口径复核——全部满足才谈小资金实盘 [源:architecture-v1.md]。第一季产出因子照常过门可用，但选型结论只按预登记判据下 [源:design-variants-gen2-f.md §G2-D]。

---

## 8. 试验预算与账本

### 8.1 季度总封顶与固定切分（写死）

季度账本试验事件总数 **≤1,000**，两臂合计、不可借支下季、不可结转超顶、追加美元不追加试验 [源:design-variants-gen2-f.md §G2-D.7]。固定切分季前冻结、季内不按表现调剂（动态调剂使「谁得到更多试验」与「谁表现好」互为因果，对照失效）：

| 子额度 | 主臂 G2-A | 对照臂 G1-D | 合计 |
|---|---:|---:|---:|
| 候选评估 | 560（28 轮 × 20 [计算]） | 372（31 代 × 12 [计算]） | 932 [计算] |
| validation 查看 | ≤28（每轮至多 1 次） | ≤27 | ≤55 [计算] |
| holdout 查看 | 合并 ≤5（人触发） | — | ≤5 |
| 重评估/安慰剂重跑预留 | 合并 8 | — | 8 |
| **总计** | | | **≤1,000 [计算]** |

切分理由预登记：主臂候选占 60% [计算:560/932]，因 islands 摊薄是其结构成本（560/3 岛 ≈187 次/岛 [计算]，已低于 G2-A 单跑约 313 次/岛 [源:design-variants-gen2-e.md §G2-A]）；对照臂 31 代保证 30 代无晋升重启触发在本季可达、休眠池有机会被检验。validation 子额度未用满**不转候选评估**（转剂时点若由人临场决定即自适应切分；未用额度过期是干净对照的明示价格），判读表披露实际总 N（预计约 940–970 [估计，源:design-variants-gen2-f.md §G2-D.7]）。预算耗尽即两臂同停。双臂季不得与 universe 切换季重合（切换重评估主臂至多 81 次 [计算] 远超 8 次预留）。

### 8.2 合并 N 披露（写死）

任何对外/对上汇报的多重检验口径一律用**合并 N**（两臂候选+validation/holdout 查看+重评估+安慰剂重跑新计数），禁止以单臂 N 宣称门槛价格（单臂 z 更低，属选择性披露）；判读表同时给出合并 N、两臂各自 N、含/不含 Phase 0 安慰剂集的累计 N 三行 [源:design-variants-gen2-f.md §G2-D.7]。门槛价格：N=1,000→z=4.06；若延长一季累计 N 上限 2,000→z=4.21 [计算，源:llm-division-plan.md §6.1]，价格上升在判读表明示。**试验次数是真预算**：每多评估一个候选，多重检验门槛抬高一分；美元便宜不构成多跑的理由，追加试验须伴随新数据或人书面批准并同步抬高门槛 [源:llm-division-plan.md §6.3]。

### 8.3 账本与计数口径

Append-only 账本计数一切看过收益的评估：被拒候选、窗口/符号变体、子样本与 validation/holdout 查看、prompt/模型/schema/文法切换、重评估、安慰剂重跑新计数、跨臂重复评估；每条带 arm 标签、配置版本全套（§2）、谱系与失败码。结构预筛、异源审查、岛屿资格门拒绝（未来守卫探针）、休眠池维护/取种、bandit 后验更新、影子计算——不看收益、不计试验，但淘汰率/事件总数/覆盖率监控入账披露 [源:design-variants-gen2