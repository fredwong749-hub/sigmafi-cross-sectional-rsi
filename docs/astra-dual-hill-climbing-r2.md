# T5-R2 · 双 P1 联合爬山：邻域可达性、错分压力与盲置真值

2026-12-26 · **研究草案，非生产验收** · 继承 [T5-R0](astra-dual-hill-climbing-program.md) 的 U/B/M 状态与 J01–J12。R2 接续 R1 的三类反证（同源异名、同序不同值、弱先验误判），以公开仓库基线 `47ac0bd1` 为对照。静态编译器和脚本路径沿用 `185e5643`；两提交间的九次更新未改变 mining/DSL 源码。只使用公开规范式、编译器和人工合成统计量，未读取私有数据、真实收益或封存标签；未改生产代码、阈值、字段表、费用或首季策略。不签发 T5、P08 或 P11b。

## 1. 先冻结、再测试

- A 轨：经济事实、计量角色、时间窗、符号必须独立于 AST。三个原种子 V06、M05、E04 与目标表达式均来自仓库 DSL 样例；待证的机制标签不当成真实因子。
- B 轨：只测试 P08a 原 `_mutations` 的静态邻域及**分别**新增位置编辑、窗口编辑、时间算子插入。每种从同一个固定父式出发，各 36 槽（1 个种子 + 35 次草案机会），按固定 SHA256 键排序，不足记空，不按收益选父；草案先计机会，再编译。所有菜单与种子都冻结。此处计的是草案机会，不是 P08a 正式付费配额或 H3 的最终定义。另做完整静态邻域和指定边证明，避免将固定槽未触及误称不可达。
- M 轨：六个匿名式属于三个合成**真实**机制 Q/Q/Q/Q/S/F。分组只影响提议概率，不改变统计效应。先精确枚举两抽，再运行盲置真值：六种情景，每种 20,000 个独立合成世界，10 种策略按同一随机输入配对。模型、种子、效果、阈值、选优和分母先锁；公布全部情景，不挑选赢家。
- 这里只验证局部方法和可否证预测。没有模拟周频截面、成本、PIT 面板或完整 G2-A/G1-D。统计阈值只为教学实验，不等同正式评估器。

## 2. B 轨：实际编译器的可达性

运行时直接读取现有 `search.py` 的纯静态 `_mutations` 函数和 `dsl.py` 编译器，逐种子校验研究基线菜单合法身份集合与原函数一致。环境缺 exchange-calendars，故不导入整个搜索运行器；静态函数原文通过 AST 提取执行，未打桩其内部判断。完整 P08 运行与全套测试本轮未执行。

### 2.1 全菜单合法新 AST 与固定 36 槽

每格为：完整菜单原始动作 / 合法唯一子式；固定预算种子+首见、非法、重复、空位（四项之和 36）。

| 起点 | 单一改变 | 全菜单 原始 / 唯一 | 首见含种子 | 非法 | 重复 | 空位 |
|---|---|---:|---:|---:|---:|---:|
| V06 | 原版 | 54 / 26 | 20 | 16 | 0 | 0 |
| V06 | 位置 | 72 / 26 | 17 | 16 | 3 | 0 |
| V06 | 窗口 | 54 / 26 | 20 | 16 | 0 | 0 |
| V06 | 时间算子 | 54 / 26 | 20 | 16 | 0 | 0 |
| M05 | 原版 | 20 / 19 | 20 | 1 | 0 | 15 |
| M05 | 位置 | 22 / 19 | 20 | 1 | 2 | 13 |
| M05 | 窗口 | 20 / 19 | 20 | 1 | 0 | 15 |
| M05 | 时间算子 | 20 / 19 | 20 | 1 | 0 | 15 |
| E04 | 原版 | 35 / 34 | 35 | 1 | 0 | 0 |
| E04 | 位置 | 40 / 34 | 30 | 1 | 5 | 0 |
| E04 | 窗口 | 39 / 38 | 35 | 1 | 0 | 0 |
| E04 | 时间算子 | 65 / 59 | 33 | 3 | 0 | 0 |

**结论反转：** E04 插入时间算子使合法邻域扩大 34→59，但固定草案机会的唯一身份从 35 降至 33。位置编辑对这三个起点未扩展完整合法身份；反而 V06、E04 固定槽分别少 3、5 个首见。位置编辑本身不是无用，而是需要特定的重复叶子父式；按 AST 节点数量抽样会使同一叶子换法被重复表示。改用固定合法身份菜单后，数学上最多可覆盖 min(35,合法子式数)+1：V06 27、M05 20、E04 原版 35 / 窗口与时间算子 36。此为**静态上界**而非运行效果，且事先的合法性筛查如何计费仍待 H3 裁决。不能将无效草案藏起来。

### 2.2 三条边级反证（实际通过 DSL 编译）

| 路径 | 起点→中间式→目标 | 原菜单 / 新动作 | A 轨解释与硬约束 |
|---|---|---|---|
| E04→E01 | `rank(sum(n_buy,5))` → `rank(sum(ins_buy,5))` → `rank(sum(ins_buy,21))` | 首边原版可达；末边原版不可达、新窗口动作可达，history=20 | 同窗先换申报件数为金额，再变观察窗；D13/14 的事实链与交易行、价格、覆盖须分别验。不得把金额差解释为独立人数差。 |
| M05→M01 | `neg(rank(si_ratio))` → `neg(rank(ret))` → `neg(rank(cumret(ret,5)))` | 首边原版可达；末边原版不可达、新时间算子可达，history=5 | 卖空信息变成价格反转，不能继承机制假说；D19 和 D05–10 分开核，累计收益须真实可见端点。 |
| 重复叶子→配对 | `add(rank(ocf),rank(ocf))` → `add(rank(ocf),rank(profit))` | 原全字符串替换错过边；位置编辑可达，history=0 | 同一财季 OCF 与 profit 对照。该加法不是 V06 的原始差额比率；同一共享财报无法自动算独立机制。 |

原菜单没有产生新的滚动算子或窗口常数的动作；从 M05 这样的无时间窗口根式出发，迭代基础动作也不能产生 cumret。本次只证明指定边及结构不变量，未声称新式一定会出现在实际自适应路径，更未声称有效。三个种子和上述边是**事先指定的正控**，不能用作经济效应确认。

## 3. M 轨：机制分组错误的精确压力试验

六式同等可编译、均合法，仅为教学菜单。00 式等权重复抽；10 组等权重复抽；01 式等权、移除已抽同一式；11 组等权、只移除已抽同一式。B2 正确组等权、抽过一组即移除该组；M1/M2 错误合并 S 与 F（分别只去式、去组）；S1/S2 将 Q 错拆为两个二式组；P1 审查过强先验（Q 总权重 .9，S/F 各 .05，只去式）。后五类是独立压力对照，不混入 2×2 交互项。枚举全部 36 个有序对，校验权重和为 1；每格固定 2 次机会。

| 策略 | 触及 Q | 触及 S/F 各 | 平均触及真实机制数 | 同时触及 S 和 F | 同时触及指定 Q1、Q2 |
|---|---:|---:|---:|---:|---:|
| 00 | 8/9 | 11/36 | 3/2 | 1/18 | 1/18 |
| 10 | 5/9 | 5/9 | 5/3 | 2/9 | 1/72 |
| 01 | 14/15 | 1/3 | 8/5 | 1/15 | 1/15 |
| 11 | 2/3 | 41/66 | 21/11 | 1/3 | 1/66 |
| B2 | 2/3 | 2/3 | 2 | 1/3 | 0 |
| M1 | 5/6 | 10/21 | 25/14 | 1/6 | 1/28 |
| M2 | 1 | 1/2 | 2 | **0** | 0 |
| S1 | 5/6 | 10/21 | 25/14 | 1/6 | 1/28 |
| S2 | 5/6 | 1/2 | 11/6 | 1/6 | 0 |
| P1 | 189/190 | 326/2945 | 377/310 | 1/190 | 81/620 |

M2 和 B2 的平均真实机制数都等于 2，然而 M2 **永不同时发现 S、F**。所以即使机制数看起来完美，错误合并也能完全破坏机制配对归因；错拆 Q 则重复探索共享事实，同时削弱其他机制触及概率。先验 P1 对 Q 近乎保送，S/F 碰到的概率却只有 11.07%。若真驱动在菜单之外，任何上述分组均无触及机会。此为结构限制，不是「市场没有这类效应」。

## 4. 独立合成世界：触及不等于检出

每情景 20,000 个独立世界。训练和确认分别生成六个标准正态统计量：每式为 √.75×同真实族噪声 + √.25×个体噪声 + 2×真值指示。训练、确认噪声独立、无时序或市场含义。每个策略抽同等两次候选；若重复同一个式，则复用同一统计量，不能凭重复读数产生独立证据。选择训练 Z 最大者（平局先抽）；训练 Z≥1.645 且独立确认 Z≥1.96 才记一次玩具晋升。真值 Q、S、F 或 S+F 时，被晋升且所属真实族为真才计真检出。null 与 outside 菜单内全零；outside 区分「存在菜单外真驱动但不可提出」的结构无功效与全零。不同政策共享合成输入和抽样 uniform 配对；6 情景使用独立随机数，随机种子 26122602；不存在留出集调参。没有模拟 P08 的收益驱动父代迁移或反馈；这是冻结玩具策略的全过程，不是 P11 真正的全路径政策。

下表数值由原始整数 / 20,000，百分数按显示舍入。S+F 只允许选一个，表中是至少一个已找回，不是同时找回两个。

| 策略 | Q 检出 | S 检出 | F 检出 | S+F 检出 | 全零误晋升（计数） | 全零单侧 95% 上界 | 菜单外误晋升 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 00 | 30.945% | 10.055% | 10.105% | 18.180% | 0.165% (33) | 0.221% | 0.240% |
| 10 | 18.405% | 17.800% | 18.025% | 31.500% | 0.195% (39) | 0.255% | 0.165% |
| 01 | 32.595% | 10.835% | 11.000% | 19.975% | 0.200% (40) | 0.260% | 0.295% |
| 11 | 22.055% | 19.895% | 20.025% | 33.350% | 0.275% (55) | 0.344% | 0.220% |
| B2 | 21.540% | 21.230% | 21.545% | 36.440% | 0.280% (56) | 0.350% | 0.220% |
| M1 | 28.535% | 15.405% | 15.435% | 26.995% | 0.210% (42) | 0.272% | 0.290% |
| M2 | 32.560% | 16.280% | 16.410% | 32.185% | 0.175% (35) | 0.232% | 0.250% |
| S1 | 28.535% | 15.405% | 15.435% | 26.995% | 0.210% (42) | 0.272% | 0.290% |
| S2 | 28.165% | 16.320% | 16.350% | 28.650% | 0.195% (39) | 0.255% | 0.285% |
| P1 | 36.920% | 3.610% | 3.765% | 7.035% | 0.185% (37) | 0.243% | 0.205% |

菜单外真驱动在 10 个策略中检出均为 0。全零 10 项上界为逐项 Clopper–Pearson 单侧 95%，非多声明同时置信上界。下列配对差值是百分点和近似逐项 95% Wald 区间，非正式检验。

| 情景 | 比较 | 真检出差（百分点） | 95% 区间 |
|---|---|---:|---|
| Q | 11-00 | -8.89 | [-9.52, -8.26] |
| Q | B2-11 | -0.52 | [-0.67, -0.36] |
| Q | M2-B2 | +11.02 | [+10.38, +11.66] |
| Q | S2-B2 | +6.62 | [+5.99, +7.26] |
| Q | P1-11 | +14.87 | [+14.21, +15.52] |
| S | 11-00 | +9.84 | [+9.22, +10.46] |
| S | B2-11 | +1.33 | [+1.04, +1.63] |
| S | M2-B2 | -4.95 | [-5.50, -4.40] |
| S | S2-B2 | -4.91 | [-5.47, -4.35] |
| S | P1-11 | -16.29 | [-16.80, -15.77] |
| F | 11-00 | +9.92 | [+9.46, +10.38] |
| F | B2-11 | +1.52 | [+1.35, +1.69] |
| F | M2-B2 | -5.13 | [-5.69, -4.58] |
| F | S2-B2 | -5.20 | [-5.70, -4.69] |
| F | P1-11 | -16.26 | [-16.80, -15.72] |
| S+F | 11-00 | +15.17 | [+14.51, +15.83] |
| S+F | B2-11 | +3.09 | [+2.79, +3.39] |
| S+F | M2-B2 | -4.25 | [-4.90, -3.61] |
| S+F | S2-B2 | -7.79 | [-8.43, -7.15] |
| S+F | P1-11 | -26.31 | [-26.96, -25.67] |

在 2×2 中，合并对 Q 比基线低 8.89 个百分点，但对 S、F 分别高 9.84、9.92；交互项分别为 Q +2.000、S +1.315、F +1.105、S+F +0.055 个百分点（未做联合推断，不能宣称协同）。B2 的正确分组可提升低频组触及与检出；错误合并或拆分时 S/F 各损失约 5 个百分点。过强 Q 先验的 Q 收益伴随 S/F 约 16 个百分点的损失。因此 **不能用平均机制覆盖，亦不能用某一有利真值分布，作为选择搜索策略的唯一奖励**。在真实市场可能的机制异质性、信号强度、因子相关、可交易覆盖及成本均尚未知。本实验无 p 值选择校准、真实发现率、正式风险上限或有效性结论。确认独立是人为生成的；真实研究不能自称拥有这一条件。

## 5. U2、B2-research、M2-research 版本决策（待独立评分）

| 提案 | P1-A 的机制／数据约束 | P1-B 的可实施试验 | 本轮处置 |
|---|---|---|---|
| R2-01 同源、同组、同式分层 | 同一申报或原始事实可能提供不同经济计量；同序不能替代子树 | 严格规范式只在臂内、同评估版本预筛；组内保留归因配对；禁止按组硬删 | **推荐纸面修改**，证据为精确错分反例；不改生产 |
| R2-02 分三种新邻域 | 改字段、窗口、机制分别重新登记假说；财务现有字段与每日时序字段分开 | 在固定资源下各自消融，按位置、窗口、时间算子单独计数，用边级正控验证可达性 | **推荐纸面修改**；保留原版且不得混淆结构与实际命中 |
| R2-03 先验防误判 | 机制先验不确定时不能以过强确信锁死新机制；缺数据不等于机制失败 | 事前规定探索出口；输入同权下压力测试正确、错合、错拆、菜单外。机制真值盲置；全零另报 | **推荐纸面修改**；不选定探索概率 |
| R2-04 全量扩张动作 | 扩容不必然提高经济多样性 | E04 合法邻域+25，固定 36 槽首见−2 | **拒绝直接采纳**；须按预筛口径与实际预算复验 |
| R2-05 最大覆盖硬去组 | 误分可能掩盖真正独立机制 | M2 平均组数 2，但 S/F 配对概率 0 | **拒绝硬规则**；重开条件是分组误差、归因任务与独立统计签发 |
| R2-06 Q 重先验 | 只有预先知道真实驱动才有优势 | P1 Q 真值好但 S/F 差 | **拒绝唯一先验**；未知分布时不以单一情景选择 |

沿用冻结四项 rubric，独立评分四栏均未取得；本轮是 Astra 实验和推荐，不是 Chloe 接受，也不计入停滞或通过轮数。下次需从同一事实链抽取可核对的组内对照（如申报密度与金额），分开列原料语义与真实机制两轴。分组置信不足时保留多个竞争标签。任何一条 PIT/权利/字段硬门不足时直接阻断，不使用探索出口规避。

**建议对 M 接口新增研究字段（不改生产）：** `fact_lineage_id`、`measurement_role`、`hypothesis_id`、`group_assignment_version`、`group_confidence`、`paired_control_id`、`strict_plan_id`、`required_window`、`reachable_edge_type`、`admission_state`。结合原 J01/J05/J10 的反例，区分严格等价、可能同源、可能同机制、共同支持、训练样本同序；仅严格身份可作冻结同臂预筛研究，不能据此减少正式多重检验分母或删除试验收据。

## 6. R3 的预注册提纲和验收（尚未运行）

1. 将三种新增动作独立带入不读标签的实际多轮 BFS/冻结资源探索。预先设共同父代计划，对原菜单与「规范合法身份先审」分列总草案、合法身份、重复、空位、成本、达到预定目标最小深度；跨父代严格同臂历史，不能偷读其他臂。加入重复请求、父式次序和全无合法子式的正负控。不给候选经济得分。
2. 预注册两阶段探索/归因策略：先探索机制组，随后保留事前指定同组反例配对。固定总付费机会及确认份额，比较单纯去式、硬去组、独立探索/归因；将误分概率与真实组内差异分层，至少含相关复制与相互作用的情景。不要在看 R3 结果后更改该轮的资源、组或主要终点。
3. 将 U↔B 的有结果反馈单列：改变 A 机制簇/先验、生成器、父代、停止、合并的策略每个模拟季从起点重放；固定无标签事实库、版本、随机输入、权限；按独立世界计 null/partially true/错分/时钟误用/成本压力及预算耗尽。错误或未判不能默认为成功。该完整工程和 P11a/b 需独立复核，不能拿本研究数字替代。
4. J02/J03 仍须逐字段原始时钟和权限；J06/J07/J08/J09 仍依赖 P08c 与 P09 的隔离和恢复联试；J11 真政策校准未完成；J12 缺数据、未送验、未签收保持不同状态。D43、P10、P11、P06b、P12 正式放行仍为缺证，原首季禁止实盘和真实搜索。

## 未决问题

| 问题 | 影响 | 推荐默认做法 |
|---|---|---|
| 先验强度和组置信的审批方式 | 导致冷门机制漏检或重复付费 | 先冻结多种错分及菜单外压力，不以本轮选数；独立统计负责人预批准 |
| 合法预筛动作及空槽的 H3 计数 | 固定槽可能不是等费 | 草案机会、代理调用、正式评估、资源空位全部分报；保留原计数直至裁决 |
| 真实组确认和 D43 交付 | 无法推断真实周 IC、成本与经济增量 | 不读取封存标签，核实字段血缘、时间、许可和覆盖，签收后另行预登记 |
| T5 联合阶段何时进入工程 | 原 P08b/c、P09 尚未完整；T5 优先级不能自行撤销 | 维持研究优先，待负责人复核后推进工程；原 59 项与七门不减 |

## 复算凭据

Python/NumPy 2.3.5 / SciPy 1.17.0。以下完整研究脚本在临时目录运行两次，结果 JSON 逐字节一致。需仓库源码在 PYTHONPATH，研究报告之外无生产补丁。复制代码块为 `experiment.py`，运行 `PYTHONPATH=src python experiment.py > results.json`。
- 脚本 SHA256: `d1503e22db8c497d9b48d0060391f02693c599abd32b1c6dae0e1fb09185451d`
- 结果 SHA256: `fb63463bc6e3504678c93d9ef200ccf0e7e98fa1d56061121674a9bacc511564`
- 以上摘要仅可核对本地结果，不是独立复核签字。运行器依赖缺失，未执行全套工程验收。

```python
"""T5-R2 isolated research, no market data. Frozen specification before execution:
- explicit 36 proposal slots per seed/policy, no replacement; fixed seed parent
- actual compiler, raw P08a menu plus one action; shared hash ordering
- exact ordered pairs of six anonymous formulas; independent reset each draw/world
- normal test-statistic teaching model, 20,000 independent worlds per truth scenario
  seed 26122602, rho=.75 within true family, effect=2; one selected by max train Z
  train >=1.645, independent confirmation >=1.96; no tuning or production gate
- 2x2 formula/group weighting x with/without exact formula removal; B2 removes group
  correct, false merge S/F, false split Q into two; prior-stress Q-heavy separate.
All thresholds/IDs are toy-only. No trading/market labels/real evaluator access.
"""
import collections,hashlib,itertools,json,math,os
from fractions import Fraction as F
import numpy as np
from scipy.stats import beta
from mining.dsl import compile_expression, DslError, FIELDS, WINDOWS, Node
# Load exactly the repository's pure static function without importing runtime dependencies.
import ast, csv, inspect
from pathlib import Path
from mining.ledger import Rejected
import mining.dsl as dsl
root=Path(inspect.getfile(dsl)).resolve().parents[2]
module=ast.parse((root/'src/mining/search.py').read_text())
func=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='_mutations')
exec(compile(ast.Module(body=[func],type_ignores=[]),str(root/'src/mining/search.py'),'exec'))
with (root/'configs/dsl_examples.csv').open() as f:
    examples={r['id']:r['expression'] for r in csv.DictReader(f)}

SEEDS=('V06','M05','E04')
def key(*a): return hashlib.sha256(json.dumps(a,separators=(',',':')).encode()).hexdigest()
def paths(n,p=()):
    yield p,n
    for i,c in enumerate(n.args): yield from paths(c,p+(i,))
def rep(n,p,x):
    if not p:return x
    i,*tail=p
    return Node(n.name,n.args[:i]+(rep(n.args[i],tuple(tail),x),)+n.args[i+1:])
def raw(parent):
    e=parent.canonical
    out=[(f'wrap:{op}',f'{op}({e})') for op in ('neg','rank','zscore')]
    out.append(('neutral',f'neutral({e},industry)'))
    for field,spec in FIELDS.items():
        if not spec.island or spec.island!=parent.island:continue
        for op,t in itertools.product(('add','sub'),('rank','zscore')):
            out.append((f'{op}:{t}:{field}',f'{op}({e},{t}({field}))'))
        for old in parent.fields:
            if old!='industry':out.append((f'replace:{old}:{field}',e.replace(old,field)))
    out.extend((f'drop:{i}',arg.render()) for i,arg in enumerate(parent.tree.args) if arg.args)
    return out
def extras(p,which):
    out=[]
    for path,n in paths(p.tree):
        if which=='position' and not n.args and n.name in FIELDS and n.name!='industry':
            for f,spec in FIELDS.items():
                if spec.island==p.island and f!=n.name:
                    out.append((f'position:{path}:{f}',rep(p.tree,path,Node(f)).render(canonical=False)))
        if which=='window' and not n.args and n.name in WINDOWS:
            for w in sorted(WINDOWS-{n.name}):
                out.append((f'window:{path}:{w}',rep(p.tree,path,Node(w)).render(canonical=False)))
        if which=='rolling' and not n.args and n.name in FIELDS and FIELDS[n.name].kind.daily:
            for op,w in itertools.product(('sum','mean','std','lag','delta','cumret'),sorted(WINDOWS)):
                out.append((f'rolling:{path}:{op}:{w}',rep(p.tree,path,Node(op,(n,Node(w)))).render(canonical=False)))
    return out
def child(p,s):
    return compile_expression(s,p.arm,parents=(p,),operation='mutation')
def structural():
    result={}
    for id in SEEDS:
        p=compile_expression(examples[id],'main')
        result[id]={}
        for policy in ('base','position','window','rolling'):
            candidates=raw(p)+(extras(p,policy) if policy!='base' else [])
            legal=set();errors=collections.Counter()
            for _,s in candidates:
                try:legal.add(child(p,s).identity)
                except DslError as ex:errors[ex.code]+=1
            if policy=='base':assert legal==set(_mutations(p))
            chosen=sorted(candidates,key=lambda x:key('r2',id,*x))[:35]
            seen={p.identity}; counts=collections.Counter(seed=1)
            for _,s in chosen:
                try:q=child(p,s)
                except DslError: counts['invalid']+=1;continue
                if q.identity in seen:counts['repeat']+=1
                else:counts['new']+=1;seen.add(q.identity)
            counts['empty']=35-len(chosen)
            assert sum(counts.values())==36
            result[id][policy]={'raw':len(candidates),'all_legal_unique':len(legal),'all_invalid':sum(errors.values()),'slots':dict(counts),'unique_with_seed':len(seen)}
    witnesses=[]
    for start,inter,target,kind in [
      ('rank(sum(n_buy,5))','rank(sum(ins_buy,5))','rank(sum(ins_buy,21))','window'),
      ('neg(rank(si_ratio))','neg(rank(ret))','neg(rank(cumret(ret,5)))','rolling'),
      ('add(rank(ocf),rank(ocf))',None,'add(rank(ocf),rank(profit))','position')]:
        p=compile_expression(start,'main')
        if inter:
            mid=child(p,inter);assert mid.identity in _mutations(p);p=compile_expression(mid.canonical,'main')
        q=child(p,target)
        base=q.identity in _mutations(p)
        ext=set()
        for _,s in extras(p,kind):
            try:ext.add(child(p,s).identity)
            except DslError:pass
        assert not base and q.identity in ext
        witnesses.append({'start':start,'inter':inter,'target':target,'added_action':kind,'base_edge':base,'added_edge':True,'fields':q.fields,'history':q.history})
    return {'seed_tests':result,'witnesses':witnesses}

TRUE=('Q','Q','Q','Q','S','F')
GROUPS={'correct':TRUE,'false_merge':('Q','Q','Q','Q','SF','SF'),'false_split':('Q1','Q1','Q2','Q2','S','F')}
def policy(u,b,groups):
    n=len(groups);c=collections.Counter(groups)
    if u=='formula':p=[F(1,n)]*n
    elif u=='group':p=[F(1,len(c)*c[g]) for g in groups]
    else: # deliberate overconfident prior, Q=0.9
        p=[F(9,40)]*4+[F(1,20)]*2
    pairs={}
    for i,j in itertools.product(range(n),repeat=2):
        ok=[k for k in range(n) if b=='replace' or (b=='formula' and k!=i) or (b=='group' and groups[k]!=groups[i])]
        pairs[i,j]=p[i]*p[j]/sum(p[k] for k in ok) if j in ok else F(0)
    assert sum(pairs.values())==1
    return pairs
def cfgs():
    for tag,u,b,group in [('00','formula','replace','correct'),('10','group','replace','correct'),('01','formula','formula','correct'),('11','group','formula','correct'),('B2','group','group','correct'),('M1','group','formula','false_merge'),('M2','group','group','false_merge'),('S1','group','formula','false_split'),('S2','group','group','false_split'),('P1','overconfident','formula','correct')]:
        yield tag,policy(u,b,GROUPS[group])
def exact(pairs):
    return {'touch_'+g:str(sum(p for (i,j),p in pairs.items() if g in (TRUE[i],TRUE[j]))) for g in ('Q','S','F')} | {
    'true_groups':str(sum(p*len({TRUE[i],TRUE[j]}) for (i,j),p in pairs.items())),
    'Q_pair01':str(sum(p for (i,j),p in pairs.items() if {i,j}=={0,1})),
    'S_F_pair':str(sum(p for (i,j),p in pairs.items() if {TRUE[i],TRUE[j]}=={'S','F'}))}
def sim():
    rng=np.random.default_rng(26122602);N=20000;rho=.75;res={};paired={}
    configs=dict(cfgs())
    for scenario in ('null','Q','S','F','outside','S+F'):
        sc=np.array([g==scenario or (scenario=='S+F' and g in ('S','F')) for g in TRUE])
        # independent per scenario; all policies use same latent draws, same U's, same test noise
        group=np.array([0,0,0,0,1,2])
        def z():
            return math.sqrt(rho)*rng.standard_normal((N,3))[:,group]+math.sqrt(1-rho)*rng.standard_normal((N,6))+2*sc
        train=z(); confirm=z();u=rng.random(N);out={};flags={}
        # select ordered pair by shared uniforms; distinct pairs ordered deterministically
        for tag,pairs in configs.items():
            keys=list(pairs);cdf=np.cumsum([float(pairs[k]) for k in keys]);cdf[-1]=1.
            ij=np.array(keys)[np.searchsorted(cdf,u,side='right')]
            rows=np.arange(N)
            sel=np.where(train[rows,ij[:,0]]>=train[rows,ij[:,1]],ij[:,0],ij[:,1])
            passed=(train[rows,sel]>=1.645)&(confirm[rows,sel]>=1.96)
            true=passed&sc[sel];false=passed&~sc[sel]
            touch=sc[ij].any(axis=1)
            x=int(false.sum())
            out[tag]={'true':int(true.sum()),'false':x,'touch':int(touch.sum()),'no_promotion':int((~passed).sum()),'false_upper95':float(beta.ppf(.95,x+1,N-x)) if x<N else 1.0}
            flags[tag]=true.astype(int)
        for a,b in [('11','00'),('B2','11'),('M2','B2'),('S2','B2'),('P1','11')]:
            d=flags[a]-flags[b];m=d.mean();se=d.std(ddof=1)/math.sqrt(N)
            paired[f'{scenario}:{a}-{b}']=[round(float(m),6),round(float(m-1.96*se),6),round(float(m+1.96*se),6)]
        res[scenario]=out
    return {'worlds_per_scenario':N,'results':res,'paired':paired}
if __name__=='__main__':
    print(json.dumps({'structure':structural(),'exact':{k:exact(p) for k,p in cfgs()},'sim':sim()},indent=2,sort_keys=True))

```
