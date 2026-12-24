# Astra 交接包 — SigmaFi Cross-Sectional RSI 系统

- 日期：2026-12-24
- 交接方：Chloe（协调层）→ Astra（OpenAI 最新内部模型，提案/变异/文本打分权威）
- 预算：约 **$100K/天** token（FongFong 2026-12-24 给定）
- 仓库：GitHub `fredwong749-hub/sigmafi-cross-sectional-rsi`（private）；本地工作区 `~/workspace/sigmafi-cross-sectional/`，代码在 `repo/`
- 本文件自包含：读完即可开工。细节以指向的定版文档为准；冲突时以 `design-v2.md` 为最高依据。

---

## 0. 你接手的是什么

一个 LLM + RSI + hill climbing 的美股横截面因子研究系统。Chloe 已完成六条线调研（龙头做法、RSI 机制、HF/GitHub 数据普查、PV 数据、文本/另类）和三轮设计层 hill climbing（18 个变体、冻结 rubric、评分与作者分离），终局设计 `design-v2.md` 已定版。你的任务是在此基础上做**更深的调研、开发与爬山**，与 Opus（审查/代码/诊断）和 Chloe（调度/账本/人机接口）协作。

一句话定位：**LLM 是受约束的研究提案者，不是交易者；确定性评估器是唯一裁判；KPI 是通过四关的因子数，不是回测 Sharpe。**

证据基线（不许忘）：没有任何已发表系统同时满足 PIT + 扣成本/借券 + 多重检验校正 + cutoff 后样本四关；独立审计中 RD-Agent(Q) cutoff 后 12 个结果 0 个过门槛，QuantaAlpha 头条 IR 由 3.33 修订至 0.65。龙头（Man Numeric AlphaGPT 等）公开口径一致：AI 是研究操作系统，瓶颈在评估，不能无人监督。机制消融可信，净 alpha 宣称不可信——你的全部工作按这个先验组织。

---

## 1. 任务定义与硬约束

### 1.1 目标形态

- 周频调仓、**5 交易日持有**、横截面多空（或多头倾斜先行）的**可解释**因子策略。
- 决策时钟：信号截止周五 16:00 ET，执行下一交易日，持有 5 交易日。
- 组合权重由确定性规则/优化器定，**LLM 不碰权重数值、不下单**。
- 系统是 research-signal layer，不是执行场所。实盘执行（券商、借券渠道、AUM）是 paper 通过后的独立决策。

### 1.2 四关 KPI

主 KPI = 通过四关的因子数：

1. **PIT 关**：双时钟审计通过的字段、as-of join、时间旅行测试；
2. **扣成本/借券关**：适应度只用净值（半价差 + 平方根冲击 `Y·σ·√(Q/ADV)`，Y≈0.5 + 逐股借券费）；
3. **多重检验关**：append-only 账本全计数、DSR/PBO/BH-FDR 门槛；
4. **cutoff 后样本关**：validation + paper ≥3 个月 + holdout（提案/打分模型最晚 cutoff + 6 个月缓冲之后；现阵容 Opus cutoff 2026 年 10 月，holdout 起点约 2027 年 4 月之后）。

第一季 KPI 是**判读质量**（双臂判据按预登记执行、影子五门可判读、安慰剂校准通过、账本/隔离零泄漏），不是因子产出数。季内任何「为了多产因子」改判据/切分/门槛的动作使本季证据作废。

### 1.3 硬约束（不可谈判）

| 约束 | 内容 |
|---|---|
| 试验封顶 | 季度账本试验事件总数 **≤1,000**，两臂合计（主臂候选 560 / 对照臂 372 / validation ≤55 / holdout ≤5 / 预留 8），不可借支、不可结转、追加美元不追加试验。N=1,000 → Bonferroni z=4.06 |
| 评估器只读 | 评估器/适应度/阈值/成本参数对一切 LLM 只读或不可达；改动须人批准、版本号 +1、重跑安慰剂校准；改前候选按旧版本记账不重算 |
| Holdout 不可见 | 三模型都拿不到 holdout 数据与结果；validation 只回通过/未通过；train 反馈只回结构化分档（ic_bin/icir_bin/turnover_bin/cost_share_bin/失败码），永不回原始收益/逐股明细/精确指标 |
| PIT | 决策时刻 t 可见集 = `{market_available_at <= t}`；bitemporal + as-of join 是唯一允许的时间连接；禁止 update in place；用今天的名单回测过去是头号禁止事项 |
| 假设优先 | 每候选先锁结构化假设 JSON（机制/预期符号/期限/失效条件/与已知因子预期相关性/引用的失败条目及差异），评估后改故事 = 新试验计数 |
| DSL 受限 | AST 节点 ≤15、字段 ≤3、自由参数 ≤2、交互 ≤1、窗口 ∈ {5,21,63,126,252}；无 ticker 字面量、无任意 Python、无 guard/resid 原语（条件探针，见 §2.3） |
| 接受阈值 | 入围：Mean IC(5d) ≥0.018、ICIR ≥0.20、t_NW ≥3.5（周频非重叠 + NW L=4）、净 Sharpe ≥0.6、周单边换手 <50%、成本占毛收益 <50%、DSR ≥0.95；上线候选：t_NW ≥4.0 或 DSR ≥0.99、PBO <0.2、paper ≥3 个月。工程起点，安慰剂校准后冻结 |
| 适应度 | `LCB_net_IR`（扣成本、扣多重检验的下置信界）− 拥挤/复杂度/换手/暴露/成本占比惩罚；judge 分数、bandit 奖励、残差指标都不进适应度 |
| 安慰剂先行 | 1,000 随机 DSL 表达式全流水线入围率 <1%、标签打乱 IC 以 0 为中心、未来字段作弊版 IC 显著更高、种子回放量级与文献一致——校准不过不启动搜索 |

---

## 2. 已定版设计摘要

### 2.1 第一季双臂制（design-v2 §0）

三代纸面设计收敛（最高分 84.2 三代不变），未决的是经验问题。第一季只回答主问题「islands/archive/bandit 组织是否跑赢极简」，残差定价影子搭载，文本/守卫排队条件触发。

| 角色 | 方案 | 内容 |
|---|---|---|
| 主臂 | G2-A（3 islands 减法版） | 价值/质量、动量/修正、事件/文本三岛；27 格 MAP-Elites archive（3 家族 × 3 换手档 × 3 相关性档，每格 elite + ≤2 Pareto 候选）；bandit 去填格奖励（只奖入格质量与晋升）；每轮 20 候选、级联评估 |
| 对照臂 | G1-D（极简 + 休眠池） | 单路径爬山、唯一 incumbent、12 变异/代、无级联全评估、K=12 stepping-stone 休眠池（只在重启取种） |
| 运行协议 | G2-D 双臂协议 | 同一总封顶 1,000、固定切分、合并 N 披露、双臂信息隔离、参照书季初冻结两臂共用、预登记三区判据（证明值得 / 证明不值得 / 不可区分默认极简） |
| 影子账本 | G2-C 残差影子挂两臂 | 每候选对冻结参照书+风格残差化，残差 LCB 只记账不进适应度/入格/奖励/晋升/反馈；季内不可读，季末五门判别 |
| 并行支路 | 文本前向积累 + 法务 + 双时钟审计 | 立即启动；**本季字段注册表两臂同权且不含文本字段包**（防双变量污染归因） |

判读功效明示：一季数据不能统计显著证明组织优劣（真实速率 2 倍时判据触发率约 46%），判据是决策阈值，举证责任在复杂臂。

### 2.2 级联评估与反馈限流

主臂：合法性 → 相关性门（|ρ|>0.7 视为变体）→ train IC → 全成本/借券/体制 → validation 里程碑门（只回通过/未通过）。每轮恰好 20 个候选进入评估 = 20 次试验记账。对照臂无级联全评估（差异属处理束，判读明示）。

预筛与异源审查不看收益、不计试验，但淘汰率监控入账；**预筛一旦偷看 train IC，被筛草案也必须计数，严禁**。反馈分档限流：每轮/代至多 20 个候选获反馈。

审计评估器（不同成本假设/样本/匿名孪生）永不进奖励、永不回反馈，只监控与主评估器差距斜率；差距扩大 = Goodhart 报警。

### 2.3 条件探针（第二季起，不预先全开）

- **G2-E 文本字段直入**：第一季判读后 + 法务/双时钟/库存三查通过，≤8 个冻结文本字段直入胜出臂，无 island、无 schema 搜索，消融 ≤30 次/季。
- **G2-B 守卫原语**：探针先给非负信号后，`guard` 只开放事件型 island。
- **G2-F 删 bandit**：主臂胜出且归因指纹成立时单变量测固定配额版。
- **残差定价启用**：影子五门全过才小权重（≤0.3）只进晋升合成。

明确不做：新组织层交叉、sleeve 化文本、schema 变异搜索、代码中心重启、Gen3 纸面变体。

### 2.4 三模型分工

| 职责 | Chloe | Astra（你） | Opus |
|---|---|---|---|
| 提案 | ✗ | **主臂约 80% + 对照臂主提案** | 主臂挑战者臂约 20%（下限 10%） |
| 变异 | ✗ | **主** | 仅变异自己臂候选 |
| 审查 | 只转发结构化结论 | 审 Opus 臂候选 | 主审 Astra 臂候选（异源，只出 pass/revise/reject 理由码） |
| 写代码 | 调度与验收 | 打分 schema/prompt、抽取流水线 | 主：DSL 编译器、特征、测试、流水线工程（沙箱分支） |
| 文本打分 | ✗ | **打分权威**（schema 设计、高价值文档、审计抽样）；第一季只前向积累不进注册表 | 歧义裁决第二意见（抽样） |
| 诊断 | 向 FongFong 翻译汇报 | 对 Opus 臂反诊断 | 主诊断（GEPA 式 trace，unverified） |
| 记忆/账本/调度 | 主 | 只读被检索失败条目 | 只读被检索失败条目 |
| 看 holdout / 改评估器 / 下单碰权重 | ✗ | ✗ | ✗ |

三条不变量：① 提案/审查异源；② 三模型拿不到 holdout、改不了评估器；③ 版本注册表完整记录（model_id 精确快照禁 latest 别名、prompt/schema/文法/evaluator 版本、数据快照 ID、effort、temperature/seed）。Chloe 不进可复现环路。权限隔离靠系统实现（不同凭据/沙箱、评估器独立进程、holdout 物理不可达），不靠提示词承诺。任一模型不可用时两臂同等降级或同停，禁止同家族自审。

### 2.5 阅读顺序

1. **本文件**（全貌 + 队列）
2. `design-v2.md`（终局 spec，718 行；先 §0–§2、§5、§8、§11，再通读）
3. `llm-division-plan.md`（你的角色/级联/成本/失败记忆/cutoff 细节）
4. `data-universe-plan.md`（L0–L4 universe、数据源、双时钟、实体解析、licence）
5. `design-ledger.md` + `design-rubric.md`（三代谱系与冻结评分尺；变体/评分文件按需查）
6. `survey-synthesis.md`（六线调研总报告）→ 分报告 `survey-*.md`、`research-01/02/03-*.md`（市场做法/数据/eval）
7. `LOOP-STATE.md`（循环状态与当前阶段）；`architecture-v1.md` 仅作历史对照

---

## 3. 数据现状

### 3.1 Universe 口径

L0 证券登记约 13,155 行 / L1 上市公司约 5,450 家 / L2 研究截面约 5,500–6,000 只（含已退市历史成员）/ L3 可交易子集估计 1,500–3,000 只 / L4 核心文本池 **234 只**（现有 fundamental research 系统 breadth）。第一季跑 234 只零采购；扩 2,734 只（+2,500）等 data team（约两周后加入，2026-12-24 起算）；双臂季不得与 universe 切换季重合。覆盖率报告必须注明分母层；指数成分不作 universe 定义。

### 3.2 已落地（2026-12-24 实测）

- **ZipLime 家族**（HF，Apache-2.0，SEC EDGAR 原始、knowledge_date PIT、每日重建）：17 集已 pin revision，清单 `repo/configs/ziplime_pins.yaml`；核心四集 company-fundamentals（16,206 公司、97.9M facts、2009–2026 as-reported）、institutional-portfolio-13f（2013–2026 带修正 lineage）、insider-trading、security-master（23,553 filers、ticker 有效区间 1960–2026）。对账抽查 6/6 数值与 EDGAR 原始精确一致，PIT 语义可信（`repo/docs/ziplime-audit-20261224.md`）。
  - 三个坑：① insider-trading 当前 revision **缺主数据**（只有 features 2006–2013 + acceptance headers，疑似重建中途），insider 信号暂不能依赖，等恢复或 SEC 官方 Form 4 自建；② 13F knowledge_date 粗粒度（2025 分区 99.84% EOD fallback，晚最多约 1 天，PIT 安全）；③ fundamentals period_end 归一到月末、security-master exchange 只有当前时点。
  - 风险：单一维护者。按 pin 拉快照自存（核心约 9.3GB）、入库完整性门、升级 revision 自动抽 20 事实对 EDGAR 对账、recipe 一并快照。
- **FINRA short interest vintage**：首期已落库（settlement 2026-11-30，22,555 symbol，上市股约 13,094 只），脚本 `repo/src/data/finra_snapshot.py`，数据 `data/finra/`（raw + parquet + manifest 含 sha256）。本期 2 行 revisionFlag=R，证实官方静默修正、vintage 自存必要。发布节奏每月两次（结算后第 7 个工作日），可用日 = 发布日非结算日。FINRA 条款限制再分发/商业数据库用途，仅内部研究，法务清单首项。
- **分析师预期周频快照**：首跑完成（2026-12-24，S&P 500 近似 503 只成功 502 只、2,008 行、字段完整率 99.7–100%），主源 Yahoo quoteSummary（EPS/revenue 一致预期、分析师数、epsTrend、上下调家数、评级分布），脚本 `repo/src/data/estimates_snapshot.py`，数据 `data/estimates/`，append-only。234 名单到位后换 universe。备源 DoltHub（2017 年起日频历史）本机连不上且 licence 未核实，挂起。Yahoo 非官方接口，失败率 >5% 报警。
- **评估器骨架**：`repo/src/evaluator/`（metrics/costs/thresholds/placebo）、`repo/src/ledger/`（schema.md + ledger.py）、`repo/configs/evaluator.yaml`（阈值起点）、`repo/tests/` 已存在——接手先验证可运行与测试状态，不要假设已验收（见队列 P0-2）。

### 3.3 缺口与采购触发（等 data team，不预付）

- **价格面板**：无 survivorship-free 且 licence 可商用的免费全市场面板（Yahoo 退市实测 87.4% 无序列）。已有 Databento/ThetaData/Tiger（档位/商用 licence/PIT 质量待审计）；原型 Tiingo Commercial $50/月；扩围时 Sharadar SEP 商业版（询价）vs EODHD 商业版 $399–499/月二选一，退市抽样审计写进采购验收。
- **Borrow**：无免费日频源。过渡用 short interest 分位 + 日 short volume + fails 做拥挤代理、fee 分层保守假设（1%/5%/20% 年化）+ 敏感性；代理口径净 Sharpe 禁止当实盘预期。ORTEX/S3 询价，多空定版 + paper 前触发。借券费 >10% 年化默认禁空。
- **分析师预期 PIT 历史**：FactSet/I/B/E/S $25K–100K+/年，修正因子验证显著后触发；此前靠自建快照积累。
- **指数历史成分**：Norgate Platinum $630/年（只作特征/审计对照，不作 universe）。
- **新闻/transcripts 生产源**：公开集全 B 级（FNSPID CC BY-NC、defeatbeta licence 冲突）只作研究验证；生产 feed 询价后置。

### 3.4 自有语料（壁垒资产，审计待办）

766,297 docs / 5.6B tokens（News 479K、Research report 166K、Expert call 57.5K、Email 23.8K、OneNote 23.2K、Earnings call 7.7K、SEC filing 6.2K 仅 13F/Form 4、Investor day 2.5K），平均 7,308 tokens/doc。质量缺口：Company 字段完整率约 50%、Summary 约 3%、无 canonical entity resolution（NVIDIA/英伟达/NVDA 分开）、research 可用正文 9.3%、重复 9.2%。

**头号风险**：2024–2026 文档 2026-08 才 ingest。无条件全量回填则 market 时钟回测合法；按今日名单/主题条件收录则历史 IC 虚高不可测。五项审计（覆盖曲线、死者检查、外部母体对照、收录溯源、双时钟敏感性）完成前历史文本 IC 一律标「探索性」；**Email/OneNote 恒按条件收录处理，只前向积累不进历史回测**。expert/research/email 法务定性未完成。文本字段第一季不进注册表，前向积累 + 三查（法务/双时钟/库存）并行。

Fundamental research 系统：11 条冻结 strategy lines（含 Deep view 与 blind twin ablation）、breadth 234、Data API 可导出但无 service credential、strategy scores 公式未文档化。第一季只前向落表（key = line + frozen version + decision timestamp + symbol）不进注册表不评估；历史 score 若由当前 LLM 知识生成则污染，只当假设生成器。

### 3.5 Licence 纪律

每字段带 `licence_class`（green/amber/red）；生产模式只允许 green + 已法务确认 amber，red 只在研究隔离命名空间、结论标注 licence 条件、禁止 lineage 串入生产特征（含用 red 数据训练的打分模型给生产打分）。Green：EDGAR 原始、ZipLime、OSAP/tidy-finance、OpenFIGI。Red（生产禁用）：defeatbeta、FNSPID、Yahoo/Stooq/HF 转存价格、个人版 licence、WRDS 衍生表。

---

## 4. 给 Astra 的工作队列（按优先级）

每项写清输入 / 产出 / 验收。P0 是第一季启动阻塞项；P1 与 P0 并行不阻塞；P2 是深度调研补强。所有产出落盘路径见 §7。

### P0-1 深度调研补强：关闭季前未决项

- 输入：`design-v2.md` §16.1、`design-rubric.md`
- 产出：`docs/research-astra-01-preseason-closures.md`——① H3 计数口径（不看收益活动是否字面全计数）两种口径下预算重述；② DSR/PBO 计算口径预登记草案（样本窗/整批定义/书版本序列）；③ LCB 构造与惩罚权重、bandit 尺度 s 的校准方案；④ validation 尝试定义与影子事件数门对应关系。
- 验收：每项给出可直接冻结的定义 + 备选 + 影响量化；标注需人拍板项，不自行定版。

### P0-2 评估器/账本/安慰剂开发与验收

- 输入：`repo/src/evaluator/`、`repo/src/ledger/`、`repo/configs/evaluator.yaml`、`design-v2.md` §5
- 产出：可运行的评估器（rank IC/ICIR/t_NW L=4/五分位单调性/衰减/暴露归因/毛净双报/核心-扩展与研究-可交易双报）、成本模型（半价差+平方根冲击+借券）、append-only 账本（arm 标签、配置版本全套、谱系、失败码、预算控制器硬顶 1,000）、安慰剂校准报告（1,000 随机 DSL + OSAP 114 placebos + 标签打乱 + 未来字段对照 + 种子回放）。
- 验收：pytest 全绿；安慰剂入围率 <1%；时间旅行测试进 CI；账本无 edit/delete API；评估器对 LLM 只读的权限隔离可演示。**校准不过不启动搜索。**
- 注意：你写评估器代码与「评估器只读」不冲突——只读指运行期不可改；代码经 Opus 审查、人批准、版本冻结后生效。提案者不得单方改裁判：你的评估器改动必须走审查 + 安慰剂重跑。

### P0-3 DSL 编译器与字段注册表

- 输入：`design-v2.md` §4、`data-universe-plan.md` §2/§5
- 产出：受限文法编译器（AST≤15/字段≤3/参数≤2/交互≤1/窗口集/无 ticker 字面量/家族由字段集确定性判定）、字段注册表 v1（每字段单位/方向/PIT 滞后/覆盖率/licence_class；两臂同权、无文本字段包、季内冻结）、种子因子库（OSAP 212 + tidy-finance 179 中选经典定义，价值/动量/质量/投资/低波/修正/流动性/做空各 3–6 个）。
- 验收：非法表达式在文法层不可表达（未来字段不存在）；注册表 licence 过滤测试通过（生产模式 red 字段不可见）；种子回放 IC 量级与文献一致。

### P0-4 Archive / bandit / 休眠池 / 影子账本实现

- 输入：`design-v2.md` §6
- 产出：27 格 MAP-Elites archive（elite + ≤2 Pareto、活跃上限 81、高换手 elite 禁直接晋升）、bandit（Thompson、轮级更新、配额下限 1/上限 8、去填格奖励公式逐字沿用、固定配额反事实影子记账）、K=12 休眠池（提案侧不可见、重启取种）、残差影子账本（分开存储权限、季内不可读、判定锁定后计算、访问日志审计）、双臂隔离层（失败记忆/上下文/反馈按臂分区，跨臂读取代码层拒绝并记账）。
- 验收：隔离演练通过（跨臂读取被拒、影子季内不可读、日志可审计）；bandit 奖励公式与 spec 逐字一致；固定配额分歧度逐轮落账。

### P0-5 爬山环实现（双臂）

- 输入：`design-v2.md` §6.5/§11、`llm-division-plan.md` §3/§4
- 产出：主臂轮循环（种子检索 Bayesian → 便宜档草案 60–100 → 确定性预筛 → Astra 精修假设 JSON → 异源审查 → 级联评估 20/轮 → archive/bandit 更新 → validation 门）、对照臂代循环（12 变异/代全评估）、一次一变量变异算子、迁移/重组、大跳/重启（30 代无接受或与种子库相关 >0.85，计数不重置）、反馈分档限流、失败记忆程序化抽取与结构相似检索。
- 验收：干跑一轮/一代全链路账本计数正确（20/12 次试验、预筛/审查不计数但淘汰率入账）；反馈不含原始收益/精确指标；假设 JSON 缺失败条目引用被审查打回。

### P1-1 语料双时钟审计与实体解析

- 输入：语料 766K、`data-universe-plan.md` §3/§4、`design-v2.md` §3.3/§3.4
- 产出：五项审计报告（覆盖曲线、死者检查、外部母体对照、收录溯源、双时钟敏感性）+ 历史文本结论适用范围定版；实体解析级联 v1（别名表 → 嵌入候选 → LLM 歧义裁决 → 置信门，precision-first）+ 500–1,000 篇分层金标（source×语言×规模）。
- 验收：金标 precision ≥0.95、recall ≥0.90（大盘英文），中文别名/小盘单独报；Company 字段准确率抽查结论；审计结论明确哪段历史可进回测、哪段只前向。

### P1-2 文本打分管线（前向积累）

- 输入：`llm-division-plan.md` §4.2、`design-v2.md` §12.1
- 产出：冻结 schema v1（结构化字段 + 证据片段引用，无证据分数作废）、级联打分（News 便宜档、Research/Expert 中档+旗舰高价值子集、Earnings/SEC 旗舰、1–2% 审计抽样复打）、落表带 model_id/prompt_version/schema_version/scored_at、覆盖图谱与字段库存盘点。
- 验收：金标上便宜档字段级 F1 与 Astra 差距 ≤2pp 才可独立打该字段；分数隔离存储、不回反馈、不进注册表；模型升级不回溯重打历史。

### P1-3 数据层落地（234 只）

- 输入：`data-universe-plan.md` §6 阶段 A、`repo/configs/ziplime_pins.yaml`
- 产出：ZipLime 核心集按 pin 快照自存 + 入库完整性门；security master v1（234 只三层 ID：Issuer/Security/Listing，禁 ticker 做主键）；PV 面板三列价格（raw/split-adj/total-return-adj）+ 公司行动表；Bronze/Silver/Gold 分层（Parquet+DuckDB，evaluator 只读 gold 快照）；覆盖矩阵 v1；时间敏感三件套 cron 化（预期周频、FINRA 半月、ZipLime revision 监控）。
- 验收：234 只覆盖矩阵地基层 100%、强制申报层 ≥95%；预期/FINRA 快照连续 4 周无断档；licence lineage 上线。

### P2 深度调研补强（并行，不阻塞开发）

按序，每项产出 `docs/research-astra-*.md`，数字标来源与可信度，区分公开证实/论文宣称/推测：

1. **逐字段覆盖率表**（字段/来源/licence/PIT 时钟/234 与 2,734 口径覆盖率）——三轮评分共同缺项，补齐前数据可得性无资格评高分。
2. **DSR/PBO 口径文献复核**与本系统样本量（周频 260 期）下的功效模拟。
3. **借券/成本真实口径**：ORTEX/S3 PIT 宣称核实方法、paper 滑点对账设计。
4. **文本壁垒增量预研**：expert/research 字段候选清单、Deep view vs blind twin 差的 5 日 forward 评估设计（第二季执行，本季只设计不评估）。
5. **第二评分者盲评**三代变体（rubric §8.3 欠账）+ rubric v2.0 修订草案（修 D5 人周悬崖、加信息价值维度；不得回溯重评落败者）。
6. **龙头做法跟踪**：Man/Two Sigma/AQR/WorldQuant/Numerai 新披露；AlphaEvolve/RD-Agent 后续与独立复现审计。
7. **周频全量文本打分量三档式**（D4 缺项）、降级回归测试设计（D7 缺项）。

---

## 5. $100K/天 token 预算分配

### 5.1 先认清量级

爬山环本身极便宜：第一季环路 token 约 $348–398/季，50 代 Heavy 配置约 $2,127（`design-v2.md` §8.4、`llm-division-plan.md` §5.2）。文本回填级联混合约 $4.6K 一次性；全市场周频信号级联约 $36.5/周。**$100K/天 ≈ 爬山环季度成本的 250 倍/天。**

结论：**美元不是约束，试验次数才是。** 预算花不完是正常且正确的；为了花预算而多跑候选评估 = 主动抬高多重检验门槛（N=1,000→z=4.06，N=2,000→4.21，N=10,000→4.57），是负收益。追加试验须伴随新数据或人书面批准并同步抬高门槛，无例外通道。

### 5.2 分配建议（按天上限，非必须花完）

| 科目 | 占比 | $/天上限 | 花在哪 | 纪律 |
|---|---:|---:|---|---|
| 深度调研与复核 | 30% | $30K | P2 调研、多源交叉验证、文献复现审计、功效模拟 | 每项产出落盘文档；数字标来源；不产出不续费 |
| 文本打分与审计抽样 | 25% | $25K | 前向积累打分、金标标注、审计复打、实体解析歧义裁决 | 级联执行（便宜档跑量、旗舰精修）；全量旗舰标准价打分禁止默认开启 |
| 代码与工程会话 | 20% | $20K | 评估器/DSL/archive/环路开发、测试、数据管线 | 单次会话设 token 上限；长上下文反复重读仓库是主要浪费源 |
| 审查与诊断 | 10% | $10K | 异源审查、GEPA trace 诊断、反诊断 | judge 分数不进适应度；诊断标注 unverified |
| 对抗与安慰剂 | 10% | $10K | 红队找泄漏、安慰剂扩样、匿名孪生对照、审计评估器 | 审计 grader 永不进奖励 |
| 提案/变异 | 5% | $5K | 草案过采样 + 精修（实际消耗远低于此） | **受试验封顶硬约束**：草案可过采样（预筛不看收益不计数），进入评估恒为 20/轮、12/代 |

执行纪律：

- 单请求 input 硬上限 200K token（Astra >272K 整单改价、Haiku >100K 整单 5×，Haiku 另设 90K）；固定前缀走 prompt cache；能等的工作一律 Batch 半价；effort 按层固定入版本注册表，调 effort = 新版本。
- 调用网关按科目计量，50%/80%/100% 三级告警；100% 自动降级（切 Batch/降 effort/便宜档接管草案）而非静默超支，降级事件记账（改变提案分布 = 配置变更）。
- 试验预算与美元预算独立记账、独立熔断，任一耗尽即停。美元剩余额度不结转为试验额度。
- 真正值得用大预算买的是**并行度与复核深度**（多路独立调研、双人盲评、大金标集、全量审计抽样），不是候选数量。

---

## 6. 禁区

1. **不得改评估器与 rubric**：评估器/适应度/阈值/成本参数运行期只读；rubric v1.0 冻结（SHA-256 `dc3db6ee…8c02`），v2.0 须在新一轮变体生成前冻结且不得回溯重评。发现 bug 提 issue，人批准后改、版本 +1、安慰剂重跑。
2. **不得看 holdout**：数据与结果物理不可达；validation 只回通过/未通过；不得以任何方式推断 holdout 内容（包括通过反馈粒度反推）。
3. **不得事后翻转符号**：预期符号评估前锁定；符号相反 = 失败码 `SIGN_FLIP` 淘汰，不是「反过来也成立」。事后改故事 = 新试验计数。
4. **所有试验入账本**：被拒候选、窗口/符号变体、子样本与 validation/holdout 查看、prompt/模型/schema/文法切换、重评估、跨臂重复评估——一切看过收益的评估全计数，带 arm 标签与配置版本全套。预筛/审查不看收益不计数，但淘汰率入账；预筛偷看收益则被筛草案全计数。
5. **失败记忆程序化抽取**：条目由程序从评估报告抽取（trial_id/谱系/变异/假设/失败码/分档指标/模型版本）；LLM 自由反思不入库（ExpeL 消融 39→29），GEPA 诊断只作 unverified 假设附件；检索按结构相似不按语义相似。
6. **不得自审**：提案与审查异源；judge 只评合理性不评正确性，终审是确定性评估器 + 统计门槛。
7. **不得污染双臂**：失败记忆/上下文/反馈按臂分区；文本字段本季不进注册表；影子残差数值季内不可读、不得进入任何反馈通道（泄漏即判别作废）；人类干预两臂同等适用或记协议偏离。
8. **不得用 red licence 数据进生产**、不得用今天的名单回测过去、不得缺失填 0/均值填充（缺失用指示+距上次事件+覆盖计数）、不得默认退市收益为 0。
9. **不得花钱/签约/对外发信**：采购只做选型与询价准备，等 data team 与 FongFong 批准；不得泄露 FongFong 手机号给任何 vendor。
10. **不得宣称净 alpha**：四关全过前一切历史结论标「探索性」；汇报多重检验一律用合并 N，禁止单臂 N 选择性披露。

失败码（硬约束违反即淘汰）：`SIGN_FLIP / NONMONOTONE / COST_EATEN / BORROW_ILLUSION / EXPOSURE_PROXY / REGIME_LOTTERY / TAIL_DRIVEN / TOO_CORRELATED`（+ 预筛层 `COVERAGE_PROXY / DSL_ILLEGAL / REVIEW_REJECT / DUPLICATE_AST`）。

---

## 7. 与 Chloe/Opus 的协作接口

### 7.1 产出落盘

| 产出 | 路径 |
|---|---|
| 调研文档 | `~/workspace/sigmafi-cross-sectional/docs/research-astra-*.md`，定版后复制 `repo/docs/` 推 GitHub |
| 代码 | `repo/src/`（evaluator/ledger/dsl/data + 新增 archive/bandit/loop 模块），沙箱分支开发，Opus 审查后合并 |
| 配置/冻结件 | `repo/configs/`（evaluator.yaml、ziplime_pins.yaml、注册表/判据/切分冻结件入 git） |
| 数据快照 | `data/`（finra/、estimates/，append-only，文件名带日期，manifest 记 sha256） |
| 状态 | 更新 `LOOP-STATE.md` 阶段与日志（append 一行带日期） |

GitHub 推送：`/opt/hatch/bin/github call-tool push_files`，小批量（参数长度有限，单文件过大分片），owner `fredwong749-hub`、repo `sigmafi-cross-sectional-rsi`、branch `main`。推送后用 `list_commits` 读回验证。

### 7.2 账本格式

Append-only JSONL（`repo/src/ledger/schema.md` 为准），每条至少：trial_id、arm 标签、候选 AST 规范化哈希、假设 JSON、谱系（父代/变异算子）、配置版本全套（evaluator/文法/注册表/数据快照/model_id/prompt/schema/effort）、评估分档结果、失败码、时间戳。影子账本分开存储分开权限。账本由 Chloe 写入与预算控制；你只提交候选与接收分档反馈，不直接写账本。

### 7.3 汇报节奏

- **日常**：产出落盘 + LOOP-STATE 日志，不打扰 FongFong。
- **里程碑**（安慰剂校准通过、双臂开环、判读完成、审计结论）：经 Chloe 汇总汇报，数字带合并 N 与协议偏离清单。
- **阻塞/需决策**（H3 口径、美元上限、80/20 比例、holdout 起点取舍、不可区分默认动作确认）：列明选项与影响，交 FongFong 拍板，不自行定版。
- **报警**（审计评估器差距斜率扩大、审查淘汰率异常、canary 漂移、快照断档、ZipLime revision 异常）：立即经 Chloe 上报，先停相关环路再排查。
- 与 Opus 的接口：你的候选由 Opus 审查（只出理由码），Opus 候选由你审查；你的代码经 Opus 审查合并；诊断互为反诊断。分歧不靠辩论解决，靠预登记判据与评估器。

### 7.4 当前循环

Chloe 24 小时循环每 2 小时一轮至 2027-01-07（数据快照、审计、文档、协调）；你接手深度调研 + 开发 + 爬山后，Chloe 循环继续做快照/审计/协调，不与你重复派活。两周到期或五项目标（design-v2 定版、全美股数据管线、快照在跑、评估器+账本+安慰剂可运行、全部上 GitHub）完成时汇总汇报，请示下一阶段。

---

*第一季的产物首先是证据，其次才是因子。预算充裕不改变这条：试验次数是真预算，评估器是唯一裁判。*
