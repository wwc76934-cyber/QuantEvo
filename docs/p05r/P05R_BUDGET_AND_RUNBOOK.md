# QuantEvo P05-R — 跨阶段账本逐微元精确对账、预算执行审计与运行手册

- **P05-R 授权额度**：项目负责人显式授权 **Extended 扩展全消融方案**（硬上限 **`¥9.50 <= ¥10.00`**，确认历史 K–Q 累计 `19,723,756` micro-CNY；未自动继承 P05-Q 剩余额度 `¥7.369342`）
- **P05-R 实际累计云端支出**：**`¥2.124842`**（`2,124,842` micro-CNY，独立账本 `.lab/p05r/ledger/shared.sqlite3` 共 **216 笔 `settled` 票据**，剩余未消耗额度 **`¥7.375158`**，**0 超支，0 熔断**）
- **P05-K 至 P05-R 全生命周期累计支出**：**`¥21.848598`**（`21,848,598` micro-CNY = `19,723,756 + 2,124,842`）

---

## 一、跨阶段历史与本阶段云端账本逐微元精确对账（1 微元精度闭合）

| 阶段 / 账本来源 | 票据数 | 微元（micro-CNY） | 人民币（CNY） | 断路器状态 | 审计状态 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| P05-K 至 P05-P 历史封存累计 | — | `19,093,098` | `¥19.093098` | 封存只读 | 未修改 |
| P05-Q（`.lab/p05q/ledger/shared.sqlite3`） | `82` | `630,658` | `¥0.630658` | `tripped=False` | 只读闭合（含 5 笔早期重启票据 `38,822` micro-CNY） |
| **P05-K 至 P05-Q 累计基数** | — | **`19,723,756`** | **`¥19.723756`** | — | **P05-R 授权确认基数** |
| P05-R 首次运行接口名异常票据（`rowid 1..24`） | `24` | `148,506` | `¥0.148506` | `tripped=False` | 保留在账本不重置，如实披露 |
| P05-R 正式扩展全消融实盘批次（`rowid 25..216`） | `192` | `1,976,336` | `¥1.976336` | `tripped=False` | 覆盖 6 未见任务 × 6 臂 + 2 开发回归 × 2 臂 |
| **P05-R SQLite 账本精确总计**（`.lab/p05r/ledger/shared.sqlite3`） | **`216`** | **`2,124,842`** | **`¥2.124842`** | **`tripped=False`** | **`match=True`（1 微元精确闭合）** |
| **P05-K 至 P05-R 全生命周期精确总计** | — | **`21,848,598`** | **`¥21.848598`** | — | **完全可复核** |

> **历史账本非干扰证明**：`.lab/p05p/ledger/shared.sqlite3` 与 `.lab/p05q/ledger/shared.sqlite3` 在 P05-R 全程保持完全只读、零写入；P05-Q 剩余 `¥7.369342` 未被继承或触碰。

---

## 二、P05-R 实盘支出按角色与实验臂拆解

### 2.1 按 API 调用角色（`ledger_summary.by_role`，全部非思考模式 `DeepSeek-V4.1-Flash`）

| 角色（`role`） | 票据数 | 实扣（CNY） | 占比 |
| :--- | :---: | :---: | :---: |
| `propose_baseline`（含共享初始节点 + `A1`/`A2` + 首次异常 24 笔） | `79` | `¥0.620264` | `29.2%` |
| `research_claims_r`（34 场结构化论断撰稿与修订） | `39` | `¥0.533582` | `25.1%` |
| `independent_reviewer_r`（34 场统一证据包严格布尔终审） | `34` | `¥0.328668` | `15.5%` |
| `propose_info_gain_anti_anchor`（`A3-C` 含 5 问反思 JSON） | `21` | `¥0.240772` | `11.3%` |
| `propose_parsimony_cost`（`A3` 未见 + 开发回归） | `24` | `¥0.226222` | `10.6%` |
| `propose_structured_recovery`（`A3-B` 消融臂） | `19` | `¥0.175334` | `8.3%` |
| **合计（`overshoots = 0`, `max_completion_tokens = 1,469`）** | **`216`** | **`¥2.124842`** | **`100.0%`** |

### 2.2 预算事前预估 vs 实际支出对照

| 方案维度 | 事前预估 | 硬上限 | 实际支出 | 节余 / 预算执行评价 |
| :--- | :---: | :---: | :---: | :--- |
| 扩展全消融方案（`extended`） | `¥5.35`（约 436 次） | `¥9.50` | **`¥2.124842`**（216 次） | 仅消耗硬上限的 **`22.4%`**，节省 `¥7.375158`，0 次超支与熔断 |

### 2.3 早期代码异常票据透明披露

- **P05-Q 5 笔重启票据**（`#4, #5, #6, #7, #48`，`38,822` micro-CNY = `¥0.038822`）：已在 [P05R_P05Q_INDEPENDENT_AUDIT.md](P05R_P05Q_INDEPENDENT_AUDIT.md) 闭合。
- **P05-R 首次启动 24 笔票据**（`rowid 1..24`，`148,506` micro-CNY = `¥0.148506`）：首次启动因 `check_novelty` 误写作 `check_proposal_novelty` 触发 `AttributeError` 导致 8 项任务各重试 3 次；修复并补齐离线单测后以断点续跑完成正式 192 笔扩展批次（`¥1.976336`）。**严格保留原始 24 笔账单记录于 `.lab/p05r/ledger/shared.sqlite3`，绝不清库隐藏费用。**

---

## 三、可复现一键运行手册（PowerShell）

### 3.1 零费用单元测试与离线隔离/全截面 Oracle 复验（`¥0.00`）

```powershell
$env:OPENBLAS_NUM_THREADS = "1"; $env:OMP_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"

# 1. 运行全部 40 项 P05-R + P05-Q 单元测试（含 IndependentVectorizedOracleR 逐元素精度对齐）
python -m pytest -q tests/test_p05r_rsi_and_evaluator.py tests/test_p05q_oracle_and_core.py

# 2. 重跑零费用 P05-Q 审计、真实面板未来篡改证明、任务重叠审计与 RSI 离线评选
python -m quantevo.p05r.experiment_r
```

### 3.2 授权云端复验与断点续跑命令（需有效 `QUANTEVO_SECRET_ENV` 及显式额度授权）

```powershell
$env:OPENBLAS_NUM_THREADS = "1"; $env:OMP_NUM_THREADS = "1"; $env:MKL_NUM_THREADS = "1"
$env:P05R_PRIOR_CONFIRMED = "19723756"
$env:P05R_AUTHORIZED = "9.50"

# 已完成任务/单臂将自动读取断点文件跳过，绝不重复开启已封存留出集或重置账本
python -m quantevo.p05r.live_runner_r --plan extended
```
