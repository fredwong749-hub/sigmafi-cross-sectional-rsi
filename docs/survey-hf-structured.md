# Hugging Face 美股结构化数据全景普查

日期：2026-12-24。方法：HF 公开 API 按 50+ 关键词检索（stock/OHLCV/fundamentals/13F/insider/short interest/options/factor/XBRL 等）+ 按作者枚举重点发布者 + 读取数据集卡。只查元数据，未下载大文件。下载量为 API 当日值。

分级：**A 现在可用**（licence 干净、来源合法、PIT/覆盖过关）；**B 研究用**（licence/来源/PIT 有坑，或样本/付费墙）；**C 避开**（商业数据转存、无 licence、来源不明）。

## 总判断

1. **SEC 派生数据是 HF 上质量最高的一层**，且 2026 年出现成套 PIT 产品：ZipLime 家族（17 个数据集，Apache-2.0，SEC EDGAR 原始来源，knowledge_date 语义，recipe 代码同仓）。这是本次普查最大发现——基本面/13F/insider/公司行动/证券主数据/行业分类/8-K 事件/earnings 时刻全部有 PIT 版，免费商用。
2. **价格数据恰恰最脏**：下载量最高的几个全是 Yahoo/Alpaca/Finnhub 转存，licence 标注与来源权利脱节，退市缺失。干净价格仍要靠自有 Databento 或采购。
3. **分析师预期在 HF 上不存在**（analyst estimates/consensus 检索无美股结构化集），指数历史成分几乎不存在（只有一个 2024 年停更的小集 + gated 付费集）。这两块公开数据补不了。
4. paperswithbacktest 是付费订阅的橱窗：94 个 gated 数据集，覆盖最全（含 borrow cost、liquid universe、security master、期权日频），但下载绑订阅、licence other，且其价格集退市覆盖被第三方审计质疑（卡片自承退市股仅约 3.5%，全市场约 44%）。

## A 级：现在可用

### ZipLime 家族（Apache-2.0，SEC EDGAR 来源，每日/定期重建）

| 数据集 | 覆盖 | PIT | 大小 | 下载 |
|---|---|---|---|---|
| [company-fundamentals](https://huggingface.co/datasets/ZipLime/company-fundamentals) | 16,206 公司 · 433,717 filings · 97.9M facts · 2009-04–2026-06，XBRL as-reported | 是，filing 公开时间戳，含 pit config | ~25GB | 18,191 |
| [institutional-portfolio-13f](https://huggingface.co/datasets/ZipLime/institutional-portfolio-13f) | 2013Q2–2026Q2 · 16,538 managers，features 10.8M 行 / positions 87.9M / holdings 124M | 是，knowledge_date，修正案 lineage（最长迟 452 天） | features 99MB 起 | 8,018 |
| [insider-trading](https://huggingface.co/datasets/ZipLime/insider-trading) | Form 4/4A，2006–2026 · 17,996 issuers · 9.87M 交易行 | 是，knowledge_date=EDGAR accepted_at | ~9.5GB | 19,847 |
| [corporate-actions](https://huggingface.co/datasets/ZipLime/corporate-actions) | 391,639 分红（3,327 filers）· 5,619 拆股（3,814 filers）· 2005–2026，含 adjustment_factors | 是；**无 ex-date/record/pay date**（公开源没有） | ~238MB | 1,849 |
| [security-master](https://huggingface.co/datasets/ZipLime/security-master) | 23,553 filers · 144,054 identifier spans · 74,814 CUSIP–ticker 对 · 1960–2026 | 是，ticker/名称有效区间 | — | 2,588 |
| [sec-8k-events](https://huggingface.co/datasets/ZipLime/sec-8k-events) | 1,761,353 filings · 3,676,835 item 事件 · 2004-08 至今，accepted_at 精确到秒 + session/next open | 是 | — | 24,701 |
| [earnings-calendar](https://huggingface.co/datasets/ZipLime/earnings-calendar) | 454,611 次 earnings release（时刻到秒）· 258,482 配报告数字 · 2003–2026 | 是（已发生事件，非未来日历） | ~2GB | 4,050 |
| [industry-classification](https://huggingface.co/datasets/ZipLime/industry-classification) | 22,270 filers · SIC→NAICS 自建 15 板块/90 行业 · 2009–2026，带日期 spans | 是；非 GICS（Alphabet/Meta 归 Technology） | — | 1,275 |
| [fund-holdings-nport](https://huggingface.co/datasets/ZipLime/fund-holdings-nport) | 145.6M positions · 17,513 基金 · 月频 · 2019-09–2026-05，含债券/衍生品/空头 | filed_date 语义，中位滞后 57 天 | 大 | 9,131 |
| [insider-sale-notices](https://huggingface.co/datasets/ZipLime/insider-sale-notices) | Form 144，124,886 notices · 2023–2026（卖出前申报） | 是 | 小 | 2,775 |
| [us-short-interest](https://huggingface.co/datasets/ZipLime/us-short-interest) | **不含数据**：FINRA/交易所条款审计报告（为什么不能 Apache 发布） | — | 175KB | 588 |

其余 ZipLime：congress-trading、us-treasury-events、fomc-events、us-economic-events、us-government-contracts、commitments-of-traders，同为 Apache-2.0 PIT 风格。注意：Apache-2.0 只覆盖其汇编/代码，底层 SEC 数据本身是公共领域，商用无碍；但这是单一维护者项目，生产依赖前应 pin revision 并自存快照。

### 因子/特征面板

| 数据集 | 覆盖 | PIT/退市 | Licence | 下载 |
|---|---|---|---|---|
| [OpenSourceAP/CrossSection](https://huggingface.co/datasets/OpenSourceAP/CrossSection) | 212 predictors + 114 placebos，firm-level 面板 5.54M 行 × 211 列 + 日/月组合收益，release 2026.10 | CRSP/Compustat 派生，月频为主 | CC BY 4.0 | 46,915 |
| [tidy-finance/factor-library](https://huggingface.co/datasets/tidy-finance/factor-library) | 179 特征 × 410 万种组合规格的月频多空收益 + 换手 + 8 种价差成本 + 冲击/容量，1960–2025 | OSAP 派生 | CC0 | 8,577 |

tidy-finance 的成本/容量层对 evaluator 校准直接有用（周频成本量级参照）。

### 其他 A 级

| 数据集 | 覆盖 | Licence | 下载 | 备注 |
|---|---|---|---|---|
| [XOOMAR/sec-13f-holdings](https://huggingface.co/datasets/XOOMAR/sec-13f-holdings) | 13F 2020Q4–2026Q3，CSV | SEC 公共领域 | 490 | 无 knowledge_date，ZipLime 更优 |
| [XOOMAR/sec-fails-to-deliver](https://huggingface.co/datasets/XOOMAR/sec-fails-to-deliver) | SEC FTD 全量 | SEC 公共领域 | 2,539 | ~11GB，每日更新 |
| [JohnVeds15/sec-13d-13g-ownership-stakes](https://huggingface.co/datasets/JohnVeds15/sec-13d-13g-ownership-stakes) | 13D/13G 举牌 | CC0 | 1,164 | 每日更新 |
| [eunhoon/us-finra-short-volume](https://huggingface.co/datasets/eunhoon/us-finra-short-volume) | FINRA 日 short volume | CC BY 4.0 | 129 | FINRA 条款下再分发有非商业限制，商用需自查 |
| [Quotelinks/delisted-companies](https://huggingface.co/datasets/Quotelinks/delisted-companies) | 退市公司名单 | CC BY 4.0 | 1,136 | 小表，审计 universe 用 |
| [voigtstefan/sp500](https://huggingface.co/datasets/voigtstefan/sp500) | SPY 订单簿 5 秒聚合，2007-06–2026-11 | MIT | 47,874 | 单票微结构，成本建模参照 |

## B 级：研究用

| 数据集 | 问题 |
|---|---|
| [defeatbeta/yahoo-finance-data](https://huggingface.co/datasets/defeatbeta/yahoo-finance-data)（216,946 下载） | Yahoo 转存，ODC-By 标注盖不住 Yahoo 条款；报表重述、退市缺失。transcripts/news 补覆盖可用，正式面板不用 |
| [paperswithbacktest/*](https://huggingface.co/paperswithbacktest) 94 个 gated 集 | 覆盖最全：Stocks-Daily-Price（20,723 symbols，1962–2026）、Stocks-Daily-ShortBorrowCostStats、Stocks-Daily-LiquidUniverse（每日流动性前 1000 排名，2003–2026）、Stocks-Daily-SecurityMaster、Options-Daily-Price、Stocks-Quarterly-FactorSignals、Stocks-Weekly-EarningSurprise 等。下载绑付费订阅，licence other；价格集退市仅约 3.5%（自承），survivorship 存疑。可作为采购候选评估，不能当免费数据 |
| [FinzData/*](https://huggingface.co/FinzData) 37 个集 | 免费样本 + 付费全量（history bundles $195 起）：sec-financial-statements（近 12 个月年报样本，5,545 公司）、finra-short-interest（近 12 个月）、options-eod-sample、point-in-time-gex-sample。licence other。样本可验质量，全量是采购决策 |
| [bitemporal/sec-xbrl-gaap-fundamentals-pit](https://huggingface.co/datasets/bitemporal/sec-xbrl-gaap-fundamentals-pit) | CC0，4.02M 行全量宣称但 HF 上只有 100 行样本，其余 22 个集合同为样本橱窗。方法学（revision_seq/known_time）可参考 |
| [fabhaus/equities_5m_stockprices](https://huggingface.co/datasets/fabhaus/equities_5m_stockprices) + equities_5m_options | 5 分钟 bars ~13.3k tickers，2024-01–2026-03，278.7M 行，带技术指标/基本面拼接。来源未明说（historical bars APIs），licence other，~478GB。原型可用 |
| [HaiwenWang/sp500-pit-benchmark](https://huggingface.co/datasets/HaiwenWang/sp500-pit-benchmark) | gated manual，~96GB，S&P500 PIT 基准，licence 未标注 |
| [QuantFeatures/us-stocks-quarterly](https://huggingface.co/datasets/QuantFeatures/us-stocks-quarterly) | gated manual，licence other，季度特征面板 |
| [jwigginton/index-constituents-sp500](https://huggingface.co/datasets/jwigginton/index-constituents-sp500) | S&P500 历史成分，2024-02 停更，无 licence，30KB |
| [marilux-data/*](https://huggingface.co/marilux-data) | SPY 期权 EOD 链样本 + 美股 1 分钟样本，licence other，付费橱窗 |
| [Karmane/sec-edgar-sp500-company-fundamentals](https://huggingface.co/datasets/Karmane/sec-edgar-sp500-company-fundamentals) | gated auto，CC BY，仅 S&P500，1.9MB |
| [ryantr/us-equities-sec-fundamentals](https://huggingface.co/datasets/ryantr/us-equities-sec-fundamentals) | PIT 方法学严谨但只有 40 家公司 4 个截面，无 licence |
| [CyberMax-tools/figurewell-sec-xbrl-financials](https://huggingface.co/datasets/CyberMax-tools/figurewell-sec-xbrl-financials) | CC0 SEC XBRL，全历史版 gated |
| [DenyTranDFW/edgar_xbrl_companyfacts](https://huggingface.co/datasets/DenyTranDFW/edgar_xbrl_companyfacts) | GPL，92GB companyfacts 转存，ZipLime 覆盖之 |

## C 级：避开

| 数据集 | 原因 |
|---|---|
| mito0o852/OHLCV-1m（268,552 下载） | Finnhub 商业数据转存，无 licence |
| CryptoSpartan/stocks_bars_1m | Alpaca API 爬取转存，MIT 标注无效，135GB |
| AYUSHKHAIRE/all-stock-market-data-daily-updates（84,577 下载） | 16,893 股日频，来源未声明，CC0 标注不可信，退市/PIT 不明 |
| AmirTrader/YahooFinance / meloqiao/us-stock-data / younginpiniti/us-stocks-daily-all / no-ry/world-stock-prices-daily-updating | Yahoo 类转存，无/假 licence |
| h0d4r1/historical-market-data | Syncster 来源，licence other，无准确性保证 |
| dragonlimited/Dragon-Finance-Equities | 4.4TB 训练语料 chunk，非结构化面板，per-source licence |
| quant-research-dataset（gated） | CRSP/Compustat/OptionMetrics 转存，无 WRDS 授权即侵权 |

## 按需求类别的结论

- **价格（日/分钟）**：HF 无干净全市场集。234 只阶段用现有 Databento；扩围采购或评估 paperswithbacktest 订阅（先审计退市覆盖）。
- **基本面 PIT**：ZipLime company-fundamentals 直接可用，替代 Valuein 免费层/Sharadar 的大部分需求；扩 2,500 只也够。需自验：XBRL 标准化质量、股本/市值字段、与 EDGAR 抽查对账。
- **公司行动**：ZipLime 有分红/拆股/调整因子但无 ex-date——收益计算仍需 Databento 参考数据或采购补 ex-date。
- **指数成分**：HF 基本没有。universe 用流动性排名自建（PIT）或 Norgate 采购。
- **Short interest / borrow**：HF 无免费全量（FINRA 条款限制再分发，ZipLime 审计报告说清了）。FINRA 官方 API 自行落库（注意条款：非商业再分发限制，自用需核条款）；borrow cost 只有 paperswithbacktest gated / ORTEX / S3。
- **13F / insider / 13D-G / N-PORT**：ZipLime 全套 PIT，A 级。
- **分析师预期/修正**：HF 不存在。靠自有 research 语料抽取或采购 I/B/E/S、FactSet。
- **期权**：只有样本和 gated 付费集（paperswithbacktest Options-Daily-Price、FinzData 样本）。自有 ThetaData 继续用。
- **因子面板**：OSAP + tidy-finance，A 级，种子/安慰剂/成本校准齐了。
- **证券主数据/行业**：ZipLime security-master + industry-classification，实体解析的骨架有了（CIK 主键 + ticker 有效区间）。

## 建议动作

1. ZipLime 全套 pin revision 拉快照自存（单维护者风险），基本面/13F/insider/8-K/earnings/security-master 先行。
2. 用 ZipLime 基本面与 Valuein/EDGAR 抽查对账 100 家，验标准化与 PIT 时间戳。
3. paperswithbacktest 只作采购候选：询价 + 退市覆盖审计，不当免费源。
4. 价格、指数成分、borrow、分析师预期四块 HF 补不了，维持原采购计划等 data team。
