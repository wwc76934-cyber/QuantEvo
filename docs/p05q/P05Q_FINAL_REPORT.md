# QuantEvo P05-Q — 有限预算自主量化研究闭环与可信评估系统最终报告

> **开发分支**：`codex/p05q-bounded-autoresearch`（基线：`codex/p05p-verified-research-delivery` @ `5961039d55deb117ca45271c6f2e4ed4d84b7274`）
> **核心测试**：`pytest -q tests/test_p05q_oracle_and_core.py` — **30 / 30 PASSED**
> **方案 B 真实云端实耗费用**：**¥0.630658**（授权硬上限 ¥8.00，余额 ¥7.369342；独立账本 `.lab/p05q/ledger/shared.sqlite3` 共 **82 / 82 张票据结算、0 次超界、0 次熔断**；P05-P 历史账本原封保留；K–Q 累计实耗 **¥19.723756**）

---

## 第一页核心问答（直接回答第十五节 10 个核心问题）

1. **独立公式复核现在是否真正可信？**
   - **对受支持的量化表达式图：是，已达到确定性双轨可信标准**。P05-Q 在 [oracle.py](../../quantevo/p05q/oracle.py) 中构建了完全独立于向量化编译引擎的纯 NumPy 显式循环参考引擎（零共享代码生成、零 pandas rolling/rank/groupby 调用、严格掩码后截面运算），实验一通过 **24 / 24 隐藏计算测试**（`na_mismatch=0`，最大浮点误差 `2.08e-13`），**5 / 5 故意变异注入**（滞后错位、符号翻转、掩码前排名、非活跃股泄漏、常量偏移）及额外 `ddof=0` 变异全部精准判为 `FORMULA_MISMATCH`；对自由 Python 参考程序强制执行 **14 项合成预检**与受控修复，并将参考程序缺陷严格分离为 `INVALID_REFERENCE`。需诚实说明：双引擎数值一致（Axis B）仅保证计算正确，研究意图（Axis C）与金融收益（Axis D）仍需语义预检与留出检验分别把关。
2. **P05-P 的 0/11 失败中，有多少由评估器缺陷造成？**
   - **直接受评估器缺陷影响为 2 / 11 场**（`overnight-b` 的 `reference.py` 双缺陷导致错误阻断；`dispersion-p` 的朴素正则误伤“若波动主要来自噪声交易”条件假设且定位为空诱发 4 次无改动重发）。对其余 9 场及 `overnight-b` 次生正文问题，根源在于算子缺失（3 场 `tail-*`）、时间与统计口径错误（4 场）、修稿重复循环与 Thinking 推理超界熔断（1 场 `flow-b`）。本阶段已对 `overnight-b` 两个独立缺陷完成 100% 程序复现（`40/40` 活跃股排名漂移 vs Oracle `0/40`）。
3. **算子扩展和时间语义预检是否真正解决了下影线、隔夜跳空、成交量变化问题？**
   - **已在离线回放与真实云端 `DeepSeek-V4.1-Flash` 配对实验中双重证实解决**。P05-Q 明确区分四类算子，新增 `emin/emax/where/safe_div/lag/delta/positive/negative/spearman_corr/ts_rank/cs_zscore`，并将主动时间/口径预检正式接入执行前门禁。历史 9 项回放 **9 / 9 命中**；真实云端实验二（4 项全新冻结主题交错配对，仅耗 ¥0.1852）中，冻结 P05-P 再次因缺算子/隔夜口径错误仅完成 **2/4 计算、1/4 语义通过、0/4 完整通过**，而 P05-Q 实现 **4/4（100%）计算完成、4/4（100%）语义与双轨 Oracle `VERIFIED`、3/4（75%）通过独立金融与语义终审**。
4. **报告无效修订循环是否消除？**
   - **已在离线基准与真实云端 10 场 Q 版运行中双重证实消除**。取消 9 段固定字数重写，改为程序自动编译事实表与门禁 + 模型提交结构化 `ResearchClaim`（豁免“若波动主要来自噪声交易”类 `conditional_assumption`，允许 `unknown`）+ `RevisionController` 本地 diff 拦截。6 案离线基准 100% / 0% 误伤；在方案 B 全部 **10 场真实云端 Q 版研究**（实验二 4 场 + 实验三 6 场）中，结构化声明 **10 / 10 最终通过（其中 8 / 10 一次过审）、0 次无改动重发**，对比 P05-P 普通模式 13/21 = 61.9% 无效重发实现彻底根治。
5. **Agent 现在是否具备多轮自主研究能力？**
   - **是，已在真实 2009–2025 面板上由真实云端 `DeepSeek-V4.1-Flash` 端到端跑通**（[live_exp3_autoresearch.json](../../experiments/p05q/live_cloud/live_exp3_autoresearch.json)），具备“探索 → 客观诊断 → 证据驱动分支 → AST 防参数穷举守卫 → 断点续跑 → 验证排序 → 一次性留出锁仓 → 结构化交付 + 独立终审”完整闭环。6 场云端自主研究全部 15 个节点 100% Oracle `VERIFIED`，6/6 通过独立终审，且在主题二完整跑出 4 轮连贯的证据驱动演化树（探索全控残差从 `-0.01138` 翻正至 `+0.00468, t=2.20`）。
6. **多轮自主研究是否比单轮研究或同预算独立抽样更有价值？**
   - **给出严谨而分层的实证结论（不粉饰负向结果）**：
     - **架构上限验证（本地确定性诊断策略，零 LLM 费用）**：在两项主题的一次性 `2023–2025` 留出期均一致击败单轮与同预算盲抽——主题一换手降 38.5%、1x 从 `-3.65%/-6.22%` 改善至 `-1.19%`（仍诚实拒绝）；主题二换手降 43.9%（`11.02x`）、全控残差 IC 翻倍（`+0.02443, t=5.23`）、1x 费后从 `-3.15%/-3.82%` 翻转为 **`+1.98%`**（2x `-0.89%` 仍严格判 `rejects`）。
     - **真实云端大模型实测（`DeepSeek-V4.1-Flash` 非思考，6 场共 ¥0.3781）**：在主题二探索集（`2010–2019`）与验证集（`2020–2022`）上，真实模型多轮探索明显优于初始轮（探索 IC `0.00687 → 0.01553`, 全控 `-0.01138 → +0.00468`, 毛超额 `-1.43% → +4.34%`）；但进入 `2023–2025` 留出期后，由于真实模型偏爱多层嵌套 `where + ts_rank` 复杂表达式（换手 `21.74x`），其留出 1x（`-3.41%`）未优于简约策略、单轮（`-0.53%`）或盲抽（`+2.94%`，但盲抽留出 IC `t=0.98` 亦不显著），且主题一第 2 轮因复杂嵌套预检 3 次重试耗尽提前停止。这揭示了下一阶段最关键的改进方向：**多轮搜索架构本身有效，但大模型需要简约性与低换手先验约束以将样本内进步稳定转化为样本外收益**。
7. **是否有效避免样本内过拟合与留出泄漏？**
   - **在单轮与多轮运行内部已实现物理级隔离**。探索切片（`2010–2019`）在计算源头物理截断至 `2019-12-31`（2020–2025 行不存在于内存中），与验证集（`2020–2022`）及留出集（`2023–2025`）之间均设置 **10 交易日 Purge 间隔**（> 6 日前瞻标签跨度）；留出期由 `CandidateLock` + 一次开启保险箱守护，二次查询直接抛出 `PermissionError`。同时必须诚实披露：因 P04d–P05p 历史阶段曾在 2023–2025 面板评估过其他主题，`2023–2025` 属于**本轮运行隔离时间留出**，并非零项目暴露盲测数据集。
8. **思考模式计费问题是否彻底解决？**
   - **已通过“根因审计 + 默认关闭 + 32k 预占实测验证”彻底解决**。只读审计 P05-P 账本确认唯一超界为 Thinking 票据 `#126` 突发输出 `16,515` 推理 Token（超 8,192 预占）。本次方案 B 在独立 P05-Q 账本上实测：**80 张非思考票据最大输出仅 1,379 Token、0 次超界**；**2 次受控 Thinking 32,768 Token 预占对照实测输出 1,081 与 1,361 推理 Token、0 次超界、`breaker_tripped=False`**，且证实 Thinking 费用约为非思考的 **5.1 倍** 而诊断结论一致，充分验证了主循环默认关闭 Thinking 的经济与安全合理性。
9. **本次实际花了多少钱？后续还需多少预算？**
   - **P05-Q 本阶段方案 B 真实云端总实耗仅 ¥0.630658**（`630,658` micro-CNY，覆盖全部 82 张已结算票据：实验二 8 场配对 ¥0.1852 + 实验三 6 场真实大模型多轮研究 ¥0.3781 + 2 组 Thinking 对照 ¥0.0285 + 独立终审与断点首试 ¥0.0389），远低于 ¥8.00 授权硬上限（剩余 **¥7.369342**），K–Q 历史跨阶段累计实耗 **¥19.723756**。在当前结构化非思考协议下，下一阶段重启受控 Harness RSI 仅需约 **¥3–5 元** 的极小预算即可覆盖完整候选验证。
10. **下一阶段是否已具备重启 Harness RSI 的条件？**
    - **完全具备条件**。本阶段已备齐确定性双轨 Oracle、100% 过审的无循环结构化修稿器、物理隔离留出管道、五维独立评测矩阵、零超界原子计费账本，以及由真实云端大模型实验精准锁定的两条高价值 RSI 靶点（**简约性/低换手多轮探索约束**与**复杂算子预检失败后的模板化修复**），且严格未在 P05-Q 中生成新 RSI 候选或修改冻结基线 `H0`。下一阶段可直接进入基于真实研究树与留出任务的受控 Outer Loop Harness 进化。

---

## 一、交付物清单与导航（9 份正式报告 + 核心模块 + 实验证据）

### 1.1 九份正式报告（`docs/p05q/`）

| # | 文档 | 核心内容 |
|---|---|---|
| 1 | [P05Q_FINAL_REPORT.md](P05Q_FINAL_REPORT.md) | 本报告：十问首页直答、全阶段总览、计费与预算方案、下一步建议 |
| 2 | [P05Q_ARCHITECTURE_REVIEW.md](P05Q_ARCHITECTURE_REVIEW.md) | P01–P05-P 演进复盘、外部自主科研系统调研（回答第三节 8 问）与 P05-Q 架构 |
| 3 | [P05Q_ORACLE_VALIDATION.md](P05Q_ORACLE_VALIDATION.md) | 实验一：`overnight-b` 双缺陷复现、双轨确定性 Oracle 24/24 隐藏测试与 5/5 变异检测 |
| 4 | [P05Q_HARNESS_COMPARISON.md](P05Q_HARNESS_COMPARISON.md) | 实验二：冻结 P vs Q 对照、9/9 语义回放、7 项离线修稿基准与 4 道冻结待跑云端新题 |
| 5 | [P05Q_AUTORESEARCH.md](P05Q_AUTORESEARCH.md) | 实验三：有限预算多轮闭环、防参数穷举守卫、真实中证 500 三臂留出对比与五维评测矩阵 |
| 6 | [P05Q_RESEARCH_TREE.md](P05Q_RESEARCH_TREE.md) | 主题一与主题二完整多轮研究树逐节点档案、验证排序、留出确认与 `ResearchMemory` |
| 7 | [P05Q_HOLDOUT_PROTOCOL.md](P05Q_HOLDOUT_PROTOCOL.md) | 历史暴露诚实审计、三段物理截断切片、10 日 Purge 间隔与 `CandidateLock` 一次锁保险箱 |
| 8 | [P05Q_FAILURE_ANALYSIS.md](P05Q_FAILURE_ANALYSIS.md) | 实验四：P05-P 11 场真实失败精确对账、探索动作有效性分析与未来 RSI 证据库 |
| 9 | [P05Q_USER_GUIDE.md](P05Q_USER_GUIDE.md) | 本地零费用复现命令、新增量化算子速查与后续云端授权操作步骤 |

### 1.2 核心代码模块与自动化测试

- [quantevo/p05q/grammar.py](../../quantevo/p05q/grammar.py)：四类算子扩展、可操作错误提示、量纲扩展、主动时间与统计口径预检。
- [quantevo/p05q/oracle.py](../../quantevo/p05q/oracle.py)：纯 NumPy 显式循环独立 Oracle、四轴七态分类、14 项自由 Python 参考预检与受控修复、`overnight-b` 双缺陷复现器。
- [quantevo/p05q/claims.py](../../quantevo/p05q/claims.py)：结构化 `ResearchClaim`、程序化报告编译器、条件假设语义豁免校验器、diff 守卫 `RevisionController` 与离线 7 指标修稿基准。
- [quantevo/p05q/holdout.py](../../quantevo/p05q/holdout.py)：物理截断三段隔离切片、10 日 Purge、向量化精确等价 OLS 残差、`CandidateLock` 与一次开启留出保险箱。
- [quantevo/p05q/research_tree.py](../../quantevo/p05q/research_tree.py)：节点化 `ResearchTree`、AST 结构骨架防参数穷举守卫、三态分离 `ResearchMemory` 与 JSON 断点续跑。
- [quantevo/p05q/autoresearch.py](../../quantevo/p05q/autoresearch.py)：`BoundedAutoResearcher`、客观探索诊断器、零费用证据驱动策略与独立多抽样基线。
- [quantevo/p05q/billing_q.py](../../quantevo/p05q/billing_q.py) & [quantevo/p05q/llm_client.py](../../quantevo/p05q/llm_client.py)：P05-P 熔断账本只读审计、P05-Q 独立原子账本 `SharedBillingLedgerQ`、外发安全扫描器与 `DeepSeekQClient`。
- [quantevo/p05q/live_cloud.py](../../quantevo/p05q/live_cloud.py)：方案 B 完整真实云端配对、真实大模型多轮研究与 Thinking 32k 预占对照执行器。
- [quantevo/p05q/metrics_q.py](../../quantevo/p05q/metrics_q.py)：五维非合成能力评估矩阵。
- [quantevo/p05q/experiments_q.py](../../quantevo/p05q/experiments_q.py) & [tests/test_p05q_oracle_and_core.py](../../tests/test_p05q_oracle_and_core.py)：离线/本地全套实验复现入口与 30 项核心自动化回归测试。

### 1.3 持久化实验证据（`experiments/p05q/`）

- 离线与本地零费用实测：[exp1_oracle_validation.json](../../experiments/p05q/exp1_oracle_validation.json) · [exp2_p05p_replay_and_revision.json](../../experiments/p05q/exp2_p05p_replay_and_revision.json) · [exp3_autoresearch_real_panel.json](../../experiments/p05q/exp3_autoresearch_real_panel.json) · [exp4_failure_dataset.json](../../experiments/p05q/exp4_failure_dataset.json) · [billing_and_budget.json](../../experiments/p05q/billing_and_budget.json)
- 方案 B 真实云端实测：[live_plan_b_summary.json](../../experiments/p05q/live_cloud/live_plan_b_summary.json) · [live_exp2_p_vs_q.json](../../experiments/p05q/live_cloud/live_exp2_p_vs_q.json) · [live_exp3_autoresearch.json](../../experiments/p05q/live_cloud/live_exp3_autoresearch.json) · [live_thinking_spot_checks.json](../../experiments/p05q/live_cloud/live_thinking_spot_checks.json)
- `experiments/p05q/trees/` 与 `experiments/p05q/live_cloud/trees/`（共 12 份完整研究树、树形图与结构化留出报告）
- `experiments/p05q/holdout_vault/` 与 `experiments/p05q/live_cloud/holdout_vault/`（共 12 份一次开启留出锁仓记录）

---

## 二、P05-P 熔断审计与方案 B 独立账本最终对账

### 2.1 P05-P 熔断只读审计摘要（详见 [billing_and_budget.json](../../experiments/p05q/billing_and_budget.json)）

- **熔断时间**：`2026-12-23T07:40:35Z`，触发原因：`Cost overshoot on k-flow-b#1: actual=139458 > reserved=124248`。
- **票据结构**：总计 126 张票据（实耗 `¥2.117892`），110 张非思考票据最大输出 1,892 Token、0 次超界；16 张思考票据中 `#126` 突发输出 `16,515` 推理 Token 击穿 8,192 预占。P05-P 账本永久保持只读原封不动。

### 2.2 方案 B 独立账本 `.lab/p05q/ledger/shared.sqlite3` 最终对账（详见 [live_plan_b_summary.json](../../experiments/p05q/live_cloud/live_plan_b_summary.json)）

| 费用分项 | 票据数 | 实耗费用 (CNY) | 最大输出 / 推理 Token | 超界次数 |
|---|---:|---:|---:|---:|
| 非思考模式（Exp 2 + Exp 3 + 终审 + 非思考对照） | 80 | **¥0.606796** | `1,379` / `0` | **0** |
| Thinking 模式（2 次受控单点诊断 @ 32,768 预占） | 2 | **¥0.023862** | `1,600` / `1,361` | **0** |
| **P05-Q 方案 B 合计** | **82（全部 `settled`）** | **¥0.630658** | — | **0（`breaker=False`）** |
| **授权上限 / 剩余额度** | — | **¥8.000000 / 剩 ¥7.369342** | — | 仅消耗授权上限的 7.9% |
| **项目历史跨阶段累计（K–P 冻结 + P05-Q 实耗）** | — | **¥19.723756** | — | `19.093098 + 0.630658` |
