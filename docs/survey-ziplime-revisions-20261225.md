# ZipLime 四集 revision 复查 + FINRA 新期检查 — 2026-12-25 00:33 CST 轮

检查时间：2026-12-25T06:35–06:38Z（= 2026-12-25 00:35–00:38 CST, America/Mexico_City）。
任务背景：补上轮（2026-12-24 22:33）缺口——该轮 fundamentals / insider / security-master 三集 pin 与 HF head 一致，但 13F 集查询遇 Hugging Face 429 限流未核实。本轮逐集用 HF 官方 API 复查四集，并检查 FINRA short interest 是否有比 warehouse 已入库更新的 settlement 期次。
方法：`GET https://huggingface.co/api/datasets/ZipLime/<name>` 取 head `sha` / `lastModified` / `siblings` 数，与 `repo/configs/ziplime_pins.yaml` 的 pin 对比。FINRA 只做官方 CDN 存在性探查（HEAD / Range GET），未下载大文件。

## 1. ZipLime 核心四集 pin 对账

| 数据集 | Pin revision（ziplime_pins.yaml） | HF head sha（本轮 API） | lastModified（本轮 API） | siblings | 结论 |
|---|---|---|---:|---:|---|
| ZipLime/company-fundamentals | `33eee0dea4d236454a3f726bb3e90f37249c5747` | `33eee0dea4d236454a3f726bb3e90f37249c5747` | 2026-12-21T07:15:12.000Z | 1,646 | **一致，无新 revision**（注：首查一次网络失败 HTTP 000，等待 60 秒后重试成功，HTTP 200；非 429） |
| ZipLime/security-master | `3b922e657fe5140cf1de7a735a863276862d9c11` | `3b922e657fe5140cf1de7a735a863276862d9c11` | 2026-12-21T07:44:03.000Z | 35 | **一致，无新 revision** |
| ZipLime/institutional-portfolio-13f | `ffac5124552d3b8bfe4ea2e88199f609dfd60483` | `ffac5124552d3b8bfe4ea2e88199f609dfd60483` | 2026-12-24T09:18:22.000Z | 395 | **一致，无新 revision —— 上轮 429 未核实缺口已补上**：本轮 HTTP 200 成功取得 head，sha 与 pin 完全相同 |
| ZipLime/insider-trading | `56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f` | `56fc3c1d2fc02eda5803ca0c5ce035ebded5e60f` | 2026-12-24T06:58:23.000Z | 2,893 | **一致，无新 revision** |

结论：**四集 4/4 全部核实完毕，head sha 与 lastModified 均与 pin 一致，无需 pin 升级、无需对账重下。** 本轮未遇 429（仅 company-fundamentals 首查一次连接失败 HTTP 000，按纪律等 60 秒重试一次即成功）。

注：siblings 数为 HF API 口径的远端全量文件数（fundamentals 1,646、insider 2,893），与 pins.yaml 中 `files` 字段（本地 parquet 子集口径）不同，属既有口径差异，非异常；与 survey-ziplime-revisions-20261224b.md 的远端计数一致。

## 2. FINRA short interest 新期检查

- Warehouse 已入库：settlement **2026-11-30**，2026-12-24 抓取，22,555 行（`warehouse/reports/finra_short_interest.json`；raw 文件 `warehouse/raw/finra/finra_short_interest_settlement-20261130_fetched-20261224.csv`，2,744,549 B，manifest sha256 `531ab16e…a4fa6138`）。
- 下一期按 FINRA 发布日程（settlement 2026-12-15，会员 12-17 前申报，**定于 2026-12-24 发布**，第 7 个工作日规则；日程经 FINRA 官方 Equity Short Interest Data 页确认其按 Short Interest Reporting Dates 发布，多个二手源一致复述 12-15→12-24 的对应关系）。
- 官方 CDN 探查（2026-12-25T06:37Z）：`https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv`
  - HEAD → HTTP 403；Range GET（bytes 0-200）→ HTTP 403，S3 `AccessDenied`。
  - 对照组同法请求已入库的 `shrt20261130.csv` → HTTP 206 且返回正常数据头，证明探查方法与 CDN 路径无误。
  - **结论：settlement 2026-12-15 期次虽已到预定发布日（2026-12-24），但截至本轮检查时刻文件尚未在 FINRA 官方 CDN 上可下载**（403 AccessDenied = 对象未公开）。可能为发布时间点/假日（12-25 为美国联邦假日）导致的延迟，本轮不下定论、不反复刷探。
- 本轮动作：**未下载任何 FINRA 文件**（新期文件尚不存在，无从下载）；下一轮（或 12-26 后）应优先复探 `shrt20261215.csv`，出现后按既有 `repo/src/data/finra_snapshot.py` 流程入库（预计 ~2.7 MB，远低于 50 MB 阈值）并写 manifest。

## 3. 汇总

- ZipLime 四集：**4/4 一致，无新 revision**；13F 上轮缺口已补实。
- FINRA：**有更新期次预期（settlement 2026-12-15，定于 2026-12-24 发布）但官方文件尚未上线**，warehouse 最新仍为 2026-11-30 期；待下轮复探。
- 本轮下载：0 字节（仅 API 元数据与 CDN 探查）。未动 Dropbox、未 push GitHub、未改 LOOP-STATE.md。

## 来源

- https://huggingface.co/api/datasets/ZipLime/company-fundamentals
- https://huggingface.co/api/datasets/ZipLime/security-master
- https://huggingface.co/api/datasets/ZipLime/institutional-portfolio-13f
- https://huggingface.co/api/datasets/ZipLime/insider-trading
- https://cdn.finra.org/equity/otcmarket/biweekly/shrt20261215.csv（403）/ shrt20261130.csv（206，对照）
- https://www.finra.org/finra-data/browse-catalog/equity-short-interest-data（发布机制确认）
- 本地对照：`repo/configs/ziplime_pins.yaml`、`survey-ziplime-revisions-20261224b.md`、`warehouse/reports/finra_short_interest.json`、`warehouse/raw/finra/manifest.jsonl`
