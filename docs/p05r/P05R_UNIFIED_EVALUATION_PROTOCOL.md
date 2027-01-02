# QuantEvo P05-R — 统一评测协议与冻结评测器 `E_R` 规范

- **评测器版本**：`E_R-1.0`（冻结实现见 [`quantevo/p05r/evaluator_r.py`](../../quantevo/p05r/evaluator_r.py) 与 [`quantevo/p05r/strict_types.py`](../../quantevo/p05r/strict_types.py)）
- **核心目标**：消除 P05-Q 在数值零值处理、布尔类型解析、终审证据裁剪、双引擎 Oracle 抽样边界、TS-CSNet V2 时间隔离与反证金融语义上的全部偏差，为 P05-R 及其后所有受控 Harness RSI 对照实验提供不可进化、可复核的唯一裁决基座。
- **适用边界**：本协议属于 **Immutable Surface（不可进化区）**，任何 RSI Proposer 或候选 Harness 均无权修改本文件中的任何阈值、算子、数据切分、Oracle 规则、回测配置或晋级门槛。

---

## 一、核心工程修复与类型安全契约

### 1.1 数值处理与合法零值保护（修复 `value or -1.0` 缺陷）

P05-Q `live_cloud.py` 在候选排序与汇总中曾采用 `x or -1.0` / `x or -9.0` 写法，在 Python 中将合法的 `0.0`（例如 `full_ic = 0.0` 或 `excess_1x = 0.0`）误判为假值并回退为 `-1.0`。

`E_R-1.0` 在 [`quantevo/p05r/strict_types.py`](../../quantevo/p05r/strict_types.py) 中统一实行显式有限数值协议：

| 输入值类型 | `classify_numeric_value(val)` | `safe_finite_float(val, default)` | 语义处理 |
| :--- | :--- | :--- | :--- |
| `0` / `0.0` / `-0.0` | `zero` | `0.0`（**严禁回退**） | 合法零值，保留原值参与排序与门槛判定 |
| 有限非零 `int`/`float` | `finite_nonzero` | `float(val)` | 正常参与计算 |
| `None` | `none` | `default` | 显式缺失，标注缺失原因 |
| `float("nan")` | `nan` | `default` | 数值未定义，不得当作有效指标 |
| `+inf` / `-inf` | `inf` | `default` | 溢出或除零异常，拒绝作为合法成绩 |
| `bool` / `str` / 其他对象 | `invalid_type` | `default` | 拒绝将 `True`/`False` 隐式当作 `1.0`/`0.0` |

探索期、验证期、留出期的候选打分函数 `score_candidate_r(metrics)` 统一采用 `safe_finite_float`，并禁止在任何路径中使用 `or` 运算符处理数值指标。

### 1.2 严格布尔校验（修复 `bool("false") == True` 缺陷）

P05-Q 在解析 LLM 终审器与提案器 JSON 时曾使用 `bool(obj.get("pass_finance"))` / `bool(obj.get("stop"))`，导致模型输出字符串 `"false"` 时被 Python 隐式求值为 `True`。

`E_R-1.0` 对以下控制面字段实行 `type(val) is bool` 强校验（[`parse_strict_bool`](../../quantevo/p05r/strict_types.py)）：

- 独立终审器输出：`pass_finance`、`pass_semantics`（由 `validate_reviewer_payload` 校验；同时要求 `issues` 为字符串列表、`summary` 为非空字符串）。
- 研究提案器输出：`stop`（由 `validate_proposal_payload` 校验；当 `stop=True` 时必须附带不少于 6 字符的 `stop_reason`）。
- **失败语义**：任何字符串 `"false"`/`"true"`、整数 `0`/`1`、`None` 或残缺 JSON 均直接抛出 `TypeError`/`ValueError`，在独立终审中直接判定 `status="schema_error", passed=False`，绝不静默通过。

---

## 二、单一可信证据源（Canonical Evidence Bundle）

为彻底根除 P05-Q `q-lower-shadow_Q` 案例中“程序生成事实表包含全部 15 个签名 `challenge.*` 指标，但压缩传给 Reviewer 的 JSON 仅保留 5 个键，进而误判报告混入伪造指标”的结构性缺陷，`E_R-1.0` 建立 `build_canonical_evidence_bundle()`：

1. **键集合完全一致**：程序化报告事实表与独立 Reviewer 接收完全相同的 `signed_facts` 字典（覆盖全部有限 `main.*`、`challenge.*`、`bt.*` 指标），二者零裁剪差异。
2. **主/反证窗口独立披露**：`formula_meta` 同时显式输出 `lookback_main`、`lookback_challenge` 与 `lookback_joint`（例如主式 20 日、反证 25 日、联合有效样本窗口 25 日），消除窗口口径歧义。
3. **撰稿规则与审查规则对齐**：撰稿人不得在定性 `statement` 中手写小数以防幻觉，所有精确数字以程序签名表为准；独立终审提示词显式声明该规则，仅核验定性方向、显著性、残差衰减、反证语义与成本拖累是否忠实于 `canonical_evidence_bundle`，不再因正文未重复抄写小数而误拒。

---

## 三、双轨独立数值 Oracle 分层与双前缀因果核验

`E_R-1.0` 明确区分探索期诊断抽样与正式全截面全周期复核，禁止把抽样一致性冒充完整一致性：

| 核验层级（`oracle_scope`） | 适用阶段 | 截面与时间覆盖范围 | 前缀因果核验 | 准入效力 |
| :--- | :--- | :--- | :--- | :--- |
| `sampled_exploration` | Exploration（2010–2019）迭代节点 | 尾部 `max(45, lookback+20)` 交易日 × 至多 160 只高活跃股票 | **主因子 + 反证因子均执行** | 仅用于探索期快速排错，**不可作为正式入选验收依据** |
| `full_universe_verified` | **Validation（2020–2022）** 与 **Sealed Holdout（2023–2025）** 全部候选 | **全部活跃成分股（ZERO 列抽样，100% 活跃截面 + 额外非活跃哨兵列）** × **完整评估窗 + 全部预热窗口** | **主因子 + 反证因子均执行**（`na_mismatch == 0` 且 `max_abs_diff <= 1e-12`） | 正式入选候选与留出交付的**强制前置条件** |

核心核验规则：

- **验证集不再跳过 Oracle**：修复 P05-Q 验证阶段 `verify_oracle=False` 的漏洞，`evaluate_on_split("validation")` 默认强制执行 `full_universe_verified`（零列抽样），直接检验 `rank`、`neutral`、`cs_zscore`、动态成分股掩码、历史窗口与共同样本缺失值掩码。
- **反证同步执行前缀因果**：修复 P05-Q 仅对主因子做前缀截断检查而遗漏反证因子的缺陷，`prefix_causality["passed"]` 要求主因子与反证因子双双满足零缺失差异与 `<= 1e-12` 浮点误差。
- **7 态判定严格分离**：沿用并冻结 `VERIFIED | FORMULA_MISMATCH | INVALID_REFERENCE | METHOD_MISMATCH | INSUFFICIENT_SPECIFICATION | INFRASTRUCTURE_ERROR | UNKNOWN`，不将评测器故障归咎于研究员，也不将无法验证的结果放行。

---

## 四、物理截断与 Purge 严格隔离协议

`E_R-1.0` 对宽表面板与 TS-CSNet V2 回测面板实施双重物理截断与边界断言：

| 样本切片 | 物理最大日期（`physical_end_date`） | 评估窗口（`eval_start_date`..`eval_end_date`） | Purge 隔离天数 | V2 回测强制边界断言 |
| :--- | :--- | :--- | :--- | :--- |
| Exploration | `2019-12-31` | `2010-01-04`..`2019-12-17` | 10 交易日 | `v2_max_cal <= 2019-12-31`，`first_sig >= 2010-01-04`，`last_exec <= 2019-12-31` |
| Validation | `2022-12-31` | `2020-01-16`..`2022-12-16` | 10 交易日 | `v2_max_cal <= 2022-12-31`，`first_sig >= 2020-01-16`（修复 P05-Q `2020-01-03` 违规），`last_exec <= 2022-12-31` |
| Sealed Holdout | `2025-12-31` | `2023-01-09`..`2025-12-17` | 10 交易日 | `v2_max_cal <= 2025-12-31`，`first_sig >= 2023-01-09`（修复 P05-Q `2023-01-06` 违规），`last_exec <= 2025-12-31` |

`truncate_v2_panel_for_split()` 额外执行三项硬防线：
1. 物理裁剪 `cal_dates`、`hfq_open`、`hfq_close`、`can_buy_open`、`can_sell_open`、`bench_h00905` 至 `<= physical_end_date`，未来行情矩阵在内存中完全不存在；
2. 将 `last_active_cal_idx` 截断至 `<= max_cal_idx`，消除未来退市日期前视；
3. 仅保留同时满足 `signal_date >= eval_start_date` 且 `exec_date <= physical_end_date` 的双周调仓日，杜绝跨切片持仓与前视标签重叠。

---

## 五、反证实验金融语义恢复

P05-Q 曾用统一的“反证因子显著为正（`challenge.mean_ic > 0` 且 `nw_t10 >= 2.0`）”作为第 7 项筛选门，这会错误惩罚负对照、安慰剂、方向检验或竞争解释反证。

`E_R-1.0` 保留历史第 7 项作为明确标注 `"legacy_only": true` 的只读对照参考，同时引入独立的 `countertest_semantics` 判定（复用 [`quantevo/p05p/reason.py`](../../quantevo/p05p/reason.py) 金融语义规则）：

| 反证类型（`countertest_purpose`） | 允许的预期方向（`countertest_expected`） | 语义判定（`semantic_verdict`） | 对财务支持判定 `verdict` 的影响 |
| :--- | :--- | :--- | :--- |
| `robustness`（稳健性检验） | `positive` / `negative` | `aligned` / `opposed` / `unknown` | 若为 `opposed`，拒绝 `supports` |
| `competition`（竞争解释） | `positive` / `negative` / `null` | `aligned` / `opposed` / `unknown` | 仅在 `alert` 时否决，不强求反证为正 |
| `direction`（方向检验） | `positive` / `negative` | `aligned` / `opposed` / `unknown` | 不强求反证为正 |
| `negative_control`（负对照） | `null` | `aligned` / `alert` / `unknown` | 若负对照出现强显著信号（`alert`），否决 `supports` |
| `placebo`（安慰剂检验） | `null` | `aligned` / `alert` / `unknown` | 若安慰剂异常显著（`alert`），否决 `supports` |
| `incremental`（增量检验） | `positive` / `negative` / `null` | `aligned` / `opposed` / `unknown` | 与主项残差增量联合解释 |

因此，核心金融支持判定 `verdict == "supports"` 取决于：**前 6 项核心金融筛选门全部通过**（`mean_ic >= 0.01`、`nw_t10 >= 2.0`、分期同向为正、部分控制残差显著为正、完整控制残差显著为正、1x 与 2x 费后超额均为正）**且** `countertest_semantics` 不触发 `alert` 且稳健性反证不为 `opposed`。

---

## 六、统一 8 阶段研究验收协议（`compute_acceptance_stages`）

`E_R-1.0` 将工程计算、数值复核、语义合规、报告审查与金融假设是否成立彻底解耦：

| 阶段 | 字段名 | 判定定义 | 缺失历史证据时的标记 |
| :---: | :--- | :--- | :--- |
| 1 | `stage1_compute_succeeded` | 主/反证因子在目标数据切片上完成无异常计算 | `False` |
| 2 | `stage2_formula_verified` | 双轨 Oracle 判为 `VERIFIED`（正式交付须同时满足 `oracle_scope == "full_universe_verified"`） | `False` |
| 3 | `stage3_research_semantics_correct` | 表达式算子、时间端点、单位量纲与研究意图检查通过 | `False` |
| 4 | `stage4_structured_claims_passed` | 结构化论断均绑定合法 `signed_facts` 键，无越界引用与编造 | `UNKNOWN` |
| 5 | `stage5_report_delivered` | 完整研究报告落盘且包含程序化签名表与方法披露 | `False` |
| 6 | `stage6_independent_finance_review_passed` | 独立金融与语义终审器（严格布尔校验）`pass_finance=True` 且 `pass_semantics=True` | `UNKNOWN` |
| 7 | `stage7_full_research_accepted` | 阶段 1–6 **全部为 True**（诚实证伪无效假设同样可以通过完整研究验收！） | `UNKNOWN` |
| 8 | `stage8_financial_hypothesis_supported` | 独立记录金融假设在留出集是否获得实证支持（`verdict == "supports"`），**与阶段 7 解耦** | `UNKNOWN` |

---

## 七、历史协议不可直接纵向比较声明

- **P05-P 完整 Pi 容器协议**（完整多工具容器交互、长文本 9 段报告修订循环、自由 Python 临时 LLM 参考脚本）与 **P05-Q 轻量云端结构化 JSON 协议**（受控表达式图 + 确定性抽样 Oracle + 程序化报告表）**属于不同评测协议，严禁将二者成功率（如 P05-P 的 `0/11` 与 P05-Q 的 `3/4`）直接作纵向能力比较**。
- P05-Q 实验二的 `Q_new (3/4)` vs `P_frozen (0/4)` 仅在 P05-Q 内部同协议受控对比下有效；在按 `E_R-1.0` 严格全截面 Oracle 复核时，由于 P05-Q 历史运行均仅执行了 160 股抽样 Oracle 且跳过验证集 Oracle、存在 V2 Purge 边界越界，所有历史 P05-Q 运行的 `er_strict_full_oracle_accepted` 均如实标为 `False`（或因缺失结构化声明校验标为 `UNKNOWN`），**绝不补造历史证据，也绝不篡改历史原始记录**。
