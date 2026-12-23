# QuantEvo P05-R — 受控 Harness RSI 外循环、三项单机制候选与影子 `R1` 实盘复核报告

- **核心实现**：[`quantevo/p05r/rsi_loop_r.py`](../../quantevo/p05r/rsi_loop_r.py)
- **结构化产物**：[`experiments/p05r/rsi_candidates_and_r1_freeze.json`](../../experiments/p05r/rsi_candidates_and_r1_freeze.json)、[`experiments/p05r/live_cloud/live_r_extended_results.json`](../../experiments/p05r/live_cloud/live_r_extended_results.json)
- **治理红线**：**仅影子候选验证（`shadow_only = True`）**；正式生产 `H0`（`0cf4bf78...`）与冻结基线 `Q0-frozen-1.0`（`f0bf2bc418407de1775486fd`）**完全未被修改**。

---

## 一、不可进化边界完整性确认

`IMMUTABLE_SURFACE_MANIFEST` SHA-256 指纹冻结为 **`57e9af111a47f985abd4f650`**（`immutable_surface_intact = True`）。全阶段所有 RSI 改动仅作用于 `HarnessSpecR`（研究提示词后缀、探索诊断块、预检错误局部修复器与反思契约），对 `E_R` Oracle、回测规则、数据切分、6 项冻结任务、原子账本与晋级门禁实现 **零越界**。

---

## 二、受控 RSI 外循环七步完整闭环执行记录

| 步骤 | 阶段名称 | 执行状态 | 实证产出与结论 |
| :---: | :--- | :---: | :--- |
| 1 | Failure Collection（开发集取证） | **完成** | 离线提取 P05-P/P05-Q 开发集全部失败证据（零接触 6 项未见任务） |
| 2 | Diagnosis（根因归因） | **完成** | 区分评测器误判（归 `E_R` 工程修复）与 Top-3 Agent 能力缺陷 |
| 3 | Harness Proposal（单机制提案） | **完成** | 生成 3 项完整具备 8 项治理字段、单机制纯度 `100%` 的影子候选 |
| 4 | Development Evaluation（开发集评估） | **完成** | 离线确定性探针 + 授权扩展实盘中的 2 项开发回归（案例 A/B：`A3` 2/2 降换手、0 拒稿、案例 B `full_IC -0.00004 -> +0.00567`） |
| 5 | Candidate Selection（影子 `R1` 冻结） | **完成** | 事前选定冻结 **`R1-cand-A-parsimony-cost`**（`36ab6bef75523d5c366c0b26`），保留 B、C 作正交消融臂 |
| 6 | Frozen Evaluation（6 项未见实盘对照） | **完成** | 完成 6 项全新任务 × 6 臂实盘对照（实耗 `¥2.124842 / ¥9.50`，0 熔断）；Gates 2–6 全部通过，但 Gate 1 因 `eval_r2` 预检 Bug 与 `eval_r3 A3` `6.75e-7` 浮点 `FORMULA_MISMATCH` 严格拦截 |
| 7 | Promotion Decision（晋级裁决） | **完成** | **`NO_PROMOTION`**（严守不降门槛纪律；保留 `H0` 与 `Q0` 不变，并将本轮实盘发现写入下轮经验库） |

---

## 三、三项单机制影子候选治理档案与实盘检验结果

| 候选 ID（`spec_sha256`） | 单机制标签 | 8 项治理字段 | 零未见泄漏 | 离线开发探针 | 未见实盘核心兑现（vs `Q0`） | 否证条件核查 |
| :--- | :---: | :---: | :---: | :--- | :--- | :--- |
| **`R1-cand-A-parsimony-cost`** (`36ab6bef...`) | `parsimony_cost` | 完整 | `True` | 案例 B 成本+AST 警报 `True` | 换手 **`-5.73x` (`5/0/0`)**、AST 节点 `30.4->23.6`、`full_IC +0.00581` (`4/0/1`)、`1x +1.67%` (`4/0/1`) | **未被否证**（但 Gate 1 因 `eval_r2`/`eval_r3` 工程问题拦停晋级） |
| **`R1-cand-B-structured-recovery`** (`a092c976...`) | `structured_recovery` | 完整 | `True` | 历史失败探针 **`4/4`** 命中 | 错误恢复率 **`20% -> 80%`**、有效实验 `1.50->2.50`、**`full_IC +0.00825`**、**`1x +4.65%` (`5/0/0`)**、最低费用 `¥0.2876` | **未被否证且实盘综合表现超预期居首** |
| **`R1-cand-C-info-gain-anti-anchor`** (`6f50faed...`) | `info_gain_anti_anchor` | 完整 | `True` | 5 问反思 JSON 契约 | 理性早停 `1 -> 3`、`1x +3.85%` (`5/0/0`)、换手 `-4.50x` (`5/0/0`)；但费用最高 `¥0.3606`、验收 `3/6` | 部分兑现，副作用（Token 成本偏高）如预期显现 |

---

## 四、选定影子 `R1` 八项治理字段及本轮实盘复核

- **候选 ID / 哈希 / 回滚**：`R1-cand-A-parsimony-cost` / `36ab6bef75523d5c366c0b26` / 单配置项恢复 `harness_id = "Q0-frozen-1.0"`（因本轮裁决 `NO_PROMOTION`，默认生产与基线仍停留在冻结状态，无需回滚）。
- **失败证据与根因假设**：针对 P05-Q 5/6 入选因子换手 `15.1x–22.6x` 与案例 B 嵌套过拟合，在探索反馈中拆解 `0x -> 1x` 成本拖累并展示 AST 深度/分支数。
- **改动位置 / 预期改善 / 副作用 / 适用边界**：仅改 `prompt_suffix`（878 bytes）+ `format_cost_and_ast_diagnostic_block()`；实盘兑现了 7/7（5 未见 + 2 开发）任务 100% 换手压降与 AST 简约化，未出现性能倒退副作用。
- **下一代 RSI 经验沉淀**：本轮实盘消融明确指出了下一阶段（P05-S）的最高价值方向——在修复两项 P0 评测基础设施 Bug（`required(question)` 控制词误判、引擎 1 两遍精确 `rolling_std`）后，针对 **`R1-cand-A`（成本简约）× `R1-cand-B`（结构化恢复）** 开展规范的 `2×2` 析因对照与更大样本（`>= 12` 题）独立泛化验收。
