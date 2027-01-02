# QuantEvo P05-Q — 失败归因、探索有效性分析与未来 RSI 证据库（实验四）

## 一、P05-P 全部 11 场真实研究的结构化失败归因（零遗漏对账）

本报告基于冻结的 [experiments/p05p/summary.json](../../experiments/p05p/summary.json)、只读审计的 `.lab/p05p/ledger/shared.sqlite3` 以及 [exp4_failure_dataset.json](../../experiments/p05q/exp4_failure_dataset.json)，对 P05-P 的 **11 场真实研究（0/11 完整通过）** 建立严格区分**评估器缺陷**与**研究员/工具/计费缺陷**的结构化归因数据集。

### 1.1 费用精确对账

- P05-P 11 场研究主轨迹直接消耗：**¥1.934888**（`1,934,888` micro-CNY）；
- 独立事后审查与 `overnight-b` 独立参考生成等附属票据消耗：**¥0.183004**（`183,004` micro-CNY）；
- P05-P 账本 126 张票据总计：**¥2.117892**（`2,117,892` micro-CNY），与 `summary.json` 及 SQLite 账本逐微元一致；
- P05-K 至 P05-P 跨阶段历史累计实耗：**¥19.093098**（`19,093,098` micro-CNY，永久冻结）；
- P05-Q 本阶段截至交付的云端模型费用：**¥0.000000**。

### 1.2 P05-P 11 场真实研究逐案失败归因矩阵

| 案例 ID | 模式 | 调用次 | 实耗 (CNY) | 完成计算 | 已提交 | 含评估器缺陷 | 失败主类 | 根本原因（代码级证据） | P05-Q 对应修复与验证状态 |
|---|---|---:|---:|---|---|---|---|---|---|
| `tail-o` | A | 7 | 0.071810 | 否 | 否 | 否 | `operator_gap` | `min(hfq_open, hfq_close)` 撞击仅支持滚动窗口的 `min(x, n)` | 新增 `emin/emax` + 纠错提示（回放通过 + 主题一真实跑通） |
| `tail-p` | A | 7 | 0.069456 | 否 | 否 | 否 | `operator_gap` | 7/7 轮重复撞击 `min(open, close)` 语法报错 | 同上（AST 节点上限同步扩至 140） |
| `tail-b` | B | 4 | 0.133310 | 否 | 否 | 否 | `operator_gap` | AST 节点上限 + 缺逐元素 `emin/emax` | 同上 |
| `overnight-o` | A | 16 | 0.266856 | 是 | 否 | 否 | `temporal_semantics_and_noop_revision` | 混淆 `ret(open,1)-ret(close,1)` 与隔夜跳空；12 次 `interpret` 含大量重复片段 | 接入主动隔夜时间预检 + `RevisionController` diff 拦截 |
| `overnight-p` | A | 11 | 0.226172 | 是 | 否 | 否 | `temporal_semantics_and_contradiction` | 误用同日 `open/close`；费后为负仍声称 7 门禁全过 | 接入主动隔夜时间预检 + `FACT_CONTRADICTION` 校验 |
| `overnight-b` | B | 4 | 0.323090 | 是 | **是** | **是** | `evaluator_invalid_reference_and_method_prose_drift` | **评估器参考程序双缺陷**（误读字典结构 + 掩码前排名致 40/40 活跃股漂移）；且正文对连续 11 日过滤表述不完整 | 纯 NumPy 确定性双轨 Oracle + 14 项预检 + `INVALID_REFERENCE` 独立判态 |
| `dispersion-o` | A | 10 | 0.158516 | 是 | 否 | 否 | `temporal_semantics_and_noop_revision` | 用收盘收益 `ret(close,1)` 充当日内收益；未修订被拒草稿 | 接入主动日内区间预检 + 结构化论断编译 |
| `dispersion-p` | A | 11 | 0.178998 | 是 | 否 | **是** | `evaluator_false_positive_and_noop_revision` | **评估器正则误伤条件假设**（“若波动主要来自噪声交易”），且定位返回空 `locations=[]` 诱发 4 次无改动重发 | 条件假设语义豁免 + 精准 `claim_id` 定位 + 本地 diff 拦截 |
| `flow-o` | A | 8 | 0.124380 | 是 | 否 | 否 | `correlation_method_mismatch_and_revision` | 假设宣称秩相关却实现 Pearson `corr()` | 新增 `spearman_corr` + Pearson/Spearman 一致性预检 |
| `flow-p` | A | 12 | 0.242842 | 是 | 否 | 否 | `observable_level_vs_change_and_revision` | 用原始 `volume` 水平替代成交量变化；3 次无改动 `interpret` | 接入成交量变化 vs 水平预检 + diff 拦截 |
| `flow-b` | B | 0 | 0.139458 | 否 | 否 | 否 | `thinking_billing_overshoot` | Thinking 首轮输出 **16,515** 推理 Token（> 8,192 预占），实耗 139,458 > 预占 124,248 micro-CNY 触发永久熔断 | 默认关闭 Thinking（110 非思考票据 0 超界）；可选 Thinking 升至 32,768 预占 |

### 1.3 评估器缺陷对 P05-P 0/11 的真实影响界定

- **直接受到评估器缺陷影响的场次**：严格计为 **2 / 11 场**（`overnight-b` 与 `dispersion-p`）。
- **必须保持客观**：即使排除评估器缺陷，P05-P 其余 9 场仍由算子缺失（3 场）、时间/统计口径错误（4 场）、事实矛盾与无改动重发（多场叠加）及 Thinking 推理超界熔断（1 场）导致；且 `overnight-b` 本身同时存在方法正文省略连续过滤的次生问题。因此不能将 P05-P 的 0/11 全部归咎于评估器，而应如实认定为**评估器双缺陷 + 算子/预检缺口 + 僵硬修稿协议 + Thinking 计费失控**四重因素叠加。

---

## 二、多轮探索动作有效性分析（哪些动作产生真实新信息，哪些浪费预算）

结合 P05-P 历史轨迹与 P05-Q 实验三真实面板 2 主题 × 3 臂共 18 个探索节点的运行证据：

### 2.1 产生高价值新信息的动作类别

1. **换手与交易成本诊断驱动的结构平滑（`cost_mitigation`）**：
   - 在主题二中将留出期双周换手从 `19.63x` 压降至 `11.02x`，全控制残差 IC 翻倍（`0.01225 → 0.02443`），1x 费后超额从 `-3.15%` 翻转为 `+1.98%`。
   - 在主题一中将探索换手从 `19.89x` 降至 `13.14x`，明确暴露纯下影线在降换手后仍无法抵御风格控制。
2. **风格共线性诊断驱动的常态偏离构造（`style_neutralization`）**：
   - 主题二 `node-03` 成功将 `corr_vol10` 从 `-0.658` 降至 `-0.182`（探索全控 `t=7.21`），精准揭示了“风格纯净度与双周换手成本”的真实金融权衡。
3. **条件非对称分解反证（`asymmetry_decomposition`）**：
   - 主题一 `node-04` 与主题二 `node-04` 虽然探索结果均为负向，但均**高效率证伪了直观的直觉假说**（下跌日下影线并非独立 Alpha、低离散溢价并非仅由阴线跌幅驱动），避免了在错误方向继续投入研究预算。

### 2.2 浪费预算且必须系统性阻断的动作类别

1. **无文本改动的机械重发（No-Op Revision Loop）**：P05-P 普通模式 21 次 `interpret` 中 13 次（**61.9%**）未改动目标文本，纯浪费模型费用；P05-Q `RevisionController` 已在本地 100% 拦截。
2. **无诊断反馈的盲目独立多抽样（Independent Multi-Start）**：实验三实证显示，在相同 4 轮预算下，不读取前轮诊断的盲抽在主题一（1x `-6.22%`）和主题二（1x `-3.82%`）均**劣于单轮基线**，反而徒增 4 倍多重检验负担。
3. **伪装成新机制的窗口参数微调与纯符号翻转**：已被 `ResearchTree.check_novelty()` 的 AST 结构骨架哈希从源头拦截。
4. **未封顶推理 Token 的 Thinking 盲开**：P05-P `flow-b` 单次调用即耗尽 ¥0.139458 且未完成任何一次工具调用即永久熔断，性价比极低。

---

## 三、方案 B 真实云端实测新暴露的失败模式与 Thinking 性价比证据

完成方案 B 共 **82 张已结算云端票据（总实耗 ¥0.630658、0 次超界熔断）** 后，系统额外沉淀了 4 条无法通过离线模拟发现的真实大模型一线证据（见 [live_plan_b_summary.json](../../experiments/p05q/live_cloud/live_plan_b_summary.json) 与 [live_thinking_spot_checks.json](../../experiments/p05q/live_cloud/live_thinking_spot_checks.json)）：

1. **真实大模型复杂表达式“过拟合 + 高换手偏好”（Live Exp 3 主题二）**：`DeepSeek-V4.1-Flash` 在探索集通过多层嵌套 `where + ts_rank` 实现了漂亮的样本内推进（`full_IC: -0.01138 → +0.00468`），但高复杂度推高了双周换手（`21.74x`），导致 2023–2025 留出期反被简约 20 日行业中性策略（换手 `11.02x`, 1x `+1.98%`）超越。说明未来 Harness 需要引入**简约性先验与换手目标约束**。
2. **多轮复杂子表达式的预检重试耗尽（Live Exp 3 主题一第 2 轮）**：真实模型在面对初始负向信号试图构造复杂改造时，连续 3 次触发最外层算子嵌套或语法预检拦截而提前结束探索树；未来应在错误反馈中附带**精简合规模板**以提升修复成功率。
3. **独立终审发现两类真实细粒度问题（Live Exp 2 `q-lower-shadow-Q`）**：
   - 模型在部分负向显著场景下仍倾向用“未达正向门槛”弱化 `full_ctrl_t10 = -5.671` 的显著负向事实；
   - 工程层面同步暴露 `_compact_receipt_for_llm` 仅透传 5 个 `challenge` 键导致终审误判程序生成表的其余 `challenge.*` 键为“签名外字段”，该缺陷已在进入实验三前即时修复（实验三 6/6 独立终审全部通过）。
4. **Thinking 32k 预占单点对照实测（2 组受控对比，0 次超界）**：
   - `spot1_lower_shadow_confound`：非思考 ¥0.00208（2.86s, 204 tok）vs Thinking ¥0.01051（8.73s, 1,081 推理 tok, 预占 32,768, `breaker=False`），成本 **5.06×**；
   - `spot2_dispersion_style_cost_tradeoff`：非思考 ¥0.00258（4.28s, 261 tok）vs Thinking ¥0.01335（11.31s, 1,361 推理 tok, 预占 32,768, `breaker=False`），成本 **5.17×**；
   - 两组诊断结论高度一致（均准确识别换手混淆、并主张优先做组合缓冲而非重度平滑），实证支持 **主循环坚持关闭 Thinking、仅在极端疑难复盘按需单点启用 32k 预占**。

---

## 四、面向下一阶段 Harness RSI 的准备状态

本阶段已沉淀机器可读的离线 + 真实云端双重失败与研究树数据集（[exp4_failure_dataset.json](../../experiments/p05q/exp4_failure_dataset.json)、[live_exp2_p_vs_q.json](../../experiments/p05q/live_cloud/live_exp2_p_vs_q.json)、[live_exp3_autoresearch.json](../../experiments/p05q/live_cloud/live_exp3_autoresearch.json) 与 12 份研究树 JSON），具备重启受控 Outer Loop RSI 的全部前置条件：
- 每条失败记录严格区分 `evaluator_defect_involved`、`failure_category`、`root_cause`、`produced_new_research_info` 与真实微元成本；
- 真实云端实测已锁定两条极具量化研究价值的高优先级 RSI 目标：**（1）多轮复杂提案的简约性与低换手先验约束；（2）嵌套算子报错后的结构化修复模板**；
- **严格遵守本阶段边界**：P05-Q **未**自动生成任何新 Harness 候选，**未**修改或晋级冻结基线 `H0`、`R1_shadow`、`D0`，所有历史版本与 P05-P 账本保持原封不动。

