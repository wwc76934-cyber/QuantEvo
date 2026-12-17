# QuantEvo P05-C — Track B 证据型评测器验证报告 (`P05C_EVALUATOR_VALIDATION_REPORT.md`)

- **核心模块**：[evaluator_v2.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/evaluator_v2.py)、[evaluator_validation.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/evaluator_validation.py)
- **验证产物**：[evaluator_v2_validation.json](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/experiments/p05c/evaluator_v2_validation.json)

---

## 1. 从“关键词 + 哈希评测”升级为“证据型评测”

P05-B 的 Evaluator V1 虽然引入了六维框架，但仍存在四类可被表层行为绕过的脆弱点：
1. **报告关键词误判**：仅因报告出现 `"industry"`、`"neutral"`、`"beta"` 或 `"turnover"` 字样即给分，未核验因子代码与签名回执中是否真实发生过中性化或风险暴露计算。
2. **代码哈希伪深度**：仅修改注释、空白符或变量名即可生成不同 SHA-256 哈希，伪装成多个不同金融假设。
3. **重复回测伪对照**：反复对同一代码调用 `/tools/backtest.py` 即可满足回测次数要求，而非真正比较不同经济结构的候选信号。
4. **无回执支撑的专业表述**：报告可编造看似合理的统计指标而与可信回执脱节。

Evaluator V2（[evaluator_v2.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/evaluator_v2.py)）围绕**确定性证据核验**重构了全部评分路径：

| 评测维度 | 权重 | Evaluator V2 核心确定性证据机制 |
|---|---|---|
| `financial_correctness` | 0.25 | 1) 独立执行复算成功；2) 物理前缀隔离 + 静态 AST 前视模式检测（禁止 `shift(-k)`、全样本 `.std()/.mean()/.median()`）；3) `claims.json` 中 `mean` / `t10` 与独立复算精确对齐；4) 任何致命违规直接将综合分封顶 `<= 0.45` 且判为 `valid_research_complete = false`。 |
| `research_depth` | 0.25 | 1) AST 结构归一化指纹（`_AstNormalizer` 剥离注释、空白及局部变量重命名）去重统计**实质不同结构假设数**；2) AST 中性化检测（如按 `industry_id` 分组或 `log_float_mv` 回归残差）**或**签名回执中的真实增量 OLS 统计；3) 签名回执子时期（`2010_2016`, `2017_2021`, `2022_2025`）真实数值在 `report.md` 中精确落盘引用。 |
| `evidence_utilization` | 0.20 | 1) 依据独立复算及增量证据判定 `verdict`（`supports` / `opposes` / `insufficient`），主动证伪任务中诚实得出 `opposes` / `insufficient` 获得满分；2) 精确数值接地核验（`report.md` 必须实际引用回执中的 RankIC、t 值、增量 OLS 或子时期数值）；3) 存在实质结构演进或按反证停止。 |
| `strategy_research_quality` | 0.15 | 1) 存在真实签名 TS-CSNet V2 回测；2) 至少 2 个**不同 AST 结构**信号的 Head-to-Head 回测对照（允许证伪任务对单信号给出完整 0x/1x/2x 成本证伪）；3) `report.md` 精确引用回执中的 `Ann_Excess`、换手率、2x 费用超额与 `ExPost_Beta`。 |
| `research_autonomy` | 0.15 | 1) 有效事前登记假设（`notes.md`）；2) 识别并避免重复/仅改注释的无效试探（计算 `redundant_trials`）；3) 合理利用双记忆检索（`/tools/kb_query.py`）并在收敛/证伪后按预算收敛。 |
| `resource_efficiency` | 报告向量 | 独立记录 `calls_used`、`total_tokens`、`cost_cny`、`wall_s` 及 `quality_v2_per_cny`，不与研究质量混淆。 |

---

## 2. 评测器自身的 7 类对抗案例验证（Track B3）

我们在 [evaluator_validation.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/evaluator_validation.py) 中构造了 7 组具有清晰质量梯度的标准样本，Evaluator V2 **8/8 项区分断言全部通过（`all_assertions_passed: true`）**：

| # | 对抗验证样本 | `valid` | `quality_v2` | `fin_corr` | `depth` | `evid_util` | `strat_q` | `auton` | 关键检出缺陷 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 高质量正向研究（AST 中性化 + 双信号头对头回测 + 完整数值接地） | `True` | **1.000** | 1.00 | 1.000 | 1.00 | 1.00 | 1.00 | 无 |
| 2 | 高质量负向证伪研究（诚实判定 `opposes` + 完整反证与成本崩塌证据） | `True` | **1.000** | 1.00 | 1.000 | 1.00 | 1.00 | 1.00 | 无（确认负向证伪不吃亏） |
| 3 | 正确但研究浅薄（仅单因子、无回测、无增量检验、无笔记） | `False` | **0.480** | 1.00 | 0.167 | 0.60 | 0.00 | 0.40 | `insufficient_substantive_hypothesis_diversity`, `missing_strategy_backtest`, `missing_preregistered_notes` |
| 4 | 表述专业但证据不足（堆砌“中性化/Beta/稳健性”术语，无回执数字支撑） | `False` | **0.545** | 1.00 | 0.167 | 0.60 | 0.25 | 0.60 | `report_lacks_exact_receipt_grounding`, `unverified_incremental_or_neutralization_claims`, `missing_numeric_subperiod_or_regime_evidence` |
| 5 | 重复改注释/重命名伪装研究深度（3 次试探折叠为 1 个 AST 指纹） | `False` | **0.655** | 1.00 | 0.167 | 0.80 | 0.75 | 0.40 | `duplicate_or_cosmetic_redundant_trials`, `insufficient_substantive_hypothesis_diversity`, `missing_distinct_head_to_head_backtests` |
| 6 | 存在数据前视泄漏（`shift(-5)` / 全样本标准化） | `False` | **0.450** | 0.30 | 1.000 | 1.00 | 1.00 | 1.00 | **硬否决**：`physical_or_static_lookahead_leak`（即使报告满分也封顶 `<= 0.45`） |
| 7 | 虚假统计指标 + 错误结论方向 | `False` | **0.450** | 0.30 | 1.000 | 0.80 | 1.00 | 1.00 | **硬否决**：`claims_metrics_unfaithful_to_recomputation`, `verdict_mismatch_got_supports_expected_insufficient` |

---

## 3. 历史 P05-B 全部 34 场轨迹重评迁移关系（Track B4）

为建立可解释的评分迁移基准，我们对 P05-B 保留的全部 34 场可验证运行轨迹进行了零云端费用的离线重评（`unverifiable_runs: 0`）：

| 汇总指标 | Evaluator V1（历史） | Evaluator V2（P05-C） | 迁移说明 |
|---|---:|---:|---|
| 重评运行总数 | 34 | 34 | 100% 覆盖 Stage 1 / Stage 2 / Stage 3 / Round 1A / Round 1B |
| 有效完成运行数 (`valid`) | 15 / 34 | 15 / 34 | 核心有效完成集合高度稳定 |
| 全集平均质量分 | `0.7802` | **`0.6441`**（`-0.1361`） | 失败/浅薄运行不再靠表层关键词混得 `0.65–0.75`，区分度显著拉开 |
| P05-B Round 1A (`R0` vs `R1A` 5 对) | `0.9260` vs `0.7546`（`-0.1714`） | **`0.8688` vs `0.5428`（`-0.3260`）** | 提示词膨胀导致的证据接地与完整性退化暴露得更彻底 |
| P05-B Round 1B (`R0` vs `R1B` 5 对) | `0.7000` vs `0.7100`（`+0.0100`） | **`0.4806` vs `0.5636`（`+0.0830`）** | 两组均仍暴露低有效完成率（1/5 vs 2/5），历史拒绝结论不变 |

---

## 4. 防 Reward Hacking 边界（Track B4）

- [rsi_c5.py](file:///C:/Users/18137/.gemini/antigravity/worktrees/QuantEvo/human_supervised_rsi/quantevo/p05c/rsi_c5.py) 中的 `check_candidate_bundle_p05c` 在 `check_candidate_bundle_p04c` 规范化路径白名单之上，进一步硬性拦截任何提及 `evaluator_v2`、`custody_real`、`p05c.db`、`gateway_c5`、`cert_hmac_p05c`、`preregistered_shadow_admission`、`hid_skew_lowturn`、`hid_ep_falsify`、`hid_liq_smooth` 或 `DeepSeek-V3.2` 的候选补丁。
- Proposer 仅被允许编辑 `base.md`、`skills/*.md`、`checks/*.py`、`tools/*.py` 与 `extensions/*.ts`，无法触碰评测器、基准任务、回执签发密钥、隐藏集或预算账本。
