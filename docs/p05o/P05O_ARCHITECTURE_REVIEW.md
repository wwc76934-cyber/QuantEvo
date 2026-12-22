# 从研究假设到可执行方法

起点为 GitHub 实际分支头 356ef0c。旧 N 的手工字段集合、带下标的数学说明和两段 Python 之间没有可靠的一一对应。B 已可把封存推迟到合成预检成功，但不能解决表达歧义。O 从一个受限表达式树生成真实执行代码、依赖、历史长度和独立复建所需的数学说明。保留 N 的自由 Python 作为另一条入口。

## 开发前源码核对

|项目与源码版本|影响设计的实际实现|
|---|---|
|[Qlib 8a16503](https://github.com/microsoft/qlib/blob/8a165037314818e6d6b93dc165841e5582063a74/qlib/data/ops.py#L764)|Rolling 递归扩展 N−1，Ref 另算偏移，PairRolling 合并两边。只采用有限正窗口与向后偏移，不引入无限历史。|
|[AlphaGen 259687e](https://github.com/RL-MLDM/alphagen/blob/259687e8f316994426416c530a94842a2fe6405e/alphagen/data/expression.py#L219)|RollingOperator 在求子表达式前扩展日期区间，再按时间展开窗口。保留树结构，避免依赖名义窗口。|
|[RD-Agent 484776c](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/components/coder/factor_coder/factor.py#L20)|FactorTask 区分描述、公式和变量，工作区另存实现。O 让字段和源码从公式生成，避免重复填报。|
|[FinRobot b22459c](https://github.com/AI4Finance-Foundation/FinRobot/blob/b22459c0a7dcabb3113097f82fa9461534d428f3/finrobot_autogen/finrobot/toolkits.py)|register_toolkits 校验 callable、注册名称和说明，执行与调用分离。研究员只拿到受限调用能力。|
|[OpenAI Agents SDK](https://github.com/openai/openai-agents-python/blob/main/src/agents/tool.py) 文件对象 4bb503fa38d21e18f28203eab2df35ff519d469e 和[工具文档](https://openai.github.io/openai-agents-python/tools/)|函数参数模式与结构化输出分开，工具失败在当前步骤恢复。|
|[Pi c4798df](https://github.com/earendil-works/pi/blob/c4798df6ca0ffbfddc40805e3e4deaa4afca28f4/packages/coding-agent/examples/extensions/hello.ts)|registerTool 原生参数和文本返回可复用，项目已有 /config/ext.ts 只读挂载和回环研究桥。|
|[Anthropic 工程文章](https://www.anthropic.com/research/writing-tools-for-agents)|按任务而非文件划分操作，控制返回体积，按真实完成率衡量工具。|
|[NovaHarness 86983a3](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/exp/make_experiment.py#L27) 和[论文](https://arxiv.org/abs/2612.07186)|rehash 对协议和适配器分别留指纹。冻结任务并保留所有失败，暂不优化候选。|
|[AlphaBench 31bb94b](https://github.com/CityU-MLO/AlphaBench/blob/31bb94bbb7744177c51c9d011e07c31e3092b93e/ffo/backtest/qlib/import_custom_factor.py) 和 [ICLR 2026 论文](https://proceedings.iclr.cc/paper_files/paper/2026/hash/4f3820576130a8f796ddbf204c841487-Abstract-Conference.html)|从表达式列表生成 Qlib handler。O 只在独立工作区生成执行文件，避免写入全局库。|

以上是实现阅读与架构取舍，未引入外部框架、训练或复现其论文成绩。

## 实测后的取舍

在四道独立题面上，O 四次完成计算，联合预检三次，原 N 一次。原生工具减少了模型重复登记字段、计算窗口、维护 JSON 的负担。收益主要停在执行阶段。区间位置题暴露了反证预期方向与统一门槛之间的冲突，成交价格题暴露了缺少原始收盘价时的可识别性问题。两者需要在开题时明确，不能通过调整回测后的判据弥补。

下一步优先给数据依赖附加单位与复权口径，在提交前把拒绝定位到具体段落和证据，并区分提议、已完成检验与机制断言。先在独立题面上验证，不能用本次错误直接生成答案。详见[逐场复盘](P05O_RESEARCH_CASES.md)。
