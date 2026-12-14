# 评测设计与 NovaHarness 适配

## 先选量尺

|基准|任务、数据与 Oracle|可复用范围与隔离限制|
|---|---|---|
|[AlphaBench 会议论文](https://proceedings.iclr.cc/paper_files/paper/2026/hash/4f3820576130a8f796ddbf204c841487-Abstract-Conference.html) · [实现](https://github.com/CityU-MLO/AlphaBench/blob/31bb94bbb7744177c51c9d011e07c31e3092b93e/README.md#L212)|公开仓包含 T1 描述或方向生成、T2 排序及评分、T3 迭代搜索、T4 原子评估。FFO 可在 Qlib 中国数据上算因子，另有 Assay 路径。T1 关注有效性和多样性，T3 要管搜索次数。|按由单次表达式到多轮搜索选难度。冻结市场、区间、标签、数据和后端，不能跨后端直接排名。[失败响应](https://github.com/CityU-MLO/AlphaBench/blob/31bb94bbb7744177c51c9d011e07c31e3092b93e/ffo/backend_app.py#L63) 含零值和 success=false，[适应度计算](https://github.com/CityU-MLO/AlphaBench/blob/31bb94bbb7744177c51c9d011e07c31e3092b93e/benchmark/engine/generate/eval_fitness.py#L186) 筛成功。另报失败分母，避免只看成功子集。仓内存在缓存文件，盲评不得把缓存、生成数据和答案一起挂载。MIT 标记有文本缺口，行情另审。未运行 FFO。|
|[QF-Bench](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/d2fc28b3492f2d73d192fa7eabadf150a19a62fb/README.md#L159)|本次树有 86 个一级任务目录、86 份 solve.sh、86 份 test_outputs.py。难度跨度从清洗到定价与调试。Harbor 通过 Docker 给出初始状态。样例 [13F 修订任务](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/d2fc28b3492f2d73d192fa7eabadf150a19a62fb/tasks/13f-amendment-aware-crowding/tests/test.sh) 在运行后执行 pytest，reward 文件写 1/0。|适合外接带状态的修复题。oracle 模式跑参考解，仍需逐题查数据和测试充分性。示例 uvx 指定 pytest 版本但未固定 numpy/pandas，应预建并封存环境。README 的 data-cleaning 示例目录在当前树未找到。Docker daemon 不可达，未运行 Oracle。仓库[CC BY-NC 4.0](https://github.com/QF-Bench/QuantitativeFinance-Bench/blob/d2fc28b3492f2d73d192fa7eabadf150a19a62fb/LICENSE)，禁止默认移植到商业产品。|
|[QBench 协议](https://github.com/QuantML-Research/QBench/blob/9717efba71c7c7d31cf7bfc74bdadb386b7c134d/EVALUATION_PROTOCOL.en.md) · [rubric](https://github.com/QuantML-Research/QBench/blob/9717efba71c7c7d31cf7bfc74bdadb386b7c134d/grader/public_rubric.yaml)|理论 30%，工程 70%。工程五题依次是 ML 修复 18、回测修复 22、风险组合 18、性能恢复 18、研究任务 24。各一公开案例，另有三道储备。规定新会话、只读输入、无网、不可人工补丁。使用 2026-07-30 社区 Qlib 包。|最匹配 P02 的工程诊断。Q1/Q2 测时点与交易，Q4 测恢复，Q5 测完整证据。代码重算和门禁适合评价正确的负结果。公开案例无法充当秘密盲测。运行了评测器与门禁自身的 11 个测试，未给任何 Agent 打分。未见根授权，暂不搬运题库、测试或评分代码。|

二元奖励便于验收但信息少，连续 IC 更易被搜索污染。保留官方协议独立报分，新增的诊断只用于自有任务，不回写榜单。三套公开题均不保证与候选基础模型训练语料无交集。同一数据窗口反复产生新表述也不是独立样本。

## 已核实的 NovaHarness 边界

[论文](https://arxiv.org/abs/2612.07186) 与[仓库](https://github.com/NashnovaResearch/NovaHarness/tree/86983a3b6a4fea2191ffa719022cbeb767397e4f) 的角色不同。HEAD 与提供的提交一致。论文的改进幅度没有在 QuantEvo 复现，跨金融问答任务的经验不能直接外推到时序研究。公开版带演化后的配置和 Pi 运行代码，NashNova 数据工具服务端未随仓发布。示例按 Linux、Python 3.12、Node ≥20、bubblewrap 设计，默认示例含外部沙箱依赖。当前 Windows 只验证算法组件。

|阶段|代码证据与适配方式|
|---|---|
|版本冻结|[make_experiment](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/exp/make_experiment.py#L27) 写 adapter、protocol 哈希和实验指纹。[官方边界](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/evaluator/runtime/official/adapter.py) 与运行逻辑分开。哈希只能发现漂移，候选进程若也能重写清单就没有隔离。外部保管签名清单及评分镜像，变更规则另开实验。|
|对比诊断与证据链定位|[item_contrast](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/item_contrast.py)、[decision](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/decision.py#L256) 和 [归因](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/attr_agent/agent.py) 支持同题不同表现、步骤和证据诊断。迁移时对齐“请求数据→披露时刻→特征→信号→订单→成交→归因→结论”，优先找最早可验证分歧，保留并列解释。全失败任务需人工标注或独立参考解，不能从缺少正例推断原因。|
|Proposer|[freeform_proposer](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/freeform_proposer.py) 处理候选工作区与方案，[adapter](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/adapters.py) 定义检查、冒烟修复、合并和提炼。只准改 prompts、工具参数约束、重试、技能、上下文裁剪等白名单。提案须声明作用步骤、预期中间量和回滚条件。|
|随机开关|[pool.sample_quad](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/pool.py#L146) 对自由开关每四行分配两次 on，依赖条件可再关掉开关。[factorial_fit](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/factorial_fit.py) 支持题目固定效应、交互项、窗口和按题聚类。实际 4 个开关 × 32 行自由计数均为 16，规定 retry 依赖 clock 后 retry 仅为 9。自由设计含截距秩为 5。此为算法试验，未产生任何假成绩。依赖下不能拿原始均值差当独立主效应。|
|两级准入|[rule_two_level](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/pool.py#L442) 包含伤害、无望早停、来源否决、效果下界和不确定状态。[loop](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/loop.py#L6579) 另有二阶段复验及单成员 Stouffer 路径，受配置控制。不得把它当作所有执行的固定默认。建议首轮仅筛选，第二轮使用从未参与选择的不同任务簇，按冻结成本上限和非劣效界比较。样本不足维持原版。|
|经验、版本、回滚|[experience](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/experience.py#L13) 区分有益、有害、仅成本、仅训练期、不确定等。[rollback](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/loop.py#L7324) 记录意图并处理重启和基线已前移情形。经验必须绑定任务版本、触发次数、失败反例与失效条件。不可把裁判答案或盲期收益写入检索记忆。|

**本地随机化证据**见 [probes.json](../research/results/20261214T120129Z-probes/probes.json)。四个名字只是试验设计标签。没有运行 proposer、模型调用、整套准入或回滚。实际开关可能共享代码位置，需要先做兼容性图、设计矩阵秩和每个联合单元的覆盖检查。

## 两个循环的接口

内循环以固定 Harness 尝试因子、预测器或组合，只见开发输入、验证反馈和尝试余额。有效的零结果可以停止搜索。外循环以固定任务、模型、资源和评测器比较 Harness 版本。禁止一个版本多看窗口或多试因子。策略收益只作任务产物，Agent 主要结果是合规完成、可重算、审查命中、无证据断言率和资源使用。

|对象|H0 与重复执行|轨迹、改动与回退|外部评分缺口|
|---|---|---|---|
|RD-Agent|锁提交、镜像及渲染配置，每次独立工作区与 MLflow URI|步骤快照、假设与反馈可取，coder、prompt、runner 可替换。清空跨轮缓存，按版本回退|不能暴露评分数据给原生反馈，补工具事件及费用，按 run_id 配对。|
|QuantaAlpha|另锁 0.8.0 依赖、方向、随机源及父代池|轨迹字段丰富，变异交叉可开关。恢复时必须隔离 factor library|正 IC 口径混淆执行与结果。生成代码在独立进程受控执行，负结果也保留。|
|Vibe|锁正式标签或开发 SHA、策略代码和研究清单|会话、run_card、研究作业分散，工具与技能可版本化，回退还要恢复记忆和资产库|分离交互记忆、服务配置和评测器，禁止读账户、网络和其他运行。|
|Qlib + 轻量入口|锁 provider、日历、实验配置和 wheel，已实测重复执行|可导出计算与 Recorder，需要上层关联决策事件。版本回退指向旧清单|自身无 Agent 轨迹，适合作为计算进程，无须让候选控制 Oracle。|

**最低成本的接法**分两步。先离线导出自有实验事件、失败类别和成本，做同题配对，不接 Pi。若配对任务足够稳定再接以下协议，保留 Qlib 为独立工具进程。

1. 由受信任端生成 questions.jsonl，包含 id、messages、可选 search_end_cap。另存 references.jsonl 的 id、record、rubric_items。按[接口说明](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/README.md#L140) 在独立实验配置注册数据源和 judge_module。`grade(record, report, rubric_items, dest, ...)` 返回 graded 与逐项 decisions。确定性重算优先，文本判断只给解释分。
2. [adapter_class](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/src/rsi/minibatch/adapters.py#L102) 支持模块路径和类名。简单报告可以沿用官方适配模式，含 Parquet、订单和程序的任务需要独立产物通道。实现 questions、initial_harness、rollout 或 infer/grade 分离、attribute、extract、propose、check、smoke_repair、merge 和 distill。case ID 幂等。容量、服务商、裁判、设施故障与 Harness 失败分开，重试计入预算。数据缺权应在任务入池前剔除并报告。
3. [起始入口](https://github.com/NashnovaResearch/NovaHarness/blob/86983a3b6a4fea2191ffa719022cbeb767397e4f/examples/starting-harness/entry.mjs) 加载 Pi。优先以工具调用指向只读面板和限时计算任务。自定义 Python 进程不能仅改类名即替换官方 Node 启动、工具桥、轨迹和预算协议。先验收本地沙箱、文件导出、时间上限、模型代理和回放，再决定保留其 Pi 或迁移协调器。避免长期维护两套对话循环。
4. 每条事件保存 task、attempt、parent、harness_sha、data_sha、oracle_sha、model、seed、step、tool、input_digest、artifact_digest、event_time、as_of、cost、status。训练端只取获授权的开发轨迹，保留正确负例、工具错误和修复前后配对。偏好对须同任务同预算，评分者盲版本，分家族去重，禁用盲集轨迹。

初估一个熟悉 Python 的开发者在已有 Linux 沙箱条件下，离线事件和判分映射 2–4 人日，产物隔离与协议绑定 4–8 人日，候选准入及回滚演练 3–5 人日。另换启动器、搭建沙箱、数据治理及模型费用未计。以上为拆分估算，尚未授权实施。
