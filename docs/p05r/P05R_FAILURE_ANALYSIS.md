# QuantEvo P05-R — 自主研究失败机制分析与 Top-3 能力缺陷

- **分析基座**：离线只读审计 P05-P 历史轨迹与 P05-Q 真实云端实验资产（[`experiments/p05r/p05q_independent_audit.json`](../../experiments/p05r/p05q_independent_audit.json)）
- **分析原则**：严禁预设“表达式复杂度是唯一失败原因”；严禁补造 P05-Q 未落盘的被拒绝提案正文；严格区分评测器缺陷、基础设施故障与 Agent 自身研究能力缺陷。

---

## 一、案例 A 深度取证：下影线多轮研究第二轮连续 3 次提案失败

### 1.1 事实回溯（`live_theme1_lower_shadow_multi_round_autoresearch`）

| 审计维度 | 实测事实（来源：P05-Q `tree.json` + SQLite 只读账本） |
| :--- | :--- |
| 有效完成节点数 | 仅 **1** 个（`node-01`），第 2 轮耗尽 3 次重试后探索提前中止 |
| `node-01` 公式缺陷 | 含冗余死分支 `* 0`（`redundant_zero_mult = True`），`ast_depth = 10`、`ast_nodes = 64`、`operator_count = 23`、`free_numeric_params = 4` |
| `node-01` 探索期表现 | `mean_ic = -0.01491`，`full_ic = -0.01109`，`1x = -13.54%`，`turnover = 20.61x`（显著为负，施加了强烈修补压力） |
| 第 2 轮 SQLite 账本票据 | Tickets `#50`、`#51`、`#52`（均为 `settled`） |
| 第 2 轮 Token 演化 | Prompt tokens：`1,864 -> 2,553 -> 3,237`（每轮净增 ~685 tokens）；Completion tokens：`636 -> 630 -> 630` |
| 第 2 轮浪费费用 | `¥0.030476`（`8,816 + 10,146 + 11,514 = 30,476` micro-CNY） |
| 被拒绝公式原文与报错 | **`UNKNOWN`**（P05-Q `tree.json` 仅保留成功节点，丢弃了全部被拒尝试；P05-R 已在 `FullResearchTreeR` 中修复） |

### 1.2 根因归纳

1. **错误反馈缺乏结构化局部修复路径**：Q0 预检失败时仅返回单行 Python `ValueError` 字符串，未提供算子签名速查、AST 复杂度提示或“退回单层清晰基准表达式”的降维恢复指令；从 3 次重试稳定的 ~630 output tokens 与 ~685 prompt 增量可见，模型在同等复杂度附近原地反复修补，未能主动简化。
2. **初始节点过度复杂引发级联脆弱性**：`node-01` 本身已堆砌 64 个 AST 节点和无意义 `* 0` 子项，作为父节点进入第 2 轮上下文后，诱导模型在其上叠加更深的嵌套（且在 Exp 2 Q-arm 中亦有 2/4 任务耗时 3 次才修复 `rank/neutral` 最外层嵌套错误）。
3. **单轮失败直接引发探索空间坍缩**：第 2 轮 3 次重试用尽后循环直接终止，使本可开展 4 轮的研究树坍缩为 1 个表现极差的根节点（最终留出 `1x = -6.06%`，远逊于同主题独立多起点 `1x = -2.99%`）。

---

## 二、案例 B 深度取证：日内离散度多轮研究探索期改善但留出期衰减

### 2.1 四轮探索轨迹与跨样本衰减（`live_theme2_intraday_dispersion_stability_multi_round_autoresearch`）

| 节点 / 对照臂 | 动作类型 | AST 深度 / 节点数 / 分支 / 嵌套滚动深度 | 探索 `full_IC` | 探索 `0x` / `1x` | 探索换手 | 验证 `full_IC` / `1x` | 留出 `full_IC` / `1x` | 留出换手 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `node-01` | `initial` | `10 / 25 / 0 / 2` | `-0.01138` | `-1.43% / -7.09%` | `19.71x` | — | — | — |
| `node-02` | `cost_mitigation` | `10 / 33 / 1 / 3` | `-0.00309` | `-0.21% / -4.77%` | `15.53x` | — | — | — |
| **`node-03`（入选）** | `interaction_mechanism` | **`11 / 37 / 1 / 3`** | **`+0.00468`** | **`+4.34% / -1.75%`** | **`19.95x`** | **`+0.00146 / -2.78%`** | **`-0.00312 / -3.41%`** | **`21.74x`** |
| `node-04` | `cost_mitigation` | `12 / 66 / 2 / 3` | `-0.00080` | `+1.99% / -2.90%` | `16.35x` | — | — | — |
| 同题单轮（A0 类） | `single_round` | `8 / 21 / 0 / 1` | — | — | — | — | `-0.00040 / -0.53%` | `16.12x` |
| 同题多起点（A1 类） | `independent_multistart` | `10 / 42 / 1 / 1` | — | — | — | — | `+0.00286 / +2.94%` | `22.57x` |
| 诊断确定性参考（非 LLM） | `local_reference_node02` | `7 / 11 / 0 / 1` | — | — | — | — | `+0.02443 / +1.98%` | `11.02x` |

### 2.2 多因素交织归因（非单一复杂度原因）

案例 B 的失败**并非仅由复杂度单一因素导致**，而是四项机制共同作用的结果：

1. **交易成本与高换手盲区（关键主因）**：`node-03` 在探索期换手即高达 `19.95x`、留出期高达 `21.74x`（超过低换手诊断参考 `11.02x` 的两倍），导致留出期 0x 毛超额 `+2.21%` 被约 `5.6%/年` 的双周摩擦成本彻底吞噬至 `1x = -3.41%`。放眼 P05-Q Exp 3 全部 6 场真实 LLM 臂，高达 **5/6** 入选因子的留出换手在 `15.1x–22.6x` 区间。
2. **反馈驱动的初始假设锚定**：连续 4 轮探索始终停留在第 1 轮“5 日标准差 / 60 日均值比值 + 120 日 `ts_rank`”的骨架上做局部修补，即便 4 轮探索 1x 费后全部显著为负（`-7.09%`, `-4.77%`, `-1.75%`, `-2.90%`），仍未转向低换手水平平滑结构或主动停止。
3. **高自由度条件嵌套引发的样本内过拟合**：`node-03` 叠合 `where(volume/mean60 < 1, 1 - ts_rank(std5/mean60, 120), 0)`（5 个自由数值参数、3 层嵌套滚动），在 2010–2019 探索集上将 `full_IC` 从 `-0.01138` 拉升至 `+0.00468`，但在验证集（`+0.00146`）与留出集（`-0.00312`）呈单调衰减；而 `node-04` 进一步堆叠至 2 个 `where`、66 个 AST 节点与 11 个自由参数，直接导致探索期 IC 塌缩至 `0.00350`。
4. **验证期选择器缺乏净成本可行性警示**：`node-03` 在探索期与验证期的 1x 费后超额均为负，却因打分函数偏重 IC 提升而被选入留出集；这一机制暴露出诊断反馈未显式量化 `0x -> 1x` 成本拖累。

---

## 三、完整 15 类自主研究失败分类体系

| # | 失败类别（代码标识） | 历史观测证据（P05-P / P05-Q） | 当前严重度 | P05-R 处置归属 |
| :---: | :--- | :--- | :---: | :--- |
| 1 | 研究问题理解错误 (`problem_comprehension_error`) | `p05p/flow-o`, `p05q/exp2-q-range-efficiency-P` | 中 | 持续观测 |
| 2 | 金融逻辑错误 (`financial_logic_error`) | `p05q/exp2-q-range-efficiency-P`（`max(high,5)` 价格基准错配）, `exp2-q-vol-asymmetry-Q` | 中 | 持续观测 + 独立终审 |
| 3 | 算子与语法错误 (`operator_and_syntax_error`) | `p05p/tail-o,p,b`, `p05q/exp2-lower-shadow-P`, `exp2-overnight-Q`（最外层嵌套×2）, 案例 A R2（疑似未落盘） | 高 | RSI 候选 B |
| 4 | 时间语义错误 (`temporal_semantics_error`) | `p05p/overnight-o,p`, `p05p/dispersion-o`, `p05q/exp2-overnight-P` | 高（Q 已缓解） | `E_R` 预检保持 |
| 5 | 无效复杂化 (`invalid_complexification`) | 案例 A `node-01`（`* 0` 死分支，64 AST 节点）；案例 B `node-04`（2 层 `where` + 66 节点 -> IC 塌缩） | 高 | **RSI 候选 A（R1）** |
| 6 | 样本内过拟合 (`in_sample_overfitting`) | 案例 B `node-03`（`full_IC`: `+0.00468 -> +0.00146 -> -0.00312`） | 高 | **RSI 候选 A（R1）** |
| 7 | 风格暴露依赖 (`style_exposure_dependence`) | `p05q/exp3-theme1-local node-03`, 案例 B `node-01,02` | 高 | **RSI 候选 A（R1）** |
| 8 | 交易成本忽视 (`transaction_cost_neglect`) | P05-Q Exp 3 **5/6** 入选因子换手 `15.1x–22.6x`；案例 B `node-03` 留出换手 `21.74x` | **极高** | **RSI 候选 A（R1）** |
| 9 | 假设锚定 (`hypothesis_anchoring`) | 案例 B 全部 4 轮锚定于 5d/60d 比率骨架，未切换机制 | 高 | RSI 候选 C |
| 10 | 探索空间坍缩 (`exploration_space_collapse`) | 案例 A 第 2 轮重试耗尽后坍缩为 1 个节点 | 高 | RSI 候选 B |
| 11 | 重复实验 (`duplicate_experiment`) | 已被 P05-Q AST 去重守卫拦截（0 例漏出） | 已缓解 | `FullResearchTreeR` 持续记录 |
| 12 | 失败修复失效 (`failure_recovery_breakdown`) | 案例 A 第 2 轮连续 3 次 ~630 token 重试全部失败（`¥0.0305`） | **极高** | RSI 候选 B |
| 13 | 错误停止或过度探索 (`premature_stop_or_over_exploration`) | 案例 A 被动中止；案例 B 连续 4 轮负 1x 仍未止损 | 中 | RSI 候选 C |
| 14 | 评估器误判 (`evaluator_misjudgment`) | `p05p/overnight-b` (`INVALID_REFERENCE`), `p05p/dispersion-p`, `p05q/q-lower-shadow-Q`（证据裁剪 + 终审漏读） | **极高（已修复）** | 工程修复 `E_R`（不计入 RSI） |
| 15 | 报告证据不一致 (`report_evidence_inconsistency`) | `p05q/q-lower-shadow-Q`（25 日联合窗口 vs 20 日主式）, 案例 B 未列 183 日窗口 | 中（已修复） | 工程修复 `E_R`（不计入 RSI） |

---

## 四、基于实证的最值得解决的前三项 Agent 能力缺陷

排除已由工程修复解决的评估器误判（#14、#15），P05-R 锁定前三项最具普遍研究价值的 Agent 能力缺陷，并与三个单机制 RSI 候选形成严格的一一映射：

1. **Defect #1（最高优先级）：高换手成本盲区与高自由度复杂表达叠加（`DEFECT_1_TURNOVER_AND_COST_BLIND_COMPLEXIFICATION`）**
   - **直接影响面**：P05-Q Exp 3 中 **5/6** 真实 LLM 入选因子换手超过 `15x`（最高 `22.57x`），案例 B `node-03` 呈典型“高复杂度（AST 深度 11、37 节点、3 层嵌套滚动）+ 高换手（`21.74x`）+ 样本内过拟合”叠加失效。
   - **对应单机制 RSI 候选**：`R1-cand-A-parsimony-cost`（冻结选定为影子候选 **R1**）。
2. **Defect #2：复杂表达式预检失败后的局部修复与简化恢复失效（`DEFECT_2_UNSTRUCTURED_FAILURE_RECOVERY`）**
   - **直接影响面**：案例 A 第 2 轮 3 次失败直接瘫痪整棵研究树（`¥0.0305` 无效支出）；Exp 2 Q 臂 2/4 题因最外层截面嵌套需耗时 3 次尝试。
   - **对应单机制 RSI 候选**：`R1-cand-B-structured-recovery`（保留为独立消融臂 `A3-B`）。
3. **Defect #3：连续反馈下的初始假设锚定与缺乏竞争机制切换/止损纪律（`DEFECT_3_HYPOTHESIS_ANCHORING_AND_WEAK_INFO_GAIN`）**
   - **直接影响面**：案例 B 连续 4 轮在负 1x 费后下原地微调同一骨架，既未切向竞争机制，也未执行理性提前停止。
   - **对应单机制 RSI 候选**：`R1-cand-C-info-gain-anti-anchor`（保留为独立消融臂 `A3-C`）。

---

## 五、全量尝试轨迹补全机制（`FullResearchTreeR`）

为根除案例 A 中“被拒绝提案正文丢失”的取证盲区，[`quantevo/p05r/trajectory.py`](../../quantevo/p05r/trajectory.py) 将研究树从“仅保存成功节点”升级为 **全量尝试轨迹账本**：

- 每次模型提案（无论 `accepted`、`rejected_schema`、`rejected_syntax`、`rejected_semantics`、`rejected_novelty`、`early_stop`、`failed_eval`）均生成一条 `ProposalAttempt` 记录，持久化尝试编号、轮次、重试序号、父节点、原始提案文本、主/反证表达式、AST 复杂度、拒绝原因、系统返回的反馈文本、实际 Prompt/Completion Tokens、费用（CNY）、耗时与关联实验节点。
- `trajectory_summary()` 独立输出：模型总尝试数、有效实验数、失败尝试数、独立机制骨架数、基于证据的续轮数、失败恢复率、无效复杂化次数与分状态拒绝明细。
