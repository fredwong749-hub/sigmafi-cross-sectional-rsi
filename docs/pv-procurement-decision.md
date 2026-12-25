# PV 正式面板采购决策包（一页）

日期：2026-12-24。依据 survey-pv-data.md。等 FongFong / data team 拍板，不发送询价。

## 决策表

| 维度 | Sharadar SEP 商业版 | EODHD 商业版 | Tiingo Commercial | Massive 商业版 |
|---|---|---|---|---|
| 价格 | 未公开，Nasdaq 询价（个人全历史 $39/mo 参考） | Internal $399/mo、Enterprise $2,499/mo（另有 $499 口径须确认） | $50/mo | Stocks Business $2,499/mo |
| 覆盖/退市 | 21,000+ tickers 含退市，自称 99% survivorship-free | 退市保留至退市日，bulk 按日全市场 | 80,000+，退市可查完整度未量化 | 退市保留全历史标 inactive |
| 历史 | 1998 起 | 美股 30+ 年 | 1962 起 | 2003-09 起 |
| 复权三列 | closeunadj + split-adj OHLCV + closeadj（split+div+spinoff）齐 | close 原始 + adjusted_close；OHLC 不复权 | raw + adj 双列，divCash/splitFactor 随行 | flat files 未复权；bars split-only，dividend 自己拼 |
| Entity key | permaticker（解 ticker 复用） | 无，改名旧码为空需映射层 | 无明确 entity key | ticker + inactive 标记 |
| 公司行动 | ACTIONS：split/div/spinoff/收购/delist reason | dividends/splits/calendar | 随行 + 端点 | splits/dividends 端点 2008 起 |
| Licence | 商业询价定 | Internal 内部用 | 内部用至多 2 开发，再分发另购 | Business |
| 取数 | bulk zip | bulk API 100k calls/天加权 | API 150k/天、100GB/月 | flat files + API |
| 短板 | 无盘中、价不透明、delisting return 自处理 | 聚合源非直连、OHLC 复权缺 | 退市完整度未证、entity 弱 | 纯 PV 偏贵、复权自拼 |

## 推荐

1. **234 只阶段（现在）**：Tiingo Commercial $50/mo 先行——复权审计形态最干净，成本可忽略；或用已下载 defeatbeta 原型面板（red licence，仅研究验证）+ 现有 Databento 对账，零采购跑通 evaluator。
2. **扩围 2,734+ 前**：Sharadar SEP 商业询价为主选（permaticker + 三列复权 + delist reason 是正式面板的完整形态）；EODHD 为比价备选，压 Sharadar 价格。验收写进合同：Form 25 退市样本命中率、delisting return 处理、bulk 全量交付、PIT/available_at 语义。
3. **Massive 不买**（纯 PV $2,499/mo 不值）；分钟层用 Alpaca SIP/Databento 抽样校准，见下。

## 分钟级 PV 方案（抽样校准，不全量）

- 目的：VWAP/参与率滑点、开盘跳空分解、事件日反应、Corwin-Schultz 真值校准。
- 取数设计：核心池 234 只 + 近 3 年 1min bars（Alpaca SIP $99/mo 或已有 Databento EQUS），事件窗口（earnings/guidance 日 ±2 日）全量、非事件日抽样 20% 交易日；落 warehouse/raw/pv-minute/ 带 manifest，成本模型校准后只保留聚合统计进 curated。
- 量级估计：234 只 × 3 年 × 252 日 × 390 分钟 ≈ 69M bars，parquet 约 1–2GB，可控。

## 询价邮件草稿（不发送）

Subject: Commercial licence quote — Sharadar SEP (US equities EOD) for internal quant research

Hello Nasdaq Data Link team,

We are building an internal cross-sectional equity research system and
evaluating Sharadar SEP under a commercial licence. Please quote:

1. SEP full history bulk delivery (all tickers incl. delisted),
   commercial internal-use licence for a small research team
   (4–5 users, no redistribution, no client-facing display).
2. Whether SF1 (fundamentals, as-reported/datekey) bundle pricing
   is materially better than SEP alone.
3. Update cadence and delivery mechanism (bulk files vs API),
   point-in-time semantics of ACTIONS/delisting records.
4. Contract term options (monthly vs annual) and price.

Company details available on request. Thank you.

— Fred
