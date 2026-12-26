# bt → Dropbox 每日同步（bt_daily_sync）

把 bt（sigmafi-ai 容器）上每天更新的数据，按策略适配度搬到 Dropbox
`/SigmaFi-Data` 分类目录。bt 每天都更新，所以同步按**交易日增量**跑：
一天一个目录、一份 manifest、对账后才算数。

> 状态（2026-12-26）：**bt 已接通（SSH 三跳直连），联调完成**。验证报告
> 4 处 SDK 签名差异已修复（features.read 按表 id、universe 显式
> all_common、security_master 改 reference.securities、short_interest
> reader 补齐），另修 load_universe 的 polars to_list 与 panel 全名单
> DataMissing 两处实测 bug；最近 5 个交易日 P1 全集联调通过（每天
> 19 ok + 2 skipped:no-reader，sha256 本地校验全过）。Tier A P1 全量
> 回填（2018-01-02 起）已在 bt 侧启动，详见
> `bt-sync-integration-20261226.md`。**cron 仍未注册**——回填验收后
> 再注册；本地编排器的 Dropbox 上传段未启用（internal 数据不进
> Dropbox 公开目录，回填先落本地 warehouse/raw/sigmafi-bt/）。

## 搬什么：优先级（hill climbing 备料顺序）

导出顺序由 `config.py` 的 `priority` 决定（FongFong 2026-12-24 18:34）：

| 优先级 | 内容 | 说明 |
|---|---|---|
| **P1 评估器直消费** | `equity.bars_1d:panel`（日频 PV）、`reference.universe:stocks`（PIT universe）、features 15 表、`labels.forward`（前向收益）、`corpaction.events/payments`、`reference.security_master` | 先搬、先全历史。`bt_export.py --backfill-start/--backfill-end` 只跑 P1，按交易日迭代补全历史（PV panel 地板 2017-11、universe/features 地板 2018-01） |
| **P2 其次** | `book.positions` 每日快照、`signals.lines` | book 是 now 无 PIT，靠每日快照 forward 积累；signals 在容器内 socket 不可用、网页无导出通道，平台开通前 manifest 记 `skipped:no-reader` |
| **P3 再次** | `news.items:backfill` 文本索引（元数据） | 全文留 bt documents socket 按需读，不整批搬 |
| P4 其余 A 档 | official close、liquidity tiers、index 日线、short interest/volume、borrow（纯 forward，每日快照即历史）、estimates（CapIQ 冻结，周检）、13F | 按 cadence 落增量 |
| B 档（聚合后搬） | 分钟线→日频衍生+事件窗口切片；NBBO→1min spread/depth/imbalance；trades→1min 聚合；期权 EOD→root×session 汇总 | 原始 tick 约 6.5 GB/天，**不整批搬**（C 档：原始 tick/逐合约期权/实时 feed 历史永不搬） |

Dropbox 落点：`/SigmaFi-Data/<category>/sigmafi-bt/<dataset-slug>/<YYYY>/<file>`，
manifest 落 `/SigmaFi-Data/manifests/sigmafi-bt/<date>-manifest.json`，
分类与 `src/data/dropbox_sync.py` 的 18 类 taxonomy 一致。

## 两条路线

1. **本地中转（现在可用）**：`local_orchestrator.py` 经 `access/bin/sf`
   触发 bt 导出 → `bin/sf get` 拉回 → sha256 对 manifest 校验 → dropbox CLI
   上传。缺点：拉回走香港跳板链（proxy-alihk → flabproxy），**必须限速、
   不得吃满 HK 带宽**（同事还要用这条网络）。因此中转路线只拉日增量与
   聚合层（MB 级），大批量回填不要走这条路。
2. **bt 直传（待凭据）**：`upload_direct.py` 用 rclone 从 bt 直连 Dropbox
   （bt 本身直连外网，完全不经 HK）。文件先落
   `/SigmaFi-Data/_bt-incoming/<date>/`，再由 manifest 驱动 server-side
   move 归类（不二次传字节）。凭据到位后大回填走这条。

rclone 选型理由：Dropbox 后端自带 refresh token 轮换、150MB 分片断点
续传、重试与 `--bwlimit`；手写 Dropbox API 客户端要把这些全部重造一遍，
凭据面还更大。

## 凭据需求清单（都不写进代码/仓库）

| 凭据 | 用途 | 状态 |
|---|---|---|
| Muse SSH 公钥授权（三跳 fong + 容器 claude-loki） | 中转路线连 bt | **待管理员加 key** |
| Dropbox OAuth（本地 dropbox 连接器） | 中转路线上传 | 已连接（fredwong749 账号） |
| rclone Dropbox token（`RCLONE_CONFIG_DROPBOX_TOKEN` 或 `$RCLONE_CONFIG` 指向的配置文件） | bt 直传 | 未开通；在有浏览器的机器 `rclone authorize dropbox` 生成后以环境变量注入 bt |
| `DROPBOX_QUOTA_BYTES`（环境变量） | 空间预警分母 | 待 FongFong 告知配额后在 cron 环境设置 |

## 每日调度

```cron
30 6 * * 2-6  .../repo/src/data/bt_daily_sync/run_daily.sh
```

06:30 UTC 周二至周六（美股收盘 + T+1 落地之后），编排器自己解析"上一
交易日"。`run_daily.sh` 带 flock 防重入，日志落
`warehouse/bt-sync-cron/cron.log`，结构化记录追加
`warehouse/bt-sync-log.jsonl`。**接通联调通过前不要注册这条 cron**——
bt 不通时它只会每天写一条 ERROR。

流程：查连通 → 推导出包 → 后台触发远端导出（setsid/nohup，轮询
manifest）→ 拉回 → 校验 → 只传新增/变更（state 文件
`warehouse/.bt-sync-state.json` 按 dropbox 路径+sha256 记账，同日重跑
零重复）→ 写日志。失败每步重试 3 次；bt 返回退出码 75（会话满）等 60 秒
再试，不连环重试。告警格式：日志行 `[BT-SYNC][WARN|ERROR] ...`，最后一行
固定 `BT_SYNC_RESULT {json}` 供 cron 侧解析。

## 空间累计与 80% 预警

Dropbox 连接器没有配额查询接口，所以用量用**自己的上传台账**
（state 的 `cumulative_bytes`，只计本同步写入的字节）对
`DROPBOX_QUOTA_BYTES` 算占比：≥80% 每次运行打 `[BT-SYNC][WARN]`、
≥95% 打 critical——提醒 FongFong 扩容或清仓。没设配额时只报累计字节。
注意台账不含本地 `dropbox_sync.py` 等其他来源写入的量，占比是下限估计。

## 联调清单（bt 接通后第一轮）

1. `bin/sf 'hostname; ls /data'` 通；`catalog describe` 核对 config 里
   每个 reader 的真实签名（不一致改 `bt_export.resolve_reader` 的 shim，
   不改聚合函数）。
2. 手跑一天：`local_orchestrator.py --date <上一交易日>`，核 manifest
   行数与平台 `status` 的 through 日期一致，`skipped:no-reader` 清零
   （signals 除外，那是平台未开通）。
3. P1 回填走直传路线（凭据到位后）或分周小批量走中转，**不要**一次把
   全历史压上 HK 链。
4. 注册 cron，观察一周日志后再把 LOOP-STATE 状态改成"运行中"。

## 干跑与测试

```bash
python bt_export.py --dry-run            # bt 侧导出计划 JSON（不 import SDK）
python local_orchestrator.py --dry-run   # 本地全流程计划（不碰 bt/Dropbox）
python upload_direct.py --date 2026-12-23 --dry-run   # 直传命令（需先有 manifest）
pytest tests/test_bt_daily_sync.py       # 15 项：顺序/manifest/幂等/聚合/计划
```
