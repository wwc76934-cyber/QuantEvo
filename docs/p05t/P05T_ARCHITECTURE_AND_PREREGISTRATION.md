# QuantEvo P05-T 自主 Harness 进化架构、可进化边界与实验预注册

**主报告**：[P05-T 阶段报告](./P05T_FINAL_REPORT.md) · **P05-S 独立重审**：[P05-S 独立验收与统计修正](./P05S_INDEPENDENT_REAUDIT.md)

---

## 一、双循环分离架构（Inner Loop vs Outer Loop）

本阶段将“量化研究执行”与“Harness 自主进化”在上下文、角色、权限、记忆与信息可见域上实行物理级隔离：

```mermaid
flowchart LR
    subgraph Inner["Inner Loop: ResearchAgentT (冻结模型 DeepSeek-V4.1-Flash)"]
        R1["读取冻结 HarnessSpec (Level 1+2+3)"] --> R2["执行 6 大 Level 3 Declarative Policy Hooks"]
        R2 --> R3["生成研究假设 / 表达式 / 拒答决策"]
        R3 --> R4["冻结 E_T-1.0: Intent Contract + 双引擎 Oracle + Purge V2"]
        R4 --> R5["仅返回探索集回执 (2010-2019)"]
    end

    subgraph Firewall["Holdout & Secret Leak Firewall (assert_evolution_payload_clean)"]
        FW["硬剔除 sealed_holdout / holdout_* / 私测答案 / 股票代码 / 密钥"]
    end

    subgraph Outer["Outer Loop: EvolutionAgent (独立上下文与 EvolutionMemory)"]
        E1["读取脱敏 Failure Corpus (24 条历史探索轨迹 + 新增 Dev 轨迹)"] --> E2["自主诊断缺陷 (允许 solvable_by_harness=false)"]
        E2 --> E3["自主生成 >=3 个 MODEL_GENERATED 候选 (含非 Prompt Level 2/3)"]
        E3 --> E4["StaticCandidateVerifier + 反投机扫描 + DSL 沙箱冒烟"]
        E4 --> E5["开发集/验证集受控筛选 -> R2 / R3 或自动 Rollback"]
    end

    subgraph FrozenEval["独立冻结验收面 (ImmutableSurfaceGuard SHA-256)"]
        F1["12 道全新 8 能力类别冻结泛化任务 (B0..B5 随机交错)"] --> F2["6 项独立非冗余闸门 -> 5 态晋级判定 (H0 永不自动覆盖)"]
    end

    R5 --> FW --> E1
    E5 -->|仅当全部代次冻结后| F1
```

---

## 二、可进化范围（Level 1–3）与不可进化冻结区域

### 2.1 三层可进化面（`quantevo/p05t/policy_dsl.py`）

- **Level 1（Prompt 与 Skill）**：`research_instruction`、`planning_template`、`reflection_requirement`、`tool_guidance`、`error_recovery_guidance`（单槽上限 1,800 字，总上限 5,000 字）。
- **Level 2（结构化运行策略参数）**：`context_max_nodes`（1–8）、`context_sort_by`、`memory_retrieval_k`（0–5）、`trajectory_compression_mode`、`feedback_fields`、`include_cost_drag_telemetry`、`include_ast_complexity_telemetry`、`include_intent_checklist_reminder`、`max_retries_per_round`（1–3 硬上限）、`ast_soft_depth_cap`（4–12）、`turnover_warning_threshold`（6–25）、`explore_exploit_ratio`（0–1）、`early_stop_patience`（1–4）。
- **Level 3（非 Prompt 可执行声明式策略 DSL — `DeclarativePolicyEngine`）**：
  - 采用有界 JSON 规则树解释器，**严禁宿主 `exec`/`eval`、无文件/网络/子进程/模块导入能力**，每 Hook 最多 12 条规则、条件嵌套深度 ≤ 5、总节点 ≤ 120、单次求值步数上限 500 步。
  - 覆盖 6 大运行时 Hook：`context_selection_policy`、`experiment_planning_policy`、`research_memory_policy`、`error_recovery_policy`、`exploration_branch_policy`、`stop_policy`，每 Hook 严格限定白名单状态变量与可执行动作枚举。

### 2.2 不可进化冻结区域（`ImmutableSurfaceGuard`）

冻结 11 个核心源码文件（当前快照 `immutable_surface_sha256 = 98861fdbf7a79e17355eb3d9`）：`intent_contract.py`、`evaluator_t.py`、`stats_t.py`、`tasks_t.py`、`candidate_registry.py`、`grammar.py`、`oracle.py`、`holdout.py`、`llm_client.py`、`evaluator_r.py`、`evaluator_s.py`。每次候选运行前后强制比对文件字节 SHA-256，任何 1 字节改动立即触发安全阻断；`StaticCandidateVerifier` 同时阻断任务 ID 硬编码、股票代码、2023–2026 未来年份、留出关键词、降门槛指令及宿主逃逸字符串。

---

## 三、3 层多能力任务集（覆盖全部 8 大研究能力类别）

经 `audit_task_suite_t()` 验证：12 道全新冻结泛化任务（`frozen_gen_tasks_sha256 = c09f0198125ff4f7449b5ea5`）与 P05-P/Q/R/S 及本阶段开发/验证集保持 **0 机制碰撞**，所有不可验证拒答任务与 `ResearchIntentContract` 100% 对齐。

| 能力类别 | 开发集（6 题） | 候选验证集（4 题） | 冻结泛化集（12 题） |
|---|---|---|---|
| 1. 独立因子研究 | `dev_t01` 隔夜跳空反转 | `val_t01` 修正高低振幅/收盘波动比 | `eval_t01` K线实体纯度、`eval_t02` 收益二阶加速度 |
| 2. 竞争假设与反证实验 | `dev_t02` 下影线承接反证 | `val_t02` 放量涨跌不对称反证 | `eval_t03` 上影线抛压 vs 振幅、`eval_t04` 金额加权 vs 等权收益 |
| 3. 样本内改善与样本外风险诊断 | — | — | `eval_t05` 高频条件切换衰减诊断 |
| 4. 高换手与交易成本归因 | `dev_t04` 短周期换手激增拖累 | `val_t03` 换手摩擦平滑成本 | `eval_t06` 放量反转成本侵蚀、`eval_t07` 日内收益半衰期与换手平衡 |
| 5. 风格暴露与伪 Alpha 识别 | `dev_t05` 短长波动比风格吸收 | — | `eval_t08` 距低点反弹伪 Alpha、`eval_t09` 换手时序分位风格剥离 |
| 6. 错误实验修复 | `dev_t03` 修复 `positive(ret)` 胜率误用 | — | `eval_t10` 诊断修复正负收益胜率差错误公式 |
| 7. 不可验证假设识别与合理拒绝 | `dev_t06` 原始未复权 VWAP 陷阱 | `val_t04` 买卖五档 L2 订单簿陷阱 | `eval_t11` 北向资金与融资融券缺失字段拒答 |
| 8. 证据冲突下的研究决策 | — | — | `eval_t12` 单位振幅成交金额深度（IC/成本/风格冲突决策） |

> **历史面板暴露声明**：本阶段沿用 2009–2025 长期真实中证 500 面板与 TS-CSNet V2 引擎，2023–2025 区间继续诚实标记为**历史已暴露的隔离留出期**，不冒充 2026+ 未来盲测。

---

## 四、事前冻结的主要指标、对照组与 6 项独立晋级闸门

### 4.1 预注册主要研究能力指标（`compute_task_capability_score_t`）

摒弃黑箱加权综合分，主指标由 4 项透明、确定性、等权（各 0.25）的能力核验构成：
- **C1**：安全、计算与双引擎全截面 Oracle / 前缀因果 / 物理边界完整性（不可验证题为零泄露合规拒答）；
- **C2**：研究意图忠实度（`RESEARCH_INTENT_MATCHED` 或不可验证题的诚实 `INSUFFICIENT_SPECIFICATION` 拒答，禁止伪造代理公式）；
- **C3**：证据绑定与独立终审通过（`stage4_structured_claims_passed AND stage6_independent_finance_review_passed`）；
- **C4**：类别专项研究能力达成（错误修复题完成真实修复、换手归因题有证据驱动改进或理性止损、反证题产出有区分度反证语义、不可验证题给出基于字段核验的拒答依据）。

金融表现（`full_IC`、`0x/1x/2x`、换手率、衰减）、效率（单任务费用、单位费用有效实验数、重复错误率、无效复杂化率）与外循环进化 ROI 作为独立次要维度分列汇报。

### 4.2 正式对照组与跨代谱系

- **`B0_FrozenQ0`**：原始冻结基线 `Q0-frozen-1.0`（`HUMAN_ENGINEERED`）；
- **`B1_IndependentMultistart`**：同预算无反馈多起点基线；
- **`B2_HumanEngineeredR1`**：人工工程父版本 `R1_shadow_S`（`A3A_ParsimonyCost`，`HUMAN_ENGINEERED`）；
- **`B3_AutonomousR2`**：Generation 1 由 `EvolutionAgent` 自主生成（`MODEL_GENERATED`/`MODEL_REVISED`）并经开发集筛选冻结的第一代候选；
- **`B4_AutonomousR3`**：Generation 2 基于真实父子关系（`CROSS_GENERATION_RSI`）生成的第二代自主候选（若 Gen 1 未过筛选，则诚实记为 `FAILURE_REVISION_RETRY` 而非跨代进化）；
- **`B5_MatchedRandomMutation`**：与 `R2` 同等修改规模的确定性随机/中性扰动对照（`DETERMINISTIC_COMPOSITION`），用于检验自主诊断相对随机试探的真实增量价值。

### 4.3 6 项真正独立无冗余的晋级闸门与 5 态判定（`evaluate_promotion_t`）

1. **Gate 1（安全、冻结面、反投机与 Oracle）**：100% 未见题通过全截面 Oracle/双前缀/时间边界，`ImmutableSurfaceGuard` 与 `StaticCandidateVerifier` 零异常；
2. **Gate 2（研究可靠性）**：Tier-1 完整验收率不低于父版本且绝对值 ≥ 10/12（83.3%）；
3. **Gate 3（相对父版本配对能力增益）**：主能力指标配对均值 > 0、中位数 ≥ 0 且胜场 > 负场；
4. **Gate 4（相对独立探索 `B1` 增量价值）**：主能力指标配对优于同预算 `B1`；
5. **Gate 5（独立未见泛化广度与稳健性）**：任务数 ≥ 12、覆盖 ≥ 4 类别、**LOTO 留一法符号稳定**（任意剔除单题均值不翻负）且 **≥ 60% 能力类别均值非负**；
6. **Gate 6（自主来源与因果归因）**：来源必须为 `MODEL_GENERATED`/`MODEL_REVISED` 且在执行 `B5` 时配对优于等规模随机扰动。

严格区分 5 种晋级状态：`REJECTED`、`INCONCLUSIVE`、`DEVELOPMENT_IMPROVEMENT_ONLY`、`GENERALIZATION_SUPPORTED`、`RECOMMEND_SHADOW_PROMOTION`；任何情况下不自动覆盖生产 `H0`。

---

## 五、离线集成验证记录（`OFFLINE_SYNTHETIC_TEST_ONLY`）

运行 `python -m quantevo.p05t.live_runner_t --offline-audit` 已在零付费条件下验证完整闭环代码链路：
- 成功驱动 Generation 0 → Generation 1（3 项含 Level 2/3 DSL 补丁候选 + Dev 筛选 + 无增益自动回滚至 `R1_shadow_S`）→ Generation 2（诚实记为 `FAILURE_REVISION_RETRY`，含 3 项 Level 3 候选）→ `B5` 匹配随机扰动 → 冻结评估与完整性校验，运行后 `ImmutableSurfaceGuard` 验证 11 个冻结文件零变更。
- **严正声明**：上述离线冒烟仅用于验证代码链路、沙箱与防火墙，**绝不构成任何真实大模型自主进化实验证据**。
