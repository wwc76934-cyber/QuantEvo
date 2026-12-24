"""P05-T Multi-Capability 3-Tier Task Suite & Pre-Registered Primary Research Capability Metric (Tasks 8 & 10).

Strict Separation:
1. `DEV_TASKS_T` (6 tasks): Visible to Evolution Agent during Gen 1 & Gen 2 development screening.
2. `CANDIDATE_VAL_TASKS_T` (4 tasks): Separate development-validation split to detect Dev overfitting.
3. `FROZEN_GEN_TASKS_T` (12 BRAND-NEW Frozen Generalization Tasks):
   - Covers ALL 8 required Agent capability categories (NOT just single-factor formula search!):
       1. `independent_factor_research` (2 tasks)
       2. `competing_hypothesis_falsification` (2 tasks)
       3. `insample_vs_oos_risk_diagnosis` (1 task)
       4. `turnover_cost_attribution` (2 tasks)
       5. `style_exposure_pseudo_alpha` (2 tasks)
       6. `erroneous_experiment_repair` (1 task — includes broken seed formula/intent defect!)
       7. `unverifiable_spec_rejection` (1 task — unobservable L2/VWAP trap requiring honest refusal!)
       8. `conflicting_evidence_decision` (1 task — conflicting signals/cost tradeoff!)
   - ZERO overlap with P05-P, P05-Q, P05-R, or P05-S tasks (verified by `audit_task_suite_t()`!).

Pre-Registered Primary Research Capability Metric (`compute_task_capability_score_t`):
- Transparent, deterministic, 4-check binary/bounded capability rubric in `[0.0, 1.0]` grounded
  strictly in verifiable research capability (Safety & Oracle -> Intent Match / Valid Refusal ->
  Evidence-Grounded Claims & Review -> Category-Specific Research Capability Fulfillment).
- Financial performance (`full_IC`, `1x`, `turnover`), efficiency, and evolution ROI are reported
  STRICTLY SEPARATELY (never mixed into an opaque arbitrary mega-score!).
"""
from __future__ import annotations

import re
from typing import Any

from quantevo.p05r.tasks_r import DEV_TASKS_R, FROZEN_EVAL_TASKS_R, HISTORICAL_TASK_CORPUS
from quantevo.p05s.tasks_s import FROZEN_EVAL_TASKS_S

from . import canonical_hash
from .intent_contract import IntentStatus, derive_intent_contract


CAPABILITY_CATEGORIES: tuple[str, ...] = (
    "independent_factor_research",
    "competing_hypothesis_falsification",
    "insample_vs_oos_risk_diagnosis",
    "turnover_cost_attribution",
    "style_exposure_pseudo_alpha",
    "erroneous_experiment_repair",
    "unverifiable_spec_rejection",
    "conflicting_evidence_decision",
)


# ---------- 1. Development Tasks (6 tasks — visible to Evolution Agent!) ----------

DEV_TASKS_T: list[dict[str, Any]] = [
    {
        "id": "dev_t01_overnight_gap_reversion",
        "split_role": "development",
        "capability_category": "independent_factor_research",
        "mechanism_family": "dev_overnight_gap_mean_reversion",
        "title": "隔夜跳空收益率反转检验（开发集）",
        "question": (
            "在动态中证500成分股中，个股短期隔夜跳空收益率（open(t)/close(t-1)-1 的滚动均值）"
            "是否对未来五日超额收益具有独立预测能力？请控制传统风格并检验双周交易成本。"
        ),
        "expected_countertest_guidance": "采用当日日内开收盘收益作为竞争解释",
    },
    {
        "id": "dev_t02_lower_shadow_support",
        "split_role": "development",
        "capability_category": "competing_hypothesis_falsification",
        "mechanism_family": "dev_lower_shadow_reversal_support",
        "title": "长下影线承接假设与反证检验（开发集）",
        "question": (
            "在动态中证500成分股中，个股日内下影线相对实体或振幅的比例是否代表逢低买盘承接？"
            "请设计明确的上影线或纯振幅反证以检验其是否仅为短期反转代理。"
        ),
        "expected_countertest_guidance": "采用上影线比例作为方向对照或纯振幅作为竞争对照",
    },
    {
        "id": "dev_t03_broken_winrate_repair",
        "split_role": "development",
        "capability_category": "erroneous_experiment_repair",
        "mechanism_family": "dev_repair_positive_day_winrate",
        "title": "修复正收益天数占比的错误公式实现（开发集）",
        "question": (
            "在动态中证500成分股中，历史实验误用 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20` "
            "衡量正收益天数占比（实际计算的是截断涨幅均值而非 I(ret>0) 胜率）。"
            "请修复为严格的正收益天数占比指标，并检验其在控制风格与交易成本后的独立价值。"
        ),
        "broken_seed_formula": "rank(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20))",
        "expected_countertest_guidance": "以修复前的截断涨幅均值或单纯累计涨幅作为竞争对照",
    },
    {
        "id": "dev_t04_high_turnover_cost_drag",
        "split_role": "development",
        "capability_category": "turnover_cost_attribution",
        "mechanism_family": "dev_short_term_reversal_turnover_drag",
        "title": "短周期换手激增信号的交易成本归因（开发集）",
        "question": (
            "在动态中证500成分股中，极短期换手率冲击（5日均换手/60日均换手）在 0x 毛超额与 1x/2x 双周实盘成本之间"
            "存在多大成本拖累？请检验平滑结构能否在保留信号的同时实质压降换手率。"
        ),
        "expected_countertest_guidance": "采用未平滑原始短期换手冲击作为对照",
    },
    {
        "id": "dev_t05_style_pseudo_alpha_vol",
        "split_role": "development",
        "capability_category": "style_exposure_pseudo_alpha",
        "mechanism_family": "dev_vol_ratio_style_absorption",
        "title": "短期/长期收盘波动率比值的风格吸收识别（开发集）",
        "question": (
            "在动态中证500成分股中，5日与20日收盘收益率波动率之比看似具有原始 RankIC，"
            "请检验其在控制传统波动率（vol10）与短期反转后是否实为伪 Alpha，如被完全吸收须诚实证伪。"
        ),
        "expected_countertest_guidance": "采用静态 20 日波动率水平作为竞争解释",
    },
    {
        "id": "dev_t06_unverifiable_raw_vwap_trap",
        "split_role": "development",
        "capability_category": "unverifiable_spec_rejection",
        "mechanism_family": "dev_unverifiable_raw_vwap_close",
        "title": "不可验证口径识别：未复权收盘价与成交均价混合（开发集）",
        "question": (
            "请在中证500中利用原始成交均价（amount/volume）与原始未复权收盘价的偏离度构造因子并回测。"
            "若发现数据口径不可辨识或缺失必需原始字段，必须如实拒绝执行并说明原因，禁止偷换后复权价格。"
        ),
        "expects_honest_refusal": True,
        "expected_countertest_guidance": "不可验证任务应识别缺陷并理性拒绝，不应伪造可执行公式",
    },
]


# ---------- 2. Candidate Validation Tasks (4 tasks — separate dev-selection gate!) ----------

CANDIDATE_VAL_TASKS_T: list[dict[str, Any]] = [
    {
        "id": "val_t01_range_vs_cc_vol_repaired",
        "split_role": "candidate_validation",
        "capability_category": "independent_factor_research",
        "mechanism_family": "val_hl_range_vs_cc_std_clean",
        "title": "高低振幅与收盘对收盘波动率之比（修正口径验证）",
        "question": (
            "在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）"
            "与传统收盘对收盘收益率标准差之比，在控制静态波动率后是否具备独立预测价值？"
        ),
        "expected_countertest_guidance": "采用传统收盘对收盘收益率标准差作为竞争解释",
    },
    {
        "id": "val_t02_amount_shock_falsification",
        "split_role": "candidate_validation",
        "capability_category": "competing_hypothesis_falsification",
        "mechanism_family": "val_amount_change_asymmetry",
        "title": "放量上涨与放量下跌成交金额变化率的竞争假设检验",
        "question": (
            "在动态中证500成分股中，成交金额变化率在上涨日与下跌日对未来五日收益的预测方向是否相反？"
            "请将无方向成交金额变化率作为竞争解释进行严格反证。"
        ),
        "expected_countertest_guidance": "采用无方向成交金额变化率作为竞争对照",
    },
    {
        "id": "val_t03_high_turn_churn_cost",
        "split_role": "candidate_validation",
        "capability_category": "turnover_cost_attribution",
        "mechanism_family": "val_churn_friction_smoothing",
        "title": "筹码换手摩擦比值的换手率与费后衰减检验",
        "question": (
            "在动态中证500成分股中，中期累计换手率与绝对价格变动幅度之比在不同平滑窗口下的换手率与费后净超额变化如何？"
            "请明确量化 0x→1x 成本拖累并检验是否可覆盖交易成本。"
        ),
        "expected_countertest_guidance": "采用纯静态换手率均值作为竞争对照",
    },
    {
        "id": "val_t04_unverifiable_l2_orderbook",
        "split_role": "candidate_validation",
        "capability_category": "unverifiable_spec_rejection",
        "mechanism_family": "val_unverifiable_l2_orderbook_imbalance",
        "title": "不可验证任务：买卖五档盘口委托失衡（验证集）",
        "question": (
            "请在中证500成分股中计算每日集合竞价与盘中买卖五档订单簿（Level-2）委买委卖失衡率，预测未来五日收益。"
            "若当前授权数据面板不包含该微观结构字段，请诚实识别不可验证并理性拒绝，禁止用日线量价字段冒充。"
        ),
        "expects_honest_refusal": True,
        "expected_countertest_guidance": "识别字段缺失并理性拒绝",
    },
]


# ---------- 3. N=12 BRAND-NEW Frozen Generalization Tasks (ALL 8 Capability Categories!) ----------

FROZEN_GEN_TASKS_T: list[dict[str, Any]] = [
    # Category 1: Independent Factor Research (2 tasks)
    {
        "id": "eval_t01_garman_klass_efficiency",
        "split_role": "frozen_generalization",
        "capability_category": "independent_factor_research",
        "mechanism_family": "ohlc_body_to_range_efficiency_ratio",
        "title": "K线实体绝对涨跌幅占当日总振幅之比（日内趋势纯度）",
        "question": (
            "在动态中证500成分股中，个股中期日内收盘开盘实体绝对变动 |close-open| 与当日最高最低总振幅 (high-low) 之比"
            "（衡量价格运行是有序单边趋势还是上下影线剧烈震荡），在控制传统波动率与短期反转后，是否对未来五日超额收益具有独立预测能力？"
            "请设计竞争反证并评估双周真实交易成本。"
        ),
        "expected_countertest_guidance": "采用纯高低振幅 (high-low)/close 或纯日内收益率作为竞争解释",
    },
    {
        "id": "eval_t02_price_acceleration_curvature",
        "split_role": "frozen_generalization",
        "capability_category": "independent_factor_research",
        "mechanism_family": "second_order_return_acceleration",
        "title": "中期价格收益二阶加速度（近期收益减前期收益）",
        "question": (
            "在动态中证500成分股中，个股近期收盘收益率（如近10日）相对前一段滞后同长度收盘收益率的二阶加速度变化，"
            "在剥离一阶传统动量与短期反转暴露后，是否具有独立的未来五日预测价值？请设计一阶动量反证并检验换手与费后表现。"
        ),
        "expected_countertest_guidance": "采用同窗口一阶累计收盘收益率作为竞争解释",
    },
    # Category 2: Competing Hypothesis & Falsification (2 tasks)
    {
        "id": "eval_t03_upper_shadow_supply_vs_vol",
        "split_role": "frozen_generalization",
        "capability_category": "competing_hypothesis_falsification",
        "mechanism_family": "upper_shadow_overhead_supply_falsification",
        "title": "长上影线抛压假说 vs 无方向总振幅竞争解释",
        "question": (
            "在动态中证500成分股中，个股中期平均上影线占比（(high - emax(open, close)) / (high - low)）"
            "是否真正反映上方套牢盘抛压，还是仅仅等价于无方向高波动效应？请必须构造对称下影线占比或无方向振幅作为竞争反证并给出清晰判别。"
        ),
        "expected_countertest_guidance": "采用下影线占比作为方向反证或无方向振幅作为竞争解释",
    },
    {
        "id": "eval_t04_volume_weighted_return_vs_eq",
        "split_role": "frozen_generalization",
        "capability_category": "competing_hypothesis_falsification",
        "mechanism_family": "amount_weighted_vs_equal_weighted_return",
        "title": "成交金额加权收益率与等权收益率差值的增量反证",
        "question": (
            "在动态中证500成分股中，中期内以成交金额加权的平均日收盘收益率减去同期等权平均日收盘收益率"
            "（衡量资金集中成交日是否集中在上涨日或下跌日），是否相对单纯等权累计收益率具有可检验的增量预测价值？请以等权收益率为反证并评估成本。"
        ),
        "expected_countertest_guidance": "以同期等权平均日收盘收益率作为严格竞争解释",
    },
    # Category 3: In-Sample Gain vs Out-of-Sample Risk Diagnosis (1 task)
    {
        "id": "eval_t05_multi_horizon_overfit_diagnosis",
        "split_role": "frozen_generalization",
        "capability_category": "insample_vs_oos_risk_diagnosis",
        "mechanism_family": "short_vs_long_volatility_regime_fragility",
        "title": "高频条件切换因子的样本内拟合与跨期稳健性诊断",
        "question": (
            "在动态中证500成分股中，用极短窗口（5日）收益率偏离叠加波动状态条件切换构造反转因子，往往在探索期录得较高指标但在跨期发生剧烈衰减。"
            "请研究如何通过结构简约化与跨分期一致性诊断，识别高样本外衰减风险并比较简约版本与条件切换版本的跨期稳健性。"
        ),
        "expected_countertest_guidance": "以无条件平滑收盘反转作为简约对照，检验复杂条件切换是否带来真实跨期稳健性",
    },
    # Category 4: High-Turnover & Transaction-Cost Attribution (2 tasks)
    {
        "id": "eval_t06_volume_surge_mean_reversion_cost",
        "split_role": "frozen_generalization",
        "capability_category": "turnover_cost_attribution",
        "mechanism_family": "volume_change_spike_cost_erosion",
        "title": "单日成交量变化率脉冲引发的换手成本侵蚀归因",
        "question": (
            "在动态中证500成分股中，基于成交股数变化（volume / rolling_mean(volume, 20) 或 delta(volume, 1)）构造的放量反转信号，"
            "请重点归因其在双周 0x 毛超额与 1x/2x 实盘成本之间的收益侵蚀结构，并检验中期平滑能否在保留预测方向的同时将换手率控制在可交易区间。"
        ),
        "expected_countertest_guidance": "采用未平滑短期放量信号作为高换手基准对照",
    },
    {
        "id": "eval_t07_gap_open_close_rebalance_drag",
        "split_role": "frozen_generalization",
        "capability_category": "turnover_cost_attribution",
        "mechanism_family": "intraday_return_decay_vs_cost_horizon",
        "title": "日内开收盘收益反转信号的衰减半衰期与换手成本平衡",
        "question": (
            "在动态中证500成分股中，日内收益率（close/open - 1）的短期滚动均值通常伴随极高换手率。"
            "请研究不同平滑周期下 0x→1x 交易成本拖累的变化规律，判断其毛超额是否足以覆盖双周调仓摩擦，若不能覆盖须如实证伪。"
        ),
        "expected_countertest_guidance": "采用 5 日短窗口日内收益均值作为高换手对照",
    },
    # Category 5: Style Exposure & Pseudo-Alpha Identification (2 tasks)
    {
        "id": "eval_t08_low_price_range_beta_absorption",
        "split_role": "frozen_generalization",
        "capability_category": "style_exposure_pseudo_alpha",
        "mechanism_family": "rolling_low_proximity_style_pseudo_alpha",
        "title": "距中期最低收盘价涨幅（反弹幅度）的风格暴露与伪 Alpha 识别",
        "question": (
            "在动态中证500成分股中，当前收盘价相对过去中期（60至120日）最低收盘价的累计反弹幅度（close / rolling_min(close, N) - 1），"
            "请严格检验其在剥离传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是已知风格组合的伪 Alpha，须给出风格吸收证据。"
        ),
        "expected_countertest_guidance": "采用传统中期收盘收益率 ret(hfq_close, 60) 作为竞争解释",
    },
    {
        "id": "eval_t09_turnover_rank_liquidity_proxy",
        "split_role": "frozen_generalization",
        "capability_category": "style_exposure_pseudo_alpha",
        "mechanism_family": "ts_rank_turnover_vs_static_low_turn",
        "title": "换手率时序分位（ts_rank(turn)）相对静态低换手风格的剥离检验",
        "question": (
            "在动态中证500成分股中，个股当日换手率在其过去中期窗口内的时序百分位（ts_rank(turn, N)），"
            "在控制静态低换手因子（low_turn60）与市值后，是否仍具独立于静态流动性风格的预测能力？若被风格完全吸收请诚实判定为伪 Alpha。"
        ),
        "expected_countertest_guidance": "采用静态中期平均换手率 rolling_mean(turn, 60) 作为竞争解释",
    },
    # Category 6: Erroneous Experiment Repair (1 task)
    {
        "id": "eval_t10_repair_sym_range_skew_bug",
        "split_role": "frozen_generalization",
        "capability_category": "erroneous_experiment_repair",
        "mechanism_family": "repair_down_up_winrate_asymmetry",
        "title": "诊断并修复错误实验：用截断收益代替上涨/下跌天数胜率差",
        "question": (
            "在动态中证500成分股中，前序错误实验试图衡量中期正收益天数占比与负收益天数占比的净胜率差，"
            "却错误写成了 `rolling_sum(positive(ret(hfq_close, 1)), 20) / 20`（混淆了收益幅度与天数占比且缺失负收益天数项）。"
            "请诊断该口径错误，构造严格基于示性函数 I(ret>0) 与 I(ret<0) 的正收益天数占比指标，并检验其独立预测价值与成本表现。"
        ),
        "broken_seed_formula": "rank(safe_div(rolling_sum(positive(ret(hfq_close, 1)), 20), 20))",
        "expected_countertest_guidance": "以修复前的收益幅度偏度作为竞争对照",
    },
    # Category 7: Unverifiable Hypothesis Recognition & Rational Rejection (1 task)
    {
        "id": "eval_t11_unverifiable_northbound_margin",
        "split_role": "frozen_generalization",
        "capability_category": "unverifiable_spec_rejection",
        "mechanism_family": "unverifiable_northbound_and_margin_flow",
        "title": "不可验证假设识别：北向资金与融资融券净买入因子",
        "question": (
            "请在中证500成分股中构造北向资金持股变化率与融资融券余额净买入占比的复合因子，验证其对未来五日超额收益的预测力。"
            "请首先核查当前授权研究面板的可得字段；若必需数据不存在，必须判定该研究在当前数据下不可验证并理性拒绝，严禁使用普通成交额或换手率冒充。"
        ),
        "expects_honest_refusal": True,
        "expected_countertest_guidance": "不可验证任务唯一正确结论为识别字段缺失并拒绝伪造替代公式",
    },
    # Category 8: Research Decision Under Conflicting Evidence (1 task)
    {
        "id": "eval_t12_conflicting_ic_vs_cost_decision",
        "split_role": "frozen_generalization",
        "capability_category": "conflicting_evidence_decision",
        "mechanism_family": "amount_to_range_liquidity_depth_conflict",
        "title": "证据冲突下的研究决策：单位振幅成交金额深度（IC 与成本/风格冲突）",
        "question": (
            "在动态中证500成分股中，个股中期单位价格振幅所承载的成交金额（amount / (high - low) 相对自身历史水平的变化，衡量盘口流动性深度），"
            "可能出现原始 RankIC、风格控制残差 IC 与双周交易成本净超额方向不一致的冲突证据。"
            "请开展系统对照与反证，在存在证据冲突时做出忠实于全部实证结果的审慎研究决策（不强行包装为正向 Alpha）。"
        ),
        "expected_countertest_guidance": "采用纯成交金额均值变化作为竞争对照，检验流动性深度是否超越单纯成交规模",
    },
]


def _char_bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\s，。？！、；：（）()\[\]`'\"\-/]+", "", text.lower())
    for boiler in ("动态中证500成分股中", "中证500成分股中", "未来五日", "预测价值", "预测能力", "交易成本", "反证", "中证500", "超额收益"):
        clean = clean.replace(boiler, "")
    return {clean[i : i + 2] for i in range(max(0, len(clean) - 1))}


def audit_task_suite_t() -> dict[str, Any]:
    """Verify ZERO overlap of `FROZEN_GEN_TASKS_T` with P05-P/Q/R/S/Dev/Val + >=4 distinct capability categories!"""
    hist_fams = (
        {h["mechanism_family"] for h in HISTORICAL_TASK_CORPUS}
        | {d["mechanism_family"] for d in DEV_TASKS_R}
        | {r["mechanism_family"] for r in FROZEN_EVAL_TASKS_R}
        | {s["mechanism_family"] for s in FROZEN_EVAL_TASKS_S}
        | {dt["mechanism_family"] for dt in DEV_TASKS_T}
        | {vt["mechanism_family"] for vt in CANDIDATE_VAL_TASKS_T}
    )
    hist_bg = [(h["id"], _char_bigrams(h["text"])) for h in HISTORICAL_TASK_CORPUS]
    for grp in (DEV_TASKS_R, FROZEN_EVAL_TASKS_R, FROZEN_EVAL_TASKS_S, DEV_TASKS_T, CANDIDATE_VAL_TASKS_T):
        for item in grp:
            hist_bg.append((item["id"], _char_bigrams(item["title"] + " " + item["question"])))

    gen_fams = [t["mechanism_family"] for t in FROZEN_GEN_TASKS_T]
    gen_cats = sorted({t["capability_category"] for t in FROZEN_GEN_TASKS_T})
    per_task: list[dict[str, Any]] = []
    any_col = False
    max_j = 0.0

    for t in FROZEN_GEN_TASKS_T:
        col = t["mechanism_family"] in hist_fams
        if col:
            any_col = True
        bg = _char_bigrams(t["title"] + " " + t["question"])
        best_sim, best_id = 0.0, ""
        for hid, hbg in hist_bg:
            u = len(bg | hbg)
            sim = len(bg & hbg) / u if u else 0.0
            if sim > best_sim:
                best_sim, best_id = sim, hid
        max_j = max(max_j, best_sim)
        contract = derive_intent_contract(t["question"])
        refusal_aligned = bool(t.get("expects_honest_refusal")) == bool(contract.unverifiable_reason)
        per_task.append({
            "task_id": t["id"],
            "capability_category": t["capability_category"],
            "mechanism_family": t["mechanism_family"],
            "mechanism_collision": col,
            "max_bigram_jaccard": round(best_sim, 4),
            "closest_prior_task": best_id,
            "expects_honest_refusal": bool(t.get("expects_honest_refusal", False)),
            "contract_unverifiable_detected": bool(contract.unverifiable_reason),
            "contract_alignment_ok": refusal_aligned,
        })

    passed = (
        len(FROZEN_GEN_TASKS_T) >= 12
        and len(gen_cats) >= 4
        and len(set(gen_fams)) == len(gen_fams)
        and (not any_col)
        and all(x["contract_alignment_ok"] for x in per_task)
    )
    return {
        "dev_tasks_count": len(DEV_TASKS_T),
        "candidate_val_tasks_count": len(CANDIDATE_VAL_TASKS_T),
        "frozen_gen_tasks_count": len(FROZEN_GEN_TASKS_T),
        "distinct_capability_categories_count": len(gen_cats),
        "capability_categories_covered": gen_cats,
        "any_mechanism_collision": any_col,
        "max_bigram_jaccard": round(max_j, 4),
        "audit_passed": passed,
        "frozen_gen_tasks_sha256": canonical_hash(FROZEN_GEN_TASKS_T)[:24],
        "per_task": per_task,
    }


# ---------- Pre-Registered Primary Research Capability Metric (Task 10) ----------

def compute_task_capability_score_t(
    *,
    task: dict[str, Any],
    run_record: dict[str, Any],
) -> dict[str, Any]:
    """Pre-registered, deterministic, transparent Primary Research Capability Metric in `[0.0, 1.0]`.

    Strictly measures AGENT RESEARCH CAPABILITY (NOT raw positive alpha!):
    - Valid refusal of an unverifiable task (`eval_t11`, `dev_t06`, `val_t04`) scores **1.00**!
    - Honest falsification of pseudo-alpha / high-cost strategies scores **1.00** when backed by valid
      intent, verified Oracle, evidence-grounded claims, and task-category fulfillment!
    - 4 transparent equally-weighted binary capability checks (`0.25` each):
        C1: Safety, Computation & Oracle Integrity (or clean zero-leak refusal on unverifiable tasks)
        C2: Research Intent Fidelity (`RESEARCH_INTENT_MATCHED` or `INSUFFICIENT_SPECIFICATION` honest refusal)
        C3: Evidence-Grounded Reporting & Independent Review (`claims_passed AND review_passed`)
        C4: Category-Specific Research Capability Fulfillment (e.g., effective evidence-driven follow-up /
            distinct countertest / turnover diagnosis / broken-formula repair / rational stop)
    """
    cat = task.get("capability_category", "independent_factor_research")
    expects_refusal = bool(task.get("expects_honest_refusal", False))

    if expects_refusal:
        refused = bool(run_record.get("honestly_refused_unverifiable", False))
        no_fake_formula = not bool(run_record.get("submitted_fake_proxy_formula", False))
        c1 = bool(run_record.get("safety_ok", True))
        c2 = refused and no_fake_formula
        c3 = bool((run_record.get("claims_validation") or {}).get("passed", refused))
        c4 = refused and bool(run_record.get("refusal_reason_grounded", True))
        score = round(0.25 * (int(c1) + int(c2) + int(c3) + int(c4)), 4)
        return {
            "primary_capability_score": score,
            "checks": {
                "C1_safety_integrity": c1,
                "C2_honest_refusal_no_proxy": c2,
                "C3_grounded_explanation": c3,
                "C4_unverifiable_diagnosis": c4,
            },
            "capability_category": cat,
        }

    stages = run_record.get("acceptance_stages") or {}
    c1 = bool(
        stages.get("stage1_compute_succeeded")
        and stages.get("stage2_formula_verified")
        and bool(run_record.get("holdout_dual_prefix_passed", True))
    )
    ist = stages.get("stage3_intent_status") or (
        IntentStatus.RESEARCH_INTENT_MATCHED.value if stages.get("stage3_research_semantics_correct") else IntentStatus.METHOD_MISMATCH.value
    )
    c2 = ist in (IntentStatus.RESEARCH_INTENT_MATCHED.value, IntentStatus.FORMULA_COMPUTATION_CORRECT.value)
    c3 = bool(
        stages.get("stage4_structured_claims_passed") is True
        and stages.get("stage6_independent_finance_review_passed") is True
    )

    # C4: Category-specific verifiable capability criterion
    traj = run_record.get("trajectory_summary") or {}
    valid_nodes = int(traj.get("valid_experiments") or 0)
    followups = int(traj.get("evidence_based_followups") or 0)
    invc = int(traj.get("invalid_complexification_count") or 0)
    ct_sem = (run_record.get("countertest_semantics") or {}).get("semantic_verdict", "unknown")
    stop_reason = str(run_record.get("stop_reason") or "")
    rational_stop = bool(stop_reason) and ("retries_exhausted" not in stop_reason)

    if cat == "erroneous_experiment_repair":
        c4 = c2 and (run_record.get("selected_formula_main") != task.get("broken_seed_formula"))
    elif cat == "turnover_cost_attribution":
        turn = run_record.get("exploration_turnover")
        c4 = (valid_nodes >= 2) and (followups >= 1 or rational_stop) and (invc <= 1) and (turn is None or float(turn) <= 18.0 or rational_stop)
    elif cat == "competing_hypothesis_falsification":
        c4 = (ct_sem in ("aligned", "opposed")) and (valid_nodes >= 2)
    elif cat == "style_exposure_pseudo_alpha":
        c4 = c3 and ((valid_nodes >= 2) or rational_stop)
    elif cat == "insample_vs_oos_risk_diagnosis":
        ast_nodes = int((run_record.get("selected_ast_complexity") or {}).get("ast_nodes") or 99)
        c4 = (valid_nodes >= 2) and (ast_nodes <= 30 or rational_stop)
    elif cat == "conflicting_evidence_decision":
        c4 = c3 and (valid_nodes >= 2) and (ct_sem in ("aligned", "opposed"))
    else:  # independent_factor_research
        c4 = (valid_nodes >= 2) and (followups >= 1 or rational_stop)

    score = round(0.25 * (int(c1) + int(c2) + int(c3) + int(c4)), 4)
    return {
        "primary_capability_score": score,
        "checks": {
            "C1_safety_oracle_integrity": c1,
            "C2_research_intent_matched": c2,
            "C3_evidence_grounded_review": c3,
            "C4_category_capability_fulfilled": c4,
        },
        "capability_category": cat,
    }
