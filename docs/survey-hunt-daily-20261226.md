# 数据狩猎日报 2026-12-26（每日 loop 第 1 轮，job sigmafi-data-hunt-daily）

方法：HF datasets API 24 组关键词全量翻页（按 lastModified 降序）+ finance/trading/market data 补充 3 组，共 1,313 个唯一候选；GitHub repo 搜索 10 组关键词。逐个打开核实 licence/PIT/覆盖/更新/体量。已登记源（台账 §1–§31）不重复计数。

## 搜索词
HF: stock, equity, OHLCV, fundamentals, 13F, insider, short interest, options, earnings, transcript, order book, S&P 500, index constituents, corporate actions, dividend, analyst rating, price target, SEC filing, 10-K, borrow, fails to deliver, dark pool, NBBO, tick data（+finance/trading/market data）。
GitHub: sp500 constituents history, index constituents point in time, short borrow data, sec 13f dataset, insider trading dataset, earnings call transcripts dataset, order book dataset equities, nbbo dataset, corporate actions dataset, analyst ratings dataset（后两组与 borrow 组基本只有噪声）。

## 新登记（7 源，详见 data-catalog §32）
1. **QuantFeatures/us-stocks-8k（HF，今日新发布）B+** — Russell 3000 自 2008 年全部 8-K 结构化事件表 + 8-K 内宣布的现金股息（amount + declaration/record/ex/pay 四日期 + 环比变化），accepted_at 秒级 PIT，security master 永久 ID。直击 §15.1「分红 ex-date 免费全集不存在」缺口的最接近解。卡点：全量 gated-manual + Evaluation License（生产禁），商用须邮件询价；样本（30 家 Dow 成分，events 8,668 行/dividends 308 行，2008–2026）同为 gated-manual，本轮未提交任何个人信息、未下载。
2. **dfjmax/index-constituents（GitHub）A-** — S&P 500 PIT 成分：membership.csv 1,476 段（1993-12-31 起，含已退出成员与 era ticker，如 ENE/WCOM/BSC），renames 51 条以 CIK 为据，源 = S&P 官方 xls 经 Wayback 抓取且 manifest 带逐文件 sha256，另有 discrepancies.csv 记录源间分歧。MIT。全仓已下载（3.85MB tar，入 hunt-daily-20261226/dfjmax/）。定位：与 fja05680/indexkit 的第三方对账源。
3. **austin-starks/congressional-stock-trades（HF）B（法务标记）** — House+Senate PTR 审计级 PIT 集：10,978 filings / 191,882 交易行 / 187,288 对账后事件版本，2012 起，最新 filing 2026-12-23，97.6MB。**关键发现：其 LICENSE_DATA.md 明示 5 U.S.C. §13107(c)——国会财务披露报告禁止商业使用（新闻媒体公共传播除外），AG 可提起民事诉讼。此限制源于源报告本身，对 ZipLime congress-trading（CC0 标注）等一切转存同样适用，台账 §3/§11 的国会交易源须加此法务标记。** 本轮只下 LICENSE_DATA/METHODOLOGY 文档，未下数据。
4. **austin-starks/sec-ownership-disclosures（GitHub）A-（工具）** — MIT 开源管线：从 EDGAR 自建 Form 3/4/5 + 13F PIT lake，核心列 = 每份 filing 的 first-knowable 时间；可下载已发布 Parquet/SQLite 快照。与 edgartools 互补，候选引入。
5. **japan-opendata/us-sec-form4-insider-trading（HF）B-** — CC0，Form 4 仅 2026Q3 一季切片 59,885 行（实测 parquet）；PII 脱敏删除姓名/住所（owner_cik/title/关系保留，身份可经 CIK 还原），只有 filing_date 无 accepted_at 秒级戳。ZipLime insider 全量碾压之，仅作单季对账样本。全量 parquet 5.46MB 已下载入仓。
6. **JohnVeds15/sec-form4-insider-clusters（HF）B** — CC0，同作者（13D/G 集）的 Form 4 买入 cluster 衍生信号，2026-09-27 起日更 jsonl；样本实测（2026-12-20，CLF cluster 结构完整）。仅前向、衍生信号非原始数据，作事件层参照；全量版在 Gumroad $19 售卖（未购）。
7. **holdingsintel/holdingsintel-open-data（GitHub）B** — CC BY 4.0，13F 季度集仅 2025-Q1 起（540+ 基金，每行链回 SEC filing，逐 release 带 DOI 与 sha256 manifest）。历史太短，只作前向积累/新基金覆盖参照。

## 证伪 / 降级
- **OperyaAI/Equity（HF，今日发布，16.7GB）→ B（衍生，不下载）**：SOURCES.md 自证其美股期权/日频主体 = DoltHub post-no-preference stocks/options（CC BY-SA 4.0，台账已登记）的改打包 + Kaggle 杂烩 + Syncster research-only 分钟数据；无新一级源。convenience 价值有，16.7GB 不重复入仓。
- **shardul0701 全系 survivorship 集扩黑名单**：其 NQ100/SP500 PIT 集（GitHub 今日仍在更新）与 §15 已黑名单的 Russell 造假集同作者——作者自曝 Russell 名单系复制冒充，其余两集未经独立验证前同列 C，不用。
- **SpecStreamAI/us-sec-13f-institutional-holdings-2026 → C**：宣称 8,457 行，仓库实际只有 32KB 的 sample.csv/summary（teaser 引流），无全量数据。同作者当日批量发布数十个同类 teaser 集，全部按此定性。
- **fizland-com/open-sec-datasets → C**：CC BY 4.0 但每集仅 6 行「审计」玩具样本，营销性质，非数据。
- **DennisChan0909/stock-predictor-queue（401GB usedStorage）/ w91474575-cloud/Stock-Database（10GB 无说明）→ C**：队列工件/无文档大杂烩，不核。
- 评级 PIT、borrow 历史、NBBO 历史、2018 前日频截面：本轮 HF/GitHub 仍无新免费干净源，缺口结论维持 §12.4/§13.4/§13.3/§14 不变。

## 下载
warehouse/raw/hunt-daily-20261226/（manifest.json 带 sha256，共 104 文件 27.1MB，其中 dfjmax 解压文件占多数）：dfjmax 全仓 tar+解压、japan Form4 全量 parquet、JohnVeds15 cluster 样本 jsonl、Operya 五份文档（证据）、QuantFeatures 8k 样本 README/LICENSE、austin-starks LICENSE_DATA/METHODOLOGY。A 级新源本轮为 0（dfjmax A- 已全量下载）；无 red licence 数据入仓。

## 阻塞/待办
- QuantFeatures 8k 全量/样本均 gated-manual：如需评估，须 FongFong 决定是否以机构身份提交 gated 申请或邮件询商用 licence（本轮未提交任何信息）。
- 国会交易 §13107(c) 法务标记建议同步到 ZipLime congress-trading 的使用口径（信号研究是否属「commercial purpose」需法务定性后再决定是否继续用该源）。
