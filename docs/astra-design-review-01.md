# SigmaFi Cross-Sectional RSI · 第一轮设计审阅

**审阅日期**　2026-12-24　｜　**协同处理**　Chloe、Muse　｜　**基线**　[main · d0340fd](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/tree/d0340fdcabc03f874f0b6392e34066b4db1fc8d5)

**共 26 项，10 个 BLOCKER、14 个 MAJOR、2 个 MINOR。建议暂缓第一季正式因子搜索。**

本轮审阅覆盖六份设计文档，按 Amendment 01 拟合并后的 v2.1 口径处理冲突。该补丁在审阅基线中仍待确认。另核对了仓库现有 ETL、评估器配置和账本定义。本轮未连接 bt 平台，平台数据质量判断以文档及其中记录的导出样本为限。R11、R12 的结果为统计情景计算，未使用真实策略收益。

[逐条处理表](#tracker) · [BLOCKER](#blocker) · [MAJOR](#major) · [MINOR](#minor) · [总判断](#judgment) · [审阅文件和参考资料](#sources)

<a name="tracker"></a>

## 逐条处理表

请按原编号记录处理意见。采纳或部分采纳的条目填写修改章节、提交链接及验证结果，暂缓或不采纳的条目写明理由和剩余风险。相关修订记入 [design-ledger.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/main/docs/design-ledger.md)，复核时沿用 R1–R26 编号。表内状态均为本轮交接时的初始值。

| 编号 | 严重度 | 核对事项 | 负责人 | 处理状态 | 修订证据或保留理由 | 复核结果 |
|---|---|---|---|---|---|---|
| [R1](#r1) | BLOCKER | 特征、执行与标签时钟 | — | 待处理 | — | 待复核 |
| [R2](#r2) | BLOCKER | 提案与评估的读取权限 | — | 待处理 | — | 待复核 |
| [R3](#r3) | BLOCKER | 节假日与持仓重叠 | — | 待处理 | — | 待复核 |
| [R4](#r4) | BLOCKER | VWAP 与收益标签 | — | 待处理 | — | 待复核 |
| [R5](#r5) | BLOCKER | 总收益复权缺失 | — | 待处理 | — | 待复核 |
| [R6](#r6) | BLOCKER | 234 只核心池历史成分 | — | 待处理 | — | 待复核 |
| [R7](#r7) | BLOCKER | 验证结果回流搜索 | — | 待处理 | — | 待复核 |
| [R8](#r8) | BLOCKER | 多重检验通过条件 | — | 待处理 | — | 待复核 |
| [R9](#r9) | BLOCKER | 历史持仓的 PIT 边界 | — | 待处理 | — | 待复核 |
| [R10](#r10) | BLOCKER | 失败记忆冷启动 | — | 待处理 | — | 待复核 |
| [R11](#r11) | MAJOR | 有效周数与联合功效 | — | 待处理 | — | 待复核 |
| [R12](#r12) | MAJOR | Newey-West 有限样本校准 | — | 待处理 | — | 待复核 |
| [R13](#r13) | MAJOR | 账本与统计检验计数 | — | 待处理 | — | 待复核 |
| [R14](#r14) | MAJOR | 季度预算及重校路径 | — | 待处理 | — | 待复核 |
| [R15](#r15) | MAJOR | 整季错误晋升概率 | — | 待处理 | — | 待复核 |
| [R16](#r16) | MAJOR | 13F 与 FINRA 修订时钟 | — | 待处理 | — | 待复核 |
| [R17](#r17) | MAJOR | 主键唯一性与异常日期 | — | 待处理 | — | 待复核 |
| [R18](#r18) | MAJOR | 模型记忆与终审窗口 | — | 待处理 | — | 待复核 |
| [R19](#r19) | MAJOR | 借券可得性 | — | 待处理 | — | 待复核 |
| [R20](#r20) | MAJOR | 成本单位与实际成交量 | — | 待处理 | — | 待复核 |
| [R21](#r21) | MAJOR | Archive 格子可达性 | — | 待处理 | — | 待复核 |
| [R22](#r22) | MAJOR | Bandit 配额及重启 | — | 待处理 | — | 待复核 |
| [R23](#r23) | MAJOR | 双臂重复归属与送验率 | — | 待处理 | — | 待复核 |
| [R24](#r24) | MAJOR | 残差影子判别 | — | 待处理 | — | 待复核 |
| [R25](#r25) | MINOR | 假设 JSON 字段数 | — | 待处理 | — | 待复核 |
| [R26](#r26) | MINOR | 数据目录版本与编号 | — | 待处理 | — | 待复核 |

<a name="blocker"></a>

## BLOCKER · 执行会出错或可能产生假信号

<a name="r1"></a>

### R1. 特征时钟与标签时钟的接口契约互相冲突

**出处**　`design-v2-amendment-01.md` §B2、§C1，`sigmafi-platform-map.md` §2、§3.7。

补丁要求所有 evaluator 输入通过决策时刻 `as_of` 读取，同时禁止 evaluator 使用未来方向函数。计算 IC 却需要取得未来五日收益。严格执行现有契约会取不到标签，直接放宽契约又会给特征计算留下读取未来数据的入口。

**建议修改**

明确三个独立的时间字段。

- `decision_ts` 决定特征可见集合。
- `execution_ts` 决定实际入场与成交成本。
- `label_known_at` 决定何时允许读取已成熟的收益标签。

拆分 Feature Reader 与 Outcome Reader，后者仅限评估器内部使用。候选表达式、信号向量及目标持仓冻结后，才能连接已成熟标签。

增加一项验收测试。任意改动决策时刻之后才可知的收益、公司行动和退市记录，历史信号矩阵必须逐字节不变。

<a name="r2"></a>

### R2. Raw 数据开放使提议者与评估器的隔离失效

**出处**　`design-v2.md` §5.5、§9.1，`design-v2-amendment-01.md` §B2-1、§B2-4，`astra-handoff.md` P0-2。

补丁允许研究员和 agent 只读探索 raw 数据。平台 socket 又没有回测时间上限。即使 evaluator 只返回分档，提案模型仍可能通过 raw 数据自行计算历史收益、验证假设，绕过试验计数。强制填写 `as_of` 也不能阻止调用者主动传入较晚日期。

Astra 同时负责开发评估器和提出候选。运行期只读无法消除开发会话、调试日志和校准结果带来的信息污染。

**建议修改**

按身份建立独立权限矩阵。

| 身份 | 允许访问 |
|---|---|
| Proposer | DSL、字段元数据、分档反馈、所属臂失败记忆 |
| Evaluator | 冻结特征、成熟标签、成本数据、精确指标 |
| Data Engineer | 原始数据、清洗结果、质量报告 |
| Auditor | 独立审计结果、访问日志、经授权的封存样本 |

提案身份禁止直接访问 raw、SDK、socket、收益缓存和精确评估日志。开发与提案使用独立凭据、会话和记忆。后端按身份限制可查询的最晚时刻。

PIT 验收必须包含三类拒绝测试，分别尝试传入未来 `as_of`、直接读取原始数据、读取其他角色缓存。

<a name="r3"></a>

### R3. 周频调仓加五交易日持有并不天然非重叠

**出处**　`design-v2.md` §1.1、§5.1，`astra-factor-mining-playbook.md` §3.1。

手册将周频五日持有直接认定为非重叠序列。遇到节假日，该条件不成立。

例如 2026 年 9 月 7 日周一美股休市。9 月 4 日信号于 9 月 8 日执行，若在入场后第 5 个交易日的 VWAP 退出，退出时间为 9 月 15 日，而下一轮信号已于 9 月 14 日入场。[参考资料 1](#ref1)

这会影响收益标签、资本占用、换手、持仓重叠及标准误。

**建议修改**

主评估口径采用相邻两次实际调仓 VWAP 之间的总收益，允许持有交易日数随交易日历变化。

固定五交易日收益另作研究指标。如果坚持固定五日持仓，必须显式模拟重叠仓位及资金分配，并按实际退出时间剔除训练集与验证集边界上相互重叠的标签（purge）。

<a name="r4"></a>

### R4. 主 label 与真实执行价格没有统一

**出处**　`design-v2.md` §5.1，`design-v2-amendment-01.md` §C1，`sigmafi-platform-map.md` §3.1。

主设计要求下一交易日 VWAP 执行，补丁将日频 panel total-return bar 定为主标签来源，却没有明确日频表是否支持所需 VWAP。

现有分钟源有三个限制。

- Tiger 全市场 consolidated 数据从 2026 年才开始。
- Exchanges 分钟数据从 2018 年 5 月开始，仅包含交易所成交量。
- `since_2018` 使用截至 2026 年曾入选期权 top500 的名单，回看早年截面会引入未来选名信息。

如果最终以 close-to-close 收益代替 VWAP-to-VWAP，隔夜跳空和不可捕获的价格变化会被计入 alpha。

**建议修改**

冻结唯一主标签定义，包括入场 VWAP、退出 VWAP、交易时段、成交量来源、分红和公司行动调整。

若长历史无法复原统一 VWAP，单独标记代理执行窗口，并在共同样本上测算代理偏差。禁止将两种执行口径拼成一条净 Sharpe 曲线。

<a name="r5"></a>

### R5. 2026 年下半年 total-return 缺失可能系统性改变样本

**出处**　`design-v2-amendment-01.md` §C1、§E-R26、§G，`sigmafi-platform-map.md` §2、§5。

平台说明 2026-07-22 后非 witness 股票的 total 复权因子大面积缺失，主标签又依赖该因子。

补丁规定缺失超过阈值则停用截面，但没有定义阈值。启动前必验的第 5 步仅抽查 AAPL、NVDA 和一只退市股票，主标签对账所在的第 9 步未列入启动必要条件。

缺失集中于非核心股票时，自动删除缺失行会改变整个截面的收益分布。

**建议修改**

将平台验证第 9 步提升为 P0，并增加全窗标签审计。

- 按周、流动性层、witness 状态及退市状态报告标签覆盖率。
- 以调仓时已确定的 universe 为分母，禁止按未来收益是否存在进行 inner join。
- 优先通过原始价格和公司行动重建总收益。
- 冻结允许的缺失率和停用规则。无法修复时，预先截断共同评估窗口并重算统计功效。

<a name="r6"></a>

### R6. 234 只核心池仍然存在 survivorship 和 selection bias

**出处**　`design-v2.md` §3.1、§10，`astra-handoff.md` §3.1、P1-3，`design-v2-amendment-01.md` §B3。

第一季采用现有 fundamental research 系统覆盖的 234 只股票，但没有给出这 234 只股票在 2018–2026 年逐周的历史入选机制。

即使所有单股字段均满足 PIT，在今天确定的 234 只名单内部进行历史回测，依然可能条件化于未来存活、规模增长和研究关注度。平台提供 PIT universe 并不能自动解决这个问题。

**建议修改**

第一季正式比较应使用历史逐周可重建的动态 universe，例如每周由当时上市状态及滞后流动性确定的 234 只股票。

现有固定核心池保留为工程测试及文本覆盖研究池。无法重建历史成员时，不允许依据该池的 H/h 判据决定搜索组织的长期胜负。

<a name="r7"></a>

### R7. Validation 反馈已经进入搜索奖励函数

**出处**　`design-v2.md` §5.4、§6.3、§7.2、§11.2，`astra-factor-mining-playbook.md` §4.2，`astra-handoff.md` P0-5。

Bandit 奖励包含全局晋升数，全局晋升需要 validation 通过。对照臂还会在 validation 失败后回滚。

因此，validation 的每个通过或失败结果都可能改变下一轮父代、配额和搜索方向。季度最多 55 次查看已经构成自适应使用。

只返回一个 bit 仍然会泄漏选择信息。文档引用的 Thresholdout 有专门的随机化与信息预算机制，当前设计没有实现这些机制。[参考资料 2](#ref2)

同时，handoff P0-5 将 bandit 更新排在 validation 之前，奖励公式却需要 validation 结果，执行顺序也无法闭合。

**建议修改**

- 搜索期的 archive、父代、bandit、重启全部由 train 决定。
- 按冻结规则产生送验候选名单，名单锁定后统一 validation。
- Validation 结果仅进入季末判读及后续独立确认。

增加反事实隔离测试。翻转所有 validation 结果后，当季搜索路径、候选序列和配额必须完全一致。

<a name="r8"></a>

### R8. 多重检验门槛存在互相矛盾的通过路径

**出处**　`design-v2.md` §5.3、§7.2、§8.2，`astra-factor-mining-playbook.md` §1.4、§3.4。

§5.3 正文要求上线候选 DSR ≥ 0.99，表格和 §7.2 又允许 `t_NW ≥ 4.0` 或 `DSR ≥ 0.99`。

例如某候选 `t_NW = 4.01、DSR = 0.96`，假设其他门槛均已通过，两处定义会给出相反结论。

按照文档自己的双侧 Bonferroni 假设，族错误率为 5%、N = 1,000 时临界值为 4.0556。即使使用标准正态近似，t = 4 的双侧 p 值约为 0.0000633，已经高于 0.00005。IC 的显著性也不能替代净组合收益的显著性。

**建议修改**

将接受门改写成唯一的布尔判定表，分别定义预测能力、经济收益、多重检验、样本外确认四项必要条件。

取消 IC 的 t 值与净收益 DSR 之间的 OR 关系。明确哪些指标用于筛选，哪些承担最终统计确认，并冻结各自的检验族和错误率目标。

<a name="r9"></a>

### R9. 历史残差影子可能使用当前持仓，直接产生前视偏差

**出处**　`design-v2.md` §6.6，`design-v2-amendment-01.md` §A5、§B4-2，`sigmafi-platform-map.md` §3.8。

补丁拟将 `book.positions()` 纳入残差影子参照书。平台地图明确写明当前 book 无 PIT，存在 data ceiling 时查询会被拒绝。

如果将今天的 11 条策略持仓冻结后投射到 2018–2026 年，历史残差 IC 已经包含未来的策略选择及持仓信息。季初冻结只能保证之后不再变化，无法修复历史污染。

**建议修改**

历史影子使用预先定义的种子因子书及逐期 PIT 暴露。真实策略持仓仅从可验证的不可变历史快照起点开始使用。

两类参照书分别报告，不得用现有持仓补齐历史空窗。

<a name="r10"></a>

### R10. 失败记忆的强制引用会导致冷启动死锁

**出处**　`design-v2.md` §4.1、§5.7，`astra-factor-mining-playbook.md` §1.3、§7，`astra-handoff.md` P0-5。

所有候选强制引用相关失败记录，否则打回 revise。两臂失败记忆又严格分区。

第一轮失败库为空时，所有合法候选都无法满足要求。新家族首次出现时同样存在问题。这还会激励模型编造不存在的失败引用。

**建议修改**

允许检索器签发 `NO_MATCH`，附带 arm、结构检索条件、记忆快照版本及零命中证据。只有程序确认零命中时才允许空引用。

P0-5 增加双臂空库冷启动和新家族零命中验收。

<a name="major"></a>

## MAJOR · 口径不清、接口缺失或规则互相矛盾

<a name="r11"></a>

### R11. 460 个周频截面的统计功效不足以支持现有信心

**出处**　`astra-factor-mining-playbook.md` §3.1，`design-v2-amendment-01.md` §C1，`astra-handoff.md` P2-2。

手册以 260 期、ICIR 0.248 对应 t≈4 推断样本量足够。这是期望统计量的近似关系，不能推出检验功效足够。

本次按真实周 ICIR = 0.20、独立正态 IC、已知方差近似、双侧 Bonferroni α=0.05、N=1,000 重新计算。

| 有效周数 | 期望 t | 通过 t≥3.5 的概率 | 通过 z≥4.056 的概率 |
|---:|---:|---:|---:|
| 460 | 4.29 | 78.5% | 59.2% |
| 368 | 3.84 | 63.2% | 41.3% |
| 260 | 3.22 | 39.2% | 20.3% |

按上述 Bonferroni 临界值，达到 80% 检验功效约需 **600 个独立周频截面**。

进一步使用 Bartlett 权重、NW L=4、无小样本修正进行每组 12 万次条件模拟。假设真实 Mean IC=0.018、Std(IC)=0.09，在 460 周下，同时达到 Mean IC≥0.018、ICIR≥0.20、t_NW≥3.5 的概率约为 **47.8%**。这还没有加入成本、DSR、PBO 和 validation 门槛。

上述均为假设情景计算，未使用平台实际收益。

**建议修改**

将功效模拟从 P2 提升为 P0。按实际预热期、切分、字段历史、缺失周及相关结构重新计算各家族的最低可检测效应，并报告整套联合接受规则的功效。

删除手册中关于样本量已经足够的结论。

<a name="r12"></a>

### R12. Newey-West L=4 与固定正态临界值的组合缺少有限样本校准

**出处**　`design-v2.md` §5.1、§5.3，`astra-factor-mining-playbook.md` §3.1。

NW 滞后长度固定为 4，但没有定义核函数、小样本修正、缺失周处理和带宽敏感性。NW 的标准误估计使用长期方差，ICIR 与 t 值之间不能直接套用独立样本关系。参见[参考资料 3](#ref3)、[参考资料 4](#ref4)。

例如假设 IC 的自相关为 $0.1^k$，使用 Bartlett L=4 时，长期方差倍率约为 1.173，460 周、ICIR=0.20 对应的 t 从 4.29 降至约 3.96。

本次另对独立正态零假设进行了有限样本数值计算。在 460 周、Bartlett L=4、无小样本修正的定义下，使用 4.06 作为临界值，单次双侧误拒概率约为 $8.93\times10^{-5}$，高于目标 $5\times10^{-5}$。

**建议修改**

冻结 NW 的完整计算定义，至少报告 L=0、4、8、13 的敏感性。正式统计门通过联合 block bootstrap 或完整零假设模拟校准，禁止依据某个候选最有利的带宽决定结论。

<a name="r13"></a>

### R13. 账本事件 N、独立策略试验数与统计检验族被混用

**出处**　`design-v2.md` §5.3、§8.2–8.3、§16.1，`astra-factor-mining-playbook.md` §3.4。

目前 N 同时包含重复表达式、候选、validation 查看、holdout 查看和配置变更。

这些事件需要审计，但统计含义不同。DSR 中的独立试验数和跨策略 Sharpe 方差不能直接由操作事件条数确定。PBO 还需要可比较的策略收益矩阵，级联早停候选未必具备完整收益序列。原始 PBO 论文也专门讨论了 guided search 的处理方式。参见[参考资料 5](#ref5)、[参考资料 6](#ref6)。

**建议修改**

并行登记四个数量。

| 计数 | 用途 |
|---|---|
| `N_ledger` | 全部操作与收益查看审计 |
| `N_evaluated` | 实际进行收益评估的候选 |
| `N_effective` | DSR 所需的独立试验数估计 |
| `N_confirmatory` | 独立确认阶段预登记的假设数量 |

PBO 明确采用哪批完整净收益序列，如何处理级联早停、重复策略及迭代搜索结果。无法构造有效矩阵时不得输出 PBO 通过结论。

<a name="r14"></a>

### R14. 1,000 次预算无法覆盖部分已经规定的执行路径

**出处**　`design-v2.md` §5.6、§8.1–8.3、§9.2、附录 A，`astra-handoff.md` P0-1、P0-5。

按 H3 字面全计数解释，仅主臂最低草案数就有以下规模。

$$
28\times60=1{,}680
$$

此外，1,000 个随机表达式的安慰剂重跑，与仅有 8 次的重评估/安慰剂预留额度不兼容。

附录 A 又允许在 H3 未关闭时承担风险启动，与 §16.1 的阻塞定义矛盾。

**建议修改**

明确结构草案、候选收益评估、固定诊断批次、人工追加查询和完整安慰剂重校分别如何计数。

完整重校应终止当前冻结版本并重新立项。删除附录 A 中允许 H3 未解决仍启动的例外。

P0 验收增加整季最坏路径预算演算。

<a name="r15"></a>

### R15. 安慰剂验收控制的是单候选入围率，未控制整季错误发现

**出处**　`design-v2.md` §5.6，`astra-factor-mining-playbook.md` §3.5，`astra-handoff.md` P0-2。

随机表达式入围率 <1% 允许 1,000 个表达式中有 9 个入围。

假设真实单候选误入围率仅为 0.1%，932 次独立评估中至少出现一次误入围的概率仍约为 60.6%。

$$
1-(1-0.001)^{932}\approx60.6\%
$$

这一示例仅说明单候选错误率与整季错误率的区别。实际候选之间存在相关性和自适应搜索，必须单独估计。

另外，未来字段作弊版没有显著提升 IC，也不能直接推断正常版已经泄漏。

**建议修改**

运行完整的零假设搜索季，包括 LLM 变异、反馈、archive、bandit 和 validation。保留收益截面协方差与时间依赖结构，同时破坏信号与未来收益的对应关系。

验收增加整季至少一次错误晋升的概率、最高 LCB 分布及错误选择主臂的概率。

泄漏检测拆成非法未来字段必须拒绝，以及隔离环境中注入已知未来收益的正控实验。

<a name="r16"></a>

### R16. PIT 修订版本与实际披露时钟仍然不完整

**出处**　`design-v2-amendment-01.md` §C1，`sigmafi-platform-map.md` §3.2、§3.6，`data-catalog.md` §3–4。

13F 的期末加 45 天不能单独证明持仓已经公开。实际申报可能延期、修订，或存在保密处理。SEC 规则也允许部分截止日期顺延。参见[参考资料 7](#ref7)、[参考资料 8](#ref8)。

仓库现有 `clean_finra` 对原始记录和修订记录使用相同的推算公开时刻，`pit_asof` 对相同市场时刻的记录依赖排序后取末行。作为备用数据通道时可能将后来的修订倒灌历史。

**建议修改**

13F 逐 accession、逐版本取期末滞后、实际公开时间和渠道可得时间的最大值。

FINRA 修订必须拥有独立版本可见时间。无法取得精确修订发布时间时，仅允许从首次观测该版本时开始使用。

新增验收，追加未来修订、打乱输入行顺序后，历史 Gold 面板哈希保持不变。

<a name="r17"></a>

### R17. 平台 PIT 的异常日期与主键基数没有进入阻断规则

**出处**　`design-v2-amendment-01.md` §B3、§C1，`data-catalog.md` 附录，`sigmafi-platform-map.md` §3.5。

数据目录记录的 2026-12-23 单日价格 panel 有 14,437 行、13,275 个 sid，`known_at` 还跨至次日。当前材料没有解释基数差异究竟来自空键、多源记录还是证券映射。

平台地图同时指出 2026-11-27 和 11-30 至 12-04 存在 universe `known_at` 异常，但补丁仍将每日 04:00 ET 作为统一描述。

直接连接可能造成重复股票权重、错误截面和未来数据混入。

**建议修改**

先按真实 `known_at` 过滤，再进行证券映射和版本选择。

冻结 `(decision_ts, sid)` 唯一性、多源优先级、空键隔离和冲突处理规则。以同日 PIT universe 左连接，要求连接前后证券数量守恒。异常日期未经核实不得使用固定时钟覆盖。

<a name="r18"></a>

### R18. 模型记忆污染与第一季 validation 的时间安排不闭合

**出处**　`design-v2.md` §9.3、§11.2–11.3、§12.1，`astra-factor-mining-playbook.md` §4.3。

手册要求 validation、paper、holdout 均在模型 cutoff 后才算数。主设计却计划在干净 holdout 尚未开始前，依靠 validation 完成第一季 H/h 判读。

其次，历史文本无条件收录只能消除语料选择偏差，无法消除当前模型回填历史文本时携带的未来知识。

**建议修改**

将第一季历史 validation 明确定义为探索性开发验证，禁止计入四关最终通过数量。

独立终审起点必须晚于以下时间中的最晚者。

- 所有参与提案、审查及打分模型的污染边界。
- 候选、规则及模型版本最后冻结时间。
- 已被研究人员或模型观察过的验证标签退出时间。

历史模型回填分数与真实前向分数分表保存。匿名孪生仅作污染诊断。

<a name="r19"></a>

### R19. 借券费率代理不能解决股票是否可借

**出处**　`design-v2.md` §3.2、§5.2、§7.2，`design-v2-amendment-01.md` §B1、§C1，`data-catalog.md` §11。

平台借券数据仅前向积累，本地 IBKR 首跑在目录中仍处于失败状态。所谓双轨数据尚未形成可验证的历史覆盖。

1%/5%/20% 分档与 >10% 禁空只能处理部分费用问题，无法处理无券、可借数量不足、盘中报价失效、召回和强制平仓。券商展示的费率和可借数量也会随供需变化。[参考资料 9](#ref9)

LLM 很容易找到依赖难借股票的高 IC 空头信号。

**建议修改**

增加逐证券的 `borrow_available_qty`、`fee_quote_ts`、`locate_status`、`recall_event`。

分别评估代理借券组合、可验证借券组合、保守禁空组合和多头倾斜组合。无券时重新构建实际可成交持仓并重算净收益。

缺少真实借券数据的结果不得计入已通过成本关的 KPI。

<a name="r20"></a>

### R20. 成本模型存在单位冲突和交易量约束错误

**出处**　`design-v2.md` §5.2，`astra-factor-mining-playbook.md` §3.3，`design-v2-amendment-01.md` §C3。

存在四个具体问题。

1. 手册写年化借券费 10% 持有 5 日约 20bp，按其公式实际为 13.89bp。按 7 个自然日才是 19.44bp。实际借券费用还需要考虑周末、节假日及结算。[参考资料 10](#ref10)
2. 主设计的 5.2% 年换手拖累与其引用的 `data-universe-plan.md` §1.4 中 2.6% 的口径混用。
3. 现有 PV ETL 中 `adv_60` 是股数，`dollar_vol_60` 才是美元成交额，`vol_60` 已经年化。冲击公式没有对应的单位契约。
4. 限制持仓为 ADV 的 10% 无法限制实际交易量。从 +10% ADV 翻到 −10% ADV，需要成交 20% ADV。

**建议修改**

统一定义单边换手率。

$$
TO_t = \frac{1}{2}\sum_i \left|w_{i,t}^{\mathrm{target}} - w_{i,t}^{\mathrm{drift}}\right|
$$

交易成本按实际双向成交金额扣除。冲击模型明确使用日波动率以及同单位的 Q 和 ADV，参与率限制作用于实际订单变化量。未成交部分延后执行，并按实际持仓计算收益。

同时冻结唯一主评估 AUM，其余规模只作容量敏感性报告。

<a name="r21"></a>

### R21. Archive 的 27 个格子可能只有 12 个实际可达

**出处**　`design-v2.md` §4.2、§6.2、§7.2，`astra-factor-mining-playbook.md` §1.4、§5.2。

Archive 需要保留换手 >50% 的候选作为父代，但手册又将换手 <50% 定义为进入 archive elite 候选池的必要条件。

相关性也存在同类问题。若相关性门将 $|\rho|>0.7$ 直接淘汰，0.7–0.85 这一档同样无法进入 archive。

若将 0.7 归入中档，两个条件同时执行时最多可达 12 格。

$$
3\times2\times2=12
$$

**建议修改**

明确区分 DSL 合法、archive 入格、train 入围、全局晋升四种状态。

换手 55%、相关性 0.80 且不存在其他硬失败的候选，应允许作为研究父代入格，但禁止直接晋升。增加所有格子的边界和可达性验收。

<a name="r22"></a>

### R22. Bandit 的实际自由度计算错误，重启规则部分不可达

**出处**　`design-v2.md` §6.3–6.5、§8.1，`astra-handoff.md` P0-4、P0-5。

每轮 20 个配额，三个 island，每岛上限 8。

由于另外两个 island 合计最多获得 16 个配额，任一 island 的实际下限是 4。

排序后只有四种可行分配。

| 分配 | 最高与最低配额比 |
|---|---:|
| 8 / 8 / 4 | 2.00 |
| 8 / 7 / 5 | 1.60 |
| 8 / 6 / 6 | 1.33 |
| 7 / 7 / 6 | 1.17 |

因此，文档所写的探索下限 15%、自由配额 17 个不成立。实际隐含下限为 60%，仅剩 8 个增量配额。

另外，主臂只有 28 轮，按每轮一代计算，30 代无接受的重启条件无法触发。对照臂 31 代，即使触发也只剩一代观察。

**建议修改**

依据实际整数可行域重新定义 Thompson sampling 的分配算法、后验分布和固定配额分歧度。重启条件按有效候选次数或可达轮数定义，预留足够的重启后观察期。

<a name="r23"></a>

### R23. 双臂判据受到异步速度和 validation 配额差异的系统性影响

**出处**　`design-v2.md` §7.2、§8.1、§11.2–11.3。

两臂异步执行，重复 AST 只归属最先提出的一臂。这样 API 延迟、推理速度、并发度都可能改变 H 和 S 的归属。

如果一次 validation 对应一个候选，两臂最大送验比例存在差异。

- 主臂 28/560 = 5.00%。
- 对照臂 27/372 = 7.26%。

但判据直接比较每百次候选的晋升率，主臂受到更严格的隐含送验约束。

若一次 validation 可以包含多个候选，实际获得的标签数量又没有上限。

**建议修改**

两臂独立计算首次发现与晋升，季后合书再跨臂去重。共同发现、独占发现分别披露。

按候选计 validation 标签数量，冻结送验排序规则。增加相同候选数、相同送验比例的主要比较口径。

打乱两臂的物理执行时间顺序后，判读结果必须不变。

<a name="r24"></a>

### R24. 残差影子五门判别的样本量与统计模型不匹配

**出处**　`design-v2.md` §6.6、§11.4。

最低只要求 30 次 validation，阳性和阴性各至少 8 次。

如果换手档、相关性档使用分类变量，增广 logistic regression 已有约 7 个斜率参数加截距。少数类仅 8 个事件，极易出现完全分离、参数不稳定和样本内 AUC 虚高。

同时，仅对经过主搜索筛选的候选观察 validation 标签，结果只适用于送验候选群体。

三种结论分支也没有穷尽。例如 ΔAUC=0.03、95% CI=[0.01,0.05]、三分位比=1.2，会落入未定义状态。

**建议修改**

- 只对实际送验者定义结果标签，未送验记为 missing。
- 使用按谱系分组、时间向前的样本外预测计算 AUC。
- 每次 bootstrap 内重新拟合模型，保留谱系依赖。
- 在 P0 模拟最小事件数，发生分离或缺类时判定证据不足。
- 增加所有剩余情形进入待定的兜底规则。

连续两季功效不足可以停止资源投入，但不应登记为统计证伪。

<a name="minor"></a>

## MINOR · 表述与完整性

<a name="r25"></a>

### R25. 假设 JSON 字段数量与检查清单不一致

**出处**　`astra-factor-mining-playbook.md` §1.3、§7。

§1.3 实际列出 8 个字段，§7 要求七字段齐全。遗漏的是独立的 `capacity_note` 还是其他字段没有明确说明。

**建议修改**

以版本化 JSON Schema 为唯一依据，八字段全部必填。检查清单直接引用 schema 版本，避免重复维护字段数量。

<a name="r26"></a>

### R26. 数据目录的状态、章节编号与来源优先级存在冲突

**出处**　`data-catalog.md` §3、§5、§9、§11、§12.4、修订记录，`astra-handoff.md` §3.2。

Insider 主表缺失已被后续修订确认为下载分页问题，handoff 仍解释为远端 revision 缺失。DoltHub 的连接状态在后续调查中也已经更新。期权与 Orderbook 两节重复使用 §9 编号。

这些差异会导致 LLM 根据阅读顺序得到不同的数据可用性判断。

**建议修改**

每个 dataset 增加唯一 ID、当前状态、最后验证时间、有效版本、已知缺陷及 `supersedes` 字段。历史调查记录保留，自动生成当前有效状态表供 agent 读取。

<a name="judgment"></a>

## 总判断

交给最强 LLM 执行，最可能产生「回测好、实盘差」的三个位置，按本轮审阅的主观概率从高到低排列。

**第一，自适应搜索过拟合。** 932 个候选共享约 460 周历史，validation 结果又通过晋升、bandit 和父代选择反馈到下一轮。模型越强，越善于利用有限反馈定位样本内偶然成立的结构。当前试验账本、DSR 和 PBO 还不足以证明整个自适应搜索过程已经得到统计控制。

**第二，PIT 与样本选择污染。** 当前 234 只研究名单、平台非 PIT 持仓、历史修订、未来选名的分钟面板，以及 2026 年下半年 total-return 缺失，都可能产生结构性虚假信号。这类错误往往可以同时通过 IC、单调性、稳定性和经济叙事检查，因而尤其难以发现。

**第三，空头可执行性和交易成本低估。** 历史 borrow 缺失、长历史 spread 靠估计、VWAP 数据口径不统一、参与率限制作用于持仓而非成交量。LLM 会自然地向这些成本模型最不准确的区域搜索，尤其是高波动、低流动性、难借和事件驱动股票。最终可能得到预测意义上真实、交易意义上无法兑现的 alpha。

**第一季最大的风险来自评估器赋予错误候选过高的适应度。建议在 R1–R10 全部关闭、统计功效与整季零假设实验完成之前，不启动正式 hill climbing。**

<a name="sources"></a>

## 审阅文件和参考资料

### 审阅基线

以下链接固定到审阅时的提交，便于核对原条款。主设计在仓库中分两段保存，正文统一使用原文档名 `design-v2.md` 和原章节号。

| 文档 | 基线文件 |
|---|---|
| 主设计 | [design-v2-part1.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/design-v2-part1.md) · [design-v2-part2.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/design-v2-part2.md) |
| 操作手册 | [astra-factor-mining-playbook.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/astra-factor-mining-playbook.md) |
| 任务队列与验收 | [astra-handoff.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/astra-handoff.md) |
| 第一份修订补丁 | [design-v2-amendment-01.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/design-v2-amendment-01.md) |
| 数据目录 | [data-catalog.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/data-catalog.md) |
| 平台 PIT 语义 | [sigmafi-platform-map.md](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/sigmafi-platform-map.md) |

交叉核对材料包括 [评估器配置](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/configs/evaluator.yaml)、[账本定义](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/src/ledger/schema.md)、[数据 ETL 架构](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/data-etl-architecture.md)、[FINRA 清洗](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/src/data/etl/pipelines.py)、[PIT 读取](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/src/data/etl/validate.py)、[价量衍生字段](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/src/data/etl/pv.py) 和 [股票池及成本口径](https://github.com/fredwong749-hub/sigmafi-cross-sectional-rsi/blob/d0340fdcabc03f874f0b6392e34066b4db1fc8d5/docs/data-universe-plan-part1.md)。

### 外部参考资料

<a name="ref1"></a>

1. [NYSE · Holidays & Trading Hours](https://www.nyse.com/trade/hours-calendars) — 2026 年劳动节交易日历，见 [R3](#r3)。

<a name="ref2"></a>

2. [Dwork 等 · Generalization in Adaptive Data Analysis and Holdout Reuse](https://proceedings.neurips.cc/paper_files/paper/2015/file/bad5f33780c42f2588878a9d07405083-Paper.pdf#page=7) — Thresholdout 与自适应验证，见 [R7](#r7)。

<a name="ref3"></a>

3. [Newey & West · A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix](https://www.nber.org/papers/t0055) — HAC 协方差估计，见 [R12](#r12)。

<a name="ref4"></a>

4. [statsmodels · cov_hac](https://www.statsmodels.org/0.9.0/generated/statsmodels.stats.sandwich_covariance.cov_hac.html) — 核权重、等间隔序列及修正选项，见 [R12](#r12)。

<a name="ref5"></a>

5. [Bailey & López de Prado · The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf#page=8) — 独立试验数及 Sharpe 分布，见 [R13](#r13)。

<a name="ref6"></a>

6. [Bailey 等 · The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) — CSCV 收益矩阵与 guided search，见 [R13](#r13)。

<a name="ref7"></a>

7. [SEC · Frequently Asked Questions About Form 13F](https://www.sec.gov/rules-regulations/staff-guidance/frequently-asked-questions-about-form-13f) — 申报期限与非工作日顺延，见 [R16](#r16)。

<a name="ref8"></a>

8. [SEC · Form 13F](https://www.sec.gov/info/edgar/forms/form13f.pdf#page=4) — 保密处理、补充披露与修订，见 [R16](#r16)。

<a name="ref9"></a>

9. [IBKR · Risks of short selling](https://www.interactivebrokers.com/support/faq/content/risks-short-selling-1179663601) — 可借数量与费率变化，见 [R19](#r19)。

<a name="ref10"></a>

10. [IBKR · Are stock borrow fees charged on weekends?](https://www.interactivebrokers.com/support/faq/content/stock-borrow-fees-charged-weekends-42716006) — 结算、周末与节假日计费，见 [R20](#r20)。
