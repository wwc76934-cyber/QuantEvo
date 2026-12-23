# QuantEvo P05-Q — 有限预算自主量化研究闭环与可信评估系统最终报告

> **开发分支**：`codex/p05q-bounded-autoresearch`（基线：`codex/p05p-verified-research-delivery` @ `5961039d55deb117ca45271c6f2e4ed4d84b7274`）
> **核心测试**：`pytest -q tests/test_p05q_oracle_and_core.py` — **29 / 29 PASSED**
> **云端实耗费用**：**¥0.000000**（严格遵守 P05-Q 费用纪律：不自动继承 P05-P 授权，不重置 P05-P 熔断账本；P05-K 至 P05-P 历史累计 ¥19.093098 永久冻结）

---

## 第一页核心问答（直接回答第十五节 10 个核心问题）

1. **独立公式复核现在是否真正可信？**
   - **对受支持的量化表达式图：是，已达到确定性双轨可信标准**。P05-Q 在 [oracle.py](../../quantevo/p05q/oracle.py) 中构建了完全独立于向量化编译引擎的纯 NumPy 显式循环参考引擎（零共享代码生成、零 pandas rolling/rank/groupby 调用、严格掩码后截面运算），实验一通过 **24 / 24 隐藏计算测试**（`na_mismatch=0`，最大浮点误差 `2.08e-13`），**5 / 5 故意变异注入**（滞后错位、符号翻转、掩码前排名、非活跃股泄漏、常量偏移）及额外 `ddof=0` 变异全部精准判为 `FORMULA_MISMATCH`；对自由 Python 参考程序强制执行 **14 项合成预检**与受控修复，并将参考程序缺陷严格分离为 `INVALID_REFERENCE`。需诚实说明：双引擎数值一致（Axis B）仅保证计算正确，研究意图（Axis C）与金融收益（Axis D）仍需语义预检与留出检验分别把关。
2. **P05-P 的 0/11 失败中，有多少由评估器缺陷造成？**
   - **直接受评估器缺陷影响为 2 / 11 场**（`overnight-b` 的 `reference.py` 双缺陷导致错误阻断；`dispersion-p` 的朴素正则误伤“若波动主要来自噪声交易”条件假设且定位为空诱发 4 次无改动重发）。对其余 9 场及 `overnight-b` 次生正文问题，根源在于算子缺失（3 场 `tail-*`）、时间与统计口径错误（4 场）、修稿重复循环与 Thinking 推理超界熔断（1 场 `flow-b`）。本阶段已对 `overnight-b` 两个独立缺陷完成 100% 程序复现（`40/40` 活跃股排名漂移 vs Oracle `0/40`）。
3. **算子扩展和时间语义预检是否真正解决了下影线、隔夜跳空、成交量变化问题？**
   - **离线回放与真实面板计算层面已彻底解决**。P05-Q 明确区分逐元素、滚动时序、横截面与分组四类算子，新增 `emin/emax/where/safe_div/lag/delta/positive/negative/spearman_corr/ts_rank/cs_zscore`，并将主动时间/口径预检（隔夜 `open(t)/lag(close,1)`、日内 `close(t)/open(t)`、下影线/上影线、成交量变化 vs 水平、Pearson vs Spearman）正式接入执行前预检。历史 P05-P 9 项正负回放 **9 / 9 精准命中**，且下影线主题已在真实 2009–2025 中证 500 面板上跑通 4 轮完整因子计算、双轨 Oracle 核验与双周 Top-50 回测。
4. **报告无效修订循环是否消除？**
   - **机制与离线基准层面已彻底消除**。P05-Q 取消 9 段固定字数重写：程序自动编译签名指标与门禁表，模型仅提交结构化 `ResearchClaim`（显式区分 `conditional_assumption / empirical_fact / unknown / limitation` 等），`RevisionController` 在送审前执行 diff 拦截并按单条 `claim_id` 局部修订。6 案离线修稿基准结果：**有效初稿通过率 100%、误伤率 0%、错误定位准确率 100%、有效修改率 100%、纠错成功率 100%、无改动重发漏出率 0%**（对比 P05-P 普通模式 13/21 = 61.9% 无效重发、0% 修稿通过）。真实云端模型初稿通过率待付费授权后实测确认。
5. **Agent 现在是否具备多轮自主研究能力？**
   - **有限预算多轮研究闭环已在真实 2009–2025 面板端到端跑通**（[autoresearch.py](../../quantevo/p05q/autoresearch.py) + [research_tree.py](../../quantevo/p05q/research_tree.py)），具备“探索 → 客观诊断 → 证据驱动分支 → AST 防参数穷举守卫 → 断点续跑 → 验证排序 → 一次性留出锁仓”完整能力。本阶段已完成零云端费用的确定性诊断策略真实面板验证；由真实大模型 `DeepSeek-V4.1-Flash` 自主提案的云端多轮探索处于就绪待授权状态（0 场已跑付费云端，绝不伪造云端结果）。
6. **多轮自主研究是否比单轮研究或同预算独立抽样更有价值？**
   - **在真实 2009–2025 面板两项独立主题的一次性 2023–2025 留出对照中均给出清晰正向实证**：
     - **主题一（下影线承接）**：多轮研究留出主 IC `+0.01794 (t=3.05)`、全控 IC `+0.00173`、1x 费后 `-1.19%`、换手 `13.58x`（5/7 门禁），全面优于单轮（1x `-3.65%`、换手 `22.08x`、2/7）和同预算盲抽（1x `-6.22%`、换手 `16.01x`、1/7），同时诚实拒绝了未能过 1x 成本线的下影线主题；
     - **主题二（日内离散与常态偏离）**：多轮研究将双周换手压降 **43.9%**（`19.63x → 11.02x`），全控残差 IC **翻倍**（`0.01225 → 0.02443, t=5.23`），并将 1x 费后超额从单轮的 **`-3.15%`** 和盲抽的 **`-3.82%`** 翻转为 **`+1.98%`**（2x 压力成本下为 `-0.89%`，严格按 7 门禁仍诚实判 `rejects`）。
7. **是否有效避免样本内过拟合与留出泄漏？**
   - **在单轮与多轮运行内部已实现物理级隔离**。探索切片（`2010–2019`）在计算源头物理截断至 `2019-12-31`（2020–2025 行不存在于内存中），与验证集（`2020–2022`）及留出集（`2023–2025`）之间均设置 **10 交易日 Purge 间隔**（> 6 日前瞻标签跨度）；留出期由 `CandidateLock` + 一次开启保险箱守护，二次查询直接抛出 `PermissionError`。同时必须诚实披露：因 P04d–P05p 历史阶段曾在 2023–2025 面板评估过其他主题，`2023–2025` 属于**本轮运行隔离时间留出**，并非零项目暴露盲测数据集。
8. **思考模式计费问题是否彻底解决？**
   - **已通过“查清根因 + 默认关闭 + 升级预占 + 绝不重置历史熔断”彻底收口**。只读审计 P05-P SQLite 账本确认：126 张票据中 110 张非思考票据 **0 次超界**（最大输出 1,892 Token），唯一超界为 Thinking 票据 `#126 (k-flow-b#1)` 输出 **16,515** 推理 Token（超 8,192 预占，实耗 139,458 > 预占 124,248 micro-CNY）。P05-Q 主研究循环强制默认 `enable_thinking=False`（`max_tokens=4096`），若未来显式启用单点诊断 Thinking 则强制采用 `32,768` 推理 Token 预占；P05-P 熔断账本永久原封保留。
9. **本次实际花了多少钱？后续还需多少预算？**
   - **本阶段实际花费 ¥0.00**（P05-K–P 历史累计冻结为 ¥19.093098）。后续若项目负责人批准开启真实 `DeepSeek-V4.1-Flash`（非思考模式）云端实验：
     - **最小云端验证包**：预计实耗 **¥2.00**（建议硬上限 **¥3.50**），覆盖 4 题全新单轮（Q 版非思考 + 终审）+ 1 主题多轮 vs 单轮真实云端对照 + 缓冲；
     - **完整云端对照包**：预计实耗 **¥4.95**（建议硬上限 **¥8.00**），覆盖 4 题 P vs Q 配对单轮（8 场）+ 2 主题完整三臂云端对照（6 场）+ 2 次受控 32k 预占 Thinking 单点对比。
10. **下一阶段是否已具备重启 Harness RSI 的条件？**
    - **基础设施与评估可信度已具备条件，但应先完成一轮低成本真实云端探索（¥2.00–¥4.95）再重启 Outer Loop RSI**。本阶段已备齐可信双轨 Oracle、无误伤结构化修稿器、物理隔离留出管道、五维独立评测矩阵及 P05-P 11 案结构化失败数据集，且严格未在 P05-Q 中生成新 RSI 候选或修改冻结基线 `H0`。下一步只需在云端实测获得真实大模型的探索与修稿基线后，即可进入安全、可验证的新一代 Harness 进化阶段。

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
- [quantevo/p05q/billing_q.py](../../quantevo/p05q/billing_q.py)：P05-P 熔断账本只读审计、合规恢复协议、防继承 P05-Q 授权守卫与分项云端预算模型。
- [quantevo/p05q/metrics_q.py](../../quantevo/p05q/metrics_q.py)：五维非合成能力评估矩阵。
- [quantevo/p05q/experiments_q.py](../../quantevo/p05q/experiments_q.py) & [tests/test_p05q_oracle_and_core.py](../../tests/test_p05q_oracle_and_core.py)：全套实验一至四一键复现入口与 29 项核心自动化回归测试。

### 1.3 持久化实验证据（`experiments/p05q/`）

- [exp1_oracle_validation.json](../../experiments/p05q/exp1_oracle_validation.json)
- [exp2_p05p_replay_and_revision.json](../../experiments/p05q/exp2_p05p_replay_and_revision.json)
- [exp3_autoresearch_real_panel.json](../../experiments/p05q/exp3_autoresearch_real_panel.json)
- [exp4_failure_dataset.json](../../experiments/p05q/exp4_failure_dataset.json)
- [billing_and_budget.json](../../experiments/p05q/billing_and_budget.json)
- `experiments/p05q/trees/*.{json,md}`（6 份完整研究树、树形图与结构化留出报告）
- `experiments/p05q/holdout_vault/*_sealed.json`（6 份一次开启留出锁仓记录）

---

## 二、P05-P 熔断法医审计与 P05-Q 云端付费实验授权方案

### 2.1 P05-P 熔断只读审计摘要（详见 [billing_and_budget.json](../../experiments/p05q/billing_and_budget.json)）

- **熔断时间**：`2026-12-23T07:40:35Z`，触发原因：`Cost overshoot on k-flow-b#1: actual=139458 > reserved=124248`。
- **票据结构**：总计 126 张票据（实耗 `¥2.117892`），其中 **110 张非思考票据最大输出仅 1,892 Token、0 次超界**；16 张思考票据中 `#126` 突发输出 `16,515` 推理 Token（总补全 `16,877` > `max_tokens=4096`），击穿了 P05-G/P05-P 8,192 推理 Token 客户端预占。
- **合规恢复状态**：P05-P 账本保持只读冻结不触碰；P05-Q 使用独立目录 `.lab/p05q/ledger/shared.sqlite3`，且 `check_p05q_authorization()` 强制要求全新设置 `P05Q_AUTHORIZED` 与 `P05Q_PRIOR_CONFIRMED=19093098`，拒绝继承任何历史授权。

### 2.2 可选云端真实 `DeepSeek-V4.1-Flash`（非思考）预算清单

| 方案 | 覆盖实验范围 | 场次 | 预计实耗 | 建议硬上限 |
|---|---|---:|---:|---:|
| **方案 A（最小云端验证包）** | 4 项全新冻结单轮（Q 版非思考 + 终审）+ 1 主题多轮 vs 单轮真实云端对照 + 重试缓冲 | 6 场 | **¥2.00** | **¥3.50** |
| **方案 B（完整云端对照包）** | 4 项新题 × (冻结 P + 新版 Q) 配对单轮 + 2 主题三臂完整云端对照 + 2 次 32k 预占 Thinking 单点对照 | 16 场 | **¥4.95** | **¥8.00** |

> 如负责人希望推进云端真实大模型验证，仅需批准 **方案 A（上限 ¥3.50）** 或 **方案 B（上限 ¥8.00）**；在此之前本分支已完成全部零费用工程重构、确定性 Oracle 建设、真实中证 500 面板多轮对照及全套文档交付，且历史基线、账本与 UI 客户端保持零干扰。
