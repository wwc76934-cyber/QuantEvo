# 后训练可行性与对照设计

## T06 · 复用边界

[量化源码清单](../../experiments/p05a/quant-upstreams.json)列出仓库、完整提交、提交日、所读文件和 blob。[训练与评测清单](../../experiments/p05a/upstreams.json)给出同一套固定引用。下表日期均为 2026 年取样提交日期，只能作为维护活动信号。MIT、Apache 指仓库代码，不能推及权重、托管输出和数据。未见根许可证的项目仅考察思路。除本仓实际依赖外，未部署表中训练框架。资源和适配判断属于架构评估。

|上游、固定提交前缀、日期|许可|环境与多轮工具、轨迹|评价与复用、资源和模型边界|
|---|---|---|---|
|[Pi](https://github.com/earendil-works/pi) c4798df 12-14|MIT|工具循环、消息与返回事件|沿用执行入口，外接裁判，Node 与模型适配器|
|[NovaHarness](https://github.com/NashnovaResearch/NovaHarness) 86983a3 12-08|MIT|打包、诊断、候选与运行记录|复用绑定和评测，LLM 判定不替代数值验证|
|[Qlib](https://github.com/microsoft/qlib) 8a16503 12-07|MIT|因子、回测循环、组合指标|CPU 数据组件，非对话训练器|
|[RD-Agent(Q)](https://github.com/microsoft/RD-Agent) 484776c 09-23|MIT|假设、实现、实验迭代与反馈|FactorImplementEval 可借鉴，需执行环境和代码模型|
|[QuantaAlpha](https://github.com/QuantaAlpha/QuantaAlpha) b7ceb27 06-29|待清|因子方案搜索、实验路径与实现评测|借鉴变体反证，需模型及数据环境，独立奖励未验|
|[AlphaBench](https://github.com/CityU-MLO/AlphaBench) 31bb94b 07-04|待清|模型生成 Qlib 表达式、搜索记录|借鉴编译与金融评价，工具循环和过程分未验|
|[QBench](https://github.com/QuantML-Research/QBench) 9717efb 08-08|待清|按题提交代码，独立 grader 复算|借鉴源码及结果双查，CPU，模型无关|
|[QF-Bench](https://github.com/QF-Bench/QuantitativeFinance-Bench) d2fc28b 07-27|CC BY-NC 4.0|任务、独立测试、提交评测|借鉴容器终局测试，非商业限制，不引入题库|
|[Agent Lightning](https://github.com/microsoft/agent-lightning) 6a48944 12-09|MIT|本次确认包版本 1.0.4 和多步 RL 项目说明|运行与训练解耦候选，工具事件、过程归因及当前 API 未逐项验证，暂缓接入|
|[ART](https://github.com/OpenPipe/ART) f2abdd6 12-16|Apache 2|多步轨迹、OpenAI 消息类型和组训练配置|奖励需外接，检查本地后端和显存后再选|
|[OpenHands SDK](https://github.com/OpenHands/software-agent-sdk) e148d89 12-16|MIT|会话状态、工具和事件|可接沙箱与外部评测，训练分配另做，需工具模型|
|[SWE-agent](https://github.com/SWE-agent/SWE-agent) 3ea751c 07-16|MIT|交互编辑、命令、轨迹与补丁|借鉴修复循环，容器与模型，不直接转金融分|
|[SWE-bench](https://github.com/SWE-bench/SWE-bench) 02e7a74 09-02|MIT|补丁与实例、镜像重放|独立测试终局，模型无关，镜像存储重|
|[Harbor](https://github.com/harbor-framework/harbor) 3fec271 12-16|Apache 2|任务、运行器、独立 verifier|借鉴隔离终局评分，过程需另标，容器为主|
|[TRL](https://github.com/huggingface/trl) 4bdf51e 12-16|Apache 2|对话、偏好对、工具循环及掩码|优先 Transformers 单卡 SFT 和 DPO，GRPO 另接环境|
|[verl](https://github.com/verl-project/verl) 91b5cae 12-15|Apache 2|AgentLoop、多步工具、响应掩码、奖励字段|在线组采样候选，需 GPU 后端及分布式调度|
|[OpenRLHF](https://github.com/OpenRLHF/OpenRLHF) 83b31ec 11-27|Apache 2|PPO 训练器与经验批次|工具需适配，actor、参考及奖励服务更重，未验本机|
|[Unsloth](https://github.com/unslothai/unsloth) a4a4c43 12-16|Apache 2|模型和 RL 加速补丁|可选单卡适配，工具由上层提供，具体 GPU 内核和配套包许可另验|

建议保留 Pi、现有 Worker、Judge 与可信账本。Agent 学习要让策略的选择改变后续观察，延迟结果由独立工具给出。单轮补全文本不能检验反馈后的改错。先用固定动作和真实反馈定位问题，再考虑训练。无需重建 Agent Runtime。

## 问题 15、16 · 模型与方法

- [Qwen2-0.5B](https://huggingface.co/Qwen/Qwen2-0.5B) 是已实跑的 Apache 2.0 基座。权重 988,097,824 字节，本地 FP32 推理。冻结哈希和库版本见 [frozen](../../experiments/p05a/episodes/frozen.json)。只承担接口负对照。
- [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct) 为首选小规模验证候选，Apache 2.0、1.54B、32,768 上下文。先测时间错位和真实修复，使用显式工具适配。尚未下载或验证其本地原生工具兼容性。
- [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) 为专项候选，Apache 2.0、4B、原生 262,144 上下文，模型卡提供工具调用说明。实验应先限制到 2–4k，验证模板、数学推理、代码和负结果任务。公开权重和许可证允许在相应条款下修改，发布须保留许可及变更声明，训练语料另审。未测即不宣称提升。
- GLM-5.3-Flash 继续作[历史基准](../../experiments/p04d/e2_four_arm_budget_interaction.json)，H0 的 14 次组每场估算 0.061585 元。不可套用为当前报价，输出蒸馏、偏好训练及金融数据外发都未获确认。

优先做零更新对照。若指令模型在交换菜单和固定 Skill 后仍不会实修，再以 TRL 和 LoRA 做小型 SFT。[SFT 源码](https://github.com/huggingface/trl/blob/4bdf51e/trl/trainer/sft_trainer.py)使用 assistant mask 把非监督标签设为 −100。对话模板必须正确报告生成段；本仓单步 prompt/completion 能直接按边界构造标签。工具和裁判不进损失，控制器模板不伪装为模型代码。用独立回放成功的修复示范，检验未见故障，不拿最终正确倒推所有步骤正确。

同一上下文能得到明确反事实时，再比较 DPO。正负只取首次分歧及有依据的后果，反证后的诚实否定优于虚假正向；模棱两可样本弃权。固定参考策略和长度分层，防止偏好短答案。DPO 不生成新的环境反馈。

仅在多样采样有组内方差、奖励抗投机且费用获批后考虑 GRPO。[TRL 工具掩码](https://github.com/huggingface/trl/blob/4bdf51e/trl/trainer/grpo_trainer.py)和 [verl AgentLoop](https://github.com/verl-project/verl/blob/91b5cae/verl/experimental/agent_loop/agent_loop.py)是接入点。按同任务同预算采多条，排除故障和无资格样本，违规独立否决，零方差组跳过。先只对可判定终局设冻结效用，组内中心化后回传给模型动作；仅对能局部复验的修复做分步消融。按轨迹归一，屏蔽工具、padding 及不完整截断，防长轨迹占优。记录旧策略 logp，限制 KL，保留通用代码、数学和工具回归。开放经济结论不进入标量。当前贪心数据无法替代随机在线采样。

## 问题 17 · 资源与费用

实查 Windows、Ryzen 5 5500U 6 核 12 线程、物理内存 16,469,520,384 字节、集成 Radeon 显示专用约 512 MiB，驱动 31.0.12046.15003。D 盘检查时可用约 193 GB。Docker 上限约 7.97 GB，12 vCPU。未发现 nvidia-smi。外部本地推理环境 torch 2.6.0+cpu、Transformers 4.53.3、CUDA false。项目环境无可用 GPU 训练栈。云额度和 Colab 均未确认。两臂累计动作约 273 秒，其中模型约 83 秒，剩余约 189 秒，包含 22 次试验及 8 次挑战各两次容器启动。每一对执行约 6.3 秒，仅用于估算。

以下为容量规划，未采购或实测 GPU。假设 BF16 权重每参数 2 字节，LoRA 可训练 1%，Adam 两个 FP32 状态每可训练参数 8 字节。显存单位 GB，峰值另计梯度、KV、激活和框架预留。采用[公开 H100 PCIe 按时价](https://www.runpod.io/pricing)每卡小时 2.89 美元作同价情景，非最低报价，未含税、磁盘、流量与空闲。小卡须另询价。

|方案|权重 / 优化器 / rollout 预留|训练与采样假设|估算 GPU 小时及租金|环境与存储|
|---|---|---|---|---|
|A 流程|1.54B，3.08 / .12 / 5–8；单卡 16GB 起测|SFT .5M token，500–1500 token/s，含验证启动|1–3，$2.89–8.67|200 场各 3 对执行约 1.1 CPU 容器墙钟小时，20GB|
|B 专项|4B，8 / .32 / 12–20；24–48GB|SFT 或 DPO 5M，100–400 token/s，另计参考打分|6–24，$17.34–69.36|2000 场各 4 对约 14 小时，80GB|
|C 在线|4B，8 / .32 / 16–32，参考权重另 8，训练推理分离，两张 80GB|20M 更新 token 按 100–300/s，另 10M 生成按 30–100/s，含等待及多臂比较|80–320 卡时，$231.20–924.80|一万场各 5 对约 88 小时，300GB，需并发与额外存储|

训练 token 是处理总量假设，吞吐未经本机验证，环境墙钟按串行估计，CPU 成本单列且无云主机报价。真实总额须加存储 GB 月费、网络和并行等待，先用短基准重估。四臂完整复制和多种子应按实际重复数重算。当前实际新增模型和云算力费用 0 元。

## T19 · 预备实验

|权重|H0|H_ref|
|---|---|---|
|原始|A|B|
|训练后|C|D|

同一模型家族、工具接口、配对任务、预算、固定解码参数、版本和随机种子，区组内平衡顺序。B−A 与 D−C 看 Harness，C−A 与 D−B 看学习，D−B−C+A 看交互。先按机制族分割，独立保管者生成未知数据与反例，跨 Harness 迁移、跨模板泛化、通用能力和泄漏率共同验收。主指标采用无污染且结论正确的完成率，另报实修、反证、无效重试、时间和成本。按任务族聚类重采样给差值区间，配对二元结果做精确检验，未知和故障另表。先用开发试点估不一致对比例，再定样本量及非劣界，不能把同模板多种子当独立题。未经授权不启动。
