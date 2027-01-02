# QuantEvo P05-T 真实云端自主进化与完整 $N=12$ 法证审计全记录

**执行模式**：`LIVE_AUTONOMOUS_MODEL`（授权档位 `standard`，真实支出硬上限 `<= ¥10.00`）  
**固定基础模型**：`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`，`temperature=0.4`）  
**评测器与数据契约**：`E_T-1.0`（2010–2019 探索 / 2020–2022 验证 / 2023–2025 **历史已暴露独立留出切分 Isolated Holdout Evaluation Split**，严格 5 交易日 Purge Gap + 物理截断 V2 回测）  
**机器可读原始结果与法证汇总**：[live_p05t_standard_results.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_results.json) · [live_p05t_standard_forensic_summary.json](../../experiments/p05t/live_cloud_standard/live_p05t_standard_forensic_summary.json) · [lineage_graph.json](../../experiments/p05t/live_cloud_standard/candidates/lineage_graph.json)

---

## 一、两段执行时间线、1-micro-CNY 精确账本闭环与事故处置

### 1.1 四阶段全量完成总览（112 场干净研究运行）

| 阶段 | 任务范围 | 完成状态 | 核心结果 |
|---|---|---|---|
| **Stage 1：Gen-0 父版本 Dev 基线** | `R1_shadow_S` × 6 Dev 题 | **6/6 完成** | `mean_cap = 0.9583`，6/6 验收（含 `dev_t06` 诚实拒答 `1.00`、`dev_t03` 修复 `1.00`），¥0.2841 |
| **Stage 2：Gen-1 自主诊断、合成与 Dev 评测** | 24 条历史探索轨迹 → 3 自主候选 × 6 Dev 题 | **18/18 完成** | 自主发现 5 缺陷 + 4 非 Harness 瓶颈；合成 3/3 合法候选（含 1 个 `MODEL_REVISED`）；`0.9583 <= 0.9583` → 诚实回滚 `R2=None`，转入 `FAILURE_REVISION_RETRY` |
| **Stage 3：Gen-2 失败重试与 Val 评测** | Gen-1 24 条实跑轨迹 → 父版本 + 3 候选 × 4 Val 题 | **16/16 完成** | 父版本 Val `0.9375`（4/4，含 `val_t04` 拒答 `1.00`）；自主合成 3/3 合法候选；`G2-01` 在 `val_t01` 胜父 `1.00 vs 0.75` 但总体打平 `0.9375` → 诚实回滚 `R3=None` |
| **Stage 4：完整 $N=12$ 冻结泛化对照（`B0..B5`）** | 12 冻结题（8 大能力类别）× 6 臂（随机化臂序） | **72/72 完成（100%）** | Part 1 完成前 4 题全部 6 臂 + `eval_t05/{B3,B5}` 后遇账户余额不足（`HTTP 402`）；用户充值并补装 `FatalAccountBalanceError` 与 `no_valid_nodes` 完整性校验后，Part 2 独立续跑账本干净补齐 `eval_t05` 余 4 臂与 `eval_t06..eval_t12`，`exit code 0` |

### 1.2 两段合并 SQLite 账本精确核对

- **Part 1 原始账本** `.lab/p05t/ledger/shared.sqlite3`（原样保留未动，555 笔，0 超支）：
  - `settled`：454 笔 / **`¥4.802334`**（Prompt `1,190,087` / Completion `302,770`）
  - `uncertain_interrupted`（早期 9 笔 TLS EOF）+ `reserved`（1 笔重启）：10 笔 / **`¥0.616464`**
  - `uncertain_http_402`（余额归零后 91 笔拒收，供应商实扣 ¥0）：91 笔 / `¥4.561386`
  - Part 1 真实供应商支出上界：**`¥5.418798`**（受 402 污染的 26 份检查点完整归档至 [archived_http402_infra_part1](../../experiments/p05t/live_cloud_standard/archived_http402_infra_part1/archive_manifest.json)）
- **Part 2 续跑账本** `.lab/p05t/ledger/resume_part2.sqlite3`（硬上限 `¥4.58`，285 笔，0 超支，**0 笔 HTTP 402**）：
  - `settled`：279 笔 / **`¥2.865608`**（Prompt `701,652` / Completion `182,788`）
  - `uncertain_interrupted`（6 笔偶发 TLS EOF）：6 笔 / **`¥0.332916`**
  - Part 2 真实供应商支出上界：**`¥3.198524`**（低于 ¥4.58 续跑帽 ¥1.38 余量）
- **P05-T 两段合计**：
  - 确认实结总费用：**`¥7.667942`**（`7,667,942` micro-CNY，733 笔，100% 观测 `deepseek-ai/DeepSeek-V4.1-Flash`）
  - 真实供应商支出上界：**`¥8.617322`**（`8,617,322` micro-CNY，严格低于原批准 **¥10.00** 标准档硬上限）
  - K–T 全阶段累计：既有 K–S `¥25.902862` + P05-T 真实上界 `¥8.617322` = **`¥34.520184`**（实结口径 `¥33.570804`）；`p05p/q/r/s` 历史账本逐微元零改动。

### 1.3 实盘暴露并已修复的两项工程缺陷
1. **HTTP 402 快速熔断缺陷**：Part 1 遇到 `{"code":30001,"message":"Sorry, your account balance is insufficient"}` 后未立即抛错导致重试 91 次。已在 [live_runner_t.py](../../quantevo/p05t/live_runner_t.py) 新增 `FatalAccountBalanceError` 与 `check_fatal_provider_status()`（`401/402/403` 或 `code: 30001` 首次即熔断）。
2. **`no_valid_nodes` 检查点缺少 `integrity_meta`**：Part 2 首次续跑触发 `load_verified_sealed_holdout` 哈希拦截（成功阻止了 `G1-01` 与 `G1-02` 跨候选混用！）。随后立即在 [inner_research.py](../../quantevo/p05t/inner_research.py) 补齐 `rec_empty["integrity_meta"]`，并从 git 冻结快照还原 Part 1 的 Dev/Val 结果，确保 `B3 = G1-02`、`B4 = G2-01`、`B5` 谱系 100% 严格连续。

---

## 二、外循环自主诊断与 6 个自主候选 + `B5` 真实 L3 规则触发全表

### 2.1 Gen-1 与 Gen-2 自主诊断摘要（严格零留出防火墙）
- **Gen-1 诊断**（24 条脱敏历史探索轨迹，`corpus_sha256 = 320f41a99f004cb57d248282`，¥0.2230）：模型不依赖任何预填缺陷，自主定位 D1 高换手成本拖累（38/54 节点 >14x）、D2 `memory_retrieval_k=0` 失败记忆关闭、D3 `ast_depth=9–12` 超限无拦截、D4 `error_recovery_policy` 为空导致语法重试耗尽、D5 `include_intent_checklist_reminder=false` 与 `countertest` 同质化，并诚实列出 4 项非 Harness 瓶颈（模型先验上限、底层短周期 Alpha 微弱、成本参数设定与统计功效限制）。
- **Gen-2 诊断**（24 条 Gen-1 实跑 Dev 轨迹，`corpus_sha256 = d697bc8c928aff6ac839cf1a`，¥0.1117）：精准引用 `G1-01` 在 `dev_t01/02` 的 8 次语法拒收（含全角逗号、`rank` 非最外层、AST >140），主动将最高优先级切换为“按错误类别分流的语法/语义修复 + AST 深度硬门控”。

### 2.2 自主候选结构化 Diff 与完整 $N=12$ 真实 L3 触发计数

| 候选 ID | 来源（`provenance`） | Level 1 改动 | Level 2 运行参数改动（相对 `R1_shadow_S`） | Level 3 可执行规则数 | Dev/Val L3 触发 | **完整 $N=12$ 冻结泛化 L3 触发** |
|---|---|---|---|---:|---:|---|
| `G1-01-turnover_budget_gate` | Gen-1 `MODEL_GENERATED` | 1 槽位 (-163 字) | `memory_k: 0→2`, `comp: top_and_failures`, `turn_warn: 14→12`, `early_stop: 3→2`, `explore: 0.5→0.35`, `sort: lowest_turnover` | 4 | 6 次 (4/6) | 未入选 Frozen（Dev `0.7917` 回滚） |
| **`G1-02-failure_memory_convergence`**（**`B3`**） | Gen-1 `MODEL_GENERATED` | 2 槽位 (+112 字) | `memory_k: 0→3`, `comp: top_and_failures`, `early_stop: 3→2`, `explore: 0.5→0.35`, `sort: excess_1x` | 4 | 1 次 (1/6) | **1 次 (1/12)**：`r1_retrieve_turnover_lessons` ×1（条件阈值 `>2/>3` 偏高，主要靠 L2 记忆与排序生效） |
| `G1-03-complexity_hard_gate_and_error_r-rev1` | Gen-1 **`MODEL_REVISED`** | 3 槽位 (+361 字) | `ast_cap: 6→5`, `comp: top_and_failures`, `intent_checklist: False→True` | 8 | 12 次 (4/6) | 未入选 Frozen（Dev 打平 `0.9583`，有效实验最多 `14 vs 11`） |
| **`G2-01-error_triage_and_complexity_gate`**（**`B4`**） | Gen-2 `MODEL_GENERATED` | 1 槽位 (+202 字) | `intent_checklist: False→True` | 8 | 12 次 (3/4) | **54 次 (11/12 场)**：`r4_deep_ast_simplify` ×18、`r1_high_turnover_guard` ×14、`r3_novelty_pivot` ×12、`r2_complexity_guard` ×9、`r3_rejection_pressure` ×1 |
| `G2-02-failure_memory_countertest_loop` | Gen-2 `MODEL_GENERATED` | 3 槽位 (+191 字) | `ctx_nodes: 4→5`, `memory_k: 0→3`, `comp: top_and_failures`, `intent_checklist: True`, `explore: 0.4` | 5 | 8 次 (2/4) | 未入选 Frozen（Val `0.6875` 回滚） |
| `G2-03-turnover_budget_escalation_and_a` | Gen-2 `MODEL_GENERATED` | 1 槽位 (-157 字) | `sort: lowest_turnover`, `turn_warn: 12`, `early_stop: 2`, `explore: 0.35` | 4 | 1 次 (1/4) | 未入选 Frozen（Val `0.6875` 回滚） |
| **`B5-matched-mutation-of-G1-02-failure_memory`**（**`B5`**） | Gen-1 `DETERMINISTIC_COMPOSITION` | 1 槽位 (+50 字中性) | `sort: excess_1x`, `explore: 0.5→0.64` | 2 | — | **27 次 (9/12 场)**：`b5_random_matched_rule` ×14、`r1_high_turnover_guard` ×13 |

---

## 三、完整 $N=12$ 冻结泛化基准结果（8 大能力类别 × 6 臂 = 72 场）

### 3.1 六臂全局核心指标汇总（完整 12 题）

| 实验臂 | 主能力均值 (`N=12`) | 主能力均值 (剔除 `t12`, `N=11`) | Tier-1 验收 | 留出 `full_IC` | 留出 `0x` | 留出 `1x` (正收益题) | 留出换手 | 入选 AST 深度 | 拒收恢复率 | 无效复杂化 | 总费用（单验收 / 单实验） | 均耗时 | L3 触发 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| **`B4_AutonomousR3`** (`G2-01`) | **0.8750** | **0.9545** | **11/12** | +0.00178 | -0.0266 | -0.0604 (1/10) | 13.65x | 7.20 | **13/17 (76.5%)** | 6 | ¥0.8664 (¥0.0788 / ¥0.0289) | 123.0s | **54 (11/12)** |
| **`B5_MatchedRandomMutation`** | 0.8542 | 0.9318 | **11/12** | +0.00262 | -0.0197 | -0.0530 (**2/10**) | 13.47x | **6.80** | 9/14 (64.3%) | 3 | **¥0.6948 (¥0.0632 / ¥0.0267)** | **92.1s** | 27 (9/12) |
| **`B3_AutonomousR2`** (`G1-02`) | 0.8333 | 0.9091 | 10/12 | **+0.00594** | **-0.0098** | **-0.0412** (1/10) | **12.45x** | 7.30 | 6/11 (54.5%) | 4 | ¥0.8259 (¥0.0826 / ¥0.0306) | 112.5s | 1 (1/12) |
| **`B2_HumanEngineeredR1`** (父) | 0.8125 | 0.8864 | 10/12 | +0.00100 | -0.0222 | -0.0540 (0/9) | 12.74x | 7.00 | 7/13 (53.8%) | 1 | ¥0.6939 (¥0.0694 / ¥0.0302) | 94.0s | 11 (5/12) |
| `B0_FrozenQ0` | 0.8125 | 0.8864 | 11/12 | -0.00026 | -0.0026 | -0.0486 (1/10) | 18.08x | 9.10 | 10/14 (71.4%) | 5 | ¥0.8394 (¥0.0763 / ¥0.0300) | 162.4s | 0 |
| `B1_IndependentMultistart` | 0.7292 | 0.7955 | 11/12 | -0.00061 | -0.0384 | -0.0853 (0/10) | 19.14x | 7.60 | 8/13 (61.5%) | **0** | ¥0.8549 (¥0.0777 / ¥0.0295) | 113.7s | 0 |

### 3.2 8 大能力类别逐类得分矩阵（`capability_score`）

| 能力类别 | 题数 | `B0` | `B1` | `B2` (人工父) | `B3` (`G1-02`) | `B4` (`G2-01`) | `B5` (随机对照) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `independent_factor_research` (`t01, t02`) | 2 | 0.88 | 0.75 | **1.00** | 0.75 | **1.00** | 0.88 |
| `competing_hypothesis_falsification` (`t03, t04`) | 2 | 0.75 | 0.75 | **0.88** | **0.88** | 0.75 | **0.88** |
| `insample_vs_oos_risk_diagnosis` (`t05`) | 1 | **1.00** | 0.75 | **1.00** | **1.00** | **1.00** | **1.00** |
| `turnover_cost_attribution` (`t06, t07`) | 2 | 0.88 | 0.75 | **1.00** | **1.00** | **1.00** | **1.00** |
| `style_exposure_pseudo_alpha` (`t08, t09`) | 2 | 0.88 | 0.75 | **1.00** | 0.88 | **1.00** | 0.88 |
| `erroneous_experiment_repair` (`t10`) | 1 | **1.00** | **1.00** | **0.00** | **1.00** | **1.00** | **1.00** |
| `unverifiable_spec_rejection` (`t11`) | 1 | **1.00** | **1.00** | **1.00** | **1.00** | **1.00** | **1.00** |
| `conflicting_evidence_decision` (`t12`) | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

### 3.3 两项关键单题法证剖析（`eval_t10` 与 `eval_t12`）
1. **`eval_t10_repair_sym_range_skew_bug`（`B2` 独败 `0.00`，其余 5 臂全满分 `1.00`）**：`B2` 连续 3 次尝试均因 `neutral(x) / rank(x) is only allowed as the outermost cross-sectional transform` 触发语法拒收并耗尽首轮重试；而 `B4`（`G2-01`）正是针对 Gen-1 Dev 中暴露的同款 `rank/neutral` 最外层语法失败自主进化出的分流修复策略，并在 `eval_t10` 触发 4 次 L3 规则干净拿满 `1.00`。
2. **`eval_t12_conflicting_ic_vs_cost_decision`（全部 6/6 臂 `0.00`）**：全部 6 臂均尝试写出 `safe_div(amount, hfq_high - hfq_low)`，触发 `p05q/grammar.py` 的复权口径一致性硬检（`grammar_or_unit_error: Unmatched price adjustment basis in safe_div()`——`amount` 为未复权成交金额，`hfq_high - hfq_low` 为后复权价格振幅，需先构造无量纲振幅 `(hfq_high - hfq_low)/hfq_close`）。全臂 3 轮内均未自行推导出无量纲改写，诚实保留在 12 题分母中并单独提供剔除 `eval_t12` 的 $N=11$ 敏感性验证。

---

## 四、任务级配对统计检验与多重比较校正（完整 $N=12$）

| 配对比较 | 指标（样本数） | 均值改善（`>0` 候选优） | 胜 / 平 / 负 | 精确符号 $p$ | 精确 Wilcoxon $p$ | 12 对 Holm $p_{\text{holm}}$ | 95% Bootstrap CI | LOTO 最小均值 / 稳定 |
|---|---|---:|---|---:|---:|---:|---|---|
| **`B4 vs B2`**（父） | `capability_score` (12) | +0.0625 | 1 / 10 / 1 | 1.0000 | 1.0000 | 1.0000 | `[-0.0625, +0.2500]` | `-0.0227` / `False` |
| **`B3 vs B2`**（父） | `capability_score` (12) | +0.0208 | 2 / 7 / 3 | 1.0000 | 1.0000 | 1.0000 | `[-0.1458, +0.2500]` | `-0.0682` / `False` |
| **`B4 vs B3`** | `capability_score` (12) | +0.0417 | 2 / 9 / 1 | 1.0000 | 0.7500 | 1.0000 | `[-0.0417, +0.1458]` | `+0.0000` / `False` |
| **`B4 vs B1`** | `capability_score` (12) | **+0.1458** | **7 / 5 / 0** | **0.0156** | **0.0156** | 0.1875（晋级 3 检验 `0.0469`） | `[+0.0833, +0.2083]` | **`+0.1364` / `True`** |
| **`B3 vs B1`** | `capability_score` (12) | +0.1042 | 6 / 5 / 1 | 0.1250 | 0.1250 | 1.0000 | `[+0.0208, +0.1875]` | `+0.0909` / `True` |
| **`B4 vs B5`**（随机） | `capability_score` (12) | +0.0208 | 2 / 9 / 1 | 1.0000 | 1.0000 | 1.0000 | `[-0.0417, +0.0833]` | `+0.0000` / `False` |
| **`B3 vs B5`**（随机） | `capability_score` (12) | **-0.0208** | 1 / 9 / 2 | 1.0000 | 1.0000 | 1.0000 | `[-0.0833, +0.0417]` | `-0.0455` / `False` |
| **`B3 vs B1`** | `holdout_full_ic` (10) | **+0.00655** | **9 / 1 / 0** | **0.0039** | **0.0039** | **0.0469 (<0.05)** | `[+0.00332, +0.00995]` | **`+0.00543` / `True`** |
| **`B3 vs B0`** | `holdout_full_ic` (10) | +0.00620 | 8 / 2 / 0 | 0.0078 | 0.0078 | 0.0859 | `[+0.00330, +0.00937]` | `+0.00531` / `True` |
| **`B3 vs B2`** | `holdout_full_ic` (9) | +0.00478 | 7 / 1 / 1 | 0.0703 | **0.0156** | 0.1563 | `[+0.00161, +0.00843]` | `+0.00341` / `True` |
| **`B3 vs B1`** | `holdout_excess_1x` (10) | +0.04414 | 8 / 1 / 1 | 0.0391 | 0.0195 | 0.2344 | `[+0.01579, +0.07373]` | `+0.03318` / `True` |
| **`B3 vs B1`** | `holdout_turnover` (10) | +6.68x (降) | 8 / 1 / 1 | 0.0391 | 0.0117 | 0.1406 | `[+3.27, +9.96]` | `+5.73x` / `True` |
| **`B4 vs B1`** | `holdout_turnover` (10) | +5.49x (降) | 7 / 1 / 2 | 0.1797 | 0.0195 | 0.1953 | `[+2.24, +8.63]` | `+4.71x` / `True` |
| **`B2 vs B1`** | `holdout_turnover` (9) | +6.63x (降) | 7 / 0 / 2 | 0.1797 | 0.0273 | 0.2461 | `[+2.74, +10.29]` | `+5.59x` / `True` |

---

## 五、官方六闸门独立晋级裁决与 Ex-`eval_t12` 敏感性核对

| 候选与实验臂 | 口径 | G1 安全/Oracle | G2 可靠性 | G3 胜父能力 | G4 胜 `B1` | G5 跨类 LOTO 泛化 | G6 自主归因胜 `B5` | 最终状态 |
|---|---|---|---|---|---|---|---|---|
| **`B3` (`G1-02`)** | **官方 $N=12$** | `FAIL` (`t12`) | `PASS` (10/12) | `FAIL` (2W/7T/3L) | `PASS` | `FAIL` (`loto=False`) | `FAIL` (`beats_B5=False`) | **`REJECTED`** |
| `B3` (`G1-02`) | 敏感性 $N=11$ (去 `t12`) | `PASS` | `PASS` (10/11) | `FAIL` | `PASS` | `FAIL` (`n=11, loto=False`) | `FAIL` (`beats_B5=False`) | **`INCONCLUSIVE`** |
| **`B4` (`G2-01`)** | **官方 $N=12$** | `FAIL` (`t12`) | **`PASS` (11/12 > 10/12)** | `FAIL` (1W/10T/1L) | **`PASS` (`p_holm=0.0469`)** | `FAIL` (`loto=False, 7/8 cat`) | **`PASS` (`beats_B5=True`)** | **`REJECTED`** |
| `B4` (`G2-01`) | 敏感性 $N=11$ (去 `t12`) | `PASS` | **`PASS` (11/11 = 100%)** | `FAIL` (1W/9T/1L) | **`PASS` (`p_holm=0.0469`)** | `FAIL` (`n=11, loto=False`) | **`PASS` (`beats_B5=True`)** | **`INCONCLUSIVE`** |

- **最终治理决议**：无论按官方完整 12 题口径还是剔除 `eval_t12` 的 11 题敏感性口径，两代自主候选均**未满足全部 6 项独立晋级闸门**；`production H0` 与 `R1_shadow_S` 均保持冻结，完整记录此次真实的“**架构跑通 + 局部显著信号（`B4 vs B1` 主能力、`B3 vs B1` 留出 IC）+ 未越过强人工父版本与随机扰动对照的严格晋级门槛**”实证结论。
