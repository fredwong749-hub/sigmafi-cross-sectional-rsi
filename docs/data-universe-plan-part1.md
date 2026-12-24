# 全美股开源数据方案：Universe 与信号输入层

日期：2026-12-24。负责人：数据线。服务对象：周频调仓、5 交易日持有、cross-sectional RSI 系统（architecture-v1.md）。
依据：同目录 survey-synthesis.md、survey-hf-structured.md、survey-github.md、survey-pv-data.md、survey-text-alt.md、data-sources.md、open-data-hf-github.md、research-02-data.md；新增核查（universe 计数、Nasdaq Symbol Directory、SEC EDGAR、FINRA、OpenFIGI、期权价格）见文末来源。数字凡非本目录调研实测者，标 [来源] 或 [估计]；供应商价格为 2026 年公开页面/二手汇总量级，签约前必须复核。

---

## 0. 结论先行

**目标重述**：「每只美股都有可交易信号输入」不等于每只股票都可交易、也不等于每只都有同等密度的文本信号。可交付的定义是三层：

1. **全集可观测**：每一只在美上市的普通股/存托股（约 5,400–5,500 家公司，见 §1.1 的口径拆解）都有永久 ID、PIT 上市状态、日频价量、公司行动、SEC 申报时钟——缺失是显式状态，不是静默空白。
2. **信号可计算**：每只股票在每个调仓周都有一行特征向量；某类信号（如研报、expert call）在尾部天然稀疏时，用「缺失指示 + 距上次事件天数 + 覆盖计数」表达，禁止用全市场均值或未来信息填充伪造密度。
3. **子集可交易**：真正进组合的只是通过流动性/价格/借券门槛的 PIT 子集（量级估计 1,500–3,000 只，随 AUM 而定，[估计]，须用首周面板实测校准）。其余股票留在研究截面里提供横截面分布、中性化基准与事件样本，但仓位上限为零。

**核心赌注（先说清，后文逐条展开）**：

- **赌注 1（SEC 层免费全覆盖）**：基本面/13F/insider/8-K/证券主数据用 ZipLime 家族（Apache-2.0、EDGAR 原始来源、knowledge_date PIT）+ EDGAR 官方 bulk 自建增量，零采购覆盖全市场尾部。风险：单一维护者。缓解：pin revision、自存快照、recipe 可复现、与 EDGAR 抽查对账；ZipLime 停更时 EDGAR 自采是已验证的退路，不是灾难。
- **赌注 2（价格必须买）**：开源/免费价格没有 survivorship-free 且 licence 可商用的全市场面板（survey-pv-data.md 实测 Yahoo 退市样本 87.4% 无序列）。扩围时在 Sharadar SEP 商业版与 EODHD 商业版（$399–499/mo 起）二选一。这是全方案唯一不可避免的「面板级」采购；其余采购都是增量信号，价格层是地基。
- **赌注 3（尾部 alpha 来自强制申报，不来自文本密度）**：766K docs 语料偏头部（news 479K、research 166K、expert 57.5K、earnings call 7.7K、SEC 仅 6.2K [research-02-data.md]）。尾部股票的可交易信号主要来自人人必须申报的数据（8-K 事件、Form 4、13F/13D-G、基本面、short interest）与价量本身；文本在尾部是稀疏事件信号，不是连续分数。把头部文本模型硬套到尾部、或用 licence 有坑的公开集（defeatbeta transcripts、FNSPID 新闻）进生产，都是本方案明确拒绝的路径（研究验证可以，生产不行，见 §5）。
- **赌注 4（预期修正与 borrow 先自建快照、后采购）**：分析师预期 PIT 历史与日频 borrow cost 无免费源，机构价 $25K+/年量级起（data-sources.md）。先用 DoltHub 日频快照（licence 待法务）+ 自建周频 consensus 快照 + FINRA 半月 short interest 锚 + ORTEX 试用，等修正/借券因子在 evaluator 里证明边际贡献后再采购 FactSet/I/B/E/S 与 S3。快照类数据「不开始就没有历史」，是全方案最时间敏感的动作，与 data team 是否到位无关。
- **赌注 5（universe 自建，不买指数成分当股票池）**：股票池用流动性与上市状态自建 PIT 成分；指数历史成分（Norgate Platinum $630/年）只作特征与审计对照，不作 universe 定义——避免把指数商的纳入规则与 licence 变成策略的地基。

**阶段路线**：234 只（现有 breadth，零采购跑通环路）→ 2,734 只（234 + 2,500，采购价格面板 + Norgate + ORTEX 评估）→ 全市场研究截面约 5,500 家公司 / 可交易子集按流动性分层。接口按 universe 无关设计，扩围只换数据不换架构（architecture-v1.md 已定）。每阶段验收见 §6。

---

## 1. Universe 定义

### 1.1 先把「5,000–6,000 只」拆成可审计的口径

「美股多少只」有至少四个不同答案，混用是 survivorship bias 的入口。本方案固定使用下表口径，所有覆盖率报告必须注明分母是哪一层：

| 层 | 定义 | 量级 | 来源 |
|---|---|---|---|
| L0 证券登记全集 | Nasdaq Symbol Directory（nasdaqlisted + otherlisted）全部非测试证券：普通股、ETF、优先股、warrant、unit、CEF、债券等 | 约 13,155 行（2026-09-04 文件）[xfinlink 计数]；2026-11-21 两文件合计 5,607 + 7,692 = 13,299 行 [stockmarketwords 镜像计数] | Nasdaq Trader 每日文件 |
| L1 上市公司全集 | 在美交易所上市、有普通股或存托股的公司（国内外、含 REIT/SPAC/合伙企业；不含 ETF/CEF/优先股/warrant/unit），一家公司计一次 | 约 5,450 家（2026-10-29：Nasdaq 3,245、NYSE 1,937、NYSE American 243）[Bebop 对 Symbol Directory 的计数，名称启发式分类，误差数十家] | Symbol Directory 派生 |
| L1′ 交叉口径 | 国内经营公司 3,657 + 外国经营公司 1,515（2025 年末，CRSP 口径，不含 REIT/基金/ETF，含 SPAC）= 5,172 家；SEC reporting issuers 中交易所上市国内 3,714 + 国外 1,020、ADR 387、REIT 198（2025 年） | [Jay Ritter/CRSP、SEC Reporting Issuers 统计] | 学术/官方统计 |
| L2 研究截面 | L1 中通过 PIT 资格规则（§1.3）的证券级截面（双重股权按证券计），含已退市的历史成员 | 当前时点估计 5,500–6,000 只证券 [估计：5,450 家公司 + 双重股权第二类别 − 无普通股类别者]；历史任一时点同量级，累计曾上市证券数万只（Sharadar SEP 覆盖 21,000+ tickers 含退市 [survey-pv-data.md]） | 自建 security master |
| L3 可交易子集 | L2 中通过流动性/价格/借券门槛（§1.4）者 | 估计 1,500–3,000 只，随 AUM 与门槛而定 [估计，待实测] | 周频 PIT 计算 |
| L4 核心文本池 | 现有 fundamental research 系统 breadth | 234 只 [architecture-v1.md] | 已有系统 |

要点：任务给定的「5,000–6,000 只」对应 L1/L2（公司/普通股证券），不是 L0 的 13K 证券行数。所有「全覆盖」承诺以 L2 为分母；L0 只作登记与公司行动追踪，避免 ETF/优先股污染截面统计。

### 1.2 证券类型纳入决策

| 类型 | 研究截面 L2 | 可交易 L3 | 理由 |
|---|---|---|---|
| 国内普通股（NYSE/Nasdaq/NYSE American/Cboe 上市） | 纳入 | 按流动性 | 主体。 |
| 上市 ADR/ADS（交易所上市，20-F/40-F 申报） | 纳入，打 `foreign_private_issuer` 与存托比率标记 | 按流动性，额外查 borrow 与 home-market 时差 | SEC 统计 ADR 约 387 家 [SEC]；基本面为 20-F 年频 + 6-K 事件，XBRL 覆盖弱于 10-K，特征缺失模式不同，必须分开报告覆盖率，不能与国内股混算分母。 |
| OTC 股票（含 OTC ADR、粉单、退市后转 OTC） | 不纳入截面；登记层保留 | 不交易 | 披露、流动性、借券、价格质量全面不达标；SEC ticker 文件含约 1,812 家仅 OTC 报价 filer [Bebop 计数]，纳入会让截面被不可交易名字主导。唯一用途：交易所退市→OTC 转移的价格追踪，用于退市收益的敏感性估计（§2.1）。 |
| ETF/ETN | 不纳入个股截面；单独基准层 | 只作对冲/基准/体制特征 | 无基本面/insider/13F 个股语义，价格由申赎套利锚定；混入截面会污染价值/质量因子分布。SPY/QQQ/IWM 等作市场/规模体制变量与对冲工具。 |
| CEF（封闭式基金） | 不纳入 | 不交易 | 约 290 只 [Bebop]；折溢价是另一策略，不在本系统范围。 |
| 优先股、warrant、right、unit | 不纳入；登记层保留 | 不交易 | 收益结构是债/期权而非普通股截面信号；unit 在分离日前后须拆解登记，避免把 unit 价格当普通股价格。优先股存在本身可作资本结构特征（有无优先股、规模），从登记层派生，不单独成行。 |
| SPAC（de-SPAC 前） | 不纳入 | 不交易 | 现金壳，价格锚定信托赎回价（约 $10），无经营基本面；纳入只会给低波/价值因子注入假信号。 |
| de-SPAC 后公司 | 纳入，打 `ex_spac` 标记，上市后季节性门槛：至少 60 个交易日价格 + 首份 10-Q/10-K 后才进 L3 [估计参数，待校准] | 季节性后按流动性 | de-SPAC 名字流动性与披露质量方差极大，且 warrant overhang 与 PIPE 解禁是特有事件；标记后可做子样本 IC 分解。 |
| REIT、BDC、MLP/合伙企业 | 纳入，打行业/结构标记 | 按流动性 | 都是真实经营实体且尾部覆盖重要；但基本面 schema 不同（REIT 看 FFO/分红、BDC 看 NAV、MLP 看分配与 K-1 结构），价值/质量特征须在结构内标准化或行业中性化后使用，禁止与普通公司直接混排原始倍数。 |
| 双重/多重股权类别（如 GOOG/GOOGL） | 证券级两行，共享 issuer 级基本面/文本特征 | 默认只交易流动性较好的一类，另一类仓位上限为零 [规则建议] | 避免同一公司双倍权重与自相关假分散；类别价差本身可作特征挂在主类别上。 |
| 微盘/仙股 | 纳入 L2（保留分布与事件样本） | 价格与 ADV 门槛外不交易（§1.4） | 截面研究需要它们（安慰剂、拥挤度、尾部事件率），组合不需要。 |

### 1.3 PIT 成分规则（研究截面资格）

Universe 成分必须是 point-in-time 的：某周截面只含当时已上市、尚未退市、且当时满足资格的证券。用今天的名单回测过去是本系统头号禁止事项。

- **上市区间**：每只证券有 `listed_from`、`listed_to`（退市日，含退市原因代码）。来源拼装：ZipLime security-master（23,553 filers、144,054 identifier spans、ticker 有效区间 1960–2026 [survey-hf-structured.md]）为骨架；Sharadar ACTIONS（含 delist reason、ticker 变更）或 EODHD 退市名单为价格侧对照；EDGAR Form 25（退市通知）与 8-K Item 3.01 为官方事件锚；Nasdaq Symbol Directory 每日快照从现在起自存（前向 PIT 积累，文件本身只有当前快照、无历史 [xfinlink]，且 licence 为非商业个人用，见 §5——只作内部对账，不作再分发源）。
- **资格规则（L2，每周 PIT 计算）**：交易所上市普通股/ADS；上市满 20 个交易日（IPO 后价格发现期，[估计参数]）；过去 60 日至少 40 日有成交（排除长期停牌壳）；未处于破产/退市通知已生效状态。资格只用决策时点之前的数据计算。
- **退市保留**：退市证券在退市周仍留在截面中并计入退市收益（§2.1）；退市后转入登记层，不再进截面，但其全部历史特征行保留，禁止删除。死者检查是质量审计的固定项（§4.4）：抽查退市公司在语料与面板中的文档/价格密度 vs 同期同规模幸存者。
- **指数成分**：不作 universe 定义。S&P 500/Russell 1000/2000 历史成分（Norgate Platinum $630/年，1990 起含退市与历史成分 [data-sources.md]）只作三用途：(a) 特征（指数纳入/剔除事件、被动资金暴露）；(b) 审计对照（自建截面与 Russell 2000 成分的重叠率异常报警）；(c) 拥挤度参照。HF 上指数历史成分基本不存在（仅一个 2024 停更小集 [survey-hf-structured.md]），不要在公开集上浪费时间。
- **调仓时钟**：决策时点固定为周五收盘后（信号截止 Friday 16:00 ET，盘后申报计入下一周，除非事件时钟规则另有规定见 §4.1），执行为下一交易日（周一）开盘/VWAP，持有 5 个交易日。特征面板的每一行带 `decision_ts`，所有输入的 `market_available_at <= decision_ts` 是硬约束，CI 时间旅行测试强制执行（architecture-v1.md 隔离三层）。

### 1.4 流动性分层与可交易子集

周频 5 日持有的成本结构决定了流动性门槛不是偏好而是算术：单边周换手 25% × 单边成本 20bp × 52 周 = 年化拖累 2.6%；换手 50% × 10bp 同样 2.6%（若换手按双边计则翻倍，architecture-v1.md 的 5.2% 口径）。尾部股票有效价差数十 bp 起，成本会吃掉全部毛 alpha（evaluator 失败码 COST_EATEN）。

暂定分层（参数为 [估计]，首周用真实面板的 ADV/价差分布校准后冻结，校准前不许用分层结果汇报 IC）：

| 层 | ADV60（60 日平均成交额） | 附加条件 | 组合权限 |
|---|---|---|---|
| T1 | ≥ $20M | 价格 ≥ $5，Corwin-Schultz 估计价差 ≤ 30bp | 全仓位上限 |
| T2 | $5M–$20M | 价格 ≥ $5，价差 ≤ 60bp | 仓位上限按参与率缩放 |
| T3 | $1M–$5M | 价格 ≥ $3 | 小仓位/多头倾斜优先，空头须 borrow 费率达标 |
| T4 | $0.2M–$1M | — | 研究截面 only，仓位上限为零（除非 AUM 极小且显式开启） |
| T5 | < $0.2M 或长期零成交 | — | 登记层，信号只作事件统计 |

仓位上限公式（与 evaluator 成本模型共用同一组数，禁止两处各算一套）：
`max_position = min(组合权重上限 × AUM, participation_cap × ADV60)`，participation_cap 暂定 10%（单日执行）。算例 [算术]：ADV $5M 的名字单日 10% 参与率容量 $500K；若 AUM $50M、100 个持仓、平均仓位 $500K，则 T3 以下名字在一天内建不完仓——可交易子集的真实边界由 AUM 反推，所以 AUM 量级是待 FongFong 确认的输入（architecture-v1.md 待确认项 4），数据层按 $10M/$50M/$200M 三档预计算每档的 L3 名单规模与容量曲线，不预设答案。

空头额外门槛：borrow fee 年化 >10% 默认禁空（architecture-v1.md 已定）；无 borrow 数据的名字在 borrow 源接通前只许多头倾斜或用 short interest 分位做保守代理并标注。

### 1.5 「每只都有信号输入」的验收形态

覆盖率不报单一百分比，报**覆盖矩阵**：行 = L2 证券（按流动性层分组），列 = 信号家族（PV、基本面、8-K 事件、insider、13F、short、预期、文本、期权），单元格 = 该周特征非缺失率。目标形态：

- PV + 上市状态 + 公司行动：L2 全体 100%（地基层，无例外；做不到就是面板采购/管线故障）。
- 基本面 + 8-K + insider + 13F：强制申报层，目标 ≥95% 的 L2 名字有「有值或显式无事件」状态（无 insider 交易 ≠ 缺失，是零事件，须与数据未到区分）。
- short interest：FINRA 文件单期 22,555 个 symbol（含 OTC/ETF 等，2026-11-30 期实测 [data/finra/manifest.jsonl]），覆盖 L2 应接近全量，映射率是验收项。
- 预期/文本/期权：天然头部偏向，不设全覆盖目标，设「缺失可解释」目标——每个缺失单元格能归因于无分析师覆盖/无文档/无期权上市，并带覆盖计数特征供模型使用。

---

## 2. 每类数据的开源源、缺口与采购备选

总览先行（细节在各小节）。「开源」在本方案分三档：**A 免费且可商用进生产**（SEC 官方、ZipLime、OSAP 等）；**B 免费但 licence/时效有坑，只作研究验证**（defeatbeta、FNSPID、DoltHub、StockTwits NYU 等，隔离命名空间，见 §5）；**C 必须采购**（价格面板、borrow 日频、预期 PIT 历史、生产新闻 feed、期权全历史）。

| 数据类 | 主源（开源/已有） | PIT | 缺口 | 采购备选与量级 |
|---|---|---|---|---|
| 价格 PV | 已有 Databento/Tiger；原型 Tiingo Commercial $50/mo | Databento 未复权原生；退市覆盖待审计 | 无免费 survivorship-free 商用面板 | Sharadar SEP 商业版（询价）或 EODHD 商业版 $399–499/mo 起 |
| 基本面 | ZipLime company-fundamentals + EDGAR XBRL 自采对账 | 是，filing 时间戳、as-reported | XBRL 标准化质量、股本/市值字段、20-F 弱 | Valuein 付费层 / Sharadar SF1（随 bundle 询价） |
| 13F | ZipLime institutional-portfolio-13f + SEC 官方 bulk | 是，knowledge_date + 修正 lineage | CUSIP→证券映射自建；季频慢 | 不需采购；WhaleWisdom $300–500/yr 仅便利 |
| Insider | ZipLime insider-trading + SEC Insider bulk + EDGAR 日增 | 是，accepted_at | 交易代码过滤、cluster 定义自建 | 不需采购 |
| 8-K 事件 | ZipLime sec-8k-events（索引+PIT 时钟）+ BeanCounter 历史全文 + EDGAR 自采 | 秒级 knowledge_date（最佳） | 历史全文须按 accession 自采；ZipLime 全文仅 2026 窗口 | 不需采购 |
| 新闻 | 已有语料 news 479K + 已有 Benzinga（fundamental 系统） | 语料双时钟待审计 | 公开集全 B 级、2023 后断档；尾部覆盖 | Benzinga/Massive 等生产 feed（询价，未核实量级） |
| Transcripts | 已有 earnings call 7.7K；defeatbeta 243K/6,511 tickers（B 级研究） | defeatbeta 仅日级 | licence 冲突；尾部合法源缺失 | Capital IQ/LSEG/FMP 类授权 transcripts（询价） |
| Short interest | FINRA 官方半月文件（已开始落 vintage）+ Reg SHO 日 short volume | 发布日为可用日（结算后第 7 个工作日） | 半月慢、静默修订、FINRA 条款限制 | 随 borrow 一并评估 |
| Borrow | 无免费日频源 | — | cost-to-borrow/utilization 全缺 | ORTEX $49–149/mo 平台起、bulk 询价；S3 机构询价 |
| 分析师预期 | DoltHub 日频快照（A-，licence 待确认）+ 自建周频快照 | 快照日 PIT（Dolt 版本史可查） | 无免费 PIT 历史共识；修正路径靠积累 | Estimize/Zacks 机构版询价；FactSet/I/B/E/S $25K–100K+/年 |
| 期权 | 已有 ThetaData（licence 档位须核） | EOD 链 PIT 相对干净 | 全历史 EOD 链+Greeks 无免费源；存储大 | ORATS API $199–899/mo 或 EOD 文件 $599 一次（商用条款须核）；ThetaData 商用约 $1,600/mo [二手] |

### 2.1 价格 PV（地基层，唯一必须买的面板）

- **开源现状**：HF/GitHub 价格集全是 Yahoo/Alpaca/Finnhub 转存，licence 不穿透、退市缺失，C 级禁用（survey-hf-structured.md、survey-github.md）。Stooq 个人用且 2026 年起脚本访问门控；Yahoo 退市实测 87.4% 无序列、0% 序列止于退市日 [survey-pv-data.md]。结论：**免费价格只能原型，不能进正式面板**，这不是调参能救的 universe 偏差。
- **已有资产**：Databento（EQUS.SUMMARY consolidated EOD 2024-07 起、全量 equities 2018 起、未复权 as-traded、参考数据含公司行动 PIT [survey-pv-data.md]）+ Tiger + ThetaData。234 只阶段够用：Databento 做 EOD 对账与分钟滑点校准。缺口：2018 前无数据、退市覆盖与复权因子完整性未审计、订阅是否含 reference data/security master 待确认（data-sources.md 采购顺序 3）。
- **原型层**：Tiingo Commercial $50/mo（raw+adj 双列、divCash/splitFactor 随行，复权审计形态最干净；退市完整度未量化，扩围前抽 Form 25 样本核对）；Alpaca SIP 分钟（2016 起）做成本校准。两者 licence 均为内部用、禁再分发。
- **正式面板二选一（扩 2,734 只前决策）**：
  - **Sharadar SEP 商业版**（Nasdaq Data Link 询价；个人版 SEP 全历史 $39/mo、bundle $69/mo 仅作量级参照，个人 licence 不可用于 SigmaFi）：21,000+ tickers 含退市、1998 起、permaticker 解决 ticker 复用、closeunadj/closeadj（split+dividend+spinoff）三列齐、ACTIONS 含收购对价与 delist reason。短板：无盘中、商业价不透明、退市覆盖自称 99% 非 100%。
  - **EODHD 商业版**（Internal $399/mo 起，另有 $499 口径须确认；Enterprise $2,499/mo）：退市保留、bulk 按日拉全市场天然避开「今日名单」偏差。短板：只有 adjusted_close 一列复权、OHLC 未复权、聚合源非交易所直连、改名 ticker 旧码为空须 entity 映射层兜底。
  - Massive（Polygon）商业版 Stocks $2,499/mo：退市保留、SIP consolidated，但 bars 只有 split 复权、无 dividend 复权须自拼；只在同时需要分钟/tick 全量时才值这个价，纯 PV 偏贵。
- **落库口径（与源无关，先定死）**：三列价格 raw / split-adjusted / total-return-adjusted + volume 同口径 + 公司行动表（split/dividend/spinoff/收购对价，含 announcement/ex/record/pay 四日分开；ZipLime corporate-actions 有分红/拆股/调整因子但**无 ex-date** [survey-hf-structured.md]，ex-date 须由价格源或 Databento 参考数据补）。复权价只能算收益、不能当历史价格层特征（用未来拆股回算的价格做特征是前视，research-02-data.md §4）。市值 = 当时未复权价 × 当时股本（股本来自基本面 PIT 字段，禁止今日股本回溯）。
- **退市收益**：按 ACTIONS 对价处理（现金收购 = 对价、换股 = 换股比 × 收购方价、破产/摘牌 = 最后成交价 + haircut 敏感性，绩效型退市 haircut 量级 −30% 为文献惯例 [research-02-data.md]，本系统须做 −100%/−30%/0% 三档敏感性并在 evaluator 报告中明示）。缺失退市收益时禁止默认 0。
- **粒度**：日频足够算 ADV/波动/Amihud/Corwin-Schultz/Roll（survey-pv-data.md 逐项论证）；分钟只抽样校准滑点与事件日反应（核心池 + 近 2–3 年，Alpaca/Databento），不全 universe 采购。规模估计见 §4.3。

### 2.2 基本面

- **主源 ZipLime company-fundamentals**：16,206 公司、433,717 filings、97.9M facts、2009-04–2026-06、XBRL as-reported、filing 公开时间戳 PIT、Apache-2.0、约 25GB [survey-hf-structured.md]。这是全方案性价比最高的一块：扩到全市场也够，不必为基本面单独采购。
- **对账/备份**：Valuein PIT 基本面（19,000+ 公司含退市、filing_date+accepted_at、fact 溯源；免费层为 S&P 500 历史成员，全 universe 付费 [survey-github.md]）作抽查对账与 ZipLime 停更时的付费退路；EDGAR XBRL 官方 API（companyfacts/frames，免费、10 req/s、须声明 User-Agent）作真值抽查。edgartools（MIT，约 3,000 star）作解析层，Arelle 作 XBRL 深度校验。
- **PIT 纪律**：as-reported 原始值 + filing 时间戳为可用时刻；restatement 是新行不覆盖（双时态，§4.1）。Sharadar SF1 若采购须注意 datekey（filing date）才是 available_at，calendardate 是归一化季度标签、可能晚于 filing，用作事件时间会造 look-ahead [data-sources.md]。Compustat 标准版是重述数据，若未来走 WRDS 必须买 PIT/Snapshot 版（学术价 Compustat 约 $73K/年 [data-sources.md]，商业更高——本方案不走这条路，除非机构通道出现）。
- **缺口**：(a) XBRL 标准化质量（tag 误分类、公司自定义 tag）须 100 家抽查对账后定可用字段白名单；(b) 股本/流通股字段的 PIT 完整性直接决定市值质量，单独验收；(c) 20-F 外国发行人 XBRL 弱、年频，ADR 名字基本面特征稀疏是结构性的，覆盖矩阵分开报；(d) 2009 前基本面（XBRL 强制前）不在 ZipLime 范围——回测起始年因此被基本面层锚定在约 2010 年后，价格层更长的历史只能用于纯 PV 因子，evaluator 须按因子家族标注可用样本窗，禁止拼接出虚假长历史。
- **更新**：ZipLime 每日重建；本系统 pin revision 周频拉取 + EDGAR 日增量补当周新 filing（earnings 周时效不能等周拉）。

### 2.3 13F 机构持仓

- **主源 ZipLime institutional-portfolio-13f**：2013Q2–2026Q2、16,538 managers、positions 87.9M 行、knowledge_date PIT、修正案 lineage（最长迟 452 天）[survey-hf-structured.md]。官方退路：SEC Form 13F Data Sets（2013Q2 起季频 bulk、public domain [survey-text-alt.md]）+ edgartools 解析。
- **PIT 要点**：信号可用日 = filing date（季末后 45 天内陆续披露），禁止按季末入账；VALUE 单位 2023-01-03 前为千美元、后为美元；期权行用标的 CUSIP；amendment 分 restatement/addition，处理不当重复计仓 [survey-text-alt.md]。13F 只披露多头、季频慢——定位是 crowding/机构增减仓/holder concentration 慢因子与风险暴露，不是周频 alpha 主力。
- **缺口**：CUSIP→security_id 映射自建（§3，13F 的主要工程成本，一次性）；2013 前历史无官方 bulk（WhaleWisdom 解析至 2001、$300–500/yr [survey-text-alt.md]，仅当需要长历史时评估，默认不买）。
- **补充**：ZipLime fund-holdings-nport（月频、2019-09 起、145.6M positions、中位滞后 57 天）作基金持仓的月频补充；13D/G activist 见 §2.4 末。

### 2.4 Insider 与 13D/G

- **主源 ZipLime insider-trading**：Form 4/4A、2006–2026、17,996 issuers、9.87M 交易行、knowledge_date = EDGAR accepted_at、约 9.5GB [survey-hf-structured.md]；加 insider-sale-notices（Form 144 卖出前申报，2023–2026）。官方退路：SEC Insider Transactions Data Sets（2006Q1 起季频 TSV、public domain）+ EDGAR 日增量（Form 4 事件不能等季包）。
- **特征纪律**：transaction_code 必须过滤（P/S 主动买卖才有信号，A/M/F 授予/行权/扣税是噪声）；例行 vs 机会型交易区分（research-02-data.md）；cluster buy（多名内部人同窗买入）与净买入强度是尾部低相关经典维度。已有语料 Form 4 仅 665 docs [research-02-data.md]，官方全量是数量级补齐。
- **13D/G**：无官方 bulk，EDGAR 自建解析（2024-12 起 XML 化，此前文本解析 Item 4 意图/持股比）；edgartools/Equibles（AGPL，只跑服务不嵌代码）作解析参考；HF 上 JohnVeds15 13D/13G 集 CC0 每日更新可作对账 [survey-hf-structured.md]。activist 进入/被动转主动是尾部强事件，工程量为披露类最高，排在 13F/insider 之后。

### 2.5 8-K 事件层

- **索引+PIT 时钟 ZipLime sec-8k-events**：1,761,353 篇 8-K、3,676,835 个 item 级事件、2004-08 至今、accepted_at 秒级 + market_session/next open、17:30 ET 顺延规则、knowledge_estimated 标记 [survey-text-alt.md]。这是公开集里 PIT 设计最佳的一层，周频事件特征（2.02 业绩、5.02 高管变动、1.01 重大合同、7.01 Reg FD 等 item 计数/新颖度）可直接建。
- **全文拼接**：ZipLime 全文仅 2026-01 后窗口；历史全文用 BeanCounter（1996–2023 全 form 附件级、159B tokens、ODC-By、含 acceptance time）按目标池 CIK 流式过滤抽取（勿全量下载，deduped 版约 64GB 量级且文档级去重可能删跨期重复披露、对「文本变化」因子有害，慎选）+ 2024 后 EDGAR submissions API 自采增量。10-K 全文 PleIAs/SEC（245K 篇、1993–2024、CC0）或 eloukas/edgar-corpus（Item 切分、止于 2020）二选一，PIT 时间须回 EDGAR 补 filing/acceptance（两集都只有 year+CIK）。
- **guidance 自建**：无大规模标注集；原料 = 8-K Item 2.02 EX-99.1 新闻稿 + transcripts prepared remarks，LLM 抽取（metric/period/direction/range/verbatim span schema）+ XBRL 后续 filing 数值校验。guidance 上调/下调是与预期修正互补的事件维度，且 licence 干净（发行人公开披露）。
- **自采 EDGAR 基准方案**：submissions API 给 filing 历史含 acceptanceDateTime/items；fair access 10 req/s + 声明 User-Agent。坑：acceptanceDateTime 的 Z 后缀不可信（三种偏移形态并存，ZipLime 已揭示），自采须用 feed offset 或保守规则（宁晚勿早），否则盘后 filing 被提前 4–5 小时计入 [survey-text-alt.md]。

### 2.6 新闻

- **已有**：语料 news 479,042 docs（62.5%）[research-02-data.md] + fundamental 系统已有 Benzinga。先审计已有覆盖（双时钟、死者检查、尾部密度）再谈采购——已有 feed 的 licence 范围（内部研究 vs 生产交易信号）须确认，这是法务清单项。
- **公开集全 B 级**：FNSPID（15.7M、4,775 家、1999–2023、CC BY-NC 非商用、停维护）、Brianferrell787 聚合（57.1M 行 gated 非商用，其 trading-date policy 值得借鉴到自有管线）、Benzinga 6000-stocks（约 2009–2020 headline、无 licence）、defeatbeta stock_news 1.70M 篇（日级、licence 同 transcripts 冲突）。用途严格限定：验证尾部新闻因子方向与长历史 IC 量级，结论标注 licence 条件；不进生产语料、不进生产特征 lineage（§5 隔离）。
- **缺口与采购**：生产新闻 feed 只能采购（Benzinga/Massive/Finnhub/RavenPack 类），公开渠道无合法全量镜像。价格未在调研中核实，量级须询价；触发条件 = B 级验证显示尾部新闻增量 IC 显著且已有 Benzinga 覆盖/licence 不足。新闻在本系统的定位是事件/新颖度层（簇内首报计权、转载不重复计数，research-02-data.md §1.4），不是情绪分数主力——479K 已有 news 的边际价值在去重聚类与实体挂载质量，不在再买更多 headline。

### 2.7 Earnings transcripts

- **已有**：earnings call 7,664 docs（1.0%），推测头部偏向 [research-02-data.md]。
- **defeatbeta/yahoo-finance-data（B 级）**：约 243K calls / 6,511 tickers / 2005–今，唯一真覆盖尾部的公开 transcripts 源且活跃更新；但卡内声明 Yahoo 数据仅供研究教育、ODC-By 标签盖不住 Yahoo 条款，日期仅日级（无 call 时刻，须 report_date +1 交易日保守处理或与 earnings calendar 对齐盘前/盘后）[survey-text-alt.md]。决策：研究验证可用（尾部 transcripts 因子可行性），生产须法务定性或改走授权源；验证结论必须带 licence 条件标注，禁止把 B 级验证的 IC 直接当生产预期。
- **头部集不引入**：kurry（33K 篇/685 家）、glopardo（20.7K/496 家）等全 S&P 500 向，与已有 7.7K 及 defeatbeta 头部重复；唯一借鉴是 kurry 的分钟级 call 时间校准 defeatbeta 日级日期的盘前/盘后归属。
- **采购备选**：Capital IQ/LSEG/FMP 类授权 transcripts（询价）；触发条件 = defeatbeta 研究验证有效 + 法务否决 B 级生产使用。ZipLime earnings-calendar（454,611 次 earnings release 时刻到秒、258,482 配报告数字、2003–2026）免费提供事件时钟，与 transcripts/8-K 2.02 三方对齐。

### 2.8 Short interest

- **主源 FINRA 官方半月文件**：结算日为每月 15 日与月末，结算后第 7 个工作日发布（即发布时数据已 9–12 天旧、下期发布前约三周旧）；单期 22,555 symbol 实测 [data/finra/]。已开始落 vintage（2026-11-30 期，manifest + sha256），因为 FINRA 会静默修订历史、修正替换无通知——**自存 vintage 是唯一 PIT 保证**，继续执行，cron 化（README 已给示例，未安装，属时间敏感动作）。
- **补充**：Reg SHO 日 short volume（每日 18:00 ET 前发布、场外 TRF/ADF/ORF 汇总、非 consolidated 全市场，short volume ≠ short interest 仓位）作日频做空强度代理；SEC fails-to-deliver（半月、滞后 2–4 周）作挤压/结算压力慢信号，HF XOOMAR 集约 11GB 每日更新或 SEC 官方自采。ZipLime us-short-interest 集本身不含数据、是 FINRA/交易所条款审计报告——读它理解为什么这层不能 Apache 再分发。
- **Licence 警示**：FINRA Terms of Use 限制再分发与商业数据库使用，且有禁止建库/批量抓取/ML 使用的条款表述 [FINRA 条款审计，见文末来源]。内部研究 vintage 落库与生产交易信号使用之间的界线须法务确认；在确认前，short 特征 lineage 标 amber（§5），不对外分发、不进任何对外产品。历史口径坑：2021-06 前 FINRA short interest 文件仅含 OTC 证券，长序列拼接在该日变口径，特征构建须分段标注。
- **特征形态**：short interest / float、days-to-cover、半月变化率；可用日 = 发布日（不是结算日），evaluator 里用结算日入账 = 前视约一周，CI 检查。

### 2.9 Borrow（借券成本/可借量）

- **开源现状：无。** Borrow fee 是各出借方/供应商的专有估计，无公共源。HF 上只有 paperswithbacktest gated 的 Stocks-Daily-ShortBorrowCostStats（绑付费订阅、licence other）。
- **采购梯队**：ORTEX（日频 short interest 估计 + cost-to-borrow + utilization、52,700+ 证券、2018 起、宣称 PIT；平台 $49/$149/mo 起，bulk/API 询价 [data-sources.md]）作第一评估对象；S3 Partners 机构标准（三档 borrow rate；AWS listing 明说历史非 PIT restated、另一 FAQ 称有 PIT feed——合同必须写清要 PIT 版，询价）；IHS Markit/S&P Global Securities Finance（2006 起日频，学术常用，非学术价格高）。IBKR/iBorrowDesk 单券商费率免费参考，前向积累可用、历史浅。
- **过渡方案**（borrow 源接通前）：空头侧用 FINRA short interest 分位 + 日 short volume + fails 做拥挤代理，borrow fee 在成本模型中用分层保守假设（如按 short interest/float 分位映射 1%/5%/20% 年化三档 [估计]）并做敏感性；fee >10% 禁空规则在无真实 fee 时等价于高 short-interest 名字禁空。evaluator 报告必须明示空头收益是在假设 borrow 下的，