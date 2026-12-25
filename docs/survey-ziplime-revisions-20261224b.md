# ZipLime revision 对账 — 2026-12-24 20:33 CST 轮（Line A 只读侦察，续 survey-ziplime-revisions-20261224.md）

检查时间：2026-12-25T02:35Z（= 2026-12-24 20:35 CST, America/Mexico_City），与本轮 scheduled_for 2026-12-24 20:33 CST 对齐。
方法：HF 官方 API 只读——`https://huggingface.co/api/datasets?author=ZipLime&limit=1000&full=true` 取全家族清单，再逐集 `https://huggingface.co/api/datasets/ZipLime/<name>` 取 head `sha` / `lastModified` / `siblings` 文件数 / `usedStorage` / `cardData.license`。未下载任何数据文件（无 GB 级下载）。

## 结论速览

- **核心四集：无新 revision。** 4/4 head sha 与本地 pin 及上一轮（survey-ziplime-revisions-20261224.md，2026-12-25 ~00:36 UTC 抓取）记录完全一致，`lastModified` 亦未变。
- **家族总数：17 集**（author API 实数），全部已在 data-catalog.md 或 survey-hf-structured.md 中出现——**本轮无此前未知的 ZipLime 新数据集**。
- 其余 13 集此前在 catalog 中无 pin 基线（多为「待下载 / 待评估」），本轮首次逐集登记 head sha 作为后续轮次的对账基线；因此对这 13 集只能陈述当前 head 状态，不能断言「自上一轮以来未变」。
- Licence：16/17 为 apache-2.0；唯一例外 ZipLime/congress-trading 为 cc0-1.0。ZipLime/us-short-interest 名为 short interest，实为「licensing audit and adapters (no data published)」，`usedStorage` 仅 175,390 B、无数据——与 survey-hf-structured.md 既有定性一致，不应当作 borrow/short 数据源。

## 1. 核心四集 pin 对账（API 证据）

| 数据集 | 本地 pin（已知前缀） | HF head sha（本轮 API） | lastModified（本轮 API） | 与上一轮比 | siblings（文件数） | usedStorage |
|---|---|---|---|---|---:|---:|
| ZipLime/company-fundamentals | 33eee0de | `33eee0dea4d236454a3f726bb3e90f37249c5747` | 2026-12-21T07:15:12.000Z | **未变**（sha + lastModified 均同上一轮） | 1,646 | 24,760,191,217 B（~24.76 GB） |
| ZipLime/security-master | 3b922e65 | `3b922e657fe5140cf1de7a735a863276862d9c11` | 2026-12-21T07:44:03.000Z | **未变** | 35 | 1,315,491,716 B（~1.32 GB） |
| ZipLime/institutional-portfolio-13f | ffac5124 | `ffac5124552d3b8bfe4ea2e88199f609dfd60483` | 2026-12-24T09:18:22.000Z | **未变** | 395 | 189,299,977,349 B（~189.30 GB，API usedStorage 口径，含远端存储累计，非本地副本大小） |
| ZipLime/insider-trading | 56fc3c1d | `56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f` | 2026-12-24T06:58:23.000Z | **未变** | 2,893 | 9,535,675,231 B（~9.54 GB） |

注：fundamentals 文件数 1,646、insider 2,893、security-master 35、13F 395 与上一轮完整性纠错后的远端全量对账数一致，侧面印证 head 未动。**结论：四集均无需 pin 升级、无需对账重下。**

## 2. 其余 ZipLime 数据集（本轮基线登记，13 集）

| 数据集 | HF head sha | lastModified | Licence | siblings | usedStorage | catalog 现状 |
|---|---|---|---|---:|---:|---|
| ZipLime/sec-8k-events | `a300b760e774c827bd1a90c697dfbdb6d959e124` | 2026-12-24T23:08:41.000Z | apache-2.0 | 380 | 63,932,330,370 B（~63.93 GB） | §3 待下载（A） |
| ZipLime/corporate-actions | `e812acec0079f078cfa1dd9658aaa4e36d335c13` | 2026-12-21T08:11:23.000Z | apache-2.0 | 29 | 238,198,323 B（~0.24 GB） | §2 待下载（A-） |
| ZipLime/earnings-calendar | `dbd80c6b9cbb445d1c4ea2aec0524e412cfb727b` | 2026-12-21T09:14:52.000Z | apache-2.0 | 41 | 1,997,515,989 B（~2.00 GB） | §2 待下载（A） |
| ZipLime/insider-sale-notices | `35e4216fc48404ae5120c601c3ced7b38f78f039` | 2026-12-24T06:36:00.000Z | apache-2.0 | 432 | 2,043,737,263 B（~2.04 GB） | §3 待下载（A，Form 144） |
| ZipLime/fund-holdings-nport | `4a786a11c33d28e5f9f7ca17736a29a8cd42c12e` | 2026-12-21T08:42:56.000Z | apache-2.0 | 319 | 22,681,350,005 B（~22.68 GB） | §3 待下载（A-） |
| ZipLime/us-government-contracts | `3f38ec7b70e01167e7e808011314c4d9255ef502` | 2026-12-24T11:09:39.000Z | apache-2.0 | 129 | 130,052,543,335 B（~130.05 GB，API usedStorage 口径） | §11 待下载直接接入（A） |
| ZipLime/industry-classification | `2554deacee45e999754dcd9e701a6fbad50dead8` | 2026-12-21T09:41:01.000Z | apache-2.0 | 35 | 115,254,358 B（~0.12 GB） | §2 待下载（A-） |
| ZipLime/congress-trading | `605fb3ceffd678e48fbccfdb7bfe01f9e367aa5c` | 2026-12-24T09:25:24.000Z | **cc0-1.0** | 122 | 1,496,998,421 B（~1.50 GB） | §3「其余 6 集」待评估（A-） |
| ZipLime/us-economic-events | `23b62b55d8c5a47e86155f05dca07eb724ac42dd` | 2026-12-24T15:40:12.000Z | apache-2.0 | 94 | 122,517,926 B（~0.12 GB） | §3「其余 6 集」待评估 |
| ZipLime/commitments-of-traders | `f277ec25cd3b6f2fb3b38265a2602a745c2d4cfd` | 2026-12-22T14:31:12.000Z | apache-2.0 | 48 | 1,481,548,492 B（~1.48 GB） | §3「其余 6 集」待评估（COT） |
| ZipLime/fomc-events | `9be2998d95e5ce0f179cc69bd576edd9ca0d8f65` | 2026-12-24T23:51:56.000Z | apache-2.0 | 72 | 298,305,719 B（~0.30 GB） | §3「其余 6 集」待评估（FOMC） |
| ZipLime/us-treasury-events | `8a3662e362f2e8a8c079f205cfb6170496749574` | 2026-12-24T23:30:43.000Z | apache-2.0 | 66 | 1,651,512,338 B（~1.65 GB） | §3「其余 6 集」待评估（国债） |
| ZipLime/us-short-interest | `c9e84b0e29d4f04f71836c245b18604f1f05655e` | 2026-12-21T12:00:32.000Z | apache-2.0 | 34 | 175,390 B（~0.0002 GB） | survey-hf-structured 已定性：**不含数据**，仅 FINRA/交易所条款审计 + adapters |

观察（不作变更断言，因无旧基线）：
- 13 集中 7 集 lastModified 落在 2026-12-24（sec-8k-events 23:08Z、us-treasury-events 23:30Z、fomc-events 23:51Z、us-economic-events 15:40Z、us-government-contracts 11:09Z、congress-trading 09:25Z、insider-sale-notices 06:36Z），与 ZipLime 每日重建节奏一致；这些时间戳全部早于本轮检查时刻 2026-12-25T02:35Z，其中最晚的 fomc-events（23:51Z）亦早于上一轮四集检查时刻（~00:36Z），只是上一轮未覆盖该集。
- usedStorage 提醒：us-government-contracts API 报 ~130.05 GB、sec-8k-events ~63.93 GB，远超「小文件」量级——后续若决定下载，须按 GB 级处理（只同步 manifest 的既有纪律），本轮未下载。

## 3. 计数汇总

- ZipLime 家族总数（author API）：**17**
- 已 pin 核心集核验：**4/4 无新 revision**（sha 与 lastModified 双一致）
- 其余登记：**13**（本轮建立 sha 基线）
- 此前未知的新数据集：**0**
- Licence：apache-2.0 ×16，cc0-1.0 ×1（congress-trading）
- 本轮下载：**0 字节数据文件**（仅 API 元数据）

## 抓取来源

- https://huggingface.co/api/datasets?author=ZipLime&limit=1000&full=true
- https://huggingface.co/api/datasets/ZipLime/{company-fundamentals,security-master,institutional-portfolio-13f,insider-trading,sec-8k-events,corporate-actions,earnings-calendar,insider-sale-notices,fund-holdings-nport,us-government-contracts,industry-classification,congress-trading,us-economic-events,commitments-of-traders,fomc-events,us-short-interest,us-treasury-events}

全部 18 个 API 请求均成功，无失败项。本地对照文件：`data-catalog.md`、`LOOP-STATE.md`、`survey-ziplime-revisions-20261224.md`、`survey-hf-structured.md`。
