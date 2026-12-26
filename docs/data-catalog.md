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
- 2026-12-24 20:33 CST revision 复查（survey-ziplime-revisions-20261224b.md）：四集 pin 与 HF head 再次全一致、无新 revision、无需升级/重下；ZipLime 家族普查 17 集（0 个未知新集），其余 13 集已建立 head sha/lastModified/文件数/licence 基线（apache-2.0×16、congress-trading cc0-1.0×1）；us-government-contracts API usedStorage 约 130GB、日后下载须按 GB 级 manifest-only 纪律处理。本轮下载 0 字节（仅 API 元数据）。
- 2026-12-24 20:33 CST insider 入库验收（warehouse/reports/insider-verification-20261224.json）：回填后实测 transactions 10,011,767 行 / pit 10,011,767 行 / features 6,732,629 行（均高于 README 宣称约 1.4–1.7%，系 revision 行计入，非缺失）；knowledge_date 空率 0、accepted_at 空 41 行、knowledge_date 范围 2006-01-03–2026-12-24、issuer 18,155；「insider 缺 transactions 主表」旧结论正式推翻。curated insider 管线未建（ziplime.py 仅四表），为下一 ETL 增量。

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

## 13. bt 缺口补源轮（2026-12-24，详见 survey-gap-pre2018.md / survey-gap-orderbook2.md / survey-gap-nbbo.md / survey-gap-borrow2.md / survey-gap-estimates.md）

样本入 warehouse/raw/gap-{pre2018,orderbook,nbbo,borrow,estimates}/（各带 manifest.json），合计约 42MB。

### 13.1 2018 前截面（survey-gap-pre2018.md）
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| Sharadar SEP+SF1（再确认首选） | PV 1998 起含退市 + 基本面 1998 起 SF1 datekey 真 PIT（ARQ as-reported） | Nasdaq Data Link 商用询价（$39/mo 级仅 Personal） | 是 | A | 采购候选（扩围时一并询价） |
| Norgate Platinum | 1990 起退市+指数成分 PIT | $630/yr，Windows-only、无 API、无 delisting return | 是 | A- | 采购候选（最便宜对照） |
| EODHD | 最深 1972 起 | 商用 $399/mo 起；改名 ticker 有坑（FB.US 空） | 部分 | A- | 采购候选（旧记更新） |
| Tiingo（降级注记） | roster 109,871 行实测：主要交易所退市 8,857 只中 2000s 仅 49 只、LEH 不在 roster | $50/mo | 部分 | B（2000–2009 段不可作截面主源） | 原型候选（限 2010 后） |
| SEC FSDS / CompanyFacts | FSDS 2009Q1 空表、2009Q4 才有数；XBRL 2009 前结构性空白（LEH/Enron CompanyFacts 零 facts） | public domain | filed/accepted_at | A（2009+ 互验）/ 2000–2008 出局 | 样本已下（gap-pre2018） |
| EDGAR 全文自解析 | 2005Q1 master.idx 317,763 条、filing 史回溯 1996 带 acceptanceDateTime | public domain | 是 | B（只适合 top 流动性子集金标） | 索引样本已下 |
| SEC Frames API | 每公司只给 last-filed 值、无 filed/form 字段 | public domain | 否（不可改造） | C | 不用 |
| Hardy0102/quant-research-dataset（HF） | Compustat 2000–2026 1.05M 行 + CRSP 含退市 | gated 明示仅非商用学术、须自证 WRDS 权利 | — | C（licence 穿透失败，不下载） | 不用 |
| French 日频因子 | 1926–2026，26,360 行实测 | 学术免费 | — | A（仅基准，无个股） | 已下（gap-pre2018/french） |
| SimFin bulk | 2000 起宣称，退市覆盖未声明 | 租约式 licence（终止即删） | 部分 | B | 候选 |
| CRSP/WRDS 直达 | 机构绑身份，无商用散户通道；delisting return 无替代源 | 学术 | 是 | C（对 SigmaFi 不可达） | 不用 |

### 13.2 L2/orderbook 增量（survey-gap-orderbook2.md）
结论：现在不开第二条付费通道，Databento 按 GB + 核心池抽样不变。
| 名称 | 覆盖 | 价格 | 分级 | 状态 |
|---|---|---|---|---|
| LOBSTER（Nasdaq 单所，2007-06-27–T-2，最高 200 档） | 学术版 £7,499/yr+£499 setup（SigmaFi 无 waiver 资格）；商业版 one-time 逐案询价 | 询价 | A-（询价候选） | 样本 3 只×2012-06-21 已下 23MB（gap-orderbook，800K–1.34M 行/只）；待发 234 只×2018–2026×10 档询价 |
| NYSE 历史线（2026-10 官方价目） | Integrated L3 $5,000/mo（2015-12 起）、OpenBook L2 $5,000/mo（2002-01 起）、Arca Integrated $3,000/mo、American Integrated $1,500；含 12 月回溯、额外 $500–1,000/内容月 | 官方价 | B+ | 第二所 L3 首选 Arca Integrated |
| Cboe DataShop PITCH | BZX/BYX/EDGA/EDGX $1,000/所/月，EDGX 自 2019-09，T+1 SFTP 仅内部使用 | 官方价 | B+ | ad-hoc 买事件月的便宜增量 |
| Nasdaq 历史 ITCH | SFTP 账号制，distributor fee $1,250–5,000/mo；NCDS 是实时流非历史归档 | 询价 | B | 登记 |
| BMLL | 140+ 所 harmonised L3、美国 5+ 年、Vendor of Record | 全询价，第三方暗示 $100K+/年 | B | 线索，待预算升级 |
| LSEG Tick History / ICE Consolidated History / OneTick Cloud | L1/L2 回 1996 / 最多 15 年 L1–L3 / 逐所 PCAP L3 | 全询价 | B | 登记；MayStreet 已并入 LSEG 无独立产品线 |
| algoseek Full Depth | 已停售，仅 2013–2019 存档 | — | C | 出局 |

### 13.3 2026 前 NBBO/spread（survey-gap-nbbo.md）
| 名称 | 实测深度 | 价格 | 分级 | 状态 |
|---|---|---|---|---|
| Massive quotes flat files | 地板 2003-09-10（官方 KB+目录实测，与 TAQ NBBO 同日），85.4MB/日起 | Business $2,499/mo（历史窗口权益须 sales 书面确认） | A- | 2018–2023 主段候选 |
| AlgoSeek | SIP TAQ 2007 起 + 自带 eq-taq-daily 日级 spread 面板 65 字段 | $1,500/mo×12，全历史即到、无 exchange fees | A- | 与 Massive 二选一（免 tick 重建） |
| NYSE Daily TAQ | NBBO 文件起 2003-09-10（330M 条/11GB/日）；买断 2018–2025 段 $87,600、NBBO 全段 $173,600 | $3,800/mo（12 月最低）+回溯 $500/内容月 | B+ | 官方规格/价目 PDF 已下（gap-nbbo） |
| Databento EQUS.MINI bbo-1m | 历史起 2023-03-28；第三方实测全市场 1 年 TOB ≈$8,174（mbp-1 口径） | 按 GB | A- | 2023-03+ 段主用；EQUS.ALL range 待团队账号实测 |
| Alpaca quotes | 官方文档 Since 2016、SIP 全市场、limit 10K 条/页无 flat file → 全量回填不可行 | Plus $99/mo（商用 Broker API $500–2,000/mo 另议） | B | 只作抽样对账 |
| IEX HIST | TOPS 起 2016-12-12、DEEP 起 2017-05-15；全索引 ~17.5TB；本机 IP 仍 403 | 免费 | B（单所 ~2.75–4.3% 份额，BBO 系统性偏宽） | 403 证据已存，待住宅 IP |
| WRDS Intraday Indicators | symbol×day ~198 指标（PQSPR/PESPR/depth），秒版 1993–2014、毫秒版 2003-09 起 | 机构 WRDS+TAQ，个人买不到 | B（学术通道） | 登记（纠正：日级聚合是 IID 不是 Daily TAQ 本体） |

### 13.4 Borrow 历史（survey-gap-borrow2.md）
结论：历史 borrow 买得到；$500 的 IBorrowDesk 是 2015+ 段的事实存档。
| 名称 | 覆盖 | 价格 | PIT | 分级 | 状态 |
|---|---|---|---|---|---|
| IBorrowDesk Archive | IBKR 口径全市场日频 fee/rebate/available，daily 最早 2015-07-13 实测（coverage 端点回执已下）；2021-02 前仅 09:30 快照无 rebate | $500 一次性买 1 年全量下载权；API $29/mo 按量 | 快照 | A- | 采购候选第一顺位；留存/建库 licence 采购前书面确认 |
| ORTEX | 52,700+ 只，2018 起多贷方池 | 平台 $49/$149/mo；API credit 制（1,700 只全史 ≈185K credits），全市场 bulk Enterprise 询价 | 宣称 | B+ | 采购候选（旧 §4 更新） |
| S&P Global Securities Finance（原 Markit） | 日频回 2006、>95% CRSP | 纯询价（第三方估 $25K+/年量级） | **Buyside Instrument feed 才 PIT；Analytics feed 明示重述历史** | B+ | 询价须指定 PIT feed |
| S3 Partners | 70,400 只、日内小时级、三口径费率 | 纯询价 | 两说并存（revised 非 PIT vs FAQ 称默认 PIT） | B | 合同写死+样本验证才可用（旧警告成立） |
| FIS Astec（Nasdaq Data Link） | new/outstanding/returned 三类费率分布，起始年两说 | 询价 | 待确认 | B | 登记 |
| IBKR 官方/社区存档 | 官方 usa.txt 无历史；GitHub 无成规模存档（hoppefamily 仅采集器代码）、Archive.org 无系统存档、社区链接全死 | — | — | C | 出局（IBorrowDesk 即事实存档人） |
| 期权隐含 fee（put-call parity） | 自有 ThetaData/bt 面板 2018+ 可算，覆盖 optionable 3,713/5,572 只 | 自有 | 是 | A-（代理） | 与真源互补（恰漏高 fee 小票） |
| FINRA SI→SIRIO 分档 | 2015 前主代理（Drechsler 1980+ 先例），给排序不给水平 | 已有 | 是 | B+（代理） | 用 2015+ 重叠期标定 |
| SEC FTD | 2004-02 起，仅结算失败存量非价格 | public domain | 是 | B-（仅二值事件层） | 样本本轮因执行通道被拦未入库，待合规通道补下 |

### 13.5 Estimates 活源（survey-gap-estimates.md）
| 名称 | 覆盖 | 价格 | PIT | 分级 | 状态 |
|---|---|---|---|---|---|
| Estimize/ExtractAlpha | 2,800+ 只、2011-01 起、日频，单条带时间戳、共识永不重述 | $99/mo 无 API、$249/mo 带 API（Pro 回 2011 价与商用条款订阅前书面确认） | 真 PIT | A- | **活源主选**，采购候选 |
| LSEG I/B/E/S PIT 版 | Summary 1976/Detail 1983 起；PIT 版 80K+ 公司 1980 起、never overwritten | 机构合同（Workspace 30 天试用须销售审核）；WRDS 限学术，商业主体不可借用 | 真 PIT（只买 PIT 版，普通版有重述/重编码坑） | A-（机构层） | 后置询价 |
| FactSet Estimates | 1999 起、Detail 59K 公司，API 有 inputDateTime | 约 $12–40K/席/年量级，无自助 trial | 有抓手 | B+ | 后置询价 |
| Zacks History Files / ZSEE | History：年 EPS 1979、季 1982、Sales 2000 起，但官网无 never-restated 声明；现行 ZSEE（5,000+ 只）只是当前共识无 as-of 列；旧 ZES/ZFS 已被取代勿按其写管线 | 直购/WRDS / Data Link 订阅 | 待问死 vintage/拆股/退市三问 | B | 采购候选（答复前 B 级） |
| Nasdaq 公开 API earnings-forecast | AAPL 实测季 5+年 4 行 EPS 共识+近 4 周修订家数 | 免费 | 前向快照 | A- | 并入 Yahoo 周频管线（仅 EPS） |
| stockanalysis.com /forecast | S&P Global 供数，FY 营收+EPS high/avg/low | 免费网页 | 前向快照 | A- | 免费第二源（与 CapIQ 同源同口径，拼接连续性最好）；样本已下 |
| FMP / EODHD estimates | 按 fiscal period 键的当前共识、无 as-of 戳、原地更新 | $50/mo 级 / $399/mo 起 | **伪 PIT，只能自存快照** | B | EODHD demo AAPL 全量样本已下（gap-estimates） |
| DoltHub eps_estimate | 在线 SQL 本轮超时（LIMIT 100 仅回 8 行），须 dolt clone 整库；与 Nasdaq 年表逐值相同，独立性存疑 | 免费 | 快照 | B | 回填 2017-10 起候选，对账打折 |
| AlphaSense / Tiingo / SimFin | 不卖 bulk estimates / 无此产品 / 根本没有 estimates | — | — | C | 出局 |
| Visible Alpha | 已并入 S&P Capital IQ Pro add-on（7,300+ 公司 segment 级，无公开价/试用） | 询价 | — | B- | 后置 |

修订记录：
- 2026-12-24 第二轮狩猎：新增 §12（约 89 源），样本约 51.5MB 入 warehouse/raw/*-hunt2/；纠正 DoltHub（须 master 分支、无 ratings 表）、paperswithbacktest Options-Daily 行数更新。
- 2026-12-24 bt 缺口补源轮：新增 §13（五缺口，详见 survey-gap-pre2018/orderbook2/nbbo/borrow2/estimates.md），样本约 42MB 入 warehouse/raw/gap-*/。重要实测纠正：Tiingo 2000s 退市仅 49 只（降级注记）、Zacks ZES/ZFS 已被 ZSEE 取代、S3 PIT 两说并存、PWB ShortBorrowCost 为 2026-11 才开始的聚合统计对历史无用、WRDS 日级 spread 聚合是 IID 非 Daily TAQ 本体。

## 14. 五缺口免费路线轮（2026-12-24，FongFong 指令"现在不花钱"，详见 survey-free-{pre2018,orderbook,nbbo,borrow,estimates}.md）
付费候选（Sharadar/Norgate、Databento 按量/LOBSTER 询价、Massive/AlgoSeek、IBorrowDesk $500、Estimize $249/mo）全部搁置未购。入库 warehouse/raw/gap-*-free/（各带 manifest.json）。
- pre2018：French 全量 145 zip（737MB，学术免费、商用未授权，内部研究用）；**OpenSourceAP Predictors.parquet 全量 1.93GB / 5,544,521 行 / 209 predictors / yyyymm 起 192512，CC BY 4.0 商用允许**——2018 前唯一 licence 干净个股信号全量（月频、as-published PIT）；EDGAR 子集金标管线（10-K inventory 180 份、字段 4,248 行，2009 前 CompanyFacts 404 实锤）；退市登记 473 行（licence 未明，线索用）。日频含退市 PV 免费仍无干净解。
- orderbook：LOBSTER 免费样本扩至 6 symbols×18 文件、message 实测 6,017,445 行（单日 2012-06-21，学术/评估限定）；Databento 官方 capture 样本 3 份 pcap（IEXG TOPS 98.7MB / MEMX depth 219.7MB / BATS PITCH 31.0MB，2023-08-22）；NYSE IBF 样本 2 份；Nasdaq ITCH 样本仅 partial 40.9MB 已标注；IEX HIST 本机 403 复证、archive.org 无存档（numFound=0），须换 IP 机器。
- nbbo：**日级 spread 代理面板建成**——Corwin-Schultz + Abdi-Ranaldo，432,684 行 / 230 名（234 池缺 ANT/SKHY/CBRS/HONA）/ 2018–2025，CS 中位 8.7–17.8bp、AR 中位 68.7–99.6bp、CS 零值 47%、CS–AR 相关 0.28，估计量非真值待校准；Alpaca 无 key 实测 401（本机无凭据，注册后一条命令验证方案已备）；IEX Cloud 已于 2024-08-31 关停（死路）；Stooq 无 quotes 且脚本被 PoW 封堵、个人 licence（关闭）；AlgoSeek ML4T slice 两日真 NBBO tick 已定位待浏览器下载。
- borrow：GitHub short-borrow-monitor 存档 2,166,567 行 / 21,975 symbols，但仅 2026-10-23–12-21 前向段（非深历史，licence 未明、对账用）；期权隐含 fee 管线 implied_borrow.py 实跑 SPY 2026-11 得 515 个 date×expiry 估计（中位≈0 符合易借）；FINRA SI 代理现成（22,555 行，daysToCover 中位 2.14）。真实历史 fee 免费不存在，回测用分档代理+保守上限。
- estimates：前向三源快照管线已启动实跑——Yahoo 502/502（4,016 行）+ stockanalysis 500/502（3,918 行），对齐 7,934 行入 snapshot-2026-12-25/；Nasdaq 本机出口被阻断 0/502（解析器经样本验证、脚本带断路器，换出口补跑）；差分机制三组双 vintage join 100% 命中验证；DoltHub post-no-preference/earnings **licence 核清 CC BY-SA 4.0**，eps/sales estimates 各 7,298,128 行（2017-10-26–2026-12-20）经 SQL API 核实，但整库 clone 三度败于本 VM 出口，待快出口机器一条命令 clone；CapIQ 冻结集 register through 与旧记不一致（2026-08-04 vs 07-23）待下轮实测核。
修订记录：
- 2026-12-24 五缺口免费路线轮：新增 §14，样本约 3.4GB 入 warehouse/raw/gap-*-free/；纠正：IEX Cloud 已关停、DoltHub earnings licence 为 CC BY-SA 4.0、short-borrow-monitor 仅前向 2 个月非深历史。

## 15. 狩猎第三轮新发现（2026-12-25，详见 survey-hunt3.md）

样本入 warehouse/raw/hunt3/（manifest.json 带 sha256，合计约 0.66MB）。

### 15.1 公司行动 / 股息 ex-date
结论：免费+licence干净+全市场+分红 ex-date 全历史不存在（ZipLime README 明文互证："there is no free source for them"）。
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| DoltHub post-no-preference/stocks（与 §5/§13.5 earnings 库不同库） | ~16,000 symbols 2011–今含退市；dividend/split 表带 ex_date+amount/ratio，无 declaration/record/pay | CC BY-SA 4.0（上游 feed 未披露） | Dolt 逐日 commit vintage 重构=弱 PIT | B+ | SQL 样本本机出口 0 字节未入库，待快出口机 clone/SQL 补 |
| QuantFeatures/us-stocks-quarterly（HF） | Russell 3000 逐季 2009Q–2026Q3；splits 1,501 条带 ex_date（8-K 文本抽取+accession 出处）；dividends 无日期 | 全量 Evaluation License 生产禁；样本 Sample License gated | splits announced=首份 8-K 日，强 | B / A-（样本金标） | gated 未下载 |
| OHLC.io Corporate Actions API | 字段最全（ex/record/pay/declaration+announced_at+known_from/to）；退市股 2026-09 前不可解析；免费层近 5 年/100 symbols/日 | 未核清 | 真 PIT 设计 | B | 前向积累/抽查候选 |
| slimissa/corporate-actions（GitHub） | 仅 6–29 标的，数据源 Yahoo 不穿透，99.5% announcement:=ex_date | 代码 Apache-2.0，数据无 licence | 假 | C+ | 不用（仅借 schema） |
| Nasdaq Daily List / NYSE corp actions | 字段完美但付费 SFTP（拟 $3,500/mo）/ 订阅制，无免费历史文件 | 付费 | — | C（非免费） | 不用 |

### 15.2 指数成分历史
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| kovagent/indexkit（GitHub） | S&P 400/600、NDX、Dow、Russell 2000 自 2019-12，S&P 500 自 1996-01；月度 parquet 快照带 source 列；nightly 更新 | MIT/Apache-2.0 + 上游 licence | 持仓 as-of（ETF/N-PORT 代理，非官方变更事件） | A- | 样本已下（manifest + sp600/rut 2024-03 parquet） |
| jmccarrell/n100tickers（GitHub） | Nasdaq-100 2003-01–2026-12 变更事件流，当时 ticker，含退市 | MIT | effective_date | A- | 样本已下（2024 年 YAML + LICENSE） |
| yfiua/index-constituents（GitHub） | SP500/NDX/Dow 月末快照自 2023-07 | Apache-2.0 | 月快照 as-of | B | 待下载 |
| hanshof/sp500_constituents（GitHub） | SP500 1996 起，与 fja05680 同格式，早期有遗漏 | MIT | 变更日 | B | 对账第三源 |
| shardul0701/Russell-Survivorship-bias-data | Russell 2000/3000 2004–2026 | — | 名义 PIT | C（黑名单：作者自曝名单复制冒充，do not use） | 不用 |
| Siblis Research Historical Index Constituents | 全球指数含 Russell 3000，公告日与生效日分开存 | 付费 $378 一次性/$576 年 | 双日期 | B+ | 采购候选（Norgate 低价替代） |
| algoSeek US Index Components | Russell 1000/2000 自 2009-07，日名单+changes | 付费 | 日名单 | B | 采购候选 |

### 15.3 EDGAR 8-K 结构化镜像
| 名称 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|
| CyberMax-tools/eventwren-sec-8k-events（HF） | 8-K/8-K/A 滚动最近 20 营业日，item 级，周频刷新 | CC0-1.0 | accepted_at ET 秒级 | B+ | 样本已下（events/filings parquet，accepted_at 列已验） |
| iangow/sec_submissions（GitHub Releases） | submissions bulk 全量全 form parquet，acceptance provenance 三列 | 未明示（入库前核） | acceptanceDateTime tz-aware | A- | 待核 licence/大小后下样本；ZipLime 交叉对账源 |
| relia-ai/us-8k-filings（HF） | 8-K 全文 499 公司 2024–2026，18,727 篇 JSONL | 未标注 | accepted UTC 秒级 | B | 待评估 |
| reapxdev/sec-edgar-scraper（HF） | 22 种 form | 未标注 | acceptanceDateTime 原始 Z 未校正 | B- | 待评估 |
| 0xlean/sec-8k-event-alpha（HF） | 仅 104 ticker 2019–2026 metadata | other（代码 MIT） | acceptance_datetime_et 秒级 | B- | 金标参照 |

修订记录：
- 2026-12-25 第三轮狩猎：新增 §15（三类约 17 源），样本约 0.66MB 入 warehouse/raw/hunt3/。重要证伪：分红 ex-date 免费全集不存在（ZipLime README 互证）；Russell 1000/3000 免费可信集不存在；shardul Russell 集为作者自曝造假列入黑名单；tsfile 两集（corp-actions/8k）均为 ZipLime 换格式衍生不重复登记。

## 16. hunt3 复核轮（2026-12-25 02:33 CST，详见 survey-hunt3-verify-20261225.md）
状态更新（不改 §15 原行，分级/入库状态以本节为准）：
| 名称 | 复核结果 | 分级 | 入库状态（更新） |
|---|---|---|---|
| kovagent/indexkit | nightly 在更（HEAD 2026-12-24T18:20Z）；manifest 578 文件（SP500 372/NDX 57/DJI 56/RUT 31/SP400 31/SP600 31）；**新发现：N-PORT 段 ticker 全 null、仅 CUSIP/LEI，weight 合计 0.94–0.96（ETF 代理非全成分）** | A- | 样本已验（sp600 592 行/rut 1,855 行，as_of 2024-03-31）；**全量下载已批准待执行：按 manifest 逐文件+sha256，不整仓 clone；前置条件 = CUSIP→ticker 映射层** |
| jmccarrell/n100tickers | MIT 已验（repo+本地副本）；NDX 2003-01→2026-12-21+ 事件流、当时 ticker（PCLN 非 BKNG）；v2027.0.1 于 2026-12-24 发布（63 releases） | A- | 样本已验（2024 年 101 只+7 变更日）；**全量下载已批准待执行：体量小，pin v2027.0.1，后续跟 release** |
| CyberMax Eventwren 8-K | CC0-1.0 已验；样本窗口 2026-11-20→12-18 与「滚动 20 营业日」声明精确吻合（events 9,462 行/filings 4,277 行，accepted_at ET 秒级） | B+ | **前向积累定版：周频抓取存档，无回填价值；与 ZipLime sec-8k-events 交叉对账** |
| iangow/sec_submissions | 代码 MIT 已核（© Ian D. Gow）；**数据发行 licence 未单独声明；仓库仅 7 commits、0 GitHub releases（与 README 的 release 分发说法不符）** | A- → B+（暂降） | **暂缓全量：先钉版小样与 ZipLime acceptanceDateTime 逐行对账后再定级；小样仅内部使用不外发** |

修订记录：
- 2026-12-25 02:33 CST 复查轮：ZipLime 四集 pin 与 HF head 4/4 一致无新 revision（survey-ziplime-revisions-20261225b.md）；FINRA settlement 2026-12-15 期经正确路径（otcmarket/biweekly）复探仍 403 未上线，对照组 20261130 为 200 OK，下轮继续复探。

## 17. 2026-12-25 04:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225c.md / survey-finra-20261225c.md / survey-hunt3-full-20261225.md）
- ZipLime institutional-portfolio-13f **新 revision**：pin ffac5124552d3b8bfe4ea2e88199f609dfd60483（2026-12-24T09:18Z）→ head 990c70ab93258a60036bfadd5eff5b66af45f61f（2026-12-25T09:23Z）。其余三集（fundamentals/security-master/insider）head=pin 无变化。**未升级 pin、未重下载——下轮先做新旧 revision 对账（文件级 diff + 行数）再决定。**
- FINRA short interest settlement 2026-12-15：正确路径 otcmarket/biweekly 复探仍 403 未上线（对照 20261130 为 200 OK），未下载，下轮继续复探。
- indexkit 全量已入库：578/578 parquet、5,838,921 行、sha256 与上游 manifest 全对齐，warehouse/raw/hunt3-full/（manifest.json 671 文件）；N-PORT 段 97,525 行 ticker=null，CUSIP→ticker 映射层为 PIT 入库前置未决项。n100tickers 全量 pin v2027.0.1 已入库（85 文件）。
- pv_daily curated verification 门 FAIL（报告 warehouse/reports/pv_daily-verification-20261225.json）：存储表仅 8 列，缺 close_adj/adj_factor/gap_flag/entity_resolved 与全部双时钟/lineage 列，PIT 门不可验；PK(symbol,date) 0 重复；9,370 行 open/low=0 占位已记 quarantine note（数据未动）。修复 = 经 clean_pv 重建，待排期（代码归 Opus/Astra 分工）。

## 18. 2026-12-25 08:02 CST 轮次更新（详见 survey-ziplime-revisions-20261225d.md / survey-13f-recon-20261225d.md / survey-finra-20261225d.md）
- ZipLime 四集复查：三集 head=pin；13F head 仍为 990c70ab（自 20261225c 后无新 movement）。
- **13F revision 行级对账完成，结论 SAFE to upgrade**：tree 级 395→395 文件、净 −260 字节，变更仅 14 个 managers 分区 parquet + manifest.json（manifest 仅 generated_at 变化）；行级 diff（327,323 行、schema/行数全等）：7,366 行仅 rank/prev_rank 变化（rank 重算），3 对行重归属（2 个零股占位 + 1 个真实 HLS 仓位行）；shares/value/weight/knowledge_date 零变化；holdings/filings 380 文件 byte-identical，curated holdings_13f/filings_13f 不受影响。对账下载 14 文件 10,952,866 B 入 warehouse/raw/ziplime/recon-13f-990c70ab/（带 sha256 manifest）。**pin 未升级**——升级动作（改 ziplime_pins.yaml + download_ziplime.py + 换本地副本）留待 Dropbox 打包完成且 FongFong/Astra 确认后单独执行；升级后只需重跑 managers 派生校验并抽查 3 行重归属。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200/206，last-modified 未变），未下载，下轮继续复探（圣诞假期可能推迟发布）。

## 19. 2026-12-25 12:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225e.md / survey-finra-20261225e.md / survey-eventwren-snapshot-20261225.md）
- ZipLime 四集复查（HF API 全 200）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200/206 未变），未下载，下轮继续复探。
- Eventwren 首期周频前向存档完成：warehouse/raw/eventwren/snapshot-20261225/（HF revision ec401309，events 9,462 行/filings 4,277 行/changes 4,277 行/notable 298 行，manifest 带 sha256）；窗口 filed 2026-11-20→12-18 与 hunt3 样本 byte-identical——上游自 2026-12-20 未刷新，本期仅建立日期存档基线、无新行；下期抓取前先查 revision。CC0-1.0 复核确认。

## 20. 2026-12-25 14:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225f.md / survey-finra-20261225f.md / survey-eventwren-check-20261225f.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200/206 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。

## 21. 2026-12-25 16:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225g.md / survey-finra-20261225g.md / survey-eventwren-check-20261225g.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200/206 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。上轮 dropbox_sync（pid 8111）日志为空、进程已随服务中断，本轮重启续传。

## 22. 2026-12-25 18:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225h.md / survey-finra-20261225h.md / survey-eventwren-check-20261225h.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。

## 23. 2026-12-25 20:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225i.md / survey-finra-20261225i.md / survey-eventwren-check-20261225i.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。

## 24. 2026-12-25 22:33 CST 轮次更新（详见 survey-ziplime-revisions-20261225j.md / survey-finra-20261225j.md / survey-eventwren-check-20261225j.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。

## 25. 2026-12-26 00:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226k.md / survey-finra-20261226k.md / survey-eventwren-check-20261226k.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 复验见 LOOP-STATE 本轮日志。

## 26. 2026-12-26 02:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226l.md / survey-finra-20261226l.md / survey-eventwren-check-20261226l.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 990c70ab（lastModified 2026-12-25T09:23Z）未再移动，未升级（待 Dropbox 打包收尾 + FongFong/Astra 确认）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。上轮 dropbox_sync 已完成（uploaded=2 skipped=4891 failed=0），当前无同步进程。
- bt 验证后续（bt-verification-20261226.md 已落盘）：bt_daily_sync 4 处签名差异待改（features.read 按特征名、load_universe 显式 all_common、reference.security_master→securities 候选、short_interest reader 已确认 fundamentals.short_interest；labels.forward 产品不存在须自建）——代码归 Opus 分工，待联调排期。

## 27. 2026-12-26 04:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226m.md / survey-finra-20261226m.md / survey-eventwren-check-20261226m.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；**13F head 再次移动：990c70ab（2026-12-25T09:23Z，已对账 SAFE）→ b384881e1f8d6fe9870f11468f9293fd71d0cb1c（2026-12-26T09:23:58Z）**——上游连续第二天在 ~09:23Z 再生。未升级 pin；990c70ab→b384881e 行级对账本轮已派工（survey-13f-recon-20261226m.md 待产出），结论回填后另记。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。上轮 dropbox_sync（pid 与 0233 日志）随服务中断、日志为空，本轮重启续传。
- §27 补记（同轮）：13F 对账完成（survey-13f-recon-20261226m.md）：990c70ab→b384881e 变更仅 13 个 managers parquet（2013–2025，2026 未动）+ manifest + quality_report，holdings/filings 380 文件 byte-identical；327,318 配对行 PIT 字段（shares/value/weight/knowledge_date/period）零变化，7,269 行仅 rank/prev_rank 变；2 行占位重归属反转、恢复 pin 状态。**但 3 行真实仓位被删**（two_sigma 2014 CXW、de_shaw 2017 ECHO、de_shaw 2016 DOOR，合计 $36.27M）——父 agent 对 holdings 抽查实锤三行均以精确股数/金额存在于 holdings（holdings 三版 byte-identical），故 b384881e managers book 内部不一致（上游 bug 非清理），**结论改为暂不升级 pin**，等下一次上游再生（预计 2026-12-27 ~09:23Z）重新对账并看 3 行是否回归；holdings/filings 管线不受影响。已标记待 FongFong/Astra 知悉。

## 28. 2026-12-26 10:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226n.md / survey-finra-20261226n.md / survey-eventwren-check-20261226n.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 b384881e（2026-12-26T09:23:58Z）未再移动——上游下一次再生预计 2026-12-27 ~09:23Z，届时重新对账并核 §27 的 3 行被删仓位（CXW/ECHO/DOOR）是否回归；pin 仍不升级（b384881e managers book 内部不一致结论不变）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 57/57 全绿复验。

## 29. 2026-12-26 12:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226o.md / survey-finra-20261226o.md / survey-eventwren-check-20261226o.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 b384881e（2026-12-26T09:23:58Z）未再移动——上游下一次再生预计 2026-12-27 ~09:23Z，届时重新对账并核 §27 的 3 行被删仓位（CXW/ECHO/DOOR）是否回归；pin 仍不升级（b384881e managers book 内部不一致结论不变）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 68/68 全绿复验（较此前 57 项增加 11 项，系主线新增测试，本轮全过）。

## 30. 2026-12-26 14:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226p.md / survey-finra-20261226p.md / survey-eventwren-check-20261226p.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 b384881e（2026-12-26T09:23:58Z）未再移动——上游下一次再生预计 2026-12-27 ~09:23Z，届时重新对账并核 §27 的 3 行被删仓位（CXW/ECHO/DOOR）是否回归；pin 仍不升级（b384881e managers book 内部不一致结论不变）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 20261130 为 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（lastModified 2026-12-20T04:42Z）与首期存档 snapshot-20261225 完全一致，上游未刷新，未重复下载；下期周频抓取前先查 revision。
- pytest 68/68 全绿复验。
- bt 续拉状态（bt-dropbox-sync-20261226.md，主线 14:33 CST 中止）：链路实测 0.04–0.07 MB/s 持续 10 分钟触发停机规则，2024–2026 三年 tar（3.72GB）未拉回、全量验收未执行、Dropbox 本轮零上传；bt /scratch 约 2027-01-02 清理，待 FongFong 在「等链路恢复重试 / bt 直传 Dropbox / 换机器拉」三选一拍板。

## 31. 2026-12-26 CapIQ 平台快照登记（详见 capiq-inventory-20261226.md / capiq-dropbox-20261226.md）
- 来源：bt 平台 `reference.company_snapshot`（S&P Capital IQ company snapshot 导出，导出日 2026-08-04，frozen 无 producer），物理副本 bt `/data/market-data/reference/capiq/`；licence 性质 = 平台 internal 数据，只进 Dropbox /SigmaFi-Data/capiq/，不进公开仓库。
- 规模：83 张 manifest 表 + co_hgic 附带表 = 84 表目录，97.6 GB，12,873,208,668 行；分组 ownership 27.4GB / transcripts 22.0GB / estimates 16.2GB / prices 11.0GB / estimate_revisions 10.2GB / key_developments 5.8GB / market_cap 2.7GB / events 1.7GB / identifiers 0.65GB / short_interest 0.04GB。**无财务报表**（报表走 ZipLime/EDGAR）。
- PIT：estimates/revisions 带 fromdate/todate 版本区间；vintage = 2026-08-04 导出。平台 manifest（2026-11-28 拷贝，逐文件 sha256）已回本地 warehouse/raw/sigmafi-capiq/manifests/，本地探针行数 83/83 与 manifest 一致。
- 同步状态（2026-12-26 14:40 CST）：拉取+打包双驱动后台运行中（pull_driver.py 多趟循环版 / pack_upload.py，state 在 warehouse/raw/sigmafi-capiq/{transfer,dropbox}-state.json）；已验签并上传 Dropbox 9/84 表（identifiers 小字典表）；链路降级（实测 ~0.1 MB/s）为当前瓶颈。附带派生目录 capiq_keydev/capiq_quotes_1d/capiq_market_cap_1d 未拉（加工版，主表在队列）。

## 32. 每日狩猎 2026-12-26（详见 survey-hunt-daily-20261226.md）
样本/文档入 warehouse/raw/hunt-daily-20261226/（manifest.json 带 sha256，104 文件约 27.1MB）。HF 24+3 组关键词共 1,313 候选 + GitHub 10 组搜索。
| 名称 | 类别 | 覆盖 | Licence | PIT | 分级 | 入库状态 |
|---|---|---|---|---|---|---|
| QuantFeatures/us-stocks-8k（HF，2026-12-26 新发布） | 8-K 事件+股息 | Russell 3000 自 2008；dividends 表带 declaration/record/ex/pay 四日期+环比变化 | 全量 Evaluation License（生产禁）；样本 Sample License（禁再分发） | accepted_at 秒级 | B+ | gated-manual 未下载（未提交个人信息）；商用 licence 待 FongFong 决定是否邮件询价 |
| dfjmax/index-constituents（GitHub） | S&P500 成分 PIT | 1,476 段 membership 自 1993-12-31，含退出成员/era ticker；renames 51 条（CIK 据）；源 S&P 官方 xls via Wayback，manifest 逐文件 sha256 | MIT | membership 日期边界 | A- | 全仓已下载（tar 3.85MB）；fja05680/indexkit 对账第三源 |
| austin-starks/congressional-stock-trades（HF） | 国会交易 | House+Senate PTR 2012 起，191,882 交易行/187,288 对账版本，filing 最新 2026-12-23，97.6MB | **5 U.S.C. §13107(c)：源报告禁止商业使用（媒体传播除外）——此限制对 ZipLime congress-trading 等一切转存同样适用，§3/§11 国会源加此法务标记** | audited PIT（事件版本对账） | B（法务标记） | 仅下 LICENSE_DATA/METHODOLOGY 文档，未下数据 |
| austin-starks/sec-ownership-disclosures（GitHub） | 工具 | EDGAR Form 3/4/5+13F 自建 PIT lake，核心列 first-knowable 时间；附已发布 Parquet/SQLite 快照 | MIT | 是 | A-（工具） | 候选引入（与 edgartools 互补） |
| japan-opendata/us-sec-form4-insider-trading（HF） | Form 4 | 仅 2026Q3，59,885 行实测；姓名/住所脱敏（owner_cik 保留） | CC0-1.0 | filing_date（无秒级戳） | B- | 全量 parquet 5.46MB 已下（单季对账样本） |
| JohnVeds15/sec-form4-insider-clusters（HF） | insider cluster 衍生信号 | 2026-09-27 起日更 jsonl | CC0-1.0 | 事件日 | B | 样本已下；全量版 Gumroad $19 未购 |
| holdingsintel/holdingsintel-open-data（GitHub） | 13F | 2025-Q1 起季度，540+ 基金，逐行链 SEC filing | CC BY 4.0 | filing 链接 | B | 前向积累参照，未下载 |
证伪：OperyaAI/Equity（16.7GB）主体为 DoltHub stocks/options（已登记）改打包+Kaggle 杂烩+Syncster research-only，定 B 衍生不下载；shardul0701 的 NQ100/SP500 survivorship 集与其已黑名单 Russell 造假集同作者，扩黑名单至其全系（C）；SpecStreamAI 13F 集仅 32KB teaser 样本（C）；fizland 集每集 6 行玩具（C）。

## 33. 2026-12-26 16:33 CST 轮次更新（详见 survey-ziplime-revisions-20261226q.md / survey-finra-20261226q.md / survey-eventwren-check-20261226q.md）
- ZipLime 四集复查（HF API 全 200、无 429）：fundamentals/insider/security-master 三集 head=pin；13F head 仍为 b384881e（2026-12-26T09:23:58Z）未再移动——上游下一次再生预计 2026-12-27 ~09:23Z，届时重新对账并核 §27 的 3 行被删仓位（CXW/ECHO/DOOR）是否回归；pin 仍不升级（b384881e managers book 内部不一致结论不变）。
- FINRA settlement 2026-12-15：biweekly 路径复探仍 403 未上线（对照 200 未变），未下载，下轮继续复探。
- Eventwren revision 复查：head 仍 ec401309（2026-12-20）未刷新，未重复下载。
- pytest 68/68 全绿复验。
- bt 直传 Dropbox 状态（bt-direct-dropbox-20261226.md，主线 15:00 CST）：bt 出口上行实测 ≈1.9 MB/s（隧道塌陷速率的 30–45 倍），rclone v1.76.1 已装 bt；**卡在 FongFong 在 VM 浏览器完成 Dropbox OAuth 授权一步**（rclone authorize 等待中，token 未产生），授权后按报告 §4 先传 bt-sync 9 年 tar（/scratch 约 2027-01-02 清理）再传 CapIQ。CapIQ 本地 pull/pack 双驱动本轮 ps 未见进程（疑随服务中断），下轮核 state 后决定是否重启。

## 34. 2026-12-26 bt 全量盘点与补备（详见 bt-full-inventory-backup-20261226.md）

- 方法：register 178 集 × 实时 status（judged 2026-12-26T22:22Z，ok 146/frozen 23/idle 10/stopped 4/late 1）× 9 mount 逐目录 du 三方对账，全 178 集逐行分级（V1/V2/V3）入报告盘点表。
- **Dropbox 配额基线（首次实测，rclone about）**：总 602.25 GiB / 已用 199.20 GiB / 剩 403.05 GiB；80% 红线 = 已用 481.8 GiB。本轮落地后预计 ≈228 GiB（38%），CapIQ 全传完 ≈326 GiB（54%），未触发护栏。
- **register 外新发现**：`xbrl_facts`（EDGAR XBRL 财务事实，history 季度回溯 2009Q2 + 2026-10 起日更，3.0G，mount /data/market-data/xbrl_facts）；`edgar_filings/history`（filing.index 湖形态，季度 1980Q1 起，841M）；`reference/index_membership`（指数成分月度快照，6.8M）；`reference/cef_nav`、`reference/option_contract_lineage`；CapIQ 派生 1d 目录（capiq_quotes_1d 178M / capiq_market_cap_1d 791M / capiq_keydev 4.5G）；`reference/crypto_1m` 428M（与股票截面无关，不备）。
- **本轮 V1 补备 12 包共 28.43GB**（bt 侧 tar+sha256 manifest，远端 /SigmaFi-Data/bt-platform/<包>/）：news-backfill（全文 1.90G）、news-archive、market-reference、edgar-filings、xbrl-facts、news-events、as-seen（2026-11-27 封存 tape）、form-13f（平台活源 5.36G）、form-adv、capiq-derived-1d、reference-core（45 个 reference 子目录 7.15G）、option-0dte-1m（指数期权分钟 quote/bar+parity+option_universe 6.81G）。上传队列 queue_upload2.sh 在 bt 后台（≤2 路并发纪律、逐文件 size 验收），报告时待 bt-sync 收尾后开传，断点/续跑见报告 §5。
- **V2 聚合两件已上 Dropbox 并验收**：minute-daily-deriv-since2018（2,410,278 行，115MB）、option-daily-summary-top500（2,611,363 行，42MB），远端 /SigmaFi-Data/bt-platform/ 下 18 parquet + 2 manifest size 逐一一致。
- 未备要点：strategy_signals/scores/book/signal_quotes（engine records 无批量 reader，V1 未备待专项）；原始 tick/逐笔/NBBO 秒级/greeks+bbo raw ≈1.1TB 为 V3 指针；tiger 2026 全 ticker 分钟 13.7G、option.market_eod 全 root 45G、湖基底三件（equity_activity 14G/research_universe_1d 8.7G/panel_1d 5.9G）为 V2 未备，理由与下一步在报告 §4。
