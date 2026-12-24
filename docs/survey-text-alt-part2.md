 **C** |
| Seeking Alpha 公开集 | transcripts | 不存在（仅抓取代码） | — | — | 版权明确 | — | **C** |
| guidance 标注集 | 抽取标注 | ≤167 篇玩具级 | — | — | 混合 | — | **C**（自建） |

## 5. 对 2,734 只目标池的落地建议（按增量/成本排序）

1. **SEC 层先行（A 级、补尾部、licence 干净）**：ZipLime 做 8-K 事件索引+PIT 时间，BeanCounter 补 1996–2023 历史全文（按目标池 CIK 过滤流式抽取，勿全量下载），2024 后用 EDGAR submissions API 自采增量。10-K 选 PleIAs（或 eloukas 要 Item 切分），PIT 时间用 submissions API 回补。这一层直接把 filings 从 6.2K docs 扩到全池覆盖。
2. **transcripts 决策点**：defeatbeta 是唯一尾部源且活跃更新，但 licence 冲突须先定性——内部研究/回测可用（B），若因子要进生产组合，需法务评估 Yahoo 条款风险或采购授权 transcripts（Capital IQ/LSEG/FMP 类）。在决策前，用它做尾部 transcripts 因子的可行性验证，结论标注 licence 条件。
3. **新闻只做研究验证**：FNSPID/Benzinga 6000 验证新闻因子在尾部的增量 IC；若有效，生产走采购（Benzinga/Polygon-Massive），公开集不进生产语料。Brianferrell787 的 trading-date policy 借鉴到自有新闻管线的时间对齐规则。
4. **头部 transcripts 集不采购式引入**：kurry/glopardo 与已有 7.7K 头部 calls 及 defeatbeta 头部子集重复，唯一借鉴点是 kurry 的分钟级 call 时间可校准 defeatbeta 的日级 report_date 盘前/盘后归属。
5. **guidance 自建**：8-K 2.02 EX-99.1（ZipLime 索引 + BeanCounter/自采全文）+ transcripts prepared remarks，LLM 抽取，XBRL 后续 filing 做数值校验；公开玩具集只作 schema/评测参考。

## 6. 未核实清单（使用前须抽样验证）

- FNSPID 4,775 家构成、分钟级时间戳逐条真实性、多 ticker 展开方式。
- defeatbeta transcripts/news 的 ticker 数与 report_date 精度/时区、退市覆盖完整性、更新频率。
- Brianferrell787 集带 ticker 行占比、各子集时间戳推导比例。
- BeanCounter acceptance time 字段精度与完整性、deduped 版对跨期重复披露的删除口径。
- kapilrao 集 licence、坏 shard、filing-date 之外的时间字段。
- glopardo licence 原卡、附带 EPS/PE 列的 PIT 口径。
- ZipLime source_licenses.yaml 全文、历史文本窗口扩展计划。
- STRUX 宣称覆盖与实际文件不一致的原因。

---

# 美股文本与持仓公开数据普查：分析师 / Expert Calls / 社交情绪 / 13F·13D-G·Form 4

> 调研日期：2026-12-24。方法：只做 web search/fetch，未下载大文件、未逐行验数。
> 背景锚点（任务给定）：已有语料 766K docs（news 479K、research reports 166K、expert calls 57.5K、email/OneNote 47K、earnings calls 7.7K、13F/Form4 6.2K），覆盖偏头部，计划扩到约 2,734 只，周频 cross-sectional。
> URL 规则：下文 URL 均抄自搜索结果原文（Full URLs 列表或结果正文内嵌链接）；未在结果中出现的链接不写。数字凡未经一手页面核实者标「未核实/厂商自述/二手」。
> 分级：**A**=可直接补尾部覆盖或新信号维度、PIT 时间戳可用、licence 商业路径清晰；**B**=可用但需付费/自建快照/清洗或 licence 需法务确认；**C**=仅训练/验证、小样本、陈旧或 licence 不明，不应进生产信号。

## 结论先行

1. **真正能补尾部（2,734 只）的是结构化披露与预期快照，不是 HF 文本集。** SEC 官方 13F + Insider (Form 3/4/5) bulk 是唯一全市场、public domain、PIT 可重建的 A 级源；13D/G 没有官方 bulk，需 EDGAR 全文/解析器自建。
2. **分析师预期修正：公开免费集几乎没有 PIT 历史。** FMP/Finnhub/Alpha Vantage/EODHD 给的是「当前 consensus」+ 事后 surprise；过去某周的 consensus 若没当时快照就拿不回来（二手综述明确指出）。例外是 DoltHub `post-no-preference/earnings` 的日频快照表（eps_estimate/sales_estimate 带 date）和 sovai earnings_surprise（事后 surprise，非修正路径）。要做 revision 因子，必须从现在起自建日/周快照，或买 Estimize/Zacks 历史。
3. **Sell-side report 全文与 expert calls 没有合法公开集。** HF 上搜到的多为合成/摘要/新闻转载；AlphaSense/Tegus 300K+、GLG 20K+ 均为付费专有库。已有 166K reports + 57.5K expert calls 本身就是壁垒，公开集补不了尾部，只能补「评级/目标价变动」这类结构化事件（且多为付费 API）。
4. **社交情绪是唯一真正的新维度，但 licence 是硬约束。** StockTwits NYU 全量集（2008–2022，550M+ posts，厂商/论文自述）与 Arctic Shift Reddit 归档量级足够覆盖尾部、时间戳到秒、cashtag 标注好；但商业使用权未核实（平台条款限制自动化采集与模型训练）。HF 上的 FinGPT/Twitter sentiment 小集（~12K–100K 行、无时间戳或无 ticker 列）只能训练分类器，不能做截面信号。
5. **与已有语料重复度**：news/research/expert 已头部饱和；新增价值排序 = 13F/Form4/13D-G 全市场结构化（补尾部+新维度）> 预期修正自建快照（新维度，越早越好）> StockTwits/Reddit 聚合情绪（新维度，licence 待解）> earnings surprise 历史（校验 SUE）> HF sentiment 训练集（仅工具）。

---

## 一、分析师报告 / 预期修正

### 1.1 DoltHub post-no-preference/earnings（Zacks 系日频快照）— **A-（预期修正首选公开源，licence 待确认）**

- URL：https://www.dolthub.com/repositories/post-no-preference/earnings/data/master/sales_estimate ；schema：https://www.dolthub.com/repositories/post-no-preference/earnings/schema/master
- 覆盖：表含 `eps_estimate`（consensus/recent/count/high/low/year_ago）、`sales_estimate`（同构）、`eps_history`（reported/estimate）、`earnings_calendar`、`rank_score`（Zacks Rank 类：rank/value/growth/momentum/vgm）、三张报表。样例行显示 2017-10-26 起已有逐日快照（date × act_symbol × period=Current/Next Quarter/Year）；2026-11-29 一次更新 rank_score 新增 3,430 行、存量约 1.81M 行（搜索结果原文）。公司总数未核实，量级判断为数千只（单日新增 3,430 行 ≈ 全覆盖一只一行，未核实）。
- 时间戳精度：日（快照日）。这是关键优势——consensus 是「那一天看到的值」，可重建 revision 路径，PIT 友好（仍需防回填/修订，Dolt 的版本历史可查 as-of）。
- Ticker 标注：`act_symbol` 显式列，质量高；退市/改名处理未核实。
- Licence：搜索结果未显示明确 licence；上游疑似 Zacks 数据抓取，商业可用性**未核实**，进生产前必须法务确认。这是它不是纯 A 的原因。
- 更新状态：活跃。结果显示 2026-12-05 有更新（且曾误删 upcoming earnings_calendar，有 issue 记录：https://www.dolthub.com/repositories/post-no-preference/earnings/issues/14?refName=master ），说明维护中但有数据质量事故，需自建校验。
- 与已有语料：**强互补**。166K reports 是文本观点，此集是结构化 consensus 数值路径；尾部小盘只要有 1–2 个分析师覆盖就会出现，正好补头部偏倚。建议先做覆盖率审计：2,734 只中多少只有 eps_estimate、count 分布、快照连续性。

### 1.2 sovai/earnings_surprise（HF）— **B（SUE 校验/回测，非修正）**

- URL：https://huggingface.co/datasets/sovai/earnings_surprise ；文档：https://github.com/sovai-research/sovai-documentation/blob/HEAD/realtime-datasets/equity-datasets/earnings-surprise.md ；目录：https://github.com/sovai-research/open-investment-datasets
- 覆盖：文档称 4,330+ tickers、2016-12-30 起（厂商自述）；其官网目录另一口径称 Earnings Surprise 2,860+、历史至 2003-09-17（https://Sov.ai/datasets ，两口径不一致，未核实）。HF 文件 15.8 MB、1M–10M 行量级标签（搜索结果原文）。
- 字段：ticker、date、surprise_probability、eps_surprise、actual_earning_result、estimated_earning、date_pub。注意预览中 eps_surprise/actual 出现百万级极端值（疑似脏数据/单位错误），必须清洗。
- 时间戳：日（date 与 date_pub 分开，好）。Ticker：显式列。
- Licence：GitHub 明示 HF 版供学术免费、商业使用 lagged 数据收费（earnings_surprise 标价 $680，厂商自述，未核实）；实时版订阅另计。商业路径清晰但要付费。
- 更新：HF 版 3 commits、文件陈旧迹象（tree 页显示 776 天前，未核实是否为最新）；实时版称周五晚更新。
- 与已有语料：互补于 earnings calls（7.7K）做 SUE/PEAD 因子与事件对齐；但只有事后 surprise，没有事前修正路径，不能替代 1.1。

### 1.3 chuyin0321/earnings-surprise-stocks（HF，Zacks 镜像类）— **C**

- URL：https://huggingface.co/datasets/chuyin0321/earnings-surprise-stocks
- 覆盖：train 4.95K 行，date 仅 2023-09-07 一个快照日，每只回溯 4 个季度（id 0–3），字段 symbol/fiscal_qtr_end/date_reported/eps/consensus_forecast/percentage_surprise。
- 时间戳：报告日到日；但快照单日、无更新。Ticker 显式。Licence 未在结果中显示，未核实。
- 判断：一次性抓取样本，仅可做字段格式参考；与 1.2 重复且更小。

### 1.4 FMP / Finnhub / Alpha Vantage / EODHD 预期 API（非公开集，付费/免费层）— **B（自建快照的原料）**

- URL（二手综述，含各家字段对比）：https://stockmarketstack.com/how-to/get-analyst-estimates-as-data ；FMP 官方教程：https://site.financialmodelingprep.com/how-to/fmp-api-trading-edge-mastering-earnings-surprises-and-calendar-data ；对比综述：https://qveris.ai/guides/best-earnings-apis-for-ai-agents
- 覆盖/字段：FMP `/stable/analyst-estimates` 按 symbol×period 给 revenue/EBITDA/EBIT/net income/EPS 的 low/high/average 与分析师数，`/stable/earnings` 给 epsActual vs epsEstimated，另有 bulk surprise 按年拉全市场；Alpha Vantage 免费 key 给 consensus 及 7/30/60/90 天前均值与上/下调家数（二手，未核实）；Finnhub 强在事件时点与 actual vs estimate。
- **致命点（PIT）**：各家返回的都是当前 consensus，历史时点值不可回溯（Alpha Vantage 的「N 天前」是唯一部分例外）。综述原话大意：没人给你过去的 consensus，自己每日快照。
- 时间戳：日（lastUpdated）。Ticker：显式 symbol。Licence：各家付费计划商业条款，免费层多为个人/非商业（未逐家核实）。
- 与已有语料：互补。正确用法是**从现在起**对 2,734 只做周频（与策略同频）快照落盘，积累 revision 因子；历史段用 1.1 补。HF 上未发现可信的 FMP/Finnhub 全量镜像（搜到的 ZanderL1337/financial-data-pipeline 为个人管线快照，245 表/200M 行自述、CC BY 4.0 自述，但上游 API 数据再分发权存疑，见 4.4，评 C）。

### 1.5 Estimize（ExtractAlpha）众包预期 — **B（付费，但维度独特）**

- URL：https://www.estimize.com/home ；QuantConnect 数据页：https://www.quantconnect.com/data/extractalpha-estimize ；viaNexus 文档：https://console.vianexus.com/docs/core/fundamentals/estimize_consensus_estimates
- 覆盖：QuantConnect 称 2,800+ 美股 EPS/Revenue、2011-01 起、日频更新（厂商自述）；LinkedIn 口径 2,200+ 股/季、100K+ 贡献者。viaNexus 的 CORE 滚动窗版 56,729 条记录（2022 起，窗口为前后各数季）——注意这是截断版，不是全历史。
- 时间戳：日；单条估计有提交时点（机构版，未核实字段级细节）。Ticker+CUSIP 双键（viaNexus 文档）。
- Licence：付费。公开层级信息（二手）：个人 Premium/Premium Plus（含 API）与机构 raw feed/FTP 分开售卖；bulk 历史需谈判。
- 与已有语料：**新维度**——众包 consensus 与 sell-side consensus 的差（whisper number 代理）、修正速度、dispersion，都是 166K reports 文本里抽不干净的信号；覆盖 2,800 只与目标 2,734 只量级吻合，尾部覆盖优于 sell-side。但成本与历史 PIT 完整性需询价核实后才能定级 A。

### 1.6 Zacks 机构版（Estimates/Surprise/Rank）— **B（付费基准源）**

- URL：https://www.zackspro.com/da_4.asp
- 内容：EPS surprise 日文件（称日内更新至 8 次）、Most Accurate/Recent Consensus、SUE、Zacks Rank（预期修正+surprise 模型）等机构报告/文件。
- 判断：1.1 的上游疑似来源；若 1.1 licence 不过关，Zacks 机构订阅是合规替代，但价格未核实。公开 HF/Kaggle 上的 Zacks 文本多为新闻转载（见 1.7），不是结构化预期。

### 1.7 Sell-side report 文本公开集 — **C（基本不存在合法全量集）**

- HF 检索结果以合成数据为主：如 https://huggingface.co/datasets/rodriguescarson/adaption-market-analysis-invented-1k （明示 LLM 生成、未逐行核实）、https://huggingface.co/datasets/huyxdang/adaption-market-analysis-3 （合成 analyst-style 文本）。新闻型转载如 https://huggingface.co/datasets/ttn1410/Data_News （89 只、2009–2024、日频、含 Zacks/Motley Fool 转载文本）与 https://huggingface.co/datasets/FINDA-FIT/Fin_Corpus_News （含 Zacks earnings 新闻片段）。
- 判断：覆盖窄（头部）、licence 不明、与已有 166K reports + 479K news 高度重复。**不要指望公开集补 report 尾部**；尾部补法是结构化预期（1.1/1.5）+ 评级变动事件（付费 API，未在本轮展开核实）。

---

## 二、Expert calls

### 2.1 AlphaSense / Tegus Expert Transcript Library — **B（付费；公开样本无）**

- URL：https://www.alpha-sense.com/solutions/expert-calls/ ；对比页：https://www.alpha-sense.com/compare/alphasense-vs-glg/
- 覆盖（厂商自述）：300,000+ 专有 transcripts、月增 11,000、覆盖 35,000 家公司；channel check 子集 20K+ transcripts / 750+ tickers。GLG Library 20,000+ transcripts（同页自述）。
- 时间戳/ticker：平台内按公司索引、call 日期到日（未核实字段级）。Licence：企业订阅，无公开 bulk 下载；HF/GitHub 未发现合法样本集（检索无结果）。
- 与已有语料：已有 57.5K expert calls 已是同类资产；增量价值在**尾部公司覆盖与 channel-check 一致性**（750+ tickers 的定期可比信号），但这正是付费墙内。建议：先审计已有 57.5K 对 2,734 只的覆盖率与时效，再决定是否采购补尾，而不是找公开集。

### 2.2 GLG / Guidepoint / Third Bridge 等 — **B/C（同上）**

- URL（第三方对比，2026-11 核查口径）：https://nextyn.com/articles/expert-call-transcript-libraries
- 要点：各家均卖 transcript library + feed/API/MCP，无公开数据集。判断同 2.1。

**本类结论**：公开集为零。Expert calls 的尾部问题只能靠采购或自建访谈管线解决；预算优先级应低于预期快照与 SEC 结构化（后者免费且全市场）。

---

## 三、社交情绪（Twitter / Reddit / StockTwits）

### 3.1 StockTwits NYU 全量集（Li, Al Ansari & Kaufman 2025）— **A-（信号维度）/ licence 未核实**

- URL：论文 https://journalqd.org/article/view/8780 ；数据访问文档 https://github.com/Jaxingjili/StockTwits-from-2008-to-2022/blob/HEAD/dataset_access.md
- 覆盖（论文自述）：2008–2022 全部 posts，550M+ posts、7M+ 用户；字段含匿名 user ID、文本、timestamp、用户自标 bullish/bearish、symbols 列表。S3 公开托管（`s3://stocktwits-nyu`，见访问文档原文）；二手材料称 symbol_sentiment 子集约 100M 行/34 个 CSV。
- 时间戳：秒级（样例 `2008-05-27T15:28:28Z`）。Ticker：平台 cashtag 结构化标注，质量为四类社交源中最高；尾部小盘只要有人发帖就有覆盖——但注意力本身头部集中，尾部是稀疏信号（适合做 attention/分歧因子，不适合做连续情绪分）。
- Licence：**未核实**。论文称 publicly available，但 StockTwits 平台条款（二手，2026-07 修订口径：https://sentistream.dev/blog/stocktwits-alternatives ）禁止未经书面许可自动化采集、且公司自营数据 licensing。学术集的商业使用权必须单独确认；且数据止于 2022，生产需另接实时源（官方 API 已关闭新注册，二手未核实）。
- 更新：静态历史集，无更新。
- 与已有语料：**全新维度**（散户自标情绪+注意力），与 news/reports 无重复。适合周频截面：bullish ratio、message volume z-score、unique users、情绪分歧。先小样本验证尾部覆盖率（2,734 只中周均帖数分布）再谈 licence。

### 3.2 Arctic Shift Reddit 归档（WSB 等）— **B（量大、licence 与清洗成本高）**

- URL：项目 https://github.com/ArthurHeitmann/arctic_shift （结果正文内嵌）；金融子版块整理页 https://www.natural.inc/open-financial-data/sources/research-text/reddit-finance-arctic-shift/ ；二手对比 https://adanos.com/insights/blog/pushshift-alternatives-reddit-stock-data/
- 覆盖（二手整理）：19 个金融 subreddit 自创立以来全部 posts/comments，约 7.6M posts + 184M comments，其中 r/wallstreetbets comments 约 93.7M；月度 .zst dumps（2005-06 至 2026-10 口径）、API 近实时。HF 转封装 `open-index/arctic` 量级为全 Reddit 级（未核实，不建议全量拉）。
- 时间戳：秒（created_utc）。Ticker：**无结构化标注**，需自建 cashtag/公司名匹配，误报（普通英文词同 ticker）是主要工程成本；score/comments 数为抓取时快照，有前视偏差风险（upvote 是事后累积的）。
- Licence：Reddit 用户内容受 Reddit 条款约束，商业使用/模型训练受限（二手整理明确提示 research-only until counsel signs off）；Arctic Shift 本身 licence 未声明。
- 更新：月度 dumps + API（无 uptime 保证）。
- 与已有语料：新维度（散户叙事/DD 文本），但周频截面可用形态是聚合提及量/情绪，原始文本进 LLM 因子成本高。优先级低于 StockTwits（标注现成）。

### 3.3 Kaggle WSB 集 — **C（快照型，licence 标注不可信）**

- URL：https://www.kaggle.com/datasets/curiel/rwallstreetbets-posts-and-comments （2023-06-08 至 2025-04-02，data.csv 607.8 MB，约 3.03M 行量级，搜索结果原文）；https://www.kaggle.com/datasets/gpreda/wallstreetbets-2022 （2022 年，221.47 MB，页面标 CC0——Reddit 内容标 CC0 不可信，未核实）
- 字段：timestamp、title/body、score、comments 数；无 ticker 列。更新：静态/不定期。
- 判断：可做管线原型与 ticker 匹配词典调试，不进生产；正式历史用 3.2。

### 3.4 Twitter/X 金融情绪小集（HF）— **C（仅训练分类器）**

- zeroshot/twitter-financial-news-sentiment：https://huggingface.co/datasets/zeroshot/twitter-financial-news-sentiment （结果正文内嵌链接；镜像页 https://huggingface.co/datasets/HYUKI5/zeroshot__twitter-financial-news-sentiment ）——11,931 行（train 9,543 / validation 2,388），text+label（bearish/bullish/neutral），MIT（卡面口径），**无时间戳、无 ticker 列**（cashtag 在文本内）。
- FinGPT sentiment 训练集：https://huggingface.co/datasets/flwrlabs/fingpt-sentiment-train （instruction/input/output 三列，源自 https://github.com/AI4Finance-Foundation/FinGPT ，结果正文内嵌）；三分类版 https://huggingface.co/datasets/shanaka95/fingpt-sentiment-3class 。同类小集汇总（二手）：https://www.natural.inc/open-financial-data/sources/research-text/hf-financial-sentiment-sets/ （7 个集共约 162,877 行，licence 混合 MIT/ODC-By/未声明）。
- caiomauro/trader-sentiment：https://huggingface.co/datasets/caiomauro/trader-sentiment ——约 450 行 GPT-4 生成的 WSB 情绪结构化样本，玩具级。
- 判断：全部是**标注训练数据**，不是截面信号源。价值仅在于微调/评估情绪分类器后去打 3.1/3.2 的原始流；与已有语料无覆盖互补。Twitter/X 实时流本身无免费合法通道（2023 后无公开 no-auth API，二手口径），不建议投入。

### 3.5 StockTwits/Reddit 实时聚合 API（ApeWisdom/Tradestie 等）— **B-（前向积累用）**

- URL（二手对比）：https://adanos.com/insights/blog/historical-wallstreetbets-mentions/
- 要点：ApeWisdom 免费无 key、只有当前+24h 前快照（需自建落盘积累）；Tradestie 日频 top-50 WSB tickers 可回溯至 2021-04（测试口径，未核实）；StockTwits 官方 symbol stream 曾免 key 给最近 30 条（二手），但新注册关闭与条款收紧后可靠性存疑。
- 判断：与 1.4 同理——社交聚合也是「不快照就没有历史」的资产。若决定做社交因子，从现在起周频落盘聚合值，历史段用 3.1/3.2 回填研究。

---

## 四、13F / Activist 13D-G / Insider Form 4

### 4.1 SEC Form 13F Data Sets（官方 bulk）— **A**

- URL：整理页 https://www.natural.inc/open-financial-data/sources/funds/sec-13f-data-sets/ （内嵌官方主页 https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets ）；实操说明 https://stockmarketstack.com/how-to/get-13f-holdings-as-data
- 覆盖：2013Q2（XML 时代）至今每季全部 13F-HR，7 张 TSV 表（SUBMISSION/COVERPAGE/INFOTABLE 等，以 accession_number 关联）；二手实测 2026Q1 约 8,741 份原始持仓报告、3.2M INFOTABLE 行（未核实，量级可信）。全市场机构持仓，尾部小盘只要被 $100M+ 管理人持有即覆盖——对 2,734 只的覆盖率应远高于文本语料。
- 时间戳：报告期为季末、filing date 到日；**PIT 关键**：信号可用日 = filing date（季末后 45 天内陆续披露），必须按 accession 的 filing date 入账，不能按季末。Amendment 分 restatement/addition 两种，处理不当会重复计仓；VALUE 单位 2023-01-03 前为千美元、后为美元；期权行用标的 CUSIP（均见实操说明，二手但具体可验）。
- Ticker 标注：CUSIP 为主键、无 ticker，需 CUSIP→ticker/FIGI 映射（自建，含退市与 share class）；这是主要工程成本，但一次性。
- Licence：美国政府作品/public domain，可自由再分发（整理页口径）。更新：季频（2/5/8/11 月末后发布滚动窗口文件）。
- 与已有语料：已有 13F/Form4 仅 6.2K docs（疑似头部机构/公司子集），官方 bulk 是**全量替代+尾部补齐**，且可构造 crowding、机构增减仓、holder concentration、clone 动量等周频可用（季频更新、周频持仓不变，适合做慢因子/风险暴露而非高频 alpha）。

### 4.2 SEC Insider Transactions Data Sets（Form 3/4/5 官方 bulk）— **A**

- URL：来源综述 https://oqro.io/learn/blog/free-insider-trading-and-congress-data-sources ；结构说明（二手代码文档）https://github.com/luxalgo/market-trackers/commit/242c0d9c9452fcf00c8e31232ea7d906dd0737b4
- 覆盖：2006Q1 至今每季一包 TSV（SUBMISSION/REPORTINGOWNER/NONDERIV_TRANS/HOLDING/DERIV_*），全部 officer/director/10% owner 交易。综述口径覆盖至 2026-09（未核实最新季）。
- 时间戳：交易日 + filing date 双日期（Form 4 须 2 个工作日内申报），PIT 干净，周频截面友好。Ticker：issuer CIK + 交易代码字段，需 CIK→ticker 映射；transaction_code 必须过滤（P/S 才是主动买卖，A/M/F 为授予/行权/扣税，二手综述明确提示）。
- Licence：public domain 同 4.1。更新：季频 bulk；实时增量走 EDGAR 日索引/全文（自建，见 4.5）。
- 与已有语料：同 4.1，全量补尾。Insider cluster buy、净买入强度是与文本因子低相关的经典维度，尤其尾部小盘信息含量高。

### 4.3 Schedule 13D/13G（activist/大股东）— **A-（无官方 bulk，自建解析）**

- 现状：SEC 无 13D/G 结构化 bulk 集（只有 EDGAR 原始 filing）；2024-12 起 XML 化（二手：edgarjure 文档称 XML era filed Dec 2024+），此前为文本/HTML，需解析 Item 4 意图、持股比例、共同申报人。
- 可用工具/参考实现：
  - EdgarTools（MIT）：https://github.com/dgunning/edgartools?utm_source=youraikit&utm_medium=directory&utm_campaign=item ——13F/Form4/13D-G 均解析为 DataFrame，直连 EDGAR，SEC 10 req/s 限制内自跑。
  - Equibles（AGPL-3.0，自托管 MCP 数据平台）：https://github.com/daniel3303/Equibles ——13F、insider、13D/G holder 汇总（GetAllHolders/GetOwnershipSummary 等），活跃维护（结果显示 2026-12 仍更新）；AGPL 对商业闭源使用需法务评估，可作参考实现而非直接嵌入。
  - MaxMil45/Ownership：https://github.com/MaxMil45/Ownership ——PIT ledger + Form4/13D-G 解析 + activist 事件规则（passive→active 等），早期项目（Phase 1），思路可借鉴、成熟度未核实。
- 覆盖/时间戳：全市场 5%+ 持股事件，filing date 到日（13D 触发后 5 个工作日新规口径未在本轮核实，使用前查 SEC 规则）；ticker 经 issuer CIK 映射。
- 与已有语料：**新维度**（activist 进入/被动转主动是强事件信号，尾部公司尤甚），与 13F 慢因子互补。工程量为四类中最高（文本解析+实体消歧），但无 licence 成本。

### 4.4 13F 商业/镜像服务（WhaleWisdom 等）— **B/C（多为便利付费）**

- URL：对比页 https://www.edgar.tools/vs/whalewisdom （竞品口径，价格未核实：WhaleWisdom Standard $300/yr、Pro $500/yr、Enterprise 定制；免费层近 2 年）
- 要点：WhaleWisdom 解析历史至 2001Q1（二手：https://stockmarketstack.com/how-to/get-13f-holdings-as-data ），价值在 2013 前历史 + fund scoring/clone 工具；2013 后与官方 bulk 同源。HF 上未发现可信的 whalewisdom 全量镜像；个人管线快照类（如 https://huggingface.co/datasets/ZanderL1337/financial-data-pipeline ，自述 245 表/200M 行/CC BY 4.0、源含 Finnhub/Reddit/insider）上游再分发权与 PIT 完整性均未核实，评 C，不进生产。
- 判断：除非需要 2013 前 13F 历史，否则官方 bulk + EdgarTools 自建更划算且 licence 干净。

### 4.5 EDGAR 实时增量（Form4/13D-G/13F 日频）— **A（与 bulk 配套）**

- 路径：EDGAR daily index + full-text search + submissions API，fair access 10 req/s、需声明 contact email（二手综述一致口径）。Bulk 季包负责历史回填，EDGAR 日增量负责周频策略的时效（Form4/13D 事件不能等季包）。
- 判断：这是 4.1–4.3 落地的必要组件，工程上一次建成、四类共用（CIK/CUSIP 映射、accession 去重、amendment 处理）。

---

## 五、汇总表

| 数据集 | 类别 | 覆盖量级 | 时间戳 | Ticker 标注 | Licence 商业 | 更新 | 分级 |
|---|---|---|---|---|---|---|---|
| DoltHub post-no-preference/earnings | 预期修正 | 数千只日快照（未核实） | 日快照 | act_symbol 显式 | 未核实（疑 Zacks 上游） | 活跃日更 | A- |
| sovai/earnings_surprise | Surprise | 4,330+ tickers 自述 | 日 | 显式 | 学术免费/商业付费 | HF 版陈旧、实时版周更 | B |
| Estimize | 众包预期 | 2,800+ 只自述，2011 起 | 日 | ticker+CUSIP | 付费机构版 | 日更 | B |
| FMP/Finnhub 等 API | 预期 | 全市场当前值 | 日 | 显式 | 付费计划 | 实时 | B（需自建快照） |
| Zacks 机构版 | 预期/Rank | 全市场 | 日内多次自述 | 显式 | 付费 | 日更 | B |
| Sell-side report HF 集 | 报告文本 | 窄/合成 | 不一 | 弱 | 不明 | 静态 | C |
| AlphaSense/Tegus expert | Expert calls | 300K+ 自述 | 日 | 平台索引 | 企业订阅 | 月增 11K 自述 | B |
| GLG Library | Expert calls | 20K+ 自述 | 日 | 平台索引 | 企业订阅 | 日增自述 | B |
| StockTwits NYU 全量 | 社交 | 550M+ posts 2008–2022 自述 | 秒 | cashtag 结构化 | 未核实 | 静态止于 2022 | A-（licence 待解） |
| Arctic Shift Reddit | 社交 | WSB comments ~93.7M 二手 | 秒 | 无，需匹配 | Reddit 条款受限 | 月 dumps | B |
| Kaggle WSB 集 | 社交 | ~3M 行级 | 秒/日 | 无 | 标注不可信 | 静态 | C |
| zeroshot Twitter sentiment / FinGPT | 社交训练集 | 12K–100K 行级 | 无 | 文本内 cashtag | MIT/混合 | 静态 | C |
| SEC 13F Data Sets | 持仓 | 全市场季频，3.2M 行/季二手 | filing 日 | CUSIP 需映射 | Public domain | 季频 | A |
| SEC Insider Data Sets | Form 4 | 全市场 2006 起 | 交易日+filing 日 | CIK 需映射 | Public domain | 季频+EDGAR 日增 | A |
| 13D/G 自建解析 | Activist | 全市场事件 | filing 日 | CIK 需映射 | Public domain（原始） | EDGAR 日增 | A- |
| WhaleWisdom | 13F 服务 | 2001 起自述 | 季/filing | 已映射 | 付费 | 季频 | B/C |
| Equibles / EdgarTools | 解析工具 | — | — | — | AGPL / MIT | 活跃 | 工具（非数据） |

## 六、对 2,734 只周频截面的建议顺序

1. **立刻建**：SE