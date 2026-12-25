# Hunt3 follow-through verification（2026-12-25，A2）

对 survey-hunt3.md 四个重点源做样本复验 + 仓库元数据核查（README / git ls-remote / atom feed / raw 文件）。
未做全量 clone；样本已齐，未新增下载，`warehouse/raw/hunt3/manifest.json` 无需变更。
GitHub REST API 本轮被 rate-limit，改用 raw.githubusercontent、git ls-remote 与 commits atom feed 核查（结果一致、可复现）。

## 0. 已有样本盘点（warehouse/raw/hunt3/，sha256 全部与 manifest.json 一致 ✓）

| 文件 | Bytes | 行数/内容 | 日期范围（实测） |
|---|---|---|---|
| eventwren/events.parquet | 264,841 | 9,462 行；列含 accession_number, filed_at, accepted_at, item, item_title, cik, ticker, sic | filed_at 2026-11-20 → 2026-12-18（20 个营业日）；accepted_at 秒级 ET |
| eventwren/filings.parquet | 210,193 | 4,277 行；一 filing 一行，items/item_count/has_material_item/is_earnings/is_exec_change | 同上 2026-11-20 → 2026-12-18 |
| indexkit/manifest.json | 61,850 | 上游 data/manifest.json 副本：578 个 parquet 的 sha256（sp500 372 / ndx 57 / dji 56 / rut 31 / sp400 31 / sp600 31） | sp500 1996-01→2026-12；其余见 §1 |
| indexkit/sp600-2024-03.parquet | 31,498 | 592 行；as_of=2024-03-31 单日，source 全部 `sec_nport`，weight 合计 0.9567 | 2024-03-31 |
| indexkit/rut-2024-03.parquet | 87,638 | 1,855 行；as_of=2024-03-31，source 全部 `sec_nport`，weight 合计 0.9434 | 2024-03-31 |
| n100/n100-ticker-changes-2024.yaml | 1,506 | Jan-1 roster 101 只 + 7 个变更日（2024-03-18 … 2024-12-23），含 GRAL spin-off 特例注释 | 2024 全年 |
| n100/LICENSE | 1,078 | MIT 全文（© 2021–2025 Jeff McCarrell） | — |
| dolthub-stocks/ | 0 | 空目录：DoltHub SQL 出口 0 字节失败（manifest 已记 failed_attempt），未补 | — |

⚠️ indexkit 样本关键细节：N-PORT 行 **ticker 列全为 null（592/592、1855/1855）**，只有 CUSIP/LEI/name/weight/shares——入 PIT 面板前必须过 CUSIP→ticker 映射（可用 ZipLime/EDGAR company_tickers 桥接）；sp600 有 1 行 CUSIP=`000000000` 占位需 quarantine。行数 592/1,855 低于名义 600/2,000，是 ETF/N-PORT 代理口径（非官方成分），与 survey 的 A- 定级 caveat 一致。

## 1. kovagent/indexkit — ✅ 建议：全量下载（现在）

- **URL**：https://github.com/kovagent/indexkit （raw 数据：`raw.githubusercontent.com/kovagent/indexkit/main/data/{index}/{index}-YYYY-MM.parquet`，另有 jsDelivr 镜像/本地 cache 机制）
- **Licence**：代码 dual MIT / Apache-2.0（仓库根 LICENSE-MIT + LICENSE-APACHE，GitHub 识别 Apache-2.0；README License 节明示二选一）。内嵌数据上游 licence 随仓分发于 `data/licenses/`：fja05680/sp500 MIT、hanshof MIT、yfiua/index-constituents Apache-2.0；ETF 持仓/N-PORT 本身为 sponsor 公开文件 + SEC filings。**干净，可进生产。**
- **覆盖（README nightly 表，2026-12-25 实查）**：
  - S&P 500：1996-01 起，日频带权重自 2026-04，最新 2026-12-23（503 名）
  - S&P 400 / S&P 600 / Nasdaq-100 / Russell 2000：2019-12 起，日频带权重自 2026-09，最新 2026-12-23（400 / 603 / — / 1,966 名）、NDX 最新 2026-12-24（101 名）
  - Dow：2020-01 起，最新 2026-12-23（30 名）
  - 2019+ 季度段 = SEC N-PORT（CUSIP+权重，无 ticker）；日频段 = ETF sponsor 持仓文件（SPY/IVV、IJH/MDY、IJR/SPSM、QQQ/QQQM、DIA、IWM）
- **更新状态**：活跃。HEAD `50751b1998c2`，215 commits，最新 commit **2026-12-24T18:20:55Z**（nightly）；tags 至 v2.1.0（2026-09-24）。注意：上游两个日频 membership 源（fja05680/hanshof）README 注明 2026-01 起停更，indexkit 靠自抓 ETF 文件续命——日频段可信，早期 membership 段以之为准需对账。
- **样本验证**：见 §0，两 parquet schema/日期/source 与宣称一致，sha256 与上游 manifest 对应条目可对账。
- **推荐理由**：唯一免费关掉 S&P 400/600 + Russell 2000 2019+ 段的源，licence 干净、nightly 在跑、每文件有 sha256 manifest 便于增量同步。578 个月度 parquet 按 survey 口径为月文件制，适合按 manifest 逐文件拉取（raw 直链，非整仓 clone）+ 只同步新增月份。入库前置：CUSIP→ticker 映射层 + `ticker IS NULL` 显式处理。

## 2. jmccarrell/n100tickers — ✅ 建议：全量下载（现在，体量极小）

- **URL**：https://github.com/jmccarrell/n100tickers
- **Licence**：MIT（仓库 LICENSE + 本地样本副本双验，© 2021–2025 Jeff McCarrell）。**干净，可进生产。**
- **覆盖（README 实查）**：Nasdaq-100 **2003-01-01 → 至少 2026-12-21** 精确覆盖；变更事件流（effective_date 口径）+ 任一日期 `tickers_as_of()` 查询；用当时 ticker（2010 返回 PCLN 非 BKNG），含退市名。变更流锚定 BASELINE_DATE=2020-01-01 双向展开，事件不漂移。
- **更新状态**：非常活跃。HEAD `734e385d038`，304 commits，最新 commit **2026-12-24T21:27:05Z**；**63 个 release/tags**，最新 v2027.0.1（2026-12-24，含「match membership to Nasdaq start-of-day lists 2014–2026」修正 + CMCSK 补录）；v2027.0.0（2026-12-19）已含 2026-12 年度重构。CHANGELOG 显示 2026-11 逐年回补 2003–2005，覆盖声明是逐步验证出来的，非空 claim。
- **样本验证**：2024 YAML 实测 Jan-1 101 只、7 个变更日，与 Nasdaq 2024 实际变更（SPLK→LIN、SMCI 入替 WBA、年终 AXON/MSTR/PLTR 入、ILMN/MRNA/SMCI 出）吻合。
- **推荐理由**：NDX 历史明显优于已登记 louissll/unliftedq（后者无 2003– 起点与事件流）；数据即代码内 YAML/Python 包，体量 KB–MB 级，全量拉取成本可忽略；release 节奏跟 Nasdaq 公告（滞后数天至数周），适合版本钉住（pin v2027.0.1）+ 跟 release 增量。

## 3. CyberMax-tools/eventwren-sec-8k-events — 建议：前向积累（forward-only）

- **URL**：https://huggingface.co/datasets/CyberMax-tools/eventwren-sec-8k-events
- **Licence**：**CC0-1.0**（HF API cardData 实查 `license: cc0-1.0`，tags 含 license:cc0-1.0）。**最干净，可进生产。**
- **覆盖**：8-K/8-K/A 滚动最近 20 营业日，item 级一行一 item；`accepted_at`（ET 秒级）与 `filed_at` 分列。HF 元数据：lastModified **2026-12-20T04:42Z**，数据集自述「last updated 2026-12-20」；另有 changes/notable 配置与 CSV 镜像。
- **样本验证**：events 9,462 行 / filings 4,277 行，实测窗口 2026-11-20→12-18（20 营业日 ✓），accepted_at 与 filed_at 分列 ✓，sha256 与 manifest 一致 ✓。
- **推荐理由**：滚动窗口决定了它**没有历史回填价值**（晚抓即永久丢失旧窗口），但正因 CC0 + 秒级 accepted_at，值得立刻纳入周频前向抓取、本地逐期存档积累，与 ZipLime 8-K 做独立对账。不要指望它替代历史主源。

## 4. iangow/sec_submissions — 建议：暂缓全量，先小样对账（forward/对账候选）

- **URL**：https://github.com/iangow/sec_submissions （数据经其 GitHub Releases 分发，`sec-submissions fetch-reference [--version 2026-09-30 --companions]` 拉取，带 checksum 校验）
- **Licence**：**MIT**（仓库根 LICENSE 实查，© 2026 Ian D. Gow；survey 时「未明示」本轮已核清——代码 MIT；数据本身源自 SEC submissions bulk，公共领域源，但发行物 licence 未单独声明，入库登记时注记此点）。
- **覆盖**：SEC submissions 全量全 form parquet；acceptance timestamp 时区感知 + provenance（直证/推断/未解明标）——与 ZipLime 同一时区陷阱的独立解法。可钉版本快照（如 2026-09-30）。
- **更新状态**：**弱**。仓库 2026-10-01 才建、仅 7 commits、最新 commit **2026-10-26T20:20:11Z**（近两月无新 commit），GitHub Releases 页为空 feed（0 releases 与仓库页一致）——「audited data release」的实际分发节奏未被证实，README 自述 under active development / 未上 PyPI。
- **样本验证**：无本地样本（survey 未下，本轮按纪律未拉全量）；样本大小官方未公布。
- **推荐理由**：方法论（timestamp provenance 三态）是唯一能与 ZipLime 逐行交叉对账的独立源，值得保留；但项目太新、分发未证实，**不做全量下载**。下一步仅：用其 CLI 拉一个钉版 reference 小样，抽 8-K 子集与 ZipLime 逐行比 acceptanceDateTime，出对账报告后再定级。在此之前定级维持 A-（潜力）/ 暂缓（执行）。

## 汇总

| 源 | Licence | 覆盖核实 | 最后更新（实查） | 样本 | 推荐 |
|---|---|---|---|---|---|
| kovagent/indexkit | MIT/Apache-2.0 + 上游 MIT/Apache | SP500 1996-01→2026-12-23；400/600/NDX/R2000 2019-12→2026-12-23/24 | commit 2026-12-24（nightly） | ✓ 592 + 1,855 行，N-PORT 无 ticker | **全量下载（按 manifest 逐文件）** |
| jmccarrell/n100tickers | MIT | NDX 2003-01-01→2026-12-21+，事件流+当时 ticker | commit/release 2026-12-24（v2027.0.1，63 releases） | ✓ 2024 年 101 只 + 7 变更日 | **全量下载（pin 版本）** |
| CyberMax Eventwren 8-K | CC0-1.0 | 滚动 20 营业日，实测 2026-11-20→12-18 | HF 2026-12-20 | ✓ 9,462 + 4,277 行 | **前向积累（周频抓取存档）** |
| iangow/sec_submissions | MIT（代码）；数据发行 licence 未单独声明 | 全 form submissions + timestamp provenance（声明，未实测） | commit 2026-10-26；0 releases | ✗ 无样本 | **暂缓：先钉版小样对账 ZipLime** |

未决/风险：① indexkit 入库需 CUSIP→ticker 映射且 N-PORT 段 weight 合计 ~0.94–0.96（ETF 代理非全成分），universe 构建时须显式标注口径；② DoltHub stocks 样本仍缺（出口问题），不在本轮范围；③ iangow 数据发行物的再分发 licence 表述缺失，对账小样仅内部使用、不外发。
