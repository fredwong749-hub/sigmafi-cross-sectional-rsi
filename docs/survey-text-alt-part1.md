# 美股文本与另类数据公开集普查（HF / GitHub）

日期：2026-12-24。范围：新闻、earnings transcripts、SEC filings、分析师/预期、expert calls、社交情绪、13F/activist/insider、专利、供应链、招聘、信用卡/消费等另类数据。未下载大文件；URL 均来自搜索结果；未核实项在各分报告末尾单列。

已有语料基线：766,297 docs / 5.6B tokens（news 479K、research reports 166K、expert calls 57.5K、email/OneNote 47K、earnings calls 7.7K、13F/Form4 6.2K），覆盖偏头部；目标池约 2,734 只，周频调仓 / 5 日持有。

## 执行摘要

**能补尾部股票覆盖的，只有官方强制申报源和一家 licence 有坑的 transcripts 集；其余公开集与已有语料同为头部偏向，重复多于互补。**

1. **SEC filings 是最大增量（A 级）**：已有语料 filings 仅 13F/Form4 共 6.2K，全 filer 申报天然覆盖尾部且 licence 干净。ZipLime/sec-8k-events（1.76M 篇 8-K、item 级分解、秒级 knowledge_date，PIT 设计最佳）+ BeanCounter（1996–2023 全 form 全文 159B tokens、ODC-By）拼成 8-K 事件文本层；PleIAs/SEC 或 eloukas/edgar-corpus 二选一补 10-K（须回补 filing date）。SEC 官方 13F Data Sets（2013Q2 起）+ Insider Transactions（2006 起）public domain，PIT 按 filing date 重建；13D/G 无官方 bulk，用 EdgarTools/Equibles 自建解析。
2. **defeatbeta/yahoo-finance-data 是唯一真覆盖尾部的 transcripts 源（B 级）**：约 243K calls / 6,511 tickers、活跃更新，远超目标池；但卡内声明 Yahoo 数据仅供研究教育，商用生产须法务定性；日期仅日级。头部 transcripts 集（kurry/glopardo/STRUX 等）全 S&P 500 向，与已有 7.7K calls 重复。
3. **新闻公开集全线 B 级**：FNSPID（15.7M、4,775 家、1999–2023，CC BY-NC、已停维护）、Benzinga headline 集（停更无 licence）、Brianferrell787 聚合（57.1M 行 gated 非商用）。只够验证尾部新闻 IC，生产须采购 feed。无合法 Polygon news 公开镜像。
4. **预期修正无免费 PIT 历史**：FMP/Finnhub 只给当前 consensus，必须从现在起自建周频快照；DoltHub earnings 日频快照表是唯一例外（licence 未核实）。Estimize 众包预期维度独特但付费。guidance 无大规模标注集，用 8-K 2.02 EX-99.1 + prepared remarks 自建抽取。
5. **expert calls / sell-side 全文无合法公开集**：AlphaSense/Tegus/GLG 均付费。已有 166K reports + 57.5K expert calls 本身是壁垒，尾部只能采购补。
6. **社交情绪有一个真新维度**：StockTwits NYU 全量集（2008–2022、秒级+cashtag）评 A-（licence 未核实、止于 2022）；Reddit 归档无 ticker 标注评 B；Twitter sentiment 小集仅训分类器评 C。
7. **另类数据真正互补的只有四类**：经济链接图传播（供应链，须用自有 10-K 逐年自抽，SAMPOQ 现成集只能当种子/校验）、政府合同中标（USAspending）、临床试验状态迁移（ClinicalTrials.gov）、运营量自采（ATS 招聘/app 排名/WARN，今天开始积累才有历史）。信用卡/流量/卫星/客流无免费公司级面板，HF 上信用卡集全是合成数据，别找。专利是季度慢因子，KPSS 价值字段含股价反应泄漏、禁用作特征。

## 接入顺序建议

1. SEC 层先行：ZipLime 索引 + BeanCounter 历史全文按目标池 CIK 过滤 + EDGAR 增量；13F/insider 官方 bulk 回填 + CUSIP/CIK 映射。
2. 立刻开始前向快照：预期 consensus、社交聚合、ATS 招聘、Apple 榜单——不快照就没有历史，这是时间敏感项。
3. defeatbeta 尾部 transcripts 可行性验证与法务定性并行。
4. 供应链图自抽（传播信号）+ USAspending/ClinicalTrials/openFDA 官方事件源，共用实体解析词典。
5. 新闻公开集只验证尾部 IC，有效再采购；Estimize/AlphaSense 询价后置。

## 分级总表（精选）

| 级 | 数据集 | 补什么 |
|---|---|---|
| A | ZipLime/sec-8k-events、BeanCounter、SEC 13F/Insider 官方集、USAspending、ClinicalTrials.gov、WARN Index | 尾部事件文本、持仓/insider、合同/临床事件 |
| A- | StockTwits NYU、DoltHub earnings 快照、13D/G 自建解析 | 社交情绪、预期修正、activist |
| B | defeatbeta transcripts/news、FNSPID、Brianferrell787、Reddit 归档、SAMPOQ、专利集、Estimize | 验证用，licence/时效有坑 |
| C | HF 合成信用卡集、无 licence 转存、Twitter sentiment 小集、合成 expert/sell-side 集 | 避开 |

---
# 美股文本数据普查：新闻 / Earnings Call Transcripts / SEC Filings 全文

> 调研日期：2026-12-24。方法：web search/fetch 核实数据集卡与论文/仓库说明，未下载大文件。URL 均来自搜索结果原文。数字为数据集卡/论文自报，未独立抽样复核的标注「未核实」。
>
> 背景锚点：已有语料 766K docs（news 479K、research reports 166K、expert calls 57.5K、email/OneNote 47K、earnings calls 7.7K、13F/Form4 6.2K），偏头部大盘股；目标扩到约 2,734 只股票、周频 cross-sectional。
>
> 分级定义：**A 现在可用**＝licence 干净（可商用/内部策略）且 PIT（point-in-time）可用；**B 研究可用有坑**＝覆盖有价值但 licence 非商用、来源不明、时间戳/标注有缺陷或已停更，只能做研究验证、不能直接进生产；**C 避开**＝来源明显侵权再分发、无 licence、或与已有语料高度重复且无增量。

## 结论先行（对尾部覆盖的判断）

1. **真正能补尾部的只有两类：SEC filings（全 filer 天然覆盖尾部）和 defeatbeta 的 transcripts/news（6,511 tickers）**。其余公开 transcripts 集（glopardo、kurry、STRUX、Motley Fool Kaggle）全部是 S&P 500 / large-cap，与已有头部偏向同构，补不了尾部，只能补头部历史深度。
2. **新闻类公开集量级大但 licence 全线非商用**：FNSPID（15.7M、4,775 家）与 Benzinga 6000-stocks 是尾部新闻覆盖最好的两个，但都是第三方版权文本的再分发，CC/无 licence 标签覆盖不了原文权利。研究可用，生产需另购 Benzinga/Polygon/Massive 等授权 feed——公开镜像里**没有**合法的 Polygon news 全量镜像（见 §1.5）。
3. **SEC 是唯一 A 级主力**：PleIAs/SEC（10-K 全文 CC0）、BeanCounter（全 form、ODC-By、含 acceptance time）、ZipLime/sec-8k-events（8-K 秒级 knowledge_date + item 分解）三者组合，基本可自建尾部全覆盖的 filings 文本层，且可增量更新（EDGAR 官方 API）。已有语料里 filings 只有 13F/Form4 6.2K，这是最大增量。
4. **时间戳精度决定周频可用性**：filings 类多数只有 filing date（日级）甚至只有 year——周频策略若用 filing_date 当 knowledge date，盘后 filing 会系统性前视半天到一天。ZipLime 是唯一把 acceptance 秒级时间 + 17:30 ET 顺延规则做对的公开集；其余 SEC 集须用 EDGAR submissions API 的 `acceptanceDateTime` 自行回补（注意其时区字段有坑，见 §3.6）。
5. **guidance 抽取没有现成大规模标注集**：公开的只有玩具级（13 篇手标、167 篇 XBRL 配对）。guidance 因子须自建抽取管线，原料用 8-K Item 2.02 EX-99.1 + transcripts prepared remarks。

---

## 1. 新闻（带 ticker / 时间戳）

### 1.1 FNSPID — B（研究可用有坑：licence 非商用 + 停更）

- URL：https://huggingface.co/datasets/Zihan1004/FNSPID ；代码：https://github.com/Zdong104/FNSPID_Financial_News_Dataset
- 覆盖：15.7M 新闻记录 + 29.7M 日频价格，4,775 家公司（论文称 S&P 500 公司，实为历史成分/相关大盘——4,775 远超任一时点 500 家，应为历年成分并集，未核实构成），1999–2023。来源 Nasdaq.com、Bloomberg、Reuters、Benzinga、Lenta 等 4+ 站点（各来源说法不一，未核实）。
- 时间戳：带 timestamp（Eastern Time，分钟级宣称，未核实逐条精度）；`All_external.csv` 多为 headline-only、Article 为空，全文主要在 Nasdaq 子集。
- ticker 标注：官方标注（按股票页抓取，symbol 字段），质量中上；多 ticker 新闻如何展开未核实，疑为单 ticker 行展开，有重复计数风险。
- licence：HF 卡 CC BY-NC 4.0，卡内明示商业使用禁止、需作者授权；GitHub 2025-07-24 追加「停止维护、商用与研究权利全部释放」——但这释放不了 Nasdaq/Benzinga 原文版权。**商用不可靠，研究可用。**
- 更新：静态快照（2024 发布，2025-07 停维护），2024 年后无数据。
- 与已有语料关系：与已有 news 479K 大概率重叠于头部；增量在 1999–2023 长历史 + 尾部 ticker 的 headline 覆盖。适合做新闻因子长回测验证，不适合做生产语料。

### 1.2 Brianferrell787/financial-news-multisource — B（聚合集，licence 门控非商用）

- URL：https://huggingface.co/datasets/Brianferrell787/financial-news-multisource
- 覆盖：57.1M 行、24 个公开子集统一 schema（`date`/`text`/`extra_fields`），1990–2025。含 FNSPID、Benzinga 6000-stocks、Bloomberg/Reuters、NYT、All the News 2、Yahoo Finance、CNBC、Reddit、Wikinews 等。
- 时间戳：设计上最讲究——分钟级转 UTC ISO8601；日级置午夜 UTC 并在 `extra_fields` 保留 trading-date anchor（next NYSE trading date policy 防前视）；部分子集时间戳为推导/回退值（卡内有标注）。
- ticker 标注：弱标注/混合——仅部分子集有 tickers（保存在 extra_fields JSON），通用新闻子集无 ticker，须自行做实体链接。
- licence：`other`，gated 访问，须勾选非商用研究/教育、不再分发原文、引用来源；各子集保留原条款。**非商用。**
- 更新：不定期（2025 发布，仍在维护迹象，未核实最近更新日期）。
- 与已有语料关系：与 FNSPID/Benzinga 子集完全重复（内含）；价值在统一 schema + trading-date policy 可直接借鉴到自有管线。57M 行中真正带 ticker 的金融新闻占比未核实，勿按总量估增量。

### 1.3 Benzinga 6000-stocks（Kaggle 原始 + HF 镜像）— B

- URL（Kaggle 原始）：https://www.kaggle.com/datasets/miguelaenlle/massive-stock-news-analysis-db-for-nlpbacktests
- URL（HF 镜像）：https://huggingface.co/datasets/khaihernlow/massive-stock-news-analysis-db-for-nlpbacktests
- 覆盖：6,000+ 股票 Benzinga headline + analyst ratings，约 2009–2020（Kaggle 卡 2020-07 更新后停更）。HF 镜像 viewer 显示约 1.41M 行（headline/url/publisher/date/stock），未核实是否为全量。
- 时间戳：混合精度——`analyst_ratings_processed.csv` 分钟级（UTC-4）；raw 文件只有日期，作者明示回测应假设次日发布。partner headlines 无精确时间。
- ticker 标注：官方标注（按 ticker 页抓取），单 ticker/行。
- licence：无明确 licence，作者明示「新闻是 Benzinga 的财产」；Kaggle 页 licence 未核实。**商用不可。**
- 更新：静态（2020 停更）。
- 与已有语料关系：尾部 headline 覆盖（6,000 家）是其唯一价值；只有 headline 无全文，与已有 news 479K（推测含全文）互补形态不同。已被 Brianferrell787 集收为 `benzinga_6000stocks` 子集，取一即可。

### 1.4 defeatbeta stock_news（见 §2.1 同集）— B

- 1.70M 篇 Yahoo Finance 新闻全文（段落级结构），symbol 标注，`report_date` 为字符串日期（精度未核实，疑日级）。随 defeatbeta 集定期更新。licence 问题同 §2.1。增量：Yahoo 聚合源与已有 news 来源是否重叠未核实；尾部覆盖取决于 Yahoo 按 ticker 抓取范围，未核实 ticker 数。

### 1.5 Benzinga / Polygon news 公开镜像 — 无合法全量镜像（C：侵权再分发类）

- 搜索未发现 Polygon（现 Massive）news 的公开全量镜像；Polygon news 是付费 API（ticker 标注 + 摘要 + 逐 ticker sentiment，sentiment 仅 2024-07-02 后），免费档 2 年历史。公开渠道只有 API 客户端代码，无数据镜像。
- HF 上存在 Benzinga 全文再分发碎片（如按 thread 切分的 news-data 类仓库，含 content/symbols/created_at 秒级时间戳），来源与 licence 均不明，属侵权再分发，**C 避开**，不列 URL 以免误用。
- HaiwenWang/multimodal_stock_data（https://huggingface.co/datasets/HaiwenWang/multimodal_stock_data ）含 Benzinga 2.83M 篇 + CRSP + RavenPack Dow Jones——明显含 WRDS/商业授权数据再分发，gated，**C 避开**（哪怕能拿到也不能进生产，且有合规风险）。
- 结论：新闻生产 feed 只能采购（Benzinga/Polygon-Massive/Finnhub 等）；公开集只够研究验证因子方向。

---

## 2. Earnings call transcripts

### 2.1 defeatbeta/yahoo-finance-data — B（覆盖最强，但 licence 与来源条款冲突）

- URL：https://huggingface.co/datasets/defeatbeta/yahoo-finance-data ；API：https://github.com/defeat-beta/defeatbeta-api
- 覆盖：transcripts 表约 243K calls / 15.67M 段落（第三方审计数，未核实）；另一口径 238,638 calls、6,511 tickers、2005–今（2026-09 查询，未核实）。**这是公开集里唯一真正覆盖尾部（6,511 家 ≫ 2,734 目标池）的 transcripts 源**，且含退市公司（宣称，未核实）。另含 stock_news 1.70M 篇、SEC filing 索引、财报、价格等 20+ 表。
- 时间戳：`report_date` 字符串日期（日级，格式可能不一，卡内明示 "format may vary"）；另有 fiscal_year/quarter。**无 call 开始时刻**——周频策略须按 report_date +1 交易日保守处理，或与 earnings calendar 对齐盘前/盘后（该集另有 stock_earning_calendar 表但也只有日期）。
- ticker 标注：官方标注（按 symbol 抓取 Yahoo earnings-calls 页），段落级 speaker 分割，质量好。
- licence：卡标 ODC-By 1.0，但卡内同时声明数据来自 Yahoo/Nasdaq/Treasury「research and educational purposes」；Yahoo 条款限制再分发，上传者的 ODC-By 授权效力存疑。**研究可用，商用生产有法律风险，需法务判断或改走授权源。**
- 更新：活跃，定期刷新（spec.json 记录更新时间；搜索显示 15 天内有更新）。
- 与已有语料关系：已有 earnings calls 仅 7.7K（推测头部），此集 243K 是数量级增量且补尾部——**本普查中对目标池增量最大的单一数据集**，但也是 licence 坑最需要先决策的。

### 2.2 kurry/sp500_earnings_transcripts — B（头部，来源不明）

- URL：https://huggingface.co/datasets/kurry/sp500_earnings_transcripts （镜像 idleengine/sp500_earnings_transcripts 等多个）
- 覆盖：33,362 篇、685 家 S&P 500/large-cap，2005–2025（2025-05 静态快照）。
- 时间戳：`date` 含时刻（如 2020-11-23 16:30:00，分钟级），优于 defeatbeta。
- ticker 标注：官方标注（symbol + company_name + Capital IQ company_id——company_id 暴露来源疑为 S&P Capital IQ 导出，未在卡内声明）。
- licence：卡标 MIT 但同时写 research/educational only；上游来源未声明，MIT 授权不了 Capital IQ 文本。**商用不可靠。**
- 更新：静态（2025-05），新季度不自动到。
- 与已有语料关系：与 defeatbeta 头部子集高度重复（第三方审计称其为 defeatbeta 子集）；价值在分钟级 call 时间 + speaker 结构化，可作头部 PIT 时间校准参照。

### 2.3 glopardo/sp500-earnings-transcripts — B（头部，静态）

- URL：https://huggingface.co/datasets/glopardo/sp500-earnings-transcripts
- 覆盖：20.7K 行、496 tickers，earnings_date 2013-05-09 至 2025-02-03；附 EPS/PE 等季度指标列（来源未核实，疑 Capital IQ 类）。
- 时间戳：earnings_date 日级；另有 year/quarter/datacqtr/datafqtr。
- ticker 标注：官方标注（ticker+CIK+sector/industry）。
- licence：下游引用称 MIT（未在原卡核实）；transcript 原文来源未声明。商用存疑。
- 更新：静态（最后数据更新 2025-01，ECB working paper 配套）。
- 与已有语料关系：与 kurry/defeatbeta 头部重复；附带指标列对因子研究方便，但指标 PIT 口径未核实，慎用其 eps/pe 列做回测（有前视风险）。

### 2.4 STRUX-Transcripts（Motley Fool 源）— C/B（无 licence，头部）

- URL：https://huggingface.co/datasets/BUILDERlym/STRUX-Transcripts
- 覆盖：宣称 11,950 篇、869 家 NASDAQ/S&P 500，2017–2024，Motley Fool 抓取；但 HF viewer 显示 ticker 仅 57 个值、约 13.1K 行——**宣称与实际文件矛盾，未核实**，疑为子集发布。
- 时间戳：date 日级（10 字符）。结构化 prepared_remarks / Q&A 分离是其优点。
- licence：未声明（无 licence 标签/文件）。**C 避开**（除非只借鉴其 remarks/Q&A 切分方法）。

### 2.5 Motley Fool Kaggle 抓取集 — B/C

- URL：https://www.kaggle.com/datasets/tpotterer/motley-fool-scraped-earnings-call-transcripts?resource=download
- 覆盖：18,755 篇，约 2017Q3–2023Q3（第三方转述，未核实），date/exchange/quarter/ticker/transcript，未清洗 pickle。
- licence：Unknown，作者明示不拥有数据。商用不可。
- 更新：静态（2023-05）。
- 与已有语料关系：头部为主，与 kurry 重复；仅作研究交叉验证。

### 2.6 Seeking Alpha — 无公开数据集（C：只有抓取代码）

- 搜索未发现 Seeking Alpha transcripts 的公开 HF/GitHub 数据集；只有抓取脚本仓库与付费 scraper API。FinBERT 语料含 136,578 篇 Seeking Alpha transcripts（7,740 家，2004–2019）但**未发布**，只有模型。Seeking Alpha 原文版权明确，抓取再分发不可行。尾部 transcripts 的合法路径只有 defeatbeta（研究）或采购 Capital IQ/LSEG/FMP 类授权。

### 2.7 guidance 抽取集 — 无大规模现成集

- BABAKAFSHINPOUR/earnings-call-guidance-lora（https://huggingface.co/BABAKAFSHINPOUR/earnings-call-guidance-lora ）：13 篇手标 transcripts（5 家大盘，Motley Fool 源）训练的 guidance 抽取 LoRA，schema 设计（metric/period/direction/range/verbatim span）可借鉴，数据量玩具级。
- RJaat/xbrl-earnings-extraction（https://huggingface.co/datasets/RJaat/xbrl-earnings-extraction ）：167 篇 8-K Item 2.02 EX-99.1（128 家，2026 年）配 XBRL 真值（revenue/net income/EPS），licence other；可作抽取器评测集雏形，量级太小。
- gtfintechlab fin-num-claim（论文称 CC BY 4.0，GitHub 发布）：数值 claim 句标注（earnings calls 部分 498 句量级），对 guidance 句筛选有参考，未核实仓库现状。
- 结论：guidance 因子须自建：原料 8-K 2.02 EX-99.1（§3.6）+ transcripts prepared remarks，用 LLM 抽取 + XBRL/后续 filing 校验。

---

## 3. SEC filings 全文

### 3.1 PleIAs/SEC — A（10-K 全文，CC0）

- URL：https://huggingface.co/datasets/PleIAs/SEC
- 覆盖：245,211 篇 Form 10-K，1993–2024，7.25B words，按年 parquet；全 filer（天然含尾部与退市）。仅 10-K，无 10-Q/8-K。
- 时间戳：只有 `year` + filename/id + CIK——**无 filing date，更无 acceptance 时刻**。PIT 须按 CIK+year 回 EDGAR submissions API 补 filing/acceptance 时间，否则周频不可用（只能做年度截面/预训练）。
- ticker 标注：无 ticker，只有 CIK（官方标识，质量最高；需 CIK→ticker 历史映射，含退市/改名）。
- licence：CC0 1.0，底层为 SEC 公共记录。**商用干净。**
- 更新：静态（至 2024；2021–2024 部分用 EDGAR-Crawler 自采，口径与 1993–2020 的 Zenodo 源可能不一致，未核实）。
- 与已有语料关系：已有语料无 10-K 全文，纯增量；但 10-K 年频、低时效，对周频因子的价值在基本面文本特征（风险因素/MD&A 变化），非事件驱动。

### 3.2 eloukas/edgar-corpus（EDGAR-CORPUS）— A（10-K 按 Item 切分，Apache-2.0，停更 2020）

- URL：https://huggingface.co/datasets/eloukas/edgar-corpus
- 覆盖：约 220K 篇 10-K，1993–2020，约 6.5B tokens，按 Item 切 section_1/1A/…/15 纯文本（表格被剥离）。
- 时间戳：只有 year + CIK，同 PleIAs 的 PIT 缺陷。
- ticker 标注：无，CIK。
- licence：Apache-2.0，底层公共记录。商用干净。
- 更新：静态（2020 快照）。
- 与已有语料关系：与 PleIAs 高度重复（PleIAs 1993–2020 部分即源自同一 Zenodo 语料）；二选一——要 Item 切分选 eloukas（但止于 2020），要更新年份选 PleIAs。Item 切分对 MD&A/风险因子因子工程更友好。

### 3.3 JanosAudran/financial-reports-sec — A/B（句子级 10-K + 市场反应标签）

- URL：https://huggingface.co/datasets/JanosAudran/financial-reports-sec
- 覆盖：1993–2020 10-K，20 sections 句子级切分；统计表称 4,677 家、55,349 filings、71.9M 句子（与 eloukas 全量口径不同，疑为筛选子集，未核实筛选规则）。
- 时间戳：**有 filingDate + acceptanceDateTime**（字段级确认），SEC 集里少见的 PIT 友好。
- ticker 标注：有 tickers/exchanges 列表 + CIK + SIC，官方元数据。
- licence：Apache-2.0。商用干净。
- 更新：静态（2023-01 后未更新）。
- 坑：附带 sentiment 标签来自 filing 前后市场反应（t-1..t+1/+5/+30）——**标签含未来收益，绝不能当特征**；句子级存储体积大（13.4GB），重组全文需拼接。公司数 4,677 小于全 filer，尾部有筛选缺口。
- 与已有语料关系：增量；适合做句子级文本因子原型 + PIT 时间字段范例。

### 3.4 kapilrao/SEC-EDGAR（Datamule/Teraflop/Eventual）— B（全 form 全文，licence 未声明）

- URL：https://huggingface.co/datasets/kapilrao/SEC-EDGAR （源自 TeraflopAI/SEC-EDGAR 的 duplicate）
- 覆盖：8,055,455 filings、43.7B tokens、约 590GB（HF 文件约 295GB，未核实口径差）；form 含 10-K/10-Q/8-K/20-F/S-1/S-8/Form 3/4/5/144 等主要类型。其中 Form 4 占 4.47M——**过半是内部人交易表，文本价值低**；10-K 14.5B tokens、10-Q 17.5B、8-K 3.5B（第三方转述，未核实）。
- 时间戳：metadata_filing-date（YYYYMMDD 日级）+ period；无 acceptance 时刻（未核实是否有隐藏字段）。
- ticker 标注：无 ticker，filer 元数据含公司名/CIK/SIC/地址等。
- licence：卡内未声明（搜索结果 License 为空）。底层 SEC 公共记录本身可商用，但该打包集无授权声明——**B：研究可用，生产建议按其方法（datamule）自采或确认授权**。另有坏 shard 报告（第三方下载记录，未核实）。
- 更新：静态快照（1 commit，duplicate 上传）。
- 与已有语料关系：与已有 13F/Form4 部分重复（Form 4 量大）；增量在 10-Q/8-K 全文一站式。体积过大，须按 form+CIK 过滤流式处理，勿全量下载。

### 3.5 BeanCounter（bradfordlevy/BeanCounter）— A（全 form 附件级，ODC-By，含 acceptance）

- URL：https://huggingface.co/datasets/bradfordlevy/BeanCounter
- 覆盖：1996–2023 全部 EDGAR filing 的全部 text/HTML 附件，附件级 JSONL；clean 159.4B tokens / deduped 110.5B tokens（论文数）；HF 约 27.4M 行。含 10-K/10-Q/8-K 及所有 exhibit——**8-K EX-99.1 新闻稿、guidance 原文都在内**，尾部全覆盖。
- 时间戳：含 accession、form type、attachment type、acceptance time（第三方目录转述字段，未逐字段核实精度——若为秒级则 PIT 友好）。
- ticker 标注：无 ticker，accession 为键，需 accession→CIK→ticker 映射（accession 前段是申报 agent CIK 不等于发行人 CIK，映射须走 submissions 索引，勿直接解析）。
- licence：ODC-By 1.0，底层公共记录。**商用干净（署名即可）。**
- 更新：静态（2025-03 最后更新，数据至 2023 + 2024-01/02 validation 抽样）。
- 与已有语料关系：纯增量且最全；坑在体积（deduped gz 约 64GB 量级）与附件级粒度需重组、去重口径（文档级去重可能删掉跨期重复披露——对「文本变化」因子反而有害，慎选 deduped 版）。

### 3.6 ZipLime/sec-8k-events — A（8-K 事件索引 + 秒级 knowledge_date；全文仅 2026 窗口）

- URL：https://huggingface.co/datasets/ZipLime/sec-8k-events
- 覆盖：1,761,353 篇 8-K、3,676,835 个 item 级事件，2004-08-23–今；item 2.02（业绩）421,615、5.02（高管变动）310,531、8.01 448,364、7.01（Reg FD）326,578 等；entity_map 51,599 filers（11,332 有现行 ticker，覆盖 45.5% filings，其余为退市/债务发行人）。
- 时间戳：**本普查最佳 PIT 设计**——knowledge_date = EDGAR acceptance 秒级时刻，处理了 acceptanceDateTime 时区字段三义性（UTC/Eastern/二次偏移，99.8% 有 EDGAR feed 明示 offset）、17:30 ET 顺延次日披露（125,189 篇按次日 09:30 ET 计）、knowledge_estimated 标记（7.3%）、market_session 与 next_regular_session_open。周频/事件研究可直接用。
- ticker 标注：CIK 为主键，entity_map 给 ticker 历史有效期（防 ticker 复用前视），设计正确。
- licence：卡内 provenance 说明：元数据为美国政府作品，filing 文本为发行人作品、依 Exchange Act 公开披露、SEC 不限制再用；未见标准 licence 标签（未核实 metadata/source_licenses.yaml 全文）。实务上与自采 EDGAR 等价，风险低。
- 更新：活跃（工作日两次 cron 更新）。
- 坑：**全文文本仅 2026-01-01 后窗口**（47K filings 的 item_text + 35K exhibits）；历史只有元数据+item 代码，历史 EX-99.1 全文须按其 accession 索引自采 EDGAR（其 recipe 开源可复用）。即：它是索引+PIT 时间层，不是历史全文层。
- 与已有语料关系：纯增量；与 BeanCounter 互补（BeanCounter 给 1996–2023 全文，ZipLime 给 2004–今 PIT 时间与事件分类），拼起来即完整的 8-K 事件文本层。

### 3.7 自采 EDGAR（基准方案）— A

- 官方 submissions API（data.sec.gov）给每家 filing 历史含 acceptanceDateTime、items、primaryDocument；company_tickers.json 给 CIK↔ticker；全文在 Archives；fair-access 10 req/s + 声明 User-Agent。2,734 家目标池全量回补 8-K/10-Q/10-K 在速率内可行（量级估算未核实）。
- 注意 ZipLime 揭示的坑：acceptanceDateTime 的 Z 后缀不可信（三种偏移形态并存），自采须用 filing feed 的 offset 或保守规则（宁晚勿早），否则盘后 filing 被提前 4–5 小时计入——周频下影响小于日频事件研究，但 earnings 周截面仍会污染。

---

## 4. 分级汇总表

| 数据集 | 类别 | 覆盖（公司/时间） | 时间戳 | ticker 标注 | licence/商用 | 更新 | 分级 |
|---|---|---|---|---|---|---|---|
| PleIAs/SEC | 10-K 全文 | 全 filer / 1993–2024，245K 篇 | 仅 year | 无（CIK） | CC0，可商用 | 静态 | **A** |
| eloukas/edgar-corpus | 10-K Item 切分 | 全 filer / 1993–2020，~220K 篇 | 仅 year | 无（CIK） | Apache-2.0，可商用 | 静态 | **A** |
| JanosAudran/financial-reports-sec | 10-K 句子级 | 4,677 家 / 1993–2020 | filingDate+acceptanceDateTime | 有（官方元数据） | Apache-2.0，可商用 | 静态 | **A**（标签禁用） |
| BeanCounter | 全 form 附件全文 | 全 filer / 1996–2023，159B tokens | acceptance time（未核实精度） | 无（accession） | ODC-By，可商用 | 静态 | **A** |
| ZipLime/sec-8k-events | 8-K 事件索引 | 51,599 filers / 2004–今，1.76M 篇 | **秒级 knowledge_date** | CIK+ticker 历史 | 公共披露，低风险 | **活跃** | **A**（全文仅 2026+） |
| defeatbeta/yahoo-finance-data | transcripts+news | **6,511 tickers** / 2005–今，243K calls+1.7M news | 日级 report_date | 官方标注 | ODC-By 标签 vs Yahoo 研究条款冲突 | **活跃** | **B** |
| FNSPID | 新闻 | 4,775 家 / 1999–2023，15.7M | 分钟级宣称 | 官方标注 | CC BY-NC，非商用 | 停更 | **B** |
| Brianferrell787 multisource | 新闻聚合 | 24 子集 / 1990–2025，57.1M 行 | 分钟/日混合+trading anchor | 部分子集 | gated 非商用 | 不定期 | **B** |
| Benzinga 6000-stocks | 新闻 headline | 6,000+ 家 / ~2009–2020 | 分钟（processed）/日（raw） | 官方标注 | 无 licence，Benzinga 版权 | 停更 | **B** |
| kurry sp500 transcripts | transcripts | 685 家 / 2005–2025，33K 篇 | 分钟级 | 官方标注 | MIT 标签，来源未声明 | 静态 | **B** |
| glopardo sp500 transcripts | transcripts | 496 家 / 2013–2025，20.7K 篇 | 日级 | 官方标注 | MIT（下游转述，未核实） | 静态 | **B** |
| Motley Fool Kaggle | transcripts | 未核实 / ~2017–2023，18.8K 篇 | 日级 | 官方标注 | Unknown | 停更 | **B/C** |
| kapilrao/SEC-EDGAR | 全 form 全文 | 全 filer / 至约 2024，8.06M 篇 | 日级 filing-date | 无（CIK 元数据） | 未声明 | 静态 | **B** |
| STRUX-Transcripts | transcripts | 宣称 869 家，文件疑 57 tickers | 日级 | 官方标注 | 未声明 | 静态 | **C** |
| HaiwenWang multimodal | Benzinga+CRSP+RavenPack | — | — | — | 商业授权数据再分发 | — | **C** |
| Benzinga 全文碎片镜像 | 新闻全文 | — | 秒级 | 官方标注 | 侵权再分发 | — |