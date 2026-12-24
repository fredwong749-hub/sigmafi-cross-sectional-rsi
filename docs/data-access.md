# 数据访问（团队）

数据仓库备份层在 Dropbox（fredwong749 账号）`/SigmaFi-Data`：

- 共享链接（view-only，可下载）：https://www.dropbox.com/scl/fo/kgoafw6o9cg8q4pt7x33k/AJ070dHbIjoE0coYtiL3OE8?rlkey=kiqlh7ydgp1oznq2mjobagj28&dl=0
- 链接已设为 anyone-with-link（2026-12-24 账号持有人在 Dropbox 网页 UI 设置，已验证未登录可读）。团队成员打开链接即可浏览下载。
- 内容：warehouse README、manifest、ZipLime pin 清单、FINRA/预期小快照；GB 级原始集在本地 warehouse，Dropbox 只同步 manifest 与校验信息（配额确认后全量）。
- 读取方式：浏览器 UI 直接浏览下载；程序化读取用 Dropbox API（需各自 token）或本地同步客户端。
