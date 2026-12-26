# bt 直传 Dropbox 通道报告（2026-12-26）— ⚠️ 卡在 Dropbox 授权一步，需要 FongFong 操作

> internal — 不外发。本报告不含任何 token/凭据值。

## ★ 需要 FongFong 做的唯一一步（约 1 分钟）

授权进程已在本机（Muse VM）跑起来并在等待，链接已生成：

1. 在 **Muse 的浏览器**里打开这个链接（必须在 VM 浏览器打开，回调地址是 VM 本机 127.0.0.1:53682，手机/其他电脑打开无效）：
   `http://127.0.0.1:53682/auth?state=_MP6xr6eaDCB-gVuq9Q-kw`
2. 页面会跳到 Dropbox 登录：用 **fredwong749@gmail.com** 登录（即 /SigmaFi-Data 所在账号）。
3. 看到 rclone 的授权请求后点 **Allow（允许）**。
4. 页面显示成功即可关掉，回来告诉 Chloe「授权好了」——剩下的（把 token 写进 bt 的 rclone 配置、验通、开传）全部由 Chloe 完成，不需要再粘贴任何东西。

⏰ 注意：等待中的授权进程若因 VM 重启中断，链接会失效，届时 Chloe 重新生成一条新链接即可，不影响数据。

## 1. bt 出口实测（2026-12-26 20:52–20:58 UTC，bt 容器内直测）

| 测试 | 结果 | 折算 |
|---|---|---|
| 上行：POST 50MB → Cloudflare speed endpoint | 25.88 s，**1.93 MB/s**，HTTP 200 | 这是写 Dropbox 的方向 |
| 上行：4 路并行各 25MB → Cloudflare | 100MB 合计 ≤56 s（整条命令 171 s 扣除下行段后估算），聚合 ≥1.8 MB/s | 并行无明显额外收益，按单流 ~1.9 MB/s 规划 |
| 下行：100MB ← Hetzner 镜像 | 114.7 s，0.91 MB/s | 与本次任务方向无关，仅记录 |
| api.dropboxapi.com 可达性 | HTTP 400（无凭据的预期响应），0.62 s | bt 直达 Dropbox API 无阻碍 |

**结论：bt 自有出口上行 ≈1.9 MB/s，约为塌陷隧道（0.044–0.07 MB/s）的 30–45 倍，直传路线成立，继续推进。** 预估耗时（按 1.9 MB/s）：bt-sync 2024–2026 三年 tar（3.72 GB）≈35 分钟；9 个年 tar 全量（8.47 GB）≈75 分钟；CapIQ 97.6 GB ≈14 小时（后台常驻跑，不占交互）。

## 2. rclone 安装（bt 侧完成）

- 静态二进制装于 bt `/scratch/bin/rclone`，版本 **rclone v1.76.1**（linux/amd64, static）。
- 配置文件将放 `/scratch/rclone/rclone.conf`（chmod 600），token 只存该文件；不进报告/日志/GitHub。

## 3. 授权状态

- 方式：rclone 官方 OAuth headless 流程——本 VM 跑 `rclone authorize dropbox` 生成回调链接，FongFong 在 VM 浏览器完成登录+同意后，本 VM 侧 rclone 进程直接收到授权码并输出 token JSON；Chloe 随即把 token 写入 bt 的 rclone 配置（经 SSH stdin，不落本地明文文件、不打印）。
- 当前状态：**等待 FongFong 完成上面 ★ 的一步**。token 尚未产生，本报告无任何凭据值。
- 授权完成后 Chloe 的验收动作：bt 侧 `rclone lsd dropbox:SigmaFi-Data` 能列目录 + `rclone about` 显示目标账号，再开传。

## 4. 待授权完成后立即执行的上传（断点/续传命令已备好）

### 4.1 bt-sync 年 tar（优先，⏰ /scratch 约 2027-01-02 清理）
源：bt `/scratch/out/bt-sync/bt-sync-{2018..2026}.tar` + `bt-sync-tars.sha256`（9 个 tar 的 sha256 已在 bt-dropbox-sync-20261226.md §2 复核；2024 `e759407c…`、2025 `da7017db…`、2026 `f7d0ce0b…`）。
落点（按 bt-dropbox-sync-20261226.md 打包方案的路径族）：`/SigmaFi-Data/bt-sync/<year>.tar`，清单落 `/SigmaFi-Data/bt-sync/manifests/bt-sync-tars.sha256`。
命令（bt 侧，授权后）：
```
export RCLONE_CONFIG=/scratch/rclone/rclone.conf
/scratch/bin/rclone copy /scratch/out/bt-sync/bt-sync-2024.tar dropbox:SigmaFi-Data/bt-sync/ --transfers 1 --log-level INFO   # 2025/2026/其余年份同理
/scratch/bin/rclone copy /scratch/out/bt-sync/bt-sync-tars.sha256 dropbox:SigmaFi-Data/bt-sync/manifests/
```
验收：`rclone check` 或逐个 `rclone lsjson` 比 size + 回读远端 sha256 清单与 bt 本地清单逐行一致；tar 本身已有 bt 侧 sha256 背书，rclone 内置分片上传校验（Dropbox content_hash）为第二重。

### 4.2 CapIQ（bt-sync 验收后启动）
源：bt 只读挂载 `/data/market-data/reference/capiq/`（84 表 97.6 GB，清单 capiq-inventory-20261226.md）。
远端结构已与本地 pack_upload.py 对齐后再传（同一约定，不另起一套）：`/SigmaFi-Data/capiq/<表>.tar`（>3.5GB 按 2GB 切 `<表>.tar.partNNN`）+ `/SigmaFi-Data/capiq/<表>.manifest.json`（字段与 pack_upload.py 的 manifest 完全一致：rows/source_bytes/tar_size/tar_sha256/parts[]/platform_manifest/snapshot_export）。
顺序：跳过本地管线已上传的 11 表（dropbox-state.json 记 ok：ciqcompanytype、ciqdataitem、ciqexchange、ciqgvkeyiid、ciqsecurity、ciqsecuritytype、ciqsymboltype、ciqtradingitem、ciqtradingitemstatus、co_hgic、sec_shortint），其余按本地管线优先级（estimates → revisions → keydev → prices → ownership → transcripts）由 bt 侧 tar→split→rclone 直传。
⚠️ 本地 pull_driver.py / pack_upload.py **本轮未动**，仍在按隧道慢速续跑；直传通道验收通过后，本地管线可停（避免两路重复传同一表），等 Chloe 处置。

## 5. 本轮已完成 / 未完成

- ✅ bt 出口实测（直传成立）；✅ rclone v1.76.1 装入 bt /scratch/bin；✅ 授权流程启动并生成链接；✅ CapIQ 远端结构对齐方案确认。
- ⏳ 已传清单：**尚无**（卡授权）。授权一完成即按 §4 顺序开传，传完在本报告补记已传清单与验收结果。
