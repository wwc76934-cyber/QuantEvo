# QuantEvo P05-F — 基于真实失败的 Harness RSI 闭环报告 (`P05F_RSI_EXPERIMENT.md`)

- **核心模块**：[rsi_f.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/rsi_f.py)
- **离线验证与经验账本**：[rsi_offline_readiness.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/rsi_offline_readiness.json)、[rsi_experience.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05f/rsi_experience.json)
- **当前状态**：**离线十步闭环（失败挖掘、NovaHarness 对比压缩、规范路径与防 Reward Hacking 守卫、真实 Docker 行为回归与独立挑战测试）已 100% 跑通；因无新一轮云端付费授权，`B2` 严格保持未创建（不人工代写补丁冒充自主进化，不宣称递归能力提升）。**

---

## 一、允许访问开发轨迹的真实失败统计（零留出集接触）

`mine_allowed_dev_failures()` 仅扫描允许访问的 P05-C `runs_dev_r0c/` 与 P05-D `cost_flip` 公开审计记录（`heldout_accessed = false`），并经锁定上游 NovaHarness `86983a3b` 的 `rsi.minibatch.item_contrast.compact` 压缩核验（扫描 26 步，1,657 字符）：

| Section 6 失败类别 | 观察次数 | 典型真实案例与可检验假设 |
|---|---:|---|
| `timeout_before_delivery` | 3 | P05-C 3/4 Dev 任务在完成 3–6 次评估后触及墙钟未交付完整报告 → 假设 `H-RSI-1`（分离模型等待与工具耗时以改善交付节奏） |
| `duplicate_same_experiment` | 3 | `dev_multileg_strat_16y` 6 次评估仅 3 个唯一代码哈希 → 假设 `H-RSI-2`（在控制面反馈提示相同 `code_sha256` 命中，不粗暴禁用合法复核） |
| `invalid_or_confounded_control` | 2 | P05-D `sel-0-C`、`sel-4-C` 同时改动信号与窗口/费用却归因于单一变量 → 假设 `H-RSI-3`（在反馈中暴露多变量混杂警告） |
| `ineffective_param_search` | 1 | `dev_liq_crowding_16y` 5 个代码产生仅 4 个唯一结果指纹 |

---

## 二、离线隔离预检与独立挑战测试验证

在不触碰 `H0` (`0cf4bf78`)、`R1_shadow` (`27678933`)、`D0` (`0d5aa44f`) 的隔离临时目录中执行验证，全部 4 项闸门通过：

1. **父版本 `D0` 行为基线**：真实 Docker `quantevo/pi:p02` 内 4/4 Node/TS 行为测试全通过（前置拦截、异常透传与恢复、trials 同步、预算警告）。
2. **规范路径与防 Reward Hacking 守卫**：成功拦截引用 `evaluator_v2` / 隐藏任务名的违规补丁（`reward_hacking_guard_blocks_forbidden_ref = true`）。
3. **独立负向挑战测试**：向扩展注入“移除前置 `throw` 导致 `head -c` 漏过”的隐蔽退化，挑战测试准确判定失败并拦截（`challenge_catches_injected_regression = true`）。
4. **严格准入与不伪造声明**：待 P1 6 场真实自主运行产生新失败轨迹且预算解锁后，方由自主 Proposer 提出 `B2` 并进入新完整任务配对验证；在此之前绝不提前生成 `B2` 或修改 `H0`/`R1_shadow`。
