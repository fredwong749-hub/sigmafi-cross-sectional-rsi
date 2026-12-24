# 免费美股 tick / orderbook 数据集调研与验证

日期：2026-12-24。范围：Hugging Face（HF）、GitHub、Kaggle，以及这三处数据集的上游官方样本（Nasdaq EMI、NYSE TAQ、LOBSTER、IEX HIST、FI-2010 Fairdata）——不查上游就无法判断"是否转存商业数据"。

## 结论先行

1. **不存在免费、合法、可商用、连续多年的全市场美股 L2/L3 订单簿。** 免费的东西只有四类：(a) 交易所官方样本日（Nasdaq ITCH、NYSE TAQ）；(b) 学术样本/基准（LOBSTER 2012-06-21 单日、FI-2010 芬兰 5 股 10 天）；(c) 单票聚合派生（voigtstefan/sp500，SPY 5 秒，2007–2026）；(d) 第三方转存商业 feed（HF/Kaggle 上绝大多数 tick/quotes），licence 标签缺失或与上游条款冲突，**不能因为挂在 HF/Kaggle 上就当开源用**。
2. **对 SigmaFi 横截面（~1 周持有）真正有用的只有成本/流动性参照**：voigtstefan/sp500 给 SPY 的 spread/depth/signed volume 长历史，可校准交易成本模型；Nasdaq ITCH 样本日（22 天、全 symbol、L3）+ NYSE TAQ 样本日（全市场 trades+NBBO）可做执行/冲击的横截面快照估计。没有任何免费源能支撑横截面 tick 级 alpha 训练。
3. **voigtstefan/sp500 登记基本属实，但有三处要修正 data-catalog**：覆盖是 2007-06-27–2026-11-23、4,876 个交易日（不是笼统的"2007–2026"）；只是 **Nasdaq 单一 venue** 的 SPY（LOBSTER 重构），不是全市场合并簿；MIT 标签盖不住上游 LOBSTER 的授权——它是商业数据的聚合派生，商用前需法务确认（详见 §2）。
4. HF 上美股相关 orderbook/tick 结果被 Polymarket/加密/A股淹没；剔除后美股真货只剩：albertbn 的 Alpaca-IEX 转存（单日文件、2026-11/12）、akhilcv/iex-tops-trades、scapino/taq-sp500、LOBSTER 样本镜像（y7pan / totalorganfailure / Ayrus-1007）、shanehans/FI2010、walkacross/orderbook（来源不明）、ticksstart 的 CME 期货 MBO 单日。**无一带可信的商用 licence。**

## 1. 方法与限制

- HF API：`huggingface.co/api/datasets?search=` 依次查 orderbook / order book / tick / itch / iex / lobster / FI-2010 / limit order / nasdaq / microstructure / intraday / quotes / trades（每词 limit=50，按 downloads 排序）。**中途触发 HTTP 429**（iex、microstructure 两词未返回完整结果），按规则本轮不再请求 HF：因此 voigtstefan/sp500 的 HF 文件清单/总大小/小样本直下**未能在本轮实测**，改用作者本人的 Tidy Finance 博客（生产代码+字段定义+示例输出）+ 作者 GitHub 上同 schema 的 1 秒样本 parquet 实测 schema（§2）。HF 直下验证需父 agent 稍后单开一轮（注意作者博客明确警告：逐日循环请求 HF API 会触发 429，要指数退避）。
- Kaggle：公开 API `kaggle.com/api/v1/datasets/list?search=` + `view/<ref>` 查 limit order book / tick data stock / lobster / fi-2010 / nasdaq itch / iex / taq。
- GitHub：API search repositories 查 NASDAQ ITCH / LOBSTER sample / FI-2010 / IEX pcap / tick dataset。
- 官方目录实测：Nasdaq EMI 目录页、NYSE TAQ 样本目录（只读 listing，未下大文件）；小样本只下载了 1.3 MB 的 SPY 1 秒 parquet。

## 2. 重点验证：voigtstefan/sp500

URL：https://huggingface.co/datasets/voigtstefan/sp500
作者：Stefan Voigt（Tidy Finance / lobsteR 包作者），源自 Hautsch–Menkveld–Voigt 的 VIX shock 工作论文，原始数据为 **LOBSTER 重构的 Nasdaq SPY 订单簿（50 档）**，聚合为 5 秒快照后发布。本地 survey-hf-structured 此前登记 downloads≈47,874、MIT、2007-06–2026-11。

### 2.1 覆盖与粒度（作者博客 2026-11-26 更新版，revision c06c532 重建）

- Symbol：**仅 SPY**，且仅 Nasdaq venue 的簿（SPY 在 NYSE Arca 上市、在各 venue 交易；这里只有 Nasdaq 一家的 displayed 簿与成交，量不是全市场量）。
- 时间：2007-06-27（LOBSTER 首日）–2026-11-23，4,876 个交易日；常规时段 09:30–16:00 ET（early close 到 13:00）。
- 粒度：5 秒一格，每日一文件 4,680 行（early close 2,521 行），共约 22.8M 行。原始 24.5B 条消息聚合而来。
- 已知缺口：2019 年起 85 天 LOBSTER 文件在收盘前截断（78 天照收、7 天无数据剔除），dataset card 列了清单——用尾盘数据时必须查。
- 大小：HF 总大小本轮未实测（429）；按同 schema 1 秒样本 23,400 行=1.3 MB 折算，5 秒日文件约 0.26 MB、全集约 1.3 GB（估算，非实测）。
- 更新状态：2026-11-26 重建版（修了 signed volume 等清洗 bug，新增 5 列）；是否定期续更未承诺——data-catalog 登记的"定期"应改"不定期/论文驱动"。

### 2.2 真实字段（14 列，博客定义 + GitHub 同 schema 样本实测一致）

实测样本：`tidy-finance/blog` 仓库 `SPY_2010-05-06_1s.parquet`（1.3 MB，23,400 行，闪崩日 1 秒版，同一套清洗代码），pyarrow 读出 schema 与首行如下。HF 5 秒版字段相同（博客示例输出 46,800×14 证实）。

| 字段 | 类型 | 单位/定义 | 陷阱 |
|---|---|---|---|
| ts | timestamp[us, UTC] | 区间**结束**时刻 | **纽约墙钟时间打 UTC 标签**：09:30:05 ET 存成 09:30:05 UTC。与其他数据 join 前必须先剥标签按 America/New_York 解释，否则错位 4–5 小时 |
| midquote | double | USD，区间末 best bid/ask 中点；halt 时保持末值 | 没有 bid/ask 分开列，只能由 mid±spread/2 近似还原 |
| signed_volume | double（可空） | 股，买方发起−卖方发起净量；hidden 成交按相对 midquote 定向，恰在 mid 的不定向 | **无成交区间为 NaN 不是 0**；旧版有 bug（mid 处 hidden 成交使整格变 0），只用 c06c532 之后版本 |
| trading_volume | double | **USD**（股×价），含未定向成交 | 不是股数；与 signed_volume（股）单位不同，别直接相除 |
| depth0_ask / depth0_bid | double | 股，best 价位时间加权平均量 | 时间加权故为小数 |
| depth5_ask / depth5_bid | double | 股，距 best 价 5bp 内 visible 量时间加权 | 仅 visible，hidden 流动性不在内 |
| spread | double | **bp**，相对 midquote 的时间加权平均 | 不是美分；halt 区间为 NaN |
| midpoint_volume | double | USD，恰在 mid 成交的 hidden 量（trading_volume 中未定向部分） | |
| n_messages / n_trades | int32 | 区间内订单簿消息数 / 成交笔数（visible+hidden） | |
| halted | bool | 区间与停牌重叠（spread/depth 为 NaN，midquote 保持） | 含 2020-03 四次熔断 |
| depth5_truncated | bool | 50 档不够覆盖 5bp 时为 true | 作者称**全集恒为 false**（SPY 5bp 内远少于 50 档） |

实测首行（2010-05-06 09:30:01）：midquote=116.295，signed_volume=−10,354 股，trading_volume=$4,111,230，spread=1.14bp，n_messages=3,074，n_trades=142。量级自洽（闪崩日开盘 1 秒 $4.1M、约 3.5 万股）。

### 2.3 Licence 与转存判定

- HF 标签 MIT（本地登记），但**内容是 LOBSTER 商业授权数据的聚合派生**：LOBSTER 条款下订阅数据再分发权利不明，作者以 MIT 发布聚合量是否经 LOBSTER 许可，公开材料未说明。判定：**转存商业数据的派生品，MIT 标签只覆盖作者的聚合劳动，不自动授予上游权利**。内部研究/成本校准风险低；若 SigmaFi 商用产品直接依赖或再分发，需法务确认或向作者/LOBSTER 询权。
- 可下载性：博客给出 `tidyfinance::download_data(domain="Tidy Finance", dataset="high_frequency_sp500", start_date, end_date)` 按日拉取，示例输出真实存在；HF 页面作者主页显示近期更新过该数据集。直下实测因 429 未做（见 §1），建议父 agent 用退避重试下 1 个日文件核对行数=4,680、字段=14。

## 3. 官方/学术样本（上游直供，最干净）

| 名称/URL | 覆盖 symbol 与时间 | 粒度 | Licence | 大小 | 更新 | 转存? |
|---|---|---|---|---|---|---|
| Nasdaq EMI ITCH 样本 https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/ | 全 Nasdaq 交易 symbol（含 NYSE 上市股在 Nasdaq 的簿）；**22 个样本日**：2019 年 6 天（01-30,03-27,07-30,08-30,10-30,12-30）+2020-01-30+2018-10-18/2021-07-13/08-13+2025-11-28,12-08–12,16–18+2026-05-15,05-18,06-12（目录实测 2026-12-24） | TotalView-ITCH 5.0 原始二进制，纳秒，L3 order-by-order（add/execute/cancel/delete/replace/trade/halt/LULD） | 目录无条款；Nasdaq 行情通常需授权，**再分发不明** | 单日 3.5–17.9 GB gz，全目录约 185 GB；另有 BX（约 12 天，0.4–1.7 GB/天）、PSX 子目录 | 不定期加样本日（2025–26 明显加密） | 否，官方直供；但用≠可再分发 |
| NYSE Daily TAQ 样本 https://ftp.nyse.com/Historical%20Data%20Samples/DAILY%20TAQ/ | **全市场**（Tape A/B/C 合并）全部 symbol；样本日 2026-07-01、07-02（另有 2022 年 admin 文件） | tick trades + NBBO/BBO quotes（SIP 合并，非单 venue） | 样本目录无明示条款；正式 TAQ 需签 NYSE 协议 | trades 4.4 GB/天 gz，NBBO 9.6–12.7 GB/天，BBO 分片合计约 8 GB/天（目录实测） | 样本日不定期刷新 | 否，官方直供 |
| LOBSTER 免费样本 https://lobsterdata.com （legacy: php.lobsterdata.com） | AAPL/AMZN/GOOG/INTC/MSFT 全天 + AAPL/MSFT/SPY 09:30–10:30，**仅 2012-06-21 一天** | message（纳秒事件，6 列）+ orderbook（每事件后簿，1/5/10 档全天、30/50 档首小时） | 无公开 licence；学术订阅 £4,897/年（第三方报道），样本再分发权利未明示 | 单股单日 10 档约 74 MB 未压缩，15.6–25 万行/股 | 冻结（2012 样本） | 否，官方样本；HF/Kaggle 镜像才是转存 |
| FI-2010 https://etsin.fairdata.fi/dataset/73eb48d7-4dbc-4a10-a52a-da745b47a649 | **非美股**：Nasdaq Nordic（赫尔辛基）5 股 Kesko/Outokumpu/Sampo/Rautaruukki/Wärtsilä，2010-06-01–14 共 10 天 | L2 10 档，事件驱动，每 10 事件采样，约 394k 样本（原始约 4M 消息）；144 特征+5 标签，**已归一化、原簿不可还原、无时间戳** | **CC BY 4.0**（Fairdata 登记） | BenchmarkDatasets.zip 1.86 GB，下载需 Etsin token | 冻结（2017/18） | 否，学术发布；唯一真正开放 licence 的 LOB 基准，但与美股无关 |
| IEX HIST（TOPS/DEEP pcap）https://www.iex.io/products/equities/market-data-connectivity/pcaps | IEX 单 venue 全部 symbol；TOPS 自 2016-12-12、DEEP（价格聚合深度）自 2017-05-15 | tick 级 pcap.gz，T+1 | IEX Historical Data Terms：分发须带规定署名文本，IEX 保留专有权利 | 约 12 GB/天（2026，第三方核查） | **状态冲突**：曾免费直下；现 HIST 页称 pcap 不再直接下载、旧 JSON 索引 403、需联系 Market Operations（本轮实测旧 URL 301 到 pcaps 页） | 否，官方；但当前获取路径不通 |

要点：Nasdaq ITCH + NYSE TAQ 样本日是免费源里**唯一全 symbol 真 tick**，但只有样本日、且 licence 都是"能下、权利未明"。做横截面冲击/成本的截面估计够用，做时序训练不够。

## 4. Hugging Face（API 搜索结果，剔除加密/Polymarket/A股后）

| 名称/URL | 覆盖 | 粒度 | Licence 标签 | 大小（行数级） | 最后更新 | 转存判定 |
|---|---|---|---|---|---|---|
| voigtstefan/sp500 https://huggingface.co/datasets/voigtstefan/sp500 | SPY（Nasdaq 簿）2007-06-27–2026-11-23，4,876 天 | 5 秒聚合 14 列（§2） | MIT | 约 22.8M 行，约 1.3 GB（估） | 2026-11-26 重建 | **是**，LOBSTER 派生 |
| albertbn/alpaca-iex-raw-quotes-YYYY-MM-DD 及 -trades-（系列） https://huggingface.co/datasets/albertbn/alpaca-iex-raw-quotes-2026-12-11 等 | 全 symbol IEX 单 venue；单日文件：2026-11-16–20、12-07–11 等 | tick quotes（10M–100M 行/天）/ trades（100K–1M 行/天）parquet | 无 | 见左 | 2026-12-17 | **是**，Alpaca 免费 IEX feed 转存；Alpaca 条款限个人非商用、禁止再分发。IEX 量约占全市场 2–3%，quotes 只是 IEX BBO 不是 NBBO |
| akhilcv/iex-tops-trades https://huggingface.co/datasets/akhilcv/iex-tops-trades | IEX TOPS trades，symbol/时间未在元数据明示 | tick trades parquet | 无 | 1M–10M 行 | 2026-11-27 | **是**（IEX/Alpaca 系转存推定），来源未声明 |
| scapino/taq-sp500 https://huggingface.co/datasets/scapino/taq-sp500 | 名义 S&P 500 TAQ，时间未明示 | tick（推定 trades/quotes）parquet | 无 | 1M–10M 行 | 2026-11-23 | **高度疑似转存** WRDS/NYSE TAQ——TAQ 无免费再分发路径，勿用 |
| y7pan/lobster-data https://huggingface.co/datasets/y7pan/lobster-data | LOBSTER 样本文件原样：AAPL/AMZN/GOOG/INTC/MSFT/SPY 2012-06-21，1/5/10/30/50 档 | L3 message+orderbook CSV | 无 | 未标 | 2026-07-15 | **是**，官方样本镜像；不如直接去 LOBSTER 下 |
| totalorganfailure/lobster-data https://huggingface.co/datasets/totalorganfailure/lobster-data | 同上推定（downloads 3,271 为同类最高） | 同上 | 无 | 未标 | 2025-10-15 | **是**，镜像 |
| Ayrus-1007/lobster-data https://huggingface.co/datasets/Ayrus-1007/lobster-data | 同上推定 | 同上 | 无 | 未标 | 2026-09-18 | **是**，镜像 |
| shanehans/FI2010 https://huggingface.co/datasets/shanehans/FI2010 | FI-2010（芬兰 5 股 10 天） | 归一化 L2 10 档 CSV | 无标签（上游 CC BY 4.0） | 100K–1M 行 | 2026-06-08 | 镜像，但上游 CC BY，合法；仍非美股 |
| walkacross/orderbook https://huggingface.co/datasets/walkacross/orderbook | 来源/symbol/时间元数据全缺 | CSV | 无 | 100M–1B 行 | 2025-03-31 | **不明**，无 provenance 不可用 |
| ticksstart/cme-*-futures-order-book-mbo-1-day（NQ/MNQ/ES/GC/MGC） https://huggingface.co/datasets/ticksstart/cme-nq-futures-order-book-mbo-1-day 等 | CME 期货单日（非股票） | MBO L3 tick parquet | other | 10M–100M 行/个 | 2026-12-21 | **疑似转存** Databento/CME；期货成本参照可看，licence 不明 |
| venvoo/china-a-share-l2-level2-limit-order-book-tick-data | A股 L2（非美股，HF orderbook 搜索下载量第一 356k） | L2 tick | other | >1T 行级 | 2026-12-24 | 非本范围，仅说明 HF 搜索噪声构成 |
| sammyliu/synthetic-sp500-ticks-v1 | 合成数据 | tick parquet | CC BY 4.0 | 10B–100B 行级 | 2026-09-06 | 合成，排除 |

HF 搜索的系统性结论：`itch` 一词在 HF 上几乎全是游戏（itch.io），无 Nasdaq ITCH 数据集；`lobster` 多为龙虾图片，金融真货只有样本镜像；`TAQ` 多为语言学数据集，真 TAQ 只有 scapino 一个且无 licence。**HF 上没有合法的全市场美股 L2/L3。**

## 5. Kaggle / GitHub

| 名称/URL | 覆盖 | 粒度 | Licence | 大小 | 更新 | 转存判定 |
|---|---|---|---|---|---|---|
| Kaggle 竞赛 Optiver - Trading at the Close https://www.kaggle.com/competitions/optiver-trading-at-the-close/data | Nasdaq 约 200 股（**匿名 stock_id**），约 481 天，每日最后 10 分钟收盘竞价 | 10 秒级快照：竞价 imbalance/reference/matched + 非竞价簿 best bid/ask/wap，约 5M 行，train.csv 641 MB | **Competition Use Only**（规则明示）；Kaggle 上 vbjchen 镜像标 Apache 2.0 与竞赛条款冲突 | 641 MB | 2023 竞赛，冻结 | 官方竞赛数据，但**仅限竞赛用途**，匿名化使横截面 join 不可能 |
| Kaggle praanj/limit-orderbook-data https://www.kaggle.com/datasets/praanj/limit-orderbook-data | FI-2010 镜像（描述自认引 Fairdata） | 归一化 L2 10 档 | CC BY 4.0 | 约 940 MB（view 口径） | 2021-03-30 | 合法镜像（上游 CC BY） |
| Kaggle vincentmaladiere/fi-2010、ulfricirons/fi-2010、wzy841127938/fi2010 等 | FI-2010 各镜像 | 同上 | Unknown | 352 MB–31.8 GB 不等 | 2021–2026 | 镜像，licence 标签缺失但上游 CC BY |
| Kaggle tikoboss/lobster-data-set https://www.kaggle.com/datasets/tikoboss/lobster-data-set | LOBSTER 数据（描述为空，覆盖不明） | 推定 message+orderbook | Unknown | 约 1.81 GB | 2021-12-31 | **转存**，无 provenance |
| Kaggle marmarlwin/lobster-aapl / tobiasfontanaceccato/lobster-orderbook-data-microsoft | AAPL / MSFT LOBSTER（推定 2012 样本或订阅截取，描述为空） | orderbook | MIT / Unknown | 7.6 MB / 170 MB | 2026-03-10 / 2025-09-14 | **转存**，MIT 标签无上游依据 |
| Kaggle finnhub/sp-500-futures-tick-data-sp | S&P 500 期货（SP）2000–2019 | tick | Other（描述指定） | 约 481 MB | 2020-10-11 | Finnhub 发布，期货非股票；条款看描述 |
| Kaggle peraktong/google-stock-one-tick-data | GOOG 单票 tick（描述自认 FirstRateData 版权） | tick trades | Other | 约 27 MB | 2020-10-06 | **明示转存商业数据**（FirstRate），勿用 |
| GitHub zcakhaa/DeepLOB-…（633 stars） | FI-2010 的 data.zip 镜像（约 56 MB）+ 代码 | 归一化 L2 | 无 licence 文件 | 56 MB | 2021-07-15 | 镜像，上游 CC BY |
| GitHub seanahmad/fi2010 | FI-2010 | 同上 | CC0-1.0（与上游 CC BY 不符，标签不可靠） | — | 2021-04-13 | 镜像 |
| GitHub 解析器类（非数据）：groovg/itch-book、ArkaKhorchidian/ITCH-5.0-Full-Parser、rob-blackbourn/iex_parser、voigtstefan/lobsteR | 工具：ITCH 5.0→BBO/trades/depth/LOBSTER 格式 parquet；IEX pcap 解析；LOBSTER 清洗 | — | MIT/Apache-2.0 等（代码） | — | 活跃 | 代码可用，数据仍须自备（指向 Nasdaq EMI / IEX HIST） |

Kaggle 系统性结论：`nasdaq itch`、`taq` 搜索无真货；`lobster` 混杂海鲜图片；美股 tick 真货只有竞赛匿名数据和无 provenance 转存。GitHub 上**没有**合法托管的美股 tick 数据集，只有解析器和 FI-2010 镜像——这本身就是 licence 现实的证据：真数据没人敢托管。

## 6. 对 SigmaFi 的可用性判定

| 用途 | 可用源 | 说明 |
|---|---|---|
| 交易成本/冲击校准（spread、depth、signed flow 的长历史分布） | voigtstefan/sp500 | SPY 单票 19.5 年 5 秒，足够校准成本模型的量级与 regime 变化；注意 Nasdaq 单 venue 量偏低、spread 是单 venue 簿 spread（≥ NBBO spread） |
| 横截面流动性截面（spread/depth vs 市值/价格的截面关系） | Nasdaq ITCH 样本日（选 1–2 天，如 2025-12-10）+ NYSE TAQ 样本日 trades | 全 symbol 真 tick，截面估计够用；单日 4–18 GB，按 symbol 过滤后落盘，不要全量入库 |
| 执行模拟/簿重构管线开发与测试 | LOBSTER 2012 样本 + ITCH 样本日小 symbol 子集 | 格式即生产格式（LOBSTER/ITCH），解析器现成（itch-book、lobsteR） |
| LOB 深度学习方法验证 | FI-2010 | 只验证方法/代码，不产出美股结论；归一化+无时间戳+芬兰小票，迁移性已被文献质疑（LOBCAST 等） |
| 横截面 tick alpha 训练 | **无免费源** | 需采购（Databento/Polygon SIP/TAQ/LOBSTER 订阅）；免费转存（albertbn/scapino/Kaggle lobster）licence 风险且覆盖残缺，不建议进管线 |

建议下载清单（按优先级，均小步）：① voigtstefan/sp500 先下 10 个日文件核 schema/行数（退避重试防 429），确认后全量约 1.3 GB 可接受；② NYSE TAQ 样本日 trades（4.4 GB）或 Nasdaq ITCH 一个 2025-12 样本日（约 8–12 GB）二选一做截面；③ LOBSTER 样本 AAPL 10 档（约 74 MB）做管线测试。不建议：albertbn/scapino/walkacross/Kaggle 转存进任何正式管线。

## 7. 未验证/待办

- voigtstefan/sp500 的 HF 文件清单、总大小、单文件直下：本轮 HF 429 未实测，需父 agent 另开一轮（单请求+退避）。
- albertbn 系列的 symbol 覆盖与字段、scapino/taq-sp500 的真实内容：元数据不足且 licence 已判死，未深挖。
- IEX HIST 当前获取方式（联系 Market Operations 的条款/价格）：未联系。
- Nasdaq EMI / NYSE TAQ 样本的正式使用条款：目录无条款文本，商用前需向交易所确认；本报告只判定"官方直供、再分发未明"。
- LOBSTER 学术订阅价格 £4,897/年为第三方报道，未向官方核价。

## 主要来源

- Tidy Finance 博客（作者本人）：https://blog.tidy-finance.org/posts/hf-and-lobster/ ；https://blog.tidy-finance.org/posts/hf-and-hugging-face/index.html （2026-11-26 更新版）
- 作者 GitHub 同 schema 样本实测：https://github.com/tidy-finance/blog/blob/main/posts/hf-and-lobster/SPY_2010-05-06_1s.parquet
- Nasdaq EMI 目录实测：https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/
- NYSE TAQ 样本目录实测：https://ftp.nyse.com/Historical%20Data%20Samples/DAILY%20TAQ/
- HF API / Kaggle API / GitHub API 搜索（2026-12-24，HF 中途 429）
- FI-2010：Fairdata 登记与 LOBCAST 综述（Springer）对 CC BY 4.0、5 股 10 天、归一化的记载
- IEX HIST 状态与条款、Alpaca 再分发条款：IEX/Alpaca 条款页的第三方核查汇总（signal-lab、natural.inc、stockmarketstack），与本轮 301 实测一致
