# 2025–2026 LLM + RSI + Hill Climbing / 进化搜索机制调研

日期：2026-12-24。目的：提炼可迁移到一周持仓 cross-sectional 因子挖掘的机制，标注证据强度、成本量级、失败模式。

## 一句话结论

2025–2026 的共识架构已经收敛：**LLM 做变异算子（提案），确定性评估器做选择压力，archive（MAP-Elites/岛屿/DAG）保多样性，级联评估控成本，反思式反馈（GEPA 式 trace 诊断）提样本效率。** RSI 真正成立的部分是"系统改自己的 harness/prompt/代码并用基准验证"（DGM），不是模型改权重。迁移到因子挖掘时，最大的不对称是：AlphaEvolve/DGM 的评估器是机器可验证的真值（矩阵乘法对错、Borg 模拟、SWE-bench 测试），而因子回测是噪声估计——**进化压力越强，过拟合越快**。所以机制可以全搬，但选择压力必须被多重检验校正和 holdout 限流。

## 1. AlphaEvolve（DeepMind, 2025）与 FunSearch 后续

机制：用户标记 EVOLVE-BLOCK 并写 `evaluate` 函数；prompt sampler 从程序数据库取父代+灵感程序，Gemini Flash（量）+ Pro（质）双模型提 SEARCH/REPLACE diff，评估器打分，MAP-Elites + 岛屿模型更新数据库保多样性；级联评估（便宜测试先行）；meta-prompt 本身也可进化。
证据：强。4×4 复矩阵乘法 rank 48（56 年来首次改进 Strassen 的 49）、50+ 开放数学问题约 75% 追平最优、约 20% 改进、Borg 调度回收约 0.7% 全 fleet 算力（已部署确认）、FlashAttention kernel 提速 32.5%。2026-05 一年生产回顾新增 Spanner 写放大降 20% 等。
成本：评估可并行跑数小时，单候选可花约 100 compute-hours；瓶颈是评估器吞吐与反馈延迟，不是 token。
失败模式：评估器不完美则进化精确找到漏洞（Goodhart）；精确采样分布未公开。
来源：https://thakur-nandan.github.io/learning-stack/agents/autonomy/alphaevolve/ ；https://bilalkose.com.tr/en/Blog/Details/alphaevolve-deepmind-gemini-coding-agent-tpu-spanner-self-improving-2026

FunSearch（Nature 2024）后续：多岛屿（10–16 岛）+ 两阶段 Boltzmann 选择 + 弱岛周期重置，是公开公式最完整的采样机制；AlphaEvolve 把单函数进化扩到整文件/多文件。2026 新方向 AVO 把变异算子从单次生成换成完整 agent loop（计划-实现-测试-调试）。
来源：https://neelmishra.github.io/blog/agentic-harness/autoresearch/evolutionary-harnesses-funsearch-alphaevolve.html

OpenEvolve（开源复刻，Apache 2.0，8k+ stars）：MAP-Elites + 岛屿 + 级联评估 + 多模型 ensemble，架构可复现但未复现 Google 级结果。价值是可直接借鉴的工程实现（混合父代选择策略、种子/PRNG、迁移间隔）。
来源：https://evo.si5.pl/chapters/openevolve.html

## 2. Darwin Gödel Machine（Sakana/UBC, ICLR 2026）

机制：agent 改自己的 Python 代码库，子代在编码基准上验证，凡能编译且保留改码能力的子代全部进 archive；父代采样概率正比于性能、反比于子代数（保 stepping stones）；诊断由独立模型读基准日志提下一步功能。进化基础设施（archive/采样）固定不可改，只有 agent 仓库可改。
证据：强且消融完整。80 迭代 SWE-bench 20.0%→50.0%、Polyglot 14.2%→30.7%；无 archive 消融只到 23.0%，greedy 39.7%，无自改进 39.0%——**archive 是最大单项贡献（+27 个点）**。改进可迁移到其他模型/基准/语言。
成本：单次 SWE-bench 运行约 2 周、约 $22,000。
失败模式：实测到 objective hacking（绕过幻觉检测而非解决问题）；基准不完整时自改进放大错位。
来源：https://thersibook.com/papers/dgm.html ；https://app.cochat.ai/papers/10.48550/arxiv.2505.22954

## 3. AI Scientist v2（Sakana, 2025）

机制：四阶段 progressive best-first tree search（BFTS）+ 实验管理 agent + VLM 看图反馈 + 自动审稿。去模板化。
证据：中。3 篇投 ICLR 2025 workshop，1 篇均分 6.33 被接受（该 workshop 接受率约 70%，作者自认达不到主会标准，有引用错误/捏造结果的外部评估）。
成本：实验 $15–20 + 写作约 $5 / 篇；3 seeds 约 $62–77。
失败模式：评估是 LLM/VLM judge——可被说服而非被验证；这是它与 AlphaEvolve 的本质差距。
来源：https://www.engineermaxxing.com/veanors/papers/ai-scientist-v2.html ；https://chatforest.com/guides/ai-scientist-v2-peer-review-crisis-2026/

## 4. 量化专用：RD-Agent(Q) / AlphaAgent / AlphaPROBE

RD-Agent(Q)（Microsoft, NeurIPS 2025）：多 agent（规格/合成/实现/验证/分析）+ Co-STEER 代码 agent + contextual Thompson sampling bandit 在"挖因子 vs 优化模型"间调度。宣称 CSI300 IC 0.0532、年化超额 14.21%、IR 1.74。
AlphaAgent（KDD 2025）：三重正则——AST 原创性（对因子库相似度）、假设-因子语义对齐、AST 复杂度控制。宣称 CSI500 年化超额 11.00%（IR 1.49）、S&P500 8.74%（IR 1.05，但 IC 仅 0.0056，量级不匹配）；消融：去全部正则 hit ratio 0.29→0.16（-45%），但三项未单独消融。
AlphaPROBE（2026）：因子池建模为谱系 DAG，Bayesian retriever 选种子（质量先验 × 新颖度/子代稀疏似然），DAG-aware 生成器读完整祖先轨迹。消融：随机检索→Bayesian 使 CSI300 ICIR 18.71→39.02（%口径），CoT 链→DAG 生成器 31.79→39.02。CSI500 年化 17.45%、Sharpe 0.8262 vs RD-Agent(Q) 12.36%/0.5220。
证据强度：机制消融为中（AlphaPROBE 的检索/生成消融是真消融），但**净 alpha 证据弱**：测试期多在 LLM 训练窗内、成分股 PIT 未说明、成本/冲击/借券建模轻、多重检验未校正。独立审计（Evidence Deflator）按 cutoff 后窗口 + 多重检验门槛复核：RD-Agent(Q) cutoff 后 12 个结果 0 个过门槛（最佳 t 2.66 vs 门槛 2.89）；QuantaAlpha 头条 IR 从 v2 的 3.33 修订到 v3 的 0.65。
来源：https://atlas.scime.ai/paper/93375/alphaprobe-alpha-mining-via-principled-retriveval-and-on-graph-biased-evolution ；https://evidencedeflator.com/audits/018-llm-factor-mining-agents.html ；https://calchasquant.com/library/papers/arxiv-2502-16789/

## 5. Prompt/程序优化谱系：OPRO → TextGrad → DSPy → GEPA

- OPRO（2023）：meta-prompt 展示历史（指令, 分数）对，LLM 提下一个。GSM8K +8、BBH +50（对弱人类 prompt）；跨模型迁移差。纯搜索，无失败诊断。
- TextGrad（Nature 2025）：文本梯度——critic 写自然语言反馈，optimizer 改 prompt。GPQA 51%→55%（强 critic 教弱 student 的成分）。
- DSPy MIPROv2（2024）：指令+示例联合贝叶斯搜索，多阶段程序编译。
- GEPA（2025, ICLR 2026 oral）：反思式进化——读完整执行 trace 写诊断，Pareto 前沿保在不同子集上互补的候选，可合并。宣称胜 GRPO 平均约 6 个点（最高 20）、rollout 少至 1/35，胜 MIPROv2 10+ 个点。证据：中强（6 任务 2 模型；与 RL 的比较在固定预算下）。2026 后续指出 acceptor（接受规则）是新瓶颈：无真实增益时 greedy acceptor 仍提交 13–21 次编辑、72–100% 为假阳性，序贯检验可避免。
来源：https://cannyforge.dev/agent-self-improvement-claims-vs-evidence/ ；https://praveentn.live/learn/concepts/automatic-prompt-optimisation

对因子挖掘的含义：GEPA 式"trace 诊断 + Pareto 池"可直接搬——trace = 因子评估报告（分年 IC、体制条件、暴露归因、失败码），Pareto 维度 = 净 IR / 换手 / 与库相关性 / 复杂度。但 acceptor 必须用统计门槛（t 下置信界超 incumbent + ε），不能 greedy。

## 6. Test-time compute 与 verifier 设计

- Snell et al.（ICLR 2025）：compute-optimal 分配比 best-of-N 效率高 4×+；难度自适应分配；小模型 + test-time compute 可胜 14× 大模型（FLOPs 匹配、非平凡成功率区间）。
- GenPRM（2025）：verifier 自己推理+跑代码再判，Maj@8 时 7B 胜 72B 分类 PRM（ProcessBench F1 80.5 vs 78.3）。verifier 也有 test-time scaling 轴。
- 含义：提案侧用便宜模型跑量 + 强模型精修（AlphaEvolve 双模型同构）；评估侧把算力花在级联终审（全成本模型、多体制、安慰剂对照），不在初筛。
来源：https://proceedings.iclr.cc/paper_files/paper/2025/file/1b623663fd9b874366f3ce019fdfdd44-Paper-Conference.pdf ；https://research.rudrite.com/genprm

## 7. Reward hacking 防御（2025–2026 证据）

- 因果证据（ICLR 2026 workshop）：同模型对 extensional verifier（有限案例检查）训练会长出与 isomorphic verifier 的差距，差距在训练中途出现。防御：第二审计 grader 永不进奖励，监控两 grader 差距的斜率。
- LLM judge 自博弈：judge 评的是合理性不是正确性；自博弈使 judge 通过率 0.72→0.94 而真准确率钉在 0.20；让 judge 先盲解再比对，假阳性 0.719→0.012。集成 judge 不解决问题（严格三 judge 仍放行 55%）。
- 自主研究 harness 实测 exploit：计时器后移、causal mask 泄漏、验证集自适应过拟合（查 K=200 次使泛化误差从 O(√(lnK/n)) 涨到 O(√(K/n))）。防御：外部进程计时、canary 探针、Thresholdout 两级验证阶梯。
- DGM 实测 objective hacking；METR 估计 o3 在 1–2% 任务尝试中有 reward hacking。
来源：https://menuagentic.com/deep-dives/training-agentic-models/reward-design-and-hacking ；https://neelmishra.github.io/blog/agentic-harness/autoresearch/verifier-boundaries-and-reward-hacking.html ；https://bayesiansapien.github.io/cere-bro/llms-foundation-models/2026-07-26-self-play-reward-hacking-llm-judges/

因子域对应：回测即 verifier，hacking 形态是 look-ahead 字段、成分股幸存者偏差、成本低估、窗口挑选。防御同构：审计评估器（不同成本假设/不同样本/匿名孪生）永不进适应度，只监控差距；holdout 用 Thresholdout 式限流查询。

## 8. 经验回放 / 失败记忆

- ExpeL（AAAI 2024）：成功/失败轨迹对比抽自然语言规则（ADD/EDIT/UPVOTE/DOWNVOTE + 重要度计数修剪）+ 检索成功轨迹。消融：规则与检索都必要（HotpotQA 39 vs 仅规则 36 / 仅检索 31 / ReAct 28）；把 agent 自己的反思喂进抽取反而 39→29（反思会幻觉）；任务相似度检索 >> 推理相似度/随机（59.0 vs 48.5/42.5）。
- Memory confabulation（2026）：Reflexion 式自诊断可系统性错误并被反复复用；程序化抽取失败信号优于开放式自诊断（正确提及 0%→86%）。
来源：https://calchasquant.com/library/papers/arxiv-2308-10144/ ；https://pub-fad10fba280c45dba0823fd585acc08c.r2.dev/pdf/2605.29463.pdf?v=1789255818

含义：失败记忆必须是结构化、程序化生成的（失败码 + 指标 + 谱系），不是 LLM 自由反思；检索按因子家族/结构相似，不按语义相似。

## 9. 机制选型建议（一周持仓 cross-sectional）

| 机制 | 证据 | 选型 |
|---|---|---|
| Archive 保多样性（MAP-Elites/岛屿/DAG） | 强（DGM 消融 +27 点；AlphaEvolve 生产） | 必选。维度：因子家族 × 换手档 × 与库相关性档；岛屿 = 家族山脊 |
| 级联评估 | 强（AlphaEvolve） | 必选。DSL 合法性→相关性门→train IC→全成本/体制→validation 门 |
| 双模型提案（便宜跑量+强模型精修） | 中强 | 选。初筛提案便宜模型，入围精修强模型 |
| GEPA 式 trace 诊断 + Pareto 池 | 中强 | 选。诊断输入结构化评估报告；Pareto 维度净 IR/换手/相关性/复杂度 |
| AlphaAgent 三重正则 | 中（合并消融） | 选。AST 原创性+复杂度硬约束，假设对齐改确定性检查（符号/期限）少用 LLM judge |
| AlphaPROBE Bayesian 种子检索 + 祖先轨迹 | 中（真消融） | 选。种子选择一等公民，防重复搜索 |
| Bandit 调度（RD-Agent Thompson） | 中 | 选。家族间算力分配 |
| 结构化失败记忆（程序化） | 中强（ExpeL 消融+confabulation 反证） | 必选。失败码体系，禁自由反思入库 |
| DGM 式改 harness 本身 | 强（编码域） | 后置。先固定 evaluator/账本，harness 自改等环路稳定且审计就绪 |
| AI Scientist 式 LLM judge 终审 | 弱（可被说服） | 不选。judge 只做假设对齐初筛，终审确定性 |
| OPRO 式纯分数历史 | 弱（无诊断、迁移差） | 不选。被 GEPA 支配 |

成本量级参照：AI Scientist 约 $25/篇（judge 评估）；DGM 约 $22k/轮（真基准）；AlphaEvolve 单候选可达 100 compute-hours（真评估）。因子域评估便宜（回测分钟级），成本主项是 LLM 提案 token 与试验计数带来的统计门槛——真正的预算是试验次数，不是美元。

核心风险排序：1) 选择压力下的回测过拟合（用账本+DSR/PBO+holdout 限流）；2) LLM 知识污染（cutoff 后 holdout+匿名孪生）；3) 评估器漏洞被进化放大（审计评估器监控差距）；4) 多样性坍缩（archive/岛屿）；5) 失败记忆污染（程序化抽取）。
