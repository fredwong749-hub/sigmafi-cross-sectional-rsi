# SigmaFi Data Warehouse

全美股开源数据仓库。分层：

- `raw/` 原样快照，永不修改。路径含来源与 revision/日期：
  - `raw/ziplime/<dataset>/<revision8>/...` ZipLime（HF, Apache-2.0）按 `repo/configs/ziplime_pins.yaml` pin 下载，`raw/ziplime/manifest.json` 记 sha256/revision/下载日期
  - `raw/finra/` FINRA short interest vintage（软链到 ../data/finra，官方修正故自存 vintage）
  - `raw/estimates/` 分析师预期周频快照（软链到 ../data/estimates，append-only）
- `curated/` 清洗后 parquet 分区（PIT 语义统一：`knowledge_date`/`available_at` 为信息可得时点，回测只能用 decision_time 之前可得行）
- `features/` 因子/特征表预留（DSL 字段落表处，带 model/prompt/schema 版本键）

## PIT 语义
- ZipLime fundamentals/13F/insider/8-K 带 knowledge_date（审计 2026-12-24：6/6 与 EDGAR 精确一致，时间戳精确或保守取整）
- 13F knowledge_date 多为 EOD fallback（晚最多约 1 天，安全）；fundamentals period_end 归一到月末
- insider-trading 当前 pin revision 缺 transactions 主数据（仅 features 2006–2013 + headers），恢复完整前不依赖，升级 pin 前对账

## 更新节奏
- cron 循环（每 2 小时）检查：FINRA 新一期（每月约 9–12、24–27 日窗口）、预期周频快照、ZipLime 新 revision
- ZipLime 升级流程：新 revision → 抽 20 事实对 EDGAR 对账 → 更新 pins.yaml → 下载到新 revision 目录（旧快照保留）→ 入库完整性门通过后 curated 切换
- 完整性门：`repo/src/data/warehouse_ingest.py`（文件清单/行数/分区连续性/knowledge_date 非空率）

## Licence
ZipLime Apache-2.0；FINRA 仅内部研究 vintage 追踪不分发；预期快照自用不分发。
