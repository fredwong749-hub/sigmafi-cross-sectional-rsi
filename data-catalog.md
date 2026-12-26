# 数据台账 data-catalog（持续搜寻登记表）

建立：2026-12-24。维护规则：新源先登记后下载；分级 A 现在可用 / B 研究用有坑 / C 避开；入库状态：已入库 / 下载中 / 待下载 / 前向积累中 / 采购候选 / 不用。更新节奏指源的发布节奏与我方同步动作。每轮搜寻后 append 修订记录，不删行（降级改分级并注明）。

## 1. 价格 PV

| 名称 | URL | 覆盖 | Licence/商用 | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| Databento（已有订阅） | databento.com | EQUS.SUMMARY EOD 2024-07 起；equities 全量 2018 起；参考数据公司行动 PIT | 订阅合同 | 是 | A | 已有 | 日频同步待建 |
| Sharadar SEP/SF1（Nasdaq Data Link） | data.nasdaq.com | 21,000+ tickers 含退市，1998 起，permaticker，三列复权 | 商业询价 | 是（SF1 datekey） | A | 采购候选（扩围） | bulk |
| EODHD | eodhd.com | 退市保留，bulk 按日全市场 | 商业 $399–499/mo 起 | 部分 | A- | 采购候选（扩围） | 日频 bulk |
| Tiingo Commercial | tiingo.com | 80,000+ tickers，raw+adj 双列 | $50/mo 商业内部 | 部分 | B+ | 原型候选 | 日频 |
| Alpaca SIP | alpaca.markets | 2016 起分钟 consolidated | 禁再分发 | 是 | B | 成本校准候选 | 分钟 |
| Massive/Polygon | massive.com | 退市保留，flat files 未复权 | 商业 $2,499/mo | 是 | B | 采购候选（贵） | 日频 |
| Stooq / Yahoo / Alpha Vantage / FMP / IEX HIST | — | 退市缺失或单所 | 个人/禁建库 | 否 | C | 不用（正式面板） | — |
| HF 价格转存（mito0o852 等） | huggingface.co | Yahoo/Finnhub 转存 | licence 无效 | 否 | C | 不用 | — |
| voigtstefan/sp500（HF） | huggingface.co/datasets/voigtstefan/sp500 | SPY 订单簿 5 秒聚合 2007–2026 | MIT | 是 | A | 待下载（成本参照） | 定期 |

## 2. 基本面 / 公司行动 / 主数据（ZipLime 家族，HF，Apache-2.0，SEC 来源）

| 名称 | URL | 覆盖 | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|
| ZipLime/company-fundamentals | huggingface.co/datasets/ZipLime/company-fundamentals | 16,206 公司 97.9M facts 2009–2026 as-reported | knowledge_date，对账 6/6 一致 | A | 已入库（pin 33eee0de，远端全量 1,646 文件 4.06GB；facts 完整，fundamentals/pit/wide 缺 964 文件 2026-12-24 回填中，见修订记录） | 每日重建，pin 升级前对账 |
| ZipLime/security-master | 同上 /security-master | 23,553 filers，ticker 有效区间 1960–2026 | 是 | A | 下载中 | 同上 |
| ZipLime/corporate-actions | /corporate-actions | 分红/拆股/调整因子，无 ex-date | 是 | A- | 待下载 | 同上 |
| ZipLime/industry-classification | /industry-classification | SIC→NAICS 自建 15 板块，非 GICS | 带日期 spans | A- | 待下载 | 同上 |
| ZipLime/earnings-calendar | /earnings-calendar | 454,611 次 release 时刻到秒 | 是 | A | 待下载 | 同上 |
| Valuein | github.com/valuein/valuein | PIT 基本面 19,000+ 含退市，免费层 S&P500 | filing+accepted_at | A | 对账/备份源 | 云端 |
| edgartools | github.com/dgunning/edgartools | EDGAR 解析全 form，MIT | 自理 | A | 工具待引入 | — |
| Equibles | github.com/daniel3303/Equibles | SEC/13F/insider/FINRA 自托管，AGPL 只跑服务 | 部分 | A- | 候选 | docker 夜更 |
| bitemporal PIT 集（HF） | huggingface.co/datasets/bitemporal | 样本橱窗，方法学参考 | 设计好 | B | 不用（读设计） | — |

## 3. 持仓 / 内部人 / 事件（监管）

| 名称 | URL | 覆盖 | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|
| ZipLime/institutional-portfolio-13f | HF | 2013–2026，修正 lineage，knowledge_date 粗粒度晚≤1天 | 是 | A | 下载中（pin ffac5124） | 季度+修正 |
| ZipLime/insider-trading | HF | Form 4 全量宣称 9.87M 行；远端 pin 本身含 transactions 主表，**本地副本曾因下载脚本分页 bug 只拉 383/2,893 文件** | accepted_at | A | 2026-12-24 对账后回填缺失 2,510 文件（transactions/filings/owners/pit，约 1.99GB），回填后过 verification 门再依赖 | 每日重建，监控新 revision |
| ZipLime/sec-8k-events | HF | 1.76M 篇 8-K item 级，秒级 knowledge_date | 是 | A | 待下载 | 每日 |
| ZipLime/insider-sale-notices | HF | Form 144，2023–2026 | 是 | A | 待下载 | 每日 |
| ZipLime/fund-holdings-nport | HF | 月频基金全持仓 2019–2026，滞后中位 57 天 | filed_date | A- | 待下载 | 月频 |
| ZipLime/congress-trading 等其余 6 集 | HF | 国会交易/国债/FOMC/经济事件/政府合同/COT | 是 | A- | 待评估 | 定期 |
| SEC 官方 13F / Insider bulk | sec.gov | 13F 2013Q2 起，Insider 2006 起，public domain | filing date 自建 | A | 备份/回填源 | 季度/日增量 |
| JohnVeds15/sec-13d-13g（HF） | HF | 13D/G 举牌，CC0，每日更新 | 部分 | A- | 待下载 | 每日 |
| XOOMAR/sec-fails-to-deliver（HF） | HF | SEC FTD 全量 ~11GB | 是 | A- | 待下载 | 每日 |
| eunhoon/us-finra-short-volume（HF） | HF | FINRA 日 short volume，CC BY 标注 | 是 | B（FINRA 条款商用自查） | 待评估 | 日频 |
| Quotelinks/delisted-companies（HF） | HF | 退市名单小表 | — | A- | 待下载（审计用） | 定期 |

## 4. Short / Borrow

| 名称 | URL | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| FINRA short interest 官方文件 | cdn.finra.org | semi-monthly 全市场 22,555 symbols | 内部研究，禁再分发 | settlement+7 工作日发布，vintage 自存 | A | **已入库首期 2026-11-30** | 每月两次，发布窗口自动抓 |
| FINRA Reg SHO short volume | finra.org | 日频 short volume | 同上 | 次日 | A- | 待建管线（见 gap-D） | 日频 |
| ORTEX | ortex.com | 日频 cost-to-borrow/utilization | $49–149/mo 起，bulk 询价 | 宣称 | B | 采购候选 | 日频 |
| S3 Partners | s3partners.net | 机构标准 borrow | 机构价 | 合同须写 PIT 版 | B | 采购候选（后置） | 日频 |
| paperswithbacktest ShortBorrowCost | HF gated | 日频 borrow 统计 | 绑订阅 | 未核 | B | 采购候选评估 | 日频 |

## 5. 分析师预期 / 修正

| 名称 | URL | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| Yahoo quoteSummary 快照（自建） | finance.yahoo.com | EPS/rev 一致预期、epsTrend、修订家数、评级 | 非官方，自用不分发 | 前向积累 | A- | **首跑 502/503 已入库** | 周频 |
| DoltHub post-no-preference/earnings | dolthub.com | 2017 起日频快照（Zacks 系） | 未核实，本机连不上 | 是 | A- | 待法务/网络 | 日频 |
| Estimize/ExtractAlpha | extractalpha.com | 众包预期 | 付费 | 是 | B | 采购候选 | 日频 |
| I/B/E/S、FactSet、Zacks 机构 | — | 预期修正 PIT 历史 | $25K+/年量级 | 是 | B | 采购候选（后置） | 日频 |
| sovai/earnings_surprise（HF） | HF | SUE 校验 | 待核 | 部分 | B | 待评估 | 静态 |

## 6. 因子 / 特征面板

| 名称 | URL | 覆盖 | Licence | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|
| OpenSourceAP/CrossSection | HF + GitHub | 212 predictors + 114 placebos，5.54M 行面板 | CC BY 4.0 | A | 待下载 | 年度 release |
| tidy-finance/factor-library | HF | 179 特征 × 410 万规格 + 成本/容量层 | CC0 | A | 待下载 | 定期 |
| Qlib / alphalens-reloaded | GitHub | 研究框架 | MIT/Apache | A | 参照实现 | — |

## 7. 文本（新闻 / transcripts / filings 全文 / 社交）

| 名称 | URL | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| 自有语料 766K docs | sigmafi-datamap.opencws.top | news 479K/research 166K/expert 57.5K/email/OneNote/earnings 7.7K/13F/Form4 | internal | 双时钟审计待办 | A（壁垒） | 首批元数据 50,000 行上限切片已入库 warehouse/raw/sigmafi-datamap/（2026-12-25 浏览器导出，internal），全量 766,297 待 API/分批 | 持续更新 |
| 自有 fundamental 系统 | sigmafi-fundamental-research.opencws.top | 178 datasets（register 实数）、234 breadth、11 策略线信号/scores、164 features、Databento/Tiger/ThetaData 面板 | internal | PIT judged-line 框架 | A | register 178 datasets + bars_1d 单日 panel 14,437 行 + universe-stocks 5,572 行已入库 warehouse/raw/sigmafi-fundamental/（internal，清单见文末附录）；信号/features 全量待导出 | 持续更新 |
| ZipLime/sec-8k-events | HF | 见 §3 | Apache-2.0 | 秒级 | A | 待下载 | 每日 |
| BeanCounter | HF/GitHub | 全 form 附件级 1996–2023，ODC-By | ODC-By | acceptance | A | 待下载 | 静态 |
| PleIAs/SEC、eloukas/edgar-corpus | HF | 10-K 全文 CC0/Apache，停更 2020 | 干净 | 部分 | A- | 训练/金标用 | 静态 |
| defeatbeta/yahoo-finance-data | HF | transcripts 243K/6,511 tickers + news 1.7M | Yahoo 条款冲突，法务定性 | 部分 | B | 验证用，待法务 | 活跃更新 |
| FNSPID | HF Zihan1004/FNSPID | 新闻 15.7M，1999–2023 | CC BY-NC | ticker+时间戳 | B | 历史验证用 | 停更 |
| Brianferrell787/financial-news-multisource | HF gated | 57.1M 新闻 1990–2025 | 非商用 | 交易日政策 | B | 验证用 | 定期 |
| StockTwits NYU 集 | 学术发布 | 2008–2022 秒级+cashtag | 未核实 | 是 | A- | 待下载核 licence | 静态 |
| Arctic Shift Reddit | 公开归档 | WSB 等全量 | 清洗/licence 成本 | 是 | B | 候选 | 持续 |
| Sell-side/expert 公开集 | — | 不存在合法全量 | — | — | C | 靠自有语料+采购 | — |

## 8. 另类（官方/自采优先）

| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| USAspending.gov | 政府合同 | 全联邦合同 | public domain | 滞后 | A | 待建管线 | 日频 |
| ClinicalTrials.gov | 临床状态迁移 | 全试验登记 | public domain | 状态历史 | A | 待建管线 | 日频 |
| SAMPOQ 供应链 | 供应链图种子 | 10-K 抽取 | 待核 | 部分 | B | 种子，自抽为主 | 静态 |
| PatentsView/USPTO | 专利 | 全美专利 | public domain | 申请/授权日 | A- | 待评估（慢因子） | 周频 |
| ATS 招聘（Greenhouse/Lever API） | 招聘 | 公司级岗位 | 公开 API，ToS 自查 | 只能前向 | B | 前向积累候选 | 周频 |
| App 排名（Apple RSS 等） | 运营量 | 榜单 | 公开 | 只能前向 | B | 前向积累候选 | 日频 |
| Wikipedia pageviews | 关注度 | 公司页浏览 | CC0 API | 历史可回溯 | A- | 待建管线 | 日频 |
| 信用卡/流量/卫星 | 消费 | 无免费公司级面板，HF 全合成 | — | — | C | 不用 | — |

## 9. 期权

| 名称 | URL | 覆盖 | Licence | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|
| ThetaData（已有） | thetadata.net | 期权链/Greeks | 订阅 | A | 已有（fundamental 系统内） | 日频 |
| paperswithbacktest Options-Daily | HF gated | 日频期权 | 绑订阅 | B | 采购候选 | 日频 |
| FinzData options 样本 | HF | EOD 样本 | other | B | 验质量 | 样本 |

## 10. 指数成分 / Universe

| 名称 | URL | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| Norgate Platinum | norgatedata.com | 历史指数成分+退市 | $630/年，Windows DB 无 API | 是 | A- | 采购候选 | 日频 |
| jwigginton/index-constituents-sp500 | HF | S&P500 历史成分，2024 停更 | 无 licence | 部分 | B | 参考 | 停更 |
| 自建流动性 universe | 本地 | ADV/价格/市值滚动门槛，退市保留 | 自有 | 是 | A | 待建（主路线） | 周频 |

## 缺口清单（本轮深化搜寻中）
borrow 日频开源替代、预期 PIT 历史、指数成分开源重建、期权链历史开源、新闻实时源、transcripts 尾部、供应链、专利、招聘、app 排名、信用卡聚合、13D/G 结构化、activist、Reg SHO 日频、FTD、ATS/dark pool。结果见 survey-gap-a/b/c/d.md，确认后登记入表。

## 修订记录
- 2026-12-24 建立：登记已普查源（survey-hf-structured/github/pv/text-alt/synthesis + data-universe-plan）。
- 2026-12-24 revision 对账（survey-ziplime-revisions-20261224.md）：四集 HF head 与本地 pin 全部一致，无新 revision（fundamentals 33eee0de / security-master 3b922e65 / 13F ffac5124 / insider 56fc3c1d，lastModified 2026-12-21 / 12-21 / 12-24 / 12-24）。
- 2026-12-24 完整性纠错（重大）：download_ziplime.py 的 tree 抓取未跟随 HF 分页 cursor（单页上限 1,000 条目），导致 insider 只下 383/2,893 文件、fundamentals 只下 682/1,646 文件；此前「完整性门 ok」是 manifest 与磁盘自洽、未与远端全量对账的假阳性。全量分页对账：security-master 35/35、13F 395/395 完整；fundamentals 缺 964 文件约 592MB（data/fundamentals 93 + fundamentals_wide 557 + pit 292 + 杂项；**data/facts 完整无缺**）；insider 缺 2,510 文件约 1.99GB（pit 1,028 + transactions 474 + filings 475 + owners 229 + features 227 + 杂项）。脚本已修复（跟随 Link cursor）；缺失文件按原 pin 回填，补充 manifest 落 warehouse/raw/ziplime/manifest-backfill-20261224.json。教训：完整性门必须与远端权威清单对账，不能只对自家 manifest。

## 11. 缺口深化第一轮新发现（2026-12-24，详见 survey-gap-a/b/c/d.md）

| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 | 更新节奏 |
|---|---|---|---|---|---|---|---|
| IBKR Shortstock usa.txt | borrow 日频 | 1.5–1.95 万只 fee/rebate/可借量，盘中刷新 | 无明示，法务确认；本 VM FTP 权限关，走 HTTP | 快照无历史 | B+ | 脚本就绪，首跑被 Akamai 403+FTP 关双拦，待开权限/换机跑 | 日频 |
| iBorrowDesk | borrow 历史 | 免费滚动 1 年，$10/mo 回 2015 | 无条款 | 日频 | B- | 候选 | 日频 |
| Estimize 自助 API | 预期 PIT | 3,000+ 只 2012 起带时间戳估计 | $249/mo 起，商用待确认 | 真 PIT 永不重述 | B+ | 采购候选（约 $3K/年） | 日频 |
| Earnings Whispers | whisper/guidance | 约 4,500 只 | $24,995/年 | 事件级 | B | 候选 | 事件 |
| fja05680/sp500（GitHub ★983） | S&P500 成分 | 1996 起每日名单+变更源 | MIT，上游穿透存疑 | 每变更日 | B+ | 待下载三源对账 | 持续 |
| louissll / unliftedq 成分集 | S&P500+Nasdaq100 | 每日 PIT 1996/2007 起 | CC-BY-SA / MIT | 是 | B | 对账源 | 持续 |
| iShares IWM 持仓+Wayback | Russell2000 成分 | 约 245 月末快照 2006–2026 | BlackRock 条款 unknown | 月末 as-of | B | 唯一免费路，待抓 | 月频 |
| DoltHub options | 期权链历史 | 约 2,321 只 2019 起抽样链 IV/Greeks | public domain 主张，上游不明 | EOD 快照 | B+ | 研究验证，dolt clone | 日频 |
| Cboe DataShop / OCC 统计 | 期权官方 | 2012 起全 OPRA EOD 约 $7.2–8.5K 买断；OCC 日频免费 | 内部用 | 官方 EOD | B+/A- | 采购候选/OCC 待抓 | 日频 |
| Tiingo News Commercial | 新闻实时 | 70M+ 存档 65K+ tickers，$50/mo | 内部商用明示 | 双戳，历史仅滚动 3 个月 | A- | **采购候选，落盘时间敏感** | 实时 |
| GDELT 2.0 GKG | 新闻长历史 | 2015 起 15 分钟批 orgs/tone | 开放商用 | DATEADDED，无 ticker 自映射 | A- | 待建管线 | 15 分钟 |
| earningscallsapi.com Pro | transcripts | 132K calls/7,000+ 公司 2020 起，$49/mo | 商用+caching 明示 | call 日期 | A- | 采购候选，先抽 50 尾部实测 | 持续 |
| EarningsCall.biz Commercial | transcripts | 9,000+ 公司含 OTC，$80–99/mo 起 | 商用档明确 | 约 50% 15 分钟出稿 | A- | 采购候选，同上实测 | 持续 |
| Alpha Vantage transcript | transcripts | 2010Q1 起 speaker 分段 | 免费限 personal | 无 call 日期需对齐 | B | 验证用 | 按需 |
| SAMPOQ+Zenodo vintage | 供应链图 | 16,042 边，月度快照 DOI | CC BY 4.0 | vintage 防前视 | B+ | 待下载 | 月频 |
| ImportYeti API | 海关 BOL | 70M+ 提单 2015 起，2,734 家约 $96–246 | 自助 credits | 到港日滞后 1–2 周 | B+ | 采购候选 | 持续 |
| Google Patents BigQuery | 专利 | 全球 100M+，1TiB/月免费查询 | CC BY 4.0 | grant 日级季度 vintage | A- | 待建管线 | 季度 |
| PatentsView/USPTO ODP | 专利 | 1976 起 9.1M，须 ID.me key | public domain | 季度全量 | A- | 备选 | 季度 |
| ATS 公开板自采（Greenhouse/Lever/Ashby/SmartRecruiters） | 招聘 | slug 即公司，偏科技成长 | 端点公开，商用未核 | 只能前向 | A- | **前向积累待启动** | 周频 |
| Workday 隐藏 JSON 端点 | 招聘大雇主 | NVIDIA/Salesforce 等 | 未文档化 | 只能前向，本环境超时未验 | B+ | 待生产网络复测 | 周频 |
| WARN Index（HF） | 裁员 | 1989 起 96,756 条 | CC BY 4.0 | first-seen 锚 | A | 待下载 | 持续 |
| Indeed Hiring Lab | 招聘指数 | 2020 起 sector/state 日频 | CC BY 4.0 | 方法修订须 git 版本 | A- | 待下载 | 日频 |
| Apple legacy RSS+iTunes Lookup | app 排名/评分 | 榜单无历史，rating 差分代理 | 公开，商用未核 | 只能前向 | A- | 前向积累候选 | 日频 |
| AppGoblin | app 数据 | 约 5M app 两快照+API | 数据集 CC BY 4.0 | 含插值估计 | B+ | 待评估 | 定期 |
| Chicago Fed CARTS（ALFRED） | 消费 nowcast | 2018 起周频零售 | Fed 发布 | 须 ALFRED vintage | A- | 待建管线 | 周频 |
| OI Economic Tracker（Affinity） | 消费 | MCC×收入×地区 2020 起 | licence 未明 | 周频 | B+ | 待确认 | 周频 |
| Wikimedia Pageviews | 关注度 | 2015-07 起日频单文章 | CC0 | 约 1 天延迟 | A | 待建管线 | 日频 |
| CrUX BigQuery / Tranco | 流量 | 月频 bucket / 日榜 2019 起 | CC BY / CC BY-NC 瑕疵 | 月/30 天平滑 | B+/B | 候选 | 月/日 |
| Google Trends 官方 API alpha | 搜索趋势 | 滚动 1,800 天一致标度 | 申请制条款未公开 | 滞后约 2 天 | B | **待申请** | 日频 |
| EDGAR 13D/G 自建+edgartools XML | activist | 全历史，2024-12 起强制 XML | MIT+公共领域 | accepted_at | A | 待建管线 | 日频 |
| FINRA Reg SHO short volume CDN | short volume 日频 | 2018-08 起（分设施 2009 起）当晚发布 | FINRA 条款禁再分发/建库，商用书面确认 | T+1 | B+ | 待条款确认后落库 | 日频 |
| SEC FTD 官方半月 zip | fails-to-deliver | 2004-02 起，滞后约 15 天 | 公共领域 | 期末+15 天 | A | 待建管线 | 半月 |
| FINRA OTC Transparency ATS | dark pool | 周频 2021-12 起，月频 2014-05 起，initialPublishedDate | FINRA 条款限制 | Tier1 滞后 2 周 | B+ | 先月频验 IC | 周/月 |
| SEC litigation/AAER 自建 | 执法 | 1996 起 | 公共领域 | 发布日 | A- | 待建映射 | 持续 |
| ZipLime/us-government-contracts | 政府合同 | 13.5M 交易 1,700 家上市公司 FY2005 起 | Apache-2.0 | knowledge_date 含 DoD 延迟建模 | A | 待下载直接接入 | 定期 |
| ClinicalTrials API v2+AACT | 临床 | 611,764 研究，月度快照重构 PIT | 政府数据 | 快照 | A- | 待建管线 | 月频 |
| openFDA | 药品批准 | 批准事件 | openFDA 条款 | 事件日 | B | 候选 | 持续 |

修正记录：JohnVeds15 13D/G 集仅 2026-09-27 起约 3 个月（非全历史，降 B 参照）；eunhoon short volume 仅 49 只×20 天玩具样本（降 C）；HF dark-pool 集为合成 AML（C）。

## 9. Orderbook / Tick（2026-12-24 攻坚，详见 orderbook-plan.md）

| 名称 | 粒度 | 覆盖 | Licence | 分级 | 入库状态 |
|---|---|---|---|---|---|
| IEX HIST DEEP/TOPS/DPLS | L2/L1/L3 | IEX 单所 ~2.9%，2016/2017/2024 起，全天 6.9GiB | HIST 条款+署名 | A- | 免费 T+1 仍开；本机 IP 被 Cloudflare 403，样本已入仓解析，真实全天待外部 IP 下载 |
| Databento EQUS.MINI / XNAS.ITCH / XNYS.PILLAR | L1 / L3 / L2 | 多所聚合 / Nasdaq 14.21% / NYSE 8.2%，2018 起 | 订阅，商用 Plus 起待确认 | A | 已有关系，get_cost 三组实测待跑 |
| Massive (Polygon) quotes/trades | L1 SIP | 全市场，2003 起，quotes 年 1.63TB | Business $2,499/mo 商用 | A- | 采购候选（与 Databento 二选一） |
| Nasdaq TotalView-ITCH 历史 / NYSE TAQ / OpenBook | L3 / L1 / L2 | 单所/全市场 | 商用订阅 $3,800–5,000/mo 量级 | B | 询价候选 |
| voigtstefan/sp500（HF） | SPY 5 秒聚合簿 | 2007–2026，4,876 日 | MIT 标签，上游 LOBSTER 授权未明 | B+ | 待全量下载（成本参照，ts 墙钟陷阱） |
| Nasdaq EMI / NYSE TAQ 样本日 | L3 / L1 | 全 symbol 样本日 | 再分发未明 | B | 待下载做流动性截面 |
| HF/Kaggle tick 转存 | 不一 | 不完整 | licence 不穿透 | C | 不用（仅解析原型） |

- 2026-12-24 PV 攻坚：defeatbeta US PV 全量入库 warehouse/raw/pv（37.9M 行/12,749 symbols/1994-2026，split-adjusted 无 adj_close，red licence 原型层）；Nasdaq 官方 symbol directory 快照（5,585+7,718）；Stooq 门控未下。curated pv_daily 年分区 37.9M 行。采购决策包 pv-procurement-decision.md。

## 附录：SigmaFi fundamental dataset register（2026-12-25 浏览器导出，internal）

来源 warehouse/raw/sigmafi-fundamental/datasets-register-20261225.json（read_at 2026-12-25T00:20:00.377764+00:00，generated_at 2026-12-25T00:07:01+00:00）。共 **178 datasets**（此前记 ~169，以 register 为准）；state: ok 137, late 5, stale 1, blocked 2, idle 8, frozen 21, stopped 4；layer: conformed 56, derived 28, feature 15, raw 72, serving 7。coverage bytes 仅 63 个 dataset 有报数，合计 985,007,738,093 bytes（0.985 TB，含 raw/conformed 重叠，不可当总存储）。原始 register internal，不进 Dropbox 公开目录。

| id | asset | layer | state | through | coverage first–last | symbols | sessions | bytes |
|---|---|---|---|---|---|---:|---:|---:|
| corpaction.events:payments | corporate_action | conformed | ok | 2026-12-24T23:20:16+00:00 | –2026-12-24T23:20:16+00:00 |  |  | 4,096 |
| corpaction.events | corporate_action | derived | ok | 2026-12-24T02:33:35+00:00 | –2026-12-24T02:33:35+00:00 |  |  | 33,790,053 |
| corpaction.events:lineage | corporate_action | derived | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| corpaction.events:witness | corporate_action | raw | ok | 2026-12-24T02:20:56+00:00 | –2026-12-24T02:20:56+00:00 |  |  |  |
| equity.auctions | equity | conformed | ok | 2026-12-23 | 2018-05-01–2026-12-23 |  | 2175 | 638,034,888 |
| equity.bars_1d:utc_day | equity | conformed | ok | 2026-12-23 | 2025-11-03–2026-12-23 | 391 | 287 | 692,110,959 |
| equity.bars_1m | equity | conformed | ok | 2026-12-23 | 2025-11-03–2026-12-23 | 391 | 287 | 1,460,344,119 |
| equity.bars_1m:as_seen | equity | conformed | ok | 2026-12-24 | 2026-11-27–2026-12-24 |  | 20 |  |
| equity.bars_1m:marks | equity | conformed | idle | 2026-12-25T00:00:00+00:00 | 2025-11-03–2026-12-24 | 391 | 288 | 1,463,785,652 |
| equity.bars_1m:today | equity | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 391 | 288 | 1,463,785,652 |
| equity.borrow | equity | conformed | ok | 2026-12-25T00:00:09+00:00 | –2026-12-25T00:00:09+00:00 |  |  |  |
| equity.borrow@jpmorgan:global | equity | conformed | ok | 2026-12-23T23:15:00+00:00 | –2026-12-23T23:15:00+00:00 |  |  |  |
| equity.halts | equity | conformed | ok | 2026-12-24 | 2018-05-01–2026-12-24 |  | 2176 | 12,062,246 |
| equity.market_bars_1d:official | equity | conformed | ok | 2026-12-23 | 2017-11-01–2026-12-23 |  |  | 14,059,282 |
| equity.market_bars_1m | equity | conformed | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| equity.market_bars_1m:as_seen | equity | conformed | ok | 2026-12-23 | 2026-11-27–2026-12-23 |  | 19 |  |
| equity.market_bars_1m:exchanges | equity | conformed | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| equity.market_bars_1m:today | equity | conformed | idle | 2026-12-25T00:00:00+00:00 | –2026-12-25T00:00:00+00:00 |  |  |  |
| equity.market_quotes_1m | equity | conformed | ok | 2026-12-24 | –2026-12-24 |  |  |  |
| equity.market_quotes_1m:today | equity | conformed | idle | 2026-12-25T00:00:00+00:00 | –2026-12-25T00:00:00+00:00 |  |  |  |
| equity.short_interest | equity | conformed | ok | 2026-12-24T23:30:54+00:00 | –2026-12-24T23:30:54+00:00 |  |  |  |
| equity.short_volume | equity | conformed | ok | 2026-12-24 | 2018-08-01–2026-12-24 |  | 2112 | 254,410,413 |
| equity.bars_1d | equity | derived | ok | 2026-12-23 | 2025-11-03–2026-12-23 |  | 287 | 10,039,538 |
| equity.bars_1d:panel | equity | derived | ok | 2026-08-04T11:46:39+00:00 | –2026-08-04T11:46:39+00:00 |  |  |  |
| equity.liquidity_tiers | equity | derived | ok | 2026-12-23 | 2026-01-30–2026-12-23 |  | 227 | 45,455,597 |
| equity.market_bars_1d | equity | derived | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 246 | 121,705,811 |
| equity_core.effective_spread_1d | equity | feature | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 245 |  |
| equity_core.factor_1d | equity | feature | ok | 2026-12-23 | 2025-11-03–2026-12-23 |  | 287 |  |
| equity_core.liquidity_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_core.liquidity_mini_1d | equity | feature | ok | 2026-12-23 | 2025-11-03–2026-12-23 |  | 287 |  |
| equity_core.spread_1d | equity | feature | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 245 |  |
| equity_core.vol_1d | equity | feature | ok | 2026-12-23 | 2025-11-03–2026-12-23 |  | 287 |  |
| equity_market.factor_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_market.vol_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_risk.exposures_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_risk.factor_cov_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_risk.factor_returns_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity_risk.specific_1d | equity | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| equity.market_bars_1d@capitaliq | equity | raw | frozen | 2026-08-04T11:46:39+00:00 | –2026-08-04T11:46:39+00:00 |  |  |  |
| equity.market_bars_1m@tiger | equity | raw | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 246 | 13,651,524,672 |
| equity.market_bars_1m@tiger:since_2018 | equity | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 32,255,336,111 |
| equity.market_bars_1m@tiger:since_2018_copy | equity | raw | ok | 2026-12-22 | 2018-01-02–2026-12-22 |  | 2256 | 32,242,152,674 |
| equity.market_quotes_1m@tiger | equity | raw | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 245 | 78,170,889,421 |
| equity.trades | equity | raw | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 246 | 229,293,206,623 |
| market_live | equity | serving | idle | 2026-12-25T00:07:00+00:00 | –2026-12-25T00:07:00+00:00 |  |  |  |
| market_replay | equity | serving | ok | 2026-12-23 | 2025-11-03–2026-12-23 | 391 | 287 | 1,460,344,119 |
| expert.transcripts | expert_call | raw | ok | 2026-12-23T05:08:01+00:00 | 2026-08-26T02:04:28+00:00–2026-12-23T05:08:01+00:00 |  |  |  |
| expert.transcripts@acecamp | expert_call | raw | stopped | 2026-08-26T06:06:33+00:00 | 2026-08-26T05:24:34+00:00–2026-08-26T06:06:33+00:00 |  |  |  |
| expert.transcripts@jiuqian | expert_call | raw | stopped | 2026-12-08T09:26:31+00:00 | 2026-08-25T09:30:47+00:00–2026-12-08T09:26:31+00:00 |  |  |  |
| filing.13f:holdings | filing | conformed | ok | 2026-12-20T07:06:12+00:00 | –2026-12-20T07:06:12+00:00 |  |  | 4,096 |
| filing.13f:reports | filing | conformed | ok | 2026-12-20T07:06:11+00:00 | –2026-12-20T07:06:11+00:00 |  |  | 4,096 |
| filing.adv | filing | conformed | frozen | 2026-12-20T03:44:50+00:00 | –2026-12-20T03:44:50+00:00 |  |  |  |
| filing.adv:funds | filing | conformed | frozen | 2026-12-20T03:44:51+00:00 | –2026-12-20T03:44:51+00:00 |  |  |  |
| filing.13f | filing | raw | late | 2026-12-19T07:49:01+00:00 | 2026-09-22T15:26:14+00:00–2026-12-19T07:49:01+00:00 |  |  |  |
| filing.index | filing | raw | ok | 2026-12-25T00:03:52+00:00 | –2026-12-25T00:03:52+00:00 |  |  | 4,096 |
| filing.insider:delivered | filing | raw | ok | 2026-12-23T03:27:01+00:00 | 2026-09-22T16:23:48+00:00–2026-12-23T03:27:01+00:00 |  |  |  |
| filing.transcripts | filing | raw | frozen | 2026-08-04T09:46:46+00:00 | –2026-08-04T09:46:46+00:00 |  |  |  |
| index.bars_1d | index | conformed | ok | 2026-12-24 | 1975-01-02–2026-12-24 |  |  | 30,452 |
| index.bars_1m | index | conformed | ok | 2026-12-23 | 2018-01-02–2026-12-24 |  | 2258 | 117,190,618 |
| index.bars_1m:as_seen | index | conformed | ok | 2026-12-24 | 2026-11-27–2026-12-24 |  | 20 |  |
| index.bars_1m:today | index | conformed | idle | 2026-12-24T18:17:00+00:00 | –2026-12-24T18:17:00+00:00 |  |  |  |
| index.vol_1d | index | conformed | ok | 2026-12-23 | 1990-01-02–2026-12-23 |  |  | 30,452 |
| index.vol_1d:vix_3m | index | conformed | ok | 2026-12-23 | 2009-09-18–2026-12-23 |  |  | 30,452 |
| index.vol_1d:vix_9d | index | conformed | ok | 2026-12-23 | 2011-01-04–2026-12-23 |  |  | 30,452 |
| index.vol_1d:vvix | index | conformed | ok | 2026-12-23 | 2006-03-06–2026-12-23 |  |  | 30,452 |
| index.vol_1d:vxn | index | conformed | ok | 2026-12-23 | 2009-09-14–2026-12-23 |  |  | 30,452 |
| index_vol.market_vol_1d | index | feature | late | 2026-12-23 | 1990-01-02–2026-12-23 |  | 9313 |  |
| docindex.documents | library | conformed | ok | 2026-12-25T00:06:21+00:00 | –2026-12-25T00:06:21+00:00 |  |  |  |
| docindex.passages | library | derived | ok | 2026-12-25T00:04:00+00:00 | –2026-12-25T00:04:00+00:00 |  |  |  |
| docindex.vectors | library | derived | ok | 2026-12-25T00:04:00+00:00 | –2026-12-25T00:04:00+00:00 |  |  |  |
| research.task_outputs | library | raw | ok | 2026-12-24T14:08:35+00:00 | –2026-12-24T14:08:35+00:00 |  |  |  |
| research.broker_notes | mail | raw | late | 2026-12-23T04:48:02+00:00 | 2026-08-26T03:54:59+00:00–2026-12-23T04:48:02+00:00 |  |  |  |
| research.broker_notes:tmt | mail | raw | ok | 2026-12-22T21:31:02+00:00 | 2026-08-26T03:46:29+00:00–2026-12-22T21:31:02+00:00 |  |  |  |
| research.positioning | mail | raw | blocked | 2026-12-18T16:36:09+00:00 | 2026-09-03T05:49:59+00:00–2026-12-18T16:36:09+00:00 |  |  |  |
| research.subscriptions | mail | raw | ok | 2026-12-22T14:15:01+00:00 | 2026-08-26T03:49:15+00:00–2026-12-22T14:15:01+00:00 |  |  |  |
| research.subscriptions@yipit | mail | raw | stopped | 2026-10-29T23:17:16+00:00 | 2026-08-26T03:49:29+00:00–2026-10-29T23:17:16+00:00 |  |  |  |
| news.items:events | news | conformed | ok | 2026-12-25T00:00:37+00:00 | –2026-12-25T00:00:37+00:00 |  |  |  |
| news.items:archive | news | derived | ok | 2026-12-24T18:01:57+00:00 | 2018-01-01–2026-12-24 |  |  | 3,556,508 |
| news.items@capitaliq:by_known | news | derived | frozen | 2026-12-18T07:41:37+00:00 | –2026-12-18T07:41:37+00:00 |  |  |  |
| news.items | news | raw | ok | 2026-12-24T21:18:06+00:00 | 2026-10-18T05:30:50+00:00–2026-12-24T21:18:06+00:00 |  |  |  |
| news.items:backfill | news | raw | ok | 2026-12-23 | 2018-01-01–2026-12-23 |  | 3279 | 1,895,525,512 |
| news.items@capitaliq | news | raw | frozen | 2026-08-04T10:10:42+00:00 | –2026-08-04T10:10:42+00:00 |  |  |  |
| news.items@horizon | news | raw | ok | 2026-12-25T00:05:11+00:00 | 2026-10-17T16:14:27+00:00–2026-12-25T00:05:11+00:00 |  |  |  |
| news.items@rss | news | raw | stale | 2026-12-23T05:39:01+00:00 | 2026-08-30T14:44:20+00:00–2026-12-23T05:39:01+00:00 |  |  |  |
| news_live | news | serving | ok | 2026-12-25T00:07:58+00:00 | –2026-12-25T00:07:58+00:00 |  |  |  |
| notes.models | notes | raw | ok | 2026-12-24T04:51:08+00:00 | –2026-12-24T04:51:08+00:00 |  |  |  |
| notes.pages | notes | raw | blocked | 2026-12-21T13:53:03+00:00 | 2026-08-27T04:26:15+00:00–2026-12-21T13:53:03+00:00 |  |  |  |
| option.bbo_30m | option | conformed | ok | 2026-12-23 | 2025-11-03–2026-12-23 | 348 | 287 | 15,414,743,776 |
| option.eod | option | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 397 | 288 | 4,706,216,515 |
| option.greeks_eod | option | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 397 | 288 | 25,809,907,438 |
| option.greeks_eod:watchlist | option | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 397 | 288 | 25,809,907,438 |
| option.index_quotes:as_seen | option | conformed | ok | 2026-12-24 | 2026-11-27–2026-12-24 |  | 20 |  |
| option.index_quotes:today | option | conformed | idle | 2026-12-24T18:00:00+00:00 | –2026-12-24T18:00:00+00:00 |  |  |  |
| option.open_interest | option | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 397 | 288 | 1,364,416,506 |
| option.trades | option | conformed | ok | 2026-12-24 | 2025-11-03–2026-12-24 | 395 | 288 | 47,705,524,734 |
| option_metrics | option | derived | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| option_surface.surface_1d | option | feature | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| option.bbo_30m:raw | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 99,581,345,676 |
| option.eod:raw | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 21,794,196,013 |
| option.greeks_eod:raw | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 143,230,592,405 |
| option.index_quotes | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| option.index_quotes:s1 | option | raw | ok | 2026-12-23 | 2022-01-03–2026-12-23 |  | 1249 |  |
| option.index_trades | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 |  |
| option.index_trades:bars | option | raw | ok | 2026-12-23 | 2022-01-03–2026-12-23 |  | 1249 |  |
| option.market_eod | option | raw | ok | 2026-12-23 | 2026-01-02–2026-12-23 |  | 246 | 2,386,744,918 |
| option.open_interest:raw | option | raw | ok | 2026-12-24 | 2018-01-02–2026-12-24 |  | 2258 | 6,433,324,653 |
| option.parity_forward | option | raw | frozen | 2026-11-29T19:19:34+00:00 | –2026-11-29T19:19:34+00:00 |  |  |  |
| option.trades:raw | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 193,891,168,431 |
| option.universe | option | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 83,637,304 |
| live_options | option | serving | idle |  |  |  |  |  |
| backups | platform | derived | ok | 2026-12-24T06:30:01+00:00 | –2026-12-24T06:30:01+00:00 |  |  |  |
| health_report | platform | derived | ok | 2026-12-25T00:07:01+00:00 | –2026-12-25T00:07:01+00:00 |  |  |  |
| disk_space | platform | raw | ok | 2026-12-25T00:07:01+00:00 | –2026-12-25T00:07:01+00:00 |  |  |  |
| reference.clinical_trials | reference | conformed | ok | 2026-12-23T11:30:25+00:00 | –2026-12-23T11:30:25+00:00 |  |  | 4,096 |
| reference.drug_approvals | reference | conformed | ok | 2026-12-23T11:30:15+00:00 | –2026-12-23T11:30:15+00:00 |  |  | 4,096 |
| reference.drug_crls | reference | conformed | ok | 2026-12-21T23:45:06+00:00 | –2026-12-21T23:45:06+00:00 |  |  | 4,096 |
| reference.fees | reference | conformed | ok | 2026-12-24T12:50:26+00:00 | –2026-12-24T12:50:26+00:00 |  |  | 11,570 |
| reference.fomc | reference | conformed | ok | 2026-12-24T12:50:24+00:00 | –2026-12-24T12:50:24+00:00 |  |  | 8,069 |
| reference.fomc:beige_book | reference | conformed | ok | 2026-12-24T12:50:26+00:00 | –2026-12-24T12:50:26+00:00 |  |  | 10,884 |
| reference.fomc:minutes | reference | conformed | ok | 2026-12-24T12:50:25+00:00 | –2026-12-24T12:50:25+00:00 |  |  | 11,863 |
| reference.fx_rates | reference | conformed | ok | 2026-12-24T16:30:05+00:00 | –2026-12-24T16:30:05+00:00 |  |  | 4,096 |
| reference.macro_releases | reference | conformed | ok | 2026-12-24T15:00:45+00:00 | –2026-12-24T15:00:45+00:00 |  |  | 188,162 |
| reference.rates | reference | conformed | ok | 2026-12-22T21:00:00+00:00 | 2000-07-03–2026-12-22 |  |  | 6,563 |
| reference.recalls | reference | conformed | ok | 2026-12-24T11:46:33+00:00 | –2026-12-24T11:46:33+00:00 |  |  | 12,288 |
| reference.recalls:postings | reference | conformed | ok | 2026-12-24T11:46:54+00:00 | –2026-12-24T11:46:54+00:00 |  |  | 4,096 |
| reference.treasury_auctions | reference | conformed | ok | 2026-12-24T23:30:06+00:00 | –2026-12-24T23:30:06+00:00 |  |  |  |
| reference.vehicle_complaints | reference | conformed | ok | 2026-12-24T11:50:42+00:00 | –2026-12-24T11:50:42+00:00 |  |  | 4,096 |
| reference.earnings_dates | reference | derived | ok | 2026-12-24 | 2018-01-02–2026-12-24 |  | 2343 | 379,899,824 |
| reference.listings | reference | derived | ok | 2026-08-04T10:10:42+00:00 | –2026-08-04T10:10:42+00:00 |  |  |  |
| reference.market_cap:by_security | reference | derived | frozen | 2026-12-21T07:18:52+00:00 | –2026-12-21T07:18:52+00:00 |  |  |  |
| reference.security_master | reference | derived | ok | 2026-12-24T13:36:18+00:00 | –2026-12-24T13:36:18+00:00 |  |  |  |
| reference.security_master:backlog | reference | derived | ok | 2026-12-24T13:36:18+00:00 | –2026-12-24T13:36:18+00:00 |  |  |  |
| reference.security_master:option_roots | reference | derived | ok | 2026-12-24T13:36:18+00:00 | –2026-12-24T13:36:18+00:00 |  |  |  |
| reference.security_master:symbols | reference | derived | ok | 2026-12-24T13:36:18+00:00 | –2026-12-24T13:36:18+00:00 |  |  |  |
| reference.spread_backcast | reference | derived | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| reference.universe | reference | derived | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 77,774,303 |
| reference.universe:activity | reference | derived | ok | 2026-08-04T11:46:39+00:00 | –2026-08-04T11:46:39+00:00 |  |  |  |
| reference.universe:indices | reference | derived | ok | 2026-08-04T12:36:54+00:00 | –2026-08-04T12:36:54+00:00 |  |  |  |
| reference.universe:stocks | reference | derived | ok | 2026-12-24 | 2018-01-02–2026-12-24 |  |  |  |
| calendar.market_1d | reference | feature | ok | 2026-12-24 | 2018-01-02–2026-12-24 |  | 2258 |  |
| equity.borrow@jpmorgan:china | reference | raw | ok | 2026-12-24T00:38:24+00:00 | –2026-12-24T00:38:24+00:00 |  |  |  |
| equity.short_interest@capitaliq | reference | raw | frozen | 2026-08-04T09:48:46+00:00 | –2026-08-04T09:48:46+00:00 |  |  |  |
| filing.13f@capitaliq | reference | raw | frozen | 2026-08-04T12:36:54+00:00 | –2026-08-04T12:36:54+00:00 |  |  |  |
| filing.insider | reference | raw | ok | 2026-12-24 | 2026-09-18–2026-12-24 |  | 83 | 1,681,904 |
| reference.company_snapshot | reference | raw | frozen | 2026-08-04T15:28:44+00:00 | –2026-08-04T15:28:44+00:00 |  |  |  |
| reference.daily_files | reference | raw | ok | 2026-12-23 | 1990-01-02–2026-12-23 |  |  | 119,483 |
| reference.earnings_dates:forward | reference | raw | ok | 2026-12-24T11:05:01+00:00 | –2026-12-24T11:05:01+00:00 |  |  |  |
| reference.estimates | reference | raw | frozen | 2026-08-04T15:28:44+00:00 | –2026-08-04T15:28:44+00:00 |  |  |  |
| reference.estimates:revisions | reference | raw | frozen | 2026-08-04T15:00:48+00:00 | –2026-08-04T15:00:48+00:00 |  |  |  |
| reference.etf_shares | reference | raw | ok | 2026-12-23 | 2018-01-02–2026-12-23 |  | 2257 | 25,435,850 |
| reference.etf_shares@issuers | reference | raw | ok | 2026-12-23 | 2006-06-13–2026-12-23 |  | 5166 |  |
| reference.gics | reference | raw | frozen | 2026-08-20T06:07:19+00:00 | –2026-08-20T06:07:19+00:00 |  |  |  |
| reference.gics:map | reference | raw | frozen | 2026-08-20T07:09:58+00:00 | –2026-08-20T07:09:58+00:00 |  |  |  |
| reference.gics:subindustry | reference | raw | frozen | 2026-08-20T06:07:21+00:00 | –2026-08-20T06:07:21+00:00 |  |  |  |
| reference.issuer_events | reference | raw | ok | 2026-12-24T21:28:55+00:00 | –2026-12-24T21:28:55+00:00 |  |  |  |
| reference.issuer_events@capitaliq | reference | raw | frozen | 2026-08-04T10:02:34+00:00 | –2026-08-04T10:02:34+00:00 |  |  |  |
| reference.issuer_events@capitaliq:earnings | reference | raw | frozen | 2026-08-04T09:48:20+00:00 | –2026-08-04T09:48:20+00:00 |  |  |  |
| reference.issuer_events@capitaliq:objects | reference | raw | frozen | 2026-08-04T09:52:00+00:00 | –2026-08-04T09:52:00+00:00 |  |  |  |
| reference.market_cap | reference | raw | frozen | 2026-08-04T11:04:22+00:00 | –2026-08-04T11:04:22+00:00 |  |  |  |
| reference.security_master:identifiers | reference | raw | frozen | 2026-08-04T09:46:37+00:00 | –2026-08-04T09:46:37+00:00 |  |  |  |
| reference.security_master@massive:tickers | reference | raw | ok | 2026-12-23 | 2017-01-03–2026-12-23 |  | 2508 | 1,011,317,383 |
| reference.security_master@sec-edgar:tickers | reference | raw | ok | 2026-12-24T13:29:55+00:00 | –2026-12-24T13:29:55+00:00 |  |  |  |
| events_live | reference | serving | ok | 2026-12-25T00:07:20+00:00 | –2026-12-25T00:07:20+00:00 |  |  |  |
| reference.trading_calendar | reference | serving | ok |  |  |  |  |  |
| reference.trading_calendar:vix_settlement | reference | serving | ok |  |  |  |  |  |
| library.reports | research | derived | ok | 2026-12-24T01:07:56+00:00 | –2026-12-24T01:07:56+00:00 |  |  |  |
| research.reports | research | raw | late | 2026-12-23T04:38:02+00:00 | 2026-08-26T05:42:00+00:00–2026-12-23T04:38:02+00:00 |  |  |  |
| research.reports@alphapai | research | raw | late | 2026-12-23T03:27:01+00:00 | 2026-08-25T09:45:50+00:00–2026-12-23T03:27:01+00:00 |  |  |  |
| research.reports@arxiv | research | raw | ok | 2026-12-24T06:10:19+00:00 | –2026-12-24T06:10:19+00:00 |  |  |  |
| research.reports@fundaai | research | raw | stopped | 2026-12-02T02:21:02+00:00 | 2026-08-26T13:22:49+00:00–2026-12-02T02:21:02+00:00 |  |  |  |
| research.reports@nber | research | raw | idle | 2026-12-08T07:24:18+00:00 | –2026-12-08T07:24:18+00:00 |  |  |  |
| research.reports@openalex | research | raw | ok | 2026-12-24T22:59:20+00:00 | –2026-12-24T22:59:20+00:00 |  |  |  |
| research.reports@ssrn | research | raw | ok | 2026-12-24T21:30:37+00:00 | –2026-12-24T21:30:37+00:00 |  |  |  |
| strategy_book | strategy | derived | ok | 2026-12-23 | –2026-12-23 |  |  |  |
| strategy_scores | strategy | derived | ok | 2026-12-24T20:32:05+00:00 | –2026-12-24T20:32:05+00:00 |  |  |  |
| research_artifacts | strategy | raw | ok | 2026-12-25T00:07:01+00:00 | –2026-12-25T00:07:01+00:00 |  |  |  |
| signal_quotes | strategy | raw | ok | 2026-12-25T00:08:00+00:00 | –2026-12-25T00:08:00+00:00 |  |  |  |
| strategy_signals | strategy | raw | ok | 2026-12-24T17:50:05+00:00 | –2026-12-24T17:50:05+00:00 |  |  |  |

同批入库（internal，manifest 见各目录 manifest.json）：equity.bars_1d-panel-20261223.csv 14,437 行（session 2026-12-23 单日截面，14,436 symbols / 13,275 sid，source tape 13,306 + equity_history 1,131，known_at 2026-12-23T21:00Z–12-24T07:40Z）；reference.universe-stocks-20261224.csv 5,572 行（session 2026-12-24，common 5,186 / adr 386，optionable 3,713，rank_adv 1–5,572）；datamap-metadata-20261225-0819.csv 50,000 行上限切片（发布时间 2026-12-17 05:15–12-25 08:13，采集时间 2026-10-21–12-25，公司字段非空 8,006/50,000，非 766,297 全量）。

## 12. 狩猎第二轮新发现（2026-12-24/25，详见 survey-hunt2-options/events/alt/ratings/calls.md）

样本全部入 warehouse/raw/{options,events,alt,ratings,calls}-hunt2/（各带 manifest.json），合计约 51.5MB。本轮新增/新核约 89 个源。

### 12.1 期权（survey-hunt2-options.md）
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| Dubach options-dataset（GitHub 镜像 anahatsingh-ui/options-dataset-hist） | 2008–2025 EOD 全链 bid/ask+size/vol/OI/IV/全 Greeks；镜像仅 SPY/QQQ/IWM 53.4M 行/1.6GB（原 104 标的主机已下线） | 镜像未明示，原集口径待核 | EOD 快照 | B+ | 样本已下（IWM 2008 parquet 233K 行）；全量 clone 待做，与 DoltHub 对账 IV/OI |
| marilux-data（HF + marilux.dev） | 新 vendor，全量 2022 起；SPY 2026-11 全月链样本字段最全（trades/size/OI/Greeks） | 样本公开，全量采购 | EOD | B | 样本已下 252,862 行；采购候选 |
| ORATS 历史 EOD 买断 | 全历史 EOD | $599 一次性买断，无免费层/试用 | EOD | B+ | 采购候选 |
| Massive Basic 期权 | EOD/2 年/全市场，无历史 Greeks | 免费层 | EOD | B | 候选 |
| MarketData.app 免费层 | 1 年历史，按合约计 credit，历史 Greeks 曾缺失 | 免费层 | EOD | B- | 候选 |
| eunhoon SIGNUM（HF） | max pain/GEX/gamma flip 日快照，仅 2 天 | CC BY 4.0 | 日快照 | B- | 样本已下；只能前向积累 |
| Diinfo/Syncster（HF） | 期权 1 分钟成交 bars 66.9GB，无报价/IV/Greeks/OI | 待核 | 分钟 | C+ | 样本已下，IV 因子无用 |
| Databento OPRA 补核 | $125 新户额度；schema 价差 $0.16–600/GB 为最大坑 | 订阅 | tick | B+ | 定价细节已核 |
| Tradier sandbox / Intrinio | 无 Greeks 无历史 / 仅试用 IV 史 2 年 | — | — | C+ | 历史用途出局 |
| papylove/alpaca-options-data（HF） | 实测非期权（股票 bars+泄漏标签） | — | — | C | 禁用，样本作反面证据 |
| paperswithbacktest Options-Daily 更新 | 已涨至 561M 行 + 全合约逐日 OI 表，仍 gated | 绑订阅 | EOD | B | 采购候选（旧源更新） |

### 12.2 事件（survey-hunt2-events.md）
| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|---|
| ORION company-stated biotech dates | PDUFA/AdCom 日历 | 前向快照 345 行×56 列，带 SEC 原句+filedDate+措辞变更史；2026H2 起无早史 | CC BY-NC 4.0（商用另购） | source_filing_date | B+ | 全量快照已下；建议每日快照自存积累 PIT |
| openFDA transparency/crl | CRL 事件 | 471 条全文，letter 年份 2002–2026 | openFDA 条款 | **大坑：2025 前 letter_date≠公开日，须 max(letter,批量发布日)** | A- | 最新 100 条已下 |
| Federal Register API | AdCom 自建 | 2020 起 540 文档（需过滤） | public domain | publication_date | A- | 样本已下，待建管线 |
| BioCatalystFeed（biocat.ai） | FDA 事件合成流 | 8-K PDUFA+FR AdCom+批准+CRL 合成 | BSL 1.1（≤0.3.6 Apache） | 带 provenance | B+ | 候选（管线现成化） |
| ClinicalTrials ResultsFirstPostDate 事件化 | 临床结果发布 | 2026-12 前 24 天 353 条 | 政府数据 | first-post 戳最硬，须存 submit/QC/post 三戳 | A- | 样本 10 条已下 |
| Pandects | M&A 协议级 | 匿名 API ≥6,000 份协议，SQL dump 3.71GB，2000 起 | ODbL 1.0（入库前复核） | announce_date；status 为当前态须版本差分 | A- | 样本 5 条已下；全量 dump 待立项 |
| tcontorno/edgar-ma-deals（HF） | M&A 事件宇宙 | 4,156 行 2010–2024，日期为首份并购表单 filing 日（晚于公告） | MIT | proxy 日期 | B+ | 全量已下，作校验集 |
| FJC IDB（CourtListener 镜像） | 破产全量 | 2008 起，约 280MB bz2；**无公司名，须按 (district,docket) join CL** | public domain | filing 日 | A- | listing 已验，待 join 方案 |
| CourtListener/RECAP | 破产 docket | 季度 bulk 快照；REST search 已改 token 制（实测 401）；众包覆盖偏大案 | Public Domain Mark | date_filed，进入时间不可知 | A- | listing 已验 |
| LoPucki BRD | 破产金标 | 1979–2022 冻结，研究协议禁再分发 | 研究用途 | filing 日 | B | 只对账不落库 |
| Alphanume Buyback Announcements | 回购事件 | 2024 起，六类事件型，filed_at 时钟，$349/mo 起打包 | 付费 | filed_at | B | 采购候选 |
| Spinoff 自建（Form 10-12B） | 分拆 | US 约几十/年，无现成集 | EDGAR 公共领域 | filing/ex-date | B- | 自建路线，网页日历人工校验 |

### 12.3 另类（survey-hunt2-alt.md）
| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|---|
| HF jobdatalabs/ats-job-postings | 招聘 | ATS 快照全集 87.5 万行（含 posted_at/snapshot_date） | "other"，商用边界待确认 | 快照 | B+ | 首片样本已下验读 |
| adsb.lol globe_history+API | 航班 | 无 key 可用 | 开源社区 | 实时/历史 | A- | NYC 点查样本已下 |
| USPTO ODP bulk | 专利 | 47 产品目录（PTBLXML 19GB 等） | public domain（须 ID.me key） | 申请/授权日 | A- | 目录已核，VM 超时须生产网络复测 |
| allenai/us-patents（HF） | 专利 | 全量集 | ODC-BY | 同上 | B+ | meta 已下 |
| EPO OPS | 专利 | 免费 4GB/周 | EPO 条款 | 同上 | B | 候选 |
| SAM.gov Contract Awards API | 政府合同 | FPDS 正统替代 | 政府 API（须 key） | award 日 | B+ | VM 超时待复测 |
| FPDS Atom | 政府合同 | 官方宣布退役但实测仍活 | public domain | LAST_MOD_DATE | B | 样本已下（2026-12-20/21 条目） |
| USAspending API 实测 | 政府合同 | POST 200；**Action Date 返回 null 的 PIT 坑** | public domain | 须自建时钟 | A-（旧源新进展） | Lockheed 样本已下 |
| MarineCadastre AIS | 航运 | 2024 全年 116.7GB 日文件；实测部分日文件 404 | NOAA 公开 | 到港/轨迹日 | B+ | 2023 日文件头已验 |
| Global Fishing Watch v3 | 航运 | API 须 token（实测 401） | CC BY-NC 卡商用 | — | B- | 证据已存 |
| Drewry WCI / FBX 公开层、UN Comtrade preview | 运价/贸易 | Comtrade 无 key preview 200 | 公开层 | 发布日 | B | 样本已下 |
| Kaggle LinkedIn jobs 集 / ADS-B Exchange / Lens.org | 招聘/航班/专利 | licence 污染 / 无免费层 / 仅 14 天 trial | — | — | C/C/C+ | 淘汰或降级 |

### 12.4 评级/目标价（survey-hunt2-ratings.md）
核心结论：真 PIT 事件级全量历史免费不存在。免费最优 = 前向自建（Nasdaq 共识 + stockanalysis 动作表 + Yahoo upgrades_downgrades 三源快照差分）。
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| AnaChart | 870K+ 事件 2008 起含退市，never-restated；$29/票验真、$1K/mo 起 | 付费 | 事件级 | A-（采购） | GitHub 公开样本 25,000 行已下（46 只 N100） |
| Massive-Benzinga ratings | 回溯 2011-12-08 | 订阅 | 事件级 | B+（采购） | 与 AnaChart 二选一 |
| Nasdaq.com 公开 API | 共识 13 个月月频点 + 目标价 | 公开接口，自用 | 月频快照 | A- | AAPL/MSFT 样本已下；前向自建主源 |
| stockanalysis.com forecast 页 | 近期评级动作表 | 网页，curl 403 须浏览器指纹 | 近期 | B+ | AAPL/MSFT/NVDA 页已下；前向自建 |
| Yahoo upgrades_downgrades（yfinance） | 事件级历史 | Yahoo 条款，自用 | 事件日 | B+ | 本机 Yahoo 超时未回（网络问题非源失效），前向自建第三源 |
| Finnhub 免费层 | 仅共识趋势；up/down 明细付费 $75/mo 起且 personal use | 免费层受限 | 月频 | B- | demo 实测记录 |
| FMP 免费层 | 约 87 只样本 symbol、每呼叫 10 条 | 免费层 | — | B- | demo 实测 401 记录 |
| ZipLime ratings 集核查 | HF 全量 17 集**无 ratings 集**（排除） | — | — | — | 已排除 |
| DoltHub earnings 核查 | master 分支 10 表只有 eps/sales_estimate，**无 ratings 表**（纠正旧记「连不上」：须用 master 分支） | public domain 主张 | 快照 | B | tables/样本已下 |

### 12.5 电话会音频/高管言论（survey-hunt2-calls.md）
| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|---|
| PromiseGraph promises（2026-12-18 发布） | guidance 原话 | 667,630 条抽取回连 24,800 通 calls/567 家/2011–2025；44,057 条 quote_not_exact 须过滤 | 不重分发原文 | call 日 | B+ | manifest/schema 已下 |
| zcyeee/sp500-earnings-call-turns（HF） | turns 文本 | S&P500 calls 说话人轮次 | 待核 | call 日 | B+ | 样本已下 |
| SaulFleischman/sec-8k-executive-changes | 高管变更事件 | 8-K 5.02 周更，12 个月 10,726 行带 filing 原句 | CC BY 4.0 | filing 日 | A | last-7-days 284 行已下 |
| ChiefIndex Open CEO Panel | CEO 任期 | 37,784 条任期×45,722 家含退市 2003–2026，带 filing provenance + Say-vs-Do audits | CC BY 4.0 | filing 日 | A- | 4 个 CSV 已下 |
| Rev Earnings-21/22 | 音频 | 169 通/158h，唯一 licence 干净音频集，无 ticker/日期须自配 | CC BY-SA | call 日自配 | A- | metadata 全量已下 |
| florencejiang/earnings25（HF） | 音频段 | 2025 年 290 行业均衡段，release_date 到分钟 | CC BY 4.0 | 分钟级 | B+ | README/结构已下 |
| MAEC/MAEC-Audio、SPGISpeech | 音频 | 只有特征无原始音频 / 5,000h 但 Kensho 非商用 gated | 非商用 | — | B/B- | 商用锁死，仅研究 |
| FinCall-Surprise | 音频+稿 | 2,688 通；音频爬 EarningsCast、稿爬 SA，Apache 不穿透；剔除 \|SUE\|<0.5 选择偏差 | 标签不穿透 | — | C | 避开 |
| ROIC.ai Pro | transcripts API | $74/mo 低价新玩家 | 付费 | call 日 | B+ | 采购候选 |
| Quartr 条款雷 | transcripts | **2026 条款明文禁止 AI/ML 训练**；Koyfin 免费层仅 45 天 | 终端非数据源 | — | B（雷） | 采购谈判须同问 EarningsCall.biz/earningscallsapi |
| Motley Fool / Seeking Alpha 抓取 | 文本 | 条款禁 automated scraping | — | — | C（建库） | SA Premium $299/yr 仅阅读 |
| Berkshire 股东信 GitHub archive | 股东信 | 252 篇 1951–2026 | 公开存档 | 发布日 | B+ | 结构证据已下；全市场股东信无现成集 |

修订记录：
- 2026-12-24 第二轮狩猎：新增 §12（约 89 源），样本约 51.5MB 入 warehouse/raw/*-hunt2/；纠正 DoltHub（须 master 分支、无 ratings 表）、paperswithbacktest Options-Daily 行数更新。
