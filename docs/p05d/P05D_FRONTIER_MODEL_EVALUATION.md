# 模型对照、费用与研究路线

[总报告](P05D_FINAL_REPORT.md) · [请求原文和用量](../../experiments/p05d/online) · [逐票核账](../../experiments/p05d/accounting.json) · [编程验证](../../experiments/p05d/coding.json)

## 可用性和价格

2026-12-17 通过原 SiliconFlow 账户的 /v1/models 目录、实名模型响应及工具请求核对。以下单价取[供应商价目](https://www.siliconflow.cn/pricing)，单位为每百万 token 人民币，按输入/输出列示，忽略限时和缓存折扣。窗口取链接中的模型页，未做极限填充。五个模型均返回一次 inspect_signal(window=17) 工具请求，不能据此推断多轮工具稳定性。没有使用或回退至 V3.2。

|官方模型 ID|输入 / 输出|标称上下文|实际验证|
|---|---:|---:|---|
|[deepseek-ai/DeepSeek-V4.1-Flash](https://www.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V4.1-Flash)|2 / 8|1,048,576|归因、提案、研究、选择、跨模型、代码|
|[zai-org/GLM-5.3-Flash](https://cloud-rd.siliconflow.cn/models/zai-org%2FGLM-5.3-Flash)|0.8 / 2.8|1,048,576|研究、跨模型、代码|
|[deepseek-ai/DeepSeek-V4-Pro](https://www.siliconflow.cn/models/deepseek-ai%2FDeepSeek-V4-Pro)|12 / 24|1,048,576|工具、代码|
|[zai-org/GLM-5.3](https://www.siliconflow.cn/models/zai-org%2FGLM-5.3)|8 / 28|1,048,576|工具、代码，触发费用停机|
|[moonshotai/Kimi-K2.7-Code](https://www.siliconflow.cn/models/moonshotai%2FKimi-K2.7-Code)|6.5 / 27|262,144|工具|

## 固定界面下的研究判断

[五对真实调用](../../experiments/p05d/result.json)涵盖多因子增量、费用归因、状态、修复和开放假设。相同种子、提示、工具、温度和请求上限，每组 15 次，串行轮换先后。任务只有两次实际数值实验和一次报告，修复题描述前次失败，未强制注入多轮故障。任务复杂性和持续规划远低于真实长研究。

|模型|有效|均分|首个方案可算|成功测量|已落地 / 正确裁决|总秒 / 首可见等待秒|总元 / 每有效项元|
|---|---:|---:|---:|---:|---:|---:|---:|
|GLM Flash|5/5|1.00|5/5|10/10|5 / 5|188.17 / 167.22|0.024923 / 0.004985|
|DeepSeek Flash|4/5|0.96|4/5|9/10|5 / 4|29.41 / 22.03|0.022798 / 0.005700|

两组均 0 次致命、0 次超时，逐任务去重后有效配置数分别为 10、9。DeepSeek 的差距在状态题，差值 −0.04，按任务重抽 95% 区间 [−0.12, 0]。配置数不能表示实质假设广度。两组实际推理 token 与等待差异大，无法声称算力相同。以 GLM Flash 保留研究对照，DeepSeek Flash 适合时延敏感探索并继续优先提案。样本不足以更换主力。

选择后另在修复和状态题各跑四格，反转顺序，共 8 场。GLM 父/子及 DeepSeek 父/子均 2/2、1.0，交互差 0，四组总秒分别 86.84、58.84、15.08、15.72。评分饱和，观察不到互补性、补偿效应或可靠迁移。无裸模型端到端对照。

## 实际代码与停机

[独立编程协议](../../quantevo/p05d/coding.py)预先编写乱序动态成员的两日动量百分位和锁仓、漂移及非对称费用两道题，前后反序，首次失败限修复一次。纯 JS 在无挂载、断网、只读、非特权容器执行，对照 Python 数值答案，绝对误差阈值 1e−10。首题有三种资产规模和完整/前缀共六个夹具。

* DeepSeek Flash 首稿数值不符，收到类别反馈后通过。GLM Flash 首稿仅有推理用量、无可见源码，二次通过。
* V4-Pro 和 GLM-5.3 首稿均通过。后者耗时 97.61 秒，超单次费用预留。Kimi 首题及所有第二题均未调用，不能按失败或成功计数。单题结果不能代表复杂金融研究上限。
* 请求使用 enable_thinking=false，但 8 次 GLM Flash 和 1 次 GLM-5.3 的总 completion_tokens 超出请求中的 max_tokens。最后一次[用量记录](../../experiments/p05d/online/code-pit-3/1.json)为输入 167、输出 13,504，其中推理 12,785，max_tokens 设为 1,800。预留按请求字节加缓冲及额外 8,192 输出 token 估算，无法硬封供应商总输出。实际计入 0.379448 元，超预留 0.076064 元。保留返回代码离线核验，未重试或切换供应商。SQLite 和仓库关闭标记均阻断后续付费。未来需先核实服务侧总生成限额或使用供应商硬额度，再建立新协议。

## 费用

P05-D 共 152 次请求、133,149 token，151 次 settled，1 次 bound 有完整用量，无缺失重试。兼容 0.001142、模型 0.047721、生成与修订 0.070456、选择 0.114386、记忆 0.014908、迁移 0.038320、前沿探测 0.010201、代码 0.421403，共 **0.718537 元**。B+C+D 合计 **35.159540 元**，含历史不确定费用。授权为本阶段至多 15.55 元且合计不超过 50 元。两者算术余量分别 14.831463 和 14.840460 元，均不构成自动续用授权。/user/info 返回 410，无法确认钱包余额。这是按公开价格及逐次用量核算的本地金额，未核对供应商发票。未充值。

## 研究调研与取舍

1. [NovaHarness 论文](https://arxiv.org/abs/2612.07186)作者报告相对 Self-Harness 平均提升 13.4%。核对[固定源码](https://github.com/NashnovaResearch/NovaHarness/tree/86983a3b6a4fea2191ffa719022cbeb767397e4f)的 freeform/bundle.py 和 rsi/factorial_fit.py。本地实际复用打包及聚类拟合。归因、样本对照和修订是本项目受限适配，未复现三套外部榜单。
2. [Harness 进化评估研究](https://arxiv.org/abs/2607.12227)提示搜索过程本身需要对照。本阶段以交错空改动估计单次运行波动，筛掉看似正向的结果。后续还需同生成次数、同测试预算的重试基准。
3. [TTHE](https://arxiv.org/abs/2607.08124)探索持久化可执行 Harness 的测试时适应。本阶段保留候选与失败测试，在开发期修订，冻结后只读执行。正式留出期间在线改写会破坏本项目的独立识别，未启用。
4. [长任务 Harness 实践](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)和[Agent 评测实践](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)启发了工作现场持久化、恢复对照及将轨迹和最终结果分开核验。这里验证了可减少一次重复测量。尚无证据表明增加编排层能提升金融研究，继续沿用 Pi、Nova 与既有金融栈。
