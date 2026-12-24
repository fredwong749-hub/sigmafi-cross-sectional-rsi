# 数据源选型（2026-12-24 查）

需求：扩到约 2,734 只股票；面板 PIT（价格/复权/退市/股本）、基本面 PIT、借券、分析师修正、证券主数据。已有：Databento/Tiger/ThetaData 行情、795K docs 语料、Benzinga。

## 结论：起步栈（月成本量级 $100–300）

| 层 | 选 | 理由 |
|---|---|---|
| 价格+基本面 PIT | Sharadar SFA bundle（Nasdaq Data Link 商业版询价；个人版全历史 $69/mo 仅作参考，商业用走 Nasdaq） | SF1 as-reported 按 filing date 索引、含退市、permaticker、公司行动、13F/Form4 |
| 指数成分 PIT | Norgate Platinum $630/年 | 退市股 + 历史指数成分（S&P/Russell/Nasdaq），universe 定义用 |
| 借券/做空 | FINRA 官方 short interest（免费，半月）+ ORTEX（$49–149/mo 起，bulk 询价） | FINRA 做真值锚，ORTEX 做日频 cost-to-borrow/utilization 估计；S3 机构版后置 |
| 分析师修正 | 先不买；用自有 research 语料抽取修正信号 | I/B/E/S、FactSet Estimates 均 $25K–100K+/年量级，等修正因子验证后再谈 |
| 行情/微结构 | 已有 Databento（公司行动 PIT 参考数据 $299/mo 起，310K+ 上市+退市证券） | 执行成本建模、价差/冲击估计 |
| 基本面校验 | SEC EDGAR XBRL（免费） | 与 SF1 对账、深度字段 |

## 各源要点

### Sharadar
- SF1：约 150 指标、近 18,000 家活跃+退市公司、1998 起，as-reported（ARQ/ARY/ART）按 filing date 索引，restatement 可选视图。
- SEP：21,000 tickers，OHLCV split-adjusted + closeunadj + closeadj（分红/spinoff），含退市。
- 参考表：公司行动（含收购对价）、S&P500 历史成分、permaticker 跨 ticker 变更。
- 坑：datekey=filing date 是 available_at；calendardate 是归一化季度标签、可能晚于 filing，用作事件时间会造 look-ahead。个人版 licence 仅个人，SigmaFi 用必须走 Nasdaq Data Link 商业询价。
- 来源：stockmarketstack.com/tools/sharadar；findmymoat.com/tools/sharadar-nasdaq-data-link

### Norgate
- Platinum $630/年：1990 起、退市股、历史指数成分；Diamond $787.50/年回 1950。Silver/Gold 无退市无历史成分，不可买。
- 坑：Windows 桌面 updater + 本地库，无 API；基本面只有当前快照（非 PIT）；无历史股本/市值序列；订阅停了库锁、导出须删。
- 来源：setupalpha.com；stockmarketstack.com/tools/norgate-data

### 借券
- FINRA：免费、半月、约一周延迟、5 年滚动、API 无 key。修正会静默替换历史，自己落库存 vintage。
- ORTEX：日频 short interest 估计 + cost to borrow + utilization，52,700+ 证券、2018 起，宣称 PIT；平台 $49/$149/mo，bulk/API 询价。
- S3 Partners：机构标准，三档 borrow rate；AWS listing 明说历史非 PIT（restated），另一份 FAQ 说有 PIT feed——合同里必须写清要 PIT 版。无公开价，机构询价。
- IBKR/iBorrowDesk：单券商借券费免费参考，前向积累可用，历史浅。
- 来源：dombey.capital；stockmarketstack.com/how-to/get-short-interest-as-data；aws.amazon.com/marketplace S3 listing

### 机构级（后置）
- CRSP/Compustat/IBES via WRDS：学术价 CRSP 约 $48K/年、Compustat 约 $73K/年、IBES 约 $27K/年（UTEP 2026 清单），商业价更高。Compustat 标准版重述数据，要 PIT 版另购。
- FactSet/LSEG/Bloomberg Data License：$25K–100K+/年量级。FactSet Estimates PIT 是修正因子金标准。
- 触发条件：paper 验证通过、资金规模上来、或修正因子被自有语料证明显著后再采购。

## 采购顺序
1. Sharadar 商业询价（Nasdaq Data Link）+ Norgate Platinum——先把 universe 和面板 PIT 立住。
2. FINRA 落库（免费，今天就能开始存 vintage）+ ORTEX 试用评估 bulk 价。
3. Databento 参考数据确认现有订阅含不含公司行动/证券主数据。
4. 分析师修正、S3、CRSP 后置到验证里程碑。
