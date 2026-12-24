# 数据访问（团队）

数据仓库在 Dropbox（fredwong749 账号）`/SigmaFi-Data`，anyone-with-link 已开、未登录可读：

https://www.dropbox.com/scl/fo/kgoafw6o9cg8q4pt7x33k/AJ070dHbIjoE0coYtiL3OE8?rlkey=kiqlh7ydgp1oznq2mjobagj28&dl=0

## 分类 taxonomy（类别/数据源/频率/日期）

| 目录 | 内容 |
|---|---|
| pv-daily/ | 日频价量（defeatbeta 原型、Nasdaq 上市清单） |
| pv-minute/ | 分钟级价量（待接入） |
| orderbook/ | L1/L2/L3 orderbook 与 tick（攻坚中） |
| fundamentals/ziplime/ | ZipLime company-fundamentals 按 revision 打包 .tar + manifest |
| 13f/ziplime/ | ZipLime institutional-portfolio-13f .tar + manifest |
| insider/ziplime/ | ZipLime insider-trading .tar + manifest（当前 revision 缺主数据） |
| security-master/ziplime/ | ZipLime security-master .tar + manifest |
| short-interest/finra/ | FINRA short interest vintage |
| borrow/ibkr/ | IBKR borrow 前向落库 |
| estimates/yahoo/ | 分析师预期周频快照 |
| news/ transcripts/ filings-8k/ | 待接入 |
| curated/ quarantine/ reports/ | ETL 清洗产物、隔离脏行、verification 报告 |
| manifests/ | data-catalog 台账、ZipLime pin 清单 |
| docs/ | 设计/调研/架构文档 |

每类目录有 README 说明来源/licence/PIT/更新节奏。ZipLime 大集为单 .tar（内含原始分区结构），下载后解包即用；manifest.json 含文件清单与指纹。

## 同步

本地 warehouse → Dropbox 增量同步：`python3 src/data/dropbox_sync.py [--dry-run] [--include-large]`
状态文件 warehouse/.dropbox-sync-state.json，只传新增/变更；循环 cron 每轮可跑。
