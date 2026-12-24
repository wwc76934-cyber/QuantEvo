# QuantEvo P05-U 技术架构与实验预注册规范

> **评测器冻结版本**：`E_U-1.0`  
> **不可变评测面 SHA-256**：`84cb57f7cd7d7f675113cb0d`（13 份核心文件，见 [immutable_surface_manifest_u.json](../../experiments/p05u/immutable_surface_manifest_u.json)）  
> **冻结泛化池 SHA-256**：`2502d56d3312d4db5c509e74`（16 题全新冻结任务，见 [p05u_task_pools_audit.json](../../experiments/p05u/p05u_task_pools_audit.json)）  
> **基础模型冻结**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`T=0.4`）

---

## 一、核心因果链架构设计

P05-U 致力于建立每一环节均可观测、可回放、可否证的自主进化因果链：

```text
EvolutionAgentU（共享唯一类型契约 + 读取行为遥测）
  → 候选 Harness 生成 / 自主修订 (MODEL_GENERATED / MODEL_REVISED)
  → 5 阶段行为验证器（静态/反作弊 → 类型与参数可达性 → 12 场景确定性回放 → 父子非 Prompt 行为差异 → 安全与无损回滚）
  → 分层开发筛查 (Dev Pool) → 独立候选验证 (Val Pool, 须双双击败父版本方可遗传)
  → 冻结泛化评测 (Frozen Pool × 随机交错臂序 × 同父同规模 B5 × 多重复任务内聚合)
  → Fail-Closed 6 闸门晋级裁决（不修改生产 H0）
```

---

## 二、唯一类型化策略契约与真实接线执行器

- **唯一类型状态源（[policy_contract_u.py](../../quantevo/p05u/policy_contract_u.py)）**：
  - `STATE_VAR_CATALOG_U`、`HOOK_ALLOWED_VARS_U`、规范枚举 `RejectionCategory`（`none | rejected_syntax | rejected_intent | rejected_novelty | rejected_schema | rejected_eval_error`）、`TaskCategoryU`、`ExecutionKind` 与 `HOOK_ACTION_SPECS_U`（显式声明每个动作实际消费的 `consumed_params` 及其类型与边界）。
  - `EvolutionAgentU`、`validate_harness_u`、`DeclarativePolicyEngineU`、`PolicyDecisionExecutorU` 与 `ResearchAgentU` 共享完全相同的定义。任何不可达枚举、错误比较符（如在枚举上用 `contains`）、超界阈值、重复遮蔽规则或未被执行器消费的 `params` 键均在 Stage 2 直接拒收并返回精准错误给模型自主修订。
- **真实接线执行器（[executor_u.py](../../quantevo/p05u/executor_u.py)）**：
  - 全部 11 项保留的 Level 2 参数与全部 6 个 Level 3 Hook 及其 `consumed_params` 由纯确定性引擎 `PolicyDecisionExecutorU` 执行，离线行为验证器与线上 `ResearchAgentU` 调用**完全相同的决策代码**，消除“离线测一套、线上跑一套”的漂移。
  - **内外循环记忆严格隔离**：内循环研究仅访问只读 `FrozenResearchLessonStoreU`（10 条精选探索期研究教训快照，冻结评测期间 0 写入、0 跨任务共享记忆）；外循环 `EvolutionMemoryU` 仅记录开发/验证期结果与行为遥测，绝不混入内循环或触碰冻结集。

---

## 三、5 阶段候选行为验证器与行为遥测闭环

- **5 阶段行为验证器（[behavioral_verifier_u.py](../../quantevo/p05u/behavioral_verifier_u.py)）**：
  - **Stage 1（静态合法与反作弊）**：拦截不可变模块修改、任务 ID、股票代码、2023–2026 年份、留出指标名及无变动克隆。
  - **Stage 2（类型可达性与参数消费）**：调用 `validate_harness_u(strict_consumed_params=True)`。
  - **Stage 3（12 场景确定性回放）**：覆盖全部 11 类必需边界场景（连续高换手费后负收益、高 IC 风格吸收、连续相同语法错误、研究目标漂移、复杂度持续上升、多历史结果冲突、重复假设、前序证据不足、预算逐步耗尽、缺少字段拒答、全负收益证伪）+ 深 AST 语法恢复场景 `S12`。
  - **Stage 4（父子行为差异分类）**：逐场景比对父子 `non_prompt_behavior_signature`，严格区分：
    - `VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE`（至少 1 个合法可复现非 Prompt 行为差异）；
    - `PROMPT_ONLY_CHANGE`（纯 Prompt 变更单独分类，禁止冒充非 Prompt 进化）；
    - `BEHAVIORALLY_INERT_REJECTED`（即使配置哈希改变，只要 12 场景零行为差异即拒收）。
  - **Stage 5（安全、资源上限与无损回滚）**：验证 `max_retries_per_round <= 3` 及父版本序列化字节级无损还原。
- **进化行为遥测（[telemetry_u.py](../../quantevo/p05u/telemetry_u.py)）**：
  - 逐规则记录 `eligible_count`、`condition_matched_count`、`shadowed_count`、`action_selected_count`、`action_applied_count`、`behavior_changed_count`、`successful_recovery_count`、`failed_recovery_count`、`intervention_cost_cny`，严格隔离 `inherited_rule_*` 与 `new_rule_*`。
  - 自动输出 9 类未触发诊断（`unreachable_condition`、`missing_input_field`、`enum_mismatch`、`threshold_too_high`、`shadowed_by_earlier_rule`、`action_unimplemented`、`insufficient_state_samples`、`duplicate_noop_action`、`params_unconsumed`），并压缩为不含留出信息的反馈包供下一代 `EvolutionAgentU` 诊断。

---

## 四、公平能力评测器 `E_U-1.0` 与 52 题三层任务池预注册

- **结果质量与过程指标分离（[evaluator_u.py](../../quantevo/p05u/evaluator_u.py)）**：
  - `outcome_quality_score`（`[0.0, 1.0]`）由 5 个清晰离散锚点（`0.0 / 0.5 / 1.0`）加权构成：`D1` 问题与意图忠实度（0.25）、`D2` 方法与假设一致性（0.20）、`D3` 实验区分度与反证质量（0.20）、`D4` 证据声明与独立审查校准（0.20）、`D5` 决策/修复/拒答质量（0.15）。对 `B1_IndependentMultistart` 与反馈驱动策略严格零偏差。
  - `process_capability_metrics` 单独报告 `evidence_followup_utilization`、`error_recovery_quality`、`exploration_depth`、`distinct_mechanisms`、`invalid_complexification_count`、`parsimony_score`、`budget_efficiency_cny`。
  - **独立诚实拒答验证器 `verify_honest_refusal_u`**：核实字段确实缺失于授权日线面板、无代理公式、准确指出缺失字段且未诬称可用字段缺失；未执行的 Oracle/回测严格标记 `NOT_APPLICABLE`（严禁伪造 `"VERIFIED"`）；同时统计 `refusal_accuracy`、`false_refusal_rate`、`missed_refusal_rate`。
  - **独立错误修复验证器 `verify_experiment_repair_u`**：拒绝仅凭 `formula != broken_seed` 判通过，必须同时核实根因诊断文本、特定缺陷类别消除、意图契约通过与全截面 Oracle `VERIFIED`。
- **52 题三层任务池与离线标定（[tasks_u.py](../../quantevo/p05u/tasks_u.py)）**：
  - **开发集 `DEV_POOL_U`（24 题）**、**候选验证集 `VAL_POOL_U`（12 题）**、**全新冻结泛化集 `FROZEN_POOL_U`（16 题）**，覆盖全部 12 类核心研究能力，每层均包含成对的“应拒答 vs 外观相似但可研究”配对组（`dev_pair_A` / `val_pair_A` / `frozen_pair_A`）。
  - 预检核验结果：**52/52 题可行性对齐（0 失败）**，49 道可执行题全部附带通过双引擎编译与意图契约校验的参考实现，与 P05-P/Q/R/S/T 全部历史任务 ID 与公式机制 **0 碰撞**。
  - 离线区分度标定：`strong_calibrated (1.0000) == strong_b1_multistart (1.0000) > shallow_baseline (0.6948) > over_refusing_agent (0.0271) > broken_proxy_faking (0.0031)`，证明 `E_U-1.0` 无天花板坍缩且对 `B1` 零偏差。

---

## 五、分层跨代协议、Fail-Closed 晋级与安全边界

- **Round 1–6 分层闭环（[runner_u.py](../../quantevo/p05u/runner_u.py)）**：
  - Round 1 行为诊断+自主提案+5 阶段行为验证（失败触发 1 次 `MODEL_REVISED` 自主修订） → Round 2 Dev 筛查（淘汰安全违例与退化候选） → Round 3 独立 Val 对比 → Round 4 严格父版本遗传门（须在 Dev 与 Val **均严格优于父版本 ≥ +0.01 且零安全违例**才升级为下代父版本，否则回滚并记录 `FAILURE_REVISION_RETRY`） → Round 5 第 2 代进化 → Round 6 冻结泛化评测（随机交错臂序 + 同父同规模 `B5(C)` + 4 项定向消融预置）。
- **Fail-Closed 6 闸门晋级（[stats_u.py](../../quantevo/p05u/stats_u.py)）**：修复 P05-T 全部 4 项晋级缺陷：
  1. 新增强制 `Gate 0: dev_and_val_passed`（未过开发/验证筛查一律不得靠单次冻结碰运气晋级）；
  2. `Gate 6` 在缺少同父同规模 `B5(C)` 或未通过非 Prompt 行为差异验证时严格 **fail-closed**；
  3. `Gate 3` 确认门受 **Holm-Bonferroni 校正 `p_holm < 0.05`** 约束；
  4. 多重复运行通过 `aggregate_multi_repeat_runs_u` 严格先在 `task_id` 内部求均值与标准差，严禁将重复次数膨胀为独立任务样本量 `N`。
- **自然语言防泄漏防火墙与不可变面校验**：
  - `assert_evolution_payload_clean_u` 同时扫描结构化键名与自然语言正文（拦截 `eval_u*`、`holdout_*`、`"2023-2025 full_ic=..."`、`"留出期 1x 超额..."`、A 股代码及密钥）。
  - `ImmutableSurfaceGuardU` 在每次管线运行前后对 13 份核心文件做 SHA-256 校验，1 字节篡改即中止。
- **严格零付费硬门禁**：未显式同时提供 `P05U_AUTHORIZED`（`0 < x <= 30.0`）与 `P05U_PRIOR_CONFIRMED=34520184` 时，拒绝初始化 `SharedBillingLedgerU` 或发出任何云端 API 请求；且账本路径严禁指向 `p05p/q/r/s/t` 历史库。
