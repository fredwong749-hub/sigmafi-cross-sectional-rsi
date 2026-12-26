# bt 回填续拉 + Dropbox 同步报告（2026-12-26）— ⚠️ 链路速率不达标，按停机规则中止

> internal — 不外发。
> 指令：FongFong 2026-12-26 14:17 CST「今天 bt 放假、没人用网络，现在高速下载到 Dropbox，今天不限速」。
> 任务：按 `bt-sync-integration-20261226.md` §5 续拉 2024–2026 三年 tar → 全量验收（days=2343, problems=0）→ 打包同步 Dropbox /SigmaFi-Data。
> **结果：拉回未完成、Dropbox 未上传。实测链路速率持续 ≈0.04–0.07 MB/s（远低于 0.5 MB/s 停机线），按任务停机规则（<0.5 MB/s 持续 10 分钟即停）于 14:33 CST 中止，等 FongFong 定。**

## 1. 速率实测（本轮，VM 时钟 UTC；CST = UTC−6）

历史对照：今晨回填主轮 scp 流式 ~2.2 MB/s；19:24 CST 后曾整段中断 ~10 分钟、恢复后跌至 ~0.1 MB/s（见联调报告 §3.4）。

| 时间 (UTC) | 方式 | 实测 | 备注 |
|---|---|---|---|
| 20:18–20:23 | 测速：scp 拉 bt 生成的 200MB 零文件 | **平均 0.70 MB/s**（209,715,200 B / 301.2 s） | 严重前高后低：前 ~3.5 分钟已到 ~195MB（~1 MB/s），尾段 30 s 窗口仅 ~0.08 MB/s |
| 20:25–20:29 | 三路并行 scp（2024/2025/2026 同时） | **合计 ≈0.074 MB/s**（60 s 窗口三文件共 +4.44 MB） | 并行反而更慢，隧道疑似按连接/总量限速 |
| 20:29–20:31 | 杀两路、单路 scp（2025） | **≈0.058 MB/s**（90 s 窗口 +5.22 MB） | |
| 20:31–20:35 | 单路 scp（2025）续测 | **≈0.044 MB/s**（240 s 窗口 +10.44 MB） | 无恢复迹象 |

结论：20:25–20:35 UTC 持续 10 分钟速率 0.04–0.07 MB/s，约为今晨健康速率（2.2 MB/s）的 1/30–1/50。按此速率拉完剩余 3.72 GB 需 **约 15–24 小时**。触发停机规则，14:33 CST 杀掉全部 scp 并清理半成品（2025 部分 tar 22.7 MB 已删，不留半成品；bt 侧测速文件已删）。

注：今天不限速的指令已执行（未加任何 bwlimit），瓶颈不在本地限速配置，在三跳隧道链路本身。

## 2. 拉回与验收状态

- bt 侧 9 个年 tar 完好，本轮已复核大小与 sha256 清单（`/scratch/out/bt-sync/bt-sync-tars.sha256`）：
  - 2024：979,404,800 B，sha256 `e759407cbc91fb2220b38d596485ff0d4d7956ffd889a9602c5089a1acf871e6`
  - 2025：1,047,101,440 B，sha256 `da7017dbbdcd98c47d2979b521fe3776764eee49112a2960d38fc9e689102415`
  - 2026：1,695,897,600 B，sha256 `f7d0ce0b5b312e273535ab6e869de1b044ebfa428c7caf407c8391ffef120d04`
  - 三者均与联调报告 §5 记录的前缀一致。
- 本地：2018–2023 六年 tar + 解包目录原样未动（此前已全量校验：1,569 日 / 21,249 文件 / 110,606,232 行 / problems=0）。
- **2024–2026 未拉回** ⇒ 全量验收（期望 days=2343、problems=0、总量对 §3.3 的约 1.96 亿行 / 8.41 GB）**未执行**，不凑数。
- ⏰ **bt /scratch 约 2027-01-02 清理**：tar 与日目录届时消失。过期后 bt 侧可按联调报告 §5 命令幂等重导（数据不永久丢失，但要重跑一遍 bt 侧导出）。

## 3. Dropbox 状态（本轮零上传）

- 远端 `/SigmaFi-Data` 已盘点：现有 taxonomy 文件夹 = manifests / insider / pv-daily / short-interest / security-master / reports / bundles / data / pv-minute / transcripts / docs / quarantine / orderbook / news / filings-8k / curated / 13f / fundamentals / borrow / estimates + 根目录 ziplime-manifest.json、ziplime_pins.yaml、README.md。**远端尚无 bt-sync 数据**（本地 sync state 中 sigmafi-bt 条目为 0），不存在重复上传问题。
- 上传被本地验收卡住：按任务顺序「验收通过后才同步」，本轮未走到上传步，**未产生任何 create-file 调用**。
- 恢复执行时的预定打包方案（按 dropbox_sync taxonomy 对齐、每包带 manifest+sha256、>400MB 按既有先例分片）：

| 远端路径（/SigmaFi-Data/bt-sync/…） | 内容 | 源字节 |
|---|---|---:|
| pv-daily/equity.bars_1d-panel.tar（分片） | panel 全年 | 544,348,557 |
| universe/reference.universe-stocks.tar | universe:stocks | 186,086,274 |
| security-master/reference.security_master.tar（分片） | 每日快照 | 2,945,386,588 |
| corp-actions/corpaction.events.tar | corpaction.events | 11,437,807 |
| features/equity_market.tar（分片） | vol_1d + factor_1d | 2,923,171,521 |
| features/equity_risk.tar（分片） | exposures/specific/factor_returns/factor_cov | 891,105,771 |
| features/equity_core.tar（分片） | liquidity/vol/factor/liquidity_mini/spread/effective_spread | 789,463,207 |
| features/option_surface.tar | surface_1d | 119,501,167 |
| features/calendar-index_vol.tar | calendar + index_vol | 14,037,842 |
| manifests/bt-sync-tars.sha256 + bt-sync-packages.manifest.json | 年 tar 校验清单 + 包清单 | — |

## 4. 待 FongFong 定（三选一或组合）

1. **等链路恢复后重试**：速率回到 ≥2 MB/s 时，续拉约 30 分钟可完；需赶在 2027-01-02 /scratch 清理前。可由循环每轮顺带探速，恢复即自动续拉（需授权）。
2. **bt 直传 Dropbox（绕开 HK 隧道，结构上最优）**：迁移计划本就预留此路线（`bt_daily_sync/upload_direct.py` rclone 骨架），bt 有自有外网出口；缺的是给 bt 一份 Dropbox 授权凭据（rclone config / token）——凭据如何下发到 bt 需 FongFong 拍板。
3. **换机器拉**：团队/Astra 机器从 bt 拉或直接跑导出，不走本 VM 的三跳隧道。

建议：优先 2（一次解决，之后每日增量也不再受隧道速率制约）；2 落地前用 1 兜底保住 /scratch 窗口。
