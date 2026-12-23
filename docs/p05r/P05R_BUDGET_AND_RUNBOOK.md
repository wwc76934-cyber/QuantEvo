# QuantEvo P05-R — 历史账本核对、预算方案与一键运行手册

- **P05-R 当前累计云端支出**：**`¥0.000000`**（0 次付费模型调用；全部审计、修复、真实面板防泄漏证明、全截面 Oracle 复核、开发集 RSI 评选与离线管道冒烟均在零费用条件下完成）
- **P05-Q 余额处理原则**：P05-Q 授权额度剩余 `¥7.369342`，**严禁自动继承**。P05-R 仅在项目负责人针对本阶段下达显式新授权后方可启动实盘云端调用。

---

## 一、历史云端账本逐微元精确对账（只读核查，零修改）

通过只读方式核查 `.lab/p05q/ledger/shared.sqlite3`（82 条 `settled` 票据，断路器 `breaker_tripped = False`，0 次超支），P05-Q 及 K–Q 累计云端支出实现 **1 微元（`0.000001` 元）精度完全闭合**：

| 账目归类 | 票据/运行口径 | 微元（micro-CNY） | 人民币（CNY） | 审计状态 |
| :--- | :--- | :---: | :---: | :--- |
| P05-K 至 P05-P 历史累计 | 已封存前置账本 | `19,093,098` | `¥19.093098` | 冻结只读 |
| P05-Q Exp 2 最终报告运行（8 场） | `live_exp2_p_vs_q.json` | `185,192` | `¥0.185192` | 已对账 |
| P05-Q Exp 3 最终报告臂（6 臂） | `live_exp3_autoresearch.json` | `378,120` | `¥0.378120` | 已对账 |
| P05-Q Thinking 抽测（2 组） | `live_thinking_spot_checks.json` | `28,524` | `¥0.028524` | 已对账 |
| **P05-Q 早期代码故障重启票据（5 笔）** | SQLite Tickets `#4, #5, #6, #7, #48` | **`38,822`** | **`¥0.038822`** | **本次审计披露并闭合** |
| **P05-Q SQLite 账本精确总计** | **82 笔 settled 票据** | **`630,658`** | **`¥0.630658`** | **`sum_matches_ledger_exact = True`** |
| **P05-K 至 P05-Q 累计总计** | `19,093,098 + 630,658` | **`19,723,756`** | **`¥19.723756`** | **作为 P05-R 授权确认基数** |
| P05-Q 未继承剩余额度 | `8,000,000 - 630,658` | `7,369,342` | `¥7.369342` | **作废不继承** |

### 1.1 五笔早期重启票据明细（此前未计入单次 JSON 报告汇总，已在 SQLite 全额结算）

| SQLite RowID | Run ID | Role | Attempt | Prompt Tok | Completion Tok | 实扣（micro-CNY） |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| `#4` | `exp2-q-lower-shadow-Q` | `exp2_q_define` | 1 | 686 | 264 | `3,484` |
| `#5` | `exp2-q-lower-shadow-Q` | `research_claims` | 2 | 1,681 | 1,342 | `14,098` |
| `#6` | `exp2-q-lower-shadow-Q` | `exp2_q_define` | 3 | 686 | 250 | `3,372` |
| `#7` | `exp2-q-lower-shadow-Q` | `research_claims` | 4 | 1,665 | 1,169 | `12,682` |
| `#48` | `live_theme1_lower_shadow_multi_round_autoresearch` | `exp3_multi_round_autoresearch_propose` | 1 | 977 | 404 | `5,186` |
| **小计** | — | — | **5 笔** | **5,695** | **3,429** | **`38,822`（`¥0.038822`）** |

---

## 二、P05-R 非继承强制授权门禁与隔离账本

[`quantevo/p05r/experiment_r.py`](../../quantevo/p05r/experiment_r.py) 中的 `check_p05r_authorization()` 与 [`quantevo/p05r/live_runner_r.py`](../../quantevo/p05r/live_runner_r.py) 中的 `SharedBillingLedgerR` 共同实施四重硬防线：

1. **显式新授权变量**：必须同时设置环境变量 `P05R_AUTHORIZED=<cny>`（严格限制在 `(0, 10.0]` 元）及 `P05R_PRIOR_CONFIRMED=19723756`（显式确认历史 K–Q 累计 `¥19.723756`），缺一即抛出 `PermissionError` 阻断任何网络调用。
2. **禁止写入历史账本**：`SharedBillingLedgerR` 显式拒绝打开任何路径含 `p05p` 或 `p05q` 的 SQLite 文件，仅写入独立隔离账本 `.lab/p05r/ledger/shared.sqlite3`。
3. **原子预占 + 硬顶熔断**：沿用 P05-Q 经 82 笔 0 超支验证的原子 SQLite 票据预占机制，默认单链硬顶 `¥1.60`、全局硬顶不超过授权上限。
4. **严格出站脱敏守卫**：复用 `DeepSeekQClient` 出站拦截器，仅允许脱敏统计摘要、公式表达式与方法描述外发，严禁发送任何原始行情面板、个股明细或账户凭证；默认锁定 `deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking = False`，`temperature = 0.4`，`max_tokens = 4096`）。

---

## 三、P05-R 实盘云端实验预算方案（待负责人二选一授权）

以下测算完全基于 P05-Q 实测 80 笔非思考模式 `DeepSeek-V4.1-Flash` 结算票据（总计 `¥0.606796`，均价 `¥0.007585/次`，单场 4 轮研究含结构化声明与独立终审均值 `¥0.086`）：

### 3.1 方案一：P05-R 核心云端验证方案（预算 `<= ¥5.00`，推荐）

- **实验范围**：6 项全新冻结评测任务 × 4 核心实验臂（`A0` 单轮 / `A1` 同预算独立多起点 / `A2` 冻结 `Q0` / `A3` 影子候选 `R1-cand-A-parsimony-cost`，共享相同初始 `node-01`，全部含 `E_R` 全截面验证与留出 Oracle、Purge-Safe V2 回测、结构化声明与严格独立终审）+ 1 次实盘 LLM 失败归因/提案审计及异常重试缓冲。

| 预算分项 | 预计调用次数 | 预计 Input (kTok) | 预计 Output (kTok) | 预计实耗（CNY） | 分项硬上限（CNY） |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 共享初始节点 `node-01`（6 任务 × ~2 次） | 12 | 18 | 7 | `¥0.09` | `¥0.20` |
| `A0` Single Round（6 任务：声明 + 独立终审） | 18 | 45 | 15 | `¥0.21` | `¥0.40` |
| `A1` Independent Multistart（6 任务 × 3 续轮 + 声明 + 终审） | 60 | 120 | 42 | `¥0.58` | `¥1.00` |
| `A2` Q0 Evidence-Guided（6 任务 × 3 续轮 + 声明 + 终审） | 66 | 165 | 50 | `¥0.73` | `¥1.20` |
| `A3` R1 Shadow Candidate（6 任务 × 3 续轮 + 声明 + 终审） | 66 | 185 | 52 | `¥0.79` | `¥1.30` |
| 1 次实盘 LLM 归因/提案复核 + 重试缓冲 | 20 | 55 | 20 | `¥0.45` | `¥0.70` |
| **核心方案合计** | **242** | **588** | **186** | **`¥2.85`** | **`¥4.80`（`<= ¥5.00`）** |

### 3.2 方案二：P05-R 扩展消融与泛化方案（预算 `<= ¥10.00`）

- **实验范围**：包含核心方案全部内容 + 单机制全消融（在 6 项全新任务上同步运行 `A3-B` `R1-cand-B-structured-recovery` 与 `A3-C` `R1-cand-C-info-gain-anti-anchor`，完成三机制严格同题配对消融）+ 2 项开发集历史主题（案例 A / 案例 B）`Q0` vs `R1` 实盘回归复验。

| 预算分项 | 预计调用次数 | 预计实耗（CNY） | 分项硬上限（CNY） |
| :--- | :---: | :---: | :---: |
| 包含核心方案（6 任务 × A0/A1/A2/A3 + 审计缓冲） | 242 | `¥2.85` | `¥4.80` |
| 消融臂 `A3-B`（`R1-cand-B-structured-recovery` × 6 任务） | 66 | `¥0.80` | `¥1.35` |
| 消融臂 `A3-C`（`R1-cand-C-info-gain-anti-anchor` × 6 任务） | 72 | `¥0.92` | `¥1.55` |
| 开发集 2 主题（案例 A/B）实盘回归复验 + 异常缓冲 | 56 | `¥0.78` | `¥1.80` |
| **扩展方案合计** | **436** | **`¥5.35`** | **`¥9.50`（`<= ¥10.00`）** |

---

## 四、一键运行手册（PowerShell）

### 4.1 零费用完整离线复验与单元测试（`¥0.00`）

```powershell
# 在仓库根目录执行（使用项目虚拟环境）
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"

# 1. 运行全部 P05-R + P05-Q 单元测试（38 项）
python -m pytest -q tests/test_p05r_rsi_and_evaluator.py tests/test_p05q_oracle_and_core.py

# 2. 重新运行 P05-R 零费用审计、真实面板未来扰动证明、全截面 Oracle 复核、RSI 开发评选与离线管道冒烟
python -m quantevo.p05r.experiment_r
```

### 4.2 授权后一键执行实盘云端对照实验（仅在负责人显式授权后运行）

> 前提：确认 API Key 已配置（通过本地安全 `.env` 或环境变量，**严禁将密钥写入仓库或命令行历史**），且已明确选择核心方案（`¥4.80` 上限）或扩展方案（`¥9.50` 上限）。

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:P05R_PRIOR_CONFIRMED = "19723756"

# 选项 A：运行核心方案（<= ¥5.00，硬顶 ¥4.80）
$env:P05R_AUTHORIZED = "4.80"
python -m quantevo.p05r.live_runner_r --plan core

# 选项 B：运行扩展全消融方案（<= ¥10.00，硬顶 ¥9.50）
# $env:P05R_AUTHORIZED = "9.50"
# python -m quantevo.p05r.live_runner_r --plan extended
```

### 4.3 中断恢复与断点续跑说明

- `live_runner_r.py` 按 `task_id` 粒度落盘断点文件 `experiments/p05r/live_cloud/tasks/<task_id>.json` 与独立留出保险箱 `experiments/p05r/live_cloud/holdout_vault/`；单任务完成后如遇网络中断，重复执行同一命令将自动跳过已完成任务并继续剩余任务，绝不重复开启已封存留出集，也不会重置 `.lab/p05r/ledger/shared.sqlite3` 累计额度。
