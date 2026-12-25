# SigmaFi 平台数据地图（internal）

> **internal — 不进 Dropbox 公开目录、不外发。** repo 为 private，可推 `docs/`。
> 来源：`access/docs/handbook/` 快照（SNAPSHOT release `2fe025c1…`，2026-12-18T16:06Z）+ `access/DATA.md` + `access/AGENTS.md`，2026-12-24 精读。快照过期以容器内 `python -m sigmafi_sdk.handbook <topic>` 为准，`bin/sf-docs` 刷新。
> 状态数字引 `mounts-and-status.txt`（judged 2026-12-18：ok 140 · late 1 · stale 1 · hole 2 · idle 2 · frozen 17 · stopped 3）。
> 缺口：`features/<family>` 单特征字段全表、`sdk/<module>` 完整签名子页不在快照内，接入后用 `catalog.describe` 补。

## 0. 一句话结论

平台已持有我们 cross-sectional 系统需要的大部分数据，且 PIT 语义比外部采购源严谨（as_of 门、known_at、as_seen 封存、release 钉版）。**日频地板 2018-01-02**（security master/universe/daily panel/公司行为/feature 表均自此；CapIQ 日价回溯 1959 但冻结且有错价段）。接入后外部采购清单大幅缩水：PV 日线/分钟、short interest、文本语料、期权、风险模型基本可替代；**仍缺：L2/orderbook 深度（无此产品）、2026 前 NBBO/spread 历史、borrow 历史（纯 forward）、estimates/market_cap/GICS 活源（CapIQ 冻结）**。

## 1. 通道与组织

domain → class → product → dataset（`equity.bars_1m` / `:today` / `:as_seen` / `@tiger`）。发现：`catalog search/describe`、`handbook data/<class>`、`mounts`、`status`。

| 通道 | 位置 | SDK | 内容 |
|---|---|---|---|
| 数据湖挂载（只读文件） | `/data/<mount>` 9 个 | catalog/equity/options/indexes/reference/features/corpaction | 行情、期权、指数、参考、共享特征、新闻原始文件 |
| 数据 socket | `/run/sigmafi/data.sock` | documents/library/events/fundamentals | 新闻全文、研究语料、SEC、电话会、研报、分析师模型 |
| 平台 socket（只读） | `/run/sigmafi/platform.sock` | platform、book.positions() | 策略线、持仓盈亏、运行记录、健康 |
| 实时 feed | `/run/feeds/{market,news,events}-live.sock` | feed.FeedLive/NewsLive/EventsLive | 04:00–20:00 ET 分钟线、新新闻、日历变化 |

Mounts：`market-data`（湖，~380 symbol 分区表 + catalog.sqlite3 + features/）、`tiger`（合并 tape 分钟/亚秒 NBBO/trades）、`equity-history`（常规时段 1m 带复权列）、`option-archive`（top500 root，2018-01-02 起）、`option-archive-ext`（其余 root）、`option-0dte`（16 root）、`news-archive`（2018 起季度标题）、`news-backfill`（全文按日文件）、`market-reference`（日频参考文件，待撤）。

容器规则：bt 上算、只拉小结果（单次 ≤约 50 MB），不整批拉 parquet；8 并发会话（退出码 75 等 60s）；polars 默认 32 线程；socket 单调用 ≤100 代码/92 天，共享 8 核/48GB；/scratch 7 天清理；runs ledger 不记我们的尝试，自记 TRIALS.md；不能提交上线。

## 2. PIT / as_of 语义（全平台通则）

- 时间戳一律 aware UTC（ts/first_seen_at/known_at）；文件内 naive Eastern 由 reader 转，**永不手写 offset、永不拿原始时钟比 UTC**。
- 每 reader 收 `as_of`，只返回该时刻已知行（bar 已收、quote 已发布、news 已到达）。**本容器 socket 无回测时间上限，不传 as_of 读最新——回测/事件研究每次读必须自传决策时刻**（这是与平台内最大的差别，泄漏责任在我们）。
- replay 中不传 as_of=引擎 now、传更晚抛 LookaheadError；replay 外回测不传抛 AsOfRequired（或 `asof.LATEST`）。
- 价格未复权存储，读时用 as_of 时已知公司行为复权；**缺复权因子抛错，永不当 1.0**。split 因子 2018 起全 master、2026-01-02 起全 ticker；total 因子 2026-07-22 后非 witness 名大面积缺失（坑）。
- Bar 时间戳=open，收后才已知。`equity_1d` 是 UTC 日、close 含盘后（SPY 例 697.00 vs 16:00 的 690.87），**label 收益禁用**，用 session bar（open=09:30 bar、close=收盘前最后一根）。
- Features 行 known_at=表 clock（如 T+1d 08:00 ET、T+1s 11:00 ET，年代切换）；历史后算但盖 clock 戳；变更=第二版自有 known_at，as_of 选当时版。null+flags，永不填 0/前向携带。
- As-seen tapes：每 session 16:45 ET 写一次永不改（equity 分钟/期权 quotes/指数分钟），**2026-11-27 起**才有；此前回测读 finished 数据 = 看见 live 没人见过的 bar，须声明。
- Release 钉版：`rel-YYYYMMDD-HHMM-<sha>` 永不删除，`$SIGMAFI_DATA_RELEASE` 钉进程全部湖读；可复现结果记 release。例外：option-0dte/archive 文件修复改写不被 release 钉（PIT 泄漏点）。
- Data span/ceiling 隐藏窗口外文件；无日期文件全隐藏（span_cut 表除外）。

## 3. 数据产品全表

### 3.1 Equity PV / 微观结构

| 产品 | 粒度/覆盖 | 历史 | PIT/坑 |
|---|---|---|---|
| `equity.bars_1d:panel` | 日线全 US security，sid 键 | 2017-11-01 起 | 主源；06:15 ET 铺月文件；total-return bar 给含股息 label |
| `equity.market_bars_1d:official` | 官方 close | capiq 至 2024-06-28、EQUS.SUMMARY 2024-07-01 起 | 次晨 07:45 ET 前已知 |
| `equity.market_bars_1d@capitaliq` | 日线原始 | 1959-12-01..2026-07-23 冻结 | 含 1e10 倍错价段，慎用 |
| `equity.bars_1d`（湖 basis） | 日线 ~380 名 | 2025-11-03 起 | `:utc_day` close 含盘后不可做 label |
| `equity.market_bars_1m@tiger` | 全 ticker consolidated 分钟 ~14,600 名 | 2026-01-02 起 | T+1 夜落地；live 当日全无 |
| `equity.market_bars_1m@tiger:since_2018` | 分钟 ~1,000–1,100 名 | 2018-01-02 起 | 「截至 2026 曾进 option top500」=选名前视偏差，截面慎用；143 session 量丢失、2019-07-25..08-30 量约 45% |
| `equity.market_bars_1m:exchanges` | 全 symbol 交易所分钟 | 2018-05-01 起 | 仅交易所量；盘外主源；无 live |
| `equity.market_bars_1m`（EQUS.MINI） | 全市场 tape ~10,000/session | 回填至 2023-03-28 | 量为场馆子集（SPY 3.4M vs 125M 级），不可当合并量 |
| `equity.bars_1m`（湖） | 分钟 ~330 名 | 2025-11-03 起 | `:today` 当日、`:as_seen` 2026-11-27 起、`:marks` |
| `equity.market_quotes_1m@tiger` | NBBO 约 1 行/秒全 ticker | 2026-01-02 起 | 偏宽（spread 高估 2–5×）、size 单位逐名不同、2026-12-01 缺 3,625 名 |
| `equity.market_quotes_1m`（湖 feed） | EQUS.MINI top-of-book 非 NBBO | 2026-11-27 起无回填 | 2026 前 spread 无历史 |
| `equity.trades` | 全 ticker 成交 | 2026-01-02 起 | mega cap 截断（SPY/QQQ 2026-08 起多在 16:00 前停） |
| `equity.liquidity_tiers` | 日频流动性层 | — | 14,368 行/session |
| `equity.auctions` | 全 venue cross | 2018-05-01 起 | 官方价取 venue==listing；次晨 07:10 ET 已知；2023-01-24 NYSE 故障、2019-08-09..11-15 Pillar 缺口；无 imbalance |
| `equity.halts` | 停牌事件 | 2018-05-01 起 | 历史 reason 只留最后版 code（T1 读作 T3）；起始 code 仅 2026-12-09 起保留 |

**无 L2/orderbook 深度产品。** 完整 NBBO（live 或历史）平台自述待购。

### 3.2 Short / borrow

| 产品 | 覆盖/历史 | PIT/坑 |
|---|---|---|
| `equity.short_interest` | FINRA 半月，2017-12-29 起 | settlement 后第 7 个 NYSE session 18:00 ET 才可知；R 修订行仅 2026-12-07 起可知 |
| `equity.short_interest@capitaliq` | 2003-07-15..2025-02-28 冻结 | 不同计数（中位差 1.4–2 倍），不可与 FINRA 版拼接 |
| `equity.short_volume` | 2018-08-01 起 | 仅 FINRA 场外，非全市场做空占比 |
| `equity.borrow` | 半小时单 broker list | **纯 forward 无历史** |
| `equity.borrow@jpmorgan:global` | JPM 日 list，2026-08-20 起 | 同上，forward 积累中 |

### 3.3 Options

| 产品 | 覆盖/历史 | PIT/坑 |
|---|---|---|
| `option.eod/greeks_eod/open_interest/trades/bbo_30m` | 每 session 合约数 top500 root，2018-01-02 起 | 按合约数排名，大盘少合约名可缺席；OI 标 D 实为前日 close 当晨报告；greeks 仅 EOD |
| `option.market_eod`（ext） | 档案外全部 root，2026-01-02 起 | PIT 门 T+1 20:00 ET；30m 自 2026-07-22；2026 前无全 root EOD |
| `option.index_quotes/trades`（0DTE） | 16 root；分钟 quote 2018 起、秒 quote/分钟 bar 2022-01-03 起 | mend 改写不留版本=PIT 泄漏；parity_forward 2026-08-05 停写 |
| 无独立 flow 产品 | — | trades（带 NBBO）+OI 自建 |

### 3.4 Index / corpaction

- `index.bars_1d/1m`、`index.vol_1d`（+vvix/vxn/vix_9d/vix_3m）：SPX close 1975+、VIX 1990-01-02+、分钟 2018-01-02+；NDX 2023-07-03 前无分钟/日行。**无指数成分权重产品**（成分仅月末且止 2026-01-29，见 reference）。
- `corpaction.events/:lineage/:payments`：payments 2003-01-01 起；declared 可早于公开，公告研究取 max(known_at, 首个公开源)。

### 3.5 Reference

| 产品 | 要点 |
|---|---|
| `reference.universe:stocks` | **PIT 股票 universe 主源**：2018-01-02 起、含退市、session 当日 04:00 ET 已知；2026-11-27 与 11-30..12-04 known_at 异常；`top_n_mcap` 不可用（无 PIT 股本） |
| `reference.universe/:activity/:indices`、`reference.listings` | universe 变体与上市记录 |
| `reference.security_master/:symbols/:option_roots` | sid 主键，2018-01-02 起，04:00 ET/horizon 规则；`:identifiers/:backlog` 非 PIT |
| `reference.estimates/:revisions` | CapIQ 冻结：estimates 至 2026-07-23、revisions 至 2025-02-10。**无活源** |
| `reference.market_cap/:by_security` | 冻结至 2026-07-23；上市货币、by_security 43% 行非美元无汇率，须经 fundamentals reader |
| `reference.gics/:subindustry/:map` | 仅 2025-11-03..2026-04-07 冻结，长历史基本不可用 |
| `reference.earnings_dates/:forward` | 前瞻 2025-12-24..2026-09-22 基本空 |
| `reference.issuer_events` | 活源（08:28 ET 更新）；`@capitaliq` 版冻结至 2025-12-23 |
| `reference.rates` | 次 Fed 营业 session 18:00 ET 已知 |
| `reference.macro_releases` | 无 consensus；实盘迟 release 20–35 分钟，决策须 ≥1 小时后 |
| `reference.fomc/:minutes/:beige_book`、`trading_calendar/:vix_settlement`、`fees`、`treasury_auctions`、`etf_shares`、`daily_files` | 日历/宏观/费率 |
| `reference.drug_approvals/drug_crls/clinical_trials` | approvals 次 session 开盘已知、无 PDUFA；CRLs 2026-12 前回测全不可见；clinical 仅最后更新版 |

CapIQ 冻结导出总注：2026-08-04、83 表、**无财务报表**。基本面报表仍靠 ZipLime/EDGAR。

### 3.6 Text / documents / library / events / fundamentals

| 产品/通道 | 要点 |
|---|---|
| `news.items`（live wire） | arrival PIT 自 2026-10-19，60s poll、中位迟 38s、修订扣留 |
| `news.items:backfill` | 全文 2018-01-01 起，published+6min model；fill 未到日静默降级 archive |
| `news.items:archive` | 2018 起季度标题+teaser，热门频道 |
| `news.items:events` | ticker 标签仅 benzinga/alphasense/sec_13f/sec_form4/fundaai；他源 first_seen_at 为 lookahead |
| `news.items@capitaliq/:by_known` | 冻结 |
| `filing.index` | 1994-01-01 起，model:sec:60s；UPLOAD/CORRESP/DRS 历史非 PIT |
| `filing.13f`（活）/`@capitaliq`（冻结至 2026-03-31） | holdingdate 非 PIT，须自加 ≥45 天滞后 |
| `filing.transcripts` | 冻结至 2025-05-02；2025-05-03..2026-06-30 永久空洞；2026-07-01 后 library 覆盖约四分之一 |
| documents socket | 新闻全文/研究语料/SEC/电话会/研报搜索+原文（search→read，未读原文不算核实） |
| library socket | 平台研报、company thesis/状态、分析师模型 |
| events socket | insider/filings、corporate_actions、earnings |
| fundamentals socket | 电话会 consensus、estimates（fiscal_years、as_of） |
| `notes.models`、`library.reports`、`docindex.*` | 分析师模型、平台报告、文档索引/向量（实时更新） |
| 研究源状态 | research.reports/expert.transcripts/broker_notes 活；acecamp 停 114 天、fundaai 停 16.6 天、yipit 停 49.7 天（2026-12-18） |

### 3.7 Features（6 family / 15 表）

| 表 | 粒度 | 历史/覆盖 |
|---|---|---|
| `equity_core.vol_1d` | symbol×session | 2025-11-03 起湖 ~380 名（equs_mini basis） |
| `equity_core.liquidity_1d` | symbol×session | 2018-01-02 起，consolidated basis |
| `equity_core.factor_1d` | symbol×session | 2025-11-03 起湖名 |
| `equity_core.spread_1d` / `effective_spread_1d` | symbol×session | 2026-01-02 起，约 11,000 / 11,700 名（12-11 有 hole） |
| `equity_core.liquidity_mini_1d` | symbol×session | 2025-11-03 起湖名 |
| `equity_market.vol_1d` / `factor_1d` | symbol×session | 2018-01-02 起全市场（F6 收益件 ret_cc/ret_oc/gap、F7 残差件 resid_*） |
| `equity_risk.exposures_1d` | symbol×session | 2018-01-02 起，top3000，18 因子（market+11 sectors+6 styles） |
| `equity_risk.factor_returns_1d` / `factor_cov_1d` | factor×session | 2018-01-03 起 |
| `equity_risk.specific_1d` | symbol×session | 2018-01-02 起 |
| `option_surface.surface_1d` | root×session | 2018-01-02 起 top500 root，iv_30/iv_90 |
| `index_vol.market_vol_1d` | session | 1990-01-02 起 VIX 族 |
| `calendar.market_1d` | session | 2018-01-02 起 |

双 basis 警告：equs_mini（湖 ~380 名，2025-11 起）vs consolidated（2018 起）；裸 id 读 home 表，跨 basis 须带前缀。Labels：`labels.forward` 四种 entry→exit、split 复权、**不含股息、无 delisting return**、known_at 完整；含股息 label 用 panel total-return bar 自建。

### 3.8 book / feed

- `book.positions()`：各策略线持仓盈亏，now 的 book 无 PIT，有 data ceiling 被拒。
- `feed.FeedLive`：04:00–20:00 ET 分钟 bar + 场馆 best（非 NBBO），bar 约分钟后 7s。
- `feed.NewsLive`：文档落地约 5s 推送，arrival PIT 自 2026-11-29。
- `feed.EventsLive`：日历变化，known_at=发现时刻。

## 4. 与 cross-sectional 系统的映射

### 替代外部采购（可取消/降级）
- **PV 日线**：panel 2017-11 起全 security + official close + corpaction 复权 → Sharadar/Tiingo 采购降为对账备份，不再是主线阻塞。退市保留靠 universe:stocks（含退市）+ panel sid 键，接入后验证退市覆盖率再定案。
- **PV 分钟**：2026 起全 ticker consolidated（tiger）+ 2018 起 exchanges 全 symbol + since_2018 top500（带选名偏差）→ 分钟采购取消；成本校准用 spread/effective_spread 表（2026 起）+ tiger NBBO（注意高估 2–5×）。
- **Short interest**：FINRA 版 2017-12 起 PIT 正确 → 自建 FINRA 快照降为对账。Short volume 同理。
- **文本**：news 全文 backfill 2018 起 + documents 语料（研报/专家会/SEC）→ Tiingo News/转录采购取消；datamap 766K docs 经 documents socket 读，不必爬正文。
- **期权**：top500 root 2018 起 EOD/greeks/OI/trades/30m BBO + surface 特征 → 期权采购取消。
- **风险模型/特征**：18 因子 exposures/returns/cov/specific 2018 起 + liquidity/vol 特征 → 自建风险模型降为对照臂。
- **13F/insider**：filing.13f 活源 + events.insider → 与 ZipLime 互为对账。

### 增量（平台独有）
- as_seen 封存 tape（2026-11-27 起）：live 决策真实信息集，外部源无此物。
- Labels 基础设施（known_at 完整）+ features 合同（lint/lookahead harness/parity）：Astra hill climbing 直接复用，自有因子表按同一合同注册。
- book.positions + strategy_book：11 条线持仓/重叠/归因，增量贡献定价的现成输入。
- 实时 feed 三件套：Level 2 日内路线的基础设施现成。

### 仍缺（采购/自建继续）
- **L2/orderbook 深度：平台无** → orderbook-plan 的 Databento/Massive 路径不变；IEX DEEP 免费层仍要。
- **2026 前 NBBO/spread**：平台自述待购（equity-nbbo）→ 成本模型 2026 前用 Corwin-Schultz/Amihud 估计 + 2026 后实测校准。
- **Borrow 历史**：纯 forward → IBKR borrow 每日快照继续（每丢一天丢一天历史），与平台 borrow 互补对账。
- **Estimates/market_cap/GICS 活源**：CapIQ 冻结 → 自建预期快照继续；GICS 长历史靠外部；market_cap 用 panel 价格×股本自建（股本 PIT 另找）。
- **财务报表**：CapIQ 无报表 → ZipLime fundamentals 继续主线。
- **指数成分权重**：仅月末至 2026-01-29 → 外部源继续。
- **2018 前日频截面**：地板 2018-01-02 → 更长历史靠 defeatbeta 原型层/Sharadar 决策。

## 5. 接入后第一批验证查询清单

顺序执行，每步记 release 与输出摘要入 LOOP-STATE；小范围试再放大；as_of 一律显式传。

1. 连通：`bin/sf 'hostname; ls /data'`；`python -m sigmafi_sdk.handbook start`；`bin/sf-docs` 刷新快照并 diff SNAPSHOT。
2. 健康：`python -m sigmafi_sdk status` 全表；`mounts` 核 9 mount。
3. Catalog 探查：`catalog search` 关键词组（borrow/estimates/universe/spread/13f/transcript）；对 §3 每个 ★ 产品 `catalog describe <id>` 存档。
4. Universe 核对：`reference.universe:stocks` 取 2018-01-02/2020-03-23/2026-12-17 三截面行数、退市名占比、与本地 5,572 universe 文件对账；known_at 异常日复查。
5. PV 对账：panel 取 AAPL/NVDA/一只退市名全史，与 defeatbeta curated 对比行数/close/split 复权；official close 抽查；utc_day vs session close 差验证。
6. 分钟覆盖：tiger 分钟单日 symbol 数（预期 ~14,600）；exchanges 2019 单日 symbol 数与量口径；since_2018 选名偏差量化（名单 ∩ 当年 top500）。
7. NBBO 质量：tiger quotes 单日 spread 分布 vs spread_1d 表；size 单位逐名核查；2026-12-01 缺名复查。
8. Short/borrow：short_interest 最新期 known_at 验证（settlement+7 session）；borrow 当前 list 行数/费率分布，与 IBKR 快照计划对齐字段。
9. Features：`catalog.coverage` 逐表；`features.read` 样本（iv_30/rv_cc_20/share_volume 双 basis 各一）；labels.forward 5d 样本与自算对账（含退市名 null 行为）。
10. 文本：documents.search 三例（中/英/缩写分开）+ read 原文；news backfill 单日行数与 datamap 元数据 50K 切片对账；transcripts 空洞期确认。
11. 期权：option.eod 单日 root 数（预期 500）；market_eod 全 root 数；OI 日期语义抽查。
12. PIT 门测试：同一查询 as_of 前/后对比（estimates 冻结表、features clock、as_seen tape）；不传 as_of 行为确认（socket 读最新）——写进我们的 wrapper 强制 as_of。
13. 资源实测：单次大扫描耗时/内存；socket 100 代码/92 天上限验证；结果拉回 ≤50MB 通道验证（put/get 往返）。

## 6. 坑清单（pitfalls 15 条要点 + 本图补充）

1. EQUS.MINI 量是场馆子集（SPY 3.4M vs 合并 125M 级），不可当合并量；三套 volume 口径不可混。
2. Trades mega cap 截断（NVDA 09:33 截断例、SPY/QQQ 16:00 前停）。
3. Tiger NBBO spread 高估 2–5×，size 单位逐名不同；QQQ crossed 1.8% 等脏 quote。
4. socket 不传 as_of 读最新——回测泄漏第一风险，wrapper 强制传。
5. `equity_1d` UTC 日 close 含盘后，label 禁用。
6. since_2018 分钟名单=未来信息选名，截面回测慎用/须声明。
7. 湖 ~380 名掉出 top200 即停采，湖 basis 表 2025-11 前无历史；双 basis id 混读。
8. 永不 glob 湖目录（旧分片在旁）；pyarrow dataset reader 在湖路径报错。
9. CapIQ 冻结表终止日各异（estimates 2026-07-23、revisions 2025-02-10、transcripts 2025-05-02、13F 2026-03-31、short 2025-02-28、GICS 2026-04-07）；market_cap 非美元行无汇率。
10. total 复权因子 2026-07-22 后大面积缺失；缺因子抛错不当 1.0。
11. OI 标 D 实为前日；auctions 次晨才已知；halts reason 只留最后版。
12. News events ticker 标签仅 5 源；backfill 未到日静默降级；macro 迟 20–35 分钟且无 consensus。
13. 13F holdingdate 非 PIT 自加 45 天；filing.index 三类历史非 PIT；CRLs 2026-12 前不可见。
14. option mend/archive 改写不留版本，release 不钉——as_of 读到修复后行。
15. Labels 无股息、无 delisting return；小名/退市研究须声明或自建。
16. earnings 前瞻空窗、指数成分止 2026-01-29、top_n_mcap 不可用——universe 构造避开。
17. 研究源停更（acecamp/fundaai/yipit）与 frozen 17 表：用前查 status，勿假设活源。
