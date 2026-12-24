C bulk 回填（13F 2013 起 + Insider 2006 起）+ EDGAR 日增量 + CUSIP/CIK→ticker 映射。免费、licence 干净、直接补尾部，先审计 2,734 只的机构覆盖率与 insider 事件密度。
2. **立刻开始积累**（越晚越亏）：预期 consensus 周频快照（FMP/Finnhub 任一付费层）+ 社交聚合周频落盘（ApeWisdom 类）。历史段分别用 DoltHub（先过 licence）与 StockTwits NYU（先过 licence）回填研究。
3. **询价评估**：Estimize 机构历史（PIT 完整性+价格）、AlphaSense expert 尾部补覆盖（先审计已有 57.5K 覆盖缺口再谈）。
4. **不投入**：HF sell-side/sentiment 小集进生产、Twitter/X 抓取、Kaggle 快照集、个人管线镜像。Sentiment 小集仅作分类器训练/评估。

## 未核实清单（进生产前逐项关闭）

- DoltHub earnings 的 licence 与上游授权；单日覆盖只数与快照连续性；回填修订行为。
- StockTwits NYU 集商业使用权；2022 后实时源的合法通道与价格。
- Arctic Shift/Reddit 内容商业训练与信号使用权。
- Estimize/Zacks/AlphaSense 价格与历史 PIT 字段（as-of 时间戳、退市覆盖）。
- sovai 两口径覆盖差异（4,330+ vs 2,860+）与极端值清洗规则。
- 13D 申报时限现行规则与 2024-12 XML 化后的字段完整性。

---

# 美股另类数据公开集普查（Hugging Face / GitHub / 官方公开源）

> 调研日期：2026-12-24。范围：专利、供应链/客户-供应商、招聘、信用卡/消费、app 下载/web 流量、卫星/地理、政府合同、FDA/临床试验、进出口/航运、域名/商标，及相邻的注意力/开源活动源。只做 web search/fetch，未下载大文件、未实测下载。
> 背景锚点：已有文本语料 766K docs（news/research/expert/email/earnings/13F/Form 4），周频 cross-sectional，扩至约 2,734 只。评估标准是「与文本不重复的新信号维度 + 尾部股票覆盖 + 能否做 point-in-time（PIT）回测」。
> URL 均抄自搜索结果原文；未打开核实的标注「未核实」。分级：**A 现在可用**（可直接接入/自采，许可清晰）/ **B 研究可用有坑**（许可、历史、映射或 PIT 有硬伤）/ **C 避开**（合成、样本、许可不明或信号不成立）。A 指可用性，不等于信号强。

## 结论先行

1. **真正能补文本盲区的只有四类**：① 经济链接图（供应链传播：文本负责「冲击」，图负责「传到谁」，这是与现有语料最互补的用法）；② 政府合同中标（USAspending，尾部承包商的收入事件，新闻常不报）；③ 临床试验状态迁移（ClinicalTrials.gov，小盘 biotech 的核心事件源）；④ 运营量先行指标的自采（ATS 招聘、app 排名、WARN 裁员——公开历史集基本不存在，价值在「现在开始采、积累自有历史」）。
2. **专利是慢变量不是周频 alpha**：授权日滞后申请约数年、引用是前向累积的；适合做创新强度/技术新颖度的季度级截面因子，或与文本新颖度交互，不要指望周频事件收益。且 KPSS 的专利价值 ξ 由授权日股价反应估计，**直接当特征用等于泄漏同期收益**。
3. **信用卡/消费、web 流量、卫星、地理客流这四类，公开免费版基本不存在公司级面板**：HF 上搜到的信用卡集全是合成/分类训练集；SimilarWeb 公司级是付费产品，HF 上只有无日期快照；SafeGraph 已明确不卖客流（只卖 POI 静态属性）；Sentinel-2 10m 分辨率数不了停车场车辆。这一块要么付费、要么自采代理（app 排名、Tranco、Wikipedia 浏览量），不要在 HF 上找现成面板。
4. **尾部覆盖最好的恰是官方源**：USAspending、ClinicalTrials、PatentsView、商标、WARN 都覆盖到小盘/非覆盖公司，因为它们是强制申报而非媒体覆盖。文本语料的尾部盲区（无新闻、无研报的小盘）正是这些源的增量。
5. **PIT 是本普查最大的坑**：SAMPOQ 供应链 16,042 行中 15,734 行来自近 2 年 filing——用它回测等于用今天的图跑历史；ClinicalTrials 是「当前状态」库，日期会被事后修订；USAspending 有 action_date 与 last_modified_date 之分且国防部数据延迟 90 天；app 累计安装量只能靠快照差分。每个集的 PIT 处理在下表单独标注。

## A 级：现在可用

| 数据集 | 覆盖（公司/时间/量级） | 时间戳精度 | ticker 映射 | licence | 更新 | 与一周持仓的相关性判断 |
|---|---|---|---|---|---|---|
| **USAspending.gov 联邦合同/援助** https://www.natural.inc/open-financial-data/sources/public-finance/usaspending/ （官方入口在该页内：https://www.usaspending.gov/download_center/award_data_archive ） | 全部联邦 prime award：约 72M 合同、56M direct payment、30M 贷款、4M grant（该目录页口径）；FY2001 起 archive、API 日更 | action_date 日级；**DoD 合同延迟 90 天发布**；须用 last_modified_date 做 PIT | recipient name + UEI/DUNS/parent UEI；无 ticker，靠 parent 名→上市公司实体解析，中等难度（子公司多） | 美国政府作品 public domain，API 为 CC0，商业可用 | API 每日，archive 月度全量 | **高（尾部）**：中标金额/营收比对小盘承包商是真收入事件，新闻覆盖稀疏；大盘军工已被新闻定价。特征：新中标金额、IDV ceiling vs 已义务金额、续约/到期。注意 obligation 可被 de-obligate，框架合同 ceiling 不是收入 |
| **ClinicalTrials.gov（API v2）** https://www.natural.inc/open-financial-data/sources/venture-innovation/clinicaltrials-gov/ （官方 https://clinicaltrials.gov/data-api/api ） | 约 616,000 项研究，全球 sponsor；含 phase、status、enrollment、日期、地点、结果 | 日级字段多，但 start/completion 日期常只有年月且为估计值、会被修订；first posted / last update 才是 PIT 锚 | sponsor/collaborator 名称→ticker 需自建词典；大药企易、小 biotech 子公司/合作方难 | 美国政府作品，提交者文本除外；可商用（保留声明） | 工作日每日刷新 | **高（biotech 尾部）**：状态迁移（recruiting→completed、phase 推进、终止、结果 posted）是小盘 biotech 的周频事件；与新闻高度相关但注册库常早于/细于新闻稿。坑：当前状态库，回测须自存每日快照或用历史版本（未核实 API 是否给完整版本史） |
| **openFDA（Drugs@FDA 审批、shortages、recalls、510(k)）** https://open.fda.gov/data/downloads/ | Drugs@FDA 40K+ 审批记录；shortages/recalls 全量；adverse events 21,054,159 条（2026-10-28 口径） | 审批/召回日级；**adverse events 季度级且滞后约 3 个月**，不适合周频 | manufacturer/applicant 名称→ticker 自建映射；仿制药子公司多 | CC0（搜索结果口径），商业可用 | Drugs@FDA 工作日每日；shortages 每日；AE 季度 | **中高（医药尾部）**：审批、短缺、召回是事件；AE 计数只能做慢速安全信号且有报告偏差（用量大→报告多），慎用。注意 openFDA 副本可能落后 FDA 自有工具 |
| **USPTO PatentsView（现 USPTO Open Data Portal bulk）** https://www.natural.inc/open-financial-data/sources/venture-innovation/patentsview/ （bulk 页 https://data.uspto.gov/bulkdata/datasets/pvgpatdis ） | 1976–present 授权专利约 9.1M 件 + pre-grant publications；disambiguated assignee/inventor、CPC、引用边（145.9M citations 量级） | filing/grant 日级；bulk 季度全量替换 | **不带 firm 标识**：assignee_id+规范名→CIK/ticker 需自建 crosswalk（见 KPSS/B 级现成匹配）；子公司归属是主要误差源 | 政府作品 public domain / CC BY 4.0（两来源口径不一，均可商用、需署名） | 季度；需 USPTO.gov 账号+MFA+ID.me 验证拿 ODP API key（门槛真实存在） | **低（周频）/中（季度截面）**：授权量、CPC 新颖度、引用加权创新强度适合慢因子；周频只对极少数重磅专利事件有意义。引用计数严禁全样本前视，须按 citing patent 的 grant 日截断 |
| **USPTO 商标 case files（HF Parquet 镜像）** https://www.natural.inc/open-financial-data/sources/venture-innovation/uspto-trademark-full-text/ | 14.46M case files、254M prosecution events、33M owners；1870s–present，最新状态 | filing/registration/event 日级 | owner name 未规范化→ticker 自建映射；品牌→母公司归属需词典 | 政府作品 public domain，镜像同条款（再分发前复核） | 镜像每日 replay（2026-12-02 建）；官方 ODP 需 key | **低**：新商标申请可做消费品牌扩张的弱先行指标（新品类/新品牌线），噪声大；更适合做品牌→公司归属词典的原料，而非直接信号。单维护者镜像，长期可用性风险 |
| **WARN Index 裁员通知（HF）** https://huggingface.co/datasets/warn-index/us-warn-layoffs | 96,756 条通知，1989-01-13–2026-12-18，48 州 | notice_date 日级（个别州只给月）；effective_date 常为推算（notice+60 天） | canonical company_name + NAICS（仅精确匹配时）；无 ticker，自行映射 | CC BY 4.0，商业可用（署名） | 每周快照，源站日更 | **中**：裁员规模/员工数是成本与需求的硬信号，尾部公司新闻不报时尤其有用；但 WARN 只覆盖大裁员（门槛），且常与 8-K/新闻同现——增量在未被报道的中小盘。注意 notice 日 vs 生效日别混 |
| **Indeed Hiring Lab 岗位指数（GitHub）** https://github.com/hiring-lab/job_postings_tracker/blob/HEAD/README.md | 2020-02-01 起日频指数（=100），美国按 sector/state/metro 拆分；无公司级 | 日级（7 日移动平均），每周刷新发布 | **无公司维度**，只能映射到 sector/地区做宏观与行业轮动特征 | CC BY 4.0 | 每周 | **中低（截面）**：对个股无直接信号；可作行业招聘景气与工资增长的 regime 特征，与文本情绪交互。2024-11 方法变更并修订全历史，PIT 回测须注意（用修订后序列=轻微前视） |
| **ATS 公开招聘板自采（Greenhouse/Lever/Ashby/SmartRecruiters 等）** 端点见 https://kossinlabs.com/greenhouse-lever-ashby-jobs-api/ | 无现成历史集；公开 JSON 端点如 `https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`、`https://api.lever.co/v0/postings/{company}?mode=json`、`https://api.ashbyhq.com/posting-api/job-board/{name}` | first_published/createdAt/publishedAt 日级（Lever 毫秒） | slug 即公司，自建 slug→ticker 表；覆盖偏科技/成长公司，大型传统企业多用 Workday/Taleo（无公开端点，未核实覆盖率） | 端点公开无鉴权；**再分发/商用条款未核实**，内部信号使用风险低、转售勿碰 | 自采，建议日频快照 | **中高（前向积累）**：在招岗位数变化、职能结构（销售 vs 研发）、新地区扩张是文本之外的运营先行指标；但无历史=今天起采、半年后才有可回测序列。岗位下架≠招满，须做存活分析处理 |
| **AppGoblin 免费 app 数据集** https://www.appgoblin.info/free-app-datasets | 约 5M 行 iOS+Android app 指标（累计 installs、ratings、rating、价格、IAP）；另有 descriptions 1.4GB（2026-11-09 版） | 快照级（2026-03-19、2026-11-09 两版）；累计量只能差分 | developer/company_domain→ticker 自建映射，仅消费互联网/游戏/金融 app 公司有意义 | CC BY 4.0，明确可商用；需免费账号下载 | 不定期（约季度）；其免费 API 另有 weekly metrics history 与 90 天 rank history（https://www.appgoblin.info/blog/2026-free-app-research-api-and-mcp ，需 API key，历史深度未核实） | **中（窄覆盖）**：ratings 增量是下载量的好代理，差分后可做周频；只覆盖 app 驱动型公司（约几十到一两百只），但这些恰是文本易过度定价的名字。累计 installs 有分档取整（Google Play），优先用 rating count 差分 |
| **Apple App Store 官方榜单 feed 自采** 说明见 https://extenify.app/blog/app-store-category-rankings | Top Free/Paid/Grossing × 国家 × 类别，每榜上限 100 名；legacy feed `https://itunes.apple.com/{country}/rss/{chart}/limit=100[/genre={genreId}]/json`，新 feed `https://rss.marketingtools.apple.com/api/v2/{country}/apps/{top-free\|top-paid}/{limit}/apps.json` | 实时快照，自采日频 | app→developer→ticker 自建表（榜单内公司少而集中） | Apple 公开 feed，无 key；商用条款未核实，内部使用为主 | 自采；无官方历史 | **中（窄覆盖）**：Top Grossing 排名变化对游戏/订阅 app 公司是周频收入代理；legacy feed 未文档化、可能随时停。Google Play 无等价公开 feed |
| **Wikimedia Pageviews** https://www.natural.inc/open-financial-data/sources/research-text/wikimedia-pageviews-finance-articles/ | 2015-07-01 起日频文章浏览量；公司文章需自建 title 列表 | 日级，约 1 天延迟 | 文章 title→ticker 自建表；尾部公司多无独立文章或浏览量极低 | CC0 | 每日 | **中低**：注意力尖峰与新闻高度重叠，增量在「无新闻的注意力异动」与散户关注度代理；尾部覆盖差（无文章=无数据），适合做交互项而非主信号。注意 redirect title 计数分离 |
| **Tranco 域名排名** https://tranco-list.eu/ | Top 1M 域名日榜，30 天滚动平均的五源聚合（Umbrella/Majestic/Farsight/CrUX/Cloudflare Radar），历史可回溯（2019 起，口径见站内） | 日级，但 30 天平滑=天然滞后 | 域名→ticker 自建表（公司主域名+产品域名）；多品牌公司需聚合 | 混合许可：含 Cloudflare Radar CC BY-NC 4.0 成分，**商业使用有瑕疵**，内部研究风险低、产品化需法务确认 | 每日 | **低中**：排名是序数无量纲、30 天平滑抹掉周频变化；适合做流量量级的截面控制变量/覆盖度代理，不适合做周频动量。想要真流量动量只能付费 SimilarWeb 或自采代理 |
| **GH Archive（GitHub 公开事件）** https://www.startrust.dev/guides/gh-archive/ | 2011-02-12 起全部公开事件（push/PR/issue/star/fork），小时级 gz JSON + BigQuery 公共集 | 小时级 | repo/org→ticker 自建表；仅开源活跃的科技公司 | **许可不清晰**（GitHub ToS + 各 repo 许可），内部研究可用、再分发勿碰 | 小时；**近期有完整性争议**：OpenDigger 称 2026-10-27 某小时 GH Archive 仅约 2,900 条 vs 其自采 657,658 条（厂商自述，未核实）——用前必须做完整性校验 | **低中（窄覆盖）**：开源活跃度对开发者工具/云公司是产品采用代理；事件量易被 bot/CI 污染。先校验 2025–2026 完整性再决定 |


## B 级：研究可用有坑

| 数据集 | 覆盖 | 时间戳 | ticker 映射 | licence | 更新 | 判断与坑 |
|---|---|---|---|---|---|---|
| **SAMPOQ 10-K 供应链图（HF）** https://huggingface.co/datasets/SAMPOQ/supply-chain-10k | 16,042 条 customer/supplier 边、2,645 个 filer，其中 3,484 条对手方在覆盖内可解析；filing 至 2026-11-30 | filing_date 日级 + accession 可溯源；**15,734/16,042 行来自近 2 年**，历史极薄 | source_ticker/CIK 直接给；对手方 ticker 仅部分解析（实测样本中 Target 未解析、Walmart 已解析） | CC BY 4.0，可商用 | HF 镜像每周刷新 | **图本身价值高、回测价值低**：LLM 抽取未审计（样本可见 ETF 的托管行被抽成 supplier、学校/政府客户混入），须过滤 fund/ETF 与非经营对手方；用今天的图跑历史回测=前视。正确用法：当种子图+校验集，历史图自己从 10-K 语料逐年抽（你们有文本基建，这是主场）。只含 10-K，20-F/10-Q/8-K 披露不在内；记录的是「披露」而非真实供应链（>10% 客户规则驱动） |
| **Cohen–Frazzini 客户-供应商链接（学术免费版）** 说明 https://github.com/paga212/economic-link-pairs/blob/HEAD/research/08-data-procurement.md | 11,484 对 unique pairs、30,622 firm-year，1980–2004 | 年级（fiscal year） | permno 键，需 permno→ticker 且含退市股处理 | 免费下载，许可未核实 | 已停更 20 年 | 只适合验证「客户动量/传播」管线与效应量级（原文月 alpha 约 150bp 口径），不能用于现行组合；且该效应在现代市场是否存活本身存疑（共享分析师覆盖等竞争解释） |
| **FactSet Supply Chain（付费对照）** https://developer.factset.com/api-catalog/factset-supply-chain-api | 全球 customer/supplier/partner/competitor，含 reverse links、营收依赖%、中心性；实体历史 2014 起（搜索结果口径） | 关系级历史 | 机构级实体解析 | 付费订阅 | 持续 | 作为「免费版差多远」的标尺：免费图缺 reverse link 补全、营收权重、历史版本。若传播信号验证有效，这是少数值得付费的候选 |
| **KPSS 专利价值+permno 匹配（GitHub）** https://github.com/KPSS2017/Technological-Innovation-Resource-Allocation-and-Growth-Extended-Data | 约 3.8M 件匹配到上市公司的专利，1926–2025；ξ 市场价值、前向引用、CPC | grant 日级 | **现成 patent→permno/permco**，是 PatentsView 最缺的 crosswalk | **无 licence 文件**，学术发布、要求引用；商业使用未授权，须联系作者 | 2026-09-09 版更新至 2025 年末（仓库自述） | crosswalk 价值 > ξ 价值：ξ 由授权窗股价反应估计，作特征=泄漏；只能用其匹配表+引用。许可不清决定了它只能进研究、不能直接进生产组合 |
| **paperswithbacktest/Stocks-Daily-Patents（HF gated）** https://huggingface.co/datasets/paperswithbacktest/Stocks-Daily-Patents | 9,228,028 行 patent–assignee；2,676,339 行挂到 11,587 家公司，580,186 行带授权日 ticker；1976–2025-12-30 | filing/grant 日级，引用带 known_at | CIK+ticker 现成（EDGAR 历史名匹配），未解析的保留 unresolved 可审计 | gated，绑定 Papers With Backtest 订阅；底层 PatentsView CC BY 4.0 | 随 PatentsView 版本 | 映射质量口径透明（unresolved 占比可见）是亮点；但 gated+订阅条款决定可用性，先确认订阅是否允许衍生信号商用。注意 ticker 覆盖率：挂到公司的行中仅约两成带 ticker（其余为非上市 SEC filer） |
| **DataForge US Patents & Citations（HF 分发）** https://data.zalize.com/datasets/us-patents-citation-company-dataset | 9.1M 专利 1976–present，全图 255M 行（含 145.9M citations）；company group 聚合引用边 | grant 日级 | assignee harmonized + company group，无 ticker | **双许可：CC BY-NC 4.0 免费版，商用需付费许可** | 快照 2026-08-02（站内口径） | 打包质量好但 NC 条款与量化商用冲突；不如直接用官方 PatentsView+自建 crosswalk。公司间引用图可作技术竞争网络的灵感来源 |
| **LinkedIn 岗位样本（HF, fuatfc）** https://huggingface.co/datasets/fuatfc/linkedin-job-postings-2026 | 2026 年 11 月单月：10,000 条随机样本 + 基于 8.1M 条采集的 41 国汇总表 | post date 日级，单月无趋势 | company 名→ticker 自行映射；已剔除 job board/转载与 staffing（汇总口径） | 汇总表 CC BY 4.0；样本 licence: other（未核实商用） | 单月快照，未见持续更新承诺 | 只能做横截面结构研究（技能/薪资/行业分布），不能做时间序列信号。LinkedIn 抓取数据的 ToS 风险由采集方承担还是使用方，未核实 |
| **Opportunity Insights Economic Tracker（Affinity 刷卡消费等）** https://www.natural.inc/open-financial-data/sources/households-labor/opportunity-insights-economic-tracker/ | 2020–2026，county/city/state 级：Affinity 卡消费（按 MCC 类别/收入四分位）、就业、小企业、岗位（Burning Glass） | 日/周级，7 日移动平均 | **无商户/公司维度**，只能映射到行业×地区暴露 | 无明确开源许可、要求引用，底层为商业伙伴数据，再分发/商用须确认 | 仓库更新至 2026-12，但部分序列 2022–2023 已停 | 信用卡面板的免费版只有这个聚合形态：可做消费行业 regime/地区暴露特征，**做不了个股同店销售**。个股级刷卡（Facteus/Yodlee 类）无公开免费版 |
| **美国海关提单 BOL（ImportYeti 等免费查询）** https://osintblogs.com/posts/importyeti-guide-how-to-find-suppliers-in-us-customs-records | 海运进口 manifest，数千万条，2015 年起（另一来源称 2017 起，口径不一）；shipper/consignee/HS/重量/港口，无金额 | 到港日级，滞后约 1–2 周（聚合商口径）；CBP FOIA 原始渠道滞后 4–6 周 | consignee 法定名→ticker 自行映射；可申请保密的进口商缺失（opt-out），forwarder 冒充 consignee 常见 | manifest 本身依法可公开；**聚合站批量抓取需许可**（ToS），原始数据走 CBP FOIA/订阅 | 聚合商月更（ImportDoor 例：2020-01–2026-10 共 79,899,089 条、月末后约 6 周入库，https://www.importdoor.com/methodology ） | **信号真实但获取最难**：进口量（箱量/重量）对零售/制造尾部是库存与需求先行指标，且能反推未披露供应商关系；但空运/陆运（加墨）/de minimis 全缺失，高价值轻货（手机、药品）系统性低估。免费路线=FOIA 自采+实体解析工程量大；先用 ImportYeti 手工验证几个尾部名字再决定 |
| **MarineCadastre AIS 船舶轨迹（NOAA/BOEM）** https://www.natural.inc/open-financial-data/sources/trade-supply-chain/noaa-marinecadastre-ais/ | 美国水域 AIS，2009–2024（另一目录称至 2025），每船每分钟一报，压缩约 1.2TB | 分钟级事件，但**年度发布、滞后 6–12 个月** | MMSI/IMO→船东→ticker 映射链长且需外部船队数据库 | public domain | 年度 | 历史研究可用（港口拥堵、能源/航运公司运量重构），**周频实盘不可用**（滞后一年）。实时 AIS 免费流（如 aisstream 类）无历史、覆盖与许可未核实 |
| **Sentinel-2 / Landsat 卫星影像** https://www.deepsdata.com/en/guide/free-satellite-imagery-sources.html | Sentinel-2 10m、约 5 天重访、2015 起全球；Landsat 30m、8 天重访（8/9 双星）、1972 起 | 景级日期，云覆盖决定可用率 | 无公司维度：须自备设施坐标（矿山/油田/工厂/农田）做地理围栏 | Sentinel 免费可商用（署名）；Landsat public domain；Google Earth Engine 商用需付费计划 | 持续 | 对 2,734 只宽截面**不成立**：10m 看不了停车场/库存车辆，只能做矿业产量、农业长势、油罐浮顶（需更高分辨率）等窄行业慢变量。工程成本（影像处理+设施库）与周频收益不匹配，除非单独立项做能源/材料子策略 |
| **SafeGraph Places（POI）** https://www.safegraph.com/blog/demystifying-the-safegraph-facts/ | 80M+ POI、15,000+ brands、开/关店日期、营业时间、建筑几何；月更 | 月级快照 | brand→ticker 自建表（连锁零售/餐饮） | 付费；学术经 Dewey 渠道 | 月度 | **客流已下架**：官方明确不卖 mobility/foot traffic。剩余价值=门店网络扩张/关店的静态面板（开店速度对连锁尾部是信号），但付费且月频。历史 Patterns 客流（2018–2022 学术免费期）只能做回溯研究、无法续采，勿建依赖 |
| **SimilarWeb 流量/app（付费产品）** https://developers.similarweb.com/docs/websites-dataset | Websites：访问量/渠道/引荐，历史至 61 个月（订阅档位）；Apps：下载/DAU/MAU/排名，历史至 37 个月 | 日/周/月（档位决定） | 域名/app→ticker 自建表 | 付费订阅 | 持续 | 公司级 web 流量动量的事实标准，但无免费版；HF 上的 similarweb_metrics 是无日期新闻站快照（见 C 级）。是否付费取决于消费互联网子集的信号验证结果，先用 Tranco+app 排名+pageviews 做免费代理验证 |
| **Google Trends** https://apisamurai.com/guides/scrape-google-trends/ | 搜索兴趣 0–100 相对指数，官方 API alpha（申请制，5 年窗、日/周/月、跨请求统一标度）；pytrends 已于 2025-04 归档、429 严厉 | 日/周（窗口决定粒度） | 关键词/topic→ticker 自建表，歧义大（Apple/Amazon 类） | 官方 API 条款未公开定价；非官方抓取 ToS 风险 | 持续（约 2 天延迟，alpha 口径） | 相对标度使跨公司截面比较先天困难（须锚定词组设计）；尾部公司搜索量低、常为 0。注意力维度与 pageviews 重叠，优先级低于 pageviews |
| **ICANN CZDS 域名 zone files** https://hostingflow.com/blog/best-bulk-domain-datasets-in-2026/ | 约 1,000+ gTLD zone，每日全量 delegations（.com 150M+），diff 得新注册域名 | 日级快照差分 | **无 registrant 信息**，只能靠域名字符串含品牌名猜测归属 | 免费但逐 registry 审批，条款限制用途（未逐项核实） | 每日（每 zone 24h 限下 1 次） | 新产品域名注册作扩张信号的信噪比极低（防御性注册、仿冒域名海量）；更适合品牌保护而非 alpha。商标数据（A 级）是同类信号的更干净版本 |
| **WARN 免费 API（APProjects）** https://approjects-warn-act-notices.static.hf.space/api.html | 61,431 条，48 州，1988 起，日更 | notice 日级 | canonical employer 名 | 许可未在搜索结果中明示（未核实） | 每日 | 与 WARN Index 互为备份/交叉校验；许可确认前以 CC BY 的 WARN Index 为主源 |

## C 级：避开

| 数据集 | 为什么避开 |
|---|---|
| HF 信用卡/银行交易集：https://huggingface.co/datasets/rasinmuhammed/us-bank-transactions 、https://huggingface.co/datasets/kaifkazi13/us-bank-transaction-categories-v2 、https://huggingface.co/datasets/mitulshah/transaction-categorization 等 | 全部为**合成数据**或交易文本分类训练集（卡面自述 synthetic），商户名真实但交易是模拟的。用它做消费信号=用随机数回测。结论：HF 上不存在真实公司级刷卡面板 |
| everyinfra LinkedIn/Indeed AI/ML 岗位 https://huggingface.co/datasets/everyinfra/linkedin-indeed-ai-ml-job-postings-2025 | 仅 1,551 行、AI/ML 单一职能、源自 Kaggle 公开集再包装，带 API 引流性质；无时间序列价值 |
| oitnews/similarweb_metrics（HF）https://huggingface.co/datasets/oitnews/similarweb_metrics | 无日期的新闻站流量快照，字段为字符串、含 -1 缺失码；不是公司面板、不能做动量 |
| AiMasterful/uspto-patents-sample（HF）https://huggingface.co/datasets/AiMasterful/uspto-patents-sample | 250 行样本，引流性质；专利直接用官方 bulk |
| wjewell3/recently-granted-us-patents（HF）https://huggingface.co/datasets/wjewell3/recently-granted-us-patents | 近 60 天授权快照（61,426 件，CC0，月更）本身干净，但只是 PatentsView 的子集切片，无历史深度；仅可作增量 feed 的临时替代 |
| LinkedIn 抓取类 HF 集（如 jmparejaz/mintic_linkedin-job-postings https://huggingface.co/datasets/jmparejaz/mintic_linkedin-job-postings ） | 单次抓取快照、公司名缺失多、许可与 ToS 不清、无持续更新；招聘信号走 ATS 自采或 Indeed 指数 |
| ImportYeti 等聚合站的批量抓取 | 站点明确 bulk collection 需许可；免费查询做个案验证可以，爬全站建面板是 ToS/法律风险，且实体解析质量不可控 |
| SafeGraph 历史客流 Patterns 的续用假设 | 2020–2023 学术免费期已结束，现行产品不含客流；任何依赖其续采的策略设计都不成立 |
| 卫星影像做宽截面零售/库存信号 | 免费分辨率（10–30m）物理上数不了车辆/集装箱细节；商业 30–50cm 影像的成本与覆盖对 2,734 只截面不成立 |
| 域名新注册作个股信号 | 无 registrant、噪声主导；见 B 级 CZDS 说明 |

## 按信号维度汇总：与文本的重复度与尾部覆盖

| 维度 | 最佳公开源 | 与现有文本重复度 | 尾部覆盖 | 周频可用性 |
|---|---|---|---|---|
| 经济链接传播 | 自抽 10-K 图（SAMPOQ 为种子） | **低——互补**（文本给冲击、图给传导路径） | 中（披露驱动，小盘披露更具体） | 高（冲击周频、图季更） |
| 政府合同 | USAspending | 低 | **高** | 高（注意 DoD 90 天延迟） |
| 临床/监管事件 | ClinicalTrials + openFDA | 中（新闻稿常同步，但注册库更细/更早） | **高**（小 biotech） | 高 |
| 招聘/裁员 | ATS 自采 + WARN + Indeed 指数 | 低 | 中（ATS 偏科技，WARN 偏大裁员） | 中（自采需积累历史） |
| 创新/专利/商标 | PatentsView + 商标镜像 | 低 | 中高 | 低（季度慢变量） |
| 消费/app/流量 | AppGoblin + Apple 榜单自采 + pageviews/Tranco 代理 | 中 | 低（仅消费互联网子集） | 中（窄覆盖内高） |
| 进出口/航运 | BOL（FOIA 自采）/ AIS 历史 | 低 | 中高（零售制造尾部） | 低中（滞后+工程量） |
| 卫星/地理客流 | 无免费公司级源 | — | — | 不成立 |

## 建议接入顺序（按增量/工程比）

1. **供应链图自抽**：用现有 10-K 语料逐年抽 customer/supplier 边（LLM 抽取+accession 溯源，SAMPOQ 做校验集、Cohen–Frazzini 做管线验证），信号=客户/供应商的文本冲击与收益的滞后传播。这是唯一与 766K 文本语料产生乘法效应的方向。
2. **USAspending + ClinicalTrials + openFDA 三个官方事件源**：许可干净、尾部覆盖好、日更；共同工程是实体解析（parent/sponsor/manufacturer→ticker 词典），做一次三处复用。特征统一用「事件规模/公司营收或市值」归一化，专打尾部。
3. **今天开始自采三条前向序列**：ATS 岗位（先建 2,734 只的 slug 表）、Apple 榜单、WARN 日更镜像。成本低、无历史是唯一缺点——越晚开始越亏。
4. **专利慢因子**：PatentsView bulk + KPSS crosswalk（研究）或自建 assignee→CIK 匹配（生产），季度更新创新强度/CPC 新颖度；严防引用前视与 ξ 泄漏。
5. **注意力代理包**：pageviews 日频 + Tranco 周频作控制/交互变量，不单独成信号。
6. **暂缓/付费决策点**：BOL 进口量（先手工验证尾部名字再决定 FOIA 工程）、SimilarWeb/FactSet（等免费代理验证出效应量再谈付费）、卫星（除非单独立项能源材料子策略）。

## 未核实事项清单

- PatentsView ODP key 的 ID.me 验证对非美国身份申请人的实际通过率与周期（搜索结果称境外需视频验证）。
- ClinicalTrials.gov API 是否提供完整版本历史（history）以支持 PIT 回测；若无，须自存日快照。
- ATS 端点（Greenhouse/Lever/Ashby）的商用/再分发条款原文；2,734 只中各 ATS 的实际覆盖率。
- AppGoblin 免费 API 的 weekly history 深度与 rate limit；Apple legacy RSS feed 的存续与商用条款。
- GH Archive 2025–2026 完整性争议的真实程度（OpenDigger 为利益相关方自述）。
- KPSS、Cohen–Frazzini 数据的商业使用授权（均无明确 licence）。
- Tranco 混合许可中 CC BY-NC 成分对内部量化使用的法律定性。
- SAMPOQ 抽取的 precision/recall（无公开审计数字，样本目测有 ETF 托管行等噪声）。
