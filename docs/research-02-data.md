# 数据架构：文本重语料的横截面策略

> 研究日期 2026-12-24。前提：已有语料 766,297 docs / 17.5B chars / 5.6B tokens（News 479,042 = 62.5%；Research report 166,277 = 21.7%；Expert call 57,515 = 7.5%；Email+OneNote 47,032 = 6.1%；Earnings call 7,664 = 1.0%；SEC filing 6,159 = 0.8%，13F 5,494 + Form 4 665）。Company 字段完整率约 50%，Summary 约 3%，Tag 约 0；无 canonical entity resolution（NVIDIA/英伟达/NVDA 并存，GICS 英文与中文行业分类并存）；publish 与 ingest 时间大幅背离（2024–2026 文档 2026-08 才首次 ingest），无 PIT 保证；research usable body 仅 9.3%；duplicates 9.2%。平均每 doc 约 7,308 tokens / 22,837 chars——这是长文档语料，不是标题流。
>
> 证据分级：**[已确立]** 多次复现/经典文献；**[厂商宣称]** 供应商自述，未独立验证；**[薄弱]** 单一样本/营销页/二手转述。所有供应商价格与覆盖数字须签约前向厂商核实。

## 0. 核心结论

1. **这套语料的 alpha 形态是"研究信号"，不是新闻情绪。** 62.5% news + 21.7% research + 7.5% expert call，earnings call 只有 1%。和 RavenPack 那种毫秒级新闻流不同，你的语料是分析师/专家/内部研究文档——信号衰减以周计，正好匹配一周持仓。设计重心应放在 research/expert/email 的结构化抽取，news 做事件与新颖度层。
2. **available_at 必须拆成两个时钟**：`market_available_at`（市场何时可知 ≈ publish + 渠道延迟）和 `corpus_available_at`（你的语料何时收录 ≈ ingest）。回测用哪个，取决于收录是否无条件——这是全系统最贵的一个假设，必须审计后才能定（§1.3）。
3. **实体解析是第一道工程关，不是模型问题。** Company 字段 50% 完整意味着一半文档挂不到股票上。级联流水线（词典/别名表 → 候选生成 → LLM 只裁决歧义）可达 F1 0.92–0.96 量级 [薄弱：单一厂商 benchmark，100 篇文章]，且成本远低于全量 LLM 读 5.6B tokens。
4. **结构化面板数据一样都不能少**：收益、退市收益、股本/市值、公司行动、借券费——文本信号没有面板就无法评估、无法定仓、无法算成本。CRSP 是学术金标准但机构限定；Compustat 必须买 PIT/Snapshot 版，标准版是重述数据 [已确立]。
5. **历史文本分数永远带污染嫌疑**：用今天的 LLM 给历史文档打分，模型记忆里有结局。匿名对照 + cutoff 后样本 + 前向积累，三件套缺一不可。

---

## 1. PIT / 双时态设计（文本语料版）

### 1.1 基本模型

每条记录两个时间：**valid/event time**（事情何时发生/文档描述的期间）与 **knowledge time**（何时可知）。双时态（bitemporal）即两者都存，修订只追加不覆盖；as-of 查询 = `available_at <= t_decision` 中取最新版。这是 PIT 的标准定义，多处一致（https://infotrie.com/blog/look-ahead-bias-point-in-time-data ；https://www.alphanova.tech/blog/point-in-time-data-python ）。

对文本语料，每 doc 至少存：

```
doc_id, source_id, source_doc_id（源端原始ID）
event_time          -- 事件发生/会议时间/财季末
publish_at          -- 源端发布时间（带时区，精确到秒；只有日期的标精度位）
market_available_at -- publish_at + 渠道延迟（见1.2）
ingested_at         -- 你的系统首次收录时间
revision_id         -- 更正稿/更新版序号，旧版保留
content_hash        -- 去重与版本识别
embargo_until       -- 专家电话会/研究报告的禁运期（如有）
```

查询语义写死：决策时刻 t 可见集合 = `{doc : market_available_at <= t}`（或经审计后用 corpus 时钟，见 1.3），同事件多版本取 revision 最大者。**禁止 update in place**；更正稿是新行。

### 1.2 market_available_at 按文档类型定

| 类型 | publish_at 语义 | 渠道延迟 | 陷阱 |
|---|---|---|---|
| News | 通讯社发出时刻 | 秒~分钟；盘中新闻用当日收盘回测 = 前视 | 同一事件多源转载（9.2% duplicates）；更正稿覆盖原文 |
| Research report | 分析师发布时刻 | 客户分发通常即时；但你的收录渠道（AlphaSense/AlphaPai 等）可能有延迟 | 报告日期只有日期无时刻时，保守按次日开盘可用；usable body 仅 9.3% 说明多数只有摘要/元数据——信号只能来自标题/评级/目标价层 |
| Expert call | 通话时刻 | 逐字稿交付常滞后数小时~数日；部分有 embargo | 专家身份与利益冲突；同一专家多场次相关性 |
| Earnings call | 会议开始时刻 | 盘后会议次日才可交易；逐字稿供应商延迟 | prepared remarks 与 Q&A 分开存 |
| Email / OneNote | 内部记录时刻 | 内部信息——**不是市场信息** | 这是你的私有研究记录：信号是"你自己的判断"，回测时它只证明判断质量，且记录选择本身可能事后（只记了对的） |
| 13F | 季末后 45 天内提交 | 以 EDGAR acceptance 时间为准 | 季末快照+45 天延迟，位置可能已平；只披露多头 |
| Form 4 | 交易后 2 个工作日 | acceptance 时间 | 例行 vs 机会型交易信号强度完全不同 |

原则：**available_at = max(publish_at, 渠道交付时刻, embargo_until)**；拿不到精确时刻就保守取整到下一个交易时段，并把精度位存下来供敏感性分析。

### 1.3 回填语料的选择偏差——本语料头号风险

你的语料 2024–2026 年文档 2026-08 才首次 ingest。这有两种可能，后果完全不同：

- **无条件全量回填**：供应商档案当时就全量存在，你只是晚买/晚导。此时 market_available_at ≈ publish_at 成立，回测合法（模型污染问题另算，§3.3）。
- **条件性收录**：回填时按今天的覆盖名单/热门主题/幸存公司筛选，或供应商档案本身只保留了后来重要的内容。此时语料是"用未来信息选过的样本"，任何历史 IC 都虚高，且虚高程度不可测——只能用 corpus_available_at（ingest 时刻）做回测，等于没有历史。

PIT 数据"不能事后购买：已知历史只能当时记录，或来自源端自存档案"（https://infotrie.com/blog/look-ahead-bias-point-in-time-data ）。回填覆盖（backfilled coverage）是教科书级泄漏源：供应商新增公司时带入多年历史，回测就包含了当时不在数据里的公司（https://www.alphanova.tech/blog/point-in-time-data-python ）。

**审计协议（Phase 0 必做，五项）：**

1. **覆盖曲线**：按 publish 年 × source 画 doc 数。若某年覆盖在 ingest 批次边界陡变、或早期年份只剩大公司，提示条件收录。
2. **死者检查**：抽 2024 年已退市/被收购/破产的公司名单，查语料中其退市前文档密度，与同期同规模幸存公司比。死者密度显著低 = 幸存者选择。
3. **外部母体对照**：用外部基准做分母——如 earnings call 应覆盖的公司季数（7,664 篇 ÷ 覆盖公司数 ÷ 季度数）、13F/Form 4 与 EDGAR 全量比。覆盖率随时间/公司规模的梯度就是选择函数的形状。
4. **收录溯源**：向每个 source 确认回填方式：全量档案导出还是按名单/关键词查询导出？查询词/名单是什么、何时定的？拿不到答案的 source，按条件收录处理。
5. **双时钟敏感性**：同一信号分别用 market 时钟和 corpus 时钟回测；两者差距大且无法用渠道延迟解释的，信号降级为"仅前向验证"。

审计结论决定每个 source 的可用历史长度。**Email/OneNote 永远按条件收录处理**（内部记录天然选择性），只做前向积累和判断质量复盘，不进历史回测。

### 1.4 去重与新颖度

9.2% duplicates 只是字面重复；同一事件被多源转载、研报被多渠道分发是语义重复。RavenPack 的做法可借鉴：每条 entity-event 记录带 relevance（0–100，公司在文中多中心）与 novelty（是否首报，ENS=100 为首报，转载为回声），否则一条通讯社稿被 40 家转载会读成 40 个事件 [厂商方法，多处转述一致]（https://adanos.com/insights/blog/ravenpack-alternatives-2026/ ；https://instituteforautomatedresearch.org/wiki/commercial/ravenpack/ ）。你的语料应做：content_hash 精确去重 + 标题/正文 simhash 近重复聚类 + 事件簇 ID，信号聚合时按簇计权不按 doc 计权。

---

## 2. 实体解析（entity resolution）

### 2.1 问题形态

目标不是通用 NER，而是 **tickerization**：从文档抽出提及的上市公司并映射到永久证券 ID。难点：多语言别名（NVIDIA/英伟达/NVDA/辉达）、子公司→母公司（信号算谁的）、同名异物（Apple/苹果/果）、提及角色（主体 vs 顺带提及 vs 竞品对比）、ticker 回收再用、更名/并购后实体延续。

### 2.2 级联流水线（成本与精度兼得）

全量 LLM 读 5.6B tokens 做解析既贵又没必要。级联设计：

1. **证券主数据 + 别名表**：以永久 ID 为主键（PERMNO/FIGI/GVKEY 类），别名表含英文名、中文名、简称、历史名、ticker 历史区间、子公司映射（带生效区间）。别名表是资产，要版本化。
2. **词典/规则匹配**：别名精确匹配 + ticker 正则（带上下文约束，如 $NVDA、NASDAQ: NVDA）。覆盖大部分明确提及，零边际成本。
3. **候选生成 + 嵌入相似**：未匹配提及用嵌入检索别名表 top-k 候选。
4. **LLM 裁决**：只有歧义/低置信提及送 LLM，输入提及上下文 + 候选列表，结构化输出选择 + 置信度 + 角色（subject/mentioned/competitor）。
5. **置信门**：低于阈值的提及不挂载，宁缺毋滥——错误挂载比漏挂载伤信号更重（precision-first）。

Company 字段已有的 50% 是现成弱标签：可做别名表种子和流水线验证集，但先抽查其准确率，不能默认可信。

### 2.3 精度证据 [薄弱，须自建金标]

- vBase 的 tickerization benchmark（100 篇金融文章、多模型共识造金标）：Claude Opus 4.6 precision 0.967 / recall 0.944 / F1 0.956；GPT-5.4 F1 0.924；Gemini 3.1 Pro recall 0.974 但 precision 0.896（错误 82% 是误报）；四个轻量模型集成（≥2/4 同意）F1 0.917，成本远低于旗舰（https://www.vbase.com/blog/llm-tickerization-benchmark/ ）。**注意**：厂商自测、样本小、金标是模型共识而非人工真值，数字只能当量级参考。
- 低资源实体上 LLM 实体链接 micro-F1 可跌多达 25 个百分点 [同行评审，合成 benchmark]（https://journals.plos.org/plosone/article/asset?id=10.1371/journal.pone.0339468.PDF ）——小盘股、中文别名正是低资源区，预期精度低于大盘英文名。
- 商业服务：Kensho Link（S&P Global）把杂乱公司记录匹配到 Capital IQ ID 并返回置信度，可附带 LEI/DUNS/CUSIP6 交叉引用 [厂商宣称，无公开精度]（https://appexchange.salesforce.com/partners/servlet/servlet.FileDownload?file=00P4V00000o3P3DUAU ）。OpenFIGI 免费把 ISIN/CUSIP/ticker 映射到 FIGI，适合做 ID 交叉表而非文本解析（https://www.openfigi.com/api/documentation ）。

**必须自建金标**：按 source × 语言 × 公司规模分层抽 500–1,000 篇人工标注，测 precision/recall/角色准确率，之后每次流水线变更都回归。没有金标的解析精度是口号。

### 2.4 解析结果的存储

每条提及一行：`doc_id, entity_id（永久ID）, mention_text, role, relevance, confidence, resolver_version, resolved_at`。解析器升级 = 新版本行，旧行保留——否则历史信号被新解析器静默改写，又一种回填。信号聚合只用 relevance 高、role=subject 的提及起步。

---

## 3. 文本 → 信号流水线

### 3.1 结构化打分，落表为字段

文本不直接进策略；离线批量打分、落表为普通字段（带 `model_id, prompt_version, schema_version, scored_at, doc_revision_id`），策略层只引用字段。好处：可缓存、可审计、可复现，评估器不依赖在线推理。

按文档类型设计 schema（示例，分数须附证据片段引用，无证据作废）：

- **Research report**：评级方向、目标价变化、盈利预测修正方向、核心论点标签（需求/定价/成本/竞争）、与一致预期分歧度。usable body 仅 9.3% 时，先只抽元数据层（评级/目标价/标题），正文信号等覆盖改善。
- **Expert call**：需求方向、订单/库存/价格信号、专家类型与可信度标记、与上次同主题通话的变化。
- **Earnings call**：指引方向、不确定性、capex 意图、Q&A 回避度、与上季文本差分。
- **News**：事件类型、方向、新颖度（簇内首报才计）、相关性。
- **Email/OneNote**：自己的判断方向/强度/理由标签——只做前向。

### 3.2 缓存与版本纪律

- 缓存键 = hash(doc 内容版本 + prompt 版本 + schema 版本 + model 快照)。命中即复用，绝不重打。
- **模型升级 = 新字段版本，历史分数不回溯重打。** 用新模型重打历史等于用新模型的记忆重写过去。
- 温度 0、固定模型快照；同一文档双模型/双 prompt 打分，相关性 <0.6 的维度禁用（一致性审计）。
- 成本量级：全语料 5.6B tokens 若全量过旗舰模型，按输入 $8/百万 tokens 计约 $44,800 一遍（仅输入，不含输出与重试）——但级联设计下只有歧义解析和入选文档的打分需要旗舰，实际应低一个数量级。先按 source 分层抽样打分验证信号，再决定全量。

### 3.3 匿名化与污染控制 [已确立方向，量级有争议]

用今天的 LLM 给历史文档打分，模型可能"记得"结局。Glasserman–Lin（2023）发现训练窗内匿名化标题（去掉公司标识）反而跑赢原标题——公司先验知识的"分心效应"大于 look-ahead 效应；样本外匿名化仍可能有用（https://arxiv.org/html/2309.17322 ）。Lopez-Lira–Tang 的设计原则是只用模型知识截止日**之后**的新闻做样本外证据。后续工作提示匿名化可被模型从上下文反推、且会损失有用信息，掩码不是万能解（https://rillor.com/insights/look-ahead-bias-in-llm-backtests ）。

落地三件套：
1. **匿名孪生**：每类信号同时产出原名版与匿名版分数，IC 差异常大 = 污染/分心警报。
2. **Cutoff 分段**：记录每个打分模型的知识截止日（厂商声明 + 6 个月保守缓冲），截止日前的历史分数只作探索，终审看截止日后样本。
3. **前向积累**：从现在起每日落表打分，paper trading 是最终裁判。历史再干净也替代不了。

### 3.4 聚合到横截面字段

doc 级分数 → 公司 × 周字段：按事件簇去重后，以 relevance × novelty × source 可信度加权，衰减窗与一周持仓匹配（信号半衰期须 ≥ 调仓间隔）。聚合规则本身是策略参数，进试验账本计数，不许事后挑。

---

## 4. 仍需的结构化面板数据与供应商

文本语料解决"信号"，面板解决"评估、定仓、成本、风控"。缺一不可：

| 数据 | 用途 | PIT 要点 |
|---|---|---|
| 未复权价 + 复权因子 + 总收益 | 收益计算、特征价格层 | 复权价用未来拆股/分红回算，只能算收益不能当历史价格层特征 |
| 退市收益与退市原因 | 组合清算、幸存者偏差防线 | 缺失时按退市代码 haircut（如绩效型 −30% 量级）并做敏感性 [已确立] |
| 股本/市值/ADV/换手 | 规模中性、容量、成本模型 | 市值 = 当时未复权价 × 当时股本；用今日股本回溯泄漏回购/增发 |
| 公司行动 | 拆股/分红/并购对价 | 公告/除权/生效三日分开 |
| 指数成分历史 | 股票池 PIT | 用今天成分回测过去 = 幸存者偏差 |
| 基本面（PIT 版） | 价值/质量归因、暴露控制 | 标准 Compustat 是重述数据；PIT/Snapshot 才是当时所见 [已确立，见下] |
| 分析师预期/修正 | 修正因子、与研报信号对照 | 预期快照带 as-of；陈旧预测剔除规则写死 |
| 借券费/可借量/利用率 | 空头成本、禁空名单、拥挤 | 费率既是成本也是信号，两处都计 |
| 风险因子（FF5+动量等） | 暴露归因 | 免费学术版够用起步 |

**供应商（PIT 质量分级，价格须核实）：**

- **CRSP**：美股价格/收益/退市的学术金标准，PERMNO 永久 ID，退市收益编码在内；机构限定，无个人档（https://github.com/ihsieh31/traders/blob/HEAD/docs/DELISTED_DATA_SOURCES_REPORT.md ）。有机构通道就用它做收益真值。
- **Compustat**：标准年/季文件会被持续重新标准化、历史被改写；Snapshot/PIT 产品保留当时版本。Lyle–Siano–Yohn 发现标准化使报告盈利符号翻转约 14%、年应计符号翻转约 8%（https://business.columbia.edu/sites/default/files-efs/imce-uploads/ADP/Fall%202024/Lyle%20Siano%20Yohn%202024.pdf ）。**买 PIT 版是购买决策，不是默认。**
- **I/B/E/S**：预期/评级标准源；注意其历史下载间差异非随机（Ljungqvist–Malloy–Marston：相邻下载 1.6%–21.7% 观测不同），须存每次交付 vintage。
- **LSEG/Refinitiv、Bloomberg、FactSet**：机构层，覆盖+预期+持仓+公司行动齐全，有 as-of 字段；贵，且贵不等于 PIT——逐字段确认。
- **Sharadar（Nasdaq Data Link）**：含退市股（约 12,000 只，1998 起）、permaticker 永久键、退市原因 [二手汇总，须核实]。
- **Polygon（现 Massive）/ Tiingo / EODHD / Norgate**：个人/小团队档。Polygon 含退市 ticker 但须自己构造 PIT 股票池；Tiingo 有 permaTicker 与退市名单；Norgate 明确主打无幸存者偏差 EOD + 历史指数成分。共同短板：基本面非 PIT、深度/许可条款须逐项核（https://thequant.space/guides/market-data-vendors/ ；https://algodrill.app/survivorship-bias ）。幸存者偏差对美股多头回测的年化虚高量级约 1–4%，小盘更大 [多源一致]。
- **借券**：S3 Partners（2015 起、日更、宣称 PIT、含 offer/bid/last 费率与利用率）（https://aws.amazon.com/marketplace/pp/prodview-gau2ek656qhwc ）；IHS Markit/S&P Global Securities Finance（2006 起日频，学术常用，非学术价格高）（https://onlinelibrary.wiley.com/doi/10.1111/1911-3846.13073 ）。FINRA 官方 short interest 双周公布、滞后约 8 个工作日，只能做慢信号/校验。
- **SEC EDGAR**：免费 as-filed 基本面与 filing 时间戳，是 PIT 基本面的廉价自建路线；标准化要自己做。
- **RavenPack**：若想买现成新闻分析层（entity-event 行、relevance/novelty/sentiment、宣称 20+ 年 PIT 档案），它是品类标杆；但卖的是分析结果不是语料原文，价格不公开，PIT 宣称须在合同里落到修订政策条款 [厂商宣称]（https://adanos.com/insights/blog/ravenpack-alternatives-2026/ ）。

**建议组合（起步）**：收益/股票池用 CRSP（有通道）或 Sharadar/Norgate+Polygon 拼装并自建 PIT 层；基本面 EDGAR 自建或 Compustat PIT；预期 I/B/E/S 或 LSEG；借券 S3。所有供应商交付按 vintage 存档，永不覆盖。

---

## 5. 落地顺序

1. **审计先行（1–2 周）**：§1.3 五项审计 + Company 字段准确率抽查 + 各 source 时间戳精度盘点。产出：每 source 的可用时钟与可用历史。
2. **实体解析 v1**：证券主数据+别名表（含中文名）、词典匹配、金标集 500–1,000 篇、LLM 裁决歧义。验收：金标 precision ≥0.95、recall ≥0.90（大盘英文名），中文/小盘单独报。
3. **面板层**：收益/退市/市值/借券接通，PIT 股票池，成本模型。没有这一层，任何 IC 数字都不许汇报。
4. **打分流水线 v1**：只选一个信号家族（如 expert call 需求方向或研报修正）抽样打分 + 匿名孪生，过 evaluator 再扩。
5. **前向积累从第一天开始**：每日新文档解析+打分落表，与历史回测并行，paper 样本越早攒越值钱。

## 6. 证据薄弱处与未决问题

- tickerization 精度数字来自厂商自测小样本（100 篇、模型共识金标）；中文别名/小盘股精度无公开可信数字——靠自建金标。
- RavenPack/S3 的 PIT 宣称是厂商自述；修订政策、档案起始日、回填方式须合同核实。
- 供应商价格/覆盖多为二手汇总（2026 年检索），签约前逐项核。
- 语料各 source 的回填方式未知——§1.3 审计完成前，历史 IC 一律按"探索性"标注。
- research usable body 9.3% 的成因（授权限制/解析失败/只有摘要）未明，决定研报信号能做到哪一层。

## Sources

- PIT/双时态：https://infotrie.com/blog/look-ahead-bias-point-in-time-data ；https://www.alphanova.tech/blog/point-in-time-data-python
- Tickerization benchmark：https://www.vbase.com/blog/llm-tickerization-benchmark/
- 低资源实体链接：https://journals.plos.org/plosone/article/asset?id=10.1371/journal.pone.0339468.PDF
- Kensho Link：https://appexchange.salesforce.com/partners/servlet/servlet.FileDownload?file=00P4V00000o3P3DUAU
- OpenFIGI：https://www.openfigi.com/api/documentation
- Glasserman–Lin 匿名化：https://arxiv.org/html/2309.17322
- LLM 回测 look-ahead 综述：https://rillor.com/insights/look-ahead-bias-in-llm-backtests
- RavenPack 结构与字段：https://adanos.com/insights/blog/ravenpack-alternatives-2026/ ；https://instituteforautomatedresearch.org/wiki/commercial/ravenpack/
- 退市/供应商对照：https://github.com/ihsieh31/traders/blob/HEAD/docs/DELISTED_DATA_SOURCES_REPORT.md ；https://thequant.space/guides/market-data-vendors/ ；https://algodrill.app/survivorship-bias
- Compustat 重新标准化：https://business.columbia.edu/sites/default/files-efs/imce-uploads/ADP/Fall%202024/Lyle%20Siano%20Yohn%202024.pdf
- S3 借券数据：https://aws.amazon.com/marketplace/pp/prodview-gau2ek656qhwc
- Markit 借券学术使用：https://onlinelibrary.wiley.com/doi/10.1111/1911-3846.13073
