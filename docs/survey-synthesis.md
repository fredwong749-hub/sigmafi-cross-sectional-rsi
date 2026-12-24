# 调研总报告：LLM + RSI + Hill Climbing Cross-Sectional 系统

日期：2026-12-24。六条调研线汇总：龙头做法深度研究、LLM+RSI 机制、HF 结构化普查、GitHub 普查、PV 数据、文本/另类普查。分报告见同目录 survey-*.md 与 research_notes。

## 一、行业龙头做法

- 没有龙头公开证实无人监督 RSI+hill climbing 挖因子直接交易。最接近 Man Numeric AlphaGPT（Idea/Implementer/Evaluator 三 agent，数十信号经投资委员会批准实盘，无 PnL 披露，Man 自承不能无人监督、防 p-hacking、禁事后翻转）。
- 其余龙头 LLM 角色 = 代码生成 / 文本信号 / 研究助理（Two Sigma、AQR、BlackRock SAE、Citadel、Millennium、Point72）。Jane Street/HRT 是深度学习做市，不可类比。Renaissance 无公开信息。
- 最值得抄的两家：WorldQuant（DSL 众包筛选门槛：Sharpe/换手/自相关硬门）和 Numerai（奖励增量贡献 MMC 而非原始 Sharpe——适应度应定价边际贡献）。
- 多 agent 分工无消融证明优于单 agent+好评估器，价值在权限隔离。
- 抄不了：专有数据、GPU 规模、执行/借券、众包多样性。能抄：评估器工程、试验账本、筛选门槛、增量贡献定价。

## 二、LLM + RSI 机制选型

架构收敛：LLM 变异算子 + 确定性评估器选择压力 + archive 保多样性 + 级联评估控成本 + 反思式 trace 诊断。

证据最强：
- Archive：DGM 消融无 archive 23.0% vs 完整 50.0%（SWE-bench），单项 +27 点。因子域 archive 维度：家族 × 换手 × 与现有书相关性。
- 级联评估 + 双模型提案（便宜跑量、强模型精修）。
- AlphaPROBE Bayesian 种子检索真消融（ICIR 18.71→39.02）；AlphaAgent 三重正则消融。

反面证据：
- 独立审计 cutoff 后 + 多重检验复核：RD-Agent(Q) 12 结果 0 过门槛；QuantaAlpha IR 3.33→0.65。机制消融可信，净 alpha 不可信。
- GEPA greedy 接受 72–100% 假阳性；LLM judge 自博弈通过率 0.72→0.94 而真准确率钉在 0.20。终审必须统计门槛，judge 只评合理性。
- 失败记忆必须程序化抽取，LLM 自由反思入库污染（ExpeL 39→29）。
- Reward hacking 防御：第二审计 grader 永不进奖励，监控差距斜率；评估器只读 + DSL 白名单。

选型：必选 archive + 级联评估 + 结构化失败记忆；选 GEPA 式诊断/Pareto 池、AlphaAgent 正则、AlphaPROBE 检索、bandit 调度；DGM 式改 harness 后置；OPRO、judge 终审不选。真正的预算是试验次数。

## 三、数据全景

### 免费且 PIT 的层（ZipLime 家族，HF，Apache-2.0）
SEC EDGAR 原始来源、knowledge_date PIT、每日重建、recipe 同仓：
- company-fundamentals 16,206 公司 97.9M facts 2009–2026 as-reported
- institutional-portfolio-13f 2013–2026 带修正 lineage
- insider-trading Form 4 全量 2006–2026
- security-master 23,553 filers、ticker 有效区间 1960–2026（实体解析骨架）
- sec-8k-events 1.76M 篇 item 级分解、秒级 knowledge_date
- corporate-actions（无 ex-date）、earnings-calendar、industry-classification、N-PORT
风险：单一维护者，pin revision 自存快照 + 抽查对账。

### 其他 A 级
- OpenSourceAP/CrossSection：212 predictors + 114 placebos，种子/安慰剂/拥挤参照
- tidy-finance/factor-library：179 特征 × 410 万规格 + 成本/容量层，CC0
- edgartools（GitHub ★≈3,000 MIT）：filings/XBRL/Form4/13F 解析
- Valuein：PIT 基本面免费层（ZipLime 的对账/备份源）
- Equibles：自托管 SEC/13F/FINRA（AGPL 只跑服务）
- Qlib / alphalens-reloaded / nautilus_trader：研究与执行框架参考

### PV 数据
- 正式 survivorship-free 面板低价两条：Sharadar SEP 商业版、EODHD 商业版 $399–499/mo 起。Massive 商业版 $2,499/mo 偏贵。
- 原型：Tiingo Commercial $50/mo；Alpaca SIP 分钟做成本校准；已有 Databento（EQUS.SUMMARY 2024-07 起、全量 2018 起）。
- 禁用正式面板：Stooq、Yahoo（退市实测 87.4% 无序列）、Alpha Vantage/FMP、IEX HIST、HF 转存。
- 日频足够算 ADV/波动/Amihud/Corwin-Schultz/Roll；分钟只抽样校准滑点。

### 文本/另类
- 最大增量 SEC filings 层（已有语料 filings 仅 6.2K）：ZipLime 8-K + BeanCounter 全文 + 官方 13F/insider 回填。
- defeatbeta transcripts 243K calls / 6,511 tickers 是唯一真覆盖尾部源，licence 须法务定性。
- 新闻公开集全 B 级（FNSPID 等），只够验证，生产采购 feed。
- 预期修正无免费 PIT 历史：立刻自建周频前向快照（时间敏感）。
- expert calls / sell-side 无合法公开集，已有 166K reports + 57.5K expert calls 是壁垒。
- 社交 StockTwits NYU 集 A-；另类互补四类：供应链自抽、USAspending、ClinicalTrials、运营量自采。

### 补不了、要采购的四块
干净全市场价格扩围、指数历史成分（Norgate Platinum $630/年）、borrow cost 日频（ORTEX/S3）、分析师预期 PIT（FactSet/I/B/E/S $25K+/年）。等 data team。

## 四、修正后的计划

234 只阶段零采购：ZipLime（基本面/13F/insider/8-K/主数据）+ OSAP（种子/安慰剂）+ 现有 Databento/ThetaData（价格）+ FINRA 落库 + 自有文本语料。
时间敏感动作（不等 data team）：预期修正周频快照、FINRA vintage 落库、ZipLime revision pin + 对账抽查。
扩 2,500 只时采购：价格面板（Sharadar/EODHD 二选一）、Norgate 成分、ORTEX borrow、分析师预期后置验证。

开发顺序（调研后定版）：
1. 数据层：ZipLime 快照 + 证券主数据 + 语料审计 + 实体解析
2. 评估器 + 账本 + 安慰剂校准（OSAP placebos）
3. DSL + archive + 级联评估的爬山环，LLM 仅变异/解释
4. Deep view vs blind twin 5 日重评估，研究层权重定价
5. paper + 人审上线门
