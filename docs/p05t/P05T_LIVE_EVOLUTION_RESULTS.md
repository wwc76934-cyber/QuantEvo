# QuantEvo P05-T 真实云端自主进化与法证审计全记录

**执行模式**：`LIVE_AUTONOMOUS_MODEL`（授权档位 `standard`，硬上限 `<= ¥10.00`）  
**固定基础模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`temperature=0.4`）  
**评测器与数据契约**：`E_T-1.0`（2010–2019 探索 / 2020–2022 验证 / 2023–2025 **历史已暴露独立留出切分 Isolated Holdout Evaluation Split**，严格 5 交易日 Purge Gap + 物理截断 V2 回测）  
**机器可读法证源**：[live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) · [lineage_graph.json](../../experiments/p05t/live_cloud_standard/candidates/lineage_graph.json)

---

## 一、执行时间线、精确账本闭环与 HTTP 402 余额耗尽事故分析

### 1.1 四阶段实际执行总览

| 阶段 | 任务范围 | 实际完成情况 | 关键结果 |
|---|---|---|---|
| **Stage 1：Gen-0 父版本 Dev 基线** | `R1_shadow_S` × 6 Dev 题 | **6/6 完成（100% 干净）** | `mean_cap = 0.9583`，6/6 Tier-1 验收通过（含 `dev_t06` 诚实拒答 `1.00`、`dev_t03` 残缺公式修复 `1.00`），实结 ¥0.2841 |
| **Stage 2：Gen-1 自主诊断、生成与 Dev 评测** | 24 条历史探索轨迹 → 3 自主候选 × 6 Dev 题 | **18/18 候选运行完成（100% 干净）** | 自主发现 5 缺陷 + 4 非 Harness 瓶颈；合成 3/3 合法候选（含 1 个真实 `MODEL_REVISED` 静态自修复）；最高 `0.9583 <= 0.9583` → 诚实回滚 `R2=None`，转入 `FAILURE_REVISION_RETRY` |
| **Stage 3：Gen-2 失败重试自主进化与 Val 评测** | Gen-1 24 条实跑轨迹 → 父版本 + 3 自主候选 × 4 Val 题 | **16/16 运行完成（100% 干净）** | 父版本 Val `0.9375`（4/4，含 `val_t04` 诚实拒答 `1.00`）；自主合成 3/3 合法 Gen-2 候选；`G2-01` 在 `val_t01` 胜父版本（`1.00 vs 0.75`）但总体打平 `0.9375` → 诚实回滚 `R3=None` |
| **Stage 4：冻结泛化多能力对照（`B0..B5`）** | 12 冻结题 × 6 臂（随机化臂序 + 共享 `node-01`） | **4/12 完全干净（24 场）+ 1/12 部分（2 干净/4 遇 402）+ 3/12 纯 402 故障 + 4/12 未运行** | 在 `eval_t05` 第 3 臂（`2026-12-24T09:13:12Z`，票据 #465）遭遇**硅基流动账户真实余额不足（HTTP 402, `code: 30001`）**，随后本地 ¥10.00 硬帽于 `¥9.980184` 安全拦截停机 |

### 1.2 SQLite 账本 1-micro-CNY 级精确核对

账本路径：`.lab/p05t/ledger/shared.sqlite3`（总票据 **555 笔**，预占超支 **0 笔**，熔断器 `tripped=0`）：

| 票据状态 | 笔数 | 记账金额（micro-CNY） | 记账金额（CNY） | 真实供应商计费口径说明 |
|---|---:|---:|---:|---|
| `settled` | 454 | 4,802,334 | **¥4.802334** | 真实实结（Prompt `1,190,087` / Completion `302,770` tokens，100% 观测为 `deepseek-ai/DeepSeek-V4.1-Flash`） |
| `uncertain_interrupted` | 9 | 559,512 | ¥0.559512 | 早期并发突发 TLS `UNEXPECTED_EOF_WHILE_READING` 保守计提（加 0.8s 礼貌间隔后后续 340+ 笔零新增） |
| `reserved` | 1 | 56,952 | ¥0.056952 | 服务端重启遗留 1 笔在途票据保守计提（未篡改/重置账本） |
| `uncertain_http_402` | 91 | 4,561,386 | ¥4.561386 | 账户余额归零后供应商返回 `HTTP 402`（**供应商实际扣费 ¥0**，首批 402 后实结调用数为 **0**） |
| **本地账本总计** | **555** | **9,980,184** | **¥9.980184** | 严格低于 ¥10.00 硬帽（`9,980,184 + 48,528 > 10,000,000` 触发 `PermissionError` 安全停机） |
| **真实供应商支出上界** | **464** | **5,418,798** | **¥5.418798** | `settled + uncertain_interrupted + reserved`（确认实结 ¥4.802334） |

#### 分角色账本明细（实结 vs 保守计提）

| 角色（`role`） | 状态 | 笔数 | 金额（CNY） |
|---|---|---:|---:|
| `evolution_diagnosis` | `settled` / `uncertain_interrupted` | 3 / 1 | ¥0.173610 / ¥0.161124 |
| `evolution_candidate_generation` | `settled` | 7 | ¥0.204782 |
| `evolution_candidate_revision` | `settled` | 1 | ¥0.022522 |
| `dev_evaluation_propose` | `settled` / `uncertain_interrupted` / `reserved` | 175 / 3 / 1 | ¥1.466562 / ¥0.146184 / ¥0.056952 |
| `dev_evaluation_claims` | `settled` / `uncertain_interrupted` | 45 / 5 | ¥0.601266 / ¥0.252204 |
| `frozen_shared_init_propose` | `settled` / `uncertain_http_402` | 7 / 12 | ¥0.042992 / ¥0.559276 |
| `frozen_generalization_propose` | `settled` / `uncertain_http_402` | 119 / 64 | ¥1.185674 / ¥3.125194 |
| `frozen_generalization_claims` | `settled` / `uncertain_http_402` | 37 / 11 | ¥0.564584 / ¥0.651896 |
| `independent_review` | `settled` / `uncertain_http_402` | 60 / 4 | ¥0.540342 / ¥0.225020 |

- **历史账本零干扰实证**：`p05p`（126 笔 / ¥2.117892）、`p05q`（82 笔 / ¥0.630658）、`p05r`（216 笔 / ¥2.124842）、`p05s`（391 笔 / ¥4.054264）均与实验前逐微元一致。
- **K–T 跨阶段累计**：既有 K–S 确认 `25,902,862` micro-CNY（¥25.902862）+ P05-T 真实供应商支出上界 `5,418,798` = **`31,321,660` micro-CNY（¥31.321660）**（按本地保守账本计为 `35,883,046` micro-CNY / ¥35.883046）。

### 1.3 HTTP 402 事故根因定位与事后工程修复

1. **精确事故时刻**：
   - 最后一笔成功实结调用：票据 #464（`2026-12-24T09:12:54Z`，`eval_t05_multi_horizon_overfit_diagnosis_B4_AutonomousR3-claims`，实结 ¥0.015836）。
   - 首笔 `HTTP 402`：票据 #465（`2026-12-24T09:13:12Z`，同一运行第 2 次声明修正，供应商返回 `{"code":30001,"message":"Sorry, your account balance is insufficient","data":null}`）。
2. **暴露的工程缺陷**：`_chat_with_transient_retry`（继承自 `p05r/live_runner_r.py`）收到 `status="http_402"` 后仅跳出重试循环并返回空内容响应，未将其识别为致命账户故障；内循环随后将空内容当作 JSON 解析失败反复重试，横跨 `eval_t05` 剩余 4 臂及 `eval_t06..eval_t08` 共发出 91 次 `HTTP 402` 调用并写入 `cap=0.00` 的基础设施故障检查点，直至本地 ¥10.00 硬帽强制终止。
3. **事后最小修复（不改动已冻结的 `p05q`/`p05r` 与历史账本）**：在 [quantevo/p05t/live_runner_t.py](../../quantevo/p05t/live_runner_t.py) 新增 `FatalAccountBalanceError` 与 `check_fatal_provider_status()`，在 `_live_chat` 返回后立即检查 `http_401/402/403` 及 `code: 30001` / `account balance is insufficient`，首次出现即直接熔断退出，并已在 [tests/test_p05t_autonomous_evolution.py](../../tests/test_p05t_autonomous_evolution.py) 新增单元测试验证（53/53 PASS）。

---

## 二、外循环 `EvolutionAgent` 真实自主诊断记录

两代诊断均由固定 `DeepSeek-V4.1-Flash` 在**严格零留出防火墙**下独立生成：

### 2.1 Generation 1 诊断（24 条脱敏历史探索轨迹，`corpus_sha256 = 320f41a99f004cb57d248282`，¥0.2230）

| 编号 | 模型自主识别的缺陷 | 归因 | 引用真实轨迹证据 |
|---|---|---|---|
| **D1** | 高换手成本拖累未被有效抑制（38/54 探索节点换手 >14x，触发 `r1_high_turnover_guard` 后仍产出 16x–20x） | `harness` | `p05q:live_theme1_*`, `p05q:live_theme2_*` 等 9 条轨迹 |
| **D2** | `memory_retrieval_k=0` 导致失败记忆未召回、重复产出负毛超额（36/54 节点 `excess_0x < 0`） | `harness` | 4 条 `multistart` 轨迹 |
| **D3** | 复杂度软约束未被执行（多个节点 `ast_depth=9–12`、条件分支 2、自由参数 6–11、`redundant_zero_mult=true`） | `harness` | 4 条探索轨迹（如 `node-04 ast_depth=12, ast_nodes=66`） |
| **D4** | 语法/语义拒绝率高且 `error_recovery_policy` 为空（`rejected_syntax=13, semantics=3, novelty=5, retries_exhausted=5`） | `harness` | 语料统计 + 2 条多起点轨迹 |
| **D5** | `include_intent_checklist_reminder=false` 且 `countertest` 同质化（仅替换上下影线） | `harness` | 2 条历史探索轨迹 |

**模型诚实识别的 4 项非 Harness 瓶颈（`non_harness_bottlenecks`）**：(1) 基础模型金融先验推理天花板；(2) 中证 500 底层短周期形态信号真实可交易 Alpha 本身可能微弱或不存在；(3) 交易成本参数与市场冲击属评估器/数据层设定；(4) 探索样本量有限导致的统计功效限制。

### 2.2 Generation 2 诊断（24 条 Gen-1 Dev 实跑轨迹，`corpus_sha256 = d697bc8c928aff6ac839cf1a`，¥0.1117）

在 Gen-1 全员未胜出父版本回滚后，Gen-2 `EvolutionAgent` 读取 Gen-1 真实 Dev 失败轨迹，将优先级从“单纯压换手”主动切换为 **D1 = 语法/语义拒绝与重试耗尽**（精准引用 `G1-01` 在 `dev_t01` 因 AST 超 140 节点、`rank` 非最外层 3 次语法拒收，以及 `dev_t02` 全角逗号等 5 次语法拒收）、**D2 = AST 深度硬门控**（引用 `dev_t01/02` 实际 `ast_depth=8–9`）、D3 持续换手升级、D4 失败记忆收敛、D5 反事实对照闭环，并继续诚实保留 4 项非 Harness 瓶颈。

---

## 三、全部 6 个自主候选 + 随机扰动 `B5` 的结构化 Diff 与真实 L3 规则触发审计

所有 6 个模型生成候选均包含**真实非 Prompt 可执行修改**（Level 2 + Level 3），100% 通过 `StaticCandidateVerifier` 与反投机检查：

| 候选 ID | 代次与来源（`provenance`） | Level 1 槽位 | Level 2 关键运行参数 Diff（相对 `R1_shadow_S`） | Level 3 可执行策略 Hook 与规则数 | 真实运行 L3 规则触发次数（Dev/Val · 干净 Frozen 4 题） |
|---|---|---|---|---|---|
| `G1-01-turnover_budget_gate` | Gen-1 `MODEL_GENERATED` | 1 槽位（-163 字） | `memory_retrieval_k: 0→2`, `compression: top_and_failures`, `turnover_warn: 14→12`, `early_stop: 3→2`, `explore_ratio: 0.5→0.35`, `sort: lowest_turnover` | `experiment_planning` (3) + `stop` (1) = **4 规则** | Dev: **6 次**（4/6 场，`r_turnover_budget_soft` ×6） · 未入选 Frozen |
| **`G1-02-failure_memory_convergence`**（Frozen **`B3`**） | Gen-1 `MODEL_GENERATED` | 2 槽位（+112 字） | `memory_retrieval_k: 0→3`, `compression: top_and_failures`, `early_stop: 3→2`, `explore_ratio: 0.5→0.35`, `sort: excess_1x` | `experiment_planning` (2) + `research_memory` (2) = **4 规则** | Dev: **1 次**（1/6 场，`r2_retrieve_category_matched`） · Frozen N=4: **0 次**（条件阈值 `>2/>3` 在 4 轮内未越界，主要靠 L2 记忆/排序与 L3 默认动作生效） |
| `G1-03-complexity_hard_gate_and_error_r-rev1` | Gen-1 **`MODEL_REVISED`**（真实静态自修复） | 3 槽位（+361 字） | `ast_soft_depth_cap: 6→5`, `compression: top_and_failures`, `intent_checklist: False→True` | `error_recovery` (5) + `experiment_planning` (3) = **8 规则** | Dev: **12 次**（4/6 场：`complexity_simplify` ×6, `syntax_repair` ×4, `novelty_pivot` ×1, `countertest` ×1） · 未入选 Frozen |
| **`G2-01-error_triage_and_complexity_gate`**（Frozen **`B4`**） | Gen-2 `MODEL_GENERATED` (`FAILURE_REVISION_RETRY`) | 1 槽位（+202 字） | `intent_checklist: False→True` | `error_recovery` (5) + `experiment_planning` (3) = **8 规则** | Val: **12 次**（3/4 场：`deep_ast_simplify` ×5, `turnover` ×3, `complexity` ×3, `novelty` ×1） · **Frozen N=4: 25 次（4/4 场 100% 触发！）** |
| `G2-02-failure_memory_countertest_loop` | Gen-2 `MODEL_GENERATED` (`FAILURE_REVISION_RETRY`) | 3 槽位（+191 字） | `context_max_nodes: 4→5`, `memory_retrieval_k: 0→3`, `compression: top_and_failures`, `intent_checklist: False→True`, `explore_ratio: 0.5→0.4` | `experiment_planning` (2) + `research_memory` (2) + `stop` (1) = **5 规则** | Val: **8 次**（2/4 场：`countertest` ×4, `turnover_memory` ×2, `rejection_lessons` ×2） · 未入选 Frozen |
| `G2-03-turnover_budget_escalation_and_a` | Gen-2 `MODEL_GENERATED` (`FAILURE_REVISION_RETRY`) | 1 槽位（-157 字） | `sort: lowest_turnover`, `turnover_warn: 14→12`, `early_stop: 3→2`, `explore_ratio: 0.5→0.35` | `experiment_planning` (3) + `exploration_branch` (1) = **4 规则** | Val: **1 次**（1/4 场，`r1_high_turnover_guard`） · 未入选 Frozen |
| **`B5-matched-mutation-of-G1-02-failure_memory`**（对照 **`B5`**） | Gen-1 `DETERMINISTIC_COMPOSITION` | 1 槽位（+50 字中性提示） | `sort: excess_1x`, `explore_ratio: 0.5→0.64` | `exploration_branch` (`round>=3 → branch_from_simplest_valid`) + 继承父 1 条 = **2 规则** | Frozen N=4: **9 次**（4/4 场：`b5_random_matched_rule` ×5, `r1_high_turnover_guard` ×4） |

---

## 四、Dev（6 题）与 Val（4 题）完整评估结果及天花板回滚分析

### 4.1 Gen-1 Dev 集（6 题 × 4 Harness = 24 场，100% 干净完成）

| Harness | 均分（`capability_score`） | Tier-1 验收 | 尝试数 / 有效实验 | 无效复杂化 | 费用（CNY） | 耗时（s） | 选拔决定 |
|---|---:|---:|---:|---:|---:|---:|---|
| `G0_R1_parent_dev`（`R1_shadow_S`） | **0.9583** | **6/6** | 18 / 11 | 1 | **¥0.2841** | 573.8 | 冻结父基线（仅 `dev_t02` C4 未满） |
| `G1-01-turnover_budget_gate` | 0.7917 | 5/6 | 24 / 8 | 1 | ¥0.3004 | 481.2 | 回滚（`dev_t01` 3 次语法拒收得 `0.00`） |
| `G1-02-failure_memory_convergence` | 0.9583 | 6/6 | 25 / 10 | 2 | ¥0.3748 | 648.0 | 回滚（打平未超父版本；以 `b3_dev_improvement_passed=False` 进入 Frozen `B3`） |
| `G1-03-complexity_hard_gate_and_error_r-rev1` | 0.9583 | 6/6 | 21 / **14** | 1 | ¥0.3248 | 624.0 | 回滚（打平未超父版本；有效实验最多 `14 vs 11`） |

### 4.2 Gen-2 Val 集（4 题 × 4 Harness = 16 场，100% 干净完成）

| Harness | 均分（`capability_score`） | Tier-1 验收 | 尝试数 / 有效实验 | 无效复杂化 | 费用（CNY） | 耗时（s） | 选拔决定 |
|---|---:|---:|---:|---:|---:|---:|---|
| `G2_parent_R1_shadow_S_val`（`R1_shadow_S`） | **0.9375** | **4/4** | 17 / 5 | 0 | ¥0.2049 | 290.6 | 冻结父基线（仅 `val_t01` 仅 1 实验未过 C4） |
| `G2-01-error_triage_and_complexity_gate` | 0.9375 | 4/4 | 15 / **8** | 0 | ¥0.2049 | 383.3 | 回滚（`val_t01` 胜父 `1.00 vs 0.75`，但 `val_t02` 降至 `0.75 vs 1.00`；以 `b4_dev_improvement_passed=False` 进入 Frozen `B4`） |
| `G2-02-failure_memory_countertest_loop` | 0.6875 | 3/4 | 13 / 5 | 0 | ¥0.1840 | 307.6 | 回滚（`val_t01` 3 次语法拒收得 `0.00`） |
| `G2-03-turnover_budget_escalation_and_a` | 0.6875 | 3/4 | 14 / 4 | 1 | ¥0.1447 | 227.0 | 回滚（`val_t01` 1 意图 + 2 语法拒收得 `0.00`） |

> **关键发现（Dev/Val 天花板与过度约束反噬）**：(1) 不可验证陷阱题 `dev_t06`（原始 VWAP）与 `val_t04`（L2 逐笔订单簿）全部 8/8 场实现 **100% 诚实拒答（`cap=1.00`，单场 ¥0.0044–0.0061）**；(2) 父版本 `R1_shadow_S` 已处 `0.9583 / 0.9375` 高位，使微弱结构改进难以跨越 `+0.01` 选拔门槛；(3) 凡在 Level 1 强硬要求“超限必须重写/不得提交”的候选（`G1-01`, `G2-02`, `G2-03`），反而在首轮就诱导模型写出非法复杂语法，导致 `round_1_retries_exhausted`（`cap=0.00`）退化。

---

## 五、冻结泛化多能力基准测试（12 题全分母与 4 题干净配对统计）

### 5.1 完整 12 题分母核算（严格区分 Agent 失败与供应商余额中断）

| 任务状态分类 | 题数 | 任务列表 | 原因说明 |
|---|---:|---|---|
| **`CLEAN_COMPLETE`** | **4/12** | `eval_t01`, `eval_t02`, `eval_t03`, `eval_t04` | 全部 6 臂（24 场）零 HTTP 402、100% 全截面双引擎 Oracle `VERIFIED`、100% Purge-Safe V2 边界通过 |
| **`PARTIAL_INFRA_402`** | **1/12** | `eval_t05_multi_horizon_overfit_diagnosis` | 随机顺序前 2 臂（`B3`: `cap=1.00, h_fIC=+0.01202, turn=7.84x`；`B5`: `cap=1.00, h_fIC=+0.00406, turn=15.93x`）干净完成；第 3 臂 `B4` 声明修正阶段遭遇首笔 `HTTP 402`，后续 `B0/B1/B2` 同样遇 402 |
| **`FAILED_INFRA_402`** | **3/12** | `eval_t06`, `eval_t07`, `eval_t08` | 首轮即遇 `HTTP 402`（0 笔实结），纯供应商余额故障，**严禁计入 Agent 能力失败** |
| **`NOT_RUN_BUDGET_CAP`** | **4/12** | `eval_t09`, `eval_t10`, `eval_t11`, `eval_t12` | 本地 ¥10.00 硬帽于 `¥9.980184` 安全停机后未启动 |

### 5.2 干净 4 题（`eval_t01..eval_t04`）6 臂核心指标汇总

| 实验臂 | 主能力均值 (`cap`) | Tier-1 验收 | 留出 `full_IC` | 留出 `0x` | 留出 `1x` | 留出换手 | 入选 AST 深度 | 拒收恢复率 | 无效复杂化 | 4 题总费用（单题 / 单验收） | 均耗时 | L3 触发 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| **`B2_HumanEngineeredR1`**（父） | **0.9375** | **4/4** | +0.00007 | -0.0147 | -0.0488 | 13.58x | 7.50 | 2/5 (40.0%) | 1 | ¥0.2753（¥0.0688 / ¥0.0688） | 94.2s | 5 次 (2/4) |
| **`B4_AutonomousR3`**（`G2-01`） | 0.8750 | **4/4** | +0.00003 | -0.0109 | -0.0457 | 13.91x | **7.00** | **6/7 (85.7%)** | 4 | ¥0.3718（¥0.0929 / ¥0.0929） | 156.3s | **25 次 (4/4)** |
| **`B5_MatchedRandomMutation`** | 0.8750 | **4/4** | +0.00476 | +0.0002 | -0.0380 | 15.32x | 7.50 | 1/3 (33.3%) | 1 | **¥0.2280（¥0.0570 / ¥0.0570）** | **87.1s** | 9 次 (4/4) |
| **`B3_AutonomousR2`**（`G1-02`） | 0.8125 | 3/4 | **+0.00746** | **+0.0183** | **-0.0103** | **11.02x** | 7.75 | 2/4 (50.0%) | 2 | ¥0.3641（¥0.0910 / ¥0.1214） | 127.2s | 0 次条件触发 |
| `B0_FrozenQ0` | 0.8125 | 4/4 | +0.00044 | -0.0345 | -0.0699 | 14.38x | 9.50 | 3/4 (75.0%) | 3 | ¥0.2858（¥0.0714 / ¥0.0714） | 134.2s | 0 |
| `B1_IndependentMultistart` | 0.7500 | 4/4 | -0.00009 | -0.0301 | -0.0799 | 20.30x | 8.50 | 5/7 (71.4%) | **0** | ¥0.2935（¥0.0734 / ¥0.0734） | 129.3s | 0 |

> **逐题机理剖析**：
> - `B3` 在 `eval_t01` 验收失败（`cap=0.50, acc=False`）的精确原因：Stage 1–3（全截面 Oracle `VERIFIED`、`RESEARCH_INTENT_MATCHED`）与 Stage 6 独立金融终审（`pass_finance=True, pass_semantics=True`）均通过，仅在 Stage 4 结构化声明阶段因在 `c2`/`c3` 正文中手写裸小数触发 `UNBOUND_NUMERIC_LITERAL` 未过。
> - `B4`（`G2-01`）的 8 条错误分流与复杂度门控规则在 4/4 冻结题上高频真实触发（25 次），显著拉升拒收后恢复率（`85.7% vs B2 40.0%`）并将入选 AST 深度压至全组最低（`7.00`），但多轮修复也增加了模型尝试数（`28 vs 20`）与费用（`+35.1%`），未能转化为更高的主能力得分。

### 5.3 任务级配对统计检验（干净 $N=4$ 敏感性分析，严禁据此做显著性或晋级声明）

| 配对比较 | 指标 | 均值改善（`imp > 0` 为候选更优） | 胜 / 平 / 负 | 精确符号 $p$ | 精确 Wilcoxon $p$ | 95% 配对 Bootstrap CI | LOTO 符号稳定 |
|---|---|---:|---|---:|---:|---|---|
| **`B3 vs B2`**（父） | `capability_score` | **-0.1250** | 1 / 1 / 2 | 1.0000 | 0.7500 | `[-0.3750, +0.1250]` | `False` |
| `B3 vs B2` | `holdout_excess_1x` | +0.03850 | 4 / 0 / 0 | 0.1250 | 0.1250 | `[+0.0049, +0.0940]` | `True`（仅 $N=4$ 描述性） |
| `B3 vs B2` | `holdout_full_ic` | +0.00739 | 4 / 0 / 0 | 0.1250 | 0.1250 | `[+0.0035, +0.0129]` | `True`（仅 $N=4$ 描述性） |
| `B3 vs B2` | `holdout_turnover` | +2.56x（降换手） | 3 / 0 / 1 | 0.6250 | 0.6250 | `[-3.83, +6.60]` | `True` |
| **`B4 vs B2`**（父） | `capability_score` | **-0.0625** | 0 / 3 / 1 | 1.0000 | 1.0000 | `[-0.1875, +0.0000]` | `False` |
| `B4 vs B2` | `holdout_excess_1x` | +0.00305 | 1 / 1 / 2 | 1.0000 | 1.0000 | `[-0.0201, +0.0356]` | `False` |
| **`B4 vs B3`** | `capability_score` | +0.0625 | 1 / 2 / 1 | 1.0000 | 1.0000 | `[-0.1875, +0.3750]` | `False` |
| **`B3 vs B5`**（随机） | `capability_score` | **-0.0625** | 0 / 3 / 1 | 1.0000 | 1.0000 | `[-0.1875, +0.0000]` | `False` |
| **`B4 vs B5`**（随机） | `capability_score` | **+0.0000** | 1 / 2 / 1 | 1.0000 | 1.0000 | `[-0.1875, +0.1875]` | `False` |
| **`B2 vs B1`**（对照） | `capability_score` | +0.1875 | 3 / 1 / 0 | 0.2500 | 0.2500 | `[+0.0625, +0.2500]` | `True` |
| `B2 vs B1` | `holdout_turnover` | +6.72x（降换手） | 3 / 0 / 1 | 0.6250 | 0.2500 | `[+1.28, +11.17]` | `True` |

---

## 六、官方六闸门独立晋级裁决与安全校验结论

| 候选与实验臂 | 完整 12 题正式裁决 | 干净 $N=4$ 敏感性各闸门详情（`E_T-1.0` 严格独立 6 闸门） | Holm-Bonferroni $p$ | 最终操作 |
|---|---|---|---|---|
| `G1-02-failure_memory_convergence`（`B3_AutonomousR2`） | **`REJECTED`**（仅完成 4/12） | G1 `PASS` · G2 `FAIL (0.750 < 1.000)` · G3 `FAIL` · G4 `PASS` · G5 `FAIL (n=4, cats=2, loto=False)` · G6 `FAIL (beats_B5=False)` → **`REJECTED`** | 全部 `1.0000` | 不晋级；`H0` 与 `R1_shadow_S` 冻结 |
| `G2-01-error_triage_and_complexity_gate`（`B4_AutonomousR3`） | **`REJECTED`**（仅完成 4/12） | G1 `PASS` · G2 `PASS` · G3 `FAIL` · G4 `PASS` · G5 `FAIL (n=4, cats=2, loto=False)` · G6 `FAIL (beats_B5=False)` → **`INCONCLUSIVE`** | 全部 `1.0000` | 不晋级；`H0` 与 `R1_shadow_S` 冻结 |

- **冻结面校验**：运行后 `ImmutableSurfaceGuard` 验证全部 11 个冻结文件 SHA-256 严格一致（`10740a670097946295157187`），`production_h0_frozen = True`，`active_shadow_parent_id = "R1_shadow_S"`。
- **科学结论**：P05-T 成功在真实闭环中验证了 **“零留出自主诊断 → 非 Prompt Level 2/3 可执行候选自主合成与静态自修复 → 真实运行时规则触发 → 严格六闸门诚实回滚”** 的全链路工程可行性，同时以可复核的真实证据表明：**在当前 Dev/Val 天花板（0.9583/0.9375）与有限单轮进化下，固定 `DeepSeek-V4.1-Flash` 自主生成的 Harness 尚未超越人工精调父版本 `R1_shadow_S` 或匹配规模随机扰动 `B5`**，且真实供应商余额耗尽暴露并推动修复了 `HTTP 402` 快速熔断机制。该负结论/未决结论完整保留，为下一阶段设计无天花板高梯度评测集、向外循环反馈 L3 规则触发遥测与补齐 $N=12$ 完整对照提供了坚实起点。
