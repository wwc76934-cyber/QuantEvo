# 让历史经验接受同一套证据检验

## 决策依据

* [Reflexion](https://arxiv.org/abs/2303.11366) 把反馈带入后续尝试，[Self-Refine](https://arxiv.org/abs/2303.17651) 将草稿和自我反馈迭代。这里把反思放在实际节点之后，审稿之前。负 IC 是研究发现，只有违背公开定义或陈述缺乏证据才需要修正。任何新方案都消耗既有轮次。
* [ExpeL](https://arxiv.org/abs/2308.10144) 提供跨轨迹归纳思路。[Generative Agents](https://arxiv.org/abs/2304.03442) 区分观察、反思与计划。保留原始证据指针，让模型仅从匿名事件组提出条件关联。同题多臂只计一次支持。实验计划和模型自述均不算执行回执。
* [A-MEM](https://arxiv.org/abs/2502.12110)、[Mem0](https://arxiv.org/abs/2504.19413) 与 [Agentic Memory](https://arxiv.org/abs/2601.01885) 启发了来源关联、压缩与按需访问。本项目证据量小，复用只读 Lesson Store，当前状态和可跨题使用的经验分层。每次最多取一条，避免整库进入上下文。
* [连续更新的污染风险](https://arxiv.org/abs/2605.12978)、[记忆访问竞争](https://arxiv.org/abs/2604.27003) 与 [STRATA](https://arxiv.org/abs/2610.19386) 支持专门检验负迁移。相似词不能决定适用性，先匹配阶段和观测。来源不明、超出词表、未通过异题验证、内容漂移均阻止使用。不把自由文本写回。保留旧快照并允许退役，无在线覆盖。
* [Pi 的技能加载实现](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/src/core/skills.ts)、[DeepAgents 的记忆中间件](https://github.com/langchain-ai/deepagents/blob/main/libs/deepagents/deepagents/middleware/memory.py) 与 [DeerFlow 的长期记忆说明](https://github.com/bytedance/deer-flow/blob/main/docs/guide/memory.md) 分别提供元数据约束、显式来源、会话外存储的参考。使用 [Agent Skills 规范](https://agentskills.io/specification) 和 [上下文工程](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) 的按需展开思路。作者只见相关状态，审核器另起上下文。没有安装外部技能。
* [Voyager](https://arxiv.org/abs/2305.16291) 将经验积累成可复用技能。[NovaHarness](https://arxiv.org/abs/2612.07186) 用同题好坏轨迹对照定位金融证据链断点。这里保留实际任务配对、失败节点与建议的关系。若某个建议跨任务频繁触发、对应错误减少、额外成本可控且未伤害拒答，可提议一个可开关的检查项。仍须在新问题验证后人工决定是否合入，Y 禁止自动晋级。

## 经验能说明什么

事件词表和建议动作由工程人员定义。程序枚举候选关联，模型独立提出有限词表中的关联，模型不知道验证票数。只有两个集合的交集能使用。条件与结果的共现不能识别因果，特别是原始与残差相关不同、加费后收益下降等接近工具恒等关系。后者是计算口径提醒，不能外推市场规律。验证任务只说明观察重复出现，使用效果要看 Y3 对 Y2 的差异。

开发来源 *wicks、turbulence、queue、d01、d02、xd*。验证来源 *absolute_moves、flow、filing、v01、v02、xv*。只解析探索节点、类型化失败和停止存在性。记录键及摘要供本机回溯，匿名抽取请求不含题号、公式、收益数值、评测标签或历史原文。历史冻结题仅在诊断脚本中出现。开发和验证来源与新实验题不存在共用研究树。采用固定经验库，不混入在线持续学习。

候选在至少两道开发问题出现才有资格。在至少两道独立验证问题复现且占该触发条件验证题至少一半时进入可用池。低支持保留 candidate，验证弱的降权至零。重复链接去重。每个结果代码只有一种动作，未授权的矛盾方向或文本无法写入。版本、事件、支持、反例、适用条件和动作共同绑定，改动要求新登记。撤销通过 retired 排除，回滚使用原快照。退役不改变已锁定实验。
