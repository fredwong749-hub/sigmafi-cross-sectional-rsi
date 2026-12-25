# 数据狩猎第三轮 survey-hunt3（2026-12-25）

聚焦前两轮未深挖三类：①公司行动/股息 ex-date ②指数成分历史 ③EDGAR 8-K 结构化镜像。
样本入 `warehouse/raw/hunt3/`（manifest.json 带 sha256，合计 ~0.66MB）。登记见 data-catalog §15。
方法：三线并行子 agent 搜 HF/GitHub/全网，主线交叉核查 + 实下样本验 schema。

## 1. 公司行动 / 股息 ex-date —— 免费全集证伪，两个半程突破

**核心结论：免费 + licence 干净 + 美股全市场 + 分红 ex-date 全历史，不存在。**
最强反证来自已登记源 ZipLime/corporate-actions 本人 README：*"There are no ex-dates, record dates or pay dates here, and there is no free source for them"*（SEC 结构化 bulk 只有 numeric facts，date 型 XBRL facts 拿不到）。

| 源 | Licence | 覆盖/字段 | PIT | 分级 |
|---|---|---|---|---|
| **DoltHub post-no-preference/stocks**（与已登记 earnings 库是不同库） | CC BY-SA 4.0（ShareAlike，上游 feed 未披露） | ~16,000 symbols、2011–今含退市；`dividend(act_symbol, ex_date, amount)`、`split(act_symbol, ex_date, to_factor, for_factor)`；无 declaration/record/pay | Dolt 逐日 commit 可做 vintage 重构 = 弱 PIT；日更 | **B+** 免费层分红 ex_date 覆盖最广 |
| **QuantFeatures/us-stocks-quarterly**（HF） | 全量 Data Evaluation License（生产/再分发禁）；样本 Sample License（研究/评估，gated） | Russell 3000 逐季 2009Q–2026Q3；**splits 1,501 条带 ex_date**（自 8-K/6-K 文本抽取，带 accession 出处 + ex_date_basis）；dividends 只有 dps 金额无日期 | splits announced=首份 8-K filing 日，强 | **B**（全量）/ **A-**（样本作金标） |
| OHLC.io Corporate Actions API | 免费层再分发未核清 | 字段最全（ex/record/pay/declaration + announced_at + known_from/to），但 security master 2026-09 才建、退市股解析不了；免费层仅近 5 年/100 symbols/日 | 真 PIT 设计 | B（前向积累/抽查用，非 bulk） |
| slimissa/corporate-actions（GitHub） | 代码 Apache-2.0，数据无 licence 且 2,052/2,062 行源自 Yahoo 不穿透 | 仅 6–29 标的；99.5% 行 announcement:=ex_date 假 PIT | 假 | C+（只借 schema/validator） |

排除：tsfile/us-corporate-actions-tsfile = ZipLime 换格式衍生（自承 ex-date unknown，C）；Nasdaq Daily List 字段完美但付费 SFTP（拟 $3,500/mo，C 非免费）；NYSE 无免费历史文件；databasesample 为合成假数据（C）。
样本状态：DoltHub SQL 本机出口 0 字节（与前轮同病，manifest 记 failed_attempt，待快出口机一条 SQL/clone 补）；QuantFeatures 样本 gated 未下。
**可落地组合**：DoltHub stocks（分红 ex_date+金额）+ 自建 8-K 文本抽取管线（QuantFeatures 已证明 split ex-date 可抽，分红 declaration/record/pay 同在 8-K/press release 文本，是唯一 licence 干净自建路）。

## 2. 指数成分历史 —— indexkit 关掉 400/600+R2000 的 2019+ 段，Russell 1000/3000 免费仍无解

| 源 | Licence | 覆盖/PIT | 分级 |
|---|---|---|---|
| **kovagent/indexkit**（GitHub） | 代码 MIT/Apache-2.0，内嵌数据附上游 licence（fja05680 MIT 等） | **S&P 400/600、NDX、Dow、Russell 2000 自 2019-12，S&P 500 自 1996-01**；月度 parquet 快照，每行带 `source`；2019+ 季度 N-PORT（CUSIP+权重）、2026-09+ 日频 ETF 持仓；nightly 更新（2026-12-22 R2000 1,966 名） | **A-** 本轮最大发现（ETF 代理非官方成分，持仓 as-of 非变更事件） |
| **jmccarrell/n100tickers**（GitHub） | MIT | **Nasdaq-100 2003-01–2026-12**，变更事件流 + 任一日期查询，用当时 ticker（2010 返回 PCLN 非 BKNG），含退市；effective_date 口径；63 release 活跃 | **A-** NDX 明显优于已登记 louissll/unliftedq |
| yfiua/index-constituents | Apache-2.0 | SP500/NDX/Dow 月末快照自 2023-07，CSV/JSON 直链，月频自动 | B |
| unliftedq/index-constitution 增量 | MIT | 同作者已登记，但 **Dow30 区间史为新增量** | B+（部分新） |
| hanshof/sp500_constituents | MIT | SP500 1996 起，与 fja05680 同格式，早期有遗漏 | B（对账第三源） |
| **shardul0701/Russell-Survivorship-bias-data** | — | **已归档/废弃：作者自曝多段年份同一名单复制冒充（R2000 2004–2014 十一年 byte-identical），"do not use"** | **C 黑名单** |
| Siblis Research | 付费 $378 一次性 / $576/yr | 全球指数 PIT 名单+add/remove，含 Russell 3000；**公告日与生效日分开存**（唯一） | B+ 采购候选（Norgate 低价替代） |
| algoSeek US Index Components | 付费 | DJ/S&P/NDX/**Russell 1000/2000 自 2009-07**，日名单+changes 文件 | B 采购候选 |

样本已下：indexkit manifest.json + sp600-2024-03.parquet（31KB）+ rut-2024-03.parquet（88KB，strings 验 source=sec_nport）；n100 2024 年 YAML + LICENSE。
仍缺：Russell 1000/3000 免费可信集不存在；S&P 400/600 与 R2000 的 2019 前历史免费仍空白（只能 IWM/IJH/IJR Wayback 类推或付费）。

## 3. EDGAR 8-K 结构化镜像 —— ZipLime 仍是历史主源，新源只补前向与对账

| 源 | Licence | 覆盖/时间戳 | 分级 |
|---|---|---|---|
| **CyberMax-tools/eventwren-sec-8k-events**（HF） | **CC0-1.0** | 8-K/8-K/A **滚动最近 20 营业日**，item 级一行一 item（源自 SEC header），`accepted_at` ET 秒级 + `filed_at` 分列，CIK/ticker/SIC；周频刷新 | **B+**（前向增量 A 级，历史回填无用，须自存积累） |
| **iangow/sec_submissions**（GitHub Releases） | 未明示（入库前须核） | submissions bulk 全量全 form parquet；`acceptanceDateTime` + provenance 三列（直证/推断/未解明标）——与 ZipLime 同一时区陷阱的独立解法 | **A-**（唯一可与 ZipLime 逐行交叉对账的独立全量源；样本大小未公布未下） |
| relia-ai/us-8k-filings（HF） | 未标注（商用风险） | 8-K 全文 499 大公司，2024–2026 共 18,727 篇 JSONL，每行 `accepted` UTC 秒级 | B |
| reapxdev/sec-edgar-scraper（HF） | 未标注 | 22 种 form，`acceptanceDateTime` 原始 Z 字段**时区未校正须按 ET 重解** | B- |
| 0xlean/sec-8k-event-alpha（HF） | other（代码 MIT，正文不分发） | 仅 104 ticker，2019–2026，`acceptance_datetime_et` + 因果 first-of-day 标记细 | B-（窄 universe 金标） |

排除：tsfile/sec-8k-events-tsfile = ZipLime 换 TsFile 格式衍生；starlingquant benchmark = 120 行合成造数玩具；kapilrao/SEC-EDGAR 8.06M 篇体量大但无 acceptance 字段证据（C，验 schema 后可升 B）；SEFD-v1 CC BY-NC-SA 非商用 + 无 acceptance 证据（C）。
样本已下：eventwren events.parquet（265KB）+ filings.parquet（210KB），strings 验 `accepted_at`/`item`/`item_title` 列在位。

## 总评
- 真新 A/B 级：indexkit（A-）、jmccarrell n100（A-）、iangow sec_submissions（A-，licence 待核）、DoltHub stocks（B+）、Eventwren（B+）、QuantFeatures（B/A- 金标）。
- 三类各有一条被证伪的幻想：分红 ex-date 免费全集、Russell 1000/3000 免费历史、EDGAR 历史镜像超越 ZipLime——均不存在，缺口转为自建/前向积累/付费候选，与 §14 免费路线结论一致。
