# QuantEvo P05-R — 受控对照实验设计、六项全新冻结评测任务与离线冒烟验证

- **任务冻结指纹**：`frozen_eval_tasks_sha256 = ce396a201e5de03921f2c75c`（[`experiments/p05r/tasks_and_overlap_audit.json`](../../experiments/p05r/tasks_and_overlap_audit.json)）
- **实盘云端对照实验状态（A0 / A1 / A2 / A3）**：**`NOT_RUN`**（当前 P05-R 实盘支出 `¥0.00`，等待项目负责人就 Core `<= ¥5` 或 Extended `<= ¥10` 方案下达显式新授权；绝不自动继承 P05-Q 余额，绝不虚构任何实盘云端结果）
- **离线管道冒烟状态**：已完成合成面板零费用管道冒烟（`OFFLINE_SYNTHETIC_PIPELINE_SMOKE_ONLY`，仅用于验证代码链路，**严格与真实 LLM 能力结果隔离**）

---

## 一、开发集与六项全新冻结评测任务严格隔离及重叠审计

开发集（4 项，源自 P05-P/P05-Q 历史主题：`dev_lower_shadow`、`dev_intraday_dispersion`、`dev_overnight_gap`、`dev_vol_asymmetry`）仅用于失败收集、归因与 RSI 候选开发。

以下 **6 项全新冻结评测任务**在 RSI 提案生成与 `R1` 选择期间完全不可见，覆盖 6 个彼此正交的金融研究机制，且全部通过自动化机制碰撞与双字词 Jaccard 相似度审计（`all_eval_mechanisms_unique = True`，`any_mechanism_collision_with_history = False`，最大词面 Jaccard 仅 **`0.1026`**，远低于 `0.35` 阈值）：

| # | 任务 ID | 研究机制大类 | 任务标题 | 核心字段 | 历史机制碰撞 | 最大双字 Jaccard | 最近历史任务 | 审计结果 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- | :---: |
| 1 | `eval_r1_gap_reversal_fade` | 隔夜与日内收益分解 | 隔夜跳空后的日内回吐耦合强度 | `hfq_open, hfq_close` | `False` | `0.0897` | `dev_lower_shadow` | **通过** |
| 2 | `eval_r2_amihud_impact_shock` | 量价关系与流动性冲击 | 单位成交额价格冲击（Amihud 非流动性）的异动收窄 | `hfq_close, amount` | `False` | `0.0688` | `dev_intraday_dispersion` | **通过** |
| 3 | `eval_r3_vol_clustering_persistence` | 波动聚集与风险状态 | 收盘收益率波动率期限斜率与聚集持续性 | `hfq_close` | `False` | `0.0516` | `dev_vol_asymmetry` | **通过** |
| 4 | `eval_r4_kaufman_path_efficiency` | 价格路径与趋势效率 | 多日价格净位移与累计路径总长度之比（趋势效率） | `hfq_close` | `False` | `0.0886` | `dev_lower_shadow` | **通过** |
| 5 | `eval_r5_abnormal_turnover_surge` | 交易活跃度异常 | 换手率相对自身中长期中枢的突发异动偏离 | `turn` | `False` | `0.1026` | `dev_intraday_dispersion` | **通过** |
| 6 | `eval_r6_reversal_vol_regime_interaction` | 短期反转与波动状态交互 | 短期收益反转在高低波动个股状态下的条件有效性 | `hfq_close` | `False` | `0.0516` | `dev_intraday_dispersion` | **通过** |

---

## 二、实盘云端四臂受控对照实验矩阵（状态：`NOT_RUN`）

授权启动 `python -m quantevo.p05r.live_runner_r --plan core`（核心方案，硬顶 `¥4.80 <= ¥5.00`）后，系统将在全部 6 项全新冻结评测任务上运行以下 4 臂（共 24 场受控运行 + 6 个共享起点）：

| 比较维度 | `A0_SingleRound` | `A1_IndependentMultistart` | `A2_Q0_EvidenceGuided` | `A3_R1_ShadowCandidate` |
| :--- | :---: | :---: | :---: | :---: |
| 基础模型与采样 | `DeepSeek-V4.1-Flash` (`thinking=False`, `T=0.4`) | 相同 | 相同 | 相同 |
| Harness 版本 | `Q0-frozen-1.0` | `Q0-frozen-1.0` | `Q0-frozen-1.0` | `R1-cand-A-parsimony-cost` |
| 共享初始节点 `node-01` | 共享 | 共享 | 共享 | 共享 |
| 最大轮数 / 调用 / 重型评估 | `1 / 6 / 1` | `4 / 14 / 4` | `4 / 14 / 4` | `4 / 14 / 4` |
| 前序实验表现反馈 | 无 | 无（仅去重） | 探索集标准反馈 | 探索集成本拖累 + AST 遥测 |
| 评测器与留出规则 | `E_R-1.0`（全截面 Oracle + Purge-Safe V2） | 相同 | 相同 | 相同 |
| **当前实盘执行状态** | **`NOT_RUN`** | **`NOT_RUN`** | **`NOT_RUN`** | **`NOT_RUN`** |
| **实盘 Tier-1 验收率** | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |
| **实盘留出 `full_IC` / `1x` / 换手** | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` | `NOT_RUN` |

---

## 三、离线合成面板四臂管道冒烟验证（`¥0.00`，非 LLM 能力证明）

为确保授权后一键运行零管道故障，`experiment_r.py` 已在 320 日 × 52 股合成面板上完成 A0–A3 共享起点、被拒尝试落盘与 `E_R` 验证/留出全链路冒烟（[`experiments/p05r/preregistration_and_budget.json`](../../experiments/p05r/preregistration_and_budget.json)）：

| 冒烟臂 | Harness | 共享起点签名 `node-01` | 总尝试 / 接受 / 拒绝 | 恢复率 | 验证 Oracle 层级 | 留出 Oracle 层级 | 留出双前缀因果 | 真实云端费用 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `A0_SingleRound` | `Q0-frozen-1.0` | `5a4b7fddd6706f99` | `1 / 1 / 0` | `N/A` | `full_universe_verified` | `full_universe_verified` | `True` | `¥0.00` |
| `A1_IndependentMultistart` | `Q0-frozen-1.0` | `5a4b7fddd6706f99` | `3 / 2 / 1` (`rejected_syntax`) | `1.0` | `full_universe_verified` | `full_universe_verified` | `True` | `¥0.00` |
| `A2_Q0_EvidenceGuided` | `Q0-frozen-1.0` | `5a4b7fddd6706f99` | `3 / 2 / 1` (`rejected_syntax`) | `1.0` | `full_universe_verified` | `full_universe_verified` | `True` | `¥0.00` |
| `A3_R1_ShadowCandidate` | `R1-cand-A-parsimony-cost` | `5a4b7fddd6706f99` | `3 / 2 / 1` (`rejected_syntax`) | `1.0` | `full_universe_verified` | `full_universe_verified` | `True` | `¥0.00` |

> **严格区分声明**：上表仅验证 **共享起点签名一致（`5a4b7fddd6706f99`）、被拒尝试全量记录、`full_universe_verified` 验证/留出 Oracle、一次开启留出锁及双前缀因果** 的工程管道正确性，**绝对不代表真实云端模型的自主研究能力或 RSI 收益**。
