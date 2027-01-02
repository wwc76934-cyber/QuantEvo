# QuantEvo P05-T 阶段终审报告：P05-S 独立重审、真实自主 Harness 进化外循环与完整 $N=12$ 泛化实证

**开发分支**：`codex/p05t-autonomous-harness-evolution`（基于 P05-S 提交 `e3e98df7ac01e2a5477beba4a07e6f64c4a1f15f`）  
**评测器与冻结面**：`E_T-1.0`（运行前后 11 个冻结文件 `immutable_surface_sha256 = 10740a670097946295157187` 严格一致，零篡改）  
**固定基础模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`temperature=0.4`，两段累计 **733/733 笔实结调用 100% 观测一致**）  
**实验完整度**：**100% 完成**（Stage 1 Gen-0 Dev 6 场 + Stage 2 Gen-1 18 场 + Stage 3 Gen-2 16 场 + **Stage 4 完整 $N=12$ 冻结泛化 × 6 臂 = 72 场**，合计 112 场干净研究运行）  
**最终晋级裁决**：**完整 12 题官方裁决 `REJECTED`；剔除全臂共享语法冲突题 `eval_t12` 后 $N=11$ 敏感性裁决 `INCONCLUSIVE`——不晋级任何自主候选，`H0` 生产版本与 `R1_shadow_S` 均保持冻结**

**核心报告与机器可读审计资产**：
- [P05-T 真实云端自主进化与完整 N=12 法证审计全记录](./P05T_LIVE_EVOLUTION_RESULTS.md)
- [P05-S 独立验收与统计修正报告](./P05S_INDEPENDENT_REAUDIT.md)
- [P05-T 自主进化架构、DSL 边界与实验预注册](./P05T_ARCHITECTURE_AND_PREREGISTRATION.md)
- 机器可读资产：[live_p05t_standard_results.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_results.json) · [live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) · [lineage_graph.json](../../experiments/p05t/live_cloud_standard/candidates/lineage_graph.json) · [p05s_independent_reaudit.json](../../experiments/p05t/p05s_independent_reaudit.json)

---

## 一、首页直答：12 项核心研究问题真实实证结论（完整 $N=12$ / 72 场）

| # | 核心问题 | 基于 P05-T 完整 $N=12$ 真实云端实测与法证审计的诚实直接回答 |
|---|---|---|
| **1** | **P05-S 的研究结论经过重新核查后还剩下多少？** | 经 `E_T-1.0` 语义重审与严格配对统计修正后：**P05-S 的“影子晋级”结论正式撤销**。剩余经受住全部检验的仅有 3 项：(1) 因子 A 相对同预算 `A1` 的留出期换手降幅经 15 项 Holm-Bonferroni 校正后仍显著（`A3AB vs A1` $p_{\text{holm}}=0.0147$、`A3A vs A1` $p_{\text{holm}}=0.0273$），且剔除换手主题（`s08/s12`）与语义受损题（`s03/s09`）后仍稳健；(2) AST 复杂度压缩（主效应 `-5.38` 节点）与全组最低费用/耗时（`A3A` ¥0.7189）；(3) P0 Fix #1/#2 工程可靠性。**未通过重审的部分**：60 场提交中仅 47/60（78.3%）匹配主研究意图（10 场 `METHOD_MISMATCH`、3 场 `VALID_ALTERNATIVE_HYPOTHESIS`，误放率 21.7%），原探索预检误拒 6/10 合法公式；`A3A vs A2` 费后收益 5 胜 1 平 6 负，剔除 `eval_s12` 后均值由 `+0.79%/yr` 翻负至 **`-0.006%/yr`**；配对正收益精确 McNemar 检验 `A3AB vs A1` 为 **$p=0.0625$**；Gate 5/6 原重复引用 Gate 3/4。`A3A_ParsimonyCost` 仅作为 `HUMAN_ENGINEERED` 对照父版本 `R1_shadow_S (B2)` 保留。 |
| **2** | **此前的 RSI 实际完成了哪些能力，缺少哪些能力？** | **此前已完成**：双引擎全截面 Oracle、物理截断 Purge-Safe V2 回测、原子 SQLite 预算账本、结构化声明与严格布尔复核、共享初始节点受控配对协议、人工预写候选 2×2 析因验证。**此前缺失且本阶段已真实跑通**：(1) 运行时由系统内部 `EvolutionAgent` 读取脱敏轨迹自主诊断缺陷并合成 `MODEL_GENERATED` / `MODEL_REVISED` 候选；(2) 通用 AST/时间端点 `Research Intent Contract`；(3) Level 3 零 `exec/eval` 声明式可执行策略引擎（6 大 Hook）；(4) 严格谱系追踪、自动回滚与等规模随机扰动对照 `B5`；(5) 覆盖 8 大能力类别（含不可验证诚实拒答、残缺因子修复、风格伪 Alpha 剥离、证据冲突决策）的完整 12 题冻结泛化评测。 |
| **3** | **本次是否真正由 QuantEvo 内部 Agent 自主提出改进方案？** | **是，完全真实运行并留存全部原始生成响应与结构化 diff**。在方案 B（`standard`，真实支出硬上限 ¥10.00）授权下，内部 `EvolutionAgent`（固定 `DeepSeek-V4.1-Flash`）在 Gen-1 与 Gen-2 独立完成零留出诊断与候选合成，共产出 **6 个通过全部静态/反投机/沙箱校验的自主候选（0 拒收）**：5 个 `MODEL_GENERATED` 与 1 个真实经静态错误反馈自我修复的 `MODEL_REVISED`（`G1-03-complexity_hard_gate_and_error_r-rev1`），无任何人工预写或运行时硬编码策略冒充。 |
| **4** | **Agent 自己发现了哪些开发者没有直接指定的问题？** | `EvolutionAgent` 在不预设缺陷的前提下自主识别了 5 类根因缺陷（D1–D5）并**诚实列出 4 项 Harness 无法解决的非 Harness 瓶颈**：(1) 从父版本配置中主动发现 `memory_retrieval_k=0` 导致跨轮失败记忆关闭；(2) 定位历史探索中 `ast_depth=9–12` 超出软约束却缺乏运行时拦截/重写；(3) 识别出 `error_recovery_policy` 规则为空导致语法拒绝耗尽重试（并在 Gen-2 中精准引用 `G1-01` 在 `dev_t01/dev_t02` 因全角逗号与 `rank` 非最外层导致的 8 次真实语法拒收）；(4) 发现 `include_intent_checklist_reminder=false` 与 `countertest` 同质化；(5) 诚实指出基础模型金融先验天花板、底层短周期 Alpha 本身微弱、交易成本参数设定与样本统计功效属于非 Harness 瓶颈。 |
| **5** | **Agent 自主修改了哪些 Prompt、Skill、上下文或运行策略？** | 6 个自主候选均同时覆盖 Level 1（Prompt 槽位）、Level 2（结构化运行参数）与 Level 3（可执行 DSL 策略）：如 `G1-02`（`B3`）开启 `memory_retrieval_k=3`、`trajectory_compression_mode="top_and_failures"`、`context_sort_by="excess_1x"`、`explore_exploit_ratio=0.35` 并新增 `research_memory_policy` 与 `experiment_planning_policy`；`G2-01`（`B4`）开启 `include_intent_checklist_reminder=true` 并编写 5 条按 `syntax/semantics/novelty/failed_ast_depth/has_outermost_violation` 分流的 `error_recovery_policy` 与 3 条 `experiment_planning_policy` 规则；`G1-03` 压低 `ast_soft_depth_cap=5` 并新增 8 条错误恢复/复杂度简化规则；`G1-01`/`G2-03` 收紧换手预警至 `12.0` 并增加低换手分支与理性停机规则。 |
| **6** | **是否出现可执行的非 Prompt 类型改进？** | **是，且在完整 72 场冻结泛化实盘中被高频真实触发并产生可观测机理效应**。全部 6 个自主候选均含 `has_non_prompt_executable_change=True` 的 Level 2/3 修改。全量 `policy_hook_trace` 审计证实：**`B4`（`G2-01`）的自主 Level 3 规则在 11/12 道冻结题中真实触发 54 次**（`r4_deep_ast_simplify` ×18、`r1_high_turnover_guard` ×14、`r3_novelty_pivot` ×12、`r2_complexity_guard` ×9、`r3_rejection_pressure` ×1），直接带来全 6 臂最高拒收后恢复率（`13/17 = 76.5%` vs `B2 7/13 = 53.8%`）并在 `eval_t10` 残缺因子修复题上救回 `B2` 崩溃的 `neutral/rank` 最外层语法失败（`1.00 vs 0.00`）。同时也揭示了真实缺陷：`B3`（`G1-02`）的条件阈值过高（`>2/>3`），在 12 题中仅触发 1 次条件规则，其效应主要来自 Level 2 失败记忆检索与 `excess_1x` 排序。 |
| **7** | **自主候选是否优于人工设计的父版本？** | **均值层面两代自主候选均高于人工父版本，但未跨过严格统计显著性与 LOTO 稳健性门槛，正式裁决不予晋级**。在完整 $N=12$（8 大能力类别）上，主能力均值排序为：**`B4_AutonomousR3 = 0.8750`（11/12 验收）> `B5_MatchedRandomMutation = 0.8542`（11/12）> `B3_AutonomousR2 = 0.8333`（10/12）> `B2_HumanEngineeredR1 = 0.8125`（10/12）= `B0_FrozenQ0 = 0.8125`（11/12）> `B1_IndependentMultistart = 0.7292`（11/12）**。但配对深度核查表明：`B4 vs B2` 的 `+0.0625` 全部由单题 `eval_t10` 驱动（`1 胜 10 平 1 负`，`wilcox_p = 1.0000`，`LOTO_min = -0.0227` 符号不稳定）；`B3 vs B2` 为 `2 胜 7 平 3 负`（`wilcox_p = 1.0000`）且主能力落后于随机扰动 `B5`。仅在次级金融指标上，`B3` 取得全 6 臂最高留出 `full_IC`（`+0.00594` vs `B2 +0.00100`，`7 胜 1 平 1 负`，`wilcox_p = 0.0156`，`p_holm = 0.156`）与最低换手（`12.45x`），但不足以推翻主能力 Gate 3/5/6 裁决。 |
| **8** | **是否存在真实的跨代能力提升？** | **否。本次未发生真实 `CROSS_GENERATION_RSI`**。因父版本 `R1_shadow_S` 在 Dev（`0.9583`）与 Val（`0.9375`）已接近天花板，Gen-1 与 Gen-2 候选均未跨过 Dev/Val 选拔门槛（`best <= parent`），系统诚实执行 **6 次自动回滚**（`R2=None, R3=None`），Gen-2 严格归类为 `FAILURE_REVISION_RETRY`。在冻结 12 题上 `B4` 相对 `B3` 虽高 `+0.0417`（`0.8750 vs 0.8333`，`2 胜 9 平 1 负`，`wilcox_p = 0.7500`），但留出 `full_IC` 反落后于 `B3`（`+0.00178 vs +0.00594`，`2 胜 8 负`），不存在跨代单调跃升。 |
| **9** | **改善是否迁移到了未参与优化的新任务？** | **部分维度出现真实正向迁移信号，但未满足六闸门完整晋级标准**。完整 $N=12$（8 能力类别）迁移结果：(1) **`B4` 相对同预算独立探索 `B1` 的主能力增益通过 Gate 4**：`+0.1458`（`7 胜 5 平 0 负`，精确 `wilcox_p = 0.0156`，3 检验晋级族 `p_holm = 0.046875 < 0.05`，LOTO 稳定 `+0.1364`；但在全 12 对 FWER 族下校正为 `0.1875`），且 7/8（87.5%）类别非负、在 6 题 `B5` 归因中通过 Gate 6（`0.8750 > 0.8542`）；(2) **`B3` 相对 `B1` 的留出 `full_IC` 增益通过全 12 对 Holm-Bonferroni 显著性检验**：`+0.00655`（`9 胜 1 平 0 负`，`p_holm = 0.046872 < 0.05`，LOTO 稳定 `+0.00543`），且留出 `1x` 改善 `+4.41%/yr`（`8 胜 1 平 1 负`，`wilcox_p = 0.0195`）、换手降 `-6.68x`（`wilcox_p = 0.0117`）；(3) **但全部 6/6 臂均在 `eval_t12` 失败**（`raw amount / hfq price range` 复权口径不匹配），且 `B3`/`B4` 相对 `B2` 主能力均未通过 Gate 3 & Gate 5，因此正式裁决为 **`REJECTED`**（剔除 `eval_t12` 后 $N=11$ 为 **`INCONCLUSIVE`**）。 |
| **10** | **自主进化产生的收益是否值得其额外成本？** | **在当前单轮进化周期中总体性价比尚不占优**。P05-T 两段合计真实实结费用 **¥7.667942**（733 笔调用，含外循环诊断+合成 ¥0.507942、Dev/Val 40 场 ¥2.067828、冻结泛化 72 场与共享初始节点 ¥5.092172；计入 15 笔 TLS EOF 与 1 笔重启保守冻结后真实供应商支出上界 **¥8.617322 ≤ ¥10.00 授权额度**）。在 12 题冻结评测中，单臂总费用：`B2` ¥0.6939（¥0.0694/验收）、`B5` ¥0.6948（**¥0.0632/验收，全组性价比最高**），均低于 `B3`（¥0.8259 / ¥0.0826/验收）与 `B4`（¥0.8664 / ¥0.0788/验收）；但按单位有效实验计，`B4`（¥0.0289/exp）略优于 `B2`（¥0.0302/exp）。 |
| **11** | **是否存在奖励投机、研究目标漂移或评测泄漏？** | **未发现奖励投机、目标漂移或评测泄漏；实盘暴露并定位了 2 项真实工程/契约缺陷**。(1) 11 个冻结文件运行前后 SHA-256 严格一致（`10740a670097946295157187`），`production_h0_modified = False`；(2) 6/6 自主候选 100% 通过反投机静态审计，零任务 ID 硬编码、零未来年份、零降门槛指令，零留出防火墙阻止任何 `holdout_*` 键流入外循环；(3) 全部 59 场进入留出评估的金融运行 100% 通过全截面双引擎 Oracle `VERIFIED` 与 Purge-Safe 物理截断；(4) 实盘暴露 2 项真实缺陷并已记录/修复：其一为第 1 段遇 `HTTP 402` 未立即熔断（已补装 `FatalAccountBalanceError` 并通过 53/53 单测）；其二为 `eval_t12` 的 `raw amount / hfq price range` 复权口径限制导致 6/6 臂均未能绕过（诚实保留在正式 12 题分母中，严禁事后改题）。 |
| **12** | **当前距离持续运行的自主进化量化研究 Agent 还有哪些关键差距？** | 基于完整 $N=12$ 实证，提炼 4 项最核心下一阶段突破点：(1) **消除 Dev/Val 天花板**：当前 `R1_shadow_S` 在 Dev/Val 已达 `0.9583/0.9375`，需在 Dev 集引入更高区分度任务与连续质量指标，让外循环能够真正选出跨代父版本 `R2`；(2) **向外循环反馈 L3 规则触发遥测**：`G1-02`（`B3`）条件规则在 12 题仅触发 1 次，若将规则触发率回传给 `EvolutionAgent`，模型可自动校准死规则阈值，结合 `B3` 的强 IC 记忆能力与 `B4` 的强语法恢复能力；(3) **打通自由 Python 因子/组合研究沙箱与无量纲算子引导**：解除纯表达式在跨口径流动性因子（如 `eval_t12`）与组合优化上的表达瓶颈；(4) **2026+ 真正前瞻样本外验证与多种子重复实验**：2023–2025 仍属历史已暴露留出切分（Isolated Holdout Evaluation Split），且随机扰动 `B5` 取得 `0.8542` 证明单种子高方差下必须做多种子复现才能确认真实进化增益。 |

---

## 二、两段合并 SQLite 费用账本精确闭环（1-micro-CNY 级，历史账本零干扰）

| 账本文件 | 状态 | 笔数 | 实结金额（CNY） | TLS/重启保守计提 | HTTP 402 零扣费计提 | 真实支出上界（CNY） | 超支 |
|---|---|---:|---:|---:|---:|---:|---:|
| Part 1：`.lab/p05t/ledger/shared.sqlite3`（原样未动） | Stage 1–3 + 冻结前 4.3 题（遇 402 停机） | 555 | ¥4.802334 (454 笔) | ¥0.616464 (10 笔) | ¥4.561386 (91 笔) | **¥5.418798** | 0 |
| Part 2：`.lab/p05t/ledger/resume_part2.sqlite3`（充值后续跑，帽 ¥4.58） | 续跑 `eval_t05` 余 4 臂 + `eval_t06..eval_t12` | 285 | ¥2.865608 (279 笔) | ¥0.332916 (6 笔) | ¥0.000000 (0 笔) | **¥3.198524** | 0 |
| **P05-T 两段合计** | **全部 112 场干净运行完成** | **840** | **¥7.667942 (733 笔)** | **¥0.949380 (16 笔)** | **¥4.561386 (91 笔)** | **¥8.617322 ≤ ¥10.00** | **0** |

- **Token 与模型一致性**：实结 733 笔共消耗 Prompt `1,891,739` tokens / Completion `485,558` tokens，100% 观测模型为 `deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`）。
- **K–T 全阶段累计费用**：既有 K–S 确认 `25,902,862` micro-CNY（¥25.902862）+ P05-T 真实供应商支出上界 `8,617,322` = **`34,520,184` micro-CNY（¥34.520184）**（按确认实结口径为 **`¥33.570804`**）。
- **历史账本零干扰核验**：`p05p`（126 笔 / ¥2.117892）、`p05q`（82 笔 / ¥0.630658）、`p05r`（216 笔 / ¥2.124842）、`p05s`（391 笔 / ¥4.054264）逐微元保持原样；第 1 段 26 份受 `HTTP 402` 污染检查点完整归档于 [archived_http402_infra_part1](../../experiments/p05t/live_cloud_standard/archived_http402_infra_part1/archive_manifest.json)。

---

## 三、P05-T 完整交付资产总览

| 交付类别 | 仓库路径 | 验收状态 |
|---|---|---|
| P05-S 独立重审与统计修正 | [quantevo/p05t/audit_p05s.py](../../quantevo/p05t/audit_p05s.py) · [P05S_INDEPENDENT_REAUDIT.md](./P05S_INDEPENDENT_REAUDIT.md) | 已完成（60 场全量离线重审 + rolling corr `2.66e-15` 修复） |
| 冻结评测器 `E_T-1.0` 与 Intent Contract | [quantevo/p05t/evaluator_t.py](../../quantevo/p05t/evaluator_t.py) · [quantevo/p05t/intent_contract.py](../../quantevo/p05t/intent_contract.py) | 已完成 + 变异/等价与 22 题合同校验通过 |
| 配对统计协议与独立六闸门 | [quantevo/p05t/stats_t.py](../../quantevo/p05t/stats_t.py) | 已完成 + 独立性单测通过 |
| Level 1–3 可执行 DSL 引擎与外循环 | [quantevo/p05t/policy_dsl.py](../../quantevo/p05t/policy_dsl.py) · [quantevo/p05t/evolution_agent.py](../../quantevo/p05t/evolution_agent.py) · [quantevo/p05t/candidate_registry.py](../../quantevo/p05t/candidate_registry.py) | 已完成（Gen-1/Gen-2 6/6 合法自主候选 + 54 次 `B4` 冻结实盘 L3 触发） |
| Inner Loop、3 层 8 能力任务集与续跑保护 | [quantevo/p05t/inner_research.py](../../quantevo/p05t/inner_research.py) · [quantevo/p05t/tasks_t.py](../../quantevo/p05t/tasks_t.py) · [quantevo/p05t/live_runner_t.py](../../quantevo/p05t/live_runner_t.py) | 已完成（含 `FatalAccountBalanceError` 与 `no_valid_nodes` 完整性元数据修复） |
| 完整 $N=12$ 真实实验档案与法证汇总 | [P05T_LIVE_EVOLUTION_RESULTS.md](./P05T_LIVE_EVOLUTION_RESULTS.md) · [live_p05t_standard_results.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_results.json) · [live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) | 已完成（40 场 Dev/Val + 72 场完整冻结泛化 + 两段账本闭环） |
| 自动化回归与安全测试套件 | [tests/test_p05t_autonomous_evolution.py](../../tests/test_p05t_autonomous_evolution.py) | **53/53 PASS（覆盖 P05-Q/R/S/T 全套测试）** |
