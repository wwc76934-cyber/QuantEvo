# QuantEvo P05-S 预算精确对账、非干扰审计与复现指南

**主报告**：[P05-S 最终研究报告](./P05S_FINAL_REPORT.md) · **析因与消融矩阵**：[2×2 析因分解](./P05S_FACTORIAL_AND_ABLATION.md)  
**机器可读原始记录**：[p05s_offline_verification.json](../../experiments/p05s/p05s_offline_verification.json) · [live_s_factorial_n12_results.json](../../experiments/p05s/live_cloud/live_s_factorial_n12_results.json)

---

## 一、精确 1-micro-CNY 账本闭包审计

P05-S 使用完全独立的 SQLite 预算账本（`.lab/p05s/ledger/shared.sqlite3`），硬上限设为 **¥6.50**（确保 `P05-R + P05-S <= ¥8.625 < ¥9.50` 扩展授权天花板）。

### 1.1 P05-S 账本总览与零差额闭包

| 核查项目 | SQLite 账本实测值 | JSON 报告汇总值 | 差额（micro-CNY） |
|---|---:|---:|---:|
| 总请求票据数 | 391 | 391 | 0 |
| `settled` 正常结算票据（费用） | 390（`3,998,394` / ¥3.998394） | 390 | 0 |
| `uncertain_interrupted` 保守全额计费票据（费用） | 1（`55,870` / ¥0.055870） | 1 | 0 |
| **总实扣费用** | **`4,054,264`（¥4.054264）** | **`4,054,264`（¥4.054264）** | **0** |
| 预算剩余（相对于 ¥6.50 硬上限） | ¥2.445736 | ¥2.445736 | 0 |
| `charged_micro > reserved_micro` 越界次数 | **0** | **0** | 0 |
| 熔断器状态（`breaker`） | `(1, 0, None, None)`（未熔断） | `breaker_tripped = false` | 一致 |
| 非思考模式推理 Token 总数（`reasoning_tokens`） | **0** | **0** | 0 |
| 观测模型身份（`observed_model`） | 390 × `deepseek-ai/DeepSeek-V4.1-Flash` + 1 × 空（TLS EOF） | 100% 匹配 | 一致 |

> **单笔 TLS 断流取证记录**：`eval_s10_open_excursion_asymmetry_A3B_StructuredRecovery-claims` 第 1 次尝试遭遇 `<urlopen error [SSL: UNEXPECTED_EOF_WHILE_READING]>`。网关严格按保守计费契约扣除全部预占 `55,870` micro-CNY（状态 `uncertain_interrupted`），不触发全局误熔断，并由重试请求成功完成结算。

### 1.2 分项归集闭包（按任务初始化 + 五实验臂）

| 费用归属 | 实扣费用（CNY） | 占比 |
|---|---:|---:|
| 12 道题共享初始化（`shared_init`） | ¥0.074016 | 1.83% |
| `A1_IndependentMultistart`（12 场） | ¥0.733542 | 18.09% |
| `A2_Q0S_Baseline`（12 场） | ¥0.768478 | 18.95% |
| **`A3A_ParsimonyCost`（12 场）** | **¥0.718890** | **17.73%** |
| `A3B_StructuredRecovery`（12 场） | ¥0.891268 | 21.98% |
| `A3AB_ParsimonyRecovery`（12 场） | ¥0.868070 | 21.41% |
| **分项加总** | **¥4.054264** | **100.00%** |
| **SQLite `SUM(charged_micro)/1e6`** | **¥4.054264** | **差额 `0` micro-CNY** |

按调用角色拆解：`research_claims_r`（76 笔，¥1.139956）、`propose_baseline`（112 笔，¥0.945422）、`independent_reviewer_r`（60 笔，¥0.580908）、`propose_structured_recovery`（52 笔，¥0.484034）、`propose_parsimony_plus_recovery`（47 笔，¥0.467610）、`propose_parsimony_cost`（44 笔，¥0.436334）。

### 1.3 跨阶段累计总账（P05-K 至 P05-S）

| 阶段 | 确认支出（micro-CNY） | 确认支出（CNY） | 备注 |
|---|---:|---:|---|
| P05-K 至 P05-Q 历史基线 | `19,723,756` | ¥19.723756 | 冻结不变 |
| P05-R（扩展批次） | `2,124,842` | ¥2.124842 | 216 票据，只读复核未变动 |
| **P05-S（N=12 2×2 析因）** | **`4,054,264`** | **¥4.054264** | 391 票据，0 越界，0 熔断 |
| **R + S 扩展授权合计** | **`6,179,106`** | **¥6.179106** | **对比 ¥9.50 授权上限节余 ¥3.320894** |
| **K 至 S 历史累计总额** | **`25,902,862`** | **¥25.902862** | 完整可审计 |

---

## 二、非干扰与产物完整性审计

| 审计对象 | 核查结果 |
|---|---|
| 正式生产基线 `H0` | 未修改（`h0_modified = False`） |
| P05-R 冻结基线 `Q0` 与 `quantevo/p05r/` 代码 | 零修改（`q0_modified = False`） |
| P05-Q / P05-R SQLite 历史账本 | 只读验证完全一致：P05-Q = `82` 票据 / `630,658` micro-CNY；P05-R = `216` 票据 / `2,124,842` micro-CNY |
| 历史实验目录 `experiments/p05p/`、`p05q/`、`p05r/` | 零改动、零覆盖 |
| P05-S 产物目录 `experiments/p05s/live_cloud/` | 60 份封存 `holdout_vault/*.json` + 60 份 `trees/*.json` + 60 份 `reports/*.md` + 72 份断点（12 `shared_init` + 60 臂）全部齐备 |
| Purge-Safe V2 物理时间边界 | 60/60 场 `first_signal_date = 2023-01-13 >= 2023-01-09`，`purge_gap_respected = True`，`zero_future_v2_rows = True`，`0` 违规 |
| 仓库卫生扫描 | `quantevo/p05s/`、`tests/test_p05s_fixes_and_factorial.py`、`docs/p05s/`、`experiments/p05s/` 零绝对路径、零密钥泄露 |

---

## 三、复现命令

```powershell
# 1. 运行 P05-Q / P05-R / P05-S 全部回归与行为测试（43 项）
pytest -q tests/test_p05s_fixes_and_factorial.py tests/test_p05r_rsi_and_evaluator.py tests/test_p05q_oracle_and_core.py

# 2. 零成本离线验证（P0 Fix #1 Amihud 预检 + P0 Fix #2 六例真实面板全截面回放 + 12 题重合度审计）
python -m quantevo.p05s.live_runner_s --offline-verify

# 3. 断点续跑 / 复现真实云端 N=12 2×2 析因批次（需显式授权环境变量与独立账本上限）
# python -m quantevo.p05s.live_runner_s --live
```
