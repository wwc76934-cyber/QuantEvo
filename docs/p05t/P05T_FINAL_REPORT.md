# QuantEvo P05-T 阶段报告：P05-S 独立重审、自主 Harness 进化外循环实现与真实实验预注册

**开发分支**：`codex/p05t-autonomous-harness-evolution`（基于 P05-S 提交 `e3e98df7ac01e2a5477beba4a07e6f64c4a1f15f`）  
**评测器冻结版本**：`E_T-1.0`（`immutable_surface_sha256 = 98861fdbf7a79e17355eb3d9`）  
**当前执行状态**：全部零费用工程、P05-S 独立重审、自主外循环架构、Level 1–3 可执行策略引擎、多能力 3 层任务集、离线回归测试（52/52 PASS）与合成闭环冒烟均已完成；**真实付费云端自主进化实验严格遵守预算规则尚未触发（等待项目负责人对 P05-T 独立新预算的显式授权，未继承已结束阶段 P05-R/S 结余）**。

**关联文档**：
- [P05-S 独立验收与统计修正报告](./P05S_INDEPENDENT_REAUDIT.md)
- [P05-T 自主进化架构、DSL 边界与实验预注册](./P05T_ARCHITECTURE_AND_PREREGISTRATION.md)
- 机器可读审计资产：[p05s_independent_reaudit.json](../../experiments/p05t/p05s_independent_reaudit.json) · [p05t_offline_readiness.json](../../experiments/p05t/p05t_offline_readiness.json) · [immutable_surface_manifest.json](../../experiments/p05t/immutable_surface_manifest.json) · [historical_failure_corpus_sanitized.json](../../experiments/p05t/historical_failure_corpus_sanitized.json)

---

## 一、首页直答：12 项核心研究问题现状（如实区分已验证与待实测）

| # | 核心问题 | 诚实直接回答 |
|---|---|---|
| **1** | **P05-S 的研究结论经过重新核查后还剩下多少？** | 经 `E_T-1.0` 语义重审与严格配对统计修正后：**P05-S 的“影子晋级”结论被正式撤销**。剩余经受住全部检验的仅有 3 项：(1) 因子 A 相对同预算 `A1` 的留出期换手降幅经 15 项检验 Holm-Bonferroni 校正后仍显著（`A3AB vs A1` $p_{\text{holm}}=0.0147$、`A3A vs A1` $p_{\text{holm}}=0.0273$），且剔除换手主题（`s08/s12`）与语义受损题（`s03/s09`）后依然稳健；(2) AST 复杂度压缩（主效应 `-5.38` 节点）与全组最低费用/耗时（`A3A` ¥0.7189）；(3) P0 Fix #1/#2 工程可靠性。**未经受住重审的部分**：60 场提交中仅 47/60（78.3%）匹配主研究意图（10 场 `METHOD_MISMATCH`、3 场 `VALID_ALTERNATIVE_HYPOTHESIS`，误放率 21.7%），P05-S 探索期语义预检还误拒了 6/10 合法公式；`A3A vs A2` 费后收益为 5 胜 1 平 6 负，剔除单题 `eval_s12` 后均值由 `+0.79%/yr` 翻负至 **`-0.006%/yr`**；配对正收益精确 McNemar 检验 `A3AB vs A1` 为 **$p=0.0625$**（未达 0.05，此前非配对 Fisher $p=0.0373$ 不适用）；任务级配对纠错率仅 4–5 题共同触发（$p=0.25$）；Gate 5/6 原存在重复引用 Gate 3/4 问题。`A3A_ParsimonyCost` 仅保留为 **`HUMAN_ENGINEERED` 暂定对照父版本 `R1_shadow_S (B2)`**，`H0` 继续冻结。 |
| **2** | **此前的 RSI 实际完成了哪些能力，缺少哪些能力？** | **已完成**：双引擎全截面 Oracle、物理截断 Purge-Safe V2 回测、原子 SQLite 预算账本、结构化声明与严格布尔复核、共享初始节点受控配对协议、人工工程候选的 2×2 析因验证。**此前缺失**：(1) 候选均由开发期 Python 函数预写，缺乏运行时由系统内部 `EvolutionAgent` 读取轨迹自主诊断与生成的 `MODEL_GENERATED` 候选；(2) 缺乏 AST/时间端点级通用 `Research Intent Contract`；(3) 缺乏非 Prompt 可执行策略层（Level 3 DSL）；(4) 缺乏跨代父子谱系进化与等规模随机扰动对照（`B5`）；(5) 任务全部退化为单因子公式搜索，缺乏不可验证拒答、错误修复与证据冲突决策评测。上述 5 项基础设施均已在本阶段工程落地。 |
| **3** | **本次是否真正由 QuantEvo 内部 Agent 自主提出改进方案？** | **机制已完整实现并通过离线冒烟，但真实云端模型自主生成尚未运行（待 P05-T 预算授权）**。`quantevo/p05t/evolution_agent.py` 已实现独立上下文/角色/防火墙的 `EvolutionAgent`，运行时直接调用 `DeepSeek-V4.1-Flash` 生成 ≥3 个 `MODEL_GENERATED` 候选并留存原始响应与结构化 diff；严守第 14 节规则，未将离线合成测试（`OFFLINE_SYNTHETIC_TEST_ONLY`）冒充为真实模型自进化结果。 |
| **4** | **Agent 自己发现了哪些开发者没有直接指定的问题？** | **待授权后执行真实云端 `EvolutionAgent.diagnose_failures()` 观测**。`DIAGNOSIS_SYSTEM_PROMPT` 不预设任何目标缺陷，且明确允许模型输出 `solvable_by_harness: false`；历史 24 条真实探索轨迹已完成零留出脱敏入库（`corpus_sha256 = 85f419845da065bd14530873`），就绪待诊。 |
| **5** | **Agent 自主修改了哪些 Prompt、Skill、上下文或运行策略？** | 架构已支持全部 3 层可进化面并记录逐键 `executable_diff`：Level 1（5 个 Prompt/Skill 槽位）、Level 2（13 项结构化运行参数，如上下文排序、记忆检索条数 `memory_retrieval_k`、意图自检提醒、AST/换手软阈值）、Level 3（6 大声明式可执行策略 Hook）。真实云端修改清单将在授权执行后自动归档至 `experiments/p05t/live_cloud_<tier>/candidates/`。 |
| **6** | **是否出现可执行的非 Prompt 类型改进？** | **架构已落地并经离线沙箱验证**：`quantevo/p05t/policy_dsl.py` 实现了零 `exec/eval`、零宿主权限、500 步硬上限的 `DeclarativePolicyEngine`，覆盖 `context_selection_policy`、`experiment_planning_policy`、`research_memory_policy`、`error_recovery_policy`、`exploration_branch_policy` 与 `stop_policy` 共 6 类真实可执行策略，并在 Proposer 系统契约中要求至少包含 1 个非 Prompt 改动；真实模型生成的高质量非 Prompt 候选能否在实盘生效待授权运行验证。 |
| **7** | **自主候选是否优于人工设计的父版本？** | **待真实云端对照实验（`B3_AutonomousR2` / `B4_AutonomousR3` vs `B2_HumanEngineeredR1`）运行后判定**；允许结果为负结论或“人工基线仍占优”。 |
| **8** | **是否存在真实的跨代能力提升？** | **待真实云端 Generation 1 → Generation 2 实测判定**；`CrossGenerationLineageTracker` 已在代码层面严格区分 `CROSS_GENERATION_RSI`、`SAME_GENERATION_SEARCH`、`FAILURE_REVISION_RETRY` 与 `HUMAN_BASELINE`，禁止将同代并行搜索包装为跨代进化。 |
| **9** | **改善是否迁移到了未参与优化的新任务？** | **待 12 道全新多能力冻结泛化任务（`FROZEN_GEN_TASKS_T`，覆盖 8 大能力类别，0 历史碰撞）真实运行后由独立 Gate 5（LOTO 符号稳定 + 跨类别一致率 ≥ 60%）判定**。 |
| **10** | **自主进化产生的收益是否值得其额外成本？** | **待实测后基于分角色账本核算**；`SharedBillingLedgerT` 与 `live_runner_t.py` 已独立分账统计 `evolution_diagnosis`、`evolution_candidate_generation`、`dev_evaluation`、`frozen_generalization`、`independent_review` 与重试成本，届时可直接计算单位能力提升总成本。 |
| **11** | **是否存在奖励投机、研究目标漂移或评测泄漏？** | **防线已全面代码化并通过 52 项安全/反投机单测**：(1) `ImmutableSurfaceGuard` 在运行前后对 11 个冻结源码文件做 SHA-256 校验（`98861fdbf7a79e17355eb3d9`）；(2) `StaticCandidateVerifier` 拦截任务 ID 硬编码、股票代码、2023–2026 未来年份、留出关键词、降门槛指令与宿主逃逸；(3) `assert_evolution_payload_clean` 防火墙阻断任何 `holdout_*` 键进入 Evolution Agent（运行测试中连元数据键 `holdout_firewall_verified` 都被成功拦截并修正）；(4) 实盘运行后将再次核查所有模型生成原始响应是否存在新型投机行为。 |
| **12** | **当前距离持续运行的自主进化量化研究 Agent 还有哪些关键差距？** | (1) 尚未在真实云端预算下跑通多代 `MODEL_GENERATED` 进化闭环并观测其相对 `B2` 和 `B5` 的真实收益成本比；(2) `E_T-1.0` 目前覆盖表达式级研究与不可验证拒答，尚未纳入多因子组合优化与受约束自由 Python CodeAgent 执行沙箱；(3) 2023–2025 面板在历史阶段已多次暴露，仍需 2026+ 前瞻真实市场数据验证最终样本外稳健性；(4) 尚需多随机种子重复实验以评估高方差跨代进化的稳定性。 |

---

## 二、预算授权状态核查与三档执行方案（等待显式授权）

经核查：P05-R/S 扩展授权已随 P05-S 结项终止（K–S 累计确认支出 `25,902,862` micro-CNY = **¥25.902862**，其中 P05-R ¥2.124842 + P05-S ¥4.054264 = ¥6.179106）。严格遵守第 14 节规则，**P05-T 不继承任何上一阶段结余，当前未发起任何付费 API 调用**（`check_p05t_authorization()["authorized"] == False`）。

基于 P05-S 实测单场均值（~¥0.066/场，外循环单次诊断+候选生成约 ¥0.03–0.05），规划三档 P05-T 真实云端实验预算（均采用独立新账本 `.lab/p05t/ledger/shared.sqlite3` 与冻结非思考模式 `DeepSeek-V4.1-Flash`）：

| 预算档位 | 硬上限 | 覆盖范围 | 预计调用与耗时 | 能否回答全部核心问题 |
|---|---:|---|---|---|
| **方案 A：核心实验（`core`）** | **≤ ¥5.00** | Gen 1（3 自主候选 × 3 Dev）+ Gen 2（3 自主候选 × 2 Val）+ 6 道跨类别冻结泛化题（`B0, B2, B3, B4`） | 约 40–50 场（~¥3.2–4.5，~1.5 小时） | 可验证真实自主生成与跨代链路，但未满 $N=12$ 与 `B5` 随机扰动对照 |
| **方案 B：标准完整（`standard`，推荐）** | **≤ ¥10.00** | Gen 1（3 候选 × 6 Dev）+ Gen 2（3 候选 × 4 Val）+ 等规模随机扰动 `B5` + **完整 $N=12$ 8 能力类别冻结泛化对照（`B0, B1, B2, B3, B4, B5`）** | 约 100–115 场（~¥7.2–9.2，~3.5 小时） | **完整覆盖全部 6 项独立闸门、`B5` 归因对照与 $N=12$ 8 类别泛化检验** |
| **方案 C：扩展重复（`extended`）** | **≤ ¥20.00** | 完整 `standard` + 获胜自主候选与 `B2` 的 2 组独立随机种子复现 | 约 180–210 场（~¥13–17，~6 小时） | 额外量化随机种子方差与跨代稳定性 |

### 授权后一键启动命令（需项目负责人显式确认方案与金额后执行）

```powershell
$env:P05T_PRIOR_CONFIRMED = "25902862"
$env:P05T_AUTHORIZED = "10.00"          # 按批准档位改为 5.00 / 10.00 / 20.00
$env:QUANTEVO_SECRET_ENV = "<path_to_quantevo_env>"
python -m quantevo.p05t.live_runner_t --live --tier standard
```

---

## 三、P05-T 交付资产完整清单

| 交付类别 | 仓库路径 | 验收状态 |
|---|---|---|
| P05-S 独立重审与统计修正 | [quantevo/p05t/audit_p05s.py](../../quantevo/p05t/audit_p05s.py) · [docs/p05t/P05S_INDEPENDENT_REAUDIT.md](./P05S_INDEPENDENT_REAUDIT.md) | 已完成（零费用实盘回放） |
| 通用 Research Intent Contract | [quantevo/p05t/intent_contract.py](../../quantevo/p05t/intent_contract.py) | 已完成 + 变异/等价测试通过 |
| 冻结统一评测器 `E_T-1.0` | [quantevo/p05t/evaluator_t.py](../../quantevo/p05t/evaluator_t.py) | 已完成（rolling corr `2.66e-15` 实盘通过） |
| 配对统计协议与独立六闸门 | [quantevo/p05t/stats_t.py](../../quantevo/p05t/stats_t.py) | 已完成 + 独立性单测通过 |
| Level 1–3 可进化策略 DSL 引擎 | [quantevo/p05t/policy_dsl.py](../../quantevo/p05t/policy_dsl.py) | 已完成（6 Hook 零 `exec` 沙箱） |
| 失败语料与零泄露 Evolution Memory | [quantevo/p05t/failure_corpus.py](../../quantevo/p05t/failure_corpus.py) | 已完成（24 条真实历史探索轨迹） |
| 候选注册、反投机、冻结守护与谱系 | [quantevo/p05t/candidate_registry.py](../../quantevo/p05t/candidate_registry.py) | 已完成 + 1 字节篡改拦截通过 |
| 真正由模型驱动的 Evolution Agent | [quantevo/p05t/evolution_agent.py](../../quantevo/p05t/evolution_agent.py) | 已完成（含 `B5` 匹配随机扰动） |
| Inner Loop 策略执行器 | [quantevo/p05t/inner_research.py](../../quantevo/p05t/inner_research.py) | 已完成（支持拒答与错误修复任务） |
| 3 层 8 能力多维任务集与能力指标 | [quantevo/p05t/tasks_t.py](../../quantevo/p05t/tasks_t.py) | 已完成（12 冻结题 0 历史碰撞） |
| 跨代进化总控与离线/云端入口 | [quantevo/p05t/live_runner_t.py](../../quantevo/p05t/live_runner_t.py) | 已完成（离线冒烟通过，云端待授权） |
| 自动化回归与变异测试套件 | [tests/test_p05t_autonomous_evolution.py](../../tests/test_p05t_autonomous_evolution.py) | **52/52 PASS（含 P05-Q/R/S/T）** |
