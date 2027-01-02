# QuantEvo P05-T 独立行为审计与归因修正报告

> **审计对象**：P05-T 基线提交 `d7f6fdbca92a351a82beaa53c2ad5d3a0145a787` 下 `quantevo/p05t/` 源码、全部 6 个自主候选 JSON、`B5` 随机扰动及全部 72 场冻结集实验轨迹。  
> **审计脚本**：[quantevo/p05u/audit_p05t_behavior.py](../../quantevo/p05u/audit_p05t_behavior.py)  
> **机器可读原始证据**：[experiments/p05u/p05t_independent_behavioral_audit.json](../../experiments/p05u/p05t_independent_behavioral_audit.json)  
> **历史不可变声明**：本次审计未修改任何 P05-T 源码、历史实验日志或历史裁决结论，全部作为独立修正报告存档。

---

## 一、Level 2 运行参数实际生效审计矩阵（13 项全量核查）

审计结论：P05-T 声明的 13 个 Level 2 可进化参数中，**6 项（46.2%）完全未在执行器读取（`DEAD_NOOP`）**，**2 项（15.4%）以逻辑 OR 耦合导致无法独立开关**，**1 项（7.7%）实为纯 Prompt 文本开关却错计为非 Prompt 改动**，仅 **4 项（30.8%）**真正在 P05-T 运行时消费。

| # | 参数名 | 合法取值 | P05-T 审计状态 | P05-T 读取位置 | P05-T 实际执行效果 | P05-U 处置与新读取位置 |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `context_max_nodes` | `int [1..8]` | `WIRED` | `inner_research.py:256` | 截断上下文历史节点数 | **保留并真实接线**（`executor_u.py:_select_context_nodes`） |
| 2 | `context_sort_by` | `chronological\|full_ic\|excess_1x\|lowest_turnover` | `WIRED` | `inner_research.py:256` | 对历史节点排序后截断 | **保留并真实接线**（`executor_u.py:_select_context_nodes`） |
| 3 | `memory_retrieval_k` | `int [0..5]` | `WIRED_SHARED_OUTER_MEM` | `inner_research.py:225` | 曾直接读取可变外循环 `EvolutionMemory` | **修复隔离**：改为只读 `FrozenResearchLessonStoreU` |
| 4 | `trajectory_compression_mode` | `full\|compact\|top_and_failures` | **`DEAD_NOOP`** | 无（仅序列化与校验） | **对执行零影响** | **补齐接线**（`executor_u.py:_select_context_nodes & decide_round`） |
| 5 | `feedback_fields` | 8 项核心指标子集 | **`DEAD_NOOP`** | 无（`:264` 硬编码全部 6 项） | **对渲染指标零影响** | **补齐接线**（`executor_u.py:decide_round` 动态过滤） |
| 6 | `include_cost_drag_telemetry` | `bool` | **`COUPLED_OR_FLAG`** | `inner_research.py:277`（与 AST 做 `or`） | AST 为 True 时无法关闭 | **彻底解耦**（独立渲染成本拖累遥测表） |
| 7 | `include_ast_complexity_telemetry` | `bool` | **`COUPLED_OR_FLAG`** | `inner_research.py:277`（与成本做 `or`） | 成本为 True 时无法关闭 | **彻底解耦**（独立渲染 AST 复杂度遥测表） |
| 8 | `include_intent_checklist_reminder` | `bool` | **`PROMPT_TEXT_TOGGLE_MISCLASSIFIED`** | `inner_research.py:206` | 仅拼接静态中文 Prompt，却计入非 Prompt 改动 | **诚实迁回 Level 1 Prompt**（`Level1PromptSkillU`） |
| 9 | `max_retries_per_round` | `int [1..3]` | `WIRED` | `inner_research.py:302` | 控制每轮预检重试次数 | **保留并真实接线**（`executor_u.py:decide_round`） |
| 10 | `ast_soft_depth_cap` | `int [4..12]` | **`DEAD_NOOP`** | 无（`:136` 硬编码 `d > 6`） | **对状态与约束零影响** | **补齐接线**（驱动 `has_high_ast_node` 与深度软帽） |
| 11 | `turnover_warning_threshold` | `float [6.0..25.0]` | **`DEAD_NOOP`** | 无（`:113` 硬编码 `> 14.0`） | **对高换手计数与预警零影响** | **补齐接线**（驱动 `high_turnover_count` 与换手预警） |
| 12 | `explore_exploit_ratio` | `float [0.0..1.0]` | **`DEAD_NOOP`** | 无 | 单分支 LLM 轮询中无消费对象 | **移出可进化空间**（`PRUNED_FROM_EVOLVABLE_SURFACE`） |
| 13 | `early_stop_patience` | `int [1..4]` | **`DEAD_NOOP`** | 无 | **对早停状态零影响** | **补齐接线**（驱动 `patience_exhausted` 与止损门限） |

---

## 二、Level 3 策略可达性与真实执行矩阵（6 大 Hook 全量核查）

审计结论：P05-T 全部 6 个自主候选共含 **33 条规则**（2 条继承、31 条自主新增），其中 **3 条自主规则完全不可达**（枚举值错配），**24 条规则的 `params` 字典被执行器 0% 消费**。

| Level 3 Hook | P05-T 动作真实接线率 | P05-T `params` 消费 | P05-T 实际执行类别 | P05-U 真实接线升级 |
| :--- | :--- | :---: | :--- | :--- |
| `context_selection_policy` | 5/6（`compress_rejected_only` 未实现） | 否（0%） | 确定性数据路由（缺 1 动作） | **6/6 全接线** + 真实消费 `max_nodes` / `max_failures` |
| `experiment_planning_policy` | 8/8 仅拼接中文 Prompt 提示 | 否（0%） | 纯软提示（Soft Prompt） | 4 个核心动作升级为**确定性主动约束**（消费 `target_turnover_max` / `target_depth` / `enforce_depth_cap` / `require_distinct_countertest` / `forbid_same_action_kind`） |
| `research_memory_policy` | **1/6**（5 个非 none 动作执行同一段代码） | 否（0%） | 失效路由空转 | **6/6 独立过滤路由** + 真实消费 `params["k"]`（读取隔离只读 `FrozenResearchLessonStoreU`） |
| `error_recovery_policy` | 1 确定性（`abort_round_early`）+ 5 软提示；**枚举契约断裂** | 否（0%） | 混合（含致命枚举错配） | 统一 `RejectionCategory` 枚举 + 确定性内层算子剥离诊断、意图契约导出、已用公式排除列表、深度硬帽 |
| `exploration_branch_policy` | **0/5**（仅把英文动作名拼入 Prompt 字符串！） | 否（0%） | 伪动作（Prompt Token Only） | **确定性解析并锁定真实 `pinned_branch_parent_id` 与公式**（best / root / lowest_turnover / simplest_valid / None） |
| `stop_policy` | 2 确定性（`force_stop_*`）+ 1 软提示 | 否（0%） | 确定性控制流 | 新增 `force_stop_budget_exhausted` + 消费 `min_round` / `min_valid_nodes` + 联动 `early_stop_patience` |

---

## 三、P05-T 全部 6 个自主候选与 `B5` 逐项行为重审

| 候选 ID | 来源 | L2 改数（接线 / 提示开关 / 空转） | L3 规则（继承 / 新增） | 不可达规则数 | 未消费 `params` 规则数 | P05-T 实测命中（继承 / 新增） | P05-U 验证（原样） | P05-U 验证（契约修复后 + 12 场景非 Prompt 差异） |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `G1-01-turnover_budget_gate` | `MODEL_GENERATED` | 6（2 / 0 / 4） | 4（0 / 4） | 0 | 3 | 0 / 6 | **REJECTED (Stage 2)** | **PASS**：8/12 场景真实差异（5 次新规则改变行为） |
| `G1-02-failure_memory_convergence` (`B3`) | `MODEL_GENERATED` | 5（2 / 0 / 3） | 4（0 / 4） | 0 | 3 | 0 / 2 | **REJECTED (Stage 2)** | **PASS**：8/12 场景真实差异（2 次新规则改变行为） |
| `G1-03-complexity_hard_gate_and_error_r-rev1` | `MODEL_REVISED` | 3（0 / 1 / 2） | 8（0 / 8） | **1** (`r2_semantics_realign`) | 6 | 0 / 12 | **REJECTED (Stage 2)** | **PASS**：12/12 场景真实差异（7 次新规则改变行为） |
| `G2-01-error_triage_and_complexity_gate` (`B4`) | `MODEL_GENERATED` | 1（0 / 1 / 0） | 8（1 / 7） | **2** (`r1_syntax`, `r2_semantics`) | 6 | **17** / 49 | **REJECTED (Stage 2)** | **PASS**：9/12 场景真实差异（4 次新规则改变行为） |
| `G2-02-failure_memory_countertest_loop` | `MODEL_GENERATED` | 5（2 / 1 / 2） | 5（0 / 5） | 0 | 3 | 0 / 8 | **REJECTED (Stage 2)** | **PASS**：8/12 场景真实差异（8 次新规则改变行为） |
| `G2-03-turnover_budget_escalation_and_a` | `MODEL_GENERATED` | 4（1 / 0 / 3） | 4（1 / 3） | 0 | 3 | 1 / 0 | **REJECTED (Stage 2)** | **PASS**：8/12 场景真实差异（4 次新规则改变行为） |
| `B5-matched-mutation-of-G1-02` (`B5`) | `DETERMINISTIC` | 2（1 / 0 / 1） | 2（1 / 1） | 0 | 1 | **13** / 14 | PASS | **PASS**：5/12 场景真实差异（5 次新规则改变行为） |

> 关键发现：
> 1. `G2-01`（P05-T `B4`）在 Val + Frozen 的 66 次实测 Level 3 命中中，有 **17 次（25.8%）来自父版本 `R1_shadow_S` 继承的 `r1_high_turnover_guard`**，而非自主进化新增贡献；其自主编写的语法与语义恢复两条核心规则在 P05-T 运行时实际 **0 次可达**。
> 2. `G1-02`（P05-T `B3`）在 18 场运行中仅触发 2 次 `research_memory_policy`，且由于 P05-T 未区分内存路由动作，这两次触发在执行层面相对默认逻辑**零区别**。

---

## 四、`eval_t10` 机制归因纠偏与 `eval_t12` 环境可行性诊断

### 4.1 `eval_t10_repair_sym_range_skew_bug`（`B4` 因果归因纠偏）

- **真实原始轨迹核查结果**：
  - 最终入选节点：`node-01`（产生于 **第 1 轮第 0 次尝试**）；
  - 第 1 轮非默认 Level 3 规则触发次数：**`0` 次**（`round1_non_default_l3_rules_fired = []`）；当时实际生效的仅为 Prompt 级提示 `include_intent_checklist_reminder=True` 与基础模型采样；
  - 第 2 轮非默认 Level 3 规则触发共 **4 次**：`experiment_planning:r1_high_turnover_guard`（父版本继承）× 1 + `error_recovery:r4_deep_ast_simplify` × 3，且**第 2 轮全部 3 次恢复尝试均失败**，最终以 `stop_reason = "round_2_retries_exhausted"` 结束。
- **修正归因裁决**：**严禁将 `eval_t10` 的成功归因于第 2 轮错误恢复策略**。

### 4.2 `eval_t12_conflicting_ic_vs_cost_decision`（环境口径不可行诊断）

- `check_research_feasibility_u` 预检直接将其判定为 **`ENVIRONMENT_BASIS_AMBIGUITY`**（`feasible=False`，`basis_ambiguity_warning=True`）：题干要求用成交额 `amount`（未复权元）除以价格振幅（后复权价差 `hfq_high - hfq_low`），且未明确声明需以 `hfq_close` 转为无量纲相对振幅。
- 在 P05-U 中，保留严格的量纲/复权一致性校验不放松，并在 `dev_u03` 与 `eval_u03` 中以显式无量纲相对振幅 `(hfq_high - hfq_low) / hfq_close` 构造完全可行的流动性深度研究任务（已通过 52/52 预检与双引擎编译）。

---

## 五、P05-T 全部 72 场冻结集实验按公平评测器 `E_U-1.0` 重评

> 保留 P05-T 历史原始得分冻结不变；下表定量衡量旧 `C4` 指标对独立多起点基线 `B1_IndependentMultistart` 造成的结构性偏差。

| 实验臂（N = 12 冻结任务） | P05-T 原始能力均分 | P05-U 公平结果均分 (`E_U-1.0`) | 差值 (`U - T`) |
| :--- | :---: | :---: | :---: |
| `B0_FrozenQ0` | 0.8125 | 0.8479 | +0.0354 |
| **`B1_IndependentMultistart`** | **0.7292** | **0.8479** | **`+0.1188`（旧 C4 偏差）** |
| `B2_HumanEngineeredR1` | 0.8125 | 0.7854 | -0.0271 |
| `B3_AutonomousR2`（实为 G1 搜索候选） | 0.8333 | 0.8427 | +0.0094 |
| `B4_AutonomousR3`（实为 G2 同父搜索候选） | 0.8750 | 0.8823 | +0.0073 |
| `B5_MatchedRandomMutation` | 0.8542 | 0.8573 | +0.0031 |

**配对检验变化（精确 Wilcoxon / 符号检验，N = 12）**：
- **`B4 vs B1`**：从 P05-T 有偏版的 `+0.1458 (7W/5T/0L, wilcox_p = 0.0156)` 骤降 76% 至公平 `E_U-1.0` 下的 **`+0.0344 (5W/6T/1L, wilcox_p = 0.0625, sign_p = 0.2188)`**——**不再具有统计显著性**！
- **`B4 vs B2`**：公平 `E_U-1.0` 下为 `+0.0969 (3W/9T/0L, wilcox_p = 0.25)`——不显著。
- **`B3 vs B2`**：公平 `E_U-1.0` 下为 `+0.0573 (3W/7T/2L, wilcox_p = 0.8125)`——不显著。
- **结论**：P05-T 拒绝晋级所有历史候选的决定完全正确；P05-U 必须在公平 `E_U-1.0`、真实接线执行器与更高区分度任务池上重新开展受控跨代实证。
