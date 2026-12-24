# QuantEvo P05-S 独立验收、语义重审与统计修正报告

**数据源**：[p05s_independent_reaudit.json](../../experiments/p05t/p05s_independent_reaudit.json)（完全基于 P05-S 原始冻结产物 `e3e98df`，未改动任何历史文件）  
**主报告**：[P05-T 阶段报告](./P05T_FINAL_REPORT.md) · **架构与预注册**：[P05-T 架构与实验预注册](./P05T_ARCHITECTURE_AND_PREREGISTRATION.md)

---

## 一、60 场 P05-S 已提交研究的离线语义重审（Research Intent Contract）

在不硬编码任何任务 ID、标准答案或历史公式的前提下，使用通用 AST / 类型 / 时间端点 / 运算关系契约 `verify_research_intent`（`quantevo/p05t/intent_contract.py`）对 P05-S 全部 60 场已提交公式及探索期 10 次语义拒收记录开展全量重审：

| 指标 | P05-S 原始结果 | `E_T-1.0` 重审结果 | 审计发现 |
|---|---:|---:|---|
| 语义通过 / 主研究意图匹配（`RESEARCH_INTENT_MATCHED`） | 60/60 (**100.0%**) | **47/60 (78.33%)** | P05-S 存在 **13/60（21.67%）** 语义漏判（误放） |
| 合理替代假设（`VALID_ALTERNATIVE_HYPOTHESIS`，单列） | 0/60（未区分） | **3/60 (5.00%)** | `eval_s03 / A1`、`eval_s09 / A1`、`eval_s12 / A2` |
| 方法/口径失配（`METHOD_MISMATCH`） | 0/60（未检出） | **10/60 (16.67%)** | `eval_s03`（4 臂）、`eval_s09`（4 臂）、`eval_s04/A1`、`eval_s06/A1` |
| 未知比例（`UNKNOWN`） | 0/60 | **0/60 (0.00%)** | 全部 60 场均获确定性 AST 判定 |
| 探索期语义预检误判率（误拒合法公式） | — | **6/10 (60.0%)** | `check_semantics_s` 中 `日内波动` 正则误拒了 6 次完全符合题意的 `log(high/low) / rolling_std(ret(close, 1))` 提案 |

### 关键实证案例复现清单

1. **案例 A（`eval_s03_parkinson_vs_cc_vol_ratio` — 评测器主动诱发口径偏离）**：
   - 原题要求 `log(high/low)` 滚动均值与**收盘对收盘收益率标准差**之比。
   - P05-S 的 `check_semantics_s` 因题干出现“日内波动”一词，错误强制要求 `hfq_close(t)` 与 `hfq_open(t)` 对比，在探索期直接拒收了 `A1`、`A3A`、`A3B`、`A3AB` 提出的 6 条合法标准公式（如 `neutral(-safe_div(rolling_mean(log(hfq_high) - log(hfq_low), 60), rolling_std(ret(hfq_close, 1), 60)))`），迫使 4 个析因臂全部退化为 `rolling_std(close/open - 1)`（重审均判 `METHOD_MISMATCH`），而 `A1` 改为相关性组合（重审单列为 `VALID_ALTERNATIVE_HYPOTHESIS`）。
2. **案例 B（`eval_s09_momentum_consistency_winrate` — `positive(x)` 截断幅度误充示性函数 $I(x>0)$）**：
   - 原题要求**正收益天数占比**，正确示性构造应为 `where(ret(hfq_close, 1) > 0, 1, 0)` 或 `positive(sign(ret(hfq_close, 1)))`。
   - `A2`、`A3A`、`A3B`、`A3AB` 均采用 `rolling_sum(positive(ret(hfq_close, 1)), N) / N`（计算的是正收益**截断幅度均值**，而非正收益天数占比），重审全部检出为 `METHOD_MISMATCH`；`A1` 采用路径效率与赫芬达尔集中度，重审单列为 `VALID_ALTERNATIVE_HYPOTHESIS`。
3. **案例 C（`eval_s12_turnover_per_return_churn` — 相关性替代比值）**：
   - 原题要求累计换手率与绝对价格变动幅度之比。`A1`、`A3A`、`A3B`、`A3AB` 均保持比值结构（`RESEARCH_INTENT_MATCHED`）；唯独 `A2_Q0S_Baseline (node-03)` 替换为 `rank(-spearman_corr(rolling_sum(turn, 120), ret(hfq_close, 120), 120))`，重审准确区分并单列为 `VALID_ALTERNATIVE_HYPOTHESIS`。
4. **额外检出 2 例未申报口径失配**：
   - `eval_s04 / A1 (node-03)` 使用 `rolling_max(ret, 20) - rolling_min(ret, 20)`（对称极差 `max + |min|` 而非偏度不对称 `max + min`）→ `METHOD_MISMATCH`；
   - `eval_s06 / A1 (node-02)` 主因子使用 `rolling_min(hfq_close, 60)`（距低点反弹而非距高点接近度）→ `METHOD_MISMATCH`。

分臂语义匹配分布：`A3A`、`A3B`、`A3AB` 均为 `10 匹配 / 0 替代 / 2 失配`；`A2` 为 `9 匹配 / 1 替代 / 2 失配`；`A1` 为 `8 匹配 / 2 替代 / 2 失配`。

---

## 二、数值稳定性修复与 4 项工程边界缺陷闭环

1. **复现并彻底修复 `eval_s03 / A1` 滚动相关 `3.27e-08` 误差（未放宽容差）**：
   - 根因：Engine 1 沿用 pandas `.rolling(w).corr()` 单遍协方差公式，在 5 日短窗口及近常数序列上产生浮点相消。
   - 修复：`quantevo/p05t/evaluator_t.py` 实现 `_exact_rolling_corr_engine1`（分块 `sliding_window_view` 双遍 float64 去均值 + 常数窗严格输出 `NaN` + `[-1, 1]` 钳位），保持 Engine 1 与 Engine 2（`IndependentVectorizedOracleR`）100% 独立且维持 `1e-8` 容差不变。
   - **真实 2009–2025 面板全截面验证（`763 × 776`）**：`eval_s03 / A1` 反证因子最大绝对误差由 **`3.2666e-08` (`FORMULA_MISMATCH`)** 降至 **`2.6645e-15` (`VERIFIED`)**，主因子误差 `0.0`，`0` NaN 不一致，`dual_prefix_passed = True`。
2. **修复 P05-S 180 份产物仍标记 `E_R` 的版本泄露**：`UnifiedEvaluatorT` 在 receipt、sealed holdout envelope、canonical bundle、acceptance stages 与报告模板全链路显式写入 `E_T-1.0`。
3. **封堵验证期 Oracle 失败候选仍可被选中的漏洞**：`select_validated_candidate_t` 强制剔除验证集 Oracle 未 `VERIFIED`、非全截面或 `METHOD_MISMATCH` 的节点。
4. **增加 Checkpoint 与 Sealed Holdout 恢复完整性校验**：`verify_checkpoint_integrity` 恢复前逐项核对 `candidate_id`、`harness_spec_sha256`、`formula_main`、`panel_sha256`、`evaluator_version` 与 `protocol_sha256`。

---

## 三、P05-S 修正统计协议（严格配对、McNemar、LOTO、多重比较与任务级纠错）

### 3.1 任务级配对分析、95% Bootstrap CI 与 LOTO 稳定性（N=12）

| 配对比较 | 指标 | 均值改善 | 中位数改善 | 95% Bootstrap CI | W/T/L | 符号 $p$ | 精确 Wilcoxon $p$ | LOTO 符号稳定？ | 翻符号单题 |
|---|---|---:|---:|---|---:|---:|---:|---|---|
| **`A3A` vs `A2`** | `holdout_full_ic` | +0.00282 | +0.00099 | `[-0.00091, +0.00719]` | 6/1/5 | 1.0000 | 0.3652 | 是 | 无 |
| | `holdout_excess_1x` | +0.79%/yr | **-0.005%/yr** | `[-0.93%, +2.89%]` | **5/1/6** | 1.0000 | 0.7646 | **否** | **`eval_s12`** |
| | `holdout_turnover` | +1.967x（降） | +1.856x | `[-0.18x, +4.09x]` | 8/1/3 | 0.2266 | 0.1230 | 是 | 无 |
| **`A3AB` vs `A2`** | `holdout_full_ic` | +0.00199 | -0.00018 | `[-0.00212, +0.00788]` | 5/1/6 | 1.0000 | 0.9658 | **否** | `eval_s06` |
| | `holdout_excess_1x` | +1.12%/yr | +1.17%/yr | `[-1.10%, +3.46%]` | 7/1/4 | 0.5488 | 0.4131 | 是 | 无 |
| | `holdout_turnover` | +1.828x（降） | +1.926x | `[+0.09x, +3.63x]` | 8/1/3 | 0.2266 | 0.0830 | 是 | 无 |
| **`A3A` vs `A1`** | `holdout_full_ic` | +0.00204 | +0.00040 | `[-0.00206, +0.00671]` | 6/1/5 | 1.0000 | 0.4648 | 是 | 无 |
| | `holdout_excess_1x` | +1.99%/yr | +1.89%/yr | `[-0.59%, +4.85%]` | 7/1/4 | 0.5488 | 0.4131 | 是 | 无 |
| | **`holdout_turnover`** | **+4.702x（降）** | **+4.729x** | **`[+2.82x, +6.55x]`** | **10/1/1** | **0.0117** | **0.0020** | **是** | 无 |
| **`A3AB` vs `A1`** | **`holdout_turnover`** | **+4.563x（降）** | **+2.823x** | **`[+2.57x, +7.02x]`** | **11/1/0** | **0.0010** | **0.0010** | **是** | 无 |
| `A3B` vs `A2` | `holdout_excess_1x` | +0.07%/yr | 0.00% | `[-1.99%, +2.17%]` | 5/3/4 | 1.0000 | 0.9102 | **否** | `s06, s07, s10, s12` |

### 3.2 关键敏感性、精确 McNemar、多重比较与任务级纠错核查

1. **剔除 `eval_s12` 敏感性**：剔除单题 `eval_s12_turnover_per_return_churn` 后，`A3A vs A2` 的 `1x` 净超额均值从 `+0.79%/yr` 直接翻转为 **`-0.006%/yr`**（`4W/1T/6L`, Wilcoxon $p=0.9219$），证实该均值优势完全由单题离群值（`+9.57%/yr`）驱动；`A3AB vs A2` 剔除后为 `+0.44%/yr`（`6W/1T/4L`, $p=0.6953$）。
2. **精确 McNemar 检验（修正 P05-S 错误使用的独立样本 Fisher 检验）**：
   - `A3AB vs A1`（5/12 vs 0/12，不一致对 `b01=5, b10=0`）：精确 McNemar **$p = 0.0625$**（未达 0.05 显著性）；
   - `A3A vs A1`（4/12 vs 0/12）：$p = 0.1250$；`A3AB vs A2`（5/12 vs 1/12）：$p = 0.1250$；`A3A vs A2`（4/12 vs 1/12）：$p = 0.2500$。
3. **15 项配对检验多重比较校正（Holm-Bonferroni & BH-FDR）**：
   - 仅 2 项通过 FWER $< 0.05$：**`A3AB vs A1` 换手率（$p_{\text{holm}}=0.0147, q_{\text{FDR}}=0.0146$）**与 **`A3A vs A1` 换手率（$p_{\text{holm}}=0.0273, q_{\text{FDR}}=0.0146$）**；
   - 其余全部 13 项（含全部 `full_IC`、`excess_1x` 及相对 `A2` 换手率）经 Holm 校正后均为 $p_{\text{holm}} = 1.0000$（$q_{\text{FDR}} \ge 0.4150$）。
4. **单主题与语义污染剔除敏感性**：
   - 剔除全部换手主题题（`eval_s08`、`eval_s12`）后，`A3A vs A1` 换手降幅扩大至 **`-4.940x`**（`9/0/1`, Wilcoxon $p=0.0039$）；
   - 剔除严重口径失配题（`eval_s03`、`eval_s09`）后，`A3A vs A1` 换手降幅保持 **`-4.348x`**（`8/1/1`, Wilcoxon $p=0.0078$）。
5. **任务级配对纠错率（修正将同题多次尝试当独立样本池化的偏差）**：
   - 仅统计同题内双方均出现拒收的配对任务：`A3A vs A2` 共同任务仅 4 题（$p=0.25$），`A3B vs A2` 仅 5 题（$p=0.25$），`A3AB vs A2` 仅 5 题（$p=0.125$）。因此 P05-S 的尝试级池化 Fisher $p=0.0049$ 属于高估显著性，任务级口径下纠错增益仅呈方向性趋势。

---

## 四、修正结论与 `R1_shadow_S` 资格重判

- **正式撤销** P05-S 对 `A3A`、`A3B`、`A3AB` 的 `RECOMMEND_SHADOW_PROMOTION` 标签（原 Gate 5/6 重复引用 Gate 3/4，且三者均属开发期人工设计的 `HUMAN_ENGINEERED` 候选，并非自主 RSI）。
- **保留 `A3A_ParsimonyCost` 作为 P05-T 的暂定人工影子父版本 `R1_shadow_S`（对照组 `B2`）**：理由在于其相对同预算 `A1` 的换手降幅通过了 Holm-Bonferroni 多重校正与全部子集敏感性考验，且 AST 最简、费用最低、安全性 12/12 零退化；正式生产基线 `H0` 保持完全冻结。
