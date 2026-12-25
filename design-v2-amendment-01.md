# Design v2 修订补丁 Amendment 01 — bt 平台数据接入后的数据层/评估器/Level 2 修订

> 对象：`design-v2.md`（终局方案完整 Spec，2026-12-24 定版）。本补丁**不改写 v2 原文**，按节给出增删修订；与 v2 冲突处以本补丁为准，合并（merge）动作在第一季季前冻结清单执行前完成，合并后 v2 版本号升 v2.1 并重跑安慰剂口径核对。
> 日期：2026-12-24（token 升级后设计迭代轮）。状态：补丁稿，待 FongFong 确认后并入冻结清单。
> 依据：`sigmafi-platform-map.md`（bt 平台 handbook 快照精读，release `2fe025c1…`，2026-12-18）、`bt-dropbox-migration-plan.md`、PV/orderbook 实测（LOOP-STATE 2026-12-24 日志、`orderbook-plan.md`、`pv-procurement-decision.md`）、`twosigma-data-platform.md`、`data-catalog.md` 附录（178 datasets register，2026-12-25T00:20Z 导出）。
> 纪律沿 v2：经验性数字标来源；估计标 [估计]；未接入验证的平台宣称一律标「待验证」（bt SSH key 待管理员加到三跳，容器尚未实际连通——本补丁全部平台事实来自 handbook 快照与 register 导出，不是实测）。

---

## A. 新事实清单（本补丁的输入）

| # | 新事实 | 来源 | 影响的 v2 章节 |
|---|---|---|---|
| A1 | bt 上有 SigmaFi 平台只读容器（sigmafi-ai，96 核/400G），经 SSH+SDK 读全平台数据；组织为 domain→class→product→dataset，178 datasets（ok 137 / frozen 21 / late 5 / stopped 4 / idle 8 / blocked 2 / stale 1） | platform-map §1；register | §3.2、§3.6、§16.2-5 |
| A2 | 平台 PIT 语义成体系：每 reader 收 `as_of`、known_at、as_seen 封存 tape、release 钉版（`rel-YYYYMMDD-HHMM-<sha>` 永不删除） | platform-map §2 | §3.3、§5.5 |
| A3 | **日频地板 2018-01-02**：security master / PIT universe / daily panel（2017-11-01 起）/ 公司行为 / feature 表均自此；更早截面平台没有 | platform-map §0、§3 | §3.2、§5、§10、§16 |
| A4 | Features 现成 15 表（6 family）：含 18 因子风险模型（exposures/factor returns/cov/specific，2018 起 top3000）、liquidity/vol（2018 起 consolidated basis）、spread/effective_spread（2026-01-02 起，约 11,000–11,700 名） | platform-map §3.7 | §4.3、§4.4、§5.2 |
| A5 | `book.positions()` + strategy signals/scores/book 快照可读：11 条策略线持仓/盈亏是增量贡献定价（残差影子参照书）的现成输入 | platform-map §3.8、migration-plan A 档 | §3.6、§6.6 |
| A6 | 实时 feed 三件套现成（FeedLive 分钟 bar+场馆 best、NewsLive、EventsLive，04:00–20:00 ET） | platform-map §3.8 | §13 Level 2 |
| A7 | CapIQ 冻结导出（2026-08-04，83 表，**无财务报表**）：estimates 冻结至 2026-07-23、revisions 至 2025-02-10、market_cap 至 2026-07-23、GICS 仅 2025-11-03..2026-04-07、transcripts 冻结至 2025-05-02 且 2025-05-03..2026-06-30 永久空洞、13F@capitaliq 至 2026-03-31、short_interest@capitaliq 至 2025-02-28 | platform-map §3.5、坑 #9 | §3.2、§4.3、§17 新增 |
| A8 | 平台**无 L2/orderbook 深度产品**，完整 NBBO 平台自述待购；tiger NBBO 自 2026-01-02 起且 spread 高估 2–5×；湖 feed quotes 自 2026-11-27 起无回填 | platform-map §3.1 | §5.2、Level 2 |
| A9 | 平台 borrow 纯 forward 无历史（半小时单 broker list；JPM 日 list 2026-08-20 起） | platform-map §3.2 | §3.2、§5.2 |
| A10 | Labels 基础设施现成（`labels.forward` 四种 entry→exit、known_at 完整），但**不含股息、无 delisting return**；含股息 label 用 panel total-return bar 自建 | platform-map §3.7 | §5.1 |
| A11 | PV 实测：defeatbeta 全市场日频已入库 37.9M 行 / 12,749 只 / 1994–2026（red licence，原型层）；PV ETL 已落地（ADV/波动/Amihud/Corwin-Schultz 衍生，测试绿）；curated 年分区落 warehouse | LOOP-STATE 2026-12-24 | §3.2、§10 阶段 A |
| A12 | Orderbook 实测：不存在免费合法全市场 L2/L3；IEX HIST DEEP 免费 T+1 但本机 IP 被 Cloudflare 403，官方样本已解析（391,999 消息 / 7,802 symbols / 零坏包）；正式路径 Databento vs Massive 二选一待 get_cost 实测 | orderbook-plan §1–3 | §3.2、Level 2 |
| A13 | bt 数据搬运分档定版：A 必搬 ≈13–20GB、B 聚合后搬 ≈15–35GB、C 不搬 ≈800GB+（留 bt 按 as_of 重读，Dropbox 只记 manifest 指针）；bt 直传 Dropbox 不走 HK 线路 | migration-plan §0–3 | §3.3 存储分层 |
| A14 | Two Sigma 抄作业清单：data-as-code 进 CI、raw+curated 双轨、ice cube 标准表、asof 原语集+future 显式命名、snapshot pin 进账本、实体映射独立层、catalog 自动生成；结论「我们不需要分布式系统，需要正确性系统」（curated <200GB vs TS 380PB） | twosigma §4 | §3.3、§3.4、§8.3 |
| A15 | 平台研究源有停更：acecamp 停 114 天、fundaai 停 16.6 天、yipit 停 49.7 天（2026-12-18）；frozen 数据集 21 个 | platform-map §3.6、§6 坑 #17 | §17 新增 |

---

## B. 数据层接口变更（修订 v2 §3）

### B1. §3.2 数据源定版表 — 主源切换

v2 §3.2 的「已有 Databento/ThetaData/Tiger」升级为**平台 SDK 为第一季主通道**，外部源降为对账/补缺。修订后的定版（只列变化行，未列行沿 v2）：

| 数据类 | 修订后主源（第一季） | 变化与理由 |
|---|---|---|
| 价格 PV 日频 | **平台 `equity.bars_1d:panel`**（2017-11-01 起全 security、sid 键、含 total-return bar）+ `market_bars_1d:official` 官方 close | Sharadar/Tiingo 采购**从扩围前置降为对账备份**（pv-procurement-decision 的询价草稿保留不发）；退市覆盖率须按 §5 验证清单第 5 步实测后才算定案，未验证前采购选项不关闭 |
| 价格 PV 分钟 | 平台 tiger consolidated（2026 起全 ticker）+ exchanges（2018-05 起全 symbol） | 分钟采购取消；`since_2018` 名单（截至 2026 曾进 option top500）带**选名前视偏差**，截面回测禁用或单独声明（新增风险 R25） |
| Short interest | 平台 `equity.short_interest`（FINRA 版，2017-12-29 起，PIT 口径=settlement 后第 7 个 NYSE session 18:00 ET 可知） | 本地 FINRA 自存 vintage 降为对账（继续跑，不停）；`@capitaliq` 版计数口径不同（中位差 1.4–2 倍），**禁止拼接** |
| Borrow | 平台 `equity.borrow`（forward）+ 本地 IBKR 每日快照（forward）双轨 | 两边都是 forward 无历史——v2 §3.2 的代理分层+敏感性口径不变；双轨互为对账，字段对齐是接入验证清单第 8 步 |
| 分析师预期 | 平台 `reference.estimates/:revisions` **仅作冻结历史段**（终止日见 A7）+ 本地自建周频 consensus 快照（活源） | 新增硬规则：任何 CapIQ 冻结表入注册表必须带 `frozen_as_of` 元数据，冻结日之后该字段自动失效（见 E-R21） |
| 财务报表 | **ZipLime fundamentals 继续主线**（平台无报表数据） | 无变化，但明确排除「平台替代基本面」的误读 |
| 行业分类 | 平台 `reference.gics` 仅 2025-11-03..2026-04-07 窗口可用 | 长历史仍靠 ZipLime SIC→NAICS 派生（v2 原定版），报告注明差异不变 |
| 期权 | 平台 option-archive（top500 root，2018 起 EOD/greeks/OI/trades/30m BBO）+ `option_surface.surface_1d` | ThetaData 降为对账；ORATS 采购触发后移至 Level 2 评估时 |
| 文本 | 平台 documents socket（news 全文 backfill 2018 起、研报/专家会/SEC） | datamap 766K docs 经 documents socket 读，**不再爬正文**；Tiingo News/转录采购取消。注意 transcripts 空洞期（A7） |
| 风险模型/特征 | 平台 features 15 表（见 C2 注册表修订） | 自建风险模型降为对照臂（v2 原「自建」改为「平台为主、自建对照」） |
| 指数成分权重 | 平台仅月末成分且止 2026-01-29 | 外部源继续（v2 不变），Norgate 选项保留 |

### B2. §3.3 双时钟 — 平台语义并入与接口契约

1. **as_of 成为唯一读接口**：一切平台读取（SDK reader 与三条 socket）必须显式传决策时刻 `as_of`。平台容器 socket **没有回测时间上限、不传即读最新**——这是接口层与 v2 §5.5 隔离层之间的新接缝，契约写死：我们自建 wrapper 强制 `as_of` 必填（缺省抛错，不许默认 LATEST），wrapper 之外的裸 SDK 调用在回测代码路径中禁用，CI 加静态检查。依据：platform-map §2、坑 #4。
2. **release 钉版进试验账本**：每次评估/爬山代际运行，账本记录 `SIGMAFI_DATA_RELEASE` 值 + 各表 snapshot_id（采 Two Sigma/ArcticDB snapshot 语义的 manifest 实现，A14 条 5）。无 release 记录的评估结果不可复现、不得入正式账本。
3. **as_seen 数据单独命名空间**：as_seen 封存 tape 自 **2026-11-27** 起才有；此前回测读 finished 数据 = 读到 live 时无人见过的 bar，凡用 finished 数据的历史结论须在报告中声明此口径（与 v2 §3.3「历史文本 IC 标探索性」并列为声明义务）。
4. **双轨开放**（A14 条 2）：raw 层对研究员/agent 只读开放探索（带 licence 标记），evaluator 只认 curated + `pit_asof()`——v2 的 Bronze/Silver/Gold 分层不变，但明文补上「探索自由与判定严格分开」。
5. **存储与同步接口**：bt 数据按 migration-plan A/B/C 分档进 warehouse/Dropbox（A 全量、B 聚合、C 只记指针）；搬运一律带 known_at/release，as_seen 单独目录。Dropbox 侧内部数据只进 `internal/`（非 anyone-with-link），空间按累计台账监控（80% 预警、90% 暂停 B 档大件）。
6. **asof 原语集**（A14 条 4，Flint 语义）：`pit_asof` 扩展为原语库（asof join / 窗口汇总 / 截面 cycle 汇总）；未来方向函数命名强制带 `future_` 前缀且 evaluator 侧禁用——泄漏在 API 层可见，不靠研究员纪律。

### B3. §3.4 实体解析 — 平台主键对齐

平台以 `sid` 为 security 主键、security master 2018 起、universe:stocks 含退市且 session 当日 04:00 ET 已知。修订：第一季实体层**以平台 sid 为锚**做映射（CIK/FIGI/CUSIP/ticker+区间 → sid），自建三层 surrogate 退为映射校验层；ZipLime security-master 与平台 master 双向对账（ticker 复用、退市行完整性）列入接入验证。2018 前实体历史仍靠 ZipLime（ticker 有效区间 1960–2026）。

### B4. §3.6 Fundamental 系统整合 — 定位升级

v2 §3.6 定版「按 line 节奏拉 signals/scores 前向落表、本季不进注册表、不做收益评估」**不变**，新增三点：

1. 数据通道定版为 bt 容器 SDK + register 清单（178 datasets），浏览器导出只是过渡（已实测：register JSON、universe 5,572 行、bars_1d 单日 panel 14,437 行已入库）；**service credential 缺口由容器只读通道替代**——v2 §16.2-5 的「service credential 落地」改判为「容器通道验证通过即关闭，浏览器 session 导出退役」。
2. `book.positions()` 快照纳入残差影子参照书的构成候选（11 线持仓重叠是现成的参照组合），但影子纪律不变：季内不可读、三处白名单、判定锁定后计算（v2 §11.4/风险 #6 不动）。
3. 平台 features/labels 合同（lint/lookahead harness/parity）作为自有因子表的注册合同模板——Astra 自建因子表按同一合同注册，不另起一套。

---

## C. 评估器数据输入清单更新（修订 v2 §5）

### C1. 评估器输入定版表（新增，替代 §5 中散列的数据假设）

评估器只读下列输入，全部经 `pit_asof()` + wrapper 强制 as_of；每项标注地板与 PIT 规则，季前冻结：

| 输入 | 数据集 | 历史地板 | PIT/口径规则 | 用途 |
|---|---|---|---|---|
| 日频价格 panel | `equity.bars_1d:panel` | 2017-11-01 | 未复权存储、读时用 as_of 已知公司行为复权；缺因子抛错不当 1.0 | 收益、ADV、波动、特征 |
| Label（主） | 自建：panel total-return bar | 2018-01-02 | 含股息；退市收益按 v2 §3.2 三档敏感性自建 | 5 日 forward label |
| Label（对照） | 平台 `labels.forward` | 平台口径 | **不含股息、无 delisting return**，只作对账/安慰剂，不作主 label | 交叉验证 |
| 官方 close | `market_bars_1d:official` | — | 次晨 07:45 ET 前已知 | 执行价口径对账 |
| Universe | `reference.universe:stocks` | 2018-01-02 | 含退市；当日 04:00 ET 已知；`top_n_mcap` 不可用（无 PIT 股本）禁用 | L2 截面分母 |
| 公司行为 | `corpaction.events/:payments` | payments 2003 起 | 公告研究取 max(known_at, 首个公开源) | 复权、事件 |
| Short interest | `equity.short_interest`（FINRA） | 2017-12-29 | settlement+7 session 18:00 ET 可知；R 修订行仅 2026-12-07 起可知 | 做空特征/拥挤 |
| Borrow | 平台 borrow + IBKR 快照 | forward only | 无历史；季内积累，评估只用已积累段并声明 | 成本模型借券费 |
| 预期 | 本地周频快照（活）+ 平台冻结段 | 快照起点起 | 冻结段带 `frozen_as_of`，过期自动失效 | 修正因子 |
| 基本面 | ZipLime fundamentals（本地） | 2009– | as-reported PIT，knowledge_date | 价值/质量岛 |
| 13F/insider/8-K | ZipLime 三集 + 平台 filing 活源对账 | 13F 2013– / Form4 2006– | 13F 自加 ≥45 天滞后 | 事件岛 |
| 风险模型 | `equity_risk.*`（18 因子） | 2018-01-02（top3000） | exposures/returns/cov/specific 成套读 | 暴露归因、中性化校验（替代 FF5+动量为**并列**基准，不替换） |
| 价差/流动性 | `equity_core.spread_1d/effective_spread_1d` | **2026-01-02** | 约 11,000–11,700 名；2026 前无此输入 | 成本校准（见 C3） |
| 文本（前向） | documents socket / news backfill | 2018-01-01（全文） | arrival PIT 自 2026-10-19；backfill published+6min model；ticker 标签仅 5 源可信 | 前向积累，不进注册表（v2 不变） |

**地板的统计后果（写死）**：主评估窗自 2018-01-02 起，至 2026 年末约 9 年 ≈ 460 个周频非重叠截面。v2 §5.3 阈值表（t_NW ≥3.5/4.0、DSR 0.95/0.99）在此样本量下的功效按此窗重算并在安慰剂校准时冻结；任何「2018 前长历史」的结论只能来自 defeatbeta 原型层（red licence）或外部采购，**不得与平台窗结论混报**。

### C2. §4.3 字段注册表构成 — 平台 features 入册候选

注册表新增一类来源：平台 features 15 表中过准入者（liquidity_1d、equity_market.vol_1d 的 F6/F7 收益与残差件、risk exposures 等），准入检查沿 v2 §4.3（PIT 时钟/licence/覆盖率/实体链接），另加两条：

- **双 basis 分开入册**：equs_mini basis（湖 ~380 名、2025-11 起）与 consolidated basis（2018 起）是两个字段，禁止裸 id 混读；equs_mini basis 字段因覆盖窄+历史短，第一季只入对照/诊断，不入主臂白名单。
- **冻结表字段带终止日**：CapIQ 系字段（estimates/market_cap/GICS 类）注册时写 `valid_to`，评估器在 valid_to 之后自动剔除并报警，不许静默用旧值前向填充（平台 features 通则 null+flags、永不填 0 的纪律在我们侧同样强制）。

种子因子库（§4.4）补：平台风险模型 18 因子作暴露归因的第二基准，与 FF5+动量并列双报。

### C3. §5.2 成本模型 — 校准路径修订

v2 成本公式（半价差 + 平方根冲击 Y≈0.5 + 逐股借券费）不变，校准数据源修订为分段：

- **2026-01-02 起**：`spread_1d/effective_spread_1d` 实测价差校准半价差项；tiger NBBO 只作旁证（高估 2–5×，不得直接当价差真值）。
- **2026 前**：Corwin-Schultz/Amihud 估计（PV ETL 衍生层已实现），并用 2026 后实测段做估计误差回测，误差带宽进成本敏感性报告。
- **orderbook 真值层**（Databento/Massive 二选一，orderbook-plan §3）仍是执行模拟与冲击曲线的最终校准源，get_cost 三组实测完成前不签约；IEX DEEP 原型层先行（外部 IP 下载真实全天文件待办不变）。

---

## D. Level 2 接口细化（修订 v2 §13 路线图与 playbook §6.1）

v2/playbook 已定「Level 2 = 评估器大版本变更、单独立项、顺序不可倒置」不变。本补丁把接口从预留细化为可验收清单：

1. **数据接口**：Level 2 特征字段包来源定版为——平台 tiger 分钟（2026 起全 ticker）/exchanges 分钟（2018 起）/feed 三件套（live）+ 外部 L2（Databento XNAS.ITCH mbp-10 核心池抽样，平台无此产品是硬缺口）。分钟层统一经 B 档聚合管线落 curated（1s 核心池 / 1min 全市场聚合），原始 tick 不进评估器。
2. **时钟接口**：决策时钟从周五 16:00 换为日内时点时，`available_at` 精度升秒级；as_seen tape（2026-11-27 起）是 live 信息集的唯一合法回放源，此前分钟回测一律标 finished-data 口径。
3. **成本接口**：日内成本模型输入 = spread/depth/imbalance/OFI 聚合表（B 档产物）+ L2 抽样冲击曲线；周频的 ADV 冲击模型在 Level 2 只作上限对照。
4. **评估器变更门**：horizon、非重叠纪律、NW 滞后、试验计数口径全部重新预登记 + 安慰剂重跑 + 新预算季（playbook §6.1 原文不变）；新增一条——Level 2 启动前置条件加上「bt 分钟/NBBO 覆盖实测报告」（接入验证清单第 6/7 步产出）与「L2 采购 get_cost 实测结论」两项，缺一不开项。
5. **与 intraday volatility RSI 的衔接**：分工边界表（playbook §6.2）不变；新增数据侧约定——两条策略共用同一 curated 分钟/聚合层与同一 release 钉版，归因拆分（选股 vs 日内）以 book.positions 的线级持仓为对账锚。

---

## E. 新增风险（并入 v2 §17，编号续排）

| # | 风险/失效模式 | 触发信号 | 缓解（写入 spec） | 残余/杀死条件 |
|---|---|---|---|---|
| 21 | **CapIQ 冻结表被当活源**：estimates/revisions/market_cap/GICS/transcripts/13F@capitaliq 各有终止日，静默使用 = 用 2025–2026 冻结值做当前截面 | 字段 valid_to 过期仍被评估器读到；覆盖率突降 | 注册表 `frozen_as_of`/`valid_to` 元数据 + 过期自动剔除报警（C2）；活源由本地快照/ZipLime 补 | 任一冻结字段越期入册即该因子结论作废重跑 |
| 22 | **NBBO/spread 历史只有 2026 起**：2026 前成本校准靠估计，Level 1 成本模型在长窗上系统性偏差 | CS/Amihud 估计与 2026 后实测误差带宽超预登记阈 | 分段校准+误差带宽进敏感性（C3）；成本结论分段报告 | 误差不可收敛则缩短成本敏感结论适用窗，只报 2026 后 |
| 23 | **socket as_of 责任在我们**：容器 socket 无回测上限，不传 as_of 读最新，是接入后第一泄漏面 | wrapper 外裸调用出现；CI 静态检查报警；PIT 门测试（验证清单第 12 步）失败 | wrapper 强制 as_of + CI 检查 + 接入验证第 12 步专测（B2-1） | 验证不过则平台通道只准探索、不准进评估路径 |
| 24 | as_seen 仅 2026-11-27 起 + 期权 archive/0dte 文件修复改写不被 release 钉版：两处「读到当时没人见过/已被修复的数据」 | 用 as_seen 口径的回测窗早于 2026-11-27；期权 as_of 读到修复后行 | as_seen 单独命名空间+声明义务（B2-3）；期权历史结论标注此 PIT 泄漏点 | Level 2 live 回放只认 as_seen 窗内样本 |
| 25 | since_2018 分钟名单选名前视（未来 option top500 名单） | 用该名单做 2018–2025 截面分钟回测 | 截面禁用/单独声明（B1）；分钟截面主源用 exchanges 全 symbol | 声明缺失的结论降级探索性 |
| 26 | total 复权因子 2026-07-22 后非 witness 名大面积缺失；labels 无股息/无 delisting return | label 构建时因子缺失率报警；退市名 label 为 null 比例异常 | 主 label 自建（C1）+ 缺因子抛错不当 1.0；退市收益三档敏感性 | 缺失名占比超阈则该期截面 label 停用 |
| 27 | 平台单点依赖：178 datasets 中 frozen 21 / stopped 4 / 研究源多家停更（acecamp 114 天等）；bt 接入 key 未通时平台通道为零 | status 周检出现新 frozen/stale；接入验证失败 | 用前查 status 写进运行协议；外部对账源（FINRA 本地 vintage、ZipLime、defeatbeta 原型层）保持热备不下线 | 平台整体不可用时回退 v2 §3.2 原定版（采购路径重启） |
| 28 | Dropbox 备份空间与 internal 共享设置：累计量无配额 API 可查，internal 目录误设公开链接 = 内部数据外泄 | 累计台账达配额 80%；共享设置核查不通过 | 台账监控+80% 预警/90% 暂停 B 档（B2-5）；internal 目录传前核查共享设置 | 核查不通过只传 manifest |

---

## F. Two Sigma 抄作业 — 落地状态对表（A14）

| 抄作业项 | 落点 | 状态 |
|---|---|---|
| Data as code（管线/契约/质量门进 Git+CI、覆盖率自动产出） | ETL 仓库 CI + catalog 自动生成页 | 管线已落地（32 测试）；覆盖率自动产出待补，列 Phase 0 |
| Raw+curated 双轨 | B2-4 | 本补丁写死 |
| Ice cube 标准表（90% 用例标准表，禁单因子定制表） | 注册表纪律（C2） | 本补丁写死 |
| Asof 原语集 + future 显式命名 | B2-6 | 本补丁写死，Phase 0 实现 |
| Snapshot pin 进试验账本 | B2-2 | 本补丁写死 |
| 实体映射独立层 | B3 | 本补丁修订为 sid 锚定 |
| 数据发现 catalog 自动生成 | data-catalog.md + 覆盖率页 | 手工版已在，自动生成后置 |
| 分布式/BigQuery/Kafka/kdb+ | — | **明确不抄**：curated <200GB，正确性优先；触发条件（curated >2TB 或并发 >10）见 twosigma §4 |

---

## G. 对 v2 §16 未决清单的修订

- §16.1 季前阻塞：新增第 8 项——**bt 接入验证 13 步清单**（platform-map §5）至少完成第 1–5、12 步（连通/status/catalog/universe/PV 对账/PIT 门），未完成则第一季按 v2 原 §3.2 定版启动、平台通道后补（不阻塞，但须在季前冻结时二选一明示）。
- §16.2-3「面板 PIT 质量审计（Databento/ThetaData…）」：主对象改为平台 panel（退市覆盖、复权、sid 连续性），Databento/ThetaData 降为抽样对账方。
- §16.2-5「service credential」：改判见 B4-1（容器通道替代）。
- §16.2 新增：平台 features 双 basis 覆盖实测、spread 表 2026 前成本估计误差带宽、CapIQ 冻结表逐表 valid_to 登记。
- §16.4 赌注登记新增一行：**平台可长期依赖** | 判别=status 周检+frozen/stale 增量监控+对账差异 | 关闭条件=连续两周不可用或对账差异超阈触发回退 v2 原采购路径（与风险 R27 联动）。

---

## H. 合并与版本

1. 本补丁经 FongFong 确认后，与 design-v2 合并为 v2.1（§3/§4.3/§5/§13/§16/§17 按本补丁修订），合并 diff 单独 commit，rubric 不动。
2. 合并时点：第一季季前冻结清单执行**之前**；冻结之后再改数据层接口 = 判据作废/结论降级（v2 §11.1 原纪律）。
3. Astra 侧：astra-handoff 与 playbook 的数据接口段落以 v2.1 为准同步一份 amendment 指针，不重写 playbook。
