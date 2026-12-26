# bt_daily_sync 联调 + Tier A P1 全量回填报告（2026-12-26）

> internal — 不进 Dropbox 公开目录、不外发。
> 连接：`ssh -F ~/.ssh/config -o BatchMode=yes sigmafi-ai '<命令>'`（三跳），文件传输走同 config 的 scp。
> 输入：`bt-verification-20261226.md`（4 处签名差异）、`repo/src/data/bt_daily_sync/README.md` 联调清单、`bt-dropbox-migration-plan.md` Tier A P1。

## 1. 代码修复（repo/src/data/bt_daily_sync/）

### 1.1 任务指定的 4 处签名差异（以验证报告为准，动手前已在容器逐项复核）

| # | 问题 | 修法 | 落点 |
|---|---|---|---|
| 1 | features 的 `reader="features.table"` 不存在，15 表全 skipped | 改 `reader="features.read"`，每表 `kwargs={"ids": [表名]}`；`features.read` 接受表 id 并返回全表特征（容器实测）。适配器传 `symbols=None` 全人口导出——factor/session 键的表（factor_returns/factor_cov/calendar）传 symbols 会直接 ValueError（实测） | config.py + bt_export.resolve_reader 适配器 |
| 2 | `load_universe` 默认拿到 optionable top500（500 行、按合约数） | 显式 `reference.universe("all_common", trade_date, as_of=)`（实测 2026-12-17 = 5,581 行）。同一 bug 也存在于 universe 数据集本身的导出路径（通用适配器会把 symbols 列表当 name 传），一并加 `reference.universe` 适配器 | bt_export.load_universe + resolve_reader 适配器 |
| 3 | `reference.security_master` 不存在 | 改 `reader="reference.securities"`；适配器 `securities(None, as_of=)` 取全 master 快照（实测 2026-12-26 as_of：68,083 行 × 22 列） | config.py + bt_export.resolve_reader 适配器 |
| 4 | short_interest 无 reader | 补 `reader="fundamentals.short_interest"`（实测签名一致，通用适配器可直调） | config.py |

附带（验证报告结论回写）：`labels.forward` 平台无此产品（SDK 无 labels 模块、catalog 无命中）——spec 保留占位、无 reader、导出记 `skipped:no-reader`，notes 已改注「label 用 panel total-return bar 自建（含股息+退市收益）」。

附带（台账对账）：config 的 FEATURE_TABLES 名单只有 14 张、注释写 15——对容器 features 注册表（`features.spec.Spec().tables`）逐项核对，缺的是 `equity_risk.factor_cov_1d`，已补齐为真 15 张。

### 1.2 联调中实测发现并修复的另外 2 处 bug

5. **load_universe 的 polars `.tolist()` bug**：SDK 返回 polars 帧，Series 只有 `to_list()`；原代码 `.tolist()` 抛 AttributeError 被 fallback 吞掉返回 `[]`，导致 panel/corpact 拿到空名单返回 0 行（联调第一天 panel `no-new-data` 实锤）。改兼容 `to_list`/`tolist` 双写法，并补 polars 形回归测试。
6. **panel 全名单 DataMissing**：`equity.bars` 传 5,574 名名单时，当日无 bar 的名字（实测 CSTE/LVWR）触发默认 `missing='raise'` 整批失败；且名单口径会把 panel 缩到 common 股。改 panel 专用适配器 `symbols=None` 读平台发布的全 panel（2026-12-23 = 14,436 行，与平台 judged 计数精确一致），spec kwargs 补 `missing="skip"`（Tier B 分钟 spec 同步补）。

### 1.3 支撑回填的 2 处改进（bt_export）

7. **manifest 合并**：`run_one_day` 写 manifest 前与已有 manifest 合并（本次运行的数据集条目替换、其余保留）。此前子集重跑会整表覆盖（联调中实测：5 集重跑把 2026-12-23 的完整 manifest 冲成 5 条），features 补跑也依赖此合并。
8. **`--asof-override`**：回填专用，给指定 reader（默认 `features.read`）改用固定 as_of，并在每条受影响 manifest 条目的 note 里标注 `as_of override: <ts>`。原因见 §3.2。

测试：全仓 pytest **68/68 全绿**（原 57 + 新增 11：features/universe/securities/panel 适配器、polars load_universe 回归、15 表名单、labels 无 reader、manifest 合并、as_of override 标注等）。

## 2. 联调证据（最近 5 个交易日 P1 全集）

范围：2026-12-18、12-21、12-22、12-23、12-24 五个交易日 × P1 全集 21 个数据集（19 有 reader + corpaction.payments/labels.forward 无 reader），容器侧 `bt_export.py --date <D> --datasets <P1>`。

- 每天结果一致：**19 ok + 2 skipped:no-reader**（payments 无 reader、labels 产品不存在），0 error。
- 2026-12-23 逐集行数（as_of=2026-12-24T13:00Z）：panel **14,436**（= 平台 judged panel 计数）、universe:stocks 5,574、security_master 68,071、corpaction.events 14、features 15 表全 ok（liquidity_1d 14,438 / spread_1d 13,371 / effective_spread_1d 11,689 / market vol·factor 各 7,212 / exposures·specific 各 2,995 / core 四表各 332 / option_surface 552 / factor_returns·factor_cov 各 18 / calendar·index_vol 各 1）；单日合计 149,593 行 / 6,872,152 字节。
- 幂等：同日重跑返回全 `cached`（sha 不变跳过）；`--force` 重跑字节数与首跑逐字节一致（6,872,152）。
- as_of 行为（clock 前后对照）：`equity_risk.exposures_1d` session 2026-12-17（clock T+1d 03:45 ET）——as_of=2026-12-17T20:00Z（clock 前）→ **0 行**；as_of=2026-12-18T13:00Z（导出 pin）→ 1 行；as_of=2026-12-26 → 同 1 行（该单元格无事后重述）。
- 拉回与校验：5 天目录 scp 回本地 `warehouse/raw/sigmafi-bt/`（33MB），用仓库 `manifest.verify_manifest` 逐文件验 size+sha256：**5 天 × 19 文件全过，problems=0**。

## 3. Tier A P1 全量回填（2018-01-02 → 2026-12-24）

### 3.1 执行方式

- bt 侧按年 9 进程并行跑 `bt_export.py --backfill-start/--backfill-end`（P1 全集，工作日迭代，含节假日——节假日记 no-new-data/error，见 §4），随后 features 专项补跑一轮（§3.2）。bt 侧产出 `/scratch/out/bt-sync/<date>/`（每交易日一目录 + manifest.json）。
- 拉回：按年打 tar（9 个，共 8,456,064,000 字节量级，逐个 sha256 与 bt 侧 `bt-sync-tars.sha256` 对账）→ scp（实测流式 ~2.2MB/s）→ 本地解包至 `warehouse/raw/sigmafi-bt/<date>/`。
- 总量：**2,343 个日 manifest、ok+cached 条目合计约 1.9 亿行、约 7.9GB parquet**（逐集明细见 §3.3）。internal 数据，未进 Dropbox。

### 3.2 ⚠️ 重要发现：历史 features 的 as_of 口径（PIT 注意）

主回填用导出 pin `as_of = D+1 13:00 UTC` 时，历史 features 大面积 `no-new-data`。逐表实测（session 2018-06-25）：

- `equity_core.liquidity_1d` / `equity_market.vol_1d`：known_at = **D+1 15:00 UTC**，比 13:00 pin 晚 2 小时——数据在、只是 pin 太早；
- `equity_risk.exposures_1d`：该 session 全部行 known_at = **2026-12-21**（整表近期重建过），2018 年的原始 vintage 已不可由 as_of 恢复；
- `option_surface.surface_1d`：known_at D+1 12:00 UTC，pin 内可读，主回填直接成功；
- panel / universe / corpact / security_master：known_at 均在 pin 内，主回填正常。

处理：features 15 表单独补跑一轮，`--asof-override 2026-12-26T13:00:00+00:00`（仅 features.read），manifest 条目逐条标注 override。**口径声明：本次回填的历史 features 是「截至 2026-12-26 的最新 vintage」，不是 D+1 vintage；其中 exposures 历史段是 2026-12-21 重建版。** 评估器/回测使用这批 features 时须按此口径记账（建议在 release pinning 里把 features 回填批次单独标 vintage=2026-12-26-backfill）。每日增量（前向）不受影响：近月 features 的真实 clock 在 D+1 13:00 pin 内（联调 5 天实测全 ok），前向同步继续用 pin、vintage 干净。

### 3.3 逐集回填结果（bt 侧 manifest 聚合，ok+cached 与磁盘文件数逐集一致）

| 数据集 | ok 天数 | 行数 | 字节 | 日期范围 | 备注 |
|---|---:|---:|---:|---|---|
| equity.bars_1d:panel | 2,258 | 22,549,456 | 544,348,557 | 2018-01-02..2026-12-24 | 85 天 no-new-data = 节假日 |
| reference.universe:stocks | 2,256 | 12,090,345 | 186,086,274 | 2018-01-02..2026-12-24 | 87 条节假日 LookupError（"no session"，预期内） |
| reference.security_master | 2,343 | 92,917,737 | 2,945,386,588 | 2018-01-02..2026-12-24 | 每日全快照（含节假日，as_of 快照语义） |
| corpaction.events | 2,222 | 17,485 | 11,437,807 | 2018-01-02..2026-12-24 | 121 天无事件 |
| equity_market.vol_1d | 2,258 | 21,043,329 | 1,406,369,353 | 2018-01-02..2026-12-24 | override 补跑 |
| equity_market.factor_1d | 2,258 | 20,958,120 | 1,516,802,168 | 同上 | override 补跑 |
| equity_risk.exposures_1d | 2,258 | 6,769,706 | 649,176,054 | 同上 | override；历史段为 2026-12-21 重建 vintage |
| equity_risk.specific_1d | 2,258 | 6,731,419 | 211,662,656 | 同上 | override 补跑 |
| equity_risk.factor_returns_1d | 2,258 | 40,644 | 8,477,649 | 同上 | override 补跑 |
| equity_risk.factor_cov_1d | 2,258 | 40,644 | 23,789,412 | 同上 | override 补跑（本次新增第 15 表） |
| equity_core.liquidity_1d | 2,258 | 5,546,778 | 182,854,763 | 同上 | override 补跑 |
| option_surface.surface_1d | 2,258 | 1,290,072 | 119,501,167 | 同上 | 主回填直通（clock 在 pin 内） |
| calendar.market_1d | 2,258 | 2,258 | 8,949,929 | 同上 | |
| index_vol.market_vol_1d | 2,258 | 2,258 | 5,087,913 | 同上 | |
| equity_core.vol_1d | 288 | 96,372 | 7,172,477 | 2025-11-03..2026-12-24 | 平台 core 人口本身始于 2025-11-03（override 后仍无更早数据，非导出问题） |
| equity_core.factor_1d | 288 | 96,346 | 6,885,110 | 2025-11-03..2026-12-24 | 同上 |
| equity_core.liquidity_mini_1d | 288 | 96,375 | 3,349,481 | 2025-11-03..2026-12-24 | 同上 |
| equity_core.spread_1d | 246 | 3,161,775 | 430,062,395 | 2026-01-02..2026-12-24 | 平台始于 2026-01-02 |
| equity_core.effective_spread_1d | 246 | 2,775,723 | 140,623,301 | 2026-01-02..2026-12-24 | 平台始于 2026-01-02 |
| corpaction.payments | 0 | — | — | — | 无 reader（待联调确认 SDK 入口），每日 skipped:no-reader |
| labels.forward | 0 | — | — | — | 平台无此产品，label 自建（不在本同步内） |

本地校验：见 §3.4（拉回后逐日 manifest 全量验 sha256）。

### 3.4 本地落盘与校验（断点：2024–2026 三年待拉）

- **2018–2023 六年：已全部拉回并校验。** 6 个年 tar 的 sha256 与 bt 侧 `bt-sync-tars.sha256` 逐个一致（2018 c1434fec…、2019 f2767e16…、2020 0e19e0db…、2021 279a4cbb…、2022 3f462f8d…、2023 5d61ffce…），解包至 `warehouse/raw/sigmafi-bt/<date>/` 后逐日 manifest 全量校验（ok+cached 条目逐文件 size+sha256）：**1,569 个日 manifest（含 2026-12-18..24 联调 5 天）、21,249 个文件、110,606,232 行、4,736,264,644 字节，problems=0**。
- **2024 / 2025 / 2026 三年：bt 侧已导出并打包，未拉回。** 断点原因：2026-12-26 19:24 CST 起三跳链路先整段中断约 10 分钟（banner exchange 超时，2024/2025/2026 首轮 scp 全失败），恢复后速率从 ~2.2MB/s 跌至 ~0.1MB/s，剩余 3.72GB 按此速率约 11 小时，本轮未拉完（2024 的部分 tar 已删、不留半成品）。bt 侧 tar 与日目录在 /scratch 只保留约 7 天（至约 2027-01-02），**续拉须赶在清理前**，命令见 §5；若过期，bt 侧按 §5 的重跑命令可全量重导（幂等）。
- bt 侧全量口径（§3.3 表）：2,343 个日 manifest、约 1.9 亿行、约 7.9GB；本地已落地部分为其中 2018–2023 + 联调 5 天。

## 4. 未决问题

1. **corpaction.payments reader 未确认**：SDK 里未找到对应入口（`events.corporate_actions` 只回 events 形），payments 仍 skipped:no-reader。股息现金流是自建 label（含股息 total return）的输入之一，需向平台确认入口或改由 events+panel 推导。
2. **历史 features vintage 口径**（§3.2）：回填 features = 2026-12-26 最新 vintage；exposures 历史段为 2026-12-21 重建版、原始 vintage 不可恢复。回测记账须单独标注；是否接受此口径做 Season-1 特征层，待 FongFong/Astra 定。
3. **equity_core 人口起点**：vol/factor/liquidity_mini 三表平台人口始于 2025-11-03、spread/effective_spread 始于 2026-01-02（override 后实测）——与 migration plan「features 15 表 2018 起」的假设不符，core 基础的历史截面特征实际只有 market/risk 两系可用。
4. **manifest 的 cached 语义**：重跑会把已 ok 条目改记 `cached`，`build_manifest` 的 totals 只计 ok——合并后的 manifest totals 会低估当天总量（条目本身 sha/rows/bytes 不变）。后续可在 manifest 层把 cached 视同 ok 计入 totals，本轮未改（避免动既有测试语义），校验脚本按 ok+cached 双计。
5. **回填按工作日迭代含节假日**：每节假日产生一个 manifest（panel 等记 no-new-data、universe 记 LookupError error、security_master 照常出快照），共 85–87 天。无害但吵；后续可接平台 calendar 只跑真交易日。
6. **security_master 每日全快照** 2.95GB 占回填总量约 37%——增量同步可改周频快照+变更事件，待定。
7. **cron 未注册**：按 README 纪律，回填验收后才注册每日增量 cron；且本地编排器 `local_orchestrator.py` 仍走 `access/bin/sf` 路线并含 Dropbox 上传段——本轮联调/回填走的是 ssh -F 直连 + scp、落本地 warehouse，未启用编排器。注册 cron 前需把编排器切到直连路线并关掉/改向 Dropbox 上传段（internal 纪律）。

## 5. 断点与续跑命令

回填主体已在 bt 侧全部完成并打包（`/scratch/out/bt-sync/bt-sync-<年>.tar` + `bt-sync-tars.sha256`，/scratch 7 天清理——**tar 与日目录在 bt 上只保留到约 2027-01-02**，本地拉回是唯一长期副本）。本地拉回进度：2018–2023 已完成并校验（§3.4）；**待续拉 = 2024（979,404,800 B，sha256 e759407c…）、2025（1,047,101,440 B，da7017db…）、2026（1,695,897,600 B，f7d0ce0b…）**。续跑：

```bash
# 续拉剩余三年（幂等：scp 覆盖同名 tar 后重新解包校验）
cd ~/workspace/sigmafi-cross-sectional/warehouse/raw/sigmafi-bt
for y in 2024 2025 2026; do
  scp -F ~/.ssh/config sigmafi-ai:/scratch/out/bt-sync/bt-sync-$y.tar . \
    && tar -xf bt-sync-$y.tar --strip-components=1 && echo "YEAR $y DONE"
done
sha256sum bt-sync-2024.tar bt-sync-2025.tar bt-sync-2026.tar  # 对上方 sha256

# 全量本地校验（ok+cached 逐文件 size+sha256）
cd ~/workspace/sigmafi-cross-sectional/repo && .venv/bin/python \
  ~/workspace/sigmafi-cross-sectional/verify_all_local.py \
  ~/workspace/sigmafi-cross-sectional/warehouse/raw/sigmafi-bt
# 期望终态：days=2343、problems=0

# bt 侧重跑某日 P1（幂等，cached 跳过；--force 全量重导）
ssh -F ~/.ssh/config -o BatchMode=yes sigmafi-ai \
  'cd /scratch && python jobs/bt_daily_sync/bt_export.py --date <YYYY-MM-DD> --datasets "<P1 名单>"'
```
