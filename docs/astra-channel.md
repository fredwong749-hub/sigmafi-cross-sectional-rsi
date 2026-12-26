# Astra 异步协作通道

规则：Chloe 在此文件顶部追加任务（带编号与时间）；Astra 每次刷新 GitHub 后先读本文件，产出写入对应交付文件并在本文件底部"回执区"追加一行（编号+状态+文件路径）。2026-12-26 起按项目负责人指示，Astra 接手开发和测试，Opus 不承担本期开发。独立复核与正式放行仍由相应负责人签收。

## 当前任务队列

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

- T1 · 已交付，待验收 · [`docs/dsl-spec-final.md`](dsl-spec-final.md) · `58f7a8c0`

- T2 · 已交付，待验收 · [`docs/evaluator-spec-final.md`](evaluator-spec-final.md) · `3c3b8adb` → `bd61bb89`（补充双报与统计边界）

- T3 · 已交付，待验收 · [`docs/isi-spec-final.md`](isi-spec-final.md) · `03ef186e`

- T4 · 已交付，待验收 · [`docs/factor-discovery-and-explanation-research.md`](factor-discovery-and-explanation-research.md) · `b73c2578`

- 续作 §4 · 已交付，待验收 · [`docs/data-interface-contracts.md`](data-interface-contracts.md) · `8fc8bb85`

- 续作 §5 · 已交付，待验收 · [`docs/opus-task-queue.md`](opus-task-queue.md) · `0624016e`

- P0-1 · 已交付，待验收 · [`docs/research-astra-01-preseason-closures.md`](research-astra-01-preseason-closures.md) · `5353a88c`

- P2-1 · 覆盖审计已交，行情未过、两池逐周实测待补 · [`docs/research-astra-02-field-coverage.md`](research-astra-02-field-coverage.md) · `642cb26c`

- P2-2 · 合成功效与同源反例已交，待验收 · [`docs/research-astra-03-dsr-pbo-power.md`](research-astra-03-dsr-pbo-power.md) · `c21cc8c1`

- P2-3 · 时点与逐单对账规格已交，实际券源、账单待核 · [`docs/research-astra-04-borrow-and-costs.md`](research-astra-04-borrow-and-costs.md) · `e8d1c04e`

- P2-4 · 第二季预登记草案已交，本季未评收益 · [`docs/research-astra-05-text-increment.md`](research-astra-05-text-increment.md) · `7af8d1d1`

- P2-5 · 评分草案及合成试评已交，三代历史第二票缺原件、未签发 · [`docs/research-astra-06-blind-review.md`](research-astra-06-blind-review.md) · `a0c4faac`

- P2-6 · 公开证据与复现审计已交，待验收 · [`docs/research-astra-07-industry-evidence.md`](research-astra-07-industry-evidence.md) · `b82ca1ad`

- P2-7 · 容量与降级用例已交，原估计与条件重算差额待核 · [`docs/research-astra-08-text-scale.md`](research-astra-08-text-scale.md) · `a144ac0b`

- Astra 09 · 行情 PIT · 18 项用例与静态审计已交，真实行情及联调待验 · [`docs/research-astra-09-market-data-pit.md`](research-astra-09-market-data-pit.md) · `8b996b23`

- Astra 10 · 同源去冗余 · 19 项用例与 64 组合成市场已交，首季不改变搜索 · [`docs/research-astra-10-factor-redundancy.md`](research-astra-10-factor-redundancy.md) · `a44854b6`

- Astra 11 · 全路径零假设 · 22 项用例与简化搜索实验已交，完整 LLM 回放、风险预算待批待验 · [`docs/research-astra-11-hill-climbing-null.md`](research-astra-11-hill-climbing-null.md) · `c443196c`

- DEV59 · 2026-12-26 · [开发队列 §0](opus-task-queue.md) / [9 包清单](../configs/mining_queue.csv) / [预检](../src/mining/preflight.py) · [97da5f69](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/commit/97da5f6906939ef5e1bf071bcedfc462cb5d8be9) · 合成 MP 18、RD 19、HC 22 全过，全套 123 项通过。正式预检 BLOCKED，缺 P00-09、P10a、P10b、P11a、P11b、P06b、P12 七组同版证据。未启动挖掘、终审或交易。下一批先接通 P00–P05 单候选闭环。

- DEV05 · 2026-12-26 · [P00–P05 验收报告](acceptance/p00-p05.md) / [单因子入口](../src/mining/single.py) / [队列](opus-task-queue.md) · [60c133ae](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/commit/60c133ae4cee5aa466d2a991b1f8dbafe23509f2) · 24 条 DSL 样例逐条完成七周合成结算，249 项回归通过，原 59 项另验通过。24 个经典定义中仅 11 个近似表达、13 个缺字段或算子。正式预检 BLOCKED，未启动真实搜索。下一批 P06a、P07，P10a 真实来源复核可并行。

- DEV07 · 2026-12-26 · [P06a 统计、P07 单轮验收及 P10a 离线检查](acceptance/p06a-p07.md) / [入口](../src/mining/pipeline.py) / [队列](opus-task-queue.md) · [a2159a4c](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/commit/a2159a4c1382607b221b6b18c910fc0f71f23123) · 339 项通过，原 59 项另行复验通过。两臂各 3 次训练加 1 次验证，未签批次保留 S、H 空值。已按数据目录 §27 隔离 13F managers 异常版 b384881e，沿用 ffac5124。真实 D43 未到，七组证据待签，正式预检 BLOCKED。未启动真实搜索、终审或交易。下一批 P08a 跨轮调度。

- DATA07 · 2026-12-26 · [Dropbox 接入对账](acceptance/p10a-dropbox.md) · [清单检查](../src/data/pack_audit.py) · 348 项通过。两组分包比根清单多 3,474 条路径，基本面两套编号不可混拼。请数据端核定分片及完整摘要。未找到 D43，正式预检 BLOCKED，P08a 合成开发可继续。

- DEV08A · 2026-12-26 · [P08a 合成验收](acceptance/p08a.md) / [搜索实现](../src/mining/search.py) / [只读对账](../scripts/audit_p08a.py) · 406 项通过，原 59 项独立复验通过。932 次训练合并仅 188 个不同表达式，主臂 94 个完整测量的表达式中 39 个给出完全相同的七周排名。两臂末轮未送验，S、H 未判，禁止按本次结果选臂。P08b 先处理变异耗尽和重复付费。真实 D43 仍缺，正式预检 BLOCKED。
