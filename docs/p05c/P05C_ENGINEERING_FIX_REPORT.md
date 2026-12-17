# QuantEvo P05-C — Track A 工程修复与运行时可靠性报告 (`P05C_ENGINEERING_FIX_REPORT.md`)

- **阶段分支**：`p05c/reliable-recursive-harness-evolution`
- **基线提交**：P05-B `59bba0667bb7e35f23b015428a30f4980796c992`
- **正式生产基线 `H0`**：`0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6`（**严格冻结未改动**）
- **上游 NovaHarness 锁定版本**：`86983a3b6a4fea2191ffa719022cbeb767397e4f`（**未修改**）
- **历史产物保留承诺**：P05-B 历史 `R0`（`820a6ca5ddca764e...`）、`R1B`（`bb53c0b8...`）及全部 P01–P05-B 记录、账本与拒绝结论均原样保留。

> **严格归因声明**：本报告记录的 `ENG-01` 至 `ENG-05` 及新工程参考基线 `R0-C`（`498aa1d8140e406f3ddbce7dc55ea90dc9bd2c9865ceb1fe19b15eb40d849961`）均为**人工工程修复**，**严禁将其中任何收益计入 Agent 自主 Harness RSI 成果**。P05-C 的全部自主 RSI 对比实验均以 `R0-C` 为冻结父版本进行配对评估。

---

## 1. Engineering Fix Ledger（`experiments/p05c/engineering_fix_ledger.json`）

| Fix ID | Track | 来源问题（P05-B 审计发现） | 工程修复方式 | 行为测试验证 | 对历史结论的影响 |
|---|---|---|---|---|---|
| `ENG-01` | A1 | 历史 `R1B`（`bb53c0b8`）将 `head -c` / `tail -c` 拦截写在 `auditBash()` 的 `try {} catch {}` 内且位于 `base.execute()` 之后，导致危险命令仍执行（`marker_created=true`）、异常被静默吞掉（`threw_error=false`），同时 `return r;` 后残留不可达死代码。 | 新建独立工程参考基线 `R0-C`（[qe-harness-p05c.ts](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/agents/p05c/r0_c/extensions/qe-harness-p05c.ts)），将 `checkPreExecutionCommand()` 移至 `base.execute()` **之前**且置于 `try/catch` **之外**；导出 `buildBudgetWarning()` 在墙钟/调用余量不足且核心产物缺失时输出紧急提示；彻底清除死代码。 | **通过（4/4 真实 Node/TS 行为测试）**；同时在同一测试驱动下成功复现并捕获历史 `R1B` 缺陷。 | 历史 `R0` 与 `R1B` 及其拒绝结论原样保留。 |
| `ENG-02` | A1 | P05-B `egress_b.py` 在工具输出被截断为不完整 `QE_TRUSTED_RECEIPT_JSON:{...` 预览时直接返回 HTTP 400 中止整场 Pi 会话（P05-B 累计丢失 4 场运行）。 | 在 [gateway_c5.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/gateway_c5.py) 实现 `enforce_egress_boundary_v31`：仅对缺失闭合花括号的不完整截断预览进行安全脱敏（`truncated_receipt_withheld`），而对任何完整的伪造、篡改、过期、重放 HMAC 回执以及密钥、`SH/SZ` 股票代码继续实施严格 HTTP 400 硬拦截。 | **通过**（`test_egress_v31_redacts_truncated_preview_but_blocks_forged_receipt`）。 | 不回溯改写 P05-B 运行成绩；消除 P05-C 对照实验中的非研究性中断噪声。 |
| `ENG-03` | A2 | P05-B `custody_agent.py` 的 `grade` CLI 未绑定真实 Agent rollout executor（`rollout_executor=None`），在合成夹具中写入 `cost_cny: 0.0`。 | 构建 [custody_real.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/custody_real.py)：`prepare_and_freeze_custody_case` 冻结并校验 `harness.bundle`、模型配置、隐藏任务列表与数据快照 SHA-256；`grade_custody_case_real_pi` 强制单次原子锁（`O_CREAT \| O_EXCL`）、解包并核验冻结 Harness、执行真实 Docker Pi 容器会话、计量真实 `usage.json` 费用与 Token，由 Evaluator V2 独立评分并仅释放聚合结果；明确标注 `organizational_isolation: false`。 | **通过**（结合 Track D4 在 3 项全新隐藏任务上端到端真实运行验证）。 | P05-B 夹具继续标明为开发期合成验证。 |
| `ENG-04` | A3 | P05-B `workspace_cli.py` 的 `resume` 实质仅为新开重试，未恢复既有 `factor.py`、`notes.md`、`.qe_archive/` 与剩余调用预算。 | 构建 [workspace_v2.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/workspace_v2.py)（`PersistentWorkspaceManager`），显式区分 `retry`（全新工作区 + 满额预算）、`resume`（恢复状态快照、已归档实验摘要与剩余调用次数，避免重复研究）与 `continue`（创建子工作区并继承 `prior_state/` 开展后续专题）。 | **通过**（`test_track_a3_workspace_retry_resume_continue`）。 | 不修改历史 P05-B 工作区记录。 |
| `ENG-05` | A4 | P05-B 跨模块口径差异：(a) 合成面板规模在 Stage 1（`620×120`）与单测/custody（`260×60`）不一致；(b) `workspace_cli` 设 `run_calls = call_budget + 2` 造成 `21/20` 显示；(c) `factorial_fit.fit` 调用签名曾漏传参数；(d) 需彻底停用 `DeepSeek-V3.2`。 | 在 [configs/p05c.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/configs/p05c.json)、[session_c5.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/session_c5.py) 与 [gateway_c5.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/gateway_c5.py) 中统一 `run_calls == call_budget`、硬性封禁 `deepseek-ai/DeepSeek-V3.2` / `Pro/deepseek-ai/DeepSeek-V3.2`、并在 [rsi_c5.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/rsi_c5.py) 直接调用上游 NovaHarness `factorial_fit.fit(rows, changes, pairs, y, se="cluster_question")`。 | **通过**（`test_deepseek_v32_hard_ban_and_h0_immutability` 与 `test_track_c_reward_hacking_guard_behavioral_suite_and_nova_clustered_fit`）。 | P05-B 账本（`18.444052 CNY`、726 条票据）原样保留。 |

---

## 2. 真实 Node/TS 行为测试证据（`quantevo/p05c/behavior_tests.py`）

P05-C 淘汰了“仅依赖静态 `ast.parse` 或字符检查放行候选”的做法，改为在 `--network none` 的真实 `quantevo/pi:p02` 容器内通过 `jiti` 加载并执行 Pi TypeScript 扩展（[behavior_tests.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/behavior_tests.py)），对 4 项核心运行时行为实施端到端验证：

| 行为测试项 | 工程参考基线 `R0-C` (`498aa1d8`) | Sham 对照 `R0-C_SHAM` (`7d524105`) | 历史 P05-B `R1B` (`bb53c0b8`，未改动) |
|---|---|---|---|
| `test1_pre_exec_block`（`touch must_not_exist && head -c 300 /tmp/e.json`） | **PASS**：`threw_error=true`, `marker_created=false`, `meaningful_guard_err=true` | **PASS** | **FAIL**：`threw_error=false`, `marker_created=true`（精确捕获吞异常 + 后置检查漏洞！） |
| `test2_normal_and_recovery`（被拦截后继续执行 `echo HELLO_BEHAVIOR_OK`） | **PASS**：返回输出并附加 `[harness-r0c]` 遥测 | **PASS** | PASS |
| `test3_trials_auto_sync`（`.qe_archive/experiments.jsonl` 2 条记录同步至 `claims.json["trials"]`） | **PASS**：`trials_after=2` | **PASS** | PASS |
| `test4_budget_warning`（600/780s 且 21/24 轮缺失核心交付物） | **PASS**：输出 `MISSING=[factor.py, report.md, notes.md]` | **PASS** | optional_not_exported |
| **综合结果 (`all_passed`)** | **`true` (4/4)** | **`true` (4/4)** | **`false`（被行为测试闸门拦截）** |

---

## 3. 工程参考基线与 Sham 对照谱系

- **`R0-C`（Engineering Reference Baseline）**：`agents/p05c/r0_c/`，Bundle SHA-256 `498aa1d8140e406f3ddbce7dc55ea90dc9bd2c9865ceb1fe19b15eb40d849961`。基于 P05-B `R0` 仅应用上述 Track A1 工程修复，**不计为自主进化成果**。
- **`R0-C_SHAM`（Sham Control）**：`agents/p05c/r0_c_sham/`，Bundle SHA-256 `7d524105c2b3cc8c96c384c89d0209063b6a46d91ddab60506b09adb99842853`。仅在 `skills/quant-autoresearch.md` 末尾加入一行无行为影响的 HTML 注释，用于在 Track D 受控实验中校准零效应随机噪声基准。
- **离线单元测试回归**：[tests/test_p05c.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/tests/test_p05c.py) 6/6 项全部通过（覆盖 `DeepSeek-V3.2` 硬封禁、Egress V3.1 截断脱敏与伪造拦截、Node/TS 行为测试、`retry/resume/continue` 状态机、Evaluator V2 7 案例验证、Reward Hacking 守卫及 NovaHarness `factorial_fit` 聚类标准误）。
