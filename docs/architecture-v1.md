# SigmaFi Cross-Sectional RSI 系统架构 v1

日期：2026-12-24。依据：deep research 报告 + 三份专题研究（市场做法 / Data / Eval），针对 FongFong 实际数据资产与一周持仓修正。

## 定位

- 目标：周频调仓、5 交易日持有、横截面多空（或多头倾斜先行）的可解释因子策略。
- LLM（Opus/OpenAI 旗舰）是受约束的研究提案者，不是交易者。确定性评估器是唯一裁判。
- KPI = 通过四关（PIT、扣成本/借券、多重检验、cutoff 后样本）的因子数，不是回测 Sharpe。
- 文献现状：生成效率证据中强，净 alpha 公开证据薄弱；没有任何已发表系统同时满足四关。Man Numeric / Two Sigma 公开口径一致：AI 是研究操作系统，瓶颈在评估。

## 数据层

### 语料（已有）
766,297 docs / 5.6B tokens：News 62.5%、Research 21.7%、Expert call 7.5%、Email/OneNote 6.1%、Earnings call 1.0%、SEC 0.8%。平均 7,308 tokens/doc，是研究文档库不是新闻流；信号衰减以周计，配一周持仓。
- 主信号：research / expert call / email 结构化抽取。
- 事件层：news 新颖度/事件、earnings call 语气与指引变化。
- Email/OneNote 按条件收录处理，只做前向积累，不进历史回测。

### 双时钟与审计（Phase 0 第一件事）
每条记录：`market_available_at`（publish + 渠道延迟 + embargo）与 `corpus_available_at`（ingest）分开。
2024–2026 文档 2026-08 才 ingest：无条件全量回填则 market 时钟回测合法；按今日名单/主题筛选则历史 IC 虚高不可测。
五项审计：覆盖曲线、死者检查（退市公司文档是否在）、外部母体对照、收录溯源、双时钟敏感性。审计通过前历史 IC 标"探索性"。

### 实体解析
级联：证券主数据 + 多语言别名表 → 词典匹配 → 嵌入候选 → LLM 只裁决歧义，precision-first。
自建 500–1,000 篇分层金标；Company 字段 50% 完整率做弱标签种子，先抽查准确率。主键用永久 ID（PERMNO/FIGI/CIK 映射带生效区间），禁止 ticker 做主键。

### 面板层（需补）
未复权价 + 复权因子、退市收益、当时股本/市值、公司行动、PIT 股票池、借券费率/可借量。
Compustat 标准版是重述数据，必须 PIT/Snapshot 版；起步 Sharadar/Norgate + Polygon 拼装或 EDGAR 自建基本面；借券 S3（合同核实 PIT 宣称）。

### 文本打分流水线
结构化 schema + 证据片段引用，无证据分数作废；落表为普通字段（model_id / prompt_version / schema_version / scored_at）；模型升级不回溯重打历史；匿名孪生对照做污染报警；前向积累从第一天开始。

## 因子层

- 假设优先协议：LLM 每代输出结构化 JSON——经济机制、DSL 表达式、预期符号、预期期限/衰减、失效条件、与已知因子预期相关性。评估前锁定，事后改故事 = 新试验计数。
- DSL 受限文法：字段白名单（带单位/方向/PIT 滞后元数据）、窗口离散集合 {5,21,63,126,252}、rank/zscore/中性化为原语、AST 节点 ≤15、字段 ≤3、自由参数 ≤2、交互 ≤1。
- AlphaAgent 三重正则（AST 原创性 + 假设对齐 + 复杂度）+ 数值相关性门（与因子库 |ρ|>0.7 视为变体）。
- 种子因子库：价值/动量/质量/投资/低波/修正/文本/流动性/做空各 3–6 个经典定义，做爬山起点与拥挤参照；FF5+动量做暴露归因基准。

## Eval 层（先建，后接 LLM）

### 指标（周频 / 5 日口径）
- Rank IC（5 日 forward return）、ICIR、t_NW（周频非重叠 + NW L=4；日频采样评估会虚高 t 约 √5 倍，禁用为主指标）。
- 五分位单调性、衰减曲线 IC(h)、体制条件 IC、暴露归因、边际 IR 增量。
- 成本模型进适应度：半价差 + Y·σ·√(Q/ADV)（Y≈0.5）+ 逐股借券费。周换手 50% + 10bp/美元 = 5.2%/年拖累。
- 三档 AUM 净 Sharpe；借券费 >10% 年化默认禁空。

### 接受阈值（工程建议起点，安慰剂校准后冻结）
| 关卡 | 入围 | 上线候选 |
|---|---|---|
| Mean IC (5d) | ≥0.018 | 符号一致 |
| ICIR（周） | ≥0.20 | ≥0.20 |
| t_NW | ≥3.5 | ≥4.0 或 DSR≥0.99 |
| 净 Sharpe | ≥0.6 | ≥0.5 + paper ≥3 个月 |
| 周单边换手 | <50% | 与成本模型一致 |
| 成本占毛收益 | <50% | <50% |
| PBO（整批） | <0.35 | <0.2 |

### 多重检验与试验账本
Append-only 账本计数一切：被拒提案、窗口变体、符号翻转、子样本/holdout 查看。
Bonferroni z：N=1000→4.06，N=10000→4.57；BH-FDR q=0.10 批量筛选；DSR ≥0.95 入围 / ≥0.99 上线；PBO>0.5 整批拒绝。季度试验预算预先锁定，耗尽即停等新数据。

### 隔离三层
1. 数据 PIT：bitemporal + as-of join，时间旅行测试进 CI。
2. 样本：train（聚合分档反馈）/ validation（里程碑门，只回通过/未通过）/ holdout（封存，人触发，查看计数）。
3. 模型记忆：holdout 在提案/打分模型 cutoff + 6 个月缓冲之后；匿名对照；DSL 无 ticker 字面量；反馈限流（每代至多约 20 候选获反馈）。

### 安慰剂校准
1000 随机 DSL 表达式跑全流水线，入围率须 <1%；标签打乱 IC 以 0 为中心；未来字段作弊版 IC 应显著更高（否则正常版已泄漏）；种子因子回放量级与文献一致。

## Hill climbing / RSI 环

- 状态 = 版本化配置（git）：因子 AST + 假设 + 组合规则 + evaluator 版本 + 数据快照 + 账本位置。
- 变异一次一变量：字段替换 / 窗口 / 变换 / 加删因子 / 交互 / 新假设。组合权重由确定性优化器定，LLM 不碰权重数值。
- 适应度 = LCB_net_IR（扣成本、扣多重检验下置信界）− 拥挤/复杂度/换手/暴露/成本占比惩罚；硬约束违反即淘汰记失败码（SIGN_FLIP / NONMONOTONE / COST_EATEN / BORROW_ILLUSION / EXPOSURE_PROXY / REGIME_LOTTERY / TAIL_DRIVEN / TOO_CORRELATED）。
- 接受需超 incumbent + ε；validation 里程碑门失败回滚。
- 失败记忆结构化：LLM 提案前必须引用相关失败条目并说明本次如何不同。
- 起步单路径；中期 4 条家族山脊并行（价值/质量、动量/修正、文本事件、微结构/做空），bandit 调度；连续 30 代无接受或与种子库相关 >0.85 触发大跳/重启。

## Fundamental research 系统整合（2026-12-24 已读完）

系统实况：AI 辅助 equity research + 策略评估平台，research only 不下单。核心纪律 PIT + append-only evidence：每条 strategy line 是冻结版本化假设，只用决策时点信息、对照 stated benchmark、扣 stated costs、stated window 判分，永久 ledger。11 条 lines，含 Deep view（full research）+ Deep view blind twin（仅 market data，ablation 测基本面层增量）、Single-stock news at the open、Guidance raises/cuts、Investor-day premium 等。约 169 datasets：Databento/Tiger/ThetaData 行情（股票/期权/ETF/指数/期货/crypto，1min/5min bars、quotes、期权链/Greeks）、SEC/公司文件语料约 795K docs、Benzinga 新闻、宏观/FX/商品、Analytics 衍生 features（6 families / 15 tables / 164 features）。多数数据到 2026-12-23/24，少数 stale 到 2026-08-04。Markets breadth 234 只。Data API 可导出 CSV/Parquet/JSONL（最多 4 并发），但无 API keys、只有浏览器 session，无人值守同步需 service credential。无交易 API。strategy scores 内部公式未文档化。

整合方式：
- 定位 research-signal layer，非执行场所。按 line 节奏拉 signals/scores/features，key = (line, frozen version, decision timestamp, symbol) 保 PIT，落表为 DSL 字段同过 evaluator。
- Blind twin 是现成 A/B：Deep view vs blind twin 的差 = 基本面研究层增量，直接决定 cross-sectional 给研究层多少权重。
- 一周持仓：相关 lines 信号按 5 交易日 forward return 重新评估 IC/成本，不沿用 line 原窗口判分。
- 价格面板已在系统内（Databento 等），面板层问题从"有没有"转为：PIT 质量（复权/退市/当时股本）、breadth 234 只是否够 cross-sectional（大概率要扩到流动性前 1000+）、借券数据有没有、score 公式文档化、service credential。
- 历史 score 若由当前 LLM 知识生成则回测污染：前向积累 + paper 验证，历史只当假设生成器；frozen version + ledger 已有，污染边界按 version 冻结时点切。

## 路线图

- 先跑现有 234 只（FongFong 2026-12-24 定）：data team 约两周后加入，扩 2,500 只和外部数据源采购等 data team。接口按 universe 无关设计，234 只验证环路，扩围只换数据不换架构。
- Phase 0（1–4 周）：语料审计、实体解析 v1 + 金标、面板层、评估器 + 账本 + 安慰剂校准、旧策略尸检。验收：种子因子量级对、时间旅行/标签打乱通过、随机入围率 <1%。
- Phase 1（5–8 周）：最小爬山环，单路径、周频/5 日、流动性池、每代约 20 候选共 30–50 代。
- Phase 2（9–12 周）：文本事件 sleeve 打分落表、匿名对照、cutoff 后验证；fundamental research score 前向接入。
- Phase 3（13–16 周）：家族种群、拥挤指标、CPCV 终审。
- Phase 4（17 周起）：holdout 终审 + paper ≥3 个月 → 小资金实盘 → 扩容复核。

## 待确认

1. 面板 PIT 质量（复权/退市/当时股本）、借券数据有无、breadth 234 只扩围方案
2. Universe：FongFong 2026-12-24 定后面添加 2500 只股票（现 breadth 234）。分层：核心池（文本覆盖密）+ 扩展池（面板/事件信号），流动性分层定成本与仓位上限。
3. 多空 vs 多头倾斜、借券渠道、执行券商
4. 资金规模量级
5. strategy scores 公式文档化、Data API service credential
