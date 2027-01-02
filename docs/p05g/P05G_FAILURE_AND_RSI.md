# P05-G 真实失败分析与自主 Harness RSI 实验报告（`P05G_FAILURE_AND_RSI.md`）

> **原则声明**：本阶段 RSI 闭环严格以 P2 真实 `autonomous_cloud_model` 失败轨迹作为输入，绝不将离线脚本故障包装为模型研究失败；候选 `B2` 由独立 Proposer 模型（`deepseek-ai/DeepSeek-V4.1-Flash`）自主生成并保存于独立候选目录，全程未触碰冻结基线 `H0`、`R1_shadow`、`D0` 与锁定 `NovaHarness`（`86983a3b6a4fea2191ffa719022cbeb767397e4f`）。所有云端调用共用同一 `¥10.00` SQLite 共享账本。

---

## 一、P2 六场真实自主研究失败归因

6 场干净试点运行（[`pilot_results.json`](../../experiments/p05g/pilot_results.json)）均未能通过六阶段验收（`valid_complete = 0/6`），暴露出四类高度一致的真实高价值失败模式：

| 失败模式 | 出现场次 | 真实轨迹证据 | 根本原因 |
|---|---|---|---|
| **F1. 末尾轮次/时长耗尽导致交付坍塌** | **6 / 6 场** | 所有 6 场均未写出 `report.md`；Task 1 `B1` 仅差 1 轮（C23 写 `claims.json` 触发 4096 token 截断、C24 修补 JSON 即达 `24/24` 上限） | 前期浪费 3–5 轮探测容器内部文件；写/评分离消耗双倍轮次；`D0` 末期告警启动过晚（Turn 20/24）且仅为软文本 |
| **F2. 最终 `factor.py` 与已签发回执脱节** | **5 / 6 场** | `code_consistency_failed`：`final_factor_py_never_backtested`（2 场）、`final_factor_py_never_evaluated`（1 场）、`missing_final_factor_py`（2 场） | Agent 在最后一次有效评估/回测后继续修改 `factor.py`，或用裸脚本绕开 `/evaluate.py` 未落盘最终代码 |
| **F3. `WorkerExecutionError: exit_code=1` 盲调死循环** | **3 / 6 场** | Task 2 `B1` 4/4 次报错耗尽 24 轮；Task 1 `S` `exp9–13` 5 连报错（含 OOM `exit_code=137`）；Task 2 `B0` 8/9 次报错 | 隔离 Worker 错误尾部截断隐藏了异常类与行号；Agent 提交前未在本地用极小 Dummy DataFrame 做 0.2s 冒烟验证 |
| **F4. 绕开可信 CLI 导致重复计算与前视泄漏** | **3 / 6 场** | `B0` Task 1（12 次裸 `urllib`、6 次重复评估）、`B0` Task 2（15 次）、`S` Task 2（19 次裸调用、未事前登记、4 次真实 `prefix_causality_failed`） | 缺少对裸端口绕行的引导/拦截，导致脱离 `.qe_archive` 与结构化回执投影 |

---

## 二、独立 Proposer 自主生成候选 `B2`（`b2-auto-db3c77f1`）

将上述 6 条真实 `autonomous_cloud_model` 失败记录及脱敏行为特征输入独立 Proposer（[`quantevo/p05g/rsi_g.py`](../../quantevo/p05g/rsi_g.py)），调用成本仅 **`¥0.037308`**（详见 [`rsi_proposal.json`](../../experiments/p05g/rsi_proposal.json)）：

- **候选标识**：`b2-auto-db3c77f1`
- **独立候选目录**：[`experiments/p05g/candidates/b2-auto-db3c77f1/`](../../experiments/p05g/candidates/b2-auto-db3c77f1/)
- **父 Harness 哈希（`D0`）**：`0d5aa44fefe82a0b15767013ce68892e5518cf39ae39811803acb61c012bb99f`
- **候选 Harness 哈希（`B2`）**：`41f701b707ab180f3220729f7ab5d958eea429d95e75faea73818b5ef464f64f`
- **修改文件（严格单文件外科补丁）**：仅修改 `extensions/qe-harness-p05c.ts`（+28 行 TypeScript 代码，未触碰任何评测器/预算/安全边界文件）：
  1. 新增 `currentFactorSha()` 与 `staleEvidenceNotice()`：实时计算 `/workspace/factor.py` 的 SHA-256 并比对 `.qe_archive/experiments.jsonl` 与 `backtests.jsonl`，若当前源码缺少匹配签发回执则输出 `[harness-r0c-STALE_EVIDENCE]` 及明确修复命令；
  2. 在 `buildBudgetWarning()` 的末期窗口（≥65% 墙钟或 `turns >= callBudget - 4`）注入 `FINALIZE ORDER` 5 步交付清单。
- **Proposer 事前自设证伪条件（摘自 `rsi_proposal.json`）**：
  > 若后续真实自主运行中：(1) 在 `STALE_EVIDENCE` 至少触发一次的情况下，仍有运行以 `code_consistency_failed:*` 结束；或 (2) 方法论缺陷未见下降；或 (3) 破坏既有 `head -c` 前置拦截/`trials` 同步，则判定本补丁**被证伪**。

---

## 三、四重独立预检与真实 `B2` 加载验证（Section 7.3 & 7.4）

在进入在线验证前，候选 `b2-auto-db3c77f1` 一次性通过了全部 4 项自动化验证闸门：

| 验证闸门 | 结果 | 关键证据 |
|---|---|---|
| 1. 静态与安全边界检查（`check_candidate_bundle_p05c`） | **PASS** | 仅变更 1 个允许文件，零评测器/预算/密钥引用，零提示词膨胀 |
| 2. 真实容器行为测试套件（`quantevo/pi:p02`） | **PASS** | `head -c` 前置拦截、`trials` 同步、正常命令恢复全部通过 |
| 3. 独立负向挑战测试（注入前置拦截退化） | **PASS** | 成功捕获人为破坏的 `throw new Error` 回归（`caught = True`） |
| 4. 真实 `B2` 独立目录加载验证（Section 7.3） | **PASS** | `prepare_session_g(arm="B2")` 实际加载哈希 `41f701b7... != D0`，且容器内挂载的 `/config/ext.ts` 行为测试全过 |

---

## 四、真实在线验证与证伪结论（`B2` vs `B1`）

利用共享账本剩余预算，我们在与 P2 完全相同的冻结模型（`DeepSeek-V4.1-Flash`、`temperature=0.4`、24 轮 / 1200s / `¥1.50`）、清洗后知识库与 16 年 CSI500 面板下，实际执行了 **2 场 `B2` 在线自主运行**（[`b2_validation_results.json`](../../experiments/p05g/b2_validation_results.json)）：

| 任务 | 组别 | 运行 ID | 实际加载哈希 | 机制触发次数 | `valid_complete` | 评估成功/报错 | 回测 | 方法论缺陷数 | 致命违规 | 费用 (CNY) | 耗时 (s) |
|---|---|---|---|---|---:|---|---:|---:|---|---:|---:|
| Task 1 | `B1` (`D0`) | `p05g-task1_mechanis-B1-498926` | `0d5aa44f...` | N/A | `0` | `4 / 0` | `4` | `3` | `[]` | `¥0.8781` | `897.7` |
| Task 1 | **`B2`** (`auto`) | `p05g-task1_mechanis-B2-29d68c` | **`41f701b7...`** | `STALE=50`, `FINALIZE=26` | **`0`** | **`7 / 0`** | `4` | `2` | `final_factor_py_never_backtested` | `¥0.9089` | `1233.7` |
| Task 2 | `B1` (`D0`) | `p05g-task2_open_dis-B1-cc1649` | `0d5aa44f...` | N/A | `0` | `0 / 4` | `0` | `1` | `final_factor_py_never_evaluated` | `¥0.8313` | `373.2` |
| Task 2 | **`B2`** (`auto`) | `p05g-task2_open_dis-B2-b686e0` | **`41f701b7...`** | `STALE=36`, `FINALIZE=23` | **`0`** | **`5 / 0`** | `1` | **`0`** | `final_factor_py_never_backtested` | `¥0.9426` | `536.6` |

### 诚实裁决：`b2-auto-db3c77f1` 已被自身证伪条件明确证伪并 **REJECT（拒绝晋级）**

1. **机制确实真实触发，研究过程有所改善**：
   - 两个真实运行中 `[harness-r0c-STALE_EVIDENCE]` 分别触发 **50 次**与 **36 次**，`FINALIZE ORDER` 分别触发 **26 次**与 **23 次**，证明 `B2` 并非空壳挂载；
   - Task 1 `B2` 实现了 `7/7` 零报错评估（主动验证了纯交互项 `IC=0.00062` 证伪与动量对低换手残差化 `IC=0.01565, t=2.73`）；Task 2 `B2` 实现了 `5/5` 零报错、**`0` 项方法论缺陷**与完整的负向反证迭代（Value×Quality `IC=0.02178` 但在双周 Top50 回测中 1x 超额为 `-0.67%`，自主转向基本面边际改善因子）。
2. **但依然明确触发证伪条件 #1，且单场成本更高**：
   - 尽管 `STALE_EVIDENCE` 与 `FINALIZE ORDER` 分别触发了数十次，两场 `B2` 运行依然在第 19–24 轮继续运行新实验（`exp9–11` / `exp4–5`），在最后一次评估后**未运行回测也未写出 `claims.json` 与 `report.md`**，均以 `code_consistency_failed:final_factor_py_never_backtested` 失败；
   - 同时由于每轮附加告警文本，单场费用较 `B1` 反而增加了 `+¥0.0308`（Task 1）与 `+¥0.1113`（Task 2）。
3. **本轮 RSI 闭环的核心科学收获（Experience Ledger 沉淀）**：
   - **重要负向发现**：在固定 24 轮上限下，**任何仅向工具输出追加软文本警告的 Harness 补丁都不足以克服大模型在探索末期的“再试一个变体”冲动**；
   - **下一代 RSI 方向**：未来 Proposer 应探索**硬性运行时状态机/预算相变**（例如：在 `turns >= callBudget - 4` 且 `evals >= 2` 后，由 Pi Extension 在工具执行前直接拦截新的 `/evaluate.py` 调用，仅放行 `/tools/backtest.py` 与 `claims.json`/`report.md` 写入），而不是继续堆叠被动提醒文本。
   - **基线保持冻结**：`H0`、`R1_shadow` 与 `D0` 均保持原样，不作任何晋级或覆盖。
