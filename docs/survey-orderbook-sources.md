# 美股 orderbook / tick 数据源分级与价格调研

> 日期：2026-12-24（价格为 2026-09～12 各来源核查时点，见逐项来源）
> 背景：SigmaFi cross-sectional 一周持仓策略，核心池 234 只、扩围约 2,734 只。
> 用途定位：orderbook/tick 在本策略里不是 alpha 主信号源，而是
> (1) 执行成本模型（quoted/effective spread、冲击、参与率、开/收盘竞价）；
> (2) 流动性/微结构特征（深度失衡、价差 regime）；
> (3) 回测成交假设校准。一周持仓决定了**不需要全市场 L3 全历史**，
> 需要的是覆盖对、licence 对、能落库复现的 L1 全市场 + 抽样 L2/L3。

## 0. 证据分级（全文通用）

- **[证实]**：官方文档/价目表、SEC filing、或可复核的实测（文件索引、API 返回）。
- **[宣称]**：厂商营销页自述，未独立复核（如覆盖率、历史完整度）。
- **[二手]**：第三方评测站转述厂商页面，标了核查日期；价格量级可信，细节以厂商页为准。
- **[推算]**：本报告用已引数字做的算术，公式写明。
- **[未证实]**：查不到公开价/条款，需询价或签约前书面确认。

## 1. 先分级：L1 / L2 / L3 到底买到什么

| 级别 | 内容 | 典型 schema/产品 | 能回答的问题 | 不能回答 |
|---|---|---|---|---|
| L0 | bars/统计 | OHLCV-1s/1m、bbo-1s/1m | VWAP、波动、参与率粗估 | 真实价差、排队 |
| L1 | 最优买卖价+量、逐笔成交 | SIP NBBO quotes+trades；Databento `mbp-1/tbbo/trades`；IEX TOPS | quoted/effective spread、成交价 vs mid、滑点校准 | 深度、冲击曲线 |
| L2 | 按价格档聚合深度（通常单所） | Databento `mbp-10`；IEX DEEP；NYSE OpenBook Aggregated | 10 档深度、失衡、冲击粗估 | 订单级排队、撤单行为 |
| L3 / MBO | 逐订单 add/cancel/modify/execute（单所） | Databento `mbo`；Nasdaq TotalView-ITCH；NYSE Integrated/OpenBook Ultra；IEX DEEP+ | 完整重建单所订单簿、队列位置 | 全市场深度（暗池+他所不可见） |

**关键结构事实**：美股没有便宜的"全市场 L2/L3"。L2/L3 都是**单交易所**的簿；
全市场深度要拼 15+ 个 direct feed 自己合成 NBBO/深度。Databento US Equities
宣称打包 15 家交易所 + 30 家 ATS [宣称]（https://databento.com/blog/introducing-databento-us-equities ）。
单所份额决定簿的代表性（2025-07～2026-06，Nasdaq SEC filing 转引）[证实-SEC filing]：
Nasdaq 14.21%、NYSE Arca 10.34%、NYSE 8.2%、Nasdaq Texas（原 BX）0.26%、PSX 0.11%
（https://listingcenter.nasdaq.com/assets/rulebook/nasdaq/filings/SR-NASDAQ-2026-076.pdf ）；
IEX 2025Q3 约 2.9%、2025 年 YTD 约 2.80% [证实]
（https://www.sec.gov/files/rules/sro/iex/2025/34-103947.pdf ），
2026-10 下旬宣称升至 5% 以上 [宣称/二手]（https://www.marketsmedia.com/iex-is-fastest-growing-equities-exchange/ ）。
即：哪怕最大的单所簿也只看得见约 1/7 的成交，L3 特征天然是"单所样本"，
对一周持仓策略做全池 L3 采购，性价比远低于全市场 L1 + 核心池 L2/L3 抽样。

## 2. 总表

| 源 | 粒度 | 覆盖/份额 | 历史起始 | 商用 licence | 价格量级 | 下载方式 |
|---|---|---|---|---|---|---|
| Databento EQUS.MINI | L1 派生 BBO+trades | 多所+ATS 聚合、匿名化 | 2023-03-28 [二手实测] | Standard 个人；商用 Plus 起 | Standard $199/mo；按 GB 另计 | Historical API / batch / flat file |
| Databento EQUS.PLUS/ALL | L1 分 venue（PLUS）；全 feed（ALL） | PLUS=基础 venue+Nasdaq+NYSE+TRF | 未公开证实 | 需单独 licence | 未公开 [未证实] | API |
| Databento XNAS.ITCH | L3 MBO / L2 mbp-10 / L1 | Nasdaq 单所 ~14.2% | 2018-05-01 [二手实测] | 实时商用 $1,690/ firm+$84/user | 按 GB；订阅见下 | API/batch |
| Databento XNYS.PILLAR | L3/L2/L1 | NYSE 单所 ~8.2% | 2018-05-01 [二手实测] | 同上框架 | 按 GB | API/batch |
| Databento XBOS.ITCH | L3/L2/L1 | Nasdaq Texas ~0.26% | 2018 起量级 [未逐项证实] | 同上 | 按 GB | API/batch |
| IEX HIST TOPS | L1 | IEX 单所 ~2.9% | 2016-12-12 [证实-索引] | HIST 条款、署名；商用边界需确认 | 免费 | pcap.gz（当前直下状态有冲突，见 §4） |
| IEX HIST DEEP | L2 聚合全档 | IEX 单所 | 2017-05-15 [证实-SEC/索引] | 同上 | 免费 | pcap.gz |
| IEX HIST DEEP+ | L3 逐订单 | IEX 单所 | 2024-12-09 上线 [证实-SEC] | 同上；实时 DEEP+ 2025-10-01 起收费 | HIST 免费（宣称） | pcap.gz |
| Massive (Polygon) | L1 SIP quotes+trades | 全市场 SIP（CTA/UTP） | 2003-09-10 [证实-官方文件页] | 个人版非商用；Business 商用 | 个人 $29/$79/$199；Business $2,499/mo | REST/WS + S3 flat files |
| Nasdaq Historical TotalView-ITCH | L3 | Nasdaq 单所 | 2014（v5 自 2014-04-08）[证实-官方] | 内部用；分发另收费 | 历史价未公开 [未证实]；实时 $15 非专业/$84 专业 | SFTP/Data Link T+1 日文件 |
| NYSE Daily TAQ | L1 全市场 trades+quotes | Tape A/B/C 全部 | 1993-01-01；毫秒 2003-10-24 起 [二手转官方价目] | 商用订阅 | $3,800/mo（≥12 月）+回溯 $500/内容月 | 日文件（WRDS 学术通道另计） |
| NYSE TAQ OpenBook / Integrated | L2 聚合 / L3 | NYSE 单所 | OpenBook Aggregated 2002-01-24；Ultra 2008-06-02 | 商用 | 历史 TAQ OpenBook $5,000/mo 量级；实时 access $5,000/mo | FTP 日文件 |
| Alpaca | L1 SIP / IEX | SIP 全市场；免费档 IEX 实时 | 2016 起 [证实-官方文档] | 个人交易账户；再分发禁止，商用走 Broker API | Basic 免费；Algo Trader Plus $99/mo | REST 分页 JSON/WS，无 flat file |
| Tiingo IEX | L1（IEX top-of-book+last） | IEX 单所；日均报价 3,800–4,000 只 [宣称] | 盘中 2017-08 起 [宣称-官方页] | Commercial 内部用 ≤2 开发；再分发 $250/$500 | 免费/$30/$50/mo | REST/WS |
| ThetaData 股票 | L1 tick（Pro）；分钟（Value/Standard） | 实时 Nasdaq Basic；CTA/UTP 延迟 15 分钟 [二手] | UTP 名 2012-06；CTA 名（如 SPY）2020-01-01 [二手] | 个人版个人用；Business 股票 $1,500/mo [二手] | 股票 $30/$80/$160/mo [二手] | 本地 Theta Terminal + REST/WS |
| Kaggle/HF/GitHub 转存 | 多为单股/样本/分钟 bar | 不完整 | 不一 | licence 不穿透上游 | 免费 | 直接下载 |

## 3. Databento（已有关系，重点）

### 3.1 Dataset 分工

- **EQUS.MINI**：派生 top-of-book，源自 ATS+RegNMS venue 的 proprietary feed，
  只给聚合 BBO（跨 venue 最优价、量相加含 odd lot），venue 匿名化
  （`publisher_id` 恒为 EQUS.MINI.EQUS、sequence=0、order count 恒 0）[证实-官方文档]。
  Schema：`mbp-1, bbo, tbbo, trades, ohlcv-1s/1m/1h/1d, definition`，无 mbp-10/mbo
  （https://databento.com/docs/datasets/equs-mini ）。
  历史自 2023-03-28 [二手-API 实测]（https://github.com/ashutosh0x/rust-finance/blob/HEAD/docs/databento.md ）。
  含义：这是"类 NBBO"而非 SIP NBBO——含 odd lot、匿名化，做 spread 校准可用，
  但与 SIP 口径对账时会有系统差；且只有约 3.7 年历史，不够长回测的成本 regime 覆盖。
- **EQUS.PLUS / EQUS.ALL**：PLUS 在基础 venue 之外加 Nasdaq、NYSE 与 FINRA TRF，
  分 publisher 给 L1；ALL 再加全部 Cboe 与 Nasdaq 系 venue [二手-代码枚举]
  （https://deepwiki.com/databento/dbn/3.4-publishers-and-data-taxonomy ）。
  需单独 licence、非默认可流式 [二手]（https://github.com/digitbraker/nautilus_trader/blob/HEAD/docs/tutorials/lighter_rwa_composite_mm.md ）。
  历史起始与单价未查到公开证实值 [未证实]——采购前用 `metadata.get_dataset_range`
  / `list_unit_prices` 实测，不要按 MINI 推。
- **XNAS.ITCH**（Nasdaq TotalView-ITCH）：L3 全簿，`mbo/mbp-10/mbp-1/tbbo/trades/
  imbalance` 等；20,000+ symbols [宣称-官方]（https://databento.com/catalog/us-equities ）；
  Nasdaq 份额 2025-01 约 13.03% [宣称-官方页]（https://databento.com/datasets/XNAS.ITCH ），
  与 §1 的 14.21%（2025-07～2026-06）口径不同、量级一致。
  历史 2018-05-01 起 [二手-API 实测，同 rust-finance 链接]。
- **XNYS.PILLAR**（NYSE Integrated）：L3，含竞价 imbalance；历史同为 2018-05-01 起
  [二手-API 实测]。另有 ARCX.PILLAR（Arca，份额 10.34%）、XASE.PILLAR（American）
  [证实-官方数据集清单]（https://databento.com/docs/datasets ）。
- **XBOS.ITCH**：注意改名——现为 **Nasdaq Texas** TotalView-ITCH（原 BX）[证实-官方清单，
  同上]，份额仅 0.26%（§1）。对本策略几乎无代表性，除非做 venue 对照实验，否则不买。
  XPSX.ITCH 同理（0.11%）。
- **XNAS.BASIC**（Nasdaq Basic + NLS Plus）：L1，含 FINRA/Nasdaq TRF 场外成交，
  是补齐"非 lit 成交"的便宜件 [宣称-官方博客]
  （https://databento.com/blog/introducing-databento-us-equities ）。
- **EQUS.SUMMARY**：延迟的 100% 盘中量 + consolidated EOD [宣称-官方博客，同上]，
  非 tick 用途，略。

### 3.2 Schema 体量（决定按 GB 成本）

DBN v3 每条记录字节数 [二手-源码核查]：`mbo` 56 B、`mbp-10` 368 B、
`mbp-1/tbbo` 80 B、`trades` 48 B、OHLCV 56 B
（https://pythonparatrading.com/en/python-trading-course/level-1/professional-market-data-providers/ ）。
推论 [推算]：同一事件流，`mbp-10` 的 billable 体量约为 `mbo` 的 6.6 倍/条，
但 unit price 通常反向定价（见下 CME 例：mbp-10 $0.50/GB vs mbo $1.80/GB），
所以**不能按体量直觉选 schema，必须先跑 `metadata.get_cost`**——该端点免费、
返回 USD 报价 [证实-文档]（https://github.com/tbeason/databentoapi.jl/blob/HEAD/docs/src/guide/historical.md ）。

### 3.3 价格

- **历史按量**：$/GB、无月费，按未压缩 binary 体量计费，CSV/JSON 不另收费；
  新户 $125 credit、6 个月过期 [二手，2026-11-16 核查]
  （https://www.tradingplatformresearch.com/market-data/databento/ ）。
  公开锚点只有 CME：历史自 $0.50/GB（mbp-10），mbo/mbp-1 $1.80/GB、trades/tbbo
  $28/GB [证实-官方 unit pricing PDF]（https://databento-media.s3.us-east-1.amazonaws.com/media/cme-unit-pricing.pdf ）。
  **美股各 dataset/schema 的 $/GB 未公开查到** [未证实]；仅有二手实测称
  XNAS.ITCH `mbo` live unit price $1.44/GB（https://github.com/ashutosh0x/rust-finance/blob/HEAD/docs/databento.md ）。
  若 live=历史×1.2 的 CME 比例成立 [推算]，XNAS mbo 历史约 $1.20/GB——
  只能当量级假设，签约/大额下载前必须用现有账号 `list_unit_prices`+`get_cost` 实测。
- **订阅（US Equities 档）**：Standard $199/mo（月付）、Plus $1,500/mo、
  Unlimited $4,000/mo（后两者年约、另加 licence fee）[二手，2026-12-20 核查厂商页]
  （https://www.ersinvest.com/tools/databento/ ）；CME 档对应 $1,750/$4,500，
  不要混用 [同上]。年化 [推算]：Standard $2,388、Plus $18,000、Unlimited $48,000。
- **订阅含的历史窗口**（US Equities 发布时口径）：Standard 含 7 年 OHLCV、
  12 个月 L0/L1、1 个月 L2/L3，live 无交易所 licence fee [宣称-官方博客 2025-01-13]
  （https://databento.com/blog/introducing-databento-us-equities ）。
  即 Standard 解决不了"多年 L1/L2 历史"，长历史仍要按 GB 或升 Unlimited。
- **Licence**：Standard 为个人使用（≤2 设备）；对外分发需 Plus 以上；
  live Nasdaq TotalView-ITCH 为商用专属，$1,690/firm + $84/user [二手]
  （https://www.tradingplatformresearch.com/market-data/databento/ ）。
  SigmaFi 是公司内部研究：**历史按量下载的内部商用权、以及 Standard 能否用于
  公司研究，公开页口径不一致** [未证实]——这是签约前必须书面确认的第一件事，
  不要默认个人档覆盖公司用途。
- 下载：Historical API `get_range`（小量）、batch job（大量）、flat file；
  live 与历史同 schema [证实-文档]。

### 3.4 对 234 / 2,734 只的量级判断

按 GB 计费的好处是可只买核心池+抽样期。正确流程不是估算，而是：
对候选 (dataset, schema, symbols=234, 近 2–3 年) 与 (2,734, 近 1 年) 各跑一次
`get_cost`/`get_billable_size` 再决策。扩围到 2,734 只做全 L1 tick 的体量参照：
Massive 全市场 quotes flat file 2025 年 1.63 TB、trades 547 GB [证实-官方文件页，§5]；
234 只核心池通常占全市场 quote 消息量的大头（大盘股主导），
所以"234 只 ≈ 全市场成本的 8.6%"（234/2,734 [推算]）是**低估**，真实占比须实测。

## 4. IEX HIST（TOPS / DEEP / DEEP+）

- 粒度：TOPS=L1（top-of-book+last sale）；DEEP=L2 按价聚合全档；
  DEEP+=L3 逐订单（OrderID、amend/cancel/execution）[证实-SEC filing]
  （https://www.govinfo.gov/content/pkg/FR-2025-09-30/html/2025-18950.htm ）。
- 历史：TOPS 自 2016-12-12、DEEP 自 2017-05-15 [证实-文件索引 2026-10-27 核查]
  （https://signal-lab.qdt.ai/datasets/iex-hist ）；DEEP+ 2024-12-09 上线并纳入 HIST
  [证实-SEC]（https://thefederalregister.org/documents/2024-28539/self-regulatory-organizations-investors-exchange-llc-notice-of-filing-and-immediate-effectiveness-of-proposed-rule-chang ）。
  即 DEEP+ 只有约 2 年历史，做不了长 regime。
- 份额：IEX 约 2.8–2.9%（2025），2026 年宣称升至 4.43%（2026-07）乃至 5%+
  （2026-10 下旬）[宣称]（https://www.iex.io/article/iex-market-share-growth ）。
  历史年份份额更低，早期 DEEP 簿尤其薄——用 IEX 深度推全市场冲击会系统性偏。
- 文件大小：2026 年 TOPS/DEEP 单日 8–21 GB、中位约 12 GB/feed；
  2017 年 0.2–1.1 GB/日 [证实-索引实测，同 signal-lab 链接]。
  全量汇总（二手工具统计，2026-03-30）：TOPS 2,414 文件 7,418 GB、
  DEEP 2,244 文件 7,393 GB、DEEP+ 326 文件 2,737 GB，合计 17.5 TB [二手]
  （https://github.com/vargalabs/iex-download ）；均值 [推算] TOPS 3.07、DEEP 3.29、
  DEEP+ 8.40 GB/日。下载全量前先想清楚存储与解析成本——免费的是数据，不是工程。
- 免费条件与当前下载方式（**有冲突，必须实测**）：
  HIST 自 2017 年起为 T+1 免费公开下载 [证实-SEC]；条款要求分发时署名
  "Data provided for free by IEX…" [证实-条款转引，同 signal-lab 链接]。
  一方称 2026-10-27 索引与文件仍可无 key 直下 [证实-实测，同上]；
  另一方称 HIST 页现声明"historical pcap data is not available for direct download"、
  旧 JSON 索引 `/api/1.0/hist` 返回 403、需联系 IEX Market Operations [二手]
  （https://www.natural.inc/open-financial-data/sources/public-markets/iex-hist-pcap-archive/ ）。
  两说可能对应不同时间/路径。**结论：不能把 IEX HIST 写进生产管线假设，
  先实测直下、并邮件确认商用内部使用与署名义务**。实时侧价格参照：
  TOPS 免费、DEEP $500/mo、DEEP+ $2,500/mo fixed fee [宣称-IEX one-pager]
  （https://cdn.prod.website-files.com/696f8ac812dcabe749e3aa8c/696f8ac812dcabe749e3acf4_Market%20Data%20One%20Pager.pdf ）；
  DEEP+ 实时自 2025-10-01 起正式收费 [证实-SEC，同 govinfo 链接]。
- 定位：免费 L2/L3 样本，适合验证订单簿重建代码、深度特征原型；
  不适合作为正式成本模型的唯一依据（单所、份额低且时变、下载通道不确定）。

## 5. Massive（原 Polygon.io，2025-10-30 更名）

- 粒度：L1 SIP——quotes 为 NBBO top-of-book、trades 逐笔，纳秒时间戳，
  覆盖主要交易所+暗池（TRF）[宣称-官方文件页]
  （https://massive.com/docs/flat-files/stocks/quotes ）。
  **没有 L2/L3**。
- 历史：quotes/trades flat files 均自 2003-09-10 [证实-官方文件页]
  （https://massive.com/docs/flat-files/stocks/trades ）。这是所有候选里
  全市场 L1 历史最长且自助可得的。
- 文件量 [证实-官方文件页]：quotes 2025 年 1.63 TB、2024 年 1.31 TB、2022 年 1.71 TB；
  trades 2025 年 547 GB、2024 年 392 GB。折日均 [推算，按 252 交易日]：
  quotes 约 6.5 GB/日（2025）、trades 约 2.2 GB/日（2025），gzip CSV 量级。
  全历史 quotes+trades 落库是十 TB 级工程决策，不是随手下载。
- 档位价 [二手，2026-11-24/12-14 核查厂商页]：Basic $0（EOD、2 年、5 calls/min）；
  Starter $29/mo（15 分钟延迟、5 年、flat files 起）；Developer $79/mo（加 trades、10 年）；
  Advanced $199/mo（实时、加 quotes、20+ 年，**仅非专业个人**）；
  Business $2,499/mo（商用、历史 quotes/trades、实时为 fair market value 而非交易所报价）
  （https://edgrapi.com/blog/polygon-io-api ；https://www.aries.com/docs/guides/massive-api-pricing ）。
  实时全市场 trades+quotes 需 Business 之上加 Full Market feed $1,999/mo + 交易所费，
  合计 $4,498/mo 起 [二手+推算，同 aries 链接]。
- Licence：个人档明确非商用，LLC 自营也算 professional、需 Business [二手转条款，同上]。
  对 SigmaFi：**$199 Advanced 不能用于公司研究**；合规入口是 $2,499/mo Business
  （年付约 $30k），或谈 Enterprise/初创折扣（宣称首年 25%+ off [宣称]）。
- 下载：REST/WS + S3 兼容 flat files（`us_stocks_sip/quotes_v1`、`trades_v1`），
  次日约 11:00 ET 更新 [证实-官方文件页]；flat files 未复权。
- 定位：若要"全市场 L1 长历史 + 商用合规 + 自助"，这是基准价；
  代价是 $2,499/mo 且无深度。只做历史成本校准时，可考虑短期订阅批量落库后停订——
  但停订后留存/使用权须看合同 [未证实]，签约前确认。

## 6. Nasdaq TotalView-ITCH 历史（直购）

- 粒度 L3、单所（份额 §1）。历史产品自 2014 年，T+1 日志经安全网站/SFTP 下载
  [证实-官方]（https://www.nasdaq.com/products/data/equities/nasdaq ）；
  SFTP 目录口径：ITCH 5.0 自 2014-04-08、4.1 自 2010-05-03 [证实-官方说明]
  （http://www.nasdaqtrader.com/content/technicalSupport/specifications/dataproducts/ITCHFTP.pdf ）。
- 实时费（2026）[证实-官方价目表]：非专业 $15/mo、专业 $84/subscriber、
  内部分发 $1,690/firm、外部发 $4,230/firm、non-display $412/subscriber（≤39 人）
  （https://www.nasdaqtrader.com/content/ProductsServices/PriceList/Nasdaq_US_Equities_Price_List_2025_2026_2027.pdf ）。
- 历史文件价：未查到公开价目 [未证实]，走 Nasdaq Data Link/销售询价。
  日文件量级 5–12 GB 压缩、200–400M 消息/日 [二手-GitHub 实测]
  （https://github.com/ArkaKhorchidian/fastitch ）；社区称
  `emi.nasdaq.com/ITCH` 有免登录样本日 [二手，未独立验证 licence]——只可做解析器测试，
  不可默认商用。
- 定位：比 Databento XNAS.ITCH 历史更长（2014 vs 2018），但要自建 ITCH 解析+
  询价签约；除非需要 2014–2018 的 Nasdaq 簿，否则 Databento 归一化更省工程。

## 7. NYSE TAQ 与 OpenBook

- **Daily TAQ**：L1 全市场（Tape A/B/C）trades+quotes；历史 1993-01-01 起，
  毫秒时间戳自 2003-10-24 [二手转官方 2026-10 历史价目]
  （https://druce.ai/hedge-fund-market-data/raw/sources/2026-12-11-nyse-taq-pricing ）。
  商用价 [同上]：订阅 $3,800/mo、最低 12 个月、含 12 个月回溯，
  额外回溯 $500/内容月；一次性买回溯前 12 个月 $3,800/月、其后 $500/月。
  [推算] 买 5 年回溯 = 3,800×12+500×48 = $69,600；10 年 = $99,600（一次性口径）。
  学术通道 WRDS（机构订阅，价格不公开）[二手]（https://guides.nyu.edu/wrds/datasets ）——
  SigmaFi 非学术机构，不能假设可用。
- **TAQ OpenBook / Integrated**（单所 L2/L3）：历史价目同表列
  TAQ NYSE OpenBook $5,000/mo、TAQ NYSE Integrated $5,000/mo（历史自 2015-12-07）、
  Arca Integrated $3,000/mo 等 [二手转官方，同 druce 链接]。
  OpenBook Aggregated 历史自 2002-01-24、Ultra 自 2008-06-02，FTP 日文件、
  次日约 01:00 ET 可用 [二手]（https://legalclarity.org/nyse-openbook-versions-pricing-and-how-traders-use-it/ ）。
- 实时 OpenBook 费 [证实-SEC exhibit 价目]：access $5,000/mo、专业 $60/device、
  非专业 $15/device、再分发 $3,000/mo、non-display $6,000/类（上限 $18,000）
  （https://www.sec.gov/files/rules/sro/nyse/2022/34-95442-ex5.pdf ）。
- 定位：TAQ 是学术界 L1 真值标准、历史最长，但商用价（$3,800/mo 起+回溯费）
  对一周持仓策略明显过重；只有当需要 2003–2016 的全市场 L1 做长 regime
  成本研究、且 Massive Business 口径不被接受时才考虑。OpenBook 历史长
  （2002 起 L2）是其独有价值，但 $5,000/mo 量级只适合专项研究预算。

## 8. Alpaca

- 粒度 L1：SIP（CTA+UTP consolidated）quotes/trades/bars；免费 Basic 实时仅 IEX、
  SIP 历史可取但最近 15 分钟不可用；Algo Trader Plus $99/mo 实时全所、
  历史 API 10,000 calls/min（Basic 200/min）、WS 不限 symbol [证实-官方文档]
  （https://docs.alpaca.markets/us/v1.4.2/docs/about-market-data-api ）。
- 历史自 2016 年（两档相同）[证实-官方，同上]。无 L2/L3。
- 下载：REST 分页 JSON，无 flat files [二手]（https://stockmarketstack.com/tools/alpaca-market-data ）——
  2,734 只多年 tick 分页拉取是吞吐与限速工程，先算 calls 再承诺。
- Licence：绑定交易账户的个人数据计划；再分发/商用走 Broker API 条款、
  价格另议 [未证实公开价]。$99 档不能默认覆盖公司研究用途。
- 定位：原型与交叉验证极佳（免费档就能拉 2016 起延迟 SIP 历史做成本校准样本）；
  正式面板需先解决商用 licence 与批量吞吐。

## 9. Tiingo IEX

- 粒度 L1：IEX top-of-book（best bid/ask+量）+last，纳秒分辨率宣称；
  日均报价 3,800–4,000 只、盘中历史自 2017-08 [宣称-官方产品页]
  （https://www.tiingo.com/products/iex ）。注意 3,800–4,000 < 扩围池 2,734 只
  的表面覆盖没问题，但 IEX 单所报价在小盘股上稀疏/陈旧，且官方页称
  对低流动性票有 proprietary enrichment（`tngoLast` 标记）[二手转述]
  （https://druce.ai/hedge-fund-market-data/raw/sources/2026-12-11-tiingo-iex-docs ）——
  做 spread 真值时必须剔除/标记 enrich 行。
- 价格 [证实-官方页]：Free $0（50/hr、1,000/天、1 GB/月）；Power $30/mo
  （10,000/hr、100,000/天、40 GB，个人）；Commercial $50/mo
  （20,000/hr、150,000/天、100 GB，内部用）；再分发 $250/mo（初创）/$500/mo（企业）
  （https://www.tiingo.com/products/iex ）。
- Licence：Commercial 是候选里最便宜的明确内部商用档（≤2 开发 [二手]
  https://stockmarketstack.com/tools/tiingo ）；但 IEX 原始字段权益可能需与 IEX
  另签 market data agreement [二手]（https://massive.com/compare/massive-vs-tiingo ）——确认后再落库。
- 定位：EOD 面板已在用 Tiingo 的话，IEX L1 是顺手附加项；但单所 L1
  不能替代全市场 NBBO 做正式成本模型。

## 10. ThetaData 股票 tick

- 粒度：股票 Pro 为 tick 级、Value/Standard 为 1 分钟 [二手转官方订阅页]
  （https://github.com/carsynstephenson16-lang/options-validator/blob/HEAD/.research/02_licensing.md ）；
  即"股票 tick"只有 Pro 档。无 L2/L3（其强项是 OPRA 期权 NBBO，非本任务范围）。
- 覆盖口径 [二手]：实时为 Nasdaq Basic 而非 consolidated tape，
  CTA/UTP 延迟 15 分钟；UTP 上市名历史自 2012-06、CTA 名（如 SPY）自 2020-01-01
  （https://stockmarketstack.com/tools/thetadata ）。这个上市地分裂对 2,734 只池
  是硬伤：NYSE 上市名长历史缺失。
- 价格 [二手，2026-09-26 核查]：股票 Value/Standard/Pro $30/$80/$160/mo；
  Business 股票 $1,500/mo（年付 -20%）[同上]。个人档仅个人投资用 [同上]。
  另有来源对股票档价格映射提出异议 [二手]（同 options-validator 链接），
  以官网 pricing 股票 tab 实测为准。
- 下载：须本地运行 Theta Terminal（Java）再经 REST/WS 取数 [二手]
  （https://optionsstack.com/tools/thetadata/ ）；并发请求 2/4/8 按档 [二手]。
  批量回填 2,734 只的吞吐受并发与 terminal 稳定性约束。
- 定位：已有 ThetaData 期权订阅时可顺带评估股票 Pro；单为股票 tick 新购，
  覆盖口径与 licence 都不如 Massive Business / Databento 干净。

## 11. Kaggle / Hugging Face / GitHub 转存 tick 集

- 形态：以单股样本（LOBSTER 派生，如 Kaggle AAPL 2014 order book [二手]
  https://github.com/jayadityavetsa/queue-reactive-limit-order-book-market-simulator/blob/HEAD/DATASETS.md ）、
  分钟 bar 转存（HF 上 Alpaca 抓取的 2016 起 1 分钟 bar、约 53.8 GB [二手]
  https://www.natural.inc/open-financial-data/collections/market-and-tick-data/ ）、
  解析器+样本日（GitHub ITCH/IEX 工具链，数据仍指向交易所原站）为主。
  未发现覆盖 234/2,734 只、多年的全市场 L1/L2/L3 转存集 [本调研检索结论]。
- Licence：上传者标的 CC0/CC-BY/MIT 只约束其整理行为，**不穿透上游**
  （交易所/Polygon/Alpaca/LOBSTER 原始条款仍在）；LOBSTER 本身学术免费、
  商用需 licence [二手，同 DATASETS.md 链接]。来源 PIT、复权、退市处理普遍不明。
- 定位：只可用于解析器开发、特征原型、教学样本；**禁止进正式回测面板与成本模型**，
  与 survey-pv-data.md 对转存集的结论一致。

## 12. 对 SigmaFi 的分级建议（234 → 2,734）

1. **正式成本模型主源（L1 全市场）二选一，先谈 licence**：
   - Massive Business $2,499/mo：2003 起 SIP quotes+trades flat files，
     自助、商用明确；适合一次性批量落库 2016/2018 起核心池+扩围池 tick，
     再聚合为日级 spread/冲击特征长期留存（留存权签约确认）。
   - Databento 按 GB（EQUS.PLUS/ALL 或 XNAS.BASIC+EQUS.MINI 组合）：
     若内部商用权与 $/GB 实测后总价低于 Massive 年费，且接受 2018/2023 起的历史下限，
     工程上与现有 Databento 关系一致。决策前必跑 `get_cost` 三组对照
     （234 只×3 年 L1、2,734 只×1 年 L1、234 只×1 年 mbp-10）。
2. **L2/L3 抽样层（核心池、近 1–3 年、事件窗）**：Databento XNAS.ITCH `mbp-10`
   （+必要时 XNYS.PILLAR）按 GB 买抽样，不买全历史全池；
   IEX DEEP/DEEP+ 免费样本做解析与特征原型（先实测下载通道）。
3. **原型/交叉验证层（免费或近免费）**：Alpaca Basic 延迟 SIP 历史（2016 起）、
   Tiingo Commercial $50/mo IEX L1（若 EOD 已采购）、IEX HIST 样本。
   这一层产出只能标"原型"，不能进 evaluator 正式成本假设。
4. **不买**：NYSE TAQ/OpenBook 直购（$3,800–5,000/mo 量级，一周持仓用不上其长历史溢价）、
   Nasdaq Historical ITCH 直购（除非要 2014–2018 簿）、XBOS/XPSX（份额 <0.3%）、
   ThetaData 股票单购、一切转存集进正式面板。
5. **签约前书面确认清单**：(a) 公司内部研究（non-display）是否覆盖、人数/设备上限；
   (b) 停订后历史数据与派生特征的留存/使用权；(c) 派生数据（spread/冲击特征）
   能否进模型与对外材料；(d) Databento 美股 $/GB 与 EQUS.PLUS/ALL 历史起始实测值；
   (e) IEX HIST 当前下载方式与商用条款。

## 13. 未证实 / 待实测清单

- Databento 美股各 dataset/schema 历史 $/GB、EQUS.PLUS/ALL 历史起始与价。
- Databento Standard/按量历史对公司内部研究的 licence 覆盖。
- IEX HIST 当前直下可用性（两说冲突）与商用内部使用边界。
- Nasdaq Historical TotalView-ITCH 历史文件价。
- Alpaca Broker API 商用数据价；ThetaData 股票档现价（来源冲突）。
- Massive Business 停订后留存权、初创折扣适用条件。
