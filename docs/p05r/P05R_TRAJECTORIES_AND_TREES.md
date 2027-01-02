# QuantEvo P05-R — 逐任务研究树与 34 棵实盘全量尝试轨迹分析

- **核心组件**：[`quantevo/p05r/trajectory.py`](../../quantevo/p05r/trajectory.py)（`ProposalAttempt` + `FullResearchTreeR`）
- **实盘研究树目录**：[`experiments/p05r/live_cloud/trees/`](../../experiments/p05r/live_cloud/trees/)（34 棵实盘树：30 棵未见任务树 + 4 棵开发回归树）及失败预检轨迹 [`eval_r2_amihud_impact_shock/shared_init_failed_tree.json`](../../experiments/p05r/live_cloud/tasks/eval_r2_amihud_impact_shock/shared_init_failed_tree.json)
- **历史审计证据**：[`experiments/p05r/p05q_independent_audit.json`](../../experiments/p05r/p05q_independent_audit.json)

---

## 一、全量尝试轨迹落地实效（修复 P05-Q 盲区）

与 P05-Q 丢失被拒提案正文不同，本阶段全部 34 棵实盘树 + 1 棵 `shared_init_failed` 树完整记录了每一次模型尝试（包含原始 JSON、主/反证表达式、AST 复杂度、拒绝状态、拒绝原因、反馈文本、实际 Prompt/Completion Tokens、费用与耗时），使我们首次能够定量拆解不同 Harness 在真实云端运行中的拒绝与恢复行为。

### 1.1 全部 34 棵实盘研究树拒绝类型与恢复对比

| 实验臂（含开发回归统计） | 总拒稿数 | 主要拒稿原因分解 | 未见任务错误恢复率 | 关键行为机制结论 |
| :--- | :---: | :--- | :---: | :--- |
| `A0_SingleRound` | `0` | 无续轮 | `N/A` | 仅评估共享初始节点 `node-01` |
| `A1_IndependentMultistart` | `7` | `rejected_syntax=7`（量纲不匹配 3、内层 `neutral` 3、内层 `cs_zscore` 1） | `33.3%` (`1/3`) | 虽无反馈，但每次重抽样独立，不易连续卡死在同一路径 |
| **`A2_Q0_EvidenceGuided`** | **`17`** | `rejected_syntax=17`（**最外层 `neutral/rank` 嵌套 9 次**、主反证相同 3 次、量纲错配 3 次） | **`20.0%` (`1/5`)** | 原始单行报错导致连续重试失败，造成 3/5 未见任务 + 1/2 开发任务探索坍缩 |
| **`A3_R1_ShadowCandidate`** | **`5`** | `rejected_syntax=5`（`eval_r1` 预检器 `turn` 误判 3 次、嵌套 1 次、量纲 1 次）+ `rejected_novelty=1` | `66.7%` (`2/3`) | 简约性纪律天然避免了多层复杂嵌套，未见拒稿比 `Q0` 减半、开发集 **0 拒稿** |
| **`A3B_StructuredRecovery`** | `6` + `1` | `rejected_syntax=6`（`eval_r1` `turn` 误判 3 次、**嵌套仅 2 次且全部次轮即修复**）+ `rejected_novelty=1` | **`80.0%` (`4/5`)** | 结构化算子签名 + 降维简化路径直接根除了 `Q0` 的嵌套重试死循环 |
| `A3C_InfoGainAntiAnchor` | `7` + `2` | `rejected_syntax=7`（`turn` 2 次、嵌套 4 次）+ `rejected_schema=2`（缺 `reflection` 字段，均在次轮补齐） | **`80.0%` (`4/5`)** | 反思契约在 2 次提醒后稳定执行，并触发了最多的理性早停（`3` 次） |

---

## 二、逐任务实盘研究树与入选主表达式索引

### 2.1 六项全新冻结未见任务实盘树汇总

| 任务 ID | 共享初始 `node-01` 表达式 | `A2 (Q0)` 树规模 / 停止原因 | `A3 (R1)` 树规模 / 停止原因 | `A3-B` / `A3-C` 关键轨迹亮点 |
| :--- | :--- | :--- | :--- | :--- |
| **`eval_r1_gap_reversal_fade`** | `rank(rolling_mean(-corr(gap, intraday, 20), 5) - spearman_corr(..., turn, 20))` | `2` 节点 / `round_3_retries_exhausted`（换手恶化至 `21.91x`） | `1` 节点 / `round_2_retries_exhausted`（受 `required(question)` `turn` 误判阻断） | 全部多轮臂在 R2 均因 `required(question)` 要求主式含 `turn` 受阻 |
| **`eval_r2_amihud_impact_shock`** | **`shared_init_failed`**（完整 3 次尝试落盘于 `shared_init_failed_tree.json`） | — | — | 模型 3 次提交完全合法的 Amihud 公式，均被 `Primary lacks requested observable turn` 误拦 |
| **`eval_r3_vol_clustering_persistence`** | `rank(log(safe_div(rolling_std(ret(hfq_close, 1), 5), rolling_std(ret(hfq_close, 1), 20))))` | `1` 节点 / `round_2_retries_exhausted`（坍缩） | **`4` 节点**（`neutral(rolling_mean(log(std5/std20), 5))`，`h_full_IC=+0.00922`） | `A3-B`（3 节点理性早停）`h_full_IC=+0.01949`；`A3-C`（3 节点理性早停）换手降至 `13.62x` |
| **`eval_r4_kaufman_path_efficiency`** | `rank(where(delta(close,20)>0, delta/sum_abs, -abs/sum_abs))` | `2` 节点（选回 `node-01`，`16.78x`） | **`3` 节点**（`AST=7/13`，留出换手压降至 **`7.76x`**，`h_full_IC=+0.00689`） | **`A3-B`（3 节点）交付全场唯一正 1x 超额 `+1.91%`**（`h_full_IC=+0.01334`, `acc=True`） |
| **`eval_r5_abnormal_turnover_surge`** | `rank(safe_div(turn, rolling_mean(turn, 60)) - 1)` | `1` 节点 / `round_2_retries_exhausted`（坍缩） | **`4` 节点**（留出换手 `20.82x -> 12.13x`，`h_full_IC=+0.00218`） | `A3-B`（4 节点）换手降至 **`10.96x`**、`1x -1.04%`（比 `Q0` 改善 `+7.53%`） |
| **`eval_r6_reversal_vol_regime_interaction`** | `rank(negative(ret(close, 5)) * (1 - ts_rank(rolling_std(ret1, 10), 120)))` | `3` 节点（仍选 `node-01`，`21.67x`，`acc=False`） | **`4` 节点**（选 `node-03`，换手降至 **`13.94x`**，`h_full_IC=-0.00613`，**`acc=True`**） | `A3` 唯一摆脱 `ts_rank(rolling_std)` 浮点平局风险并取得最高残差与 `acc=True` |

### 2.2 两项开发集回归实盘树（案例 A & 案例 B）

- **`dev_lower_shadow`（案例 A 回归）**：`A2 (Q0)`（3 节点，1 拒稿，选 `node-01`，`22.28x`）vs **`A3 (R1)`**（3 节点，0 拒稿，选 `node-02 = neutral(rolling_mean(lower_shadow_ratio, 20))`，换手压降至 **`15.42x`**，并于第 4 轮基于 0x/1x 成本拖累 `4.0–5.8%/年` 与 `corr_vol10` 风格吸收证据**主动理性停止**）。
- **`dev_intraday_dispersion`（案例 B 回归）**：`A2 (Q0)` 第 2 轮连续 3 次拒稿坍缩至 1 节点（`h_full_IC = -0.00004`）vs **`A3 (R1)`** 3 节点、0 拒稿、选 `node-02 = rank(-delta(rolling_std(hfq_close / hfq_open - 1, 20), 60))`（`h_full_IC = +0.00567`，`h_mean_IC = +0.02156`，换手 `13.64x`），并于第 4 轮基于全控制残差趋零与成本拖累证据**主动理性停止**。

---

## 三、历史 P05-Q 审计研究树对照（开发集原始取证保留）

P05-Q 历史研究树（案例 A 第 2 轮 3 笔未落盘拒稿票据 `#50–#52`、`node-01` 含 `* 0` 死分支；案例 B 4 轮 AST 深度 `10 -> 12` 嵌套过拟合）的完整只读审计见 [`experiments/p05r/p05q_independent_audit.json`](../../experiments/p05r/p05q_independent_audit.json) 与 [P05R_FAILURE_ANALYSIS.md](P05R_FAILURE_ANALYSIS.md)，原历史文件未作任何修改。
