# CapIQ 全量下载 → Dropbox 报告（2026-12-26，进行中）

> internal — CapIQ 为 SigmaFi 平台内部数据，只进 Dropbox /SigmaFi-Data/capiq/，不进 GitHub/公开仓库（本报告只含元数据，不含数据本身）。

## 结论先行

- bt 上的 "CapIQ 全量" = 平台产品 `reference.company_snapshot`：Capital IQ company snapshot 导出（**导出日 2026-08-04，frozen**），物理副本在 bt 容器只读挂载 `/data/market-data/reference/capiq/`。
- 规模：**83 张 manifest 表 + 1 张附带表（co_hgic）= 84 个表目录，97.6 GB，12,873,208,668 行**。分组：ownership 27.4GB / transcripts 22.0GB / estimates 16.2GB / prices 11.0GB / estimate_revisions 10.2GB / key_developments 5.8GB / market_cap 2.7GB / events 1.7GB / identifiers 0.65GB / short_interest 0.04GB。
- **无财务报表**：该导出不含 income/balance/cashflow（平台 catalog 明示），基本面报表继续走 ZipLime/EDGAR——任务优先级"财务报表 > 预期"中财务一项在 CapIQ 侧不存在，预期（estimates）已排在巨表第一顺位。
- 盘点清单：[capiq-inventory-20261226.md](capiq-inventory-20261226.md)（逐表行数/字节/字段/日期范围）；本地探针行数与平台 sha256 manifest（2026-11-28 拷贝清单）83/83 一致。
- PIT：estimates/revisions 表带 fromdate/todate 版本区间（值生效→被替代的双时钟）；整批 vintage = 导出日 2026-08-04；导出读取走 bt 侧只读挂载原文件（write-once 副本），无 as_of 漂移问题。

## 传输管线（已跑通并在后台持续运行）

1. **拉回**：`warehouse/raw/sigmafi-capiq/pull_driver.py` —— 按优先级（identifiers/short → events/market_cap → estimates → revisions → keydev → prices → ownership → transcripts；组内小表先行）逐表 rsync（--partial 断点续传、SSH ControlMaster 复用连接），落 `warehouse/raw/sigmafi-capiq/tables/<表>/`；每表完成后逐文件核 sha256 vs 平台 manifest，结果记 `transfer-state.json`。
2. **打包上传**：`warehouse/raw/sigmafi-capiq/pack_upload.py` —— 只处理已验签的表：tar 整表打包（>3.5GB 切 2GB 分片），附 `<表>.manifest.json`（行数/源字节/tar 与分片 sha256），`dropbox create-file` 上传到 `/SigmaFi-Data/capiq/`，确认后删本地 tar。状态记 `dropbox-state.json`。
3. Dropbox 远端事前已查：搜 "capiq" 无任何已有文件，无重复上传；`/SigmaFi-Data/capiq/` 已建，清单与平台 manifest 已先行上传。

## 截至 2026-12-26 14:40 CST 的断点

- **已验签 + 已上传 Dropbox：9/84 表**（ciqcompanytype、ciqsecuritytype、ciqtradingitemstatus、ciqsymboltype、ciqexchange、co_hgic、ciqdataitem、ciqgvkeyiid、ciqsecurity；均为 identifiers 组小字典表，合计 0.015 GB，上传失败 0）。
- 正在拉：ciqtradingitem（identifiers 组最大表之一）。
- **速率实测**：空载单流 256MB 测试 = 1.7 MB/s；但 14:33 CST 并行 bt-sync 任务实测三跳链路已塌陷至 0.04–0.07 MB/s（其停机规则触发中止），本任务实测有效吞吐约 0.1 MB/s——链路本身处于降级状态，非单纯共享争抢。按 1.7 MB/s 估算全量 97.6GB 约 16 小时；按当前降级速率则需数天，取决于链路恢复。拉取驱动已升级为多趟循环版（v2：一趟跑完后自动对未验签表再跑，直到 84/84），链路恢复后会自动加速完成，不需要人工守候。
- 未传部分 = 其余 75 表（97.58 GB），按上列优先级自动续跑；**续传方式：进程若中断，直接重跑 `pull_driver.py` 与 `pack_upload.py` 即可**（均按 state 文件跳过已完成项，rsync --partial 续传未完文件）。
- 附带派生目录（非快照 83 表）：`capiq_quotes_1d` 0.18GB、`capiq_market_cap_1d` 0.79GB、`capiq_keydev` 4.5GB 尚未拉（内容为快照表的平台加工版，主表已在队列中）；如需一并归档，在主队列完成后按同法 rsync 至 `warehouse/raw/sigmafi-capiq/siblings/` 再打包上传。

## 验收

- 行数：本地 pyarrow 探针 vs 平台 manifest，83/83 一致（见 inventory）。
- 完整性：每表拉回后逐文件 sha256 与平台 manifest 对照，已验 9 表全过（problems=0）。
- Dropbox：已上传 9 表逐个 create-file 返回 200 + content_hash；每表 manifest.json 同目录可查。
- 全量验收（84/84 验签 + 上传）在驱动跑完后按 transfer-state.json / dropbox-state.json 汇总补记本报告。
