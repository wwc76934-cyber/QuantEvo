# QuantEvo P05-R — P05-Q 独立验收、取证审计与评测缺陷修复报告

- **审计对象**：P05-Q 基线提交 `d19bff8452810d9a3d1a11e1851209ea295e5bb7`（分支 `codex/p05q-bounded-autoresearch`）
- **审计模式**：严格只读、零云端付费（`¥0.00`）、不修改任何 P05-P 或 P05-Q 历史结果、不补造历史缺失字段
- **结构化审计证据**：[`experiments/p05r/p05q_independent_audit.json`](../../experiments/p05r/p05q_independent_audit.json)、[`experiments/p05r/er_isolation_and_full_oracle.json`](../../experiments/p05r/er_isolation_and_full_oracle.json)

---

## 一、七项 P05-Q 评测与工程缺陷逐项核查及修复结果

| 编号 | P05-Q 缺陷 | P05-R 审计核实结果 | P05-R 修复实现（冻结于 `E_R-1.0`） | 自动化验证 |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `value or -1.0` 将合法零值当作缺失值 | 已核实 `live_cloud.py` 排序与汇总中对 `0.0` 存在真值陷阱 | [`safe_finite_float`](../../quantevo/p05r/strict_types.py) 与 [`score_candidate_r`](../../quantevo/p05r/evaluator_r.py) 显式区分 `0.0`、`None`、`NaN`、`±inf`、`bool` | `test_zero_value_preserved_and_non_finite_rejected` 通过 |
| 2 | `bool("false") == True` 静默放行 | 已核实 `pass_finance`、`pass_semantics`、`stop` 存在隐式真值强转风险 | [`parse_strict_bool`](../../quantevo/p05r/strict_types.py) + `validate_reviewer_payload` + `validate_proposal_payload` 仅接受原生 JSON 布尔值 | `test_strict_bool_blocks_string_false_and_malformed_reviewer` 通过 |
| 3 | `q-lower-shadow_Q` 终审拒稿归因不明 | **逐行取证确认 0 项模型幻觉**：5 条拒稿理由中 4 条源于评测器证据裁剪/规则冲突/终审漏读，仅 1 条为轻微口语不严谨（见第二节） | [`build_canonical_evidence_bundle`](../../quantevo/p05r/evaluator_r.py) 统一报告表与终审器输入（40 个完整签名键 + 主/反证独立回看窗口） | `test_unified_evaluator_r_full_oracle_dual_prefix_and_future_perturbation` 通过 |
| 4 | 双引擎 Oracle 仅抽样 160 股且验证集跳过 | 已核实 P05-Q 验证集设 `verify_oracle=False`、留出集仅抽样 160 股且未核验反证前缀因果 | [`_verify_oracle_with_tier`](../../quantevo/p05r/evaluator_r.py) 显式分层 `sampled_exploration` vs `full_universe_verified`（验证集与留出集强制全活跃截面 + 双前缀因果） | 真实 2009–2025 面板全截面复核通过（见第三节） |
| 5 | 完整 TS-CSNet V2 面板传入导致 Purge 越界 | **在真实 V2 面板复现**：P05-Q 验证回测首信号 `2020-01-03` 越过 `eval_start=2020-01-16`；留出回测首信号 `2023-01-06` 越过 `eval_start=2023-01-09` | [`truncate_v2_panel_for_split`](../../quantevo/p05r/evaluator_r.py) 物理裁剪未来行 + 截断 `last_active_cal_idx` + 断言 `first_sig >= eval_start` 且 `last_exec <= phys_end` | 真实面板未来扰动 0.00000 泄漏实证（见第三节） |
| 6 | 反证实验统一要求显著为正 | 已核实 P05-Q 第 7 门无差别要求 `challenge.mean_ic > 0 & nw_t10 >= 2` | 保留历史第 7 门作 `legacy_only` 对照，新增独立 [`compute_countertest_semantics`](../../quantevo/p05r/evaluator_r.py)（支持 6 类反证金融语义） | `test_countertest_financial_semantics_restored` 通过 |
| 7 | P05-P 与 P05-Q 协议口径混用风险 | 两阶段属不同任务载体与验证协议，不可直接纵向比较成功率 | 冻结 8 阶段统一协议 `compute_acceptance_stages`，并对 P05-Q 全部 14 场历史运行完成离线复核，缺失项如实标 `UNKNOWN`（见第四节） | `test_six_frozen_eval_tasks_overlap_audit_and_rsi_loop_integrity` 通过 |

---

## 二、`q-lower-shadow_Q` 独立终审拒稿逐条取证（非模型幻觉）

对 `experiments/p05q/live_cloud/exp2_runs/q-lower-shadow_Q.json` 与 `exp2_reports/q-lower-shadow_Q_report.md` 开展逐行文本与代码对照，结论如下：**真正模型幻觉 = 0 项；评测器/提示词/终审器缺陷 = 4 项；研究员轻微表述不严谨 = 1 项**。

| 终审意见 # | 原终审拒稿指控 | 取证定位的真实根因 | 关键原始证据 |
| :---: | :--- | :--- | :--- |
| 1 | 报告签名表混入 10 个 `challenge.*` 字段，疑似伪造 | **评测器证据裁剪 Bug** (`EVALUATOR_EVIDENCE_TRUNCATION_BUG`) | 程序化报告表合法渲染了 `SplitResearchEvaluator` 签发的全部 15 个 `challenge.*` 真实指标（含 `challenge.causal_high_vol_ic = 0.02844`），但 P05-Q `_compact_receipt_for_llm()` 在发给 Reviewer 前将 `challenge` 裁剪为仅 5 个键，造成终审误报 |
| 2 | `[c5]` 将 `lower_shadow - rolling_mean(ret5, 20)` 表述为“剔除滚动收益成分”属过度推断 | **研究员轻微表述不严谨** (`MILD_RESEARCHER_PROSE_IMPRECISION`) | 线性相减确非统计正交化，但研究员已在同句附加条件性限定（`此为条件性推测，未做正式中介或分解检验`） |
| 3 | 正文未写出 `0.60% -> -3.24% -> -6.92%` 与 `12.99` 换手具体数字 | **撰稿规则与终审规则冲突** (`AUTHORING_VS_REVIEWER_RULE_CONFLICT`) | P05-Q 撰稿提示词明确禁止在 `statement` 中手写任意小数，所有数字由程序事实表呈现；而终审提示词反向扣分 |
| 4 | 未指出主项 `full_ic` 为负且 `full_ctrl_t10 = -5.671` 显著为负 | **独立终审器漏读误拒** (`REVIEWER_MISREADING_FALSE_NEGATIVE`) | 报告第 76 行 `[c3]` 原文明确写出：`完整控制残差IC为负且t统计量显著为负`，终审器遗漏了该分句 |
| 5 | 报告方法栏称回看窗口 25 日，而主式为 20 日，口径不一致 | **程序元数据歧义与裁剪** (`PROGRAMMATIC_METADATA_AMBIGUITY_AND_TRUNCATION`) | 报告第 10 行输出的是主/反证联合有效窗口 `25 日`（反证 `rolling_mean(ret(hfq_close, 5), 20)` 需 `5 + 20 = 25` 日），但压缩证据未分别标注 `lookback_main=20` 与 `lookback_challenge=25` |

> **治理结论**：`E_R-1.0` 通过 `build_canonical_evidence_bundle`（本次实测 40 个签名键 100% 同步给报告表与独立终审器，且显式拆出 `lookback_main` / `lookback_challenge` / `lookback_joint`）根除了上述 4 项评测侧缺陷。历史 `q-lower-shadow_Q` 原始失败记录保持封存不改写。

---

## 三、真实 2009–2025 中证 500 宽表与 TS-CSNet V2 面板隔离及全截面 Oracle 实证

所有结果均由 `python -m quantevo.p05r.experiment_r` 在真实历史面板上零 LLM 费用实测生成（[`experiments/p05r/er_isolation_and_full_oracle.json`](../../experiments/p05r/er_isolation_and_full_oracle.json)）：

### 3.1 未来数据扰动零泄漏证明（Exploration 2010–2019）

将 `2019-12-31` 之后 **全部宽表行情字段（`× 7.5 + 123.45`）以及全部 TS-CSNet V2 面板行情（`× 5.0 + 99.0`）与基准指数（`× 3.0`）**同时极端篡改后，重跑探索期因子评估与 V2 回测：

| 检验指标 | 干净面板 vs 未来篡改面板绝对差异 | 判定 |
| :--- | :---: | :---: |
| `exploration_ic_diff` | **`0.0`** | 零泄漏 |
| `exploration_full_ic_diff` | **`0.0`** | 零泄漏 |
| `exploration_v2_excess_1x_diff` | **`0.0`** | 零泄漏 |
| `exploration_v2_turnover_diff` | **`0.0`** | 零泄漏 |

### 3.2 Purge-Safe TS-CSNet V2 回测边界审计

| 样本切片 | V2 物理最大日历日 | 首调仓信号日 / 执行日 | 末调仓信号日 / 执行日 | 末净值日 | 调仓次数 | Purge 隔离满足 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Exploration（`eval_start=2010-01-04`） | `2019-12-31` | `2015-01-09` / `2015-01-12` | `2019-12-27` / `2019-12-30` | `2019-12-31` | `128` | **`True`** |
| Validation（`eval_start=2020-01-16`） | `2022-12-30` | **`2020-01-17`** / `2020-01-20`（修复原 `2020-01-03` 越界） | `2022-12-23` / `2022-12-26` | `2022-12-30` | `76` | **`True`** |

> 在去除越界的 `2020-01-03` 调仓后，P05-Q Live Theme 2 入选因子 `node-03` 的验证集 1x 费后超额由 `-2.78%` 变为 **`-2.97%`**（`-0.0297`），进一步证实此前结论的稳健性。

### 3.3 真实面板全截面双轨 Oracle（`full_universe_verified`）与双前缀因果复核

| 复核对象（Validation 切片） | Oracle 层级与覆盖规模 | 主因子最大绝对误差 / NA 差异 | 反证最大绝对误差 / NA 差异 | 双前缀因果（`cut=2018-10-22`） | 反证语义判定 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `theme2_parsimonious_20d_neutral` | `full_universe_verified`（**`743 × 776`**，零列抽样） | `2.78e-16` / `0` | `1.39e-17` / `0` | 主 `0.0` / 反证 `0.0`（通过） | `robustness/positive -> aligned` (`IC=0.043, t=4.94`) |
| `p05q_live_theme2_node03_nested_where`（含 `ts_rank(120)`） | `full_universe_verified`（**`906 × 818`**，零列抽样） | `3.33e-16` / `0` | `2.22e-16` / `0` | 主 `0.0` / 反证 `0.0`（通过） | `competition/negative -> unknown` (`IC=-0.00373, t=-1.09`) |

---

## 四、P05-Q 全部 14 场历史云端运行在统一协议 `E_R` 下的离线复核汇总

> **重申不可纵向对比原则**：P05-P 与 P05-Q 协议不可直接比较；下表在不改写历史文件、不补造缺失证据的前提下，并列呈现 P05-Q 原始抽样口径与 `E_R` 严格全截面 Oracle 口径。

### 4.1 实验二（8 场单轮受控对照）

| Run ID | 臂 | P05-Q 原报通过 | `E_R` 阶段 1–6（按历史抽样 Oracle 回放） | `E_R` 严格全截面验收 | 阶段 8 金融支持 | 备注 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `exp2-q-lower-shadow-P` | P | `False` | 阶段 1 失败（`window/lag` 语法报错），审评 `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | P 臂缺少 `emin` 算子 |
| `exp2-q-lower-shadow-Q` | Q | `False` | 阶段 1–5 通过，阶段 6 拒稿 | `False` | `False` | 4/5 拒稿点源于评测器裁剪与误读 |
| `exp2-q-overnight-gap-v2-Q` | Q | `True` | 阶段 1–6 通过（抽样 Oracle） | `False` | `False` | 未运行全截面 Oracle |
| `exp2-q-overnight-gap-v2-P` | P | `False` | 阶段 2/3 失败（`METHOD_MISMATCH`），阶段 4 `UNKNOWN` | `UNKNOWN` | `False` | P 臂时间语义误用 |
| `exp2-q-vol-asymmetry-P` | P | `False` | 阶段 1 失败（`window/lag` 报错），审评 `UNKNOWN` | `UNKNOWN` | `UNKNOWN` | P 臂算子缺失 |
| `exp2-q-vol-asymmetry-Q` | Q | `True` | 阶段 1–6 通过（抽样 Oracle） | `False` | `False` | 未运行全截面 Oracle |
| `exp2-q-range-efficiency-Q` | Q | `True` | 阶段 1–6 通过（抽样 Oracle） | `False` | `False` | 未运行全截面 Oracle |
| `exp2-q-range-efficiency-P` | P | `False` | 阶段 1–3/5 通过，阶段 4 `UNKNOWN`，阶段 6 拒稿 | `UNKNOWN` | `False` | P 臂逻辑错误被终审拒稿 |

### 4.2 实验三（6 场多轮 AutoResearch 对照）

| 主题 | 臂 | 有效节点 | 被拒提案日志 | 入选 AST 深度/节点 | 留出 `full_IC` | 留出 `1x` | 留出换手 | `E_R` 抽样验收 | `E_R` 严格全截面验收 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 主题一（下影线） | `single_round` | 1 | `UNKNOWN` | `9 / 49` | `+0.00069` | `-4.10%` | `22.45x` | `True` | `False`（抽样 Oracle + Purge 越界） |
| 主题一（下影线） | `independent_multistart` | 4 | `UNKNOWN` | `10 / 54` | `-0.00342` | `-2.99%` | `15.10x` | `True` | `False`（抽样 Oracle + Purge 越界） |
| 主题一（下影线） | `multi_round_autoresearch` | **1** | `UNKNOWN`（#50–52） | `10 / 64` (`*0`) | `-0.00368` | `-6.06%` | `22.45x` | `True` | `False`（抽样 Oracle + Purge 越界） |
| 主题二（日内离散） | `single_round` | 1 | `UNKNOWN` | `8 / 21` | `-0.00040` | `-0.53%` | `16.12x` | `True` | `False`（抽样 Oracle + Purge 越界） |
| 主题二（日内离散） | `independent_multistart` | 4 | `UNKNOWN` | `10 / 42` | `+0.00286` | `+2.94%` | `22.57x` | `True` | `False`（抽样 Oracle + Purge 越界） |
| 主题二（日内离散） | `multi_round_autoresearch` | 4 | `UNKNOWN` | `11 / 37`（3 层滚动） | `-0.00312` | `-3.41%` | `21.74x` | `True` | `False`（抽样 Oracle + Purge 越界） |
