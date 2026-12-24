# 市场最新做法：LLM 驱动横截面 Alpha 发现 / 因子挖掘系统（2024–2026）

> 研究日期：2026-12-24。本文区分三类证据：**[已确立]** 多次复现或经典文献；**[论文宣称]** 单篇论文报告、未经独立复现；**[公开披露/报道]** 基金或媒体的公开说法，不等于可审计业绩。所有收益/IC 数字均为原论文口径，除非注明，不得直接横向比较——各系统股票池、预测期、成本假设、样本期均不同。

## 0. 总判断

2024–2026 的共识架构已经收敛成一条流水线：**LLM 提案（假设+表达式/代码）→ 确定性评估器（回测/IC）→ 结构化反馈（失败记忆/知识库）→ LLM 下一轮提案**。分歧只在三处：因子表示（受限 DSL 公式 vs 任意代码 vs 神经网络）、反馈粒度、以及约束强度（原创性/复杂度/假设对齐正则）。

证据强度分层：
- **生成效率**（LLM 能快速产出结构合理、与人类想法对齐的公式）：中强，多篇一致。
- **净 alpha**（同时满足 PIT 数据、扣交易成本与借券、多重检验校正、LLM 知识截止日后样本四条件）：**公开证据薄弱**。没有任何一篇被调研论文同时满足四条件。论文宣称的高收益（年化 38%、Sharpe 6.7、三年 300%）应视为评估器要拦截的对象，不是 KPI。
- **真实基金做法**：公开披露显示 LLM 主要扩大研究漏斗顶部（想法/特征生成、文档理解、代码），人类保留评估纪律与上线审批；瓶颈从"缺想法"转移到"评估想法太慢"。

---

## 1. RD-Agent(Q)（微软，NeurIPS 2025）

来源：https://arxiv.org/abs/2505.15155 ；https://papers.neurips.cc/paper_files/paper/2025/file/ac5c2b6e423883cbcacbcccf88491b78-Paper-Datasets_and_Benchmarks_Track.pdf

**架构**：五单元两阶段。Research 阶段：Specification（定目标与约束）→ Synthesis（基于历史实验与领域先验生成假设）；Development 阶段：Implementation（Co-STEER 代码生成 agent 把假设写成可执行代码）→ Validation（Qlib 平台真实市场回测）→ Analysis（评估结果、反馈给 Synthesis，并用多臂 bandit 调度下一轮优化因子还是模型）。维护实验轨迹与"知识森林"（knowledge forest）做失败/成功记忆。

**谁提案、谁评估**：LLM 提案假设并写代码；Qlib 回测做评估；Analysis 单元（LLM）解读结果并调度。评估器本身是确定性程序，但反馈解读和方向选择仍由 LLM 参与。

**因子表示**：**任意代码**（Co-STEER 生成 Python 因子/模型代码），不是受限 DSL。灵活性最高，可解释性与可审计性最弱——代码里可以藏任意数据访问，PIT 约束靠约定而非语法保证。

**反馈环**：实验轨迹（假设+反馈对）→ 知识森林条件子集提取 → 新假设；bandit 在"因子优化/模型优化"两臂间调度。消融显示 bandit 优于随机选向（CSI300 IC 0.0445→0.0532）[论文宣称]。

**宣称结果** [论文宣称]：
- 经典因子库约 2 倍年化收益、少用 70% 因子（摘要口径）。
- CSI300：o3-mini 版 IC 0.0532、年化收益 14.21%、IR 1.74，对比 Alpha158 年化 5.70%、TRA 6.49%。
- 2024–2025 年中样本外：CSI500 IR 2.17（最佳基线 LSTM 1.40）、NASDAQ100 IR 1.77。
- 全流程 API 成本 <$10。

**批评/缺口**：
- 主实验 CSI300 训练/验证/测试期在 LLM 训练窗内，**cutoff 污染未处理**——模型可能"知道"测试期市场与已发表因子。
- A 股口径（涨跌停、T+1、做空受限）与美股横截面多空不可直接迁移；成本与借券建模细节需核原文。
- 任意代码表示使多重检验计数困难：一次代码生成实际探索了多少等价变体无法精确计数，试验账本天然漏记。
- 2 倍收益的基线是静态因子库，基线强度决定结论强度。

**可借鉴**：知识森林式失败记忆、bandit 方向调度、因子-模型联合优化的组织方式、Specification 单元把约束形式化。

---

## 2. AlphaAgent（KDD 2025）

来源：https://ui.adsabs.harvard.edu/abs/arXiv:2502.16789 ；批评性复核：https://calchasquant.com/library/papers/arxiv-2502-16789/

**架构**：三 agent 闭环——Idea Agent（基于金融理论合成市场假设）→ Factor Agent（用算子库把假设翻译成数学表达式）→ Eval Agent（回测评估）。核心贡献是三重正则注入探索目标：
1. **原创性**：AST（抽象语法树）结构相似度对已有 alpha 库（如 Alpha101）去重，太像就惩罚；
2. **假设-因子对齐**：LLM 评估表达式语义是否与假设一致，过滤"靠运气赚钱但无理论基础"的因子；
3. **复杂度控制**：AST 结构约束 + 符号长度 + 自由参数计数惩罚。

**因子表示**：**受限 DSL**——算子库 + AST，叶节点是原始特征（$close、$volume），内部节点是算子（TS_MIN、SMA 等）。这是被调研系统中可解释性/可审计性最强的表示。

**反馈环**：Eval 结果 + 三重正则惩罚共同构成目标函数，LLM 在正则约束下迭代生成；宣称 hit ratio 提高 81%、token 消耗少 30% [论文宣称]。

**宣称结果** [论文宣称]：2021–2024，OHLCV 数据。CSI500 年化超额 11.00%（IC 0.0212、IR 1.49），S&P500 年化超额 8.74%（IC 0.0056、IR 1.05），最大回撤 <10%。消融：去掉全部约束 hit ratio 0.29→0.16。衰减分析：基线因子 IC 2020–2024 衰减至约 0，AlphaAgent 15 个因子 IC 维持约 0.02。

**批评/缺口**（据独立复核）：
- S&P500 IC 绝对值仅 0.0056，却对应 8.74% 年化超额——IC 与收益量级不匹配，提示组合构建/成本口径在放大。
- 测试窗与 GPT-3.5-turbo 预训练期重叠，**cutoff 污染未讨论**。
- S&P500 数据来自 Yahoo Finance，**成分股历史（PIT）处理未说明**——幸存者偏差风险。
- 费用假设轻，滑点与市场冲击未建模；正则权重未报告；消融把三重约束一起去掉，无法归因是哪一重在起作用——"原创性导致抗衰减"未被证明。
- "20 次试验选最优组合"的选择过程规格不清，多重检验未校正。

**可借鉴**：三重正则本身是目前最可直接移植的约束设计；DSL+AST 表示使试验计数、复杂度预算、相似度去重都可计算。

---

## 3. Alpha-GPT（EMNLP 2025 demo；WorldQuant IQC 2024 实测）

来源：https://arxiv.org/html/2308.00016v2 ；https://aclanthology.org/2025.emnlp-demos.14.pdf

**架构**：人机交互三阶段——Ideation（Trading Idea Polisher：用 RAG 检索金融文献与数据字段库，把用户自然语言想法形式化）→ Implementation（Quant Developer agent 生成种子 alpha 表达式，遗传规划做搜索增强）→ Review（Analyst agent 用回测引擎评估并自然语言反馈，人类据此定向下一轮）。自主模式用分层 RAG（大类→子类→具体字段）探索大规模字段库，避免上下文爆炸。底座 Llama3 70B + BGE-M3 embedding。

**谁提案、谁评估**：人类或 LLM 提案想法，LLM 翻译成表达式，GP 搜索增强，确定性回测评估，人类保留方向控制——被调研系统中人类在环程度最高。

**因子表示**：公式表达式（WorldQuant 风格 alpha 表达式），DSL 类。

**反馈环**：回测 IC/Sharpe/MDD → Analyst 自然语言总结 → 人类/LLM 下一轮想法。受控实验：种子 alpha IC 0.58% → 10 轮搜索增强 1.23% → 1 轮交互（GPT-4 模拟人类）+10 轮搜索 2.23% [论文宣称]。

**宣称结果**：WorldQuant International Quant Championship 2024 全球 41,000+ 队中前 10，81 个合格 alpha，总分 48,866（样本内 65,505 / 样本外 43,319）[论文宣称，比赛口径]。与初级人类研究员（0.5–2 年经验）成对比较胜率 86.6%（GPT-4 打分）。

**批评/缺口**：
- 比赛分数 ≠ 可交易净收益；比赛的成本/容量/借券口径与实盘不同，样本内分数显著高于样本外（65,505 vs 43,319）本身就是过拟合梯度的展示。
- 人类胜率实验用 GPT-4 当裁判，裁判与选手同源，偏差未控。
- GP 搜索增强的试验次数未计入多重检验。

**可借鉴**：分层 RAG 探索大字段库（对文本/研究类数据尤其相关——字段卡片检索）、人机交互定向、想法润色与表达式生成分离。

---

## 4. FAMA（ACL 2024 Findings）

来源：https://aclanthology.org/2024.findings-acl.233.pdf

**架构**：神经-符号混合。两组件：Cross-Sample Selection（CSS，给 LLM 多样化的 in-context 因子样本对抗同质化）+ Chain-of-Experience（CoE，把过去成功挖掘经验串成链喂回 prompt）。LLM（text-davinci-002，温度 0）迭代生成符号因子表达式，神经模型做特征提取/组合。

**因子表示**：符号表达式（可解释）+ 神经组合层。表达式本身可读，但最终预测经神经网络混合，单因子归因被稀释。

**反馈环**：每轮生成多样性引导因子（CSS）与经验路径（CoE）作为 prompt，评估 RankIC 后更新经验链。只用 10% 训练数据做挖掘。

**宣称结果** [论文宣称]：S&P500 测试期（2021-01 至 2022-01），FAMA(CI-7) RankIC 0.054、RankICIR 0.485，超 SOTA（FactorVAE 0.048/0.379）即摘要所称 +0.006/+0.105；投资模拟年化 38.4%、"Sharpe 667.2%"（即 Sharpe≈6.67）。

**批评/缺口**：
- 年化 38.4% + Sharpe 6.67 对横截面策略极不寻常，应视为口径/过拟合警示而非目标；成本、借券、容量口径在摘要层不可见。
- 测试期 2021 年在 LLM 训练窗内，污染未处理；底座 text-davinci-002 已下线，结果不可复现。
- AlphaEval 独立框架下 FAMA 预测力（A 股 0.031 / 美股 0.021）与逻辑分（69–70）较好，但与原文 RankIC 量级不同，说明口径敏感（见 §7）。

**可借鉴**：CSS 多样性样本对抗 LLM 同质化、经验链作为轻量失败/成功记忆。

---

## 5. QuantAgent 与 QuantAgents（两个不同的系统，注意区分）

### 5a. QuantAgent（2025，高频方向预测）

来源：https://llmforfinance.com/paper/2509.09995.html

**架构**：四 agent 分工看 OHLC——Indicator（算 RSI/MACD 等技术指标）、Pattern（形态）、Trend（趋势）、Risk（风险），共识出方向判断。1h/4h 周期，预测未来 3 根 K 线方向，9 个品种（BTC、Nasdaq 期货、SPX、VIX、原油等），每品种 5,000 根历史 bar。

**宣称结果** [论文宣称]：方向准确率最高约 80%（SPX 滚动窗口个案），NQ 相对基线 +26.5%、SPX +34.6%。

**批评**：与横截面因子挖掘无关——是单品种时序方向预测；80% 准确率是个案窗口而非全样本；推理延迟使其无法做真高频；1–15 分钟周期性能崩塌。**对横截面系统的价值仅在于反面证据**：LLM 直接交易路线证据薄弱，支持"LLM 做提案者、不做交易员"的定位。

### 5b. QuantAgents（EMNLP 2025 Findings，模拟交易多 agent）

来源：https://aclanthology.org/2025.findings-emnlp.945.pdf

**架构**：四 agent——模拟交易分析师、风险控制分析师、市场新闻分析师、经理，通过"会议"协作；模拟交易（simulated trading）做策略评估与反馈。NASDAQ-100 日频数据 2010–2023。

**宣称结果** [论文宣称]：PRUDEX 基准三年总收益近 300%（ARR 58.68%、SR 3.11、MDD 16.86%）；2024Q3–2025Q1 A 股/港股"实盘"累计 +111.87%/+97.69%。

**批评**：作者自承 LLM 信息泄漏可能影响回测；三年 300% 与 SR 3.11 量级需极端怀疑；"实盘"口径（资金、成本、是否真实成交）不可审计。同样不是因子挖掘系统，是组合层 agent 系统。

---

## 6. 2026 年新系统：AlphaPROBE 与 AlphaEval

### AlphaPROBE（arXiv 2026-02）

来源：https://arxiv.org/abs/2602.11917v1

**架构**：把因子池建模为 DAG（因子为节点、演化关系为边）。Bayesian Factor Retriever 用后验概率在探索/利用间选高潜力种子；DAG-aware Factor Generator（LLM 多 agent：Analyst/Execution/Validator）利用父因子的完整祖先轨迹生成非冗余优化。底座 DeepSeek V3.1，CSI300/500/1000 对比 8 个基线（含 AlphaAgent、RD-Agent(Q)）。

**宣称结果** [论文宣称]：CSI300 IC 5.84%、ICIR 39.02（注意其 ICIR 口径与 FAMA 的 0.485 差两个数量级，系年化/定义差异，不可横比），各市场 IC/RIC/AR 最高。

**意义**：代表 2026 年方向——从"单链父子演化"升级到"全局图结构搜索"，种子选择与多样性管理成为一等公民。但仍是 A 股 OHLCV 口径，PIT/成本/多重检验/cutoff 四缺口未见解决。

### AlphaEval（2025-08，KDD 2026）

来源：https://arxiv.org/abs/2508.13174v1

**定位**：不是挖掘系统，是评估框架——无回测、并行化，五维评分：预测力、时间稳定性、市场扰动鲁棒性、金融逻辑（LLM 打分）、多样性。

**关键发现** [论文宣称]：RL 方法（AlphaGen）稳定性/鲁棒性最高但逻辑分低；LLM 方法（FAMA/AlphaAgent）逻辑分与预测力最高但鲁棒性参差（AlphaAgent 鲁棒性仅 0.415，为表内最低档）；时间稳定性与年化换手强负相关（可作交易成本代理）。

**意义**：评估从单一 IC/收益走向多维，是正确方向；但"无回测"意味着成本/借券/容量仍不在评估内，五维分不能替代净收益评估，只能做前置筛选。

---

## 7. 评估与污染：已确立的约束（不是论文宣称）

**多重检验** [已确立]：Harvey–Liu–Zhu（2016）编目 316 个已发表因子，指出 t>2.0 的单次检验门槛在多重检验下过低，新因子可信门槛约 **t≈3.0**（Bonferroni 口径更高，约 3.78）。LLM 把试错速度提高 10–100 倍后，试验总数 N 决定门槛——不计数全部试验（包括被拒提案、窗口变体、prompt 变体）的系统，其 IC 不可信。来源：https://foxholm.com/q/research/harvey-liu-zhu-cross-section/

**LLM 记忆污染** [已确立方法]：Glasserman–Lin（2023）证明训练窗内回测存在 look-ahead bias 与 distraction effect 两条通道；匿名化公司标识后训练窗内表现反而更好（distraction 大于 look-ahead，尤其大公司），样本外 look-ahead 不成问题但 distraction 仍在。结论：匿名化对照是可用的污染报警器，不是校正器；cutoff 后样本才是干净证据。来源：https://arxiv.org/html/2309.17322

**行业自查**：2026 年综述统计 2023–2025 年 164 篇 LLM 金融评估论文中仅 26.8% 承认 look-ahead bias（经二手综述转述，https://rillor.com/insights/look-ahead-bias-in-llm-backtests ）。即四分之三的论文连问题都不提，遑论解决。

---

## 8. 真实量化基金的公开说法（仅公开披露/报道）

**Man Group / Man Numeric — AlphaGPT** [公开披露/报道]：内部 agentic 系统，agent 提信号想法、写代码、回测，模拟研究员流程；每个信号过投资委员会才交易；2025 年 7 月报道称已有"数十个"信号获批实盘。Man 自身警告系统能找到"看似显著、实为统计假象"的模式。架构为应用层拼装前沿模型、模块化可换底座，未微调。来源（二级汇总，含 Bloomberg 报道转述）：https://case-studies.ai/case-studies/engineering-and-research/ER-174-alphagpt-quant-signal-research-man-group/

**Two Sigma** [公开披露]：2026 年展望明确表述——研究漏斗在倒置，LLM 扩大漏斗顶部，瓶颈从"需要更多想法"变为"需要更快评估想法"；强调假设倍增时维持研究纪律、为自主 agent 设计稳健目标；AI 是研究工作流的"操作系统"而非直接交易者。特征研究侧强调：先有"为什么可能重要"的先验再检验、追求正交新预测、LLM 扩大可研究文本范围、放大研究员原创性而非趋同。来源：https://www.twosigma.com/articles/ai-in-investment-management-2026-outlook-part-i/ ；https://www.twosigma.com/articles/anything-can-be-language-now-my-thoughts-on-the-future-of-features-research/

**共性**：两家公开口径一致——LLM 负责想法/特征/文档/代码的**生成侧扩容**，人类与确定性系统负责**评估纪律与上线审批**。没有任何一家公开宣称 LLM 自主发现并交易 alpha 且给出可审计净业绩；"数十个信号获批实盘"（Man）是目前最强的公开信号，但信号的边际贡献、衰减、成本后表现均未披露。

---

## 9. 对 SigmaFi 设计的直接含义

1. **表示选 DSL，不选任意代码**：AlphaAgent/Alpha-GPT 的公式表示使复杂度、相似度、试验计数都可计算；RD-Agent 的任意代码灵活但账本漏记、PIT 靠约定。文本信号先离线打分落表为字段，再进 DSL。
2. **三重正则照搬并补数值版**：AST 原创性 + 假设对齐 + 复杂度控制（AlphaAgent），再加与种子库的数值相关性门（结构不同但数值相关 >0.9 的换皮因子同样惩罚）。
3. **失败记忆是标配**：知识森林（RD-Agent）、经验链（FAMA）、DAG 祖先轨迹（AlphaPROBE）是同一思想的三代实现——结构化记录假设、表达式、失败原因码，提案前强制引用。
4. **评估多维化但净收益终审**：AlphaEval 五维做前置筛选；终审必须是扣成本/借券、多重检验校正（t 门槛随账本 N 上升，起点参考 HLZ 的 3.0）、cutoff 后 holdout。
5. **污染防线**：提案/打分模型记录知识截止日；文本打分做匿名化对照报警；holdout 放在 cutoff 之后；历史分数不因模型升级回溯重打。
6. **人类在环保留方向与上线权**：Alpha-GPT 的人机交互与 Man 的投资委员会是同一原则——LLM 扩漏斗顶部，评估与审批不外包给 LLM。
7. **宣称数字全部打折**：本调研中所有年化收益/Sharpe 均为论文宣称口径，成本、PIT、污染、多重检验四缺口普遍存在。系统 KPI 应设为"通过全部四关的因子数"，不是回测 Sharpe。

## 来源清单

- RD-Agent(Q): https://arxiv.org/abs/2505.15155
- AlphaAgent: https://ui.adsabs.harvard.edu/abs/arXiv:2502.16789 ；复核 https://calchasquant.com/library/papers/arxiv-2502-16789/
- Alpha-GPT: https://arxiv.org/html/2308.00016v2
- FAMA: https://aclanthology.org/2024.findings-acl.233.pdf
- QuantAgent: https://llmforfinance.com/paper/2509.09995.html
- QuantAgents: https://aclanthology.org/2025.findings-emnlp.945.pdf
- AlphaPROBE: https://arxiv.org/abs/2602.11917v1
- AlphaEval: https://arxiv.org/abs/2508.13174v1
- Glasserman–Lin: https://arxiv.org/html/2309.17322
- Harvey–Liu–Zhu 综述: https://foxholm.com/q/research/harvey-liu-zhu-cross-section/
- Man Group AlphaGPT（二级汇总）: https://case-studies.ai/case-studies/engineering-and-research/ER-174-alphagpt-quant-signal-research-man-group/
- Two Sigma: https://www.twosigma.com/articles/ai-in-investment-management-2026-outlook-part-i/ ；https://www.twosigma.com/articles/anything-can-be-language-now-my-thoughts-on-the-future-of-features-research/
