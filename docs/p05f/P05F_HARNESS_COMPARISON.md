# QuantEvo P05-F — Harness 增量价值对照实验协议与现状 (`P05F_HARNESS_COMPARISON.md`)

- **冻结配置文件**：[configs/p05f.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/configs/p05f.json)
- **执行与汇总模块**：[pilot.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/pilot.py)、[acceptance.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/acceptance.py)
- **当前执行状态**：**协议与代码已冻结并离线验证；6 场云端实跑待费用/上限/外发三项解锁（已实耗 ¥0.00）**。

---

## 一、实验组定义（公平、强基线、防泄漏）

| 组别 | 定义 | 工具 / 安全 / 资源 | 差异变量 |
|---|---|---|---|
| `B0` | **Minimal Strong Pi**（原生强基线） | `read, bash, edit, write` + `/data/schema.json` + `/evaluate.py` + `/tools/backtest.py`；同等隔离容器、预算与算力 | 无 D0 扩展、无 QuantEvo Skills、无记忆库、无控制面 `verified_summary` 摘要 |
| `B1` | **QuantEvo Current Harness** | 同上 | 加载冻结 `D0` 扩展、研究 Skills、隔离 `DualMemoryStore` 及控制面 `verified_summary` |
| `S` | **Sham Control** | 同上 | 与 `B1` 功能完全一致，独立运行以估计模型自身随机波动 |
| `B3` | **Ablation（待触发）** | 同上 | 仅在 `B1 - B0` 大于 `|B1 - S|` 时触发；在 `B1` 基础上移除 `verified_summary` |
| `B2` | **Autonomous Evolved** | 同上 | 当前 `null`；仅在 P3 基于真实自主失败生成并通过回归/挑战测试后冻结 |

---

## 二、冻结的 6 场交错试点方案（10 元预算上限）

- **统一硬边界**：`deepseek-ai/DeepSeek-V4.1-Flash`、`temperature = 0.4`、最多 `24` 次模型决策请求、硬超时 `1200s`、强制在 `900s` 记录中间交付快照（`checkpoint_900s.json`）、单场保守上限 `¥1.50`、试点总设计上限 `¥10.00`、各组完全隔离工作区与记忆写入。
- **交错顺序与任务冻结**：
  1. **Task 1 (`task1_mechanism_lowturn_mom`, `exposed_dev_validation`)**：`B0 → B1 → S`
     - 研究中证 500 低换手与动量组合超额收益来源，控制行业、市值、Beta、流动性，比较单因子、加性组合与交互组合，要求区分因子残差化与持仓风险暴露，计入换手与成本；**严禁注入 P05-E `study.json` 结论或公式**。
  2. **Task 2 (`task2_open_discovery`, `new_open_dev_task_not_formal_oos`)**：`S → B1 → B0`
     - 基于中证 500 历史数据自主提出可证伪、有经济逻辑、可实现的预测假设并完成代码、检验、反证与回测；**不指定公式，禁止复用 P05-E 开盘买压案例**。
- **留出集隔离承诺**：以上两题均归为开发验证，**绝不包装为正式样本外验证**；独立留出任务协议已在 `configs/p05f.json["heldout_protocol"]` 单独预留。

---

## 三、控制面四维验收与对比汇总规则

[acceptance.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05f/acceptance.py) 强制执行：
- **核心指标**：完整研究任务的控制面独立验收率（`accepted_valid`，严禁仅凭 `report.md` 存在或 `claims.json` 自报判优）。
- **强制防混杂**：自动对每场已核验实验运行 `comparison()`，检测是否同时改动多个研究变量。
- **运行模式硬隔离**：`assert_single_run_mode(..., "autonomous_model_run")` 禁止混入 `scripted_replay` 或 `operator_assisted_run`。
- **探索性定位**：6 场试点仅用于观察 `B1 vs B0`、`B1 vs S` 波动、每题行为差异及是否值得做 `B3` 消融，**不作统计显著性或晋级声明**；语义深度与经济合理性显式标为 `pending_independent_blind_review`。
