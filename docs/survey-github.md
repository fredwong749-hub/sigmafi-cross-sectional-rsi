# GitHub 美股数据项目全景普查（2026-12-24）

方法：GitHub Search API 12 组关键词检索 + 已知项目定向核查 + web search 补元数据。未认证 API 触发 rate limit，部分 star 为搜索快照近似值，标注 ≈。分级：A 现在可用 / B 参考或有坑 / C 避开或已死。

## 总判断

GitHub 上没有"survivorship-free 价格 + PIT 基本面 + 证券主数据"一站式成熟开源库。成熟的是**解析层**（EDGAR）和**研究框架层**（Qlib/alphalens 系）；PIT 基本面引擎 2026 年涌现一批新项目但 star 普遍个位数、未经检验；证券主数据历史映射是最薄弱环节，基本要自建。价格层开源只能靠 vendor client（Databento/Polygon）或 Yahoo 爬取（有 survivorship 坑）。

## A 级：现在可用

### 解析与管线
| 项目 | star | 更新 | licence | 覆盖/PIT | 自托管 |
|---|---|---|---|---|---|
| [dgunning/edgartools](https://github.com/dgunning/edgartools) | ≈3,000 | 2026-12-23 | MIT | 10-K/Q、8-K、XBRL 三表、Form 3/4/5、13F、N-PORT、ADV，1993 起直连 EDGAR；typed objects + DataFrame。PIT 靠 filing 元数据自理；标准化 tag 有误分类报告，关键数字需复核 | 是，进程内库 |
| [jadchaar/sec-edgar-downloader](https://github.com/jadchaar/sec-edgar-downloader) | 733 | 2026-06 | MIT | filings 批量下载 | 是 |
| [Arelle/Arelle](https://github.com/Arelle/Arelle) | 270 | 2026-12-24 | NOASSERTION（Apache 系） | XBRL 校验器，深度校验用 | 是 |
| [daniel3303/Equibles](https://github.com/daniel3303/Equibles) | 259 | 2026-12-18 | AGPL-3.0 | SEC/XBRL/13F/insider/国会/FINRA short/FRED/CFTC/CBOE/日价，74 MCP tools，docker 自托管。AGPL：只跑服务不嵌代码 | 是 |
| [valuein/valuein](https://github.com/valuein/valuein) | 5 | 2026-12-24 | Apache-2.0（SDK） | PIT 基本面数据产品：19,000+ 公司含退市、filing_date+accepted_at、fact 溯源；免费层 S&P500 历史成员，全 universe 付费。数据本身非开源 | SDK 是，数据云端 |

### 因子与研究框架
| 项目 | star | 更新 | licence | 说明 |
|---|---|---|---|---|
| [OpenSourceAP/CrossSection](https://github.com/OpenSourceAP/CrossSection) | — | 2026 release | 代码 GPL-2.0，数据 CC BY 4.0（HF） | 212 predictors + 114 placebos，firm-level 面板；种子因子/安慰剂首选 |
| [microsoft/qlib](https://github.com/microsoft/qlib) | 51,395 | 2026-12-09 | MIT | AI 量化平台，数据层/模型/回测全栈；美股数据需自备（示例以 A 股为主），PIT 靠自建 handler |
| [stefan-jansen/alphalens-reloaded](https://github.com/stefan-jansen/alphalens-reloaded) | ≈1,000 | 2026-12-15 | Apache-2.0 | IC/分位收益/换手因子诊断，维护模式（只修 bug），新工作指向 ML4T Diagnostic |
| [stefan-jansen/zipline-reloaded](https://github.com/stefan-jansen/zipline-reloaded) | 1,952 | 2026-12-01 | Apache-2.0 | Pipeline API 回测，维护模式，自带数据基本不可用（Quandl WIKI 停更 2018） |
| [stefan-jansen/machine-learning-for-trading](https://github.com/stefan-jansen/machine-learning-for-trading) | 22,706 | 2026-12-24 | MIT | 书配套代码，数据 sourcing 到实盘的参考实现集 |
| [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | 32,764 | 2026-12-24 | LGPL-3.0 | 生产级事件驱动引擎，执行层候选，非数据层 |

### 数据接入 client（vendor 官方）
databento-python、polygon-io/client-python（现 Massive）、alpaca-trade-api-python：均为官方 SDK，licence 宽松，数据本身付费。已有 Databento 订阅则直接用其 client + reference data（公司行动 PIT）。

## B 级：参考实现 / 有坑

### PIT 基本面引擎（2026 新项目群，star 个位数，未经检验）
- [broiisapro/edgar-pit](https://github.com/broiisapro/edgar-pit) ★0，2026-12-22，MIT：PIT 基本面 + 8-K 事件，restatement-aware，DuckDB/dbt/FastAPI。设计对路，成熟度未知。
- [tanishhky/chronofund-fundamental-engine](https://github.com/tanishhky/chronofund-fundamental-engine) ★0，2026-12，无 licence：以 SEC acceptance 时刻门控，65 测试。无 licence = 不能用代码，只能读设计。
- [K0D1Z/sp500-quantitative-dataset](https://github.com/K0D1Z/sp500-quantitative-dataset)：S&P500 历史成分反推 + EDGAR XBRL 按 filing date merge_asof + Tiingo 退市价。管线参考，universe 窄。
- [uty101/Cross-Sectional-Factor-Backtester](https://github.com/uty101/Cross-Sectional-Factor-Backtester) ★1，MIT：PIT 因子回测 2010–2026，XBRL 按 filing date join，逐美元成本。设计参考。
- 其他同类：headply/pit-fundamentals、john-connelly-1209/edgar-fundamentals-pipeline、DavRod-Dev/market-data-warehouse、samratsaini275-cyber/Point-in-time-fundamentals-——均为 2026 年个人项目，star ≤4。
- 判断：这一层不要押注任何单一个，读 2–3 个的设计（bitemporal、acceptance 门控、restatement 处理），自建或用 Valuein/Sharadar 数据 + edgartools 解析。

### 证券主数据 / 映射
- [zhuy9/security-master](https://github.com/zhuy9/security-master) ★0，2026-12-24，MIT：约 12k 美股/ETF/CEF，FIGI 主键 + CIK/SIC。当前快照为主，历史有效期弱。
- [diegomdomenig/Veyra](https://github.com/diegomdomenig/Veyra) ★0：Massive/Polygon 数据建 security_master + ticker_map（security_id, ticker, start, end, break/link reason），FIGI/CIK 锚定、ticker 复用切分逻辑值得抄。个人项目。
- [Wenzhi-Ding/Std_Security_Code](https://github.com/Wenzhi-Ding/Std_Security_Code)：ISIN/CIK/CUSIP/GVKEY/PERMNO 静态 link 表（多源自 WRDS，权利存疑），自述静态映射、仅供探索。C 级偏 B，只作交叉核对。
- [howard-lynn-ye/Fin-RSI](https://github.com/howard-lynn-ye/Fin-RSI) security-master skill 文档：(identifier, date) 联合键、company_tickers.json 无日期不可答历史问题、SEC 名称窗口重叠/缺口——设计纪律文档，值得读。
- 判断：历史 ticker↔CIK↔CUSIP↔FIGI 有效期表没有成熟开源源。自建路线：EDGAR cover-page trading symbol + dei:TradingSymbol（2019+）+ Form 25 + OpenFIGI 当前映射 + vendor（Databento symbology）拼装。

### 13F / Form 4 / FINRA 专项
- 13F parser 普遍老旧：CodeWritingCow/sec-web-scraper-13f ★49（2023 停）、mhadam/holdingsparser ★8（2022）。新项目 star 0–2。实际路线：edgartools 或 Equibles 已覆盖 13F/Form4，不要单独引入。
- FINRA short：kovagent/shortkit ★1（2026-12-24，Rust，bundled parquet 夜更）；其余 star 0。官方 API 自行落库更可靠。
- LuxAlgo/market-trackers：EDGAR insider/13F 管线文档详实（CUSIP→OpenFIGI 解析、13F value 单位 2023 前后变化、XML 自 2013-05），实现参考。

### 平台型
- [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) ★≈76,000：100+ provider 统一接口。注意：OpenBB Inc 2026-08 宣布 wind down，repo 转 openbq-org，v5 改 Apache-2.0（v4 及以前 AGPL）。数据 licence 各 provider 自理，PIT 不保证。作数据接入层可选，治理风险（公司已关、非营利接管）。
- [ranaroussi/yfinance](https://github.com/ranaroussi/yfinance) ★26,240，Apache-2.0，活跃：Yahoo 数据，退市缺失 + 重述，原型可用，正式回测禁用。
- [JerBouma/FinanceDatabase](https://github.com/JerBouma/FinanceDatabase)：股票/ETF/指数分类库，universe 候选清单参考，非 PIT。

## C 级：已死 / 避开
- quantopian/zipline ★20,337、alphalens ★4,546、pyfolio：原版 2020 停更，用 -reloaded fork。
- mementum/backtrader ★≈23,400：2024-08 后停更。
- 无 licence 的 PIT 引擎代码：可读不可用。
- WRDS 衍生 link 表转存：权利存疑，不进生产。
- Yahoo 爬取价格库做 survivorship-free 宣称者：退市缺失即不成立。

## 对 SigmaFi 的建议组合

1. 解析层：edgartools（MIT）+ Arelle 校验；13F/Form4 不另引库。
2. 基本面 PIT：Valuein 免费层先跑 234 只；扩围时 Valuein 付费 vs Sharadar 商业版二选一；自建引擎只读 edgar-pit/chronofund 设计不押代码。
3. 因子种子/安慰剂：OpenSourceAP。
4. 因子诊断：alphalens-reloaded 作参照实现，自有 evaluator 为主（账本/成本/多重检验它没有）。
5. 证券主数据：自建，抄 Veyra 的 ticker_map 切分逻辑 + Fin-RSI 的 (id, date) 纪律，锚 FIGI/CIK。
6. 价格：Databento（已有）+ 其 reference data；yfinance 仅原型。
7. OpenBB：暂不引入（治理过渡期 + PIT 不保证），data team 来了再评估作接入层。
