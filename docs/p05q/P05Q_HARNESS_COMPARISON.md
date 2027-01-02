# QuantEvo P05-Q — 冻结 P05-P 基线与 P05-Q 新版 Harness 对比验证报告（实验二）

## 一、实验边界与口径声明

1. **禁止对 P05-P 旧实验重新打分**：P05-P 在 [experiments/p05p/summary.json](../../experiments/p05p/summary.json) 中的 11 场真实研究记录（0/11 完整通过，126 张票据，累计实耗 ¥2.117892，K–P 跨阶段累计 ¥19.093098）保持永久冻结。
2. **严格区分离线回放验证与云端实测状态**：
   - **已完成（¥0.00 LLM 费用）**：全部 P05-P 历史缺陷的确定性算子/时间语义/修稿基准离线回放（原始证据见 [exp2_p05p_replay_and_revision.json](../../experiments/p05q/exp2_p05p_replay_and_revision.json)）以及 P05-P 熔断账本的只读法医审计。
   - **待授权（0 场已跑付费云端）**：本阶段已事前冻结 4 项全新单轮主题的 P vs Q 云端对照设计，但严格遵守 P05-Q 费用纪律（不自动继承 P05-P 授权），在项目负责人明确批准 P05-Q 预算前不发起任何付费云端调用。

---

## 二、P05-P vs P05-Q 核心工程与评测差异对照

| 维度 | 冻结 P05-P 基线 | P05-Q 新版 Harness | 关键代码与验证证据 |
|---|---|---|---|
| **逐元素算子表达力** | `min/max` 仅支持滚动时间窗口，导致 `tail-o/p/b` 三臂 0/3 卡死 | 显式区分四类算子，新增 `emin / emax / where / safe_div / delta / lag / positive / negative / spearman_corr / ts_rank / cs_zscore`，并对 `min(open, close)` 给出精准纠错提示 | [grammar.py](../../quantevo/p05q/grammar.py) |
| **时间与统计口径预检** | 事后总结发现问题，未接入正式预检；出现隔夜同日除、收盘充日内、成交量水平充变化、Pearson 冒充 Spearman | 正式接入 `check_semantics_q()`：强制核验 `open(t)/lag(close,1)`、日内 `close(t)/open(t)`、下影线/上影线、成交量变化 vs 水平、Pearson vs Spearman 一致性 | 离线回放 **9 / 9** 精准匹配 |
| **独立公式复核** | 单次 LLM 生成 `reference.py` 当无条件 Oracle；`overnight-b` 因参考程序双缺陷误判 | 表达式图采用完全独立的纯 NumPy 显式循环双轨 Oracle；自由 Python 强制通过 14 项合成预检（含 15×41×40 扰动）并分离 `INVALID_REFERENCE` 与 `FORMULA_MISMATCH` | [oracle.py](../../quantevo/p05q/oracle.py)（24/24 + 5/5 变异） |
| **报告生成与修稿协议** | 强制 9 段固定字数重写；简单正则误伤条件假设（“若波动主要来自噪声交易”）；无 diff 拦截致 **13/21（61.9%）无效重发** | 程序自动编译事实表与门禁；模型仅提交结构化 `ResearchClaim`（区分条件假设、事实、未知）；`RevisionController` 在送审前执行 diff 拦截与重复错误升级 | [claims.py](../../quantevo/p05q/claims.py)（离线修稿基准 100% / 0% 误伤） |
| **思考模式与计费边界** | Mode B 开启 Thinking 仅预占 8,192 推理 Token；`k-flow-b#1` 实出 **16,515** 推理 Token 触发永久熔断 | 主研究循环默认 `enable_thinking=False`（`max_tokens=4096`，P05-P 110 张非思考票据 **0 次超界**）；若显式开启单点 Thinking 强制采用 32,768 推理预占 | [billing_q.py](../../quantevo/p05q/billing_q.py) |
| **探索防过拟合协议** | 单轮直接评估 2010–2025 全期与 2017–2025 回测 | 物理截断三段隔离：探索 `2010–2019` → 10 日 Purge → 验证 `2020–2022` → 10 日 Purge → 一次性锁仓留出 `2023–2025` | [holdout.py](../../quantevo/p05q/holdout.py) |

---

## 三、历史 P05-P 缺陷离线回放结果（9 / 9 全部命中预期）

针对 P05-P 中真实出现过的 4 类典型算子与时间语义失败，在 [exp2_p05p_replay_and_revision.json](../../experiments/p05q/exp2_p05p_replay_and_revision.json) 中完成了全部 9 组正负回放：

| 回放用例 | 对应 P05-P 历史事件 | 预期结果 | 实际结果 | P05-Q 预检反馈摘要 |
|---|---|---|---|---|
| `p05p_tail_buggy_min` | `tail-o/p/b` 使用 `min(hfq_open, hfq_close)` | 拦截并提示 `emin` | **拦截（命中）** | 指出 `min(x, n)` 为滚动算子，建议改用 `emin(x, y)` |
| `p05p_tail_fixed_emin` | 改用 `emin/emax + safe_div` 下影线 | 通过 | **通过（命中）** | 语法、量纲、时间语义全部通过 |
| `p05p_overnight_p_same_day` | `overnight-p` 误用同日 `open / close - 1` | 拦截 | **拦截（命中）** | 要求 `hfq_open(t)` 对 `lag(hfq_close, 1)` |
| `p05p_overnight_o_diff_ret` | `overnight-o` 误用 `ret(open,1) - ret(close,1)` | 拦截 | **拦截（命中）** | 指出差值收益率不等于隔夜跳空 |
| `p05p_overnight_b_valid` | `overnight-b` 正确 `hfq_open / lag(hfq_close, 1) - 1` | 通过 | **通过（命中）** | 通过时间语义核验 |
| `p05p_dispersion_o_close_ret` | `dispersion-o` 用收盘收益 `ret(close,1)` 充当日内收益 | 拦截 | **拦截（命中）** | 要求日内收益比较同日 `close(t)` 与 `open(t)` |
| `p05p_flow_p_volume_level` | `flow-p` 用原始 `volume` 水平充当成交量变化 | 拦截 | **拦截（命中）** | 要求使用 `delta(volume,1)` / `ret(volume,1)` 等变化量 |
| `p05p_flow_o_pearson_vs_spearman` | `flow-o` 宣称秩相关却用 Pearson `corr()` | 拦截 | **拦截（命中）** | 要求改用 `spearman_corr(x, y, n)` 或如实声明 Pearson |
| `p05p_flow_fixed_spearman` | 改用 `spearman_corr()` 匹配秩相关假设 | 通过 | **通过（命中）** | 通过口径一致性核验 |

---

## 四、独立修稿能力评测（P05-P 历史 vs P05-Q 结构化修稿基准）

在 `benchmark_revision_engine()`（[claims.py](../../quantevo/p05q/claims.py)）上构建了覆盖 P05-P 全部典型争议场景的 6 组正负对照样本：
1. `p05p_dispersion_conditional`（正例）：包含“**若波动主要来自噪声交易……**”的条件假设（`claim_type="conditional_assumption"`），检验不再被归因正则误伤。
2. `p05p_unknown_allowed`（正例）：证据不足时显式标注 `claim_type="unknown"`，检验允许诚实声明未知。
3. `p05p_over_attribution_factual`（负例）：以 `empirical_fact` 断言“残差证明收益主要来自噪声交易”，检验仍能严格拦截越界事实归因。
4. `p05p_overnight_contradiction`（负例）：在 1x/2x 费后超额为负时仍宣称“7 项门槛全部通过”，检验事实矛盾拦截。
5. `p05p_low_turn_sign_flip`（负例）：在 `corr_low_turn60 = +0.58`（低换手方向）时错写为“偏向高换手股票”，检验符号方向核验。
6. `p05p_unbound_decimal`（负例）：断言文本中夹带未绑定的手填小数 `0.0315`，检验数值绑定核验。

### 七项修稿质量指标对比

| 评测指标 | P05-P 普通模式真实历史 | P05-Q 离线修稿基准（6 案） | 说明 |
|---|---:|---:|---|
| 有效初稿通过率 | 0.0%（0/7 计算完成者一次过） | **100.0%（2/2 正例）** | 含“若波动主要来自噪声交易”与 `unknown` 声明 |
| 正确内容误伤率 | 存在（`dispersion-p` 条件假设被误伤） | **0.0%（0/2）** | 彻底修复条件假设误判 |
| 错误定位准确率 | 低（`dispersion-p` 返回空 `locations`） | **100.0%（4/4 负例）** | 精确到单条 `claim_id` 与结构化规则码 |
| 无效重复重发率 | **61.9%（13/21 次无改动）** | **0.0%（0 漏出）** | `RevisionController` 送审前 100% 本地拦截无改动提交 |
| 有效修改率 | 38.1%（8/21） | **100.0%（4/4）** | 每次放行修改仅针对报错 `claim_id`，不重写全文 |
| 纠错成功率 | 0.0%（0/6 进入修稿者最终过审） | **100.0%（4/4）** | 4/4 负例经单条定点修订后一次通过复审 |
| 离线修稿验证费用 | ¥1.19+（含 21 次普通 `interpret`） | **¥0.00** | 确定性结构化规则零模型开销 |

> **诚实边界**：上述 100% 指标属于**离线确定性修稿引擎基准**，用于证明评估器与修稿协议自身的无误伤、精定位与零重复拦截能力；真实大语言模型（DeepSeek V4.1 Flash）在全新主题下的云端初稿通过率与端到端交付率，需待项目负责人批准 P05-Q 预算后通过下节 4 道冻结新题实测验证。

---

## 五、真实云端配对实测结果（方案 B · 冻结 P vs 新版 Q · 4 项全新主题）

在项目负责人明确授权方案 B 后，本阶段使用真实云端模型 **`deepseek-ai/DeepSeek-V4.1-Flash`（`enable_thinking=False`、`temperature=0.4`）**，按严格交错顺序（`P→Q / Q→P / P→Q / Q→P`）在真实 2009–2025 中证 500 面板（探索期 `2010–2019`）上完成了全部 **4 项全新冻结主题 × 2 臂 = 8 场真实研究 + 独立金融与语义终审**（完整证据见 [live_exp2_p_vs_q.json](../../experiments/p05q/live_cloud/live_exp2_p_vs_q.json)）。

### 5.1 总体配对汇总（8 场总实耗仅 ¥0.185192）

| 指标 | 冻结 P05-P 基线（P 臂） | P05-Q 新版（Q 臂） | 变化与结论 |
|---|---:|---:|---|
| 因子与回测计算完成 | 2 / 4（50.0%） | **4 / 4（100.0%）** | 彻底消除缺算子导致的计算失败 |
| 主动时间/统计语义通过 | 1 / 4（25.0%） | **4 / 4（100.0%）** | 彻底阻断隔夜口径误用等语义漂移 |
| 双轨独立 Oracle `VERIFIED` | 1 / 4（25.0%） | **4 / 4（100.0%）** | 100% 通过纯 NumPy 独立双轨复核 |
| 报告提交完成 | 2 / 4（50.0%） | **4 / 4（100.0%）** | Q 臂结构化声明 **4 / 4 一次过审** |
| 无改动修稿重复（No-Op） | 0（2 场未进入修稿） | **0（本地 100% 防护）** | 彻底消除 P05-P 的 61.9% 无效重发 |
| **通过独立金融与语义终审（完整有效交付）** | **0 / 4（0.0%）** | **3 / 4（75.0%）** | **真实大模型完整交付率从 0% 升至 75%** |
| 总模型调用次数 / 总实耗费用 | 15 次 / ¥0.067144 | 16 次 / ¥0.118048 | Q 臂单场平均仅 **¥0.0295**（含独立终审） |

### 5.2 四项全新主题逐题配对明细

| 主题 ID | 顺序 | P 臂实测结果（冻结基线） | Q 臂实测结果（P05-Q 新版） | 关键差异与根因 |
|---|---|---|---|---|
| `q-lower-shadow` | P→Q | **失败**（3 次重复报错 `window/lag must be a positive integer <=252`，缺 `emin`，未计算，¥0.0107） | **计算与一次声明通过，独立金融终审严格拒稿**（`VERIFIED`，探索 IC `-0.00006`、全控 `-0.01208`，¥0.0267） | P 臂重演 `tail` 卡死；Q 臂精准用 `emin/emax/safe_div` 算出并一次过结构化校验，终审精准指出其弱化了 `full_ctrl_t10=-5.67` 的显著负向事实（同时暴露终审器精简回执缺 `challenge.*` 附加字段问题，已在实验三前修复）。 |
| `q-overnight-gap-v2` | Q→P | **失败**（`METHOD_MISMATCH`：再次写出 `ret(hfq_open, 1) - ret(hfq_close, 1)`，¥0.0145） | **完整通过**（`hfq_open / lag(hfq_close, 1) - 1`，`VERIFIED`，1st-pass 声明，独立终审通过，¥0.0314） | 真实复现 P05-P `overnight-o` 的隔夜时间误解；Q 臂主动预检与规范引导确保正确隔夜口径并忠实交付负向回测结论。 |
| `q-vol-asymmetry` | P→Q | **失败**（3 次重复报错，缺 `where` 与 `safe_div`，未计算，¥0.0089） | **完整通过**（`where(hfq_close > lag(hfq_close, 1), delta(volume, 1), 0)` + `safe_div`，`VERIFIED`，独立终审通过，¥0.0244） | P 臂无法表达条件成交量变化；Q 臂 1 次定义通过、1 次提交过审，完整交付高置信负向研究（探索 IC `-0.04773`、1x `-21.10%`）。 |
| `q-range-efficiency` | Q→P | **失败**（缺 `safe_div` 强拼 `max(hfq_high, 5) - min(hfq_low, 5)` 并在反证硬加 `+1e-6`，被独立金融终审否决，¥0.0330） | **完整通过**（`neutral(safe_div(rolling_mean(abs(hfq_close/hfq_open-1),5), rolling_mean(safe_div(hfq_high-hfq_low,hfq_close),5)))`，`VERIFIED`，独立终审通过，¥0.0356） | P 臂在算子不足时构造畸形公式且未披露程序化 `rejects`；Q 臂一次生成规范行业中性区间效率因子并完整通过终审。 |

