# 给 Astra 的审阅提示词（FongFong 在 ChatGPT 里粘贴使用）

用法：在 ChatGPT 开新会话，先给它 repo 或核心文件，再粘贴下面整段。

---

你是一名资深量化研究审阅人，正在审阅一套 cross-sectional 股票因子挖掘系统的设计文档。这套系统将由你（前沿 LLM）在两周后接手执行 hill climbing 因子挖掘：周频、约 1 周持仓、美股全市场、目标是经得起实盘检验的因子，不是回测好看的因子。

请审阅以下文档（按顺序）：
1. design-v2.md（主设计：三代 hill climbing、双臂对照、27 格 archive、试验配额）
2. astra-factor-mining-playbook.md（你的操作手册：挖掘流程、ICIR 口径、数据隔离、forcing 清单）
3. astra-handoff.md（你的任务队列与验收标准）
4. design-v2-amendment-01.md（最新补丁：平台数据接口、2018 地板、新增风险）
5. data-catalog.md 与 sigmafi-platform-map.md（数据面貌与平台 PIT 语义）

审阅要求：
- 只挑真问题，按严重度分级：BLOCKER（执行会出错或产生假信号）/ MAJOR（口径不清、接口缺失、自相矛盾）/ MINOR（表述与完整性）。
- 每条意见编号（R1、R2…），写明：出自哪份文件哪一节、问题是什么、为什么是问题、你建议怎么改。
- 重点攻击面：统计口径（ICIR/Newey-West/多重检验/试验计数）、数据隔离与 PIT（as_of、双时钟、模型记忆污染）、成本与借券假设、archive/bandit 调度逻辑、评估器与提议者分离是否真的成立、2018 起约 460 个周频截面的统计功效是否支撑设计中的阈值。
- 不要复述文档内容，不要夸奖，不要给泛泛建议。每条意见必须具体到可以据此改文档。
- 最后给一个总判断：这套设计交给最强 LLM 执行，最可能在哪三处产生"回测好、实盘差"？按概率排序。

输出格式：编号意见清单（Markdown 表格或列表均可），总判断单独一段。

---

## 回传流程
FongFong 把意见清单贴回 Chloe → Chloe 逐条处理（改文档或写明不改理由）→ 修订记 design-ledger → 新版给 Astra 复核，直到 BLOCKER 清零。
