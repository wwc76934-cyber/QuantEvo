# 从开源生态到候选名单

**调查截止 2026-12-14，上海时间。** [逐库版本、维护日期、许可、测试文件与提交](../research/source_manifest/README.md) 是本表的一部分。23 个仓库地址中，17 个取得源码，5 个取得远端提交而克隆失败，1 个公开地址不可达。远端快照没有可靠提交日期的，维护状态未知。没有把软件发布标签、分支最新提交、PyPI 实际安装版合并为一个版本。

选择依据按次序为能否把任务变成可重算的因子或实验、反馈能否改变下一次行动、是否能导出并冻结数据与评分、个人能否隔离运行。检索覆盖 GitHub、arXiv、会议论文和项目站，沿依赖、数据发布源及同名项目交叉检查。仅摘要或项目页可见的条目作为线索。以下“未核实论文”指以版本索引所链代码或技术说明为准，不证明没有论文。没有用社区热度排序。

## 候选与对照

|项目与一手资料|实际研究对象|筛选判断|
|---|---|---|
|[R&D-Agent-Quant](https://arxiv.org/abs/2505.15155)|根据历史实验在因子与模型之间分配探索，编码、Qlib 实验、反馈|最有价值的专项对照，保留原流程。实测反馈丢字段，必须外评。|
|[QuantaAlpha](https://arxiv.org/abs/2602.07085)|把一轮研究归档成轨迹，再变异或交叉，约束表达式重复和复杂度|借鉴谱系、失败池和相似度检查。依赖旧 RD-Agent，不能当完全独立技术栈。|
|[Vibe-Trading](https://github.com/HKUDS/Vibe-Trading/releases/tag/v0.1.20)|开放式代码工具、策略资产、回测、复跑和研究界面|最有价值的产品参考。正式标签有 Autopilot，开发分支已移除旧工具并保留研究能力。未核实对应论文。|
|[AlphaAgent 论文](https://arxiv.org/abs/2502.16789) 与 [当前同名仓](https://github.com/RndmVariableQ/AlphaAgent/tree/b42cb397025510da44355db9dcf278304321f589)|论文讨论正则化探索，当前仓主线是 Tushare 面板、DSL、FactorZoo、可选 AgentScope|适合对照表达式空间和缓存。当前代码未证明等价论文版本，README 对数据作研究用途提示，缺完整授权文本。|
|[AlphaGen](https://github.com/RL-MLDM/alphagen) · [KDD 论文](https://arxiv.org/abs/2306.12964)|用强化学习优化公式集合的组合价值|比“单因子最高 IC”更有意义的非 LLM 对照。环境动作空间不覆盖数据审查、代码修复，许可先核。|
|[alpha-search](https://github.com/alpha-search/alpha-search)|策略流水线、研究记忆、walk-forward，仓内有相应测试|可比较记忆召回与滚动切分，测试文件存在不能证明真实数据隔离。未核实论文。|
|[FactorMiner](https://arxiv.org/abs/2602.14670) · [实现](https://github.com/minihellboy/factorminer)|Skills、经验记忆与新因子发现|优先增补的内循环基线，能直接挑战“需要自研因子记忆”的假设。仅远端核对，未运行。|
|[QuantEvolver](https://github.com/QuantLLM/QuantEvolver) 与 [alphaevo](https://github.com/ZhuLinsen/alphaevo)|前者演化因子发现，后者探索策略编写与回测反馈|仅远端，复现前要求导出每轮尝试和未见窗口清单。未独立核实论文。|
|[FinWorld](https://github.com/TradeMaster-NTU/FinWorld) · [KDD 2026](https://personal.ntu.edu.sg/boan/papers/KDD26_FinWorld.pdf)|覆盖金融 AI 端到端任务|仅远端。多任务扩展候选，当前没有足够证据为日频任务迁移整套框架。|
|[Qlib](https://github.com/microsoft/qlib) · [技术论文](https://arxiv.org/abs/2009.11189)|数据提供器、表达式、数据集、模型、组合、交易模拟、Recorder|最短的可验证主干。内置 PIT 运算符依赖正确时点的输入，数据仍须独立管控。|
|[RQAlpha](https://github.com/ricequant/rqalpha) · [许可](https://github.com/ricequant/rqalpha/blob/4384c20ad791a2b72491eff3b8abfeefefb13b1f/LICENSE)|事件驱动和国内交易规则|有交易时序价值，定制授权把组织用途单列。仅作规则对照，未引入第二交易引擎。|

**后续项目核查。** [QuantaAlpha-claw](https://github.com/QuantaAlpha/QuantaAlpha-claw) 同时出现 Git 公开读取失败和 [API 404](../research/source_manifest/QuantaAlpha-claw.json)。未取得公开代码，不判断私有、改名或已取消。QuantaAlpha 本体 README 徽章与 pyproject 分类标 MIT，根目录未找到完整许可。AlphaBench 的 pyproject 同样标 MIT，但 README 指向的 LICENSE 缺失。项目内试验与纳入产品分开发放权限。

## 运行时和研究方法

|候选|可复用内容与边界|
|---|---|
|[Pi](https://github.com/earendil-works/pi/tree/c4798df6ca0ffbfddc40805e3e4deaa4afca28f4/packages/coding-agent/src)|`core/sdk.ts` 的会话创建、`modes/rpc/rpc-mode.ts` 的进程协议、`core/extensions/runner.ts` 和 `skills.ts` 的工具扩展、`session-manager.ts` 与 `compaction/compaction.ts` 的分支和压缩。适合外置长会话。进程能写哪些文件仍由运行环境决定，不能把摘要当原始轨迹。|
|[Deep Agents](https://github.com/langchain-ai/deepagents/blob/b932f7792f3b3246bfc60166ccc7cad76aa7b153/libs/deepagents/deepagents/graph.py#L296)|`create_deep_agent` 装配规划、文件、子代理、记忆中间件，支持 backend、checkpointer。默认状态存储不能代替外部持久化和沙箱。若 Python 工作流恢复成首要瓶颈，再与 Pi 二选一。|
|[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk) · [论文](https://arxiv.org/abs/2407.16741)|用作代码修复、独立工作区和事件流对照。论文为系统背景，当前 SDK 单独版本。尚无动因让它与另外两个框架并存。|
|[autoresearch](https://github.com/karpathy/autoresearch)|固定训练预算、明确可修改文件与主指标，适合实验协议。金融时序会被重复查看，不能照搬无限次同一验证集保优。|
|[AI Scientist v2](https://arxiv.org/abs/2504.08066) · [代码](https://github.com/SakanaAI/AI-Scientist-v2)|仅远端。实验树、研究叙事值得借鉴。论文写作闭环并不检验成交和数据时点，自定义许可待审。|
|[Fin-RSI](https://github.com/howard-lynn-ye/Fin-RSI)|量化 Python 生态的知识库和技能包，同名不代表执行了递归自改进。可用作资料导航，不能当实验依据。|
|[NovaHarness](https://arxiv.org/abs/2612.07186)|同题对比诊断、补丁试验、晋级、回滚。已实际运行随机化设计函数，未运行训练。金融工具服务端不在公开仓。|
|[AlphaBench](https://alphabench.cc/) · [QF-Bench](https://github.com/QF-Bench/QuantitativeFinance-Bench) · [QBench](https://github.com/QuantML-Research/QBench)|分别覆盖表达式、沙箱任务、研究工程评分。详见[评测分析](Benchmark_RSI.md)。后两者采用仓库协议和评分源码，未用同名论文替代。|

当前没有足够证据给出“最强金融 Agent”排名。三个主候选分别覆盖研究闭环、搜索策略、工作台，实验只能比较共享组件和接口。外围项目中，优先追加 FactorMiner 的记忆消融与 AlphaGen 的非语言模型对照。若无法固定相同搜索空间、数据和尝试次数，就只比较任务覆盖，不比收益。
