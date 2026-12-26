# bt 全量盘点与备份报告（2026-12-26）

> internal — 不进 Dropbox 公开目录、不外发。指令：FongFong 2026-12-26 16:26 CST「继续 scan bt 机器还有什么有价值 data，然后 backup 到 Dropbox」。
> 方法：register（2026-12-25 版 178 数据集）× 实时 status（judged 2026-12-26T22:22Z：ok 146 · frozen 23 · idle 10 · stopped 4 · late 1）× 9 个 mount 逐目录 du 实测，三方对账。分级沿用 bt-dropbox-migration-plan 的 Tier 框架细化为 V1/V2/V3。

## 0. 结论摘要

- **配额基线首次拿到**：Dropbox（rclone about）总 **602.25 GiB**、已用 **199.20 GiB**、剩 **403.05 GiB**。80% 红线 = 已用 481.8 GiB；本轮全部落地后预计已用 ≈228 GiB（38%），CapIQ 97.6GB 全部传完后 ≈326 GiB（54%）——**未触发护栏**，V2/V3 按计划推进即可。
- **本轮新打包 12 个 V1 包共 28.43GB**（bt 侧 tar + 逐包 sha256 manifest，已落 /scratch/out/inventory-backup/），远端目录 `/SigmaFi-Data/bt-platform/<包名>/`；上传队列（queue_upload2.sh）已在 bt 后台运行，纪律 = 与 bt-sync/CapIQ 两条并行直传合计不超过 2 路并发、逐文件回读 size 验收。报告发出时 bt-sync 尚在传 2022 年 tar，两条外线全忙，tar 包排队等待其收尾后自动开传（断点与续跑见 §5）。
- **V2 聚合两件已算完并已验收上 Dropbox**：分钟日频衍生（since_2018）2,410,278 行 / 115MB、期权日频汇总（top500 root）2,611,363 行 / 42MB，18 个 parquet + 2 个 manifest 远端 size 逐一核对一致。
- **新发现（register 之外）**：`xbrl_facts`（EDGAR XBRL 财务事实，季度 history 回溯 2009Q2 + 2026-10 起日更段，3.0G）、`edgar_filings/history`（filing.index 的湖形态，季度文件回溯 1980Q1，841M）、`reference/index_membership`（指数成分月度快照，平台地图称成分仅月末至 2026-01-29 的实物，6.8M）、`reference/cef_nav`、`reference/option_contract_lineage`、`reference/crypto_1m`（428M，与股票截面无关不备）、CapIQ 派生 1d 三目录（quotes/market_cap/keydev）。
- **仍未备的大头都是有意留 bt 的**：原始 tick/逐笔/NBBO 秒级/期权 greeks+bbo raw 合计 ≈1.1TB（V3 指针）；分钟全量与期权全 root EOD 等 V2 未备项逐项写了原因与下一步（§4）。

## 1. 本轮备份清单（V1 原样包，bt 侧打包完成）

| 包 | 源（bt 只读 mount） | 字节 | sha256 | 远端 | 状态 |
|---|---|---|---|---|---|
| news-backfill | /data/news-backfill（news.items:backfill 全文 2018+） | 1,898,700,800 | 0d2685f7f92bddb427dd34007373050328956b51a0766495bca50678be5349d9 | bt-platform/news-backfill/ | 已打包，队列待传 |
| news-archive | /data/news-archive（季度标题+teaser 2018+） | 84,080,640 | e7c17eb163daed581c16a946d5f96a5573306d51bcb2800dfdf2b7824760260d | bt-platform/news-archive/ | 已打包，队列待传 |
| market-reference | /data/market-reference（reference.daily_files 1990+） | 32,962,560 | b000af52a2665e7c7ea4ab9d1a0c0cdfd768218c5aed1958a8fff88d6a6ac9b4 | bt-platform/market-reference/ | 已打包，队列待传 |
| edgar-filings | /data/market-data/edgar_filings（filing.index 湖形态+日更段） | 941,271,040 | c727124cb6214e480b4c538046fa3566be606494293bfb771b99a5d98f8987af | bt-platform/edgar-filings/ | 已打包，队列待传 |
| xbrl-facts | /data/market-data/xbrl_facts（register 外新发现） | 3,142,492,160 | 3ab09aa74a14618f905d05bfd52ebec9098e189ba315ae3438e58daf6b170ef0 | bt-platform/xbrl-facts/ | 已打包，队列待传 |
| news-events | /data/market-data/news_events（news.items:events 湖副本 2018+） | 270,469,120 | dcc7060c3108177eed3395eb694e9aaebe9ff1fcb484958658140d3744e2bb47 | bt-platform/news-events/ | 已打包，队列待传 |
| as-seen | /data/market-data/as_seen（2026-11-27 起封存 tape 四件） | 536,729,600 | 792b608cd1ae48708d0d2c811f9b196ad49d3e3f6217ccc55c997324f4d6650d | bt-platform/as-seen/ | 已打包，队列待传 |
| form-13f | /data/market-data/reference/form_13f（平台活源 13F） | 5,362,268,160 | 921dc4c7d734fc750d423b073234fec10b99671a85eab7d86ccd44706ce07667 | bt-platform/form-13f/ | 已打包，队列待传 |
| form-adv | /data/market-data/reference/form_adv | 1,184,696,320 | 2bd12c232c35ef14d314332a07ca11889b7a3a8755e2513c48f361aa903756c1 | bt-platform/form-adv/ | 已打包，队列待传 |
| capiq-derived-1d | reference/capiq_quotes_1d + capiq_market_cap_1d | 1,014,845,440 | 3fdb7b35593c5ce307c1ad2f168cd1411254cd0a0cf10b6d02104d9aecbf7fbf | bt-platform/capiq-derived-1d/ | 已打包，队列待传 |
| reference-core | reference/ 余下 45 个子目录（auctions/massive_tickers/corporate_actions/recalls/official_1d/earnings/short_volume/borrow 两源/security_master/symbol_history/药监三件/session/index_1m+1d/short_interest/cef_nav/dividend_payments/treasury/macro/liquidity_tiers/option_root_map/etf 两件/feeds/halts/listing/sec_tickers/backlog/fred/yields/fomc/spread_backcast/contract_lineage/index_membership/gics/fx/calendar/option_universe/rate_curve/fees/vehicle_complaints） | 7,151,841,280 | 37ea7b819d4eced9980f825dc504ac5c5a88c14f1fc3f849328a43d44daa2459 | bt-platform/reference-core/ | 已打包，队列待传 |
| option-0dte-1m | option-0dte/quote_1m + ohlc_1m + parity_forward_1s + option-archive/option_universe | 6,805,186,560 | 10b481bcc7186a7fba4ca588c7be056b7772ce9a89a3b3e0e8ac80d1b1cd1c60 | bt-platform/option-0dte-1m/ | 已打包，队列待传（QUEUE-COMPLETE 后由 package_extra.sh 续传段发送） |

每包同名 `.manifest.json`（源路径/字节/sha256/tar 条目数/生成时间）随 tar 同目录上传；本地副本与 manifest 在 bt `/scratch/out/inventory-backup/`（⚠️ /scratch 7 天清理，约 2027-01-02；队列在此之前按当前速率可传完，见 §5）。

## 2. V2 聚合产物（已上 Dropbox 并验收）

| 产物 | 源 | 粒度 | 行数 | 体积 | 远端 | 验收 |
|---|---|---|---|---|---|---|
| minute-daily-deriv-since2018 | equity.market_bars_1m@tiger:since_2018（/data/equity-history 2,257 个 session 文件） | ticker×session：n_bars/首开/末收/日高低/量/vwap/rv_1m（1m 对数收益平方和）/首末 30 分钟量占比/Amihud 日内代理 | 2,410,278 | 115MB（9 个年 parquet） | bt-platform/minute-daily-deriv-since2018/ | 远端 size 逐文件一致 ✅ |
| option-daily-summary-top500 | option.eod:raw + option.open_interest:raw（2,258 个 session 文件） | session×root×right：合约数/成交量/成交笔数/平均买卖价差/总 OI | 2,611,363 | 42MB（9 个年 parquet） | bt-platform/option-daily-summary-top500/ | 远端 size 逐文件一致 ✅ |

注：since_2018 名单带选名前视（平台地图坑 #6），衍生表 manifest 已标注；OI 的 D 日语义为前日收盘（坑 #11），已标注。

## 3. 全量盘点表（178 数据集）

规模为 register coverage bytes（GB，63 集有报数，其余记「未报」；mount 实测体积与 register 不一致时以盘点表后注为准）。状态为 register 状态（实时 status 汇总：ok 146/frozen 23/idle 10/stopped 4/late 1，与 register 的 ok 137/frozen 21 等差异系两日间状态迁移）。

| 数据集 | 语义 | 规模 GB | 范围 | 状态 | 分级 | 备份状态 | 远端/备注 |
|---|---|---|---|---|---|---|---|
| equity.bars_1m | Lake equity_1m of closed sessions, the top of the option ran | 1.46 | 2025-11-03 .. 2026-12-23 | ok | V3 | 不备（湖 ~390 名分钟，与 tiger 分钟重复且覆盖窄，迁移计划 C 档） | — |
| equity.bars_1d:utc_day | Lake equity_1d; the close includes post-market trades | 0.69 | 2025-11-03 .. 2026-12-23 | ok | V3 | 不备（湖日线副本；panel 为主源已备；utc close 含盘后不可做 label） | — |
| equity.bars_1m:today | Today's minute bars so far in the lake (equity_1m marked pro | 1.46 | 2025-11-03 .. 2026-12-24 | ok | V3 | 不备（当日流副本） | — |
| equity.bars_1m:as_seen | Today's minute bars as the platform published them, every ve | 未报 | 2026-11-27 .. 2026-12-24 | ok | V1 | 已备-队列（as-seen 包，2026-11-27 起封存 tape） | bt-platform/as-seen/ |
| equity.bars_1m:marks | How far today's equity_1m publication has got: its furthest  | 1.46 | 2025-11-03 .. 2026-12-24 | idle | V3 | 不备（副本） | — |
| equity.bars_1d | Regular-session daily bars derived from equity_1m | 0.01 | 2025-11-03 .. 2026-12-23 | ok | V1 | 已备（bt-sync panel 覆盖全 security 口径；湖 derived 为子集） | SigmaFi-Data/bt-sync/ |
| equity.market_bars_1m@tiger | Minute bars of all US stocks, consolidated volume, regular h | 13.65 | 2026-01-02 .. 2026-12-23 | ok | V2 | 未备（2026 全 ticker 分钟 13.7G：可原样搬或聚合，待 Level-2 定；与 since_2018 衍生部分重叠） | 留 bt /data/tiger/minute |
| equity.market_quotes_1m@tiger | The consolidated quote file's NBBO, 04:00-20:00 ET, about on | 78.17 | 2026-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（NBBO 秒级 78G/虎 73G；session 级 spread 已在 features 备；1min 聚合为 Level-2 待办） | 留 bt /data/tiger/bbo |
| equity.trades | Trade ticks (mega caps truncated by the vendor) | 229.29 | 2026-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（逐笔 229G，留 bt） | 留 bt /data/tiger/tick |
| equity.market_bars_1m@tiger:since_2018 | Minute bars since 2018 with adjustment columns | 32.26 | 2018-01-02 .. 2026-12-23 | ok | V2 | 已备-聚合（minute-daily-deriv-since2018：2,410,278 行日频衍生已算，待传；原始 32G 留 bt） | bt-platform/minute-daily-deriv-since2018/ |
| equity.market_bars_1m@tiger:since_2018_copy | Sigmafi's checksummed copy of every session file of the minu | 32.24 | 2018-01-02 .. 2026-12-22 | ok | V3 | 不备（纯副本，去重剔除） | — |
| equity.market_bars_1m | Every symbol's minute bars of each finished session, 04:00 E | 未报 | .. .. 2026-12-23 | ok | V2 | 未备（EQUS.MINI 量为场馆子集口径，衍生价值低；2026 起） | 留 bt /data/market-data/all/equity_1m |
| equity.market_bars_1m:exchanges | Every symbol's minute bars from the exchanges' own trades, 0 | 未报 | 2018-05-01 .. 2026-12-23 | ok | V2 | 未备（2018 起全 symbol 交易所分钟，聚合口径待与 since_2018 衍生对齐） | 留 bt /data/market-data/all/exchange_1m |
| equity.market_bars_1m:today | Today's minute bars so far of every symbol, published at the | 未报 | .. .. 2026-12-25T00:00:00+00:00 | idle | — | 不备（当日流） | — |
| equity.market_bars_1m:as_seen | The whole-market tape's minute bars of every symbol as the p | 未报 | 2026-11-27 .. 2026-12-23 | ok | V1 | 已备-队列（as-seen 包内） | bt-platform/as-seen/ |
| equity.market_quotes_1m | Every symbol's best bid and offer, sizes and last trade at t | 未报 | .. .. 2026-12-24 | ok | V2 | 未备（湖 feed top-of-book 非 NBBO，2026-11-27 起无回填） | 留 bt /data/market-data/all/quote_1m |
| equity.market_quotes_1m:today | Today's top of book by minute so far of every symbol, publis | 未报 | .. .. 2026-12-25T00:00:00+00:00 | idle | — | 不备（当日流） | — |
| equity.market_bars_1d | Regular-session daily bars of every US ticker, derived from  | 0.12 | 2026-01-02 .. 2026-12-23 | ok | V1 | 已备（同 official/panel 覆盖） | bt-platform/reference-core/ |
| equity.market_bars_1d:official | Each session's official close of every US-listed security (t | 0.01 | 2017-11-01 .. 2026-12-23 | ok | V1 | 已备（reference-core official_1d；bt-sync panel 含官方收盘对账） | bt-platform/reference-core/ |
| equity.liquidity_tiers | Each session's liquidity tiers of every US security, by pric | 0.05 | 2026-01-30 .. 2026-12-23 | ok | V1 | 已备（reference-core liquidity_tiers） | bt-platform/reference-core/ |
| equity.bars_1d:panel | Daily bars of every US security from every daily source in o | 未报 | .. .. 2026-08-04T11:46:39+00:00 | ok | V1 | 已备（bt-sync P1 直传） | SigmaFi-Data/bt-sync/ |
| equity.short_interest | Short interest per US issue and settlement date, twice a mon | 未报 | 2017-12-29 .. 2026-12-24T23:30:54+00:00 | ok | V1 | 已备（bt-sync P1 + reference-core 湖副本） | bt-sync/ + bt-platform/reference-core/ |
| equity.short_interest@capitaliq | The company snapshot's short-interest count per US issue and | 未报 | .. .. 2026-08-04T09:48:46+00:00 | frozen | V1 | 已备（reference-core short_interest 湖目录含冻结版） | bt-platform/reference-core/ |
| equity.market_bars_1d@capitaliq | Worldwide daily prices per trading item worldwide since 1959 | 未报 | .. .. 2026-08-04T11:46:39+00:00 | frozen | V1 | 已备（capiq-derived-1d capiq_quotes_1d；含错价段慎用） | bt-platform/capiq-derived-1d/ |
| equity.short_volume | Short-sale volume per US issue and session since 2018-08-01, | 0.25 | 2018-08-01 .. 2026-12-24 | ok | V1 | 已备（reference-core short_volume） | bt-platform/reference-core/ |
| equity.borrow | Stock borrow fee, rebate and shortable quantity per US secur | 未报 | .. .. 2026-12-25T00:00:09+00:00 | ok | V1 | 已备-快照（reference-core borrow 湖目录，纯 forward 逐日累积） | bt-platform/reference-core/ |
| equity.borrow@jpmorgan:global | A prime broker's global borrow availability lists since 2026 | 未报 | .. .. 2026-12-23T23:15:00+00:00 | ok | V1 | 已备-快照（reference-core borrow_jpmorgan） | bt-platform/reference-core/ |
| equity.auctions | The opening and closing auction of every security listed on  | 0.64 | 2018-05-01 .. 2026-12-23 | ok | V1 | 已备（reference-core auctions_1d） | bt-platform/reference-core/ |
| equity.halts | Every trading halt and pause of a US-listed security since 2 | 0.01 | 2018-05-01 .. 2026-12-24 | ok | V1 | 已备（reference-core halts） | bt-platform/reference-core/ |
| equity.borrow@jpmorgan:china | A prime broker's China inventory list (collected from mail;  | 未报 | .. .. 2026-12-24T00:38:24+00:00 | ok | V2 | 未备（socket 侧 forward 小集，湖上无文件副本；与 global 互为补充） | — |
| option.eod:raw | Option end-of-day prices of the top-500 roots, the index roo | 21.79 | 2018-01-02 .. 2026-12-23 | ok | V2 | 已备-聚合（option-daily-summary-top500：root×session×right 汇总已算，待传；原始 21.8G 留 bt） | bt-platform/option-daily-summary-top500/ |
| option.greeks_eod:raw | Option end-of-day greeks of the top-500 roots, the index roo | 143.23 | 2018-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（143G；日频 IV 面已由 option_surface 特征表备） | 留 bt /data/option-archive/option_eod_greeks |
| option.open_interest:raw | Option open interest of the top-500 roots, the index roots a | 6.43 | 2018-01-02 .. 2026-12-24 | ok | V2 | 已备-聚合（并入 option-daily-summary 的 oi_total） | bt-platform/option-daily-summary-top500/ |
| option.eod | The lake's option_eod: the archive's top-200 window imported | 4.71 | 2025-11-03 .. 2026-12-24 | ok | V2 | 已备-聚合覆盖（湖 conformed 4.7G 为近一年湖名子集，汇总已覆盖研究口径） | bt-platform/option-daily-summary-top500/ |
| option.greeks_eod | The lake's option_greeks: the archive's top-200 window impor | 25.81 | 2025-11-03 .. 2026-12-24 | ok | V3 | 未备-指针（conformed 25.8G） | 留 bt /data/market-data/parquet/option_greeks |
| option.open_interest | The lake's option_oi: the archive's top-200 window imported  | 1.36 | 2025-11-03 .. 2026-12-24 | ok | V2 | 已备-聚合覆盖（同上） | bt-platform/option-daily-summary-top500/ |
| option.trades:raw | Every option trade with the NBBO at the time, top-500 roots  | 193.89 | 2018-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（逐笔 194G） | 留 bt /data/option-archive/option_trade_quote |
| option.trades | The lake's option_trades: the archive's top-200 window impor | 47.71 | 2025-11-03 .. 2026-12-24 | ok | V3 | 未备-指针（conformed 47.7G，湖名子集） | 留 bt /data/market-data/parquet/option_trades |
| option.bbo_30m:raw | The NBBO of every listed contract of the top-500 roots every | 99.58 | 2018-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（99.6G） | 留 bt /data/option-archive/option_bbo_30m |
| option.bbo_30m | The lake's option_bbo_30m: the archive's top-200 window impo | 15.41 | 2025-11-03 .. 2026-12-23 | ok | V3 | 未备-指针（conformed 15.4G） | 留 bt /data/market-data/parquet/option_bbo_30m |
| option.universe | Listed contracts per root per session: the ranking every top | 0.08 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备-队列（option-0dte-1m 包 option_universe） | bt-platform/option-0dte-1m/ |
| option.market_eod | The option archive's whole-market extension: end of day, gre | 2.39 | 2026-01-02 .. 2026-12-23 | ok | V2 | 未备（全 root 2026 起 45G：Level-2 再扩；当前 top500 汇总已覆盖 2018+ 主口径） | 留 bt /data/option-archive-ext |
| option.index_quotes | 0DTE index options: minute quotes, one directory per session | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备-队列（option-0dte-1m 包：quote_1m 分钟段；秒段 quote_1s 187G 为 V3） | bt-platform/option-0dte-1m/ |
| option.index_quotes:today | Today's 0DTE minute quotes of the store's roots (option_quot | 未报 | .. .. 2026-12-24T18:00:00+00:00 | idle | V3 | 不备（当日流，serving） | — |
| option.index_quotes:as_seen | Today's 0DTE minute quotes as the platform had them 17 minut | 未报 | 2026-11-27 .. 2026-12-24 | ok | V1 | 已备-队列（as-seen 包内） | bt-platform/as-seen/ |
| option.index_quotes:s1 | 0DTE index options: second quotes, one directory per session | 未报 | 2022-01-03 .. 2026-12-23 | ok | V3 | 未备-指针（quote_1s 187G 原始秒级，留 bt） | 留 bt /data/option-0dte/quote_1s |
| option.index_trades:bars | 0DTE index options: minute bars, one directory per session,  | 未报 | 2022-01-03 .. 2026-12-23 | ok | V1 | 已备-队列（option-0dte-1m 包 ohlc_1m） | bt-platform/option-0dte-1m/ |
| option.index_trades | 0DTE index options: trades with quotes, one directory per se | 未报 | 2018-01-02 .. 2026-12-23 | ok | V3 | 未备-指针（trade_quote 28G，留 bt） | 留 bt /data/option-0dte/trade_quote |
| option.parity_forward | 0DTE parity forward per second; nothing has written it since | 未报 | .. .. 2026-11-29T19:19:34+00:00 | frozen | V1 | 已备-队列（option-0dte-1m 包 parity_forward_1s，冻结） | bt-platform/option-0dte-1m/ |
| option.greeks_eod:watchlist | The watch list's option greeks, eod, OI and trades of the da | 25.81 | 2025-11-03 .. 2026-12-24 | ok | V3 | 不备（与 greeks_eod 同内容副本） | — |
| index.vol_1d | VIX daily from the index publisher's history files | 0.00 | 1990-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features index_vol + reference-core index_1d） | bt-sync/ + bt-platform/reference-core/ |
| index.bars_1d | Lake index levels, daily (reference/index_1d): VIX family, S | 0.00 | 1975-01-02 .. 2026-12-24 | ok | V1 | 已备（reference-core index_1d） | bt-platform/reference-core/ |
| index.bars_1m | Lake index minute bars (reference/index_1m), one file per se | 0.12 | 2018-01-02 .. 2026-12-24 | ok | V1 | 已备（reference-core index_1m） | bt-platform/reference-core/ |
| index.bars_1m:today | Today's index minute bars (VIX from 03:15 ET, SPX, NDX and R | 未报 | .. .. 2026-12-24T18:17:00+00:00 | idle | — | 不备（当日流） | — |
| index.bars_1m:as_seen | Today's index minute bars as the platform had them 17 minute | 未报 | 2026-11-27 .. 2026-12-24 | ok | V1 | 已备-队列（as-seen 包内） | bt-platform/as-seen/ |
| index.vol_1d:vvix | VVIX daily from the index publisher's history files | 0.00 | 2006-03-06 .. 2026-12-23 | ok | V1 | 已备（同 index.vol_1d） | bt-sync/ |
| index.vol_1d:vxn | VXN daily from the index publisher's history files | 0.00 | 2009-09-14 .. 2026-12-23 | ok | V1 | 已备（同 index.vol_1d） | bt-sync/ |
| index.vol_1d:vix_9d | VIX9D daily from the index publisher's history files | 0.00 | 2011-01-04 .. 2026-12-23 | ok | V1 | 已备（同 index.vol_1d） | bt-sync/ |
| index.vol_1d:vix_3m | VIX3M daily from the index publisher's history files | 0.00 | 2009-09-18 .. 2026-12-23 | ok | V1 | 已备（同 index.vol_1d） | bt-sync/ |
| corpaction.events | Splits, dividends, spin-offs, renames, mergers and delisting | 0.03 | 2018-01-02 .. 2026-12-24T02:33:35+00:00 | ok | V1 | 已备（bt-sync P1 + reference-core 湖副本） | bt-sync/ + bt-platform/reference-core/ |
| corpaction.events:lineage | What each listed option contract became when its underlying' | 未报 | 2018-01-03 .. 2026-12-23 | ok | V1 | 已备（bt-sync P1） | SigmaFi-Data/bt-sync/ |
| corpaction.events:witness | Splits and cash dividends from a market data vendor's refere | 未报 | .. .. 2026-12-24T02:20:56+00:00 | ok | V1 | 已备（reference-core corporate_action_feeds） | bt-platform/reference-core/ |
| corpaction.events:payments | Cash dividends with their declaration, record and pay dates  | 0.00 | 2003-01-01 .. 2026-12-24T23:20:16+00:00 | ok | V1 | 已备（reference-core dividend_payments） | bt-platform/reference-core/ |
| reference.company_snapshot | The company data export of 2026-08-04, all 83 tables, as Sig | 未报 | .. .. 2026-08-04T15:28:44+00:00 | frozen | V1 | 在途（CapIQ 84 表直传中） | SigmaFi-Data/capiq/ |
| reference.estimates | Consensus estimates since 1987: every value of each series ( | 未报 | .. .. 2026-08-04T15:28:44+00:00 | frozen | V1 | 已备（CapIQ 快照内 estimates 表直传中；冻结 2026-08-04） | SigmaFi-Data/capiq/ |
| reference.estimates:revisions | Counts of analysts revising each consensus series up, down o | 未报 | .. .. 2026-08-04T15:00:48+00:00 | frozen | V1 | 已备（CapIQ 快照内 revisions 表直传中；冻结） | SigmaFi-Data/capiq/ |
| reference.market_cap | Market capitalisation, total enterprise value and shares out | 未报 | .. .. 2026-08-04T11:04:22+00:00 | frozen | V1 | 已备（CapIQ 快照 + capiq-derived-1d 湖 1d 版） | capiq/ + bt-platform/capiq-derived-1d/ |
| reference.market_cap:by_security | Market cap and shares outstanding by security id and the ses | 未报 | .. .. 2026-12-21T07:18:52+00:00 | frozen | V1 | 已备（capiq-derived-1d capiq_market_cap_1d） | bt-platform/capiq-derived-1d/ |
| reference.security_master:identifiers | The company snapshot's companies, securities and trading ite | 未报 | .. .. 2026-08-04T09:46:37+00:00 | frozen | V1 | 已备（reference-core，冻结版） | bt-platform/reference-core/ |
| reference.issuer_events@capitaliq | Company events: earnings releases and calls, conferences and | 未报 | .. .. 2026-08-04T10:02:34+00:00 | frozen | V1 | 已备（CapIQ 快照 keydev/event 表直传中） | SigmaFi-Data/capiq/ |
| reference.issuer_events@capitaliq:objects | Which company (or other object) each Capital IQ event is abo | 未报 | .. .. 2026-08-04T09:52:00+00:00 | frozen | V1 | 已备（CapIQ 快照内） | SigmaFi-Data/capiq/ |
| reference.issuer_events@capitaliq:earnings | Each Capital IQ earnings release event's market indicator (b | 未报 | .. .. 2026-08-04T09:48:20+00:00 | frozen | V1 | 已备（CapIQ 快照内） | SigmaFi-Data/capiq/ |
| reference.rates | US rate curve: overnight (SOFR, EFFR before it), 3-month, 1- | 0.00 | 2000-07-03 .. 2026-12-22 | ok | V1 | 已备（reference-core fred/treasury_yields/rate_curve） | bt-platform/reference-core/ |
| reference.fx_rates | Exchange rates: the European Central Bank's euro reference r | 0.00 | 1999-01-04 .. 2026-12-24T16:30:05+00:00 | ok | V1 | 已备（reference-core fx_rates） | bt-platform/reference-core/ |
| reference.universe | Point-in-time option underlying universe: each day's option  | 0.08 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync P1） | SigmaFi-Data/bt-sync/ |
| reference.earnings_dates | Earnings panel: a point-in-time file per weekday, from the e | 0.38 | 2018-01-02 .. 2026-12-24 | ok | V1 | 已备（reference-core earnings） | bt-platform/reference-core/ |
| reference.earnings_dates:forward | The next 30 days of US earnings dates (TradingView scanner), | 未报 | .. .. 2026-12-24T11:05:01+00:00 | ok | V1 | 已备-快照（reference-core earnings 前瞻段） | bt-platform/reference-core/ |
| reference.issuer_events | Issuer IR-site results and event calendars (ir_runs) | 未报 | .. .. 2026-12-24T21:28:55+00:00 | ok | V1 | 已备-快照（reference-core earnings/listing_events 覆盖事件面；活源持续更新） | bt-platform/reference-core/ |
| reference.gics | GICS industry history (ends 2026-04-07; no maintained source | 未报 | .. .. 2026-08-20T06:07:19+00:00 | frozen | V1 | 已备（reference-core gics，冻结短窗） | bt-platform/reference-core/ |
| reference.gics:subindustry | GICS sub-industry history (ends 2026-04-07) | 未报 | .. .. 2026-08-20T06:07:21+00:00 | frozen | V1 | 已备（reference-core gics） | bt-platform/reference-core/ |
| reference.gics:map | Industry map, forward-filled from the frozen GICS files | 未报 | .. .. 2026-08-20T07:09:58+00:00 | frozen | V1 | 已备（reference-core gics） | bt-platform/reference-core/ |
| reference.trading_calendar | NYSE trading calendar (sigmafi_sdk.calendar): sessions, half | 未报 | .. .. .. | ok | V1 | 已备（reference-core trading_calendar） | bt-platform/reference-core/ |
| reference.trading_calendar:vix_settlement | The days VIX futures and options settle by the morning's Spe | 未报 | .. .. .. | ok | V1 | 已备（reference-core trading_calendar） | bt-platform/reference-core/ |
| reference.fomc | The FOMC's meetings as the platform knew them: scheduled, un | 0.00 | 2017-02-01 .. 2026-12-24T12:50:24+00:00 | ok | V1 | 已备（reference-core fomc） | bt-platform/reference-core/ |
| reference.fomc:minutes | The releases of the FOMC's minutes as the platform knew them | 0.00 | 2017-02-22 .. 2026-12-24T12:50:25+00:00 | ok | V1 | 已备（reference-core fomc） | bt-platform/reference-core/ |
| reference.fomc:beige_book | The Beige Books as the platform knew them: the day and hour  | 0.00 | 2017-01-18 .. 2026-12-24T12:50:26+00:00 | ok | V1 | 已备（reference-core fomc） | bt-platform/reference-core/ |
| reference.fees | The fees a trade pays beyond the spread, each rate with the  | 0.00 | 2018-01-02 .. 2026-12-24T12:50:26+00:00 | ok | V1 | 已备（reference-core fees） | bt-platform/reference-core/ |
| reference.spread_backcast | The half-spread a stock's continuous taker fill pays on a se | 未报 | .. .. 2026-12-23 | ok | V1 | 已备（reference-core spread_backcast，2026 前 spread 代理） | bt-platform/reference-core/ |
| reference.macro_releases | The statistical agencies' releases as the platform knew them | 0.00 | 2000-01-01 .. 2026-12-24T15:00:45+00:00 | ok | V1 | 已备（reference-core macro_releases） | bt-platform/reference-core/ |
| reference.drug_approvals | The FDA's actions on drug applications since 2000 as the pla | 0.00 | 2000-01-01 .. 2026-12-23T11:30:15+00:00 | ok | V1 | 已备（reference-core drug_approvals） | bt-platform/reference-core/ |
| reference.drug_crls | The FDA's complete response letters as openFDA publishes the | 0.00 | 2002-03-15 .. 2026-12-21T23:45:06+00:00 | ok | V1 | 已备（reference-core drug_crls） | bt-platform/reference-core/ |
| reference.recalls | The product recalls the FDA, NHTSA and the CPSC publish, as  | 0.00 | 1973-06-08 .. 2026-12-24T11:46:33+00:00 | ok | V1 | 已备（reference-core recalls） | bt-platform/reference-core/ |
| reference.vehicle_complaints | The safety complaints consumers file with NHTSA about vehicl | 0.00 | 1995-01-01 .. 2026-12-24T11:50:42+00:00 | ok | V1 | 已备（reference-core vehicle_complaints，另类小集） | bt-platform/reference-core/ |
| reference.recalls:postings | The FDA's postings of recalls, as the platform knew them: th | 0.00 | 2013-03-13 .. 2026-12-24T11:46:54+00:00 | ok | V1 | 已备（reference-core recall_postings） | bt-platform/reference-core/ |
| reference.treasury_auctions | The US Treasury's auctions of bills, notes, bonds, TIPS and  | 未报 | 2010-01-01 .. 2026-12-24T23:30:06+00:00 | ok | V1 | 已备（reference-core treasury_auctions） | bt-platform/reference-core/ |
| reference.etf_shares | The leveraged and inverse funds' shares outstanding on each  | 0.03 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（reference-core etf_shares） | bt-platform/reference-core/ |
| reference.etf_shares@issuers | The leveraged and inverse funds' own daily numbers as their  | 未报 | 2006-06-13 .. 2026-12-23 | ok | V1 | 已备（reference-core etf_issuers） | bt-platform/reference-core/ |
| reference.clinical_trials | The interventional phase 2 and 3 trials an industry sponsor  | 0.00 | 2000-01-01 .. 2026-12-23T11:30:25+00:00 | ok | V1 | 已备（reference-core clinical_trials） | bt-platform/reference-core/ |
| reference.security_master | One permanent id (sid) per US-listed security since 2018: ki | 未报 | 2018-01-02 .. 2026-12-24T13:36:18+00:00 | ok | V1 | 已备（bt-sync P1 + reference-core 湖副本） | bt-sync/ + bt-platform/reference-core/ |
| reference.security_master:symbols | What each security was called, when: its as-traded ticker ov | 未报 | 2018-01-02 .. 2026-12-24T13:36:18+00:00 | ok | V1 | 已备（同上） | bt-sync/ + bt-platform/reference-core/ |
| reference.security_master:option_roots | Every option root of the ranking and of the lake's equity ta | 未报 | 2018-01-02 .. 2026-12-24T13:36:18+00:00 | ok | V1 | 已备（reference-core option_root_map） | bt-platform/reference-core/ |
| reference.security_master:backlog | The names the security master could not settle: per dataset  | 未报 | 2018-01-02 .. 2026-12-24T13:36:18+00:00 | ok | V1 | 已备（reference-core security_backlog） | bt-platform/reference-core/ |
| reference.security_master@sec-edgar:tickers | SEC's company tickers with exchange, CIK and SIC code, one w | 未报 | .. .. 2026-12-24T13:29:55+00:00 | ok | V1 | 已备（reference-core sec_company_tickers） | bt-platform/reference-core/ |
| reference.security_master@massive:tickers | Massive's exchange-listed US tickers of each session since 2 | 1.01 | 2017-01-03 .. 2026-12-23 | ok | V1 | 已备（reference-core massive_tickers） | bt-platform/reference-core/ |
| reference.universe:activity | Each US security's as-traded ticker, kind, whether it traded | 未报 | .. .. 2026-08-04T11:46:39+00:00 | ok | V1 | 已备（bt-sync P1 导出）；湖文件 14G 见 equity_activity 注 | SigmaFi-Data/bt-sync/ |
| reference.universe:stocks | Every US exchange-listed common stock and ADR on each sessio | 未报 | 2018-01-02 .. 2026-12-24 | ok | V1 | 已备（bt-sync P1） | SigmaFi-Data/bt-sync/ |
| reference.listings | When each US security was listed on an exchange and how it l | 未报 | .. .. 2026-08-04T10:10:42+00:00 | ok | V1 | 已备（bt-sync P1） | SigmaFi-Data/bt-sync/ |
| reference.universe:indices | The constituents of the S&P 500, Nasdaq-100, Dow Jones Indus | 未报 | .. .. 2026-08-04T12:36:54+00:00 | ok | V1 | 已备（bt-sync P1） | SigmaFi-Data/bt-sync/ |
| reference.daily_files | The upstream daily reference files read by path: the VIX fam | 0.00 | 1990-01-02 .. 2026-12-23 | ok | V1 | 已备（market-reference 包） | bt-platform/market-reference/ |
| news.items@capitaliq | Key developments: dated corporate news with headline and sum | 未报 | .. .. 2026-08-04T10:10:42+00:00 | frozen | V1 | 已备（CapIQ 快照 news 表直传中，冻结） | SigmaFi-Data/capiq/ |
| news.items@capitaliq:by_known | Capital IQ's key developments by the quarter they count as k | 未报 | .. .. 2026-12-18T07:41:37+00:00 | frozen | V1 | 已备（CapIQ 快照内） | SigmaFi-Data/capiq/ |
| news.items | Real-time wire news, every 60 s | 未报 | 2026-10-18T05:30:50+00:00 .. 2026-12-24T21:18:06+00:00 | ok | V2 | 元数据已备（datamap 爬取覆盖）；正文平台 documents 按需读 | 本地 warehouse（internal） |
| news.items:events | news_events in the lake: collected news with the time each i | 未报 | 2018-01-01 .. 2026-12-25T00:00:37+00:00 | ok | V1 | 已备-队列（news-events 包已打包待传） | bt-platform/news-events/ |
| news.items:backfill | Full-text wire news history, one file per finished day (news | 1.90 | 2018-01-01 .. 2026-12-23 | ok | V1 | 已备-队列（news-backfill 包 1.90GB 已打包待传） | bt-platform/news-backfill/ |
| news.items:archive | Wire headline archive by quarter, the hot channels (news-arc | 0.00 | 2018-01-01 .. 2026-12-24 | ok | V1 | 已备-队列（news-archive 包已打包待传） | bt-platform/news-archive/ |
| news.items@horizon | Aggregated feeds: public RSS, Hacker News, Telegram, SEC 8-K | 未报 | 2026-10-17T16:14:27+00:00 .. 2026-12-25T00:05:11+00:00 | ok | V2 | 元数据已备（datamap 覆盖）；活源 | 本地 warehouse（internal） |
| news.items@rss | Public RSS feeds (source news), imported hourly | 未报 | 2026-08-30T14:44:20+00:00 .. 2026-12-23T05:39:01+00:00 | stale | V2 | 元数据已备（datamap 覆盖）；stale 源 | 本地 warehouse（internal） |
| filing.transcripts | Transcripts of earnings calls, conference presentations and  | 未报 | .. .. 2026-08-04T09:46:46+00:00 | frozen | V2 | 未备-冻结（2025-05 空洞后由 library 覆盖；元数据在 datamap 爬取内） | 本地 warehouse（internal，元数据） |
| filing.13f@capitaliq | Ownership since 2004: institutional and fund holdings per se | 未报 | .. .. 2026-08-04T12:36:54+00:00 | frozen | V1 | 已备（CapIQ 快照 13F 表直传中，冻结至 2026-03-31） | SigmaFi-Data/capiq/ |
| filing.13f:reports | Every Form 13F report filed on EDGAR as XML since 2013-05, o | 0.00 | 2013-04-01 .. 2026-12-20T07:06:11+00:00 | ok | V1 | 已备-队列（form-13f 包内） | bt-platform/form-13f/ |
| filing.13f:holdings | The holdings of every Form 13F report filed on EDGAR as XML  | 0.00 | 2013-04-01 .. 2026-12-20T07:06:12+00:00 | ok | V1 | 已备-队列（form-13f 包内） | bt-platform/form-13f/ |
| filing.insider | SEC Form 4 insider filings read from sec.gov for the baromet | 0.00 | 2026-09-18 .. 2026-12-24 | ok | V2 | 未备（socket/records 侧，无湖文件；ZipLime insider 本地已备互为覆盖） | — |
| filing.13f | SEC 13F filings of the target list, imported hourly | 未报 | 2026-09-22T15:26:14+00:00 .. 2026-12-19T07:49:01+00:00 | late | V1 | 已备-队列（form-13f 包：平台活源 holdings/reports/source 5.36GB） | bt-platform/form-13f/ |
| filing.insider:delivered | SEC Form 4 filings of the target list, imported hourly | 未报 | 2026-09-22T16:23:48+00:00 .. 2026-12-23T03:27:01+00:00 | ok | V2 | 未备（同 filing.insider） | — |
| filing.index | Every SEC filing since 1994 with SEC's acceptance time, an 8 | 0.00 | 1994-01-01 .. 2026-12-25T00:03:52+00:00 | ok | V1 | 已备-队列（edgar-filings 包：湖 quarterly 文件 1980Q1 起+日更段） | bt-platform/edgar-filings/ |
| filing.adv | Investment advisers as their Form ADV filings stated them, e | 未报 | .. .. 2026-12-20T03:44:50+00:00 | frozen | V1 | 已备-队列（form-adv 包） | bt-platform/form-adv/ |
| filing.adv:funds | The private funds each Form ADV filing lists (Schedule D 7.B | 未报 | .. .. 2026-12-20T03:44:51+00:00 | frozen | V1 | 已备-队列（form-adv 包内） | bt-platform/form-adv/ |
| research.reports | Broker research and call transcripts, imported hourly | 未报 | 2026-08-26T05:42:00+00:00 .. 2026-12-23T04:38:02+00:00 | late | V2 | 未备（socket 语料；元数据在 datamap 爬取范围，正文平台按需读） | 本地 warehouse（internal，元数据） |
| research.reports@alphapai | Research notes and meeting minutes, imported hourly | 未报 | 2026-08-25T09:45:50+00:00 .. 2026-12-23T03:27:01+00:00 | late | V2 | 未备（同 research.reports） | 本地 warehouse（internal，元数据） |
| research.reports@fundaai | Independent research notes, imported hourly | 未报 | 2026-08-26T13:22:49+00:00 .. 2026-12-02T02:21:02+00:00 | stopped | V2 | 未备（已停更；元数据同上） | 本地 warehouse（internal，元数据） |
| research.reports@arxiv | Preprints of the library's topics, one row per version, take | 未报 | .. .. 2026-12-24T06:10:19+00:00 | ok | V2 | 未备（公开源可重取） | — |
| research.reports@nber | Working papers of the library's topics, the latest revision, | 未报 | .. .. 2026-12-08T07:24:18+00:00 | idle | V2 | 未备（公开源可重取） | — |
| research.reports@openalex | Open-access copies of the journal articles research cites, t | 未报 | .. .. 2026-12-24T22:59:20+00:00 | ok | V2 | 未备（公开源可重取） | — |
| research.reports@ssrn | Working papers in finance and economics posted to SSRN, one  | 未报 | .. .. 2026-12-24T21:30:37+00:00 | ok | V2 | 未备（公开源可重取） | — |
| research.broker_notes | Research and market commentary, collected from the research  | 未报 | 2026-08-26T03:54:59+00:00 .. 2026-12-23T04:48:02+00:00 | late | V2 | 未备（socket 语料，元数据 datamap 覆盖） | 本地 warehouse（internal，元数据） |
| research.broker_notes:tmt | Technology, media and telecom sales notes, collected from th | 未报 | 2026-08-26T03:46:29+00:00 .. 2026-12-22T21:31:02+00:00 | ok | V2 | 未备（同上） | 本地 warehouse（internal，元数据） |
| research.subscriptions@yipit | Alternative-data reports, collected from the research mailbo | 未报 | 2026-08-26T03:49:29+00:00 .. 2026-10-29T23:17:16+00:00 | stopped | V2 | 未备（已停更） | — |
| research.subscriptions | Semiconductor and AI infrastructure research, collected from | 未报 | 2026-08-26T03:49:15+00:00 .. 2026-12-22T14:15:01+00:00 | ok | V2 | 未备（另类订阅数据，截面相关性低） | — |
| research.positioning | Positioning workbooks, collected from the research mailbox | 未报 | 2026-09-03T05:49:59+00:00 .. 2026-12-18T16:36:09+00:00 | blocked | V2 | 未备（blocked 源，状态待平台恢复） | — |
| research.task_outputs | Run history of the researchers' offline Terminal tasks, impo | 未报 | .. .. 2026-12-24T14:08:35+00:00 | ok | — | 不备（平台运行产物） | — |
| expert.transcripts | Expert calls and research, imported hourly | 未报 | 2026-08-26T02:04:28+00:00 .. 2026-12-23T05:08:01+00:00 | ok | V2 | 未备（socket 语料，元数据 datamap 覆盖 expert-call） | 本地 warehouse（internal，元数据） |
| expert.transcripts@jiuqian | Expert call notes of the first expert network, imported hour | 未报 | 2026-08-25T09:30:47+00:00 .. 2026-12-08T09:26:31+00:00 | stopped | V2 | 未备（已停更；元数据同上） | 本地 warehouse（internal，元数据） |
| expert.transcripts@acecamp | Expert call notes of the second expert network, imported hou | 未报 | 2026-08-26T05:24:34+00:00 .. 2026-08-26T06:06:33+00:00 | stopped | V2 | 未备（已停更；元数据同上） | 本地 warehouse（internal，元数据） |
| notes.pages | OneNote pages (Microsoft Graph collection) | 未报 | 2026-08-27T04:26:15+00:00 .. 2026-12-21T13:53:03+00:00 | blocked | V2 | 未备（blocked；内部笔记，非截面数据源） | — |
| notes.models | Analyst financial models (shared workbooks), mirrored every  | 未报 | .. .. 2026-12-24T04:51:08+00:00 | ok | V2 | 未备（分析师模型，library socket 按需读；体量未报数） | — |
| docindex.passages | Documents cut into passages for the datalayer's retrieval in | 未报 | .. .. 2026-12-25T00:04:00+00:00 | ok | V3 | 未备-指针（派生切片，可由语料重建） | 留 bt |
| docindex.vectors | Vectors of the passages, for semantic retrieval: the newest  | 未报 | .. .. 2026-12-25T00:04:00+00:00 | ok | V3 | 未备-指针（派生向量，可重建） | 留 bt |
| docindex.documents | The library's documents copied into the research database wi | 未报 | .. .. 2026-12-25T00:06:21+00:00 | ok | V2 | 未备（文档索引层，元数据已由 datamap 爬取覆盖） | 本地 warehouse（internal，元数据） |
| library.reports | The platform's own research: the daily report, the market re | 未报 | .. .. 2026-12-24T01:07:56+00:00 | ok | V2 | 未备（平台自有研报，library socket 按需读） | — |
| equity_core.vol_1d | Daily returns and realised volatility of the lake's equities | 未报 | 2025-11-03 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_core.liquidity_1d | Traded value, volume and quoted spread on the consolidated t | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_core.factor_1d | Market beta, best sector or theme ETF and residual return of | 未报 | 2025-11-03 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_core.spread_1d | Quoted spread on the consolidated NBBO by window of the sess | 未报 | 2026-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_core.effective_spread_1d | Effective half-spread of the exchanges' regular trades again | 未报 | 2026-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_core.liquidity_mini_1d | The liquidity table's share volume and relative volume on th | 未报 | 2025-11-03 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_market.vol_1d | The volatility table's daily returns and realised volatiliti | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_market.factor_1d | The factor table's market beta, best sector or theme ETF, re | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_risk.exposures_1d | The risk model's exposures of each covered US stock at the s | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_risk.factor_returns_1d | The risk model's 18 factor returns of each session (the mark | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_risk.specific_1d | Each covered stock's specific return of the session (what th | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| equity_risk.factor_cov_1d | The risk model's factor covariance for the next session: New | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features，联调补第 15 表） | SigmaFi-Data/bt-sync/ |
| option_surface.surface_1d | Constant-maturity implied volatility, 25-delta skew, front s | 未报 | 2018-01-02 .. 2026-12-23 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| index_vol.market_vol_1d | VIX at the regular open, against its 20-session mean, and it | 未报 | 1990-01-02 .. 2026-12-23 | late | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| calendar.market_1d | Where a session stands against the FOMC's meetings as known  | 未报 | 2018-01-02 .. 2026-12-24 | ok | V1 | 已备（bt-sync features） | SigmaFi-Data/bt-sync/ |
| live_options | Live option summaries of the board (market-live's option pol | 未报 | .. .. .. | idle | — | 不备（serving 流） | — |
| option_metrics | IV, greeks, deck metrics and implied distributions Sigmafi c | 未报 | .. .. 2026-12-23 | ok | V2 | 未备（派生指标，socket/派生层，可由 eod+greeks 重算） | — |
| market_live | Live board and feed socket (market-live), 04:00-20:00 ET | 未报 | .. .. 2026-12-25T00:07:00+00:00 | idle | — | 不备（serving 流） | — |
| market_replay | The market board at any minute of a past session (market-rep | 1.46 | 2025-11-03 .. 2026-12-23 | ok | V3 | 不备（serving 副本） | — |
| events_live | Issuer calendar changes as they land: earnings dates listed, | 未报 | .. .. 2026-12-25T00:07:20+00:00 | ok | — | 不备（serving 流） | — |
| news_live | Each document the library collects, about five seconds after | 未报 | .. .. 2026-12-25T00:07:58+00:00 | ok | — | 不备（serving 流） | — |
| strategy_signals | Live signals of every strategy line, as the signal intake st | 未报 | 2025-09-02 .. 2026-12-24T17:50:05+00:00 | ok | V1 | 未备（engine records，无批量 reader；append-only 活信号，需 platform records 接口专项） | — |
| signal_quotes | The quote of each leg of every live signal at its receipt, a | 未报 | .. .. 2026-12-25T00:08:00+00:00 | ok | V1 | 未备（同 strategy_signals） | — |
| strategy_scores | Every strategy line's live sessions scored on the lake's min | 未报 | .. .. 2026-12-24T20:32:05+00:00 | ok | V1 | 未备（同 strategy_signals） | — |
| strategy_book | The strategy lines held together as one book: what each line | 未报 | .. .. 2026-12-23 | ok | V1 | 未备（book 为 now 快照无历史 PIT；快照价值随时间衰减，建议接 forward 日快照而非回补） | — |
| research_artifacts | The large files of workspace runs (a backtest's trades, dail | 未报 | .. .. 2026-12-25T00:07:01+00:00 | ok | — | 不备（平台运行产物） | — |
| backups | Nightly dumps of the platform's Postgres databases and the l | 未报 | .. .. 2026-12-24T06:30:01+00:00 | ok | — | 不备（平台备份） | — |
| disk_space | Free space on the volumes the data lives on: the archive vol | 未报 | .. .. 2026-12-25T00:07:01+00:00 | ok | — | 不备（平台运维） | — |
| health_report | The checker's last report: every dataset's state, detail, ne | 未报 | .. .. 2026-12-25T00:07:01+00:00 | ok | — | 不备（平台运维） | — |

盘点表补充（mount 实测，register 未报或口径不同者）：
- /data/tiger：tick 214G（equity.trades）、bbo 73G（market_quotes_1m@tiger）、minute 13G（market_bars_1m@tiger）。
- /data/option-archive：option_trade_quote 181G、option_eod_greeks 134G、option_bbo_30m 93G、option_eod 21G、option_open_interest 6.0G、option_universe 85M；/data/option-archive-ext 45G（option.market_eod 全 root 2026+）；/data/option-0dte：quote_1s 187G、trade_quote 28G、quote_1m 4.5G、ohlc_1m 1.2G、parity_forward_1s 673M。
- /data/market-data/parquet（conformed 湖副本）：option_trades 45G、option_greeks 25G、option_bbo_30m 15G、option_eod 4.7G、option_oi 1.5G、equity_1m 1.6G、equity_1d 770M。
- /data/market-data/features 61G = features 15 表的湖 parquet 本体（决策级导出已在 bt-sync P1，不重复搬湖文件）；/data/market-data/reference/panel_1d 5.9G、equity_activity 14G、research_universe_1d 8.7G 分别为 panel/universe 的湖文件基底（决策级导出已备，湖基底列 V2 未备，配额充裕时可补原样包）；reference/capiq 91G = CapIQ 快照本体（直传中）；reference/capiq_keydev 4.5G 为快照派生（可由快照重建，V2 未备）。

## 4. 未备份项及原因

| 项 | 体积 | 原因 / 下一步 |
|---|---|---|
| equity.trades raw（tiger/tick） | 229G（实测 214G） | V3：逐笔，周频截面不用原始粒度；Level 2 按需切片 |
| option.trades:raw / trade_quote | 194G（实测 181G） | V3：同上 |
| option.greeks_eod:raw | 143G（实测 134G） | V3：日频 IV 面已由 option_surface.surface_1d（bt-sync）覆盖 |
| option.bbo_30m:raw | 100G（实测 93G） | V3：30m BBO 原始，汇总口径待 Level 2 定 |
| option.index_quotes:s1（quote_1s） | 187G | V3：指数期权秒级 quote；分钟段已备（option-0dte-1m 包） |
| equity.market_quotes_1m@tiger | 78G（实测 bbo 73G） | V3：session 级 spread 已在 features；1min 聚合（OFI/imbalance）列 Level-2 待办，源留 bt |
| option.market_eod（archive-ext） | 45G | V2 未备：全 root 仅 2026 起，top500 汇总已覆盖主口径；Level 2 扩围时原样搬 |
| equity.market_bars_1m@tiger（2026 全 ticker） | 13.7G | V2 未备：可原样搬（体积可承受）或并入分钟衍生二期；与 since_2018 衍生部分重叠，待 Level-2 口径定 |
| equity.market_bars_1m:exchanges | 未报（湖 all/exchange_1m） | V2 未备：2018 起全 symbol 交易所量分钟，聚合口径需与 since_2018 衍生对齐后做 |
| equity_activity / research_universe_1d / panel_1d 湖基底 | 14G / 8.7G / 5.9G | V2 未备：决策级导出已备；湖基底为冗余保险，配额充裕（现 38%）可下轮补包 |
| capiq_keydev | 4.5G | V2 未备：CapIQ 快照派生，可由快照表重建 |
| strategy_signals / signal_quotes / strategy_scores / strategy_book | 未报 | V1 未备：engine records 无批量 reader，book 为 now 快照无历史；需 platform records 接口专项或改走 forward 日快照，建议单独立项 |
| filing.insider（platform） | 未报 | V2 未备：socket/records 侧无湖文件；ZipLime insider 本地已备互为覆盖 |
| filing.transcripts（platform 冻结版） | 未报 | V2 未备：2025-05 后空洞、library 已接续；元数据在 datamap 爬取内 |
| research/expert/library/notes 语料正文 | 未报 | V2 未备：元数据已由 datamap 全量爬取在本地；正文平台 documents 按需读为设计口径，不整批搬 |
| docindex.passages / vectors | 未报 | V3：派生索引，可由语料重建 |
| equity.borrow@jpmorgan:china | 未报 | V2 未备：socket 侧 forward 小集，无湖文件 |
| 平台运维类（backups/disk_space/health_report/research.task_outputs/research_artifacts）+ serving 流（market_live/news_live/events_live/live_options）+ 当日流（:today/:marks/market_replay）+ 副本（since_2018_copy、greeks watchlist）+ crypto_1m | — | 不备：与截面策略无关 / 无历史资产 / 去重剔除 |

## 5. 断点与续跑

- 上传队列：bt `/scratch/inventory-backup/queue_upload2.sh`（setsid 后台，日志 /scratch/out/inventory-backup/upload.log）；纪律：仅在 bt-sync 与 CapIQ 两条外线**不同时**忙碌时启动新文件（合计 ≤2 路），逐文件 lsjson size 验收，成功写 `<包>.uploaded` 标记，幂等可重跑。QUEUE-COMPLETE 标记出现后，`package_extra.sh` 的续传段自动发送 option-0dte-1m 包。
- 若进程被清：重跑 `setsid nohup /scratch/inventory-backup/queue_upload2.sh` 与 `setsid nohup /scratch/inventory-backup/package_extra.sh` 即可，已传文件按 .uploaded 跳过、rclone copyto 本身幂等。
- 聚合脚本：bt `/scratch/inventory-backup/aggregate_v2.py`（已完跑，AGG-COMPLETE）；打包脚本 `package_v1.sh`（已完跑，PACKAGING-COMPLETE）。
- ⚠️ /scratch 7 天清理（约 2027-01-02）：12 个 tar（28.43GB）须在此前传完；按 bt 出口 ≈1.9MB/s 且与 CapIQ 分时，队列预计 2026-12-27 内传完；若届时未完，tar 可由 mount 源按 package_v1.sh 幂等重打（源在只读 mount，不受清理影响）。
- bt-sync 远端目录在本轮一次 lsd 中未列出（其 upload 脚本仍在传 2022 年 tar，Dropbox 目录在首文件 commit 前不可见属预期），由 bt-sync 主线验收，不在本报告范围。
