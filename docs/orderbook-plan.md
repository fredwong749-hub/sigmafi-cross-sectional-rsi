# Orderbook / Tick 数据方案（2026-12-24）

FongFong 指令"一定拿到 orderbook，tickbook"。结论先行：**能拿到，但分层拿**——全市场 L1 做成本真值，L2/L3 只抽核心池；免费源做原型与解析验证，正式数据走 Databento（已有关系）或 Massive Business 二选一。依据：survey-orderbook-sources.md、survey-orderbook-open.md、IEX 样本解析（warehouse/raw/orderbook/iex-deep/）。

## 1. 拿到什么（已验证）

- **IEX HIST 仍免费 T+1 公开下载**（DEEP/TOPS/DPLS/DPLC），最新 2026-12-23 DEEP 全天 6.9 GiB；但本机出口 IP 被 Cloudflare WAF 403，VM 内下不了。需从用户浏览器/非机房 IP 下载或 Range 切片。IEX 单所份额约 2.9%，只作原型与解析管线，不作全市场代表。
- **IEX 官方 DEEP 样本已入仓并解析**：391,999 条消息、7,802 symbols、trade_report 83,343、price_level_update 27,568，坏长度/未知类型 0。样本为拼接+脱敏，仅格式验证。解析器 parse_deep.py 可复用于真实全天文件（流式改造后处理 7GB 级）。
- **voigtstefan/sp500（HF）**：SPY Nasdaq 单 venue 簿 5 秒聚合，2007-06-27–2026-11-23、4,876 交易日、约 22.8M 行；字段含 spread(bp)、depth0/5、signed_volume。陷阱：ts 纽约墙钟打 UTC 标签、trading_volume 是美元、MIT 标签盖不住上游 LOBSTER 授权。用途：长期成本/流动性校准参照，内部用。
- **官方样本日**：Nasdaq EMI ITCH 22 个样本日（全 symbol L3 纳秒，单日 3.5–17.9GB gz）；NYSE TAQ 样本日 trades 4.4GB + NBBO 9.6–12.7GB。可下做横截面流动性截面，再分发权利未明。
- 不存在免费、合法、可商用、连续多年的全市场 L2/L3。HF/Kaggle 转存 licence 不穿透，禁进正式面板。

## 2. 源分级（价格量级）

| 源 | 粒度 | 覆盖/份额 | 历史 | 价格 |
|---|---|---|---|---|
| Databento EQUS.MINI | L1 派生 BBO+trades | 多所+ATS 聚合 | 2023-03-28 起 | Standard $199/mo；历史按 GB（美股 $/GB 未公开，get_cost 实测） |
| Databento XNAS.ITCH / XNYS.PILLAR | L3 mbo / L2 mbp-10 | Nasdaq 14.21% / NYSE 8.2% 单所 | 2018-05-01 起 | 按 GB；US Eq Plus $1,500、Unlimited $4,000/mo 年约 |
| IEX HIST DEEP+ | L3 逐订单 | IEX ~2.9% | DEEP+ 2024-12-09 起 | 免费（下载通道受限，见上） |
| Massive (Polygon) | L1 SIP quotes+trades，无 L2/L3 | 全市场 SIP | 2003-09-10 起；quotes 2025 年 1.63TB | Business $2,499/mo |
| Nasdaq TotalView-ITCH 历史 | L3 | Nasdaq 单所 | 2014 起 | 询价 |
| NYSE Daily TAQ | L1 全市场 | Tape A/B/C | 1993 起 | $3,800/mo + 回溯 $500/内容月（5 年约 $69,600 推算） |
| NYSE OpenBook/Integrated | L2/L3 | NYSE 单所 | 2002/2008 起 | 历史约 $5,000/mo |
| Alpaca SIP | L1 | 全市场，分页 JSON 无 flat file | 2016 起 | Algo Trader Plus $99/mo，商用走 Broker API |
| Tiingo IEX | L1 top-of-book | IEX 单所 | 2017-08 起 | Commercial $50/mo |

单所簿代表性上限：Nasdaq 14.21%、Arca 10.34%、NYSE 8.2%、IEX ~2.9%、XBOS 0.26%（不买）。

## 3. 成本模型与抽样策略

- 全市场 L1 quotes 一年约 1.63TB（Massive 2025 实测口径），trades 547GB；本地 241GB 可用装不下全量原始，**必须抽样或只存聚合特征**。
- 推荐组合：
  1. **成本真值层**：全市场 L1（Massive Business $2,499/mo 或 Databento 按 GB，二选一，先谈 licence 与停订留存权），落库只存日级聚合：quoted/effective spread、depth、VWAP 滑点校准表。原始 tick 滚动保留 1–2 年。
  2. **微观结构层**：核心池 234 只 Databento XNAS.ITCH mbp-10（L2 十档）+ 事件窗口（earnings/guidance 前后）截取；尾部按流动性分层抽样（每层抽 10–20 只做成本曲线外推）。
  3. **原型层（免费，立刻）**：IEX DEEP 真实全天文件（外部 IP 下载）、Nasdaq ITCH 样本日、voigtstefan SPY 长历史聚合。
- 决策前实测：用现有 Databento 账号跑三组 get_cost（234 只×3 年 L1、2,734 只×1 年 L1、234 只×1 年 mbp-10），与 Massive Business 年费对照。

## 4. 一周持仓策略用途排序

1. **成本校准（第一）**：quoted/effective spread、depth、冲击曲线真值，校准 evaluator 成本模型（半价差+平方根冲击），直接决定周频策略净 IR 可信度。
2. **流动性/容量因子**：spread、depth、imbalance 的周频聚合（Amihud 等日频代理的真值对照）。
3. **执行模拟**：开盘/收盘竞价与 VWAP 参与率滑点，事件日反应曲线。
4. 微观结构 alpha（OFI 等）：一周持仓下衰减太快，只作日级聚合特征候选，不作主线。

## 5. ETL 设计

- raw：pcap/flat file 原样带 manifest（源、日期、sha256）；book 重建流式处理，不全量载入内存。
- staging：事件表（ts_ns、symbol、side、price、size、action、order_id）parquet 按日分区；快照采样 1s（核心池）/1min（全市场 L1 聚合）。
- curated 特征层：spread_bp、depth_1/5/10、imbalance、OFI、signed volume、effective spread，日级与周级聚合入 features 注册表，过 ETL verification 门（PIT：事件时间即 available_at，无前视；时钟统一 UTC 纳秒，voigtstefan 类墙钟陷阱在契约中标注）。
- 存储预算：特征层 GB 级；原始 tick 滚动窗口 + 样本日永久保留。

## 6. 下一步

1. FongFong/团队从外部 IP 下 IEX DEEP 一个真实全天文件（或 Range 前 500MB）入仓，跑通真实 book 重建。
2. Databento get_cost 三组实测 + licence 内部商用覆盖确认（已有账号）。
3. voigtstefan 全量下载（退避防 429）做长期成本参照。
4. 采购决策包：Massive Business vs Databento 按 GB，含停订留存权条款。
