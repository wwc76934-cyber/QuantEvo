# QuantEvo P05-U — Behaviorally Verified Harness Evolution & Cross-Generation RSI 阶段报告与预算申请

> 本文保存 E_U-1.0 的历史离线状态。当前验收请见 [E_U-1.1 协议](P05U_ACCEPTANCE.md) 与 [真实实验结果](P05U_LIVE_RESULTS.md)。

> **分支**：`codex/p05u-behavioral-harness-rsi`（基于 P05-T 验收提交 `d7f6fdbca92a351a82beaa53c2ad5d3a0145a787`）  
> **评测器版本**：`E_U-1.0`（不可变评测面 SHA-256：`84cb57f7cd7d7f675113cb0d`，覆盖 13 份核心文件；冻结任务池 SHA-256：`2502d56d3312d4db5c509e74`）  
> **固定基础模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`T=0.4`）  
> **执行状态与零付费声明**：截至本次交付，已完成 **100% 离线工程、P05-T 独立行为审计、5 阶段行为验证器、行为遥测闭环、公平评测器 `E_U-1.0`、52 题三层任务池与离线校准、69 项全量回归测试（P05-Q 至 P05-U 全部通过）及 `OFFLINE_SYNTHETIC_TEST_ONLY` 管线冒烟验证**。严格遵守 P05-U 第十四节预算门禁：**本阶段尚未获得项目负责人新增预算授权，云端真实模型付费调用次数为 `0`，实际支出为 `¥0.000000`**（未继承 P05-T/S/R 任何历史余额；前期 K–T 确认实付上限 `¥34.520184` / 结算 `¥33.570804` 原样冻结）。

---

## 一、首页直接回答 12 项核心问题

> 说明：以下回答严格区分**已由真实历史证据与离线代码/回放证实的事实**，以及**尚待本阶段云端预算授权后开展真实模型对照实验才能实证回答的问题**，绝不用合成冒烟冒充真实模型 RSI 结论。

1. **P05-T 有多少可进化参数此前实际没有生效？**
   - P05-T 的 13 个 Level 2 运行参数中，**6 个（46.2%）为完全未接线空转参数（`DEAD_NOOP`）**：`trajectory_compression_mode`、`feedback_fields`、`ast_soft_depth_cap`、`turnover_warning_threshold`、`explore_exploit_ratio`、`early_stop_patience`；
   - **2 个（15.4%）为冗余 OR 耦合标志**：`include_cost_drag_telemetry` 与 `include_ast_complexity_telemetry` 在 `inner_research.py:277` 被写为 `or`，无法独立关闭；
   - **1 个（7.7%）为错归入 Level 2 的纯 Prompt 文本开关**：`include_intent_checklist_reminder`（本质只拼接中文提示文本，却被计为非 Prompt 运行时改动）；
   - **仅 4 个（30.8%）真正在运行时消费**（且 `memory_retrieval_k` 曾错误读取了外循环可变 `EvolutionMemory`）。
   - P05-U 已将 11 个具备明确价值的 Level 2 参数全部真实接入 `PolicyDecisionExecutorU` 并解耦成本/AST 遥测，将 `include_intent_checklist_reminder` 诚实迁回 Level 1 Prompt，将无消费场景的 `explore_exploit_ratio` 彻底移出可进化空间。

2. **有多少规则不可达或参数未被消费？**
   - 审计 P05-T 全部 6 个自主候选共 **33 条 Level 3 规则**（含 2 条父版本继承规则与 31 条自主新增规则）：
     - **3 / 31 条自主规则（9.7%）完全不可达**：`G1-03:r2_semantics_realign`（`contains "semantics"`）、`G2-01(B4):r1_syntax_structured_repair`（`== "syntax"`）、`G2-01(B4):r2_semantics_intent_realign`（`== "semantics"`），因运行时实际发射 `rejected_syntax` / `rejected_intent` / `rejected_novelty`；
     - **24 / 33 条规则（72.7%）所声明的 `params` 字典在 P05-T 中被 0% 消费**；
     - 此外 `exploration_branch_policy` 此前 **0/5 动作真正绑定父节点**（仅把英文动作名打印进 Prompt），`research_memory_policy` 此前 **仅 1/6 有效区分**（5 个非 none 动作执行完全相同的检索代码）。

3. **修复执行器之后，历史候选表现如何变化？**
   - **反事实离线 12 场景行为回放（已验证）**：在 P05-U 5 阶段行为验证器下，**修复契约前 6/6 个 P05-T 自主候选全部在 Stage 2 被直接拦截**（`UNREACHABLE_ENUM` / `INVALID_COMPARATOR` / `UNCONSUMED_PARAM`）；在统一类型契约迁移与真实执行器接线后，**6/6 个候选全部通过 Stage 1–5**，被归类为 `VERIFIED_NON_PROMPT_BEHAVIORAL_CHANGE`，在 12 个确定性边界场景中有 **8/12 至 12/12 个场景**产生相对父版本 `R1_shadow_S` 的真实非 Prompt 行为差异（如 `G2-01(B4)` 在 9/12 场景产生真实差异，包括 `S03/S04/S07/S12` 全部 4 类错误恢复路径）。
   - **历史真实 72 场云端记录离线重评（不重跑旧实验）**：仅从公平评测器 `E_U-1.0` 重算（见下题），历史未修复版 `B4` 均分为 `0.8823`、`B3` 为 `0.8427`、`B2` 为 `0.7854`。修复执行器后迁移版历史候选 `B3_HistoricalMigrated` 的真实云端研究表现，须在批准 P05-U 云端预算后于真实任务池实测。

4. **当前评分体系是否公平比较不同研究方式？**
   - **P05-T 旧评分不公平**：P05-T 的 `C4` 子项要求存在 `evidence_based_followups`，结构性压低独立多起点基线 `B1_IndependentMultistart` 达 **`-0.1188` 分**。
   - **P05-U `E_U-1.0` 已实现严格架构公平**：将最终结果质量 `outcome_quality_score`（`D1..D5` 离散锚点，完全不要求 `evidence_based_followups` 或 `parent_id != None`）与过程能力指标 `process_capability_metrics` 彻底解耦。
   - **双证据验证**：
     - 52 题离线标定中，`strong_calibrated = 1.0000 == strong_b1_multistart = 1.0000 > shallow_baseline = 0.6948 > over_refusing_agent = 0.0271 > broken_proxy_faking = 0.0031`（对 `B1` 偏差精确为 `0.0000`）；
     - 重算全部 72 场 P05-T 冻结集记录后，`B1` 从 `0.7292` 跳升至 `0.8479`（与 `B0 = 0.8479` 持平），此前看似显著的 `B4 vs B1` 差值从 `+0.1458 (7W/5T/0L, p=0.0156)` 骤降 76% 至 **`+0.0344 (5W/6T/1L, wilcox_p=0.0625, 不显著)`**。

5. **Evolution Agent 能否自主发现并修复无效策略？**
   - **架构与离线验证状态**：已完成完整闭环——`EvolutionAgentU` 共享唯一类型化状态契约（`export_policy_contract_prompt_spec()`），读取 `BehavioralTelemetryTrackerU` 的规则未触发原因诊断（9 类 `NonTriggerReason`），并在候选被 5 阶段行为验证器拒收时自动进入自主修订轮次（`MODEL_REVISED`）。离线合成冒烟已验证：当第 1 代槽位 1 故意输出非法枚举 `rejection_category == "syntax"` 时，验证器准确拦截，触发自主修订生成合法候选 `U-G1-01-bad_enum_draft-rev1`。
   - **真实大模型实证状态**：**待定（`PENDING_LIVE_BUDGET_AUTHORIZATION`）**——需在获批预算后由 `DeepSeek-V4.1-Flash` 在真实开发集轨迹与遥测反馈下实证检验。

6. **新候选产生了哪些可复现的实际行为变化？**
   - **真实云端新候选尚未生成（零付费约束）**。目前离线验证了执行器与 5 阶段验证器对以下可复现非 Prompt 行为差异的精确捕获能力：节点筛选与排序（`selected_context_node_ids`）、压缩与失败摘要（`compression_mode_applied` / `selected_failure_attempt_ids`）、独立成本/AST 遥测表开关、冻结研究教训定向路由（`retrieved_memory_lesson_ids`）、确定性分支父节点锁定（`pinned_branch_parent_id`）、主动预检约束（`enforce_depth_cap` / `require_distinct_countertest` / `forbid_same_action_kind`）、确定性错误诊断与中止（`strip_nested_outer_ops` / `abort_round_early`）及确定性早停（`force_stop_*`）。

7. **改善来自哪些具体机制？**
   - **历史 P05-T 因果纠偏（已查明）**：复审 `eval_t10` 原始轨迹证实，`B4` 的最终入选修复公式 `node-01` 在**第 1 轮第 0 次尝试**即产出，当时 **0 条 Level 3 规则触发**（仅 Prompt 级 `include_intent_checklist_reminder=True` 与基础模型采样生效）；全部 4 次 Level 3 触发均发生在第 2 轮（1 次父版本继承规则 `r1_high_turnover_guard` + 3 次全部失败的 `r4_deep_ast_simplify` 恢复，最终 `round_2_retries_exhausted`）。因此该任务成功**严禁归因于第 2 轮错误恢复规则**。
   - **P05-U 新候选机制归因**：待云端获批后，将通过已构建的 4 项定向消融变体（`ablation_prompt_only`、`ablation_policy_only`、`ablation_no_memory`、`ablation_drop_key_rule`）与同父同规模随机扰动 `B5(C)` 严格归因。

8. **新候选是否超过人工父版本（`R1_shadow_S`）？**
   - **待定（`PENDING_LIVE_BUDGET_AUTHORIZATION`）**。注：在历史 P05-T 冻结集按公平 `E_U-1.0` 重评中，`B4 vs B2` 为 `+0.0969 (3W/9T/0L, wilcox_p=0.25)`，`B3 vs B2` 为 `+0.0573 (3W/7T/2L, wilcox_p=0.8125)`，**均未达到统计显著性**，故仍维持历史不晋级裁决，`H0` 与 `R1_shadow_S` 均保持冻结。

9. **是否超过同规模随机扰动（`B5`）？**
   - **待定（`PENDING_LIVE_BUDGET_AUTHORIZATION`）**。P05-U 已修复 P05-T 中 `B5` 仅匹配 `B3` 未匹配 `B4` 且缺失时 Gate 6 静默放行的漏洞：在 `stats_u.py` 中强制每个待晋级候选必须配备**同父版本、同层级、同修改规模**的 `B5(C)`（`own_random_matches_parent_and_size=True`），缺失即 fail-closed 拦截。

10. **是否形成真实的跨代遗传关系？**
    - **管线机制已离线验证，真实模型跨代实证待定（`PENDING_LIVE_BUDGET_AUTHORIZATION`）**。`runner_u.py` 已强制区分 `SAME_GENERATION_SEARCH`、`CROSS_GENERATION_RSI`（仅当第 1 代候选在 Dev 与 Val **双双严格优于父版本且零安全违例**才被选为第 2 代父版本）与 `FAILURE_REVISION_RETRY`（否则回滚父版本）。历史 P05-T 的 `B3`、`B4` 均系基于同一父版本 `R1_shadow_S` 的两轮搜索结果，不视为已晋级 `R2`/`R3`。

11. **改善能否在未见任务和独立重复运行中保持？**
    - **待定（`PENDING_LIVE_BUDGET_AUTHORIZATION`）**。P05-U 已备妥与历史零重叠的 **16 题全新冻结泛化池**（`FROZEN_POOL_U`，覆盖 12 类高区分度研究能力与成对拒答/可研究对照），并实现任务内先聚合后跨任务统计的 `aggregate_multi_repeat_runs_u`（严禁把重复次数膨胀为独立任务数 `N`）。若需完整 2 次重复运行验证稳定性，需选择方案 C（或方案 B 聚焦核心跨代验证）。

12. **下一阶段是否适合扩展 CodeAgent 和多源金融信息研究？**
    - **当前结论：暂不适合（`NOT_YET_READY`）**。在尚未通过真实云端实验回答第 5–11 题（即尚未证明在受控行为验证与公平评测 `E_U-1.0` 下，自主 Harness 进化能够稳定战胜人工父版本 `R1_shadow_S` 与同父随机扰动 `B5(C)` 并形成可迁移的跨代能力增益）之前，盲目引入自由 Python CodeAgent 或多源外部金融数据会大幅放大执行噪声与归因混杂，违背“先确立真实因果链、再扩研究边界”的最高原则。待本阶段云端实证完成并给出明确因果结论后，再决定是否解锁下一阶段能力扩展。

---

## 二、P05-U 云端实证预算申请（严格零付费冻结中，等待批准）

> **历史账本基点**：P05-K 至 P05-T 累计已确认实付上限 `34,520,184` micro-CNY（`¥34.520184`；实际结算 `¥33.570804`），原样封存，绝不继承未用额度。  
> **单位成本实测依据**：直接取自 P05-T 同一模型 `deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`）733 次已结算云端调用实测均值——可执行任务单臂均值 `¥0.0725`，诚实拒答任务单臂均值 `¥0.0052`，外循环单代诊断+3提案+1修订均值 `¥0.2550`，另叠加 `1.12x` TLS 断链保守记账缓冲系数。

| 预算方案 | 目标区间 | 硬上限（SQLite 锁死） | 代际与分层实验规模 | 预计总研究场次 | 预计总 API 调用 | 预计实付结算 | 含 12% 缓冲上限 | 适用验证目标 |
| :--- | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **方案 A（最小确认）** | ¥5–¥8 | **¥8.00** | 1 代：6 Dev × (父+3候选) → 4 Val × 1 重复 × (父+top1) → 8 Frozen × 5 臂 × 1 重复 | 72 场 | ~476 次 | ¥4.89 | **¥5.48** | 快速验证自主生成+行为差异+单代相对父版本与同父 `B5` 效果 |
| **方案 B（推荐主方案）** | ¥10–¥15 | **¥15.00** | 2 代：每代 8 Dev × (父+3候选) → 6 Val × 1 重复 × (父+top2) → 12 Frozen × 6 臂 × 1 重复 | 154 场 | ~1,017 次 | ¥10.43 | **¥11.68** | **性价比最高**：完整跑通 2 代真实跨代遗传/回滚 + 12 题冻结泛化 + 同父 `B5` + 行为因果归因 |
| **方案 C（扩展复验）** | ¥20–¥30 | **¥30.00** | 2 代：每代 12 Dev × (父+3候选) → 8 Val × **2 重复** × (父+top2) → 16 Frozen × 6 臂 × **2 重复** | 336 场 | ~2,200 次 | ¥22.16 | **¥24.82** | 完整统计检验力 + 全部 16 题冻结集 × **2 次独立重复**（直接定量验证重复运行方差与稳定性） |

### 推荐方案与一键启动命令

- **推荐选择**：**方案 B（¥10–¥15，硬上限 ¥15.00）**；若希望一步到位在全 16 题冻结集上同时获得 2 次独立重复运行的跨运行稳定性证据，可选 **方案 C（硬上限 ¥30.00）**。
- **批准后立即执行的隔离账本命令（Windows PowerShell）**：

```powershell
# 1. 确认并显式设置本阶段新增授权额度（8.0 / 15.0 / 30.0）与历史基点确认码
$env:P05U_AUTHORIZED = "15.0"
$env:P05U_PRIOR_CONFIRMED = "34520184"

# 2. 启动预算受控的真实云端 P05-U 分层跨代进化实验（支持断电/限流检查点续跑）
python -m quantevo.p05u.runner_u --live --plan plan_b
```

*(若选方案 A，将 `15.0` 与 `plan_b` 改为 `8.0` 与 `plan_a`；若选方案 C，改为 `30.0` 与 `plan_c`。未设置上述两个环境变量时，系统强制抛出 `PermissionError` 阻断任何付费请求。)*

---

## 三、已完成工程交付清单与证据索引

| 交付项 | 仓库相对路径 | 验证状态 |
| :--- | :--- | :--- |
| 1. P05-T 独立行为审计报告 | [P05T_BEHAVIORAL_AUDIT_REPORT.md](P05T_BEHAVIORAL_AUDIT_REPORT.md) | 已完成（含 13 参数矩阵、6 Hook 矩阵、6 候选重审、`eval_t10` 纠偏、`eval_t12` 诊断与 72 场公平重评） |
| 2. P05-U 架构与实验预注册 | [P05U_ARCHITECTURE_AND_PREREGISTRATION.md](P05U_ARCHITECTURE_AND_PREREGISTRATION.md) | 已完成（冻结契约、5 阶段验证、遥测、`E_U-1.0`、52 题三层池、Round 1–6 协议与安全边界） |
| 3. 唯一类型化策略契约 | [quantevo/p05u/policy_contract_u.py](../../quantevo/p05u/policy_contract_u.py) | 单元测试通过 |
| 4. 真实接线执行器与 `ResearchAgentU` | [quantevo/p05u/executor_u.py](../../quantevo/p05u/executor_u.py) | 11 项 L2 + 6 项 L3 + 实时遥测测试通过 |
| 5. 5 阶段行为验证器（12 边界场景） | [quantevo/p05u/behavioral_verifier_u.py](../../quantevo/p05u/behavioral_verifier_u.py) | 拦截空转/错误枚举/越权并验证真实非 Prompt 差异 |
| 6. 进化行为遥测与 9 类未触发诊断 | [quantevo/p05u/telemetry_u.py](../../quantevo/p05u/telemetry_u.py) | 严格区分继承规则与新增规则 |
| 7. 公平评测器 `E_U-1.0` / 拒答 / 修复 / 可行性 | [quantevo/p05u/evaluator_u.py](../../quantevo/p05u/evaluator_u.py) | `B1` 零偏差标定通过、`NOT_APPLICABLE` 拒答验证通过 |
| 8. 52 题分层任务池（24+12+16） | [quantevo/p05u/tasks_u.py](../../quantevo/p05u/tasks_u.py) | 52/52 可行性对齐、0 重叠、单调区分度验证通过 |
| 9. Fail-Closed 统计与 6 闸门晋级器 | [quantevo/p05u/stats_u.py](../../quantevo/p05u/stats_u.py) | 修复全部 4 项 P05-T 晋级缺陷 + 多重复任务内聚合 |
| 10. 外循环进化、NL 防泄漏、同父 `B5` 与消融 | [quantevo/p05u/evolution_u.py](../../quantevo/p05u/evolution_u.py) | 6 类结构/自然语言泄漏负例全部拦截 |
| 11. 分层管线、不可变校验与预算硬门禁 | [quantevo/p05u/runner_u.py](../../quantevo/p05u/runner_u.py) | `--offline-audit` 零付费全部通过 |
| 12. P05-U 全量单元测试与历史回归 | [tests/test_p05u_behavioral_rsi.py](../../tests/test_p05u_behavioral_rsi.py) | **69 passed in 12.93s**（P05-Q 至 P05-U 零回归） |
| 13. 离线审计与冒烟原始 JSON 证据 | [p05u_offline_readiness.json](../../experiments/p05u/p05u_offline_readiness.json) / [p05t_independent_behavioral_audit.json](../../experiments/p05u/p05t_independent_behavioral_audit.json) / [p05u_task_pools_audit.json](../../experiments/p05u/p05u_task_pools_audit.json) | 全部机器可读、可复现 |
