# QuantEvo P05-Q — 使用与复现操作指南

## 一、环境与隔离说明

- **分支**：`codex/p05q-bounded-autoresearch`（基于 P05-P 提交 `5961039d55deb117ca45271c6f2e4ed4d84b7274`）
- **Python 虚拟环境**：使用项目本地 `.lab/env/Scripts/python.exe`（Python 3.11.16）
- **费用安全保证**：
  - 所有离线测试与本地真实面板实验均消耗 **¥0.00** 云端模型费用。
  - P05-P 已熔断账本（`.lab/p05p/ledger/shared.sqlite3`）保持只读冻结，绝不删除、重置或继承其授权。
  - P05-Q 绝不启用 `DeepSeek-V3.2` 或 `Qwen2`，绝不开展任何模型权重训练。

---

## 二、快速运行离线与本地真实面板验证（¥0.00）

### 1. 运行全部 30 项核心自动化测试（约 5–15 秒）

覆盖 24 项隐藏独立 Oracle 核验、5+1 项变异注入检测、`overnight-b` 双缺陷复现、14 项参考程序预检与有限自修复、P05-P 算子与时间语义回放、结构化修稿基准、物理留出隔离、Research Tree 防参数穷举守卫及计费防继承检查：

```powershell
# 在 QuantEvo P05-Q 工作区根目录执行（将 $PY 指向项目虚拟环境 python.exe）
$PY = ".lab/env/Scripts/python.exe"
& $PY -m pytest -v tests/test_p05q_oracle_and_core.py
```

### 2. 复现全部 P05-Q 离线及真实面板实验（实验一至四）

```powershell
& $PY -m quantevo.p05q.experiments_q
```

执行完成后将在 `experiments/p05q/` 生成：
- `exp1_oracle_validation.json`：24 项隐藏测试、5 项变异注入与 `overnight-b` 复现记录
- `exp2_p05p_replay_and_revision.json`：9 项语义回放、6 案结构化修稿基准及 4 道冻结待跑云端新题
- `exp3_autoresearch_real_panel.json` 及 `trees/*.{json,md}`：真实 2009–2025 中证 500 面板上 2 主题 × 3 臂研究树与一次性封存留出报告
- `exp4_failure_dataset.json`：结构化失败归因数据集（供后续 Harness RSI 使用）
- `billing_and_budget.json`：P05-P 熔断法医审计、合规恢复协议与 P05-Q 云端预算估算

---

## 三、P05-Q 新增量化算子速查（`quantevo.p05q.grammar`）

| 类别 | 算子签名 | 语义与示例 |
|---|---|---|
| 逐元素比较/极值 | `emin(x, y)` / `emax(x, y)` | 逐元素较小/较大值，如 `safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low)` |
| 逐元素条件/安全除 | `where(cond, x, y)` / `safe_div(x, y)` | 条件筛选（`>, >=, <, <=, ==, !=`）；安全除法分母为 0 输出 `NaN` |
| 逐元素一元 | `abs(x)` `sign(x)` `log(x)` `sqrt(x)` `positive(x)` `negative(x)` | 保持 `float64` 与缺失值传播 |
| 滚动时间序列 | `rolling_mean(x, n)` `rolling_sum(x, n)` `rolling_std(x, n)` `rolling_min(x, n)` `rolling_max(x, n)` | 含端点 `t` 完整窗口，`std` 使用样本标准差 `ddof=1`；顺序累加求和 |
| 滞后与变化 | `lag(x, n)` `delta(x, n)` `ret(x, n)` | 滞后、差分与简单收益率；隔夜跳空必须写成 `hfq_open / lag(hfq_close, 1) - 1` |
| 时序相关与分位 | `corr(x, y, n)` `spearman_corr(x, y, n)` `ts_rank(x, n)` | 严格区分 Pearson 线性相关与 Spearman 秩相关 |
| 最外层截面/分组 | `rank(x)` `neutral(x)` `cs_zscore(x)` | **仅限最外层**，严格在活跃股票池、连续/当前历史与共同有限样本过滤之后执行 |

---

## 四、后续开启云端真实 DeepSeek V4.1 Flash 实验的前置授权步骤

P05-Q **默认禁止**自动继承 P05-P 授权。若项目负责人审批通过 P05-Q 付费预算，需在独立终端显式设置两个环境变量后方可解锁云端执行：

```powershell
# 示例：按方案 B 授权 ¥8.00 后运行真实 DeepSeek-V4.1-Flash 云端对照包（绝不触碰 P05-P 账本）
$env:P05Q_PRIOR_CONFIRMED = "19093098"
$env:P05Q_AUTHORIZED = "8.00"
& $PY -m quantevo.p05q.live_cloud
```

查看当前授权状态与账本审计：

```powershell
& $PY -c "import json; from quantevo.p05q.billing_q import check_p05q_authorization, estimate_p05q_experiment_budgets; print(json.dumps({'auth': check_p05q_authorization(), 'budgets': estimate_p05q_experiment_budgets()}, indent=2, ensure_ascii=False))"
```
