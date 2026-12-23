# QuantEvo P05-R — 研究树与完整尝试轨迹规范及历史轨迹审计

- **核心组件**：[`quantevo/p05r/trajectory.py`](../../quantevo/p05r/trajectory.py)（`ProposalAttempt` + `FullResearchTreeR`）
- **历史审计数据来源**：[`experiments/p05r/p05q_independent_audit.json`](../../experiments/p05r/p05q_independent_audit.json)
- **P05-R 实盘云端研究树状态**：**`NOT_RUN`**（等待负责人显式授权 P05-R 独立云端预算后生成至 `experiments/p05r/live_cloud/trees/`）

---

## 一、从“仅保存成功节点”到“全量尝试轨迹账本”

P05-Q 审计暴露出一项严重可观测性缺陷：当模型在第 2 轮连续 3 次提案被预检拦截时（案例 A），`tree.json` 只落盘成功评估的 `ExperimentNode`，导致 3 次被拒绝的公式正文、拒绝原因与反馈文本永久丢失，事后只能依靠 SQLite 账本的 Token 增量间接推断。

P05-R 在 `FullResearchTreeR` 中强制落盘 **全部模型尝试（`attempts`）与全部成功节点（`nodes`）的双层结构**：

| 字段类别 | 持久化字段 | 审计用途 |
| :--- | :--- | :--- |
| 尝试身份与拓扑 | `attempt_id`, `round_index`, `retry_index`, `parent_id`, `linked_experiment_id` | 重建完整尝试序列、重试链路与分支来源 |
| 提案与结构遥测 | `action_kind`, `raw_proposal`, `formula_main`, `formula_challenge`, `hypothesis`, `ast_complexity`, `countertest_purpose`, `countertest_expected` | 客观度量 AST 深度、算子数、条件分支、冗余 `* 0` 与反证意图 |
| 拦截与反馈闭环 | `status`（7 态）, `rejection_reason`, `feedback_given` | 精准评估 Harness 错误反馈能否引导局部修复 |
| 真实资源消耗 | `prompt_tokens`, `completion_tokens`, `cost_cny`, `elapsed_s` | 对账单次尝试真实费用与提前停止/重试损耗 |
| 树级汇总指标 | `total_model_attempts`, `accepted_attempts`, `rejected_attempts`, `early_stop_attempts`, `valid_experiments`, `distinct_mechanisms`, `evidence_based_followups`, `rounds_with_rejection`, `rounds_recovered_after_rejection`, `recovery_success_rate`, `invalid_complexification_count` | 直接支撑 Tier-1/2/4 预注册指标与单机制 RSI 归因 |

---

## 二、已审计的历史 P05-Q 真实云端研究树（开发集证据）

以下为 P05-Q 真实云端 Exp 3 两大主题多轮研究树的完整结构与 AST 复杂度复核记录（未修改任何历史文件，缺失被拒正文一律如实标注 `UNKNOWN`）：

### 2.1 主题一（案例 A）：日内下影线多轮研究树

```text
live_theme1_lower_shadow_multi_round_autoresearch (selected: node-01)
├── [Round 1 | accepted] node-01
│   ├── formula: rank(safe_div(emin(hfq_open, hfq_close) - hfq_low, rolling_std(..., 20))
│   │                 - safe_div(rolling_mean(..., 20), rolling_std(..., 20)) * 0
│   │                 + safe_div(..., rolling_std(..., 20)))
│   ├── AST: depth=10, nodes=64, ops=23, branches=0, params=4, redundant_zero_mult=True
│   ├── Exploration: mean_ic=-0.01491, full_ic=-0.01109, 1x=-13.54%, turn=20.61x
│   └── Holdout (P05-Q sampled Oracle): mean_ic=-0.00291, full_ic=-0.00368, 1x=-6.06%, turn=22.45x
└── [Round 2 | 3 consecutive rejections -> exploration collapsed]
    ├── Ticket #50 (settled, 1864->636 tok, ¥0.008816) | formula & reason: UNKNOWN (unlogged in P05-Q)
    ├── Ticket #51 (settled, 2553->630 tok, ¥0.010146) | formula & reason: UNKNOWN (unlogged in P05-Q)
    └── Ticket #52 (settled, 3237->630 tok, ¥0.011514) | formula & reason: UNKNOWN (unlogged in P05-Q)
```

### 2.2 主题二（案例 B）：日内收益离散度多轮研究树

```text
live_theme2_intraday_dispersion_stability_multi_round_autoresearch (selected: node-03)
├── [Round 1 | accepted] node-01 (initial)
│   ├── AST: depth=10, nodes=25, ops=11, branches=0, params=3, nested_roll=2
│   └── Exploration: mean_ic=+0.00687, full_ic=-0.01138, 0x=-1.43%, 1x=-7.09%, turn=19.71x
├── [Round 2 | accepted] node-02 (cost_mitigation)
│   ├── AST: depth=10, nodes=33, ops=14, branches=1, params=7, nested_roll=3
│   └── Exploration: mean_ic=+0.00807, full_ic=-0.00309, 0x=-0.21%, 1x=-4.77%, turn=15.53x
├── [Round 3 | accepted | SELECTED] node-03 (interaction_mechanism)
│   ├── AST: depth=11, nodes=37, ops=15, branches=1, params=5, nested_roll=3
│   ├── Exploration: mean_ic=+0.01553, full_ic=+0.00468, 0x=+4.34%, 1x=-1.75%, turn=19.95x
│   ├── Validation: full_ic=+0.00146, 1x=-2.78%
│   └── Holdout (P05-Q sampled Oracle): mean_ic=+0.00907, full_ic=-0.00312, 1x=-3.41%, turn=21.74x
└── [Round 4 | accepted | invalid_complexification] node-04 (cost_mitigation)
    ├── AST: depth=12, nodes=66, ops=27, branches=2, params=11, nested_roll=3
    └── Exploration: mean_ic=+0.00350, full_ic=-0.00080, 0x=+1.99%, 1x=-2.90%, turn=16.35x
```

---

## 三、P05-R 6 项全新冻结评测任务的研究树与轨迹产出位置

| 评测任务 ID | 机制类别 | 共享起点 + A0/A1/A2/A3 实盘研究树状态 | 授权后预计产出路径 |
| :--- | :--- | :---: | :--- |
| `eval_r1_gap_reversal_fade` | 隔夜与日内收益分解 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r1_gap_reversal_fade_*_tree.json` |
| `eval_r2_amihud_impact_shock` | 量价关系与流动性冲击 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r2_amihud_impact_shock_*_tree.json` |
| `eval_r3_vol_clustering_persistence` | 波动聚集与风险状态 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r3_vol_clustering_persistence_*_tree.json` |
| `eval_r4_kaufman_path_efficiency` | 价格路径与趋势效率 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r4_kaufman_path_efficiency_*_tree.json` |
| `eval_r5_abnormal_turnover_surge` | 交易活跃度异常 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r5_abnormal_turnover_surge_*_tree.json` |
| `eval_r6_reversal_vol_regime_interaction` | 短期反转与波动状态交互 | **`NOT_RUN`** | `experiments/p05r/live_cloud/trees/eval_r6_reversal_vol_regime_interaction_*_tree.json` |

> **说明**：离线合成面板管道冒烟测试已验证 `FullResearchTreeR` 的共享初始节点签名一致性、被拒绝提案（`rejected_syntax`）的完整落盘以及结构化反馈后的重试恢复统计；该冒烟结果仅用于验证代码链路，绝不替代上述 6 项任务的真实云端研究树。
