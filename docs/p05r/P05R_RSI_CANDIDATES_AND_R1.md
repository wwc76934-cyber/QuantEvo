# QuantEvo P05-R — 受控 Harness RSI 外循环、三项单机制候选与影子 `R1` 冻结报告

- **核心实现**：[`quantevo/p05r/rsi_loop_r.py`](../../quantevo/p05r/rsi_loop_r.py)
- **结构化产物**：[`experiments/p05r/rsi_candidates_and_r1_freeze.json`](../../experiments/p05r/rsi_candidates_and_r1_freeze.json)
- **治理红线**：**仅影子候选验证（`shadow_only = True`）**；正式生产 `H0`（`0cf4bf78...`）与冻结研究基线 `Q0-frozen-1.0`（`f0bf2bc418407de1775486fd`）**完全未被修改**。

---

## 一、可进化边界（Evolvable Surface）与不可进化边界（Immutable Surface）

`IMMUTABLE_SURFACE_MANIFEST` 的 SHA-256 指纹冻结为 **`57e9af111a47f985abd4f650`**（`immutable_surface_intact = True`）：

| 区域 | 范围清单 | RSI 外循环权限 |
| :--- | :--- | :---: |
| **Evolvable Surface（可进化区）** | `HarnessSpecR` 研究提示词后缀、探索集诊断反馈格式、预检失败局部修复反馈、结构化反思协议与停止纪律 | **允许（单机制受控修改，强制 Shadow 隔离）** |
| **Immutable Surface（不可进化区）** | `E_R` 双轨 Oracle 与全截面复核、物理截断 Purge-Safe V2 回测、8 阶段验收与反证语义、6 项冻结未见评测任务、严格数值/布尔校验、SQLite 原子账本与出站脱敏守卫、正式 `H0` 与 `Q0`、6 项强制晋级门槛 | **严禁修改** |

---

## 二、受控 RSI 外循环七步执行状态

1. **Failure Collection（开发集取证）**：完成。离线提取 P05-P/P05-Q 开发集全部失败与衰减证据（严禁读取 6 项全新冻结评测任务）。
2. **Diagnosis（根因归因）**：完成。分离出评测器缺陷（归工程修复 `E_R`）与三大 Agent 能力缺陷（Defect #1–#3）。
3. **Harness Proposal（单机制候选生成）**：完成。生成 3 个严格单机制、零任务泄漏、含全部 8 项治理字段的影子候选。
4. **Development Evaluation（开发集评估）**：**离线确定性开发评估已完成（`¥0.00`）**；云端 LLM 开发回归评估标为 `NOT_RUN_PENDING_P05R_AUTHORIZATION`（含在扩展方案中可选执行）。
5. **Candidate Selection（影子候选 `R1` 冻结）**：完成。依据事前冻结标准选定 **`R1-cand-A-parsimony-cost`**（`spec_sha256 = 36ab6bef75523d5c366c0b26`），同时冻结候选 B 与候选 C 作为独立单机制消融臂。
6. **Frozen Evaluation（6 项未见任务实盘对照）**：**`NOT_RUN`**（待负责人授权 P05-R 云端预算）。
7. **Promotion Decision（晋级裁决）**：**`NOT_RUN_NO_PROMOTION`**（在未见任务取得实盘配对证据前绝不晋级）。

---

## 三、三项单机制影子候选规格与八项强制治理字段

| 候选 ID | `spec_sha256` | 单机制标签 | 激活机制数 | 零未见任务泄漏 | 开发集覆盖运行数 | 开发集行为探针 | 角色定位 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `Q0-frozen-1.0` | `f0bf2bc418407de1775486fd` | `baseline` | `0` | `True` | `0` | 费用拖累 `False` / 修复 `0/4` | 冻结对照基线（`A2`） |
| **`R1-cand-A-parsimony-cost`** | **`36ab6bef75523d5c366c0b26`** | **`parsimony_cost`** | **`1`** | **`True`** | **`5`** | **案例 B 费用拖累+AST 警报 `True`** | **选定影子候选 `R1`（`A3`）** |
| `R1-cand-B-structured-recovery` | `a092c97678fc639c9d828617` | `structured_recovery` | `1` | `True` | `3` | **历史失败探针 `4/4` 可操作修复** | 冻结单机制消融臂（`A3-B`） |
| `R1-cand-C-info-gain-anti-anchor` | `6f50faedd9812549f965b072` | `info_gain_anti_anchor` | `1` | `True` | `2` | 5 问反思 JSON 契约 + 2 轮止损切换 | 冻结单机制消融臂（`A3-C`） |

### 3.1 选定影子候选 `R1`：`R1-cand-A-parsimony-cost`（`36ab6bef75523d5c366c0b26`）

- **对应失败证据**：P05-Q Exp 3 中 **5/6** 入选 LLM 因子换手高达 `15.1x–22.6x`（年化费用拖累 `4.3%–6.2%`）；案例 B `node-03` 堆叠 `where(vol/mean60<1, 1-ts_rank(std5/mean60,120), 0)`（AST 深度 `11`、节点数 `37`、3 层嵌套滚动、留出换手 `21.74x`），探索 `full_IC +0.00468` 在留出衰减至 `-0.00312`、`1x -3.41%`；简约 20 日中性基准（AST 深度 `7`、节点数 `11`、换手 `11.02x`）留出 `full_IC +0.02443`、`1x +1.98%`。
- **根本原因假设**：`Q0` 仅回传原始指标，未将 `0x -> 1x` 年化费用拖累拆解并关联至 AST 复杂度，致使模型反复堆叠高换手条件嵌套。
- **改动位置**：仅修改 `HarnessSpecR.prompt_suffix`（878 UTF-8 bytes）及探索期诊断遥测块 `format_cost_and_ast_diagnostic_block()`；对 `E_R`、Oracle、数据、回测与账本零修改。
- **预期改善指标**：降低入选因子双周换手率（目标 `< 15x`）、降低无效复杂化率、缩小 Validation -> Holdout IC 衰减、改善留出集 1x 费后超额，且不损害 Tier-1 完整验收率。
- **潜在副作用**：若模型对简约性指引理解过度保守，可能抑制少数真正有价值的非线性交互表达。
- **适用边界**：面向双周 Top-50 真实交易成本约束下的多轮因子研究；保持基础模型权重完全冻结。
- **否证条件**：在 6 项未见冻结评测任务上，若 `A3` 相对 `A2 (Q0)` 未能降低平均换手率/无效复杂化率，或导致 Tier-1 验收率/留出 `full_IC` 退化，即宣告证伪。
- **回滚方案**：单配置项恢复 `harness_id = "Q0-frozen-1.0"`（零数据、零评测器、零账本副作用）。

### 3.2 消融候选 `A3-B`：`R1-cand-B-structured-recovery`（`a092c97678fc639c9d828617`）

- **对应失败证据**：案例 A 第 2 轮连续 3 次 ~630-token 重试（`#50–#52`, `¥0.0305`）全部失败导致探索坍缩为 1 节点；Exp 2 Q 臂 2/4 题因最外层 `rank/neutral` 嵌套消耗 3 次尝试。
- **根本原因假设**：`Q0` 仅返回单行原始 Python 报错字符串，缺少算子签名对照与降维简化路径。
- **改动位置**：错误反馈格式化器 `build_structured_error_recovery_feedback()` + 局部修复提示后缀（561 bytes）；离线开发探针 `4/4` 命中精准修复建议。
- **预期改善 / 副作用 / 边界 / 否证 / 回滚**：提高失败修复率、消除探索坍缩；副作用为恢复后的表达式可能偏保守；仅适用于通用语法/语义/去重拦截（零任务公式泄露）；若未见任务恢复率与有效探索轮数未优于 `Q0` 即证伪；回滚只需设 `error_recovery_mode = "standard"`。

### 3.3 消融候选 `A3-C`：`R1-cand-C-info-gain-anti-anchor`（`6f50faedd9812549f965b072`）

- **对应失败证据**：案例 B 全部 4 轮在 1x 费后连亏（`-7.09%, -4.77%, -1.75%, -2.90%`）下仍锚定同一 5d/60d 比率骨架，既未切向竞争机制，也未理性止损。
- **根本原因假设**：缺乏显式“证据增益 -> 假设证伪 -> 竞争切换/停止条件”结构化反思机制，诱发序列反馈锚定。
- **改动位置**：第 2 轮起强制 `reflection` 五问 JSON 结构及连续两轮无进展时的“切换机制或主动 `stop: true`”规则（754 bytes）。
- **预期改善 / 副作用 / 边界 / 否证 / 回滚**：提升独立机制多样性与理性提前停止率；副作用为每轮增加 ~120 output tokens 及过早停止风险；仅适用于第 2–4 轮多轮探索；若机制多样性与留出金融质量未优于 `Q0` 或过早停损伤害发现即证伪；回滚只需设 `reflection_required = False`。
