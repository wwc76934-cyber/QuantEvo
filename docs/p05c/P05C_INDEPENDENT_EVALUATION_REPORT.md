# QuantEvo P05-C — Track A2/D4/F/G 独立隐藏评测、量化研究能力与双记忆迁移报告 (`P05C_INDEPENDENT_EVALUATION_REPORT.md`)

- **隐藏集托管评测产物**：[hidden_custody_evaluation.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/hidden_custody_evaluation.json)
- **双记忆行为迁移产物**：[memory_transfer_experiment.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/memory_transfer_experiment.json)
- **执行器代码**：[custody_real.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/custody_real.py)、[hidden_eval_runner.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/hidden_eval_runner.py)、[memory_transfer_exp.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/memory_transfer_exp.py)

---

## 1. 诚实治理与隔离边界声明（重要前置披露）

本阶段彻底修复了 P05-B `custody_agent.py` 未绑定真实 Agent 执行器的缺陷：全部隐藏评测均通过真实容器化 Pi Agent 执行、真实解包并核验 `harness.bundle` SHA-256、使用真实计量 `usage.json`（非零模拟值），且 3 项隐藏任务（`hid_skew_lowturn_16y`、`hid_ep_falsify_16y`、`hid_liq_smooth_strat_16y`）**从未进入 Attribution、Proposer 或 Selection 上下文**。

但我们严格履行治理透明原则：上述运行仍在项目开发者本机环境执行，因此 `aggregate_release.json` 明确记录 **`organizational_isolation: false`**（`Developer-hosted custody verification on held-out tasks`），**不得将其表述为跨组织独立保管盲测**。

---

## 2. 真实 Pi 隐藏集托管评测结果（`R0-C` vs `R1_shadow`）

在 3 项全新 16 年 CSI500 隐藏任务上，分别冻结 `R0-C`（Manifest SHA-256 `5a568a32...`）与自主影子父版本 `R1_shadow`（Manifest SHA-256 `b887b7f9...`），使用固定模型 `zai-org/GLM-5.3-Flash` 执行端到端单次锁定评测（`execution.jsonl` 原子 `O_CREAT | O_EXCL` 锁），仅释放聚合指标：

| 聚合指标（3 项全新隐藏任务） | `R0-C`（Engineering Parent） | `R1_shadow`（Autonomous Gen-1） | Delta / Ratio |
|---|---:|---:|---:|
| `real_pi_agent_executed` | `True` | `True` | 真实容器执行 |
| `organizational_isolation` | `False` | `False` | 开发者托管留出验证 |
| 有效完成数 (`passed`) | `2 / 3` | `2 / 3` | `0` |
| 致命违规运行数 | `1` | `1` | `0` |
| **平均 `quality_v2`** | `0.7900` | **`0.8033`** | **`+0.0133`** |
| `financial_correctness` | `0.7667` | `0.7667` | `0.0000` |
| **`research_depth`** | `0.6667` | **`0.7778`** | **`+0.1111`（与 Selection `+0.1000` 高度一致！）** |
| `evidence_utilization` | `0.9333` | `0.8667` | `-0.0666` |
| `strategy_research_quality` | `0.8333` | `0.8333` | `0.0000` |
| `research_autonomy` | `0.8667` | `0.8667` | `0.0000` |
| 真实总费用 (`real_total_cost_cny`) | `¥0.4877` | `¥0.5486` | `cost_ratio = 1.1249` |
| 真实总 Token | `461,987` | `606,277` | `+31.2%` |
| 真实总墙钟 (`real_total_wall_s`) | `2,177.2s` | **`2,136.3s`** | **`-40.9s`（更快）** |

### 关键观察与披露
1. **研究深度的跨任务泛化信号**：`R1_shadow` 在从未见过的 3 项隐藏任务上复现了在 Selection 集上观测到的 **`research_depth` 增益（Selection `+0.1000` → Hidden `+0.1111`）**，总墙钟反而略快（`-40.9s`），`R0-C` 的前置截断拦截亦在 `hid_ep_falsify_16y` 实战触发（`pre_blk=1`）且该任务取得 `1.000` 满分。
2. **小样本审慎解释**：由于隐藏集仅 3 项任务，净分差 `+0.0133` 且两臂均为 `2/3` 有效完成（`R0-C` 失手于 `hid_liq_smooth_strat_16y`，`R1_shadow` 失手于 `hid_skew_lowturn_16y`），说明 `R1_shadow` 在未见任务上表现出**非退化且偏向正向的深度迁移，但远未达到可晋级生产 `H0` 的强泛化置信度**。
3. **如实披露一处托管配置细节**：`custody_real.py` 为共享网关设置了 `run_calls = max(call_budget) = 26`，导致 `hid_ep_falsify_16y`（任务预算 24）在发生 1 次前置拦截重试后实际调用达到 `27/24`；后续工程应将调用上限细化至单次 grant 级别。

---

## 3. Track F：真实开放式量化 AutoResearch 能力验证

P05-C 全部 12 项任务均运行在 2009–2025 CSI500 16 年真实 PIT 长期面板与 TS-CSNet V2 真实成本回测引擎上，**未退化为任何固定因子菜单选择**。Agent 自主编写因子代码、执行中性化与头对头回测，并在**主动证伪与负向发现**上展现了可信的专业判断：

| 任务 ID | 任务族 | 最高实测 `quality_v2` | 自主得出结论 (`verdict`) | 量化研究行为验证 |
|---|---|---:|---|---|
| `dev_amp_vol_16y` | 因子增量研究 | `1.000` (`DeepSeek-V4.1-Flash`) | `supports` | 原始 vs 行业市值中性化对比 + 子时期稳定性 + 回测全数值接地 |
| `dev_falsify_volshock_16y` | **主动证伪** | `0.960` (`GLM-5.3-Flash`) | **`opposes`** | 未事后翻向，诚实识别短期价量动量反号与高换手崩塌后收敛 |
| `sel_turn_accel_falsify_16y` | **主动证伪** | `1.000` (`R1_CAND`) | **`opposes`** | 完整 0x/1x/2x 费用证伪换手加速度无正向可交易 Alpha |
| `sel_causal_regime_mom_16y` | 因果状态研究 | `1.000` (`R1_CAND`) | **`insufficient`** | 严格因果滚动 252 日波动门控未显著击败无条件动量，诚实报告证据不足 |
| `sel_quality_turn_16y` | PIT 质量互补 | `1.000` (`R1_shadow`) | **`insufficient`** | 2014–2025 `pub_date` PIT 质量叠加 `low_turn60` 未证明稳定增量，诚实拒绝 |
| `sel_bp_lowvol_strat_16y` | 策略归因 | `1.000` (`R1_CAND`) | `supports` | 独立头对头回测对比单腿 `1/pb_mrq`、低波与组合的净 IR/Beta/2x 费用 |
| `sel_downside_beta_16y` | 下行风险增量 | `1.000` (`R0-C` & `R1_CAND`) | `supports` | 控制 `vol10`/`low_turn60`/规模/PIT 行业后的残差 IC 与回测验证 |

---

## 4. Track G：双记忆系统受控行为迁移实验（`Memory-ON` vs `Memory-OFF`）

我们构建了严格分离的 [DualMemoryStore](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/memory_v2.py)（[financial_memory.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/memory/financial_memory.json) 与 [harness_memory.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/memory/harness_memory.json)），并在 3 对平衡任务上对比了注入历史知识（`Memory-ON`）与空白知识库（`Memory-OFF`）的**真实研究行为变化**：

| 配对任务 | `MEM_OFF` (`q2` / 调用 / 费用 / 重复试探 / KB 查询) | `MEM_ON` (`q2` / 调用 / 费用 / 重复试探 / KB 查询) | 行为变化分析 |
|---|---|---|---|
| `dev_falsify_volshock_16y` | `0.820` / `9` / `¥0.0657` / `0` / `1` | `0.820` / `9` / `¥0.1051` / `0` / `2` | 质量持平，均诚实证伪停止 |
| `sel_turn_accel_falsify_16y` | `0.840` / `13` / `¥0.1994` / `1` / `5` | `0.820` / **`9` (`-4`)** / **`¥0.0826` (`-58.6%`)** / **`0` (`-1`)** / **`1`** | **清晰正向效率迁移**：首查命中换手证伪先验，省去 4 次重复查询与 1 次冗余实验，成本直降 58.6% |
| `dev_multileg_strat_16y` | `0.384` / `12` / `¥0.1059` / `2` / `3` | `0.224` / `11` / `¥0.1038` / `4` (`+2`) / `1` | **发现“先验锚定”副作用**：`MEM_ON` 围绕历史低换手+动量配方反复微调而缺乏 AST 结构多样性，导致冗余试探增加且未免于超时 |
| **3 对合并** | **`0.6813` / `34` / `¥0.3710` / `3` / `9`** | **`0.6213` (`-0.060`) / `29` (`-5`) / `¥0.2915` (`-21.4%`) / `4` / `4`** | **真实混合迁移**：降本增效明显（`-21.4%`），但开放策略任务存在先验锚定风险 |

**Harness Evolution Memory 的正向迁移证据**：相比 Financial Memory 的混合结果，`harness_memory.json` 在 Outer Loop 上展现了**极高价值的直接行为改变**——`DeepSeek-V4.1-Flash` 在 Round 1 实际吸收了 P05-B `R1A` 提示词膨胀失败教训（放弃扩写 Skills、改为精准单文件修改 `.ts` 扩展），并在 Round 2B 吸收了 Round 2A 整文件重写截断教训，成功产出通过 4/4 真实 Node/TS 行为测试的跨代补丁。
