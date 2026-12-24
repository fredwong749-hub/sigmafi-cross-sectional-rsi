禁止把代理口径的净 Sharpe 当实盘预期。
- **触发采购**：多空组合（而非多头倾斜）定版 + paper 阶段前。borrow 同时是成本与信号（fee 尖峰本身是拥挤/挤压信号），两处都计。

### 2.10 分析师预期与修正

- **开源现状：无免费 PIT 历史共识。** HF 上 analyst estimates 结构化集不存在 [survey-hf-structured.md]；FMP/Finnhub/Alpha Vantage/EODHD 给当前 consensus，过去某周的值没当时快照就拿不回来。
- **三条腿**：
  1. **DoltHub post-no-preference/earnings（A-）**：Zacks 系日频快照表（eps_estimate/sales_estimate 带 date，样例 2017-10-26 起逐日快照，单日新增约 3,430 行量级 [survey-text-alt.md]），可重建 revision 路径、Dolt 版本史可查 as-of。licence 未核实、上游疑 Zacks 抓取——法务确认前只作研究与覆盖审计，生产使用待定性。先做覆盖审计：2,734 只中多少有 eps_estimate、分析师 count 分布、快照连续性。
  2. **自建周频快照（立刻开始）**：对目标池用 FMP/Finnhub 任一付费层（个人版量级 $19–99/mo，商业条款须核）每周固定时点落盘 consensus（EPS/营收 low/high/mean/count、目标价、评级分布），append-only 存 vintage。这是时间敏感动作：晚一周开始就少一周 revision 历史，且无法回补。快照原始响应整包存档（防供应商改字段口径无痕）。
  3. **自有语料抽取**：166K research reports 抽评级/目标价/盈利预测修正方向（usable body 仅 9.3% [research-02-data.md]，先抽元数据层）；与结构化 consensus 互为校验，文本修正信号与数值修正信号分开建特征、分开报 IC。
- **采购备选**：Estimize/ExtractAlpha 众包预期（2,800+ 只、2011 起、与 sell-side consensus 的差是 whisper 代理，机构历史询价）；Zacks 机构版（DoltHub 上游疑似来源，合规替代，询价）；FactSet Estimates / I/B/E/S（PIT 金标准，$25K–100K+/年量级，WRDS 学术价 I/B/E/S 约 $27K/年 [data-sources.md]）。触发条件：修正因子经 DoltHub 历史 + 自建快照前向样本验证显著后。注意 I/B/E/S 历史下载间差异非随机（相邻下载 1.6%–21.7% 观测不同 [research-02-data.md]），采购后仍须存每次交付 vintage。
- **Surprise 校验**：sovai earnings_surprise（4,330+ tickers 自述、学术免费/商业付费、含极端脏值须清洗）或 ZipLime earnings-calendar 配报告数字 + consensus 快照自算 SUE；PEAD 类因子用自算口径，不依赖第三方 surprise 定义。

### 2.11 期权

- **定位**：期权层对周频个股截面是**衍生特征源**（IV 水平/偏斜、IV−RV、put/call volume 与 OI 变化、earnings 前 IV 抬升），不是全链回测对象。只落每 underlying 每日的衍生特征行，不落全链原始行进特征库（规模差两个数量级，§4.3）。
- **已有**：ThetaData（fundamental 系统已有期权链/Greeks）。须核：现有订阅档位与 licence 是否允许商业/生产信号使用——ThetaData 个人档 $40/$80/$160/mo 为个人用，商用约 $1,600/mo [二手汇总，见文末]；档位决定历史深度（Value 2020 起、Standard 2016 起、Pro 2012 起）。
- **开源现状**：无免费全历史 EOD 链。HF 只有样本/gated（paperswithbacktest Options-Daily-Price、FinzData options-eod-sample）；Cboe DataShop EOD Summary 2012 起按量计价且不含退市标的（survivorship）；Alpaca 期权历史仅 2024-02 起且无历史 quotes/Greeks/OI 链。
- **采购备选**：ORATS（EOD 链+平滑曲面 Greeks/IV、2007 起约 6,000 symbols；API $199–899/mo，EOD 全历史文件 $599 一次 [2026 公开价汇总]——商用/再分发条款须核，个人价不等于机构许可）；OptionMetrics IvyDB（1996 起学术金标准，价格不公开，机构询价）；Massive 期权档（个人 $29–199/mo、历史 2–5+ 年，商业版另询）。
- **PIT 要点**：EOD 链快照时刻（ORATS 约 15:46 ET 类口径）与股票收盘对齐规则写死；OI 为次日更新字段（当日 OI 变化不可当日用）；退市标的期权链缺失时 IV 特征缺失须显式标记，不能用存活标的分布填充。无期权上市的尾部名字（估计占 L2 相当比例 [待实测]）期权特征天然缺失——覆盖矩阵单独报，模型用缺失指示。
- **顺序**：期权特征排在 PV/基本面/事件层之后；先用已有 ThetaData 对 234 只验证 IV 类特征边际贡献，再决定 ORATS 文件采购扩围。

### 2.12 补充层（不占主线，但便宜且互补）

- **因子种子/安慰剂**：OpenSourceAP/CrossSection（212 predictors + 114 placebos、CC BY 4.0）+ tidy-finance/factor-library（179 特征、成本/容量层、CC0）——种子定义、拥挤参照、安慰剂校准、evaluator 量级验证，现成可用。
- **行业分类**：ZipLime industry-classification（SIC→NAICS 自建 15 板块/90 行业、带日期 spans、非 GICS）作中性化分组；GICS 是 MSCI/S&P 授权产品，无免费 PIT 版，用 SIC/NAICS 派生替代并在报告中注明与 GICS 的差异（Alphabet/Meta 归类等）。
- **另类事件（官方源，尾部增量）**：USAspending 联邦合同（public domain、DoD 延迟 90 天、用 last_modified 做 PIT）、ClinicalTrials.gov（状态迁移、当前状态库须自存日快照）、openFDA（审批/召回事件）、WARN 裁员（CC BY 4.0）。共同工程是实体解析词典，做一次多处复用；特征统一用事件规模/营收或市值归一化专打尾部 [survey-text-alt.md]。
- **供应链图**：自抽 10-K customer/supplier 边逐年建图（SAMPOQ 16,042 边作种子/校验，其 15,734 行来自近 2 年、用它回测历史 = 前视；Cohen–Frazzini 学术版止于 2004 只验证管线）。文本给冲击、图给传导路径，是与 766K 语料乘法效应的方向，排在主线之后。
- **社交/注意力**：StockTwits NYU 全量集（2008–2022、秒级+cashtag、licence 未核实、止于 2022）研究验证散户情绪维度；生产须另接实时源且 licence 待解。Reddit Arctic Shift 无 ticker 标注、清洗成本高，优先级低。专利（PatentsView 季度 bulk）是慢因子，KPSS 价值字段含股价反应泄漏、禁用作特征（crosswalk 可研究用、licence 不清不进生产）。
- **前向自采序列**（无历史、越早越好，与预期快照同批启动）：ATS 招聘板（Greenhouse/Lever/Ashby 公开端点，先建目标池 slug 表）、Apple 榜单、WARN 日更镜像、社交聚合周频落盘。成本低，唯一缺点是历史要靠时间积累。

---

## 3. 实体解析：永久 ID 与 766K 语料对接

### 3.1 ID 体系（禁止 ticker 做主键）

三层实体，每层自有 surrogate 主键，外部 ID 只作带有效区间的属性：

| 层 | 主键 | 外部 ID 属性（带 valid_from/valid_to） | 说明 |
|---|---|---|---|
| Issuer（公司） | `issuer_id`（自建） | CIK（SEC 申报锚）、LEI（如有）、历史名称 | 基本面/文本/13D-G 挂这层。CIK 是 filer 标识、相对稳定，但并购/重组后新 CIK 承接旧业务的情况须用 `predecessor_issuer_id` 链记录，禁止静默合并。 |
| Security（证券类别） | `security_id`（自建） | FIGI（composite/share-class）、CUSIP、CUSIP6（issuer 级）、ISIN | PV/13F/short/期权挂这层。双重股权 = 一个 issuer、两个 security。 |
| Listing（上市挂牌） | `listing_id`（自建） | ticker、交易所（MIC）、上市区间 | ticker 只在这层出现且必须带有效区间；同一 ticker 被不同公司先后复用 = 两行 listing、两个 security，中间留隔离期。 |

- **FIGI**：OpenFIGI 免费 API 映射 ticker/ISIN/CUSIP→FIGI（无 key 25 req/min×10 jobs，免费 key 250 req/min×100 jobs；FIGI symbology 无 licence 费/再用限制；但 API 不返回 CUSIP 等第三方专有 ID）[OpenFIGI 文档]。FIGI 是当前映射、无历史有效期——历史区间靠我们自己的 listing 表 + ZipLime security-master（144,054 identifier spans、74,814 CUSIP–ticker 对、1960–2026）拼装。GitHub 上无成熟历史映射开源源（survey-github.md：zhuy9/security-master 只有当前快照、Veyra 的 ticker_map 切分逻辑值得抄、WRDS 衍生 link 表权利存疑不进生产），**这层自建是既定路线**，锚 FIGI/CIK，抄 Veyra 的 reuse 切分与 Fin-RSI 的 (identifier, date) 联合键纪律。
- **CUSIP**：13F 以 CUSIP 为主键，CUSIP 本身是专有标识体系（CGS 授权）；从 SEC 公开 filing 中读到的 CUSIP 作内部 join 键是实务通行做法，但再分发 CUSIP 映射表须法务确认（§5）。OpenFIGI 可用 CUSIP 查 FIGI（输入），不返回 CUSIP（输出）——映射表的主方向因此是 CUSIP→FIGI→security_id，单向积累。
- **Ticker 有效区间来源拼装**：ZipLime security-master spans 为骨架；EDGAR cover-page trading symbol / dei:TradingSymbol（2019+）与 Form 25 补事件锚；SEC company_tickers_exchange.json（约 10,358 行、含 OTC filer、只知今日映射、SEC 不保证准确性）作当前对账；Nasdaq Symbol Directory 每日快照前向积累；价格源 permaticker（Sharadar）/entity key 作交叉验证。任何 (ticker, date) 查询返回 0 或 >1 个 security 都是审计报警，不是静默取第一行。
- **名称/别名表**：英文法定名、历史名、简称、中文名（如英伟达/辉达）、子公司→母公司映射，全部带有效区间与来源；别名表是版本化资产，变更走 code review，不许在线热改。商标数据（USPTO case files）可作品牌→公司归属词典原料。

### 3.2 766K 语料对接（tickerization）

语料现状：766,297 docs / 5.6B tokens，Company 字段完整率约 50%、Summary 约 3%、Tag 约 0，无 canonical entity resolution（NVIDIA/英伟达/NVDA 并存），duplicates 9.2%，research usable body 仅 9.3% [research-02-data.md]。平均每 doc 约 7,308 tokens——是长文档库不是标题流。

级联流水线（precision-first，错误挂载比漏挂载伤信号更重）：

1. **词典匹配**：别名表精确匹配 + ticker 正则（带上下文约束，如 $NVDA、NASDAQ: NVDA、交易所前缀），覆盖明确提及，零边际成本。
2. **候选生成**：未匹配提及用嵌入检索别名表 top-k。
3. **LLM 裁决**：只有歧义/低置信提及送 LLM，输入上下文 + 候选，结构化输出选择 + 置信度 + 角色（subject/mentioned/competitor）。全量 LLM 读 5.6B tokens 既贵又没必要（按输入 $8/百万 tokens 计约 $44,800 一遍 [research-02-data.md 估算]，级联后应低一个数量级）。
4. **置信门**：低于阈值不挂载，记 `unresolved` 并计数——未解析率本身是覆盖审计指标。
5. **Company 字段弱标签**：已有 50% 完整率先抽查准确率再用作别名种子/验证集，禁止默认可信。

存储：每条提及一行 `doc_id, issuer_id/security_id, mention_text, role, relevance, confidence, resolver_version, resolved_at`。解析器升级 = 新版本行、旧行保留（否则历史信号被新解析器静默改写，又一种回填）。信号聚合只用 relevance 高、role=subject 的提及起步；事件簇去重后按簇计权不按 doc 计权。

**金标与验收**：按 source × 语言 × 公司规模分层抽 500–1,000 篇人工标注，测 precision/recall/角色准确率；验收线 precision ≥0.95、recall ≥0.90（大盘英文名），中文别名/小盘单独报（低资源实体 LLM 链接 F1 可跌多达 25 个百分点 [research-02-data.md 引同行评审]，预期尾部精度更低，报告不许只报总体）。厂商 tickerization benchmark（Opus F1 0.956 等）是 100 篇小样本模型共识金标，只作量级参考，不作验收依据。

**扩围对接顺序**：234 只先把别名表与金标跑通；扩 2,734 只时别名表按 L2 全集预建（CIK/FIGI/ticker 区间先行，中文名只补有语料提及者）；全市场阶段解析器只增量跑新 doc，历史重解析走版本化批处理并触发特征版本升级。

---

## 4. PIT 双时钟、存储、管线与质量审计

### 4.1 双时钟与 bitemporal 模型

每条记录至少四个时间，禁止只存一个 date：

```
event_time / valid_time     -- 事情发生/报告期/结算日
market_available_at         -- 市场可知时刻 = publish + 渠道延迟 + embargo
ingested_at                 -- 本系统首次收录时刻（corpus_available_at）
vintage_at                  -- 供应商交付版本时刻（每次交付一版，永不覆盖）
```

- 查询语义写死：决策时刻 t 的可见集 = `{record : market_available_at <= t}`，同事件多版本取当时最新 revision；**禁止 update in place**，更正稿/重述/amendment 都是新行。
- `market_available_at` 按类型定（research-02-data.md §1.2 表）：SEC filing = EDGAR acceptance（秒级，17:30 ET 后顺延次日开盘计）；13F = filing date（非季末）；Form 4 = acceptance（交易后 2 工作日内申报，信号时钟从申报起）；short interest = FINRA 发布日（非结算日）；预期快照 = 快照时点；transcripts 日级日期 = report_date +1 交易日保守计；只有日期无时刻的研报 = 次日开盘可用。拿不到精确时刻就保守取整到下一交易时段并存精度位供敏感性分析。
- **语料回填选择偏差（头号风险）**：2024–2026 文档 2026-08 才 ingest。若无条件全量回填，market 时钟回测合法；若按今日名单/主题条件收录，历史 IC 虚高且不可测。五项审计（覆盖曲线、死者检查、外部母体对照、收录溯源、双时钟敏感性，research-02-data.md §1.3）完成前，历史文本 IC 一律标「探索性」。Email/OneNote 永远按条件收录处理，只做前向积累，不进历史回测。
- **模型污染三件套**：匿名孪生对照、cutoff 分段（打分模型知识截止 + 6 个月缓冲后的样本才作终审证据）、前向积累每日落表。文本分数落表为普通字段带 `model_id/prompt_version/schema_version/scored_at`，模型升级不回溯重打历史。

### 4.2 存储分层与格式

| 层 | 内容 | 格式 | 纪律 |
|---|---|---|---|
| Bronze 原始 | 供应商/官方原始文件整包（ZipLime 快照、FINRA 原始 csv、EDGAR 响应、预期快照原始 JSON、价格 bulk zip） | 原格式 + manifest.jsonl（来源 URL、fetched_at、sha256、行数） | append-only，永不修改；FINRA data/finra/ 已是范式，推广到全部源 |
| Silver PIT 规范 | bitemporal 规范表：security master、PV 日面板、基本面 facts、13F/insider/8-K 事件、short、预期快照、文本提及与分数 | Parquet 分区（按年/按 source）+ DuckDB 查询；大表按 security_id 排序聚簇 | 每行带四时钟 + lineage（source、licence_class、resolver/model 版本）；as-of join 是唯一允许的时间连接方式 |
| Gold 特征面板 | 周频截面特征：一行 = (decision_ts, security_id)，列 = DSL 字段白名单 | Parquet 按 decision 周分区 | evaluator 只读 gold 快照；特征定义版本化，改定义 = 新列版本，旧列保留供复现 |

不用重型数仓：全市场周频面板量级（见 §4.3）DuckDB + Parquet 在单机可跑；Qlib/alphalens-reloaded 作研究框架参照、自有 evaluator 为主（账本/成本/多重检验它们没有）。Nautilus Trader 是执行层候选、非数据层。OpenBB 暂不引入（治理过渡期 + PIT 不保证 [survey-github.md]）。

### 4.3 规模估计 [算术，假设明示]

- **PV 日面板**：L2 当前约 5,500 只 × 252 日 × 15 年 ≈ 20.8M 行；含退市全历史若按 Sharadar 21,000 tickers × 28 年上界 ≈ 148M 行。Parquet 压缩后按 60–100B/行估计约 1–15GB——小。真正的体积在基本面 facts（ZipLime 约 25GB）、insider（9.5GB）、13F positions（87.9M 行）、8-K/10-K 全文（BeanCounter deduped 约 64GB 量级，只抽目标池子集）。
- **Gold 周面板**：2,734 只 × 52 周 × 15 年 ≈ 2.13M 行；全市场 5,500 只同口径约 4.29M 行。特征列数百级时仍是 GB 量级，evaluator 全量扫描无压力——瓶颈从来不是存储，是 PIT 正确性。
- **分钟层（抽样）**：234 只 × 390 分钟 × 252 × 3 年 ≈ 69M 行（约 2.8GB）；1,000 只 3 年约 295M 行（约 11.8GB）。抽样校准成本可控，全 universe 分钟（2,734 只 1 年约 269M 行）无必要。
- **期权层（只落衍生）**：全链 EOD 若 3,000 underlying × 平均 400 合约 × 252 × 10 年 ≈ 3.0B 行、约 150GB 起 [估计，合约数假设敏感]；衍生特征行 3,000 × 252 × 15 年 ≈ 11.3M 行。结论：原始链只在采购文件层留存、按需重算衍生，特征库只存衍生。
- **文本层**：已有 5.6B tokens；8-K 全文若 1.76M 篇 × 平均 3,000 tokens [估计] ≈ 5.3B tokens——与现有语料同量级，抽取/打分预算按级联设计控制，不全量过旗舰模型。

### 4.4 更新管线与调度（ET 时钟）

| 频率 | 任务 | 时点/触发 |
|---|---|---|
| 每交易日盘后 | PV 日面板增量、公司行动、Symbol Directory 快照存档、Reg SHO short volume、EDGAR 日增量（8-K/Form 4/13D-G）、新闻/语料增量解析+打分、ATS/榜单自采 | 16:30–20:00 ET 窗口分批；EDGAR 遵守 10 req/s + User-Agent |
| 每周（决策前） | 预期 consensus 快照（固定周五盘后时点，与 decision_ts 对齐）、ZipLime pin revision 拉取与 diff、gold 特征面板生成、覆盖矩阵与质量报告 | 周五 16:00 ET 信号截止后、周一执行前完成 |
| 半月 | FINRA short interest vintage 落库（发布窗约每月 9–12 日与 24–27 日）+ 修订 diff 报警 | 发布后 24h 内；脚本已备（repo/src/data/finra_snapshot.py），cron 待安装 |
| 季频 | 13F bulk/ZipLime 更新（2/5/8/11 月披露季）、N-PORT、专利 bulk、指数成分（若采购 Norgate，Windows updater 本地库同步须单独安排） | 披露季内周频增量、季末全量对账 |
| 事件触发 | 供应商字段/口径变更、ZipLime revision 异常 diff、价格源 bulk 校验失败 → 冻结 gold 生成并报警，不许带病出特征 | 随时 |

管线纪律：每步幂等（重跑同 vintage 结果一致）、manifest 记 sha256 与行数、失败重试有上限且报警、原始层与规范层解耦（规范逻辑 bug 只重跑 silver，不重抓 bronze）。无人值守同步需要 service credential——fundamental 系统 Data API 目前只有浏览器 session、无 API keys [architecture-v1.md]，这是扩围前的工程前置项。

### 4.5 质量审计（固定动作，不是出事才查）

1. **覆盖矩阵**（§1.5）：每周产出，按流动性层 × 信号家族报非缺失率；任一地基层单元格 <100% 或强制申报层 <95% 报警并阻断该周 gold 发布。
2. **死者检查**：退市公司在面板/语料中的价格行数、文档密度 vs 同期同规模幸存者；死者密度显著低 = 条件收录/幸存者选择，相关信号降级。
3. **对账抽查**：基本面 ZipLime vs EDGAR/Valuein 抽 100 家逐字段；价格源 vs Databento 抽样日逐行；13F/insider 总量 vs SEC 官方 bulk 行数；ticker 区间查询 0/多结果率。
4. **时间旅行测试进 CI**：随机抽 decision_ts，用 as-of 查询重建当时截面，断言无任何输入 `market_available_at > decision_ts`；未来字段作弊版 IC 应显著更高（否则正常版已泄漏）；标签打乱 IC 以 0 为中心；1,000 随机 DSL 表达式入围率 <1%（architecture-v1.md 安慰剂校准）。
5. **修订监控**：FINRA/供应商历史静默修订 diff（同 vintage 重抓比对）；ZipLime revision 间行数/字段 diff 超阈值人工复核后才 pin 新版。
6. **缺失归因**：每个 gold 缺失单元格可归因（无覆盖/无事件/无期权/数据未到/解析未决），「数据未到」类缺失率单独报警——它与信号缺失的含义完全不同。

---

## 5. Licence 合规矩阵

原则：licence 按「用途」判定，不按数据集一刀切。同一数据内部研究、生产交易信号、对外再分发、模型训练是四种不同权利。每个 silver 字段带 `licence_class`（green/amber/red）与来源，gold 生成时 evaluator 按模式过滤：**生产模式只允许 green + 已法务确认的 amber 字段进入特征；red 字段只存在于研究隔离命名空间，其验证结论标注 licence 条件，禁止 lineage 串入生产特征**（包括用 red 数据训练的打分模型直接给生产打分——训练用途单独判定）。

| 源 | Licence/条款 | 内部研究 | 生产交易信号 | 再分发 | 判定 |
|---|---|---|---|---|---|
| SEC EDGAR 原始申报/XBRL/bulk（13F、Insider、8-K、10-K 全文） | 美国政府作品/发行人公开披露，public domain | ✓ | ✓ | ✓（署名惯例） | **Green** |
| ZipLime 家族 | Apache-2.0（汇编/代码），底层 SEC 公共领域 | ✓ | ✓ | ✓（保留声明） | **Green**（单维护者是运营风险、非 licence 风险） |
| BeanCounter / PleIAs-SEC / eloukas edgar-corpus | ODC-By / CC0 / Apache-2.0，底层公共记录 | ✓ | ✓ | ✓（署名） | **Green** |
| OpenSourceAP / tidy-finance | CC BY 4.0 / CC0（代码 GPL-2.0 分开看） | ✓ | ✓ | ✓（署名） | **Green** |
| edgartools / Arelle | MIT / Apache 系 | ✓ | ✓ | ✓ | **Green**（工具，非数据） |
| OpenFIGI | FIGI symbology 无费用/再用限制；不返回 CUSIP | ✓ | ✓ | ✓ | **Green** |
| USAspending / ClinicalTrials / openFDA / WARN Index / PatentsView | Public domain / CC0 / CC BY 4.0 | ✓ | ✓ | ✓（署名） | **Green** |
| Equibles | AGPL-3.0 | ✓ 自托管跑服务 | △ 只跑服务不嵌代码，法务确认边界 | ✗ 嵌代码传染 | **Amber**（工具） |
| FINRA short interest / short volume | FINRA Terms：限制再分发与商业数据库使用，含禁建库/批量抓取/ML 使用表述 | △ 内部 vintage 已在做 | △ 须法务确认生产信号使用界线 | ✗ | **Amber**（法务清单首项） |
| Nasdaq Symbol Directory | Nasdaq 版权声明：个人非商业一份 | △ 内部对账快照 | △ 不作生产源、只作对账 | ✗ | **Amber** |
| CUSIP 映射表（自建） | CUSIP 为专有标识体系 | ✓ 内部 join | ✓ 内部使用 | △ 再分发映射表须确认 | **Amber**（内部 green） |
| DoltHub earnings 快照 | Licence 未核实，上游疑 Zacks | △ 研究/覆盖审计 | ✗ 法务定性前 | ✗ | **Amber→Red**（生产按 Red） |
| defeatbeta（transcripts/news/价格） | 卡标 ODC-By vs Yahoo 研究教育条款冲突 | △ 研究验证 | ✗ 法务定性或采购替代前 | ✗ | **Red（生产）** |
| FNSPID / Brianferrell787 / Benzinga 6000 | CC BY-NC / gated 非商用 / 无 licence | △ 研究验证 | ✗ | ✗ | **Red（生产）** |
| StockTwits NYU / Arctic Shift Reddit | 平台条款限制自动化采集与商用，学术集权利未核实 | △ 研究验证 | ✗ | ✗ | **Red（生产）** |
| SAMPOQ 供应链 / KPSS 专利匹配 | CC BY 4.0 / 无 licence 学术发布 | △ 种子/校验 | △ SAMPOQ 署名可用但历史前视问题独立存在；KPSS ✗ | △ | **Amber/Red** |
| Yahoo/Stooq/HF 转存价格、Alpha Vantage/FMP 个人版 | 个人/非商业，禁自动化建库或再分发 | △ 原型 | ✗ | ✗ | **Red（正式面板）** |
| Tiingo Commercial / Alpaca / Databento / ThetaData（现有） | 付费内部用，禁再分发；档位决定商用范围 | ✓ | △ 核现有合同档位（尤其 ThetaData 个人档 vs 商用档） | ✗ | **Amber**（核合同后转 Green） |
| Sharadar/EODHD/Massive 商业版、Norgate、ORTEX/S3、FactSet/I/B/E/S、ORATS | 商业合同，内部信号使用 | ✓ | ✓（合同范围内） | ✗（Norgate 停订删库、导出受限） | **Green（合同内）** |
| 已有语料（research/expert/news/Benzinga） | 供应商授权范围待确认 | ✓ 现行使用 | △ 确认授权含生产交易信号与模型打分 | ✗ | **Amber**（法务清单） |
| WRDS 衍生 link 表、CRSP/Compustat/OptionMetrics 转存集 | 无授权即侵权 | ✗ | ✗ | ✗ | **Red（避开）** |

法务清单（按阻塞程度排序，data team 到位前先送审）：(1) FINRA 数据生产信号使用；(2) 已有语料与 Benzinga 授权范围（生产/打分/训练）；(3) defeatbeta 与 DoltHub 定性（决定 transcripts/预期两条腿是采购还是可用）；(4) ThetaData/Databento 现有档位商用范围；(5) CUSIP 映射内部使用确认；(6) Nasdaq Directory 内部快照。

---

## 6. 分阶段落地与验收

### 阶段 A：234 只（现在，零采购）

目标：环路跑通、口径定死、时间敏感积累启动。数据动作：

1. ZipLime 全套 pin revision 拉快照自存（基本面/13F/insider/8-K/earnings/security-master/industry），与 EDGAR/Valuein 抽 100 家对账。
2. Security master v1：234 只的 issuer/security/listing 三层 + ticker 区间 + FIGI/CIK/CUSIP 映射；别名表 v1 + 500–1,000 篇金标标注启动。
3. PV 面板：Databento/Tiingo 原型口径落库三列价格 + 公司行动表；复权/退市处理规则写死并用种子因子回放验证量级。
4. **时间敏感三件套立刻启动**（不等 data team）：预期 consensus 周频快照、FINRA vintage cron 化、ZipLime revision pin + 对账；附带 ATS slug 表与社交聚合落盘。
5. 语料五项审计 + 双时钟定版；覆盖矩阵 v1（234 只分母）。
6. OSAP 种子/安慰剂接 evaluator；DoltHub 覆盖审计（只审计不进生产）；defeatbeta 尾部 transcripts 可行性验证（研究隔离区）。

验收（全部满足才扩围）：种子因子 IC 量级与文献一致；时间旅行/标签打乱测试通过；随机 DSL 入围率 <1%；实体解析金标 precision ≥0.95/recall ≥0.90（大盘英文）；234 只覆盖矩阵地基层 100%、强制申报层 ≥95%；预期/FINRA 快照连续 4 周无断档；licence 字段 lineage 上线、生产模式过滤 red 字段的测试通过。

### 阶段 B：2,734 只（234 + 2,500，data team 到位后）

采购决策点（按序）：价格面板 Sharadar 商业询价 vs EODHD 商业版二选一（退市抽样审计写进采购验收：Form 25 样本命中率、delisting return 处理、改名 ticker 连续性）；Norgate Platinum $630/年（指数成分特征+审计对照，注意 Windows updater 与停订删库条款）；ORTEX 试用评估 bulk 价（borrow 过渡转正式）；预期层按 DoltHub 法务结论决定 Estimize/Zacks 询价或继续自建积累。

数据动作：security master 扩至 2,734 只全集（含历史退市成员）；基本面/13F/insider/8-K 全量入 silver；13D/G 解析上线；short 特征正式化（法务结论后）；期权衍生特征用已有 ThetaData 验证后决定 ORATS；供应链图自抽 v1；另类事件源（USAspending/ClinicalTrials/openFDA/WARN）接入；fundamental 系统 service credential 落地、无人值守同步。

验收：2,734 只覆盖矩阵达 §1.5 目标形态；退市样本价格命中率与退市收益处理审计报告；PIT 截面重建测试（随机抽 12 个历史周，成分与当时上市状态一致）；流动性分层用真实 ADV/价差分布校准冻结，三档 AUM 容量曲线交付；borrow 成本模型从假设分层切换到真实 fee 或明示仍为假设；文本尾部覆盖率单独报告（2,734 只中 research/expert/transcript 非缺失率），不与头部混算。

### 阶段 C：全市场（L2 约 5,500 家公司研究截面）

数据动作：universe 扩至 L2 全集，L3 可交易子集按冻结分层周频 PIT 生成；ADR/REIT/BDC/MLP/ex-SPAC 分组覆盖与 IC 分解常态化；新闻生产 feed 与 transcripts 授权源按阶段 B 验证结论采购或明确放弃；预期/borrow 机构源（FactSet/I/B/E/S、S3）按边际贡献证据决定；期权衍生特征扩至全部有期权上市标的。

验收：全市场覆盖矩阵 + 分组（流动性层 × 结构类型）IC/成本分解；paper ≥3 个月（architecture-v1.md 上线门）期间数据管线零人工干预周数、修订报警处理记录；容量曲线与真实成交滑点对账；任一信号家族下线/供应商停更的退路演练（ZipLime 停更→EDGAR 自采、价格源切换、FINRA 条款变化→borrow 供应商替代）。

### 成本量级汇总 [公开价/询价量级，签约前复核]

| 阶段 | 新增年成本量级 | 构成 |
|---|---|---|
| A（234 只） | 约 $0–1K/年 | ZipLime/EDGAR/FINRA/OSAP 免费；Tiingo Commercial $50/mo 或预期快照 API 个人层 $19–99/mo 为可选原型开支；已有 Databento/ThetaData/Benzinga 为沉没订阅 |
| B（2,734 只） | 约 $6K–15K/年量级 [估计] | EODHD 商业版 $399–499/mo（约 $4.8K–6K/年）或 Sharadar 商业询价（未知，预算按同量级预留）；Norgate $630/年；ORTEX 平台 $49–149/mo 起、bulk 询价后上修 |
| C（全市场+机构源） | 视触发条件 $25K–150K+/年 | FactSet/I/B/E/S $25K–100K+/年、S3 机构询价、生产新闻/transcripts feed 询价、ORATS/OptionMetrics；只在边际贡献验证后触发，不预付 |

对照：WRDS 学术价 CRSP 约 $48K/年 + Compustat 约 $73K/年 + I/B/E/S 约 $27K/年 [data-sources.md]——本方案用 SEC 官方层 + ZipLime 替代其中大部分，省下的预算只花在真正买不到的三块（survivorship-free 价格、borrow、预期 PIT 历史）。

---

## 7. 风险与未决问题

1. **ZipLime 单一维护者**：pin revision + 自存快照 + recipe 复现 + EDGAR 退路已设计；残余风险是标准化口径无人维护时与 EDGAR 抽查的对账人力成本。触发自建引擎的信号：连续两周 revision 异常或对账差异率超阈值。
2. **AUM 量级未定**：直接决定 L3 边界与 T3/T4 是否可交易。数据层已按三档预计算，不阻塞阶段 A/B，但阶段 B 验收前需要答案。
3. **多空 vs 多头倾斜未定**：决定 borrow 采购时点与空头门槛严格程度。过渡方案（代理+假设 fee）只够研究，不够 paper 终审。
4. **语料回填方式未知**：五项审计完成前文本历史 IC 全部探索性；若审计结论为条件收录，文本信号历史窗大幅缩短，系统重心进一步移向强制申报层——这是可接受的降级路径，提前说清。
5. **Licence 法务结论**：FINRA、defeatbeta、DoltHub、已有语料授权四项结论会改变 §2.6–2.10 的采购触发与时点；法务清单已排序，结论前相关特征保持 amber/red 隔离。
6. **基本面历史锚**：XBRL 时代约 2010 年后为基本面因子可用窗；更长回测只能用 PV/13F（2013+）/insider（2006+）分家族标注样本窗，evaluator 报告禁止跨家族拼历史长度比 Sharpe。
7. **供应商价格与覆盖宣称**：Sharadar 退市 99%、ORTEX PIT、S3 PIT、EODHD 商业价口径（$399 vs $499）均为厂商宣称/二手汇总，采购验收须含抽样审计条款，审计不过不签年约。

---

## 来源

本目录调研（2026-12-24）：survey-synthesis.md、survey-hf-structured.md、survey-github.md、survey-pv-data.md、survey-text-alt.md、data-sources.md、open-data-hf-github.md、research-02-data.md、architecture-v1.md；FINRA 实测落库 data/finra/（manifest.jsonl，2026-11-30 期 22,555 symbol）。

新增核查（2026-12-24 检索，数字为页面自报/二手计数，引用处已标注）：

- Universe 计数：https://bebop.ai/statistics/how-many-public-companies-are-in-the-us （Symbol Directory 计数约 5,450 家、SEC ticker 文件 8,023 家）；https://www.sec.gov/data-research/statistics-data-visualizations/reporting-issuers （SEC reporting issuers 统计）
- Nasdaq Symbol Directory：https://xfinlink.com/blog/list-of-all-us-stock-tickers （13,155 行、2026-09-04）；https://www.natural.inc/open-financial-data/sources/public-markets/nasdaq-trader-symbol-directory/ （licence 与端点）
- SEC EDGAR API 与 company_tickers：https://developer.stockfit.io/blog/sec-edgar-api-python （10 req/s、User-Agent、10,358 行）
- FINRA short interest/volume：https://www.finra.org/finra-data/browse-catalog/short-sale-volume ；https://www.natural.inc/open-financial-data/sources/public-markets/finra-reg-sho-daily-short-volume/ （条款审计）
- OpenFIGI：https://www.openfigi.com/api/documentation （rate limits、不返回 CUSIP）
- 期权数据价格：https://agenttrading.ai/historical-options-data ；https://optionsstack.com/compare/options-data-apis/ ；https://orats.com/compare/orats-vs-thetadata （ORATS/ThetaData/Massive 公开价汇总，2026 年页面）
