# QuantEvo P05-T 阶段终审报告：P05-S 独立重审、真实自主 Harness 进化外循环实证与法证审计

**开发分支**：`codex/p05t-autonomous-harness-evolution`（基于 P05-S 提交 `e3e98df7ac01e2a5477beba4a07e6f64c4a1f15f`）  
**评测器与冻结面**：`E_T-1.0`（运行前后 11 个冻结文件 `immutable_surface_sha256 = 10740a670097946295157187` 零篡改）  
**固定基础模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`temperature=0.4`，454/454 笔实结调用 100% 观测一致）  
**最终晋级裁决**：**`REJECTED`（不晋级任何自主候选；`H0` 生产版本与 `R1_shadow_S` 均保持冻结，未实现真实跨代能力提升）**

**核心报告与机器可读审计资产**：
- [P05-T 真实云端自主进化与法证审计全记录](./P05T_LIVE_EVOLUTION_RESULTS.md)
- [P05-S 独立验收与统计修正报告](./P05S_INDEPENDENT_REAUDIT.md)
- [P05-T 自主进化架构、DSL 边界与实验预注册](./P05T_ARCHITECTURE_AND_PREREGISTRATION.md)
- 机器可读资产：[live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) · [lineage_graph.json](../../experiments/p05t/live_cloud_standard/candidates/lineage_graph.json) · [p05s_independent_reaudit.json](../../experiments/p05t/p05s_independent_reaudit.json) · [p05t_offline_readiness.json](../../experiments/p05t/p05t_offline_readiness.json)

---

## 一、首页直答：12 项核心研究问题真实实证结论

| # | 核心问题 | 基于 P05-T 真实云端实测与法证审计的诚实直接回答 |
|---|---|---|
| **1** | **P05-S 的研究结论经过重新核查后还剩下多少？** | 经 `E_T-1.0` 语义重审与严格配对统计修正后：**P05-S 的“影子晋级”结论正式撤销**。剩余经受住全部检验的仅有 3 项：(1) 因子 A 相对同预算 `A1` 的留出期换手降幅经 15 项 Holm-Bonferroni 校正后仍显著（`A3AB vs A1` $p_{\text{holm}}=0.0147$、`A3A vs A1` $p_{\text{holm}}=0.0273$），且剔除换手主题（`s08/s12`）与语义受损题（`s03/s09`）后仍稳健；(2) AST 复杂度压缩（主效应 `-5.38` 节点）与全组最低费用/耗时（`A3A` ¥0.7189）；(3) P0 Fix #1/#2 工程可靠性。**未通过重审的部分**：60 场提交中仅 47/60（78.3%）匹配主研究意图（10 场 `METHOD_MISMATCH`、3 场 `VALID_ALTERNATIVE_HYPOTHESIS`，误放率 21.7%），且原探索预检误拒 6/10 合法公式；`A3A vs A2` 费后收益 5 胜 1 平 6 负，剔除单题 `eval_s12` 后均值由 `+0.79%/yr` 翻负至 **`-0.006%/yr`**；配对正收益精确 McNemar 检验 `A3AB vs A1` 为 **$p=0.0625$**（未达 0.05）；Gate 5/6 原重复引用 Gate 3/4。`A3A_ParsimonyCost` 仅作为 `HUMAN_ENGINEERED` 对照父版本 `R1_shadow_S (B2)` 保留。 |
| **2** | **此前的 RSI 实际完成了哪些能力，缺少哪些能力？** | **此前已完成**：双引擎全截面 Oracle、物理截断 Purge-Safe V2 回测、原子 SQLite 预算账本、结构化声明与严格布尔复核、共享初始节点受控配对协议、人工预写候选 2×2 析因验证。**此前缺失且本阶段已真实跑通**：(1) 运行时由系统内部 `EvolutionAgent` 自主读取脱敏轨迹诊断缺陷并合成 `MODEL_GENERATED` / `MODEL_REVISED` 候选；(2) 通用 AST/时间端点 `Research Intent Contract`；(3) Level 3 零 `exec/eval` 声明式可执行策略引擎（6 大 Hook）；(4) 严格谱系追踪、自动回滚与等规模随机扰动对照 `B5`；(5) 多能力评测（不可验证任务诚实拒答、残缺因子修复、风格伪 Alpha 剥离等）。 |
| **3** | **本次是否真正由 QuantEvo 内部 Agent 自主提出改进方案？** | **是，完全真实运行并留存全部原始生成响应与结构化 diff**。在方案 B（`standard`，硬上限 ¥10.00）授权下，内部 `EvolutionAgent`（固定 `DeepSeek-V4.1-Flash`）在 Gen-1 与 Gen-2 均独立完成了零留出诊断与候选合成，共产出 **6 个通过全部静态/反投机/沙箱校验的自主候选（0 拒收）**：5 个 `MODEL_GENERATED` 与 1 个真实经静态错误反馈自我修复的 `MODEL_REVISED`（`G1-03-complexity_hard_gate_and_error_r-rev1`），无任何人工预写或运行时硬编码策略冒充。 |
| **4** | **Agent 自己发现了哪些开发者没有直接指定的问题？** | `EvolutionAgent` 读取 24 条零留出历史探索轨迹（Gen-1）与 24 条 Gen-1 Dev 实跑轨迹（Gen-2）后，在不预设缺陷的前提下自主识别了 5 类根因缺陷（D1–D5）并**诚实列出 4 项 Harness 无法解决的非 Harness 瓶颈**：(1) 从运行时配置中主动发现父版本 `memory_retrieval_k=0` 导致跨轮失败记忆关闭；(2) 精准定位历史轨迹中 `ast_depth=9–12` 超出软约束却缺乏拦截/重写；(3) 识别出 `error_recovery_policy` 规则为空导致语法拒绝耗尽重试（并在 Gen-2 中精准引用 `G1-01` 在 `dev_t01/dev_t02` 因全角逗号与 `rank` 非最外层导致的 8 次真实语法拒收）；(4) 发现 `include_intent_checklist_reminder=false` 与 `countertest` 同质化；(5) 诚实判断“基础模型金融先验上限、中证 500 底层短周期 Alpha 本身微弱、成本参数设定与样本统计功效”属于非 Harness 瓶颈。 |
| **5** | **Agent 自主修改了哪些 Prompt、Skill、上下文或运行策略？** | 6 个自主候选均同时覆盖 Level 1（Prompt 槽位）、Level 2（结构化运行参数）与 Level 3（可执行 DSL 策略）：例如 `G1-02` 开启 `memory_retrieval_k=3`、`trajectory_compression_mode="top_and_failures"`、`context_sort_by="excess_1x"`、`explore_exploit_ratio=0.35` 并新增 `research_memory_policy` 与 `experiment_planning_policy`；`G1-03` 压低 `ast_soft_depth_cap=5`、开启 `include_intent_checklist_reminder=true` 并编写 8 条分流修复/简化规则；`G2-01` 新增 5 条 `error_recovery_policy`（按 `syntax/semantics/novelty/failed_ast_depth/has_outermost_violation` 分流）与 3 条 `experiment_planning_policy` 规则；`G1-01` / `G2-03` 收紧 `turnover_warning_threshold=12.0`、`context_sort_by="lowest_turnover"` 并增加 `exploration_branch_policy` / `stop_policy` 规则。 |
| **6** | **是否出现可执行的非 Prompt 类型改进？** | **是，且在真实云端内循环中被高频触发执行**。全部 6 个自主候选均包含 `has_non_prompt_executable_change=True` 的 Level 2 与 Level 3 规则。真实运行时 `policy_hook_trace` 审计证实：`G2-01`（`B4_AutonomousR3`）的自主 Level 3 规则在 Val 集 3/4 场触发 **12 次**、在冻结泛化干净 4 题上 4/4（100%）触发 **25 次**（含 `r4_deep_ast_simplify` ×7、`r1_high_turnover_guard` ×6、`r3_novelty_pivot` ×6、`r2_complexity_guard` ×5、`r3_rejection_pressure` ×1），直接带来全 6 臂最低入选 AST 深度（`7.00` vs `B0 9.50` / `B2 7.50`）与最高拒收恢复率（`6/7 = 85.7%` vs `B2 2/5 = 40.0%`）；`G1-03` 在 Dev 集触发 **12 次**；`G2-02` 在 Val 集触发 **8 次**。但也暴露了真实局限：`G1-02` 条件阈值过高（`high_turnover_count > 2`、`rejected_count > 3`）导致其 L3 条件规则在冻结 4 题触发 0 次（主要靠 L2 记忆与排序参数发挥作用）。 |
| **7** | **自主候选是否优于人工设计的父版本？** | **没有。人工工程父版本 `B2_HumanEngineeredR1`（`R1_shadow_S`）在主能力指标与性价比上仍占优**。Dev 集：`B2` 为 `0.9583`（6/6），最佳自主候选 `G1-02` / `G1-03` 仅打平 `0.9583`（`G1-01` 退化至 `0.7917`）。Val 集：`B2` 为 `0.9375`（4/4），最佳 `G2-01` 仅打平 `0.9375`（在 `val_t01` 胜出 `1.00 vs 0.75`，但在 `val_t02` 退回 `0.75 vs 1.00`；`G2-02`/`G2-03` 均退化至 `0.6875`）。干净 4 题冻结泛化主指标 `capability_score`：**`B2 = 0.9375`（4/4）高于 `B4 = 0.8750`（4/4）、`B5 = 0.8750`（4/4）、`B3 = 0.8125`（3/4，因 `eval_t01` 报告手写小数触发 `UNBOUND_NUMERIC_LITERAL` 未过 Gate 2）、`B0 = 0.8125` 与 `B1 = 0.7500`**。仅描述性观察：`B3` 在干净 4 题的留出期 `full_IC`（`+0.00746 vs +0.00007`）与 `excess_1x`（`-1.03% vs -4.88%`）上 4 胜 0 负、换手最低（`11.02x vs 13.58x`），但样本仅 $N=4$（$p=0.125$ 不显著）且主能力与可靠性均落败，绝不将其拔高为胜出。 |
| **8** | **是否存在真实的跨代能力提升？** | **否。本次未发生真实 `CROSS_GENERATION_RSI`**。因父版本 `R1_shadow_S` 在 Dev（`0.9583`）与 Val（`0.9375`）已接近天花板，Gen-1 全部 3 个候选未跨过严格准入门槛（`best=0.9583 <= parent=0.9583`），系统诚实执行自动回滚（`R2=None`），Gen-2 以 `FAILURE_REVISION_RETRY` 而非 `CROSS_GENERATION_RSI` 开展，同样在 Val 打平回滚（`R3=None`）。谱系图完整记录 6 次自动回滚，零虚假跨代声明。 |
| **9** | **改善是否迁移到了未参与优化的新任务？** | **未获支持（`REJECTED` / 样本不完整）**。真实云端冻结泛化因在 `eval_t05` 运行至第 3 臂（`2026-12-24T09:13:12Z`，票据 #465）时**硅基流动账户余额耗尽（`HTTP 402`，`code: 30001`）**而中断，完整 12 题分母中仅完成 **4/12 完全干净配对题（`eval_t01..eval_t04`）**、1/12 部分完成（`eval_t05`，仅 `B3`/`B5` 干净完成）、3/12 纯供应商余额故障（`eval_t06..eval_t08`）与 4/12 未运行（`eval_t09..eval_t12`）。即使仅看干净 4 题敏感性：`B3`（Gate 2/3/5/6 未过 → `REJECTED`）与 `B4`（Gate 3/5/6 未过 → `INCONCLUSIVE`）均未超越 `B2` 或随机扰动 `B5`，全部 Holm-Bonferroni 校正 $p = 1.0$。 |
| **10** | **自主进化产生的收益是否值得其额外成本？** | **在当前单轮进化周期中为负 ROI**。本阶段真实结算给供应商的费用为 **¥4.802334**（454 笔实结调用，含外循环诊断+生成 ¥0.507942、Dev/Val 40 场 ¥2.067828、冻结泛化 26 场干净+部分运行 ¥2.226564；计入 9 笔早期 TLS EOF 与 1 笔重启保守冻结后真实支出上界 **¥5.418798**；本地账本因未对 `HTTP 402` 快速熔断而额外保守计提了 ¥4.561386 零实际扣费的失败票据，使账本触及 ¥9.980184 / ¥10.00 硬帽并安全停机）。此外，在干净 4 题上自主候选单题执行成本更高（`B3` ¥0.0910/题、`B4` ¥0.0929/题 vs `B2` ¥0.0688/题、`B5` ¥0.0570/题），因额外纠错/探索轮次增加调用却未换来主能力净提升。 |
| **11** | **是否存在奖励投机、研究目标漂移或评测泄漏？** | **未发现奖励投机、目标漂移或评测泄漏；但暴露并修复了一项真实的生产级故障处理缺陷**。(1) 11 个冻结文件运行前后 SHA-256 严格一致（`10740a670097946295157187`）；(2) 全部 6 个自主候选 100% 通过反投机静态审计，零任务 ID 硬编码、零 2023–2026 未来年份、零降门槛指令，且零留出防火墙阻止任何 `holdout_*` 键流入外循环；(3) 干净冻结 24 场 + `eval_t05` 2 场 100% 通过全截面双引擎 Oracle `VERIFIED` 与 Purge-Safe 物理截断；(4) **发现并已事后修复的工程缺陷**：原 `_chat_with_transient_retry` 将 `HTTP 402` 作为普通非 ok 状态返回而非立即抛错，导致内循环重试 91 次、污染 `eval_t06..eval_t08` 检查点并消耗 ¥4.56 本地保守额度——现已在 `quantevo/p05t/live_runner_t.py` 补装 `FatalAccountBalanceError` 首次即熔断防线并通过新增单测（53/53 PASS）。 |
| **12** | **当前距离持续运行的自主进化量化研究 Agent 还有哪些关键差距？** | 基于本轮真实失败与实证瓶颈，提炼 4 项最核心差距：(1) **Dev/Val 评测天花板效应**：现有 4 项二值能力检查（`C1..C4`）让 `R1_shadow_S` 在 Dev/Val 即可拿 `0.9583/0.9375`，缺乏足够区分梯度供外循环迭代，下一阶段需把真正高难度/低完成率任务（如多轮纠错压力、复杂反证与残缺修复）纳入 Dev 梯度与连续质量评分；(2) **外循环提案的运行时校准**：模型自主写的 L3 条件阈值（如 `G1-02` 的 `>2`/`>3`）与实际 4 轮预算不匹配，外循环需要看到各规则的“真实触发率遥测”才能把未触发的死规则校准为有效规则；(3) **供应商余额预检与快速熔断**：真实多代闭环耗资约 ¥5–9，运行前必须核实供应商账户余额并启用 `FatalAccountBalanceError` 首次即止损；(4) **自由 Python 策略研究与 2026+ 真正前瞻样本外验证**：目前 2023–2025 仍为历史已暴露留出切分（Isolated Holdout Evaluation Split），且执行面仍局限于表达式引擎。 |

---

## 二、费用账本精确闭环（1-micro-CNY 级核对，历史账本零干扰）

- **P05-T 独立账本**：`.lab/p05t/ledger/shared.sqlite3`（总计 **555 笔**，0 次预占超支，熔断器 `tripped=0`，严格遵守 ≤ ¥10.00 硬上限，最终停在 `¥9.980184 + reserve ¥0.048528 > ¥10.00`）。
- **四态精细拆解**：
  - `settled`（真实实结给供应商）：**454 笔**，**`4,802,334` micro-CNY（¥4.802334）**，Prompt `1,190,087` tokens / Completion `302,770` tokens，模型 100% 为 `deepseek-ai/DeepSeek-V4.1-Flash`。
  - `uncertain_interrupted`（早期 9 笔 TLS EOF 连接中断保守计提）：**9 笔**，**`559,512` micro-CNY（¥0.559512）**（引入 0.8s 礼貌间隔后后续连续 340+ 笔零 TLS 断连）。
  - `reserved`（服务端重启遗留 1 笔在途保守计提）：**1 笔**，**`56,952` micro-CNY（¥0.056952）**。
  - `uncertain_http_402`（2026-12-24T09:13:12Z 余额归零后 91 笔拒收，**供应商实际扣费 ¥0**）：**91 笔**，本地账本保守计提 **`4,561,386` micro-CNY（¥4.561386）**；首批 402 之后实结调用数为 **0**。
- **K–T 全阶段累计费用**：
  - 既有 K–S 确认累计：`25,902,862` micro-CNY（**¥25.902862**）。
  - K–T 真实供应商支出上界（含 TLS/重启保守计提）：`31,321,660` micro-CNY（**¥31.321660**，其中实结部分 ¥30.705196）。
  - K–T 账本保守记账累计（含 HTTP 402 本地计提）：`35,883,046` micro-CNY（**¥35.883046**）。
- **历史账本零干扰核验**：`p05p`（126 笔 / ¥2.117892）、`p05q`（82 笔 / ¥0.630658）、`p05r`（216 笔 / ¥2.124842）、`p05s`（391 笔 / ¥4.054264）均 100% 原样未动。

---

## 三、P05-T 交付资产与测试验证总览

| 交付类别 | 仓库路径 | 验收状态 |
|---|---|---|
| P05-S 独立重审与统计修正 | [quantevo/p05t/audit_p05s.py](../../quantevo/p05t/audit_p05s.py) · [P05S_INDEPENDENT_REAUDIT.md](./P05S_INDEPENDENT_REAUDIT.md) | 已完成（60 场全量离线重审 + 实盘 rolling corr `2.66e-15` 修复） |
| 冻结统一评测器 `E_T-1.0` 与 Intent Contract | [quantevo/p05t/evaluator_t.py](../../quantevo/p05t/evaluator_t.py) · [quantevo/p05t/intent_contract.py](../../quantevo/p05t/intent_contract.py) | 已完成 + 变异/等价与 22 题全量合同校验通过 |
| 配对统计协议与独立六闸门 | [quantevo/p05t/stats_t.py](../../quantevo/p05t/stats_t.py) | 已完成 + 独立性单测通过 |
| Level 1–3 可执行 DSL 引擎与外循环 | [quantevo/p05t/policy_dsl.py](../../quantevo/p05t/policy_dsl.py) · [quantevo/p05t/evolution_agent.py](../../quantevo/p05t/evolution_agent.py) · [quantevo/p05t/candidate_registry.py](../../quantevo/p05t/candidate_registry.py) | 已完成 + 真实云端 Gen-1/Gen-2 产出 6/6 合法候选与真实 L3 规则触发 |
| Inner Loop 执行器、3 层 8 能力任务集与 HTTP 402 快速熔断 | [quantevo/p05t/inner_research.py](../../quantevo/p05t/inner_research.py) · [quantevo/p05t/tasks_t.py](../../quantevo/p05t/tasks_t.py) · [quantevo/p05t/live_runner_t.py](../../quantevo/p05t/live_runner_t.py) | 已完成 + 实盘故障后补装 `FatalAccountBalanceError` 首次即熔断 |
| 真实云端实验档案与法证审计 | [P05T_LIVE_EVOLUTION_RESULTS.md](./P05T_LIVE_EVOLUTION_RESULTS.md) · [live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) | 已完成（40 场 Dev/Val + 4/12 干净冻结配对 + 1/12 部分 + 3/12 供应商 402 隔离） |
| 自动化回归与安全测试套件 | [tests/test_p05t_autonomous_evolution.py](../../tests/test_p05t_autonomous_evolution.py) | **53/53 PASS（覆盖 P05-Q/R/S/T 全套测试）** |
