# 美股 PV（价量）数据专题调研

日期：2026-12-24。目标 universe 约 2,734 只，周频调仓、5 日持有。价格为 2026 年公开页面/评测所载，采购前复核。

## 结论先行

1. **能做 survivorship-free 正式回测面板的低价源只有两类**：Sharadar SEP（Nasdaq Data Link 商业版，价格未公开需询价）和 EODHD（退市保留 + bulk，但商业 licence $399–499/mo 起，且复权只有 adjusted_close 一列）。Massive/Polygon 保留退市 ticker 历史、flat files 未复权，但个人版 licence 非商业，商业版 Stocks $2,499/mo；且 bars 只 split 复权、无 dividend 复权，要自己用 splits/dividends 端点重建。
2. **原型/交叉验证层**：Tiingo（$50/mo 商业内部用，raw+adj 双列、divCash/splitFactor 随行，性价比最高，但退市覆盖与 entity key 不如 Sharadar 明确）、Alpaca（2016 起，SIP consolidated，adjustment 参数最全 raw/split/dividend/spin-off/all）、Databento EQUS.SUMMARY（未复权 consolidated EOD，但历史仅 2024-07 起；全量 equities 2018 起）。
3. **只能原型、不能进正式面板**：Stooq（个人用、复权口径未文档化、2026 年起脚本访问被门控）、Yahoo/yfinance（退市基本缺失、ToS 禁自动化建库）、Alpha Vantage（个人 licence、单 ticker 请求）、FMP（退市覆盖未证实、商业走 Enterprise 询价）、IEX HIST（单所 2–3% 量、pcap 巨大、公开下载已关闭）、HF/GitHub 转存（licence 不穿透、来源 PIT 不明）。
4. **粒度**：周频策略的 PV 特征（ADV、波动、Amihud、Corwin-Schultz、Roll）全部日频可算；分钟数据只在成本建模校准（VWAP 滑点、开盘/收盘拍卖占比）和事件日研究时需要，不必全 universe 全历史采购。

## 对比表

| 源 | 覆盖/退市 | 历史 | 粒度 | 复权 | 未复权价 | 量口径 | 公司行动 | Licence | 价格 | 限速 |
|---|---|---|---|---|---|---|---|---|---|---|
| Sharadar SEP (Nasdaq Data Link) | 21,000+ tickers 含退市，自称 99% survivorship-free，permaticker | 1998 起 | 日频 | OHLCV split-adjusted；closeadj = split+dividend+spinoff | closeunadj 有 | consolidated（EOD 汇总） | ACTIONS 表：split/dividend/spinoff/收购/delist reason/ticker 变更 | 个人版仅自然人；商业走 Nasdaq 询价 | 个人全历史 $39/mo（SEP）；商业未公开 | bulk zip 下载 |
| EODHD | 150,000+ 全球 tickers，退市保留至退市日，delisted 列表可查 | 美股 1962 起（宣称）/30+ 年 | 日频；1min 2004 起、5min/1h 2020-10 起 | close 原始 + adjusted_close（split+dividend）；OHLC 不复权 | close 有 | 聚合 100+ 源，非交易所直连；WS 为 Cboe EDGX 单所 | dividends/splits/calendar | 个人版 personal use；商业 Internal $399/mo、Enterprise $2,499/mo（另有 $499 报价口径，须确认） | $19.99–99.99/mo 个人版 | 100,000 calls/天加权，bulk=100，1,000 req/min |
| Massive (Polygon) | 退市 ticker 保留全历史并标 inactive，自称 tick 无 survivorship bias | 2003-09-10 起（Advanced 全量） | tick/秒/分钟/日，flat files | bars split-only，可关；永不 dividend 复权；flat files 全未复权 | 有（adjusted=false / flat files） | SIP consolidated，18 所 + TRF | splits/dividends 端点 2008 起 | 个人版 non-business；Stocks Business $2,499/mo | $29/$79/$199/mo 个人版 | 付费不限 calls；免费 5/min、2 年 |
| Tiingo | 80,000+ tickers（美股/ETF/基金/A股），退市可查（includeDelisted）但完整度未量化 | 1962 起 | 日频 EOD；IEX 分钟 | raw + adjOpen/adjClose（split+dividend）双列 | 有 | EOD consolidated 汇总；盘中 IEX 单所 | divCash/splitFactor 随行；dividends/splits 端点 | Power 个人；Commercial 内部用至多 2 开发；再分发另购 | 免费 / $30 / 商业 $50/mo | 免费 50/hr、1,000/天、500 symbols/月；商业 20,000/hr、150,000/天、100GB/月 |
| Alpaca | 美股全量（含退市 bars 可探），ticker 改名 asof 映射 | 2016 起 | 分钟/小时/日 | adjustment=raw/split/dividend/spin-off/all 可组合 | raw 有 | SIP consolidated 100%；免费 IEX 2–3%（历史 SIP 延迟可取） | corporate-actions 端点免费 | 禁再分发；商业用看 Broker API 条款 | Basic 免费 200 req/min；Algo Trader Plus $99/mo 10,000 req/min | 见左 |
| Databento | 20,000+ symbols，EQUS.SUMMARY consolidated EOD | SUMMARY 2024-07-02 起；equities 全量 2018 起（8+ 年） | tick→日，L0–L3 | 未复权（as-traded）；参考数据有 adjustment factors | 有（原生） | SIP consolidated / 各所直连 | 参考 API：公司行动 PIT、security master | 订阅含 licence 费豁免口径，商业条款合同定 | usage-based 按 GB；Standard $199/mo/数据集；Plus $1,750+、Unlimited $4,500+ 年约 | 历史 API 100 req/s 量级 |
| Stooq | 美股日频 bulk：Nasdaq 4,660 + NYSE 4,532 + NYSE American 327 + ETF 3,812；退市不在列 | 个股上市起（AAPL 1984-09） | 日/小时/5min（盘中仅近月） | 未文档化（评测称 split+dividend adjusted，无官方说明） | 无单独列 | 未说明 | 无公司行动文件 | 个人用，禁商业/再分发 | 免费 | 无 API；2026 年起 CSV 脚本访问门控（PoW/验证码） |
| Yahoo / yfinance | 当前上市为主；退市实测 2023 年退市样本 87.4% 无序列、0% 序列止于退市日 | 上市起 | 日/分钟（分钟近月） | Adj Close = split+dividend，锚定现价、历史随新分红重写 | Close 有（auto_adjust 须显式关） | consolidated 汇总 | splits/dividends 接口 | ToS 个人用，禁自动化采集建库 | 免费（非官方） | 激进限流 |
| FMP | 70,000+ 全球证券；退市覆盖未证实 | Premium+ 30+ 年；免费/Starter 5 年 | 日频；1min 仅 Ultimate | close = split-only；adjClose = split+dividend；另有 non-split-adjusted 端点 | 有端点 | 聚合源未明 | dividends/splits calendar+company | 个人版；商业 Enterprise 询价 + Display 协议 | $19/$49/$99/mo（年付口径） | 300/750/3,000 calls/min + 30 天带宽 20/50/150GB；单请求 ≤5,000 bars；bulk 仅 Ultimate |
| Alpha Vantage | 全球股票；退市有 LISTING_STATUS 但价格序列完整度未证实 | 25+ 年日频（Premium） | 日频；分钟 2000 起按月取 | DAILY_ADJUSTED 仅 adj close 一列 + dividend/split 事件列 | 有 | 聚合源未明 | SPLITS/DIVIDENDS 端点 | 个人非商业，商业书面协议 | 免费 25 req/天；Premium $49.99–249.99/mo（75–1,200 req/min） | 单 ticker/请求 |
| IEX HIST | IEX 单所全部 symbol | TOPS 2016-12-12 起、DEEP 2017-05-15 起 | tick pcap（TOPS/DEEP/DEEP+） | 未复权原始 feed | 有 | IEX 单所约 2–3% 全市场量 | 无 | HIST Terms，署名；公开直下已关闭，需联系 IEX | 免费（原） | 文件 2026 年约 12GB/天/feed |
| HF/GitHub 转存 | defeatbeta/yahoo-finance-data：美股价格 37.7M 行 + transcripts/news；余多为 Yahoo/Stooq/商业源转存 | 视源 | 日频 parquet | 随源（Yahoo 口径） | 随源 | 随源 | splits/dividends 表（defeatbeta） | 卡面 ODC-By 但上游 Yahoo/Nasdaq 条款更严，licence 不穿透 | 免费 | HF CDN |

来源：Sharadar [stockmarketstack](https://stockmarketstack.com/tools/sharadar)、[Nasdaq Data Link SEP](https://data.nasdaq.com/databases/SEP)；EODHD [tradingplatformresearch](https://www.tradingplatformresearch.com/market-data/eodhd/)、[stockmarketstack](https://stockmarketstack.com/tools/eodhd)；Massive [tradingplatformresearch](https://www.tradingplatformresearch.com/market-data/massive/)、[stockmarketstack](https://stockmarketstack.com/tools/massive)；Tiingo [官网](https://www.tiingo.com/products/end-of-day-stock-price-data)、[stockmarketstack](https://stockmarketstack.com/tools/tiingo)；Alpaca [ml4t/data 文档](https://github.com/ml4t/data/blob/HEAD/docs/providers/alpaca.md)；Databento [EQUS.SUMMARY](https://databento.com/catalog/us-equities/EQUS.SUMMARY)、[stockmarketstack](https://stockmarketstack.com/tools/databento)；Stooq [stockmarketstack](https://stockmarketstack.com/tools/stooq)；Yahoo [退市实测](https://github.com/luke-bradford/ebull/issues/2284)；FMP [官网定价](https://site.financialmodelingprep.com/pricing-plans)；Alpha Vantage [hyperresearch](https://hyperresearch.ai/guides/alpha-vantage-api)；IEX HIST [signal-lab](https://signal-lab.qdt.ai/datasets/iex-hist)；defeatbeta [HF](https://huggingface.co/datasets/defeatbeta/yahoo-finance-data)。

## 判定：正式面板 vs 原型

**正式回测面板（survivorship-free + licence 可商业 + 复权可审计）**
- 首选 Sharadar SEP 商业版：permaticker 解决 ticker 复用、closeunadj/closeadj/split-adjusted 三列齐、ACTIONS 含 delist reason，bulk 一次拉全。短板：无盘中、商业价不透明、退市覆盖自称 99% 非 100%、delisting return 仍需自己按 ACTIONS 对价处理。
- 备选 EODHD 商业版：bulk 按日拉全市场天然避开"今日名单"偏差，退市保留；短板 OHLC 未复权只有 adjusted_close、聚合源非交易所直连、改名 ticker 旧码为空（FB 空、META 承接全史）需 entity 映射层。
- Massive 商业版适合同时要分钟/tick 成本校准时；日频面板要自己拼 dividend 复权，$2,499/mo 对纯 PV 偏贵。

**原型/验证层**
- Tiingo Commercial $50/mo：raw+adj 双列 + divCash/splitFactor 是最干净的复权审计形态，234 只阶段足够；扩围前实测退市完整度（抽 Form 25 样本核对）。
- Alpaca：2016 后分钟 SIP 做成本模型校准、事件研究；历史太短不做主面板。
- Databento：已有订阅则 EQUS.SUMMARY 做 EOD 对账、分钟/tick 做滑点校准；2018 前无数据。

**禁用作正式面板**：Stooq、Yahoo/yfinance、Alpha Vantage、FMP（退市未证实前）、IEX 单所量、一切 HF/GitHub 转存。共同死因：退市缺失或 licence 不允许商业建库，调参再细也救不回 universe 偏差。

## PV 衍生特征需要什么粒度

全部日频可算，前提是 OHLC 未复权或 split-adjusted 一致、volume 为 consolidated、close 有 total-return 复权版：

- **ADV / dollar volume**：日频 close×volume，20/60 日均值。注意 split-adjusted volume 与未复权价混乘会错位，统一用 split-adjusted 价×split-adjusted 量或原始价×原始量。
- **波动**：close-to-close 日收益（total-return 复权）20/60 日；Parkinson/Garman-Klass 用日 OHLC 即可，效率高于 close-to-close。
- **Amihud ILLIQ** = mean(|r_d| / dollar_volume_d)，日频收益+成交额，横截面流动性主力指标。
- **Corwin-Schultz spread**：日 high/low 两日窗口估计有效价差，月均平滑、负值截零；需 high/low 与 close 同复权口径，隔夜跳空有偏（原论文有调整版）。
- **Roll spread** = 2√(−cov(Δp_t, Δp_{t−1}))，仅 close；协方差为正时无定义，现代大盘股常失效，只作辅助。
- **分钟数据真正需要的场景**：VWAP/参与率滑点校准、开盘跳空 vs 日内收益分解、事件日（earnings/guidance）反应曲线、quoted/effective spread 真值对 Corwin-Schultz 做校准。做法：抽样校准（核心池 + 近 2–3 年分钟，Alpaca/Databento/Massive 任一），不全量采购。

## 落地建议

1. 234 只阶段：Tiingo Commercial 或现有 Databento 先跑，复权口径落库三列（raw / split-adj / total-return）+ 公司行动表，evaluator 只读落库快照。
2. 扩 2,734 只前：Sharadar 商业询价与 EODHD 商业版二选一做主面板，退市抽样审计（Form 25 样本命中率、delisting return 处理）写进验收。
3. 分钟层只做抽样成本校准，不进因子主面板。
