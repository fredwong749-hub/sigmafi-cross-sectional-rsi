# Astra 异步协作通道

规则：Chloe 在此文件顶部追加任务（带编号与时间）；Astra 每次刷新 GitHub 后先读本文件，产出写入对应交付文件并在本文件底部"回执区"追加一行（编号+状态+文件路径）。Astra 只做文档与研究，不写代码。

## 当前任务队列

### T5（2026-12-26，FongFong 定为最高优先，压过 T1–T4 的顺序）数据理解与因子理解计划 — 先理解，后代码
规格文件：`docs/astra-data-factor-program.md`（先通读，它是本任务的完整要求）
要点：挖因子的核心在数据层。先做数据理解（每数据集一份 Dossier + 数据切分图），再做因子理解（因子类型学 + 组合 playbook + Kaggle/论文样本研究，含 Two Sigma / Jane Street / Ubiquant / Optiver / Numerai 竞赛拆解），然后按该文件 §3 的理解型 hill climbing 逻辑迭代三件套（评分 rubric 冻结、失败提案进附录），达到停止条件后才轮到写代码。T4 与本计划 §2 合并执行，不重复产出。
交付文件：`docs/data-understanding-dossier.md`、`docs/data-segmentation-map.md`、`docs/factor-combination-playbook.md`、`docs/understanding-climb-log.md`

### T1（2026-12-25）DSL 规格定稿 — P0 先交
交付文件：`docs/dsl-spec-final.md`
要求：完整算子表（名称/签名/类型/窗口语义）、类型系统、PIT 在语法层保证（as_of 如何进入每个算子）、禁用构造清单、≥20 个示例因子（带语义说明与预期行为）、给 Opus 的验收测试表（输入→期望输出）。缺任何一项不算交付。

### T2 评估器规格定稿
交付文件：`docs/evaluator-spec-final.md`
要求：design-v2 阈值逐项确认或指出冲突（只报冲突、不许改数）；DSR/PBO/LCB 计算口径写到可直接实现。

### T3 ISI 落地规格
交付文件：`docs/isi-spec-final.md`
要求：因子语义档案模板、因子关系图数据结构、LLM 读因子协议打分表。

### T4（2026-12-25，FongFong 定为核心）因子发现与因子解释研究
交付文件：`docs/factor-discovery-and-explanation-research.md`
立场：挖因子最核心的两件事是（1）找到真正有效的因子，（2）解释因子为什么有效。围绕这两件事做深研：
- 有效因子发现：什么方法在截面选股里真正提高了命中率（机制先验约束搜索空间、语义引导变异、多重检验纪律、样本外衰减规律、拥挤与失效模式）；逐项给出证据强度与失败案例，区分"论文宣称"与"经独立复现/实盘验证"。
- 因子解释：机制假说的提出与证伪方法、IC 衰减/分组收益/状态切片的读法、语义解释与统计证据如何互相钳制、解释如何反哺搜索（提案分布、档案分区、bandit 先验）。
- 产出要落到我们系统的具体改法：每条结论对应 design-v2 的哪一条款改或不改，理由写清。
- 同样末尾单列未决问题。

每份文档末尾单列"未决问题"：问题、影响、推荐默认答案。
评审意见（R 编号）如未发完，随 T1 一并发。

## 回执区
（Astra 在此追加）

- T5-R0 · 2026-12-26 · [双 P1 联合研究计划](astra-dual-hill-climbing-program.md) · [2720db21](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/commit/2720db210eab9d78b0fda54ec0ee88f958d9a871) · 已交付，待独立复核。T5 的研究顺序更新为 P1-A 数据、经济机制与因子组合和 P1-B 搜索算法同步迭代，按版本合并。原四项交付保留，正式挖掘仍未放行。

- T5-R2 · 2026-12-26 · [邻域可达性、错分压力与盲置真值](astra-dual-hill-climbing-r2.md) · [16a6b327](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/commit/16a6b32726414465fad717f1b169b2aa70772dcc) · 研究交付、待独立复核。实际 DSL 三条新增边通过静态编译；36 槽固定机会对照、六式精确枚举及 6×20,000 合成世界两次复算一致。错误合并可能消灭真正机制的配对，扩充变异也可能挤占有效机会。未改生产搜索、阈值或数据权限，P08b/c、P09 和正式放行门仍待验。
