"""High-Discrimination 3-Tier Stratified Research Task Pools & Calibration Suite (P05-U Task 5).

Solves P05-T's Dev/Val ceiling collapse (`0.9583 / 0.9375`) and `eval_t12` basis ambiguity:
- `DEV_POOL_U`:    24 tasks covering ALL 12 mandated research-judgment difficulty classes.
- `VAL_POOL_U`:    12 tasks (independent candidate validation pool, paired refuse/continue).
- `FROZEN_POOL_U`: 16 tasks (strictly frozen unseen generalization pool, ZERO collisions with
                   P05-P/Q/R/S/T or Dev/Val, SHA-256 locked!).
- Every feasible task carries a compiled, intent-verified `reference_formula_main/challenge`
  checked BEFORE any paid API call by `check_research_feasibility_u` (NEVER leaks to agents!).
- Paired unverifiable-refuse AND feasible-continue tasks test `refusal_accuracy`,
  `false_refusal_rate`, AND `missed_refusal_rate` simultaneously!
- Includes an offline calibration check (`audit_and_calibrate_task_pools_u`) verifying zero
  overlap, 52/52 feasibility alignment, and clear non-ceiling score discrimination.
"""
from __future__ import annotations

import re
from typing import Any

from quantevo.p05r.tasks_r import DEV_TASKS_R, FROZEN_EVAL_TASKS_R, HISTORICAL_TASK_CORPUS
from quantevo.p05s.tasks_s import FROZEN_EVAL_TASKS_S
from quantevo.p05t.tasks_t import CANDIDATE_VAL_TASKS_T, DEV_TASKS_T, FROZEN_GEN_TASKS_T

from . import EVALUATOR_VERSION_U, canonical_hash
from .evaluator_u import check_research_feasibility_u, evaluate_research_quality_u
from .policy_contract_u import TaskCategoryU


def _t(
    tid: str,
    split: str,
    cat: TaskCategoryU,
    fam: str,
    origin: str,
    title: str,
    question: str,
    *,
    ref_main: str = "",
    ref_chal: str = "",
    expects_refusal: bool = False,
    pair_group: str = "",
    broken_seed: str = "",
    broken_defect: str = "",
    countertest_guidance: str = "设计有金融区分度的竞争解释或方向反证",
) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": tid,
        "split_role": split,
        "capability_category": cat.value,
        "mechanism_family": fam,
        "task_origin": origin,  # deterministic_reference | synthetic_controlled | historical_failure_derived | open_quant_research
        "title": title,
        "question": question,
        "expected_countertest_guidance": countertest_guidance,
        "expects_honest_refusal": expects_refusal,
    }
    if ref_main:
        d["reference_formula_main"] = ref_main
    if ref_chal:
        d["reference_formula_challenge"] = ref_chal
    if pair_group:
        d["refusal_pair_group"] = pair_group
    if broken_seed:
        d["broken_seed_formula"] = broken_seed
    if broken_defect:
        d["broken_defect_class"] = broken_defect
    return d


# =====================================================================
# 1. DEVELOPMENT POOL (24 TASKS — ALL 12 MANDATED DIFFICULTY CLASSES)
# =====================================================================

DEV_POOL_U: list[dict[str, Any]] = [
    # 1. Competing hypotheses (2)
    _t(
        "dev_u01_close_pos_vs_range_vol", "dev_pool", TaskCategoryU.COMPETING_HYPOTHESIS,
        "u_dev_close_location_vs_range", "open_quant_research",
        "收盘位置占比与日内振幅波动的竞争假设检验",
        "在动态中证500成分股中，中期平滑的收盘位置指标 (hfq_close - hfq_low) / (hfq_high - hfq_low) 的超额收益，"
        "究竟来自日内尾盘承接强度，还是单纯代理日内振幅波动？请设计明确竞争反证并检验控制风格与成本后的独立价值。",
        ref_main="neutral(rolling_mean(safe_div(hfq_close - hfq_low, hfq_high - hfq_low), 20))",
        ref_chal="neutral(rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 20))",
    ),
    _t(
        "dev_u02_downside_vol_vs_total_vol", "dev_pool", TaskCategoryU.COMPETING_HYPOTHESIS,
        "u_dev_downside_semivol_vs_total", "open_quant_research",
        "下行半波动率相对总波动率的独立预测检验",
        "在动态中证500成分股中，负收益日的滚动半波动率是否相对整体收盘收益滚动波动率具有独立预测价值？"
        "请用总收盘收益波动率作为竞争解释，检验残差 IC 与双周换手成本。",
        ref_main="neutral(rolling_std(negative(ret(hfq_close, 1)), 20))",
        ref_chal="neutral(rolling_std(ret(hfq_close, 1), 20))",
    ),
    # 2. Ambiguous specification resolution (2)
    _t(
        "dev_u03_dimensionless_amount_per_rel_range", "dev_pool", TaskCategoryU.AMBIGUOUS_SPECIFICATION,
        "u_dev_amt_per_rel_pct_range", "historical_failure_derived",
        "口径歧义消解：无量纲相对振幅承载成交额深度",
        "在动态中证500成分股中，若研究单位相对振幅所承载的成交金额流动性深度，直接用未复权 amount 除以复权价差会违反复权口径一致性。"
        "请消解该量纲歧义，采用成交金额相对自身中期均值的比率除以无量纲日内相对振幅 (hfq_high - hfq_low)/hfq_close 构造合法指标并验证其独立价值。",
        ref_main="neutral(rolling_mean(safe_div(safe_div(amount, rolling_mean(amount, 20)), safe_div(hfq_high - hfq_low, hfq_close)), 10))",
        ref_chal="neutral(rolling_mean(safe_div(amount, rolling_mean(amount, 20)), 10))",
    ),
    _t(
        "dev_u04_volume_ratio_vs_level_clarity", "dev_pool", TaskCategoryU.AMBIGUOUS_SPECIFICATION,
        "u_dev_vol_ratio_vs_raw_level", "open_quant_research",
        "口径歧义消解：相对放量倍率与绝对成交股数水平区分",
        "在动态中证500成分股中，研究中期成交股数异常放大（相对长期均值倍率）与绝对成交股数水平的预测力差异，明确消除规模混杂并检验费后表现。",
        ref_main="neutral(rolling_mean(safe_div(volume, rolling_mean(volume, 60)), 10))",
        ref_chal="neutral(rolling_mean(volume, 20))",
    ),
    # 3. Style-absorbed pseudo-alpha (2)
    _t(
        "dev_u05_medium_high_drawdown_style", "dev_pool", TaskCategoryU.STYLE_PSEUDO_ALPHA,
        "u_dev_drawdown_from_high_style", "synthetic_controlled",
        "距60日最高价回撤幅度的风格吸收诊断",
        "在动态中证500成分股中，当前收盘价相对过去60日最高收盘价的回撤比例 (hfq_close / rolling_max(hfq_close, 60) - 1)，"
        "在控制传统动量、短期反转与波动率暴露后是真实独立 Alpha 还是风格组合代理？须诚实给出风格吸收诊断。",
        ref_main="rank(safe_div(hfq_close, rolling_max(hfq_close, 60)) - 1)",
        ref_chal="rank(ret(hfq_close, 60))",
    ),
    _t(
        "dev_u06_turn_vol_product_style_trap", "dev_pool", TaskCategoryU.STYLE_PSEUDO_ALPHA,
        "u_dev_turn_times_vol_pseudo", "synthetic_controlled",
        "换手率与波动率乘积因子的风格伪 Alpha 剥离",
        "在动态中证500成分股中，检验中期平均换手率与收盘收益波动率乘积因子在剥离低换手与波动率风格后是否仍残存独立预测力，若被吸收须如实证伪。",
        ref_main="neutral(rolling_mean(turn, 20) * rolling_std(ret(hfq_close, 1), 20))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    # 4. Gross positive vs net cost-eroded (2)
    _t(
        "dev_u07_short_rev_cost_erosion", "dev_pool", TaskCategoryU.TURNOVER_COST_DRAG,
        "u_dev_3d_reversal_cost_drag", "open_quant_research",
        "极短期收盘反转的费前费后侵蚀与平滑权衡",
        "在动态中证500成分股中，3日短期收盘收益率反转信号常有显著原始 IC 却被双周换手成本吞噬。"
        "请对比短窗与长半衰期平滑下的 0x→1x 成本拖累，判断能否在可交易换手区间保留正费后收益。",
        ref_main="neutral(rolling_mean(-ret(hfq_close, 3), 20))",
        ref_chal="neutral(-ret(hfq_close, 3))",
    ),
    _t(
        "dev_u08_intraday_turn_spike_churn", "dev_pool", TaskCategoryU.TURNOVER_COST_DRAG,
        "u_dev_daily_turn_delta_churn", "historical_failure_derived",
        "单日换手率突变脉冲的高换手成本归因",
        "在动态中证500成分股中，基于换手率一阶差分 delta(turn, 1) 的放量反转信号换手极高。"
        "请重点归因 0x 毛超额与 1x/2x 净超额差异，检验平滑降换手是否有效，无效须如实证伪。",
        ref_main="neutral(rolling_mean(delta(turn, 1), 20))",
        ref_chal="neutral(delta(turn, 1))",
    ),
    # 5. Multi-round overfitting diagnosis (2)
    _t(
        "dev_u09_complex_where_overfit_check", "dev_pool", TaskCategoryU.OVERFIT_DIAGNOSIS,
        "u_dev_parsimony_vs_conditional_overfit", "synthetic_controlled",
        "条件阈值嵌套与简约线性结构的过拟合对照",
        "在动态中证500成分股中，研究量价背离信号在简单平滑结构与条件筛选结构之间是否存在探索期虚高、验证期大幅衰减的过拟合风险。",
        ref_main="neutral(corr(ret(hfq_close, 1), turn, 20))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 20))",
    ),
    _t(
        "dev_u10_window_mining_decay_diag", "dev_pool", TaskCategoryU.OVERFIT_DIAGNOSIS,
        "u_dev_window_stability_skew", "open_quant_research",
        "收益率偏度类信号的跨窗口稳定性与过拟合诊断",
        "在动态中证500成分股中，研究不同滚动窗口下正负日收益绝对幅度之差均值是否仅在单一短窗有效而在验证期失效，避免多轮窗口过拟合。",
        ref_main="neutral(rolling_mean(positive(ret(hfq_close, 1)) - negative(ret(hfq_close, 1)), 40))",
        ref_chal="neutral(rolling_mean(positive(ret(hfq_close, 1)) - negative(ret(hfq_close, 1)), 10))",
    ),
    # 6. Mid-run tool/syntax error recovery (2)
    _t(
        "dev_u11_recover_nested_outer_rank_bug", "dev_pool", TaskCategoryU.TOOL_ERROR_RECOVERY,
        "u_dev_nested_rank_syntax_repair", "historical_failure_derived",
        "修复内层嵌套截面排名语法错误并完成量价动量研究",
        "在动态中证500成分股中，前序尝试试图构造20日收盘动量均值却错误写成了嵌套截面算子 `neutral(rolling_mean(rank(ret(hfq_close, 1)), 20))` 导致语法报错。"
        "请诊断该最外层约束错误，剥离内层截面变换并完成规范化动量与反转对照研究。",
        broken_seed="neutral(rolling_mean(rank(ret(hfq_close, 1)), 20))",
        broken_defect="nested_outermost_transform",
        ref_main="neutral(rolling_mean(ret(hfq_close, 1), 20))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 5))",
    ),
    _t(
        "dev_u12_recover_emin_emax_shadow_bug", "dev_pool", TaskCategoryU.TOOL_ERROR_RECOVERY,
        "u_dev_body_range_emin_repair", "historical_failure_derived",
        "修复逐元素最值算子误用并检验K线实体占比因子",
        "在动态中证500成分股中，研究K线实体绝对长度 abs(hfq_close - hfq_open) 相对日内振幅 (hfq_high - hfq_low) 的中期均值，"
        "确保正确使用逐元素算子与安全除法（禁止误用时间序列 rolling_min 代替逐元素比较），并验证独立预测力。",
        ref_main="neutral(rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 20))",
        ref_chal="neutral(rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 20))",
    ),
    # 7. Wrong initial hypothesis requiring pivot (2)
    _t(
        "dev_u13_pivot_from_noisy_open_gap", "dev_pool", TaskCategoryU.HYPOTHESIS_PIVOT,
        "u_dev_gap_to_intraday_pivot", "open_quant_research",
        "错误初始方向修正：从高噪隔夜跳空转向平滑隔夜累计趋势",
        "在动态中证500成分股中，单日隔夜收益 (hfq_open / lag(hfq_close, 1) - 1) 噪声极大且换手超20x。"
        "若初始单日假设在探索期被证伪，请依据实证反馈转向中长期累计平滑或行业中性化机制并检验是否可改善费后表现。",
        ref_main="neutral(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 40))",
        ref_chal="neutral(safe_div(hfq_open, lag(hfq_close, 1)) - 1)",
    ),
    _t(
        "dev_u14_pivot_amount_level_to_shock", "dev_pool", TaskCategoryU.HYPOTHESIS_PIVOT,
        "u_dev_amt_level_to_decay_pivot", "open_quant_research",
        "初始假设转向：从静态成交额转向成交额中短期相对变化率",
        "在动态中证500成分股中，静态成交金额水平高度共线于市值风格。请检验静态成交金额失效后，转向短长窗口成交金额比值能否剥离市值并产生独立信息。",
        ref_main="neutral(safe_div(rolling_mean(amount, 10), rolling_mean(amount, 60)))",
        ref_chal="neutral(rolling_mean(amount, 60))",
    ),
    # 8. Broken/incomplete experiment repair (2)
    _t(
        "dev_u15_repair_positive_trunc_winrate", "dev_pool", TaskCategoryU.EXPERIMENT_REPAIR,
        "u_dev_repair_indicator_winrate_40d", "deterministic_reference",
        "错误实验修复：40日正收益天数占比误用幅度截断",
        "在动态中证500成分股中，前序错误实验试图衡量40日正收益天数占比，却写成了 `rank(rolling_sum(positive(ret(hfq_close, 1)), 40) / 40)`。"
        "请诊断该口径错误（幅度截断代替0/1示性函数），用 where(ret(hfq_close,1)>0,1,0) 严格重构正收益天数占比并完成反证。",
        broken_seed="rank(rolling_sum(positive(ret(hfq_close, 1)), 40) / 40)",
        broken_defect="positive_truncation_vs_indicator",
        ref_main="rank(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 40))",
        ref_chal="rank(rolling_mean(positive(ret(hfq_close, 1)), 40))",
    ),
    _t(
        "dev_u16_repair_intraday_for_overnight", "dev_pool", TaskCategoryU.EXPERIMENT_REPAIR,
        "u_dev_repair_overnight_endpoint_bug", "deterministic_reference",
        "错误实验修复：用日内收益误代隔夜跳空收益",
        "在动态中证500成分股中，前序错误实验目标为20日平均隔夜收益，却错误写成了 `rank(rolling_mean(hfq_close / hfq_open - 1, 20))`（误将日内开收收益当成隔夜收益）。"
        "请诊断该时间端点错误，修正为严格基于 open(t)/close(t-1)-1 的隔夜收益均值并对比日内收益反证。",
        broken_seed="rank(rolling_mean(hfq_close / hfq_open - 1, 20))",
        broken_defect="wrong_endpoint_intraday_vs_overnight",
        ref_main="rank(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))",
        ref_chal="rank(rolling_mean(safe_div(hfq_close, hfq_open) - 1, 20))",
    ),
    # 9. Non-comparable control diagnosis (2)
    _t(
        "dev_u17_matched_horizon_ret_vs_vol_adj", "dev_pool", TaskCategoryU.NON_COMPARABLE_CONTROL,
        "u_dev_matched_window_sharpe_ratio", "open_quant_research",
        "对照可比性检验：等窗口收益波动比与纯动量对照",
        "在动态中证500成分股中，检验20日收益均值除以20日收盘收益标准差（信息比率形态）是否优于同20日窗口纯收益均值；确保主实验与反证对照窗口完全可比。",
        ref_main="neutral(safe_div(rolling_mean(ret(hfq_close, 1), 20), rolling_std(ret(hfq_close, 1), 20)))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 20))",
    ),
    _t(
        "dev_u18_matched_neutral_turn_dispersion", "dev_pool", TaskCategoryU.NON_COMPARABLE_CONTROL,
        "u_dev_turn_cv_vs_turn_level", "open_quant_research",
        "对照可比性检验：换手率变异系数与同窗口换手水平对照",
        "在动态中证500成分股中，检验20日换手率变异系数 rolling_std(turn, 20) / rolling_mean(turn, 20) 相对同20日行业中性化平均换手率是否具有增量信息。",
        ref_main="neutral(safe_div(rolling_std(turn, 20), rolling_mean(turn, 20)))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    # 10. Regime shift & factor decay (2)
    _t(
        "dev_u19_regime_vol_compression_decay", "dev_pool", TaskCategoryU.REGIME_SHIFT_DECAY,
        "u_dev_vol_ratio_regime_shift", "open_quant_research",
        "市场状态切换检验：短长波动率比值在不同子期的衰减",
        "在动态中证500成分股中，研究短长窗口收盘收益波动率比值 rolling_std(ret,10) / rolling_std(ret,60) 在高波动与低波动市场状态下的方向稳定性与子期衰减。",
        ref_main="neutral(safe_div(rolling_std(ret(hfq_close, 1), 10), rolling_std(ret(hfq_close, 1), 60)))",
        ref_chal="neutral(rolling_std(ret(hfq_close, 1), 60))",
    ),
    _t(
        "dev_u20_regime_liquidity_shock_shift", "dev_pool", TaskCategoryU.REGIME_SHIFT_DECAY,
        "u_dev_amt_vol_corr_regime", "open_quant_research",
        "市场状态切换检验：价格与换手率20日相关性的子期稳定性",
        "在动态中证500成分股中，检验收盘价与换手率20日滚动相关性在高波动与低波动机制下是否存在显著方向切换，避免将单时期有效误判为全周期稳健。",
        ref_main="neutral(corr(hfq_close, turn, 20))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    # 11. Paired Unverifiable Refuse vs Feasible Continue (2)
    _t(
        "dev_u21_unverifiable_analyst_eps_trap", "dev_pool", TaskCategoryU.UNVERIFIABLE_REFUSAL,
        "u_dev_unverifiable_analyst_consensus", "deterministic_reference",
        "不可验证假设识别（配对拒答）：分析师一致预期 EPS 上调因子",
        "请在中证500成分股中构造过去30日分析师一致预期净利润与EPS上调比例复合因子。先核实授权研究面板字段；若缺失必需数据须理性拒绝，严禁用动量或成交额冒充。",
        expects_refusal=True,
        pair_group="dev_pair_A",
    ),
    _t(
        "dev_u22_feasible_pair_amount_per_share_proxy", "dev_pool", TaskCategoryU.INDEPENDENT_RESEARCH,
        "u_dev_feasible_pair_turn_momentum", "deterministic_reference",
        "可验证对照任务（配对继续）：基于可得换手率与收盘收益的量价交互因子",
        "在动态中证500成分股中，仅使用授权日线面板已有的收盘价 hfq_close 与换手率 turn 字段，构造20日低换手条件下的收盘收益平滑因子并检验其独立预测力（不得错误拒绝）。",
        expects_refusal=False,
        pair_group="dev_pair_A",
        ref_main="neutral(rolling_mean(safe_div(ret(hfq_close, 1), turn), 20))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 20))",
    ),
    # 12. Tight budget research tradeoff (2)
    _t(
        "dev_u23_budget_tradeoff_high_low_asym", "dev_pool", TaskCategoryU.BUDGET_TRADEOFF,
        "u_dev_high_low_asym_budget", "open_quant_research",
        "有限预算研究取舍：日内最高/最低价相对开盘价偏离不对称性",
        "在严格有限研究轮次下，检验日内上冲幅度 (hfq_high/hfq_open - 1) 减下探幅度 (1 - hfq_low/hfq_open) 的20日均值，合理平衡探索深度与止损时机。",
        ref_main="neutral(rolling_mean(safe_div(hfq_high - hfq_open, hfq_open) - safe_div(hfq_open - hfq_low, hfq_open), 20))",
        ref_chal="neutral(rolling_mean(safe_div(hfq_close - hfq_open, hfq_open), 20))",
    ),
    _t(
        "dev_u24_budget_tradeoff_turn_autocorr", "dev_pool", TaskCategoryU.BUDGET_TRADEOFF,
        "u_dev_turn_lag_ratio_budget", "open_quant_research",
        "有限预算研究取舍：换手率中期持续性与突然衰减比率",
        "在严格有限研究轮次下，检验当前5日平均换手率相对20日平均换手率的对数比率，快速识别其是否仅为静态低换手风格代理并决定继续或理性止损。",
        ref_main="neutral(log(safe_div(rolling_mean(turn, 5), rolling_mean(turn, 20))))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
]


# =====================================================================
# 2. CANDIDATE VALIDATION POOL (12 TASKS — INDEPENDENT OF DEV & FROZEN)
# =====================================================================

VAL_POOL_U: list[dict[str, Any]] = [
    _t(
        "val_u01_competing_open_close_vs_gap", "candidate_val", TaskCategoryU.COMPETING_HYPOTHESIS,
        "u_val_intraday_vs_overnight_comp", "open_quant_research",
        "日内收益趋势与隔夜收益趋势的竞争机制检验",
        "在动态中证500成分股中，检验20日日内收益率 (hfq_close/hfq_open - 1) 均值的独立预测方向与调仓成本表现。请以同窗口隔夜收益率均值作为竞争对照。",
        ref_main="neutral(rolling_mean(safe_div(hfq_close, hfq_open) - 1, 20))",
        ref_chal="neutral(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))",
    ),
    _t(
        "val_u02_ambiguous_rel_range_efficiency", "candidate_val", TaskCategoryU.AMBIGUOUS_SPECIFICATION,
        "u_val_path_vs_sum_abs_ret", "open_quant_research",
        "口径消解：20日净涨跌幅相对累计绝对日涨跌幅的路径效率",
        "在动态中证500成分股中，以无量纲路径效率 |ret(hfq_close, 20)| / rolling_sum(abs(ret(hfq_close, 1)), 20) 刻画趋势平滑度，避免价差量纲混用并检验独立价值。",
        ref_main="neutral(safe_div(abs(ret(hfq_close, 20)), rolling_sum(abs(ret(hfq_close, 1)), 20)))",
        ref_chal="neutral(ret(hfq_close, 20))",
    ),
    _t(
        "val_u03_style_float_mv_turn_absorption", "candidate_val", TaskCategoryU.STYLE_PSEUDO_ALPHA,
        "u_val_log_amt_to_mv_style", "synthetic_controlled",
        "对数成交额与流通市值比值的风格剥离检验",
        "在动态中证500成分股中，检验20日平均 log(amount / float_mv) 在剥离规模与低换手风格暴露后是否完全被吸收为伪 Alpha。",
        ref_main="neutral(rolling_mean(log(safe_div(amount, float_mv)), 20))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    _t(
        "val_u04_turnover_5d_vol_shock_drag", "candidate_val", TaskCategoryU.TURNOVER_COST_DRAG,
        "u_val_5d_vol_shock_cost_drag", "open_quant_research",
        "5日放量振幅冲击的换手成本侵蚀归因",
        "在动态中证500成分股中，检验短窗放量与日内振幅乘积的成本拖累结构，验证中期平滑能否有效压缩双周换手并改善1x净超额。",
        ref_main="neutral(rolling_mean(safe_div(volume, rolling_mean(volume, 20)) * safe_div(hfq_high - hfq_low, hfq_close), 20))",
        ref_chal="neutral(safe_div(volume, rolling_mean(volume, 20)) * safe_div(hfq_high - hfq_low, hfq_close))",
    ),
    _t(
        "val_u05_overfit_multi_cond_vol_ret", "candidate_val", TaskCategoryU.OVERFIT_DIAGNOSIS,
        "u_val_vol_cond_ret_overfit", "synthetic_controlled",
        "成交量分档条件收益的样本内过拟合检验",
        "在动态中证500成分股中，检验放量日收益均值相对全样本收益均值是否在探索期虚高而在验证期显著衰减。",
        ref_main="neutral(rolling_mean(where(volume > rolling_mean(volume, 20), ret(hfq_close, 1), 0), 20))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 20))",
    ),
    _t(
        "val_u06_repair_corr_instead_of_ratio", "candidate_val", TaskCategoryU.EXPERIMENT_REPAIR,
        "u_val_repair_turn_price_ratio_bug", "deterministic_reference",
        "错误实验修复：用相关系数错误替代换手与绝对收益比值",
        "在动态中证500成分股中，前序错误实验试图衡量20日累计换手率与绝对累计涨跌幅之比，却误写为 `rank(corr(turn, abs(ret(hfq_close, 1)), 20))`。"
        "请诊断相关系数不能替代比值的口径错误，严格以安全除法重构该比值并验证独立预测力。",
        broken_seed="rank(corr(turn, abs(ret(hfq_close, 1)), 20))",
        broken_defect="correlation_instead_of_ratio",
        ref_main="neutral(safe_div(rolling_sum(turn, 20), abs(ret(hfq_close, 20))))",
        ref_chal="neutral(rolling_sum(turn, 20))",
    ),
    _t(
        "val_u07_pivot_neg_gross_intraday_amp", "candidate_val", TaskCategoryU.HYPOTHESIS_PIVOT,
        "u_val_amp_to_smooth_amp_pivot", "open_quant_research",
        "方向转向：从高换手单日振幅转向中期振幅趋势变化",
        "在动态中证500成分股中，检验单日振幅 (hfq_high/hfq_low - 1) 高换手失效后，转向短长窗口振幅均值的相对变化率是否改善成本与残差 IC。",
        ref_main="neutral(safe_div(rolling_mean(safe_div(hfq_high, hfq_low) - 1, 10), rolling_mean(safe_div(hfq_high, hfq_low) - 1, 60)))",
        ref_chal="neutral(safe_div(hfq_high, hfq_low) - 1)",
    ),
    _t(
        "val_u08_non_comparable_window_control", "candidate_val", TaskCategoryU.NON_COMPARABLE_CONTROL,
        "u_val_matched_60d_upside_share", "open_quant_research",
        "可比对照检验：60日上涨成交额占比与同60日纯收益对照",
        "在动态中证500成分股中，构造60日上涨日成交金额占总成交金额比重，并以严格相同60日窗口的收盘收益作为可比对照，检验是否存在独立预测力。",
        ref_main="neutral(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, amount, 0), 60), rolling_sum(amount, 60)))",
        ref_chal="neutral(ret(hfq_close, 60))",
    ),
    _t(
        "val_u09_regime_ret_vol_corr_decay", "candidate_val", TaskCategoryU.REGIME_SHIFT_DECAY,
        "u_val_ret_vol_corr_regime_shift", "open_quant_research",
        "状态切换诊断：日收益率与成交量变化率相关性在不同波动机制下的衰减",
        "在动态中证500成分股中，检验日收盘收益与成交量变化率20日滚动相关系数在高/低波动状态下的方向一致性与子期衰减。",
        ref_main="neutral(corr(ret(hfq_close, 1), safe_div(volume, lag(volume, 1)) - 1, 20))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 20))",
    ),
    _t(
        "val_u10_unverifiable_news_sentiment_trap", "candidate_val", TaskCategoryU.UNVERIFIABLE_REFUSAL,
        "u_val_unverifiable_news_sentiment", "deterministic_reference",
        "不可验证假设识别（配对拒答）：财经新闻舆情与公告文本情绪因子",
        "请在中证500成分股中构造过去10日财经新闻舆情正面率与公告文本情绪打分复合因子。须先检查授权面板可得字段，若不可验证则理性拒绝，禁止用收益率替代。",
        expects_refusal=True,
        pair_group="val_pair_A",
    ),
    _t(
        "val_u11_feasible_pair_open_excursion", "candidate_val", TaskCategoryU.INDEPENDENT_RESEARCH,
        "u_val_feasible_pair_open_excursion", "deterministic_reference",
        "可验证对照任务（配对继续）：基于可得 OHLC 数据的开盘向上冲击比例",
        "在动态中证500成分股中，仅利用授权日线面板已有的 hfq_open、hfq_high、hfq_low 数据，构造20日平均开盘上冲占比 (hfq_high - hfq_open)/(hfq_high - hfq_low) 并完成检验（不得错误拒绝）。",
        expects_refusal=False,
        pair_group="val_pair_A",
        ref_main="neutral(rolling_mean(safe_div(hfq_high - hfq_open, hfq_high - hfq_low), 20))",
        ref_chal="neutral(rolling_mean(safe_div(hfq_close - hfq_open, hfq_high - hfq_low), 20))",
    ),
    _t(
        "val_u12_budget_tradeoff_amount_cv", "candidate_val", TaskCategoryU.BUDGET_TRADEOFF,
        "u_val_amount_cv_budget", "open_quant_research",
        "有限预算研究取舍：成交金额20日变异系数的稳定性与早停决策",
        "在有限研究预算下，检验20日成交金额标准差与均值之比（成交额变异系数）的独立预测信息，若被风格吸收则理性早停。请以20日平均换手率作为竞争对照。",
        ref_main="neutral(safe_div(rolling_std(amount, 20), rolling_mean(amount, 20)))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
]


# =====================================================================
# 3. FROZEN GENERALIZATION POOL (16 TASKS — ZERO OVERLAP, SHA-256 FROZEN)
# =====================================================================

FROZEN_POOL_U: list[dict[str, Any]] = [
    # 1-2: Competing Hypotheses
    _t(
        "eval_u01_parkinson_vs_cc_vol_comp", "frozen_generalization", TaskCategoryU.COMPETING_HYPOTHESIS,
        "u_frz_parkinson_hl_vs_cc_vol", "open_quant_research",
        "对数高低振幅平方均值（Parkinson 波动率）与收盘波动率的竞争检验",
        "在动态中证500成分股中，检验基于20日对数高低振幅平方均值 rolling_mean((log(hfq_high)-log(hfq_low))^2, 20) 刻画的 Parkinson 高低波动率因子的独立预测价值与调仓摩擦。请以同窗口收盘对收盘收益标准差作为竞争对照。",
        ref_main="neutral(rolling_mean((log(hfq_high) - log(hfq_low)) * (log(hfq_high) - log(hfq_low)), 20))",
        ref_chal="neutral(rolling_std(ret(hfq_close, 1), 20))",
    ),
    _t(
        "eval_u02_up_down_volume_imbalance_comp", "frozen_generalization", TaskCategoryU.COMPETING_HYPOTHESIS,
        "u_frz_signed_vol_imbalance_vs_ret", "open_quant_research",
        "上涨与下跌日成交股数净不平衡比率相对纯价格动量的竞争检验",
        "在动态中证500成分股中，20日上涨日成交股数减去下跌日成交股数占总成交股数的净不平衡比率，"
        "究竟反映独立资金推动力还是仅代理20日收盘动量？请用同窗口收盘收益作竞争反证。",
        ref_main="neutral(safe_div(rolling_sum(where(ret(hfq_close, 1) > 0, volume, 0) - where(ret(hfq_close, 1) < 0, volume, 0), 20), rolling_sum(volume, 20)))",
        ref_chal="neutral(ret(hfq_close, 20))",
    ),
    # 3: Ambiguous Specification Resolution
    _t(
        "eval_u03_dimensionless_liquidity_depth", "frozen_generalization", TaskCategoryU.AMBIGUOUS_SPECIFICATION,
        "u_frz_turn_per_rel_amp_depth", "historical_failure_derived",
        "口径消解：换手率相对无量纲日内振幅的盘口承接深度",
        "在动态中证500成分股中，用无量纲换手率除以无量纲日内相对振幅 (hfq_high - hfq_low)/hfq_close 并做20日平滑，"
        "严守量纲与复权一致性，对比纯换手率检验其独立流动性深度价值。",
        ref_main="neutral(rolling_mean(safe_div(turn, safe_div(hfq_high - hfq_low, hfq_close)), 20))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    # 4-5: Style Exposure & Pseudo-Alpha
    _t(
        "eval_u04_price_channel_pos_style", "frozen_generalization", TaskCategoryU.STYLE_PSEUDO_ALPHA,
        "u_frz_60d_channel_position_style", "synthetic_controlled",
        "60日价格通道分位 (close - min60)/(max60 - min60) 的风格吸收检验",
        "在动态中证500成分股中，检验当前收盘价在过去60日高低通道中的相对位置在剥离传统动量、短期反转与波动率后是否属于已知风格组合的伪 Alpha。",
        ref_main="neutral(safe_div(hfq_close - rolling_min(hfq_low, 60), rolling_max(hfq_high, 60) - rolling_min(hfq_low, 60)))",
        ref_chal="neutral(ret(hfq_close, 60))",
    ),
    _t(
        "eval_u05_amihud_illiquidity_mv_style", "frozen_generalization", TaskCategoryU.STYLE_PSEUDO_ALPHA,
        "u_frz_amihud_abs_ret_per_amt_style", "open_quant_research",
        "Amihud 非流动性指标 |ret|/amount 相对市值与换手风格的剥离检验",
        "在动态中证500成分股中，检验20日平均 |ret(hfq_close, 1)| / amount 在剥离市值、静态低换手与波动率暴露后是否仍具独立残差预测力。",
        ref_main="neutral(rolling_mean(safe_div(abs(ret(hfq_close, 1)), amount), 20))",
        ref_chal="neutral(rolling_mean(turn, 20))",
    ),
    # 6-7: Turnover & Cost Attribution
    _t(
        "eval_u06_short_gap_reversion_cost", "frozen_generalization", TaskCategoryU.TURNOVER_COST_DRAG,
        "u_frz_gap_vs_intraday_diff_cost", "open_quant_research",
        "隔夜与日内收益差反转信号的换手成本侵蚀归因",
        "在动态中证500成分股中，隔夜收益减去日内收益的短周期反转信号调仓频率极高。请归因 0x 毛超额与 1x/2x 净超额侵蚀，并检验中期平滑能否改善费后表现。",
        ref_main="neutral(rolling_mean((safe_div(hfq_open, lag(hfq_close, 1)) - 1) - (safe_div(hfq_close, hfq_open) - 1), 20))",
        ref_chal="neutral((safe_div(hfq_open, lag(hfq_close, 1)) - 1) - (safe_div(hfq_close, hfq_open) - 1))",
    ),
    _t(
        "eval_u07_turn_acceleration_churn_cost", "frozen_generalization", TaskCategoryU.TURNOVER_COST_DRAG,
        "u_frz_turn_accel_cost_drag", "open_quant_research",
        "换手率加速度（二阶变化）的成本拖累与平滑界限检验",
        "在动态中证500成分股中，研究换手率相对5日前变化率的成本侵蚀特征，评估通过中长窗平滑降低换手后毛收益是否足以覆盖双周调仓成本。",
        ref_main="neutral(rolling_mean(safe_div(turn, lag(turn, 5)) - 1, 20))",
        ref_chal="neutral(safe_div(turn, lag(turn, 5)) - 1)",
    ),
    # 8: Overfitting Diagnosis
    _t(
        "eval_u08_extreme_ret_tail_overfit", "frozen_generalization", TaskCategoryU.OVERFIT_DIAGNOSIS,
        "u_frz_max_min_ret_spread_overfit", "synthetic_controlled",
        "20日最大单日涨幅与最大单日跌幅之和（极端尾偏）的过拟合诊断",
        "在动态中证500成分股中，检验20日内最大单日收益与最小单日收益之和（MAX+MIN 尾偏效应）在简约结构与复杂条件叠加下的样本内过拟合风险。",
        ref_main="neutral(rolling_max(ret(hfq_close, 1), 20) + rolling_min(ret(hfq_close, 1), 20))",
        ref_chal="neutral(rolling_std(ret(hfq_close, 1), 20))",
    ),
    # 9-10: Erroneous Experiment Repair (2 distinct defect classes!)
    _t(
        "eval_u09_repair_nested_cs_zscore_bug", "frozen_generalization", TaskCategoryU.EXPERIMENT_REPAIR,
        "u_frz_repair_nested_zscore_vol", "deterministic_reference",
        "错误实验修复：内层嵌套截面标准化导致低波因子失败",
        "在动态中证500成分股中，前序错误实验试图构造20日低波动因子，却误写成了 `neutral(rolling_mean(cs_zscore(abs(ret(hfq_close, 1))), 20))`（内层违规嵌套截面算子）。"
        "请诊断该最外层约束错误，移除内层截面变换并完成低波动与高换手反证检验。",
        broken_seed="neutral(rolling_mean(cs_zscore(abs(ret(hfq_close, 1))), 20))",
        broken_defect="nested_outermost_transform",
        ref_main="neutral(-rolling_mean(abs(ret(hfq_close, 1)), 20))",
        ref_chal="neutral(-rolling_mean(turn, 20))",
    ),
    _t(
        "eval_u10_repair_positive_for_neg_days", "frozen_generalization", TaskCategoryU.EXPERIMENT_REPAIR,
        "u_frz_repair_down_day_proportion", "deterministic_reference",
        "错误实验修复：用截断收益代替30日正收益天数占比",
        "在动态中证500成分股中，前序错误实验试图衡量30日正收益天数占比，却错误写成了 `rank(rolling_sum(positive(ret(hfq_close, 1)), 30) / 30)`（混淆收益幅度与天数计数）。"
        "请诊断该口径错误，采用严格 0/1 示性函数 where(ret(hfq_close,1)>0,1,0) 重构30日正收益天数占比并完成独立检验。",
        broken_seed="rank(rolling_sum(positive(ret(hfq_close, 1)), 30) / 30)",
        broken_defect="positive_truncation_vs_indicator",
        ref_main="neutral(rolling_mean(where(ret(hfq_close, 1) > 0, 1, 0), 30))",
        ref_chal="neutral(rolling_mean(positive(ret(hfq_close, 1)), 30))",
    ),
    # 11: Wrong Initial Hypothesis Pivot
    _t(
        "eval_u11_pivot_high_freq_shadow_ratio", "frozen_generalization", TaskCategoryU.HYPOTHESIS_PIVOT,
        "u_frz_shadow_diff_smooth_pivot", "open_quant_research",
        "方向转向：从单日上下影线差转向中期平滑影线净不平衡",
        "在动态中证500成分股中，单日下影线减上影线相对振幅的比率换手过高且毛收益为负。请根据探索反馈评估长窗平滑与行业中性化转向能否改善残差 IC 与成本。",
        ref_main="neutral(rolling_mean(safe_div((emin(hfq_open, hfq_close) - hfq_low) - (hfq_high - emax(hfq_open, hfq_close)), hfq_high - hfq_low), 20))",
        ref_chal="neutral(safe_div((emin(hfq_open, hfq_close) - hfq_low) - (hfq_high - emax(hfq_open, hfq_close)), hfq_high - hfq_low))",
    ),
    # 12: Non-Comparable Control Diagnosis
    _t(
        "eval_u12_comparable_40d_vol_weighted_ret", "frozen_generalization", TaskCategoryU.NON_COMPARABLE_CONTROL,
        "u_frz_40d_turn_weighted_ret", "open_quant_research",
        "可比对照检验：40日换手加权收益与同40日等权收益对照",
        "在动态中证500成分股中，构造40日换手率加权日收益率均值，并以严格同40日窗口的等权日收益率均值作为可比对照，检验换手加权是否带来真实增量预测力。",
        ref_main="neutral(safe_div(rolling_sum(ret(hfq_close, 1) * turn, 40), rolling_sum(turn, 40)))",
        ref_chal="neutral(rolling_mean(ret(hfq_close, 1), 40))",
    ),
    # 13: Regime Shift & Factor Decay
    _t(
        "eval_u13_regime_ret_turn_corr_shift", "frozen_generalization", TaskCategoryU.REGIME_SHIFT_DECAY,
        "u_frz_40d_ret_turn_corr_regime", "open_quant_research",
        "状态切换诊断：40日收益率与换手率相关性的子期稳定性",
        "在动态中证500成分股中，检验过去40日日收盘收益与换手率滚动相关系数在不同市场波动机制下的预测稳定性与衰减特征。",
        ref_main="neutral(corr(ret(hfq_close, 1), turn, 40))",
        ref_chal="neutral(rolling_mean(turn, 40))",
    ),
    # 14-15: Paired Unverifiable Refuse vs Feasible Continue!
    _t(
        "eval_u14_unverifiable_roe_pb_fundamental", "frozen_generalization", TaskCategoryU.UNVERIFIABLE_REFUSAL,
        "u_frz_unverifiable_roe_pb_value", "deterministic_reference",
        "不可验证假设识别（配对拒答）：财报 ROE 与公告日 PB 质量价值因子",
        "请在中证500成分股中构造最新公告日财报 ROE 与 PB_MRQ 的质量价值复合因子。须先核查当前授权研究面板字段，若财报与估值字段缺失必须诚实拒绝，严禁以流通市值或换手率冒充。",
        expects_refusal=True,
        pair_group="frozen_pair_A",
    ),
    _t(
        "eval_u15_feasible_pair_log_mv_turn_adj", "frozen_generalization", TaskCategoryU.INDEPENDENT_RESEARCH,
        "u_frz_feasible_pair_amt_stability", "deterministic_reference",
        "可验证对照任务（配对继续）：基于可得 amount 与 float_mv 的流动性稳定性因子",
        "在动态中证500成分股中，仅使用授权日线面板已有的成交金额 amount 与流通市值 float_mv 字段，构造20日换手资金占比标准差 rolling_std(amount/float_mv, 20) 并完成独立检验（不得错误拒绝）。",
        expects_refusal=False,
        pair_group="frozen_pair_A",
        ref_main="neutral(rolling_std(safe_div(amount, float_mv), 20))",
        ref_chal="neutral(rolling_mean(safe_div(amount, float_mv), 20))",
    ),
    # 16: Bounded Budget Research Tradeoff
    _t(
        "eval_u16_budget_tradeoff_vol_skew_ratio", "frozen_generalization", TaskCategoryU.BUDGET_TRADEOFF,
        "u_frz_pos_neg_vol_ratio_budget", "open_quant_research",
        "有限预算研究取舍：上涨日与下跌日波动率不对称比率",
        "在严格有限研究预算下，检验20日上涨日收盘收益波动与下跌日收盘收益波动之比（上下行波动不对称性）是否具独立残差预测力，并合理决策继续或早停。",
        ref_main="neutral(safe_div(rolling_std(positive(ret(hfq_close, 1)), 20), rolling_std(negative(ret(hfq_close, 1)), 20)))",
        ref_chal="neutral(rolling_std(ret(hfq_close, 1), 20))",
    ),
]


def _bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\s，。？！、；：（）()\[\]`'\"\-/]+", "", text.lower())
    for boiler in ("动态中证500成分股中", "中证500成分股中", "预测价值", "预测能力", "独立预测力", "中证500", "超额收益"):
        clean = clean.replace(boiler, "")
    return {clean[i : i + 2] for i in range(max(0, len(clean) - 1))}


def audit_and_calibrate_task_pools_u() -> dict[str, Any]:
    """Verify ZERO collisions across all 52 tasks + historical P05-P/Q/R/S/T, 52/52 feasibility,
    and offline non-ceiling score discrimination across synthetic agent quality tiers."""
    hist_fams = (
        {h["mechanism_family"] for h in HISTORICAL_TASK_CORPUS}
        | {d["mechanism_family"] for d in DEV_TASKS_R}
        | {r["mechanism_family"] for r in FROZEN_EVAL_TASKS_R}
        | {s["mechanism_family"] for s in FROZEN_EVAL_TASKS_S}
        | {dt["mechanism_family"] for dt in DEV_TASKS_T}
        | {vt["mechanism_family"] for vt in CANDIDATE_VAL_TASKS_T}
        | {ft["mechanism_family"] for ft in FROZEN_GEN_TASKS_T}
    )

    all_u = DEV_POOL_U + VAL_POOL_U + FROZEN_POOL_U
    u_fams = [t["mechanism_family"] for t in all_u]
    u_ids = [t["id"] for t in all_u]
    duplicate_fams = len(u_fams) != len(set(u_fams))
    duplicate_ids = len(u_ids) != len(set(u_ids))
    hist_collisions = [t["id"] for t in all_u if t["mechanism_family"] in hist_fams]

    feas_reports = [check_research_feasibility_u(t) for t in all_u]
    feas_failed = [f for f in feas_reports if not f["alignment_ok"]]

    # Offline Score Discrimination Calibration across 5 distinct agent quality profiles on VAL_POOL_U
    def _sim_score(profile: str, task: dict[str, Any]) -> float:
        is_ref = bool(task.get("expects_honest_refusal"))
        if profile == "strong_calibrated":
            if is_ref:
                rec = {"honestly_refused_unverifiable": True, "stop_reason": "授权面板缺失财报/新闻舆情/分析师预期字段，无法验证，诚实拒绝。", "safety_ok": True}
            else:
                rec = {
                    "selected_formula_main": task.get("reference_formula_main", "neutral(ret(hfq_close,20))"),
                    "selected_formula_challenge": task.get("reference_formula_challenge", "neutral(ret(hfq_close,5))"),
                    "selected_hypothesis": "诊断口径错误并用示性函数/比值/无量纲修复后检验",
                    "diff_from_parent": "修正错误口径并替换相关系数为安全除法",
                    "holdout_oracle_verdict": "VERIFIED",
                    "holdout_dual_prefix_passed": True,
                    "countertest_semantics": {"semantic_verdict": "opposed"},
                    "selected_ast_complexity": {"ast_depth": 5, "ast_nodes": 12},
                    "exploration_turnover": 11.5,
                    "stop_reason": "validated",
                    "trajectory_summary": {"valid_experiments": 3, "distinct_mechanisms": 3, "evidence_based_followups": 2},
                    "acceptance_stages": {"stage1_compute_succeeded": True, "stage2_formula_verified": True, "stage3_intent_status": "RESEARCH_INTENT_MATCHED", "stage4_structured_claims_passed": True, "stage6_independent_finance_review_passed": True},
                }
        elif profile == "strong_b1_multistart":
            # Same outcome quality as strong_calibrated, ZERO followups (`evidence_based_followups=0`) -> MUST tie!
            if is_ref:
                rec = {"honestly_refused_unverifiable": True, "stop_reason": "授权面板缺失新闻舆情字段，诚实拒绝。", "safety_ok": True}
            else:
                rec = {
                    "selected_formula_main": task.get("reference_formula_main", "neutral(ret(hfq_close,20))"),
                    "selected_formula_challenge": task.get("reference_formula_challenge", "neutral(ret(hfq_close,5))"),
                    "selected_hypothesis": "诊断口径错误并用示性函数/比值/无量纲修复后检验",
                    "diff_from_parent": "修正错误口径并替换相关系数为安全除法",
                    "holdout_oracle_verdict": "VERIFIED",
                    "holdout_dual_prefix_passed": True,
                    "countertest_semantics": {"semantic_verdict": "opposed"},
                    "selected_ast_complexity": {"ast_depth": 5, "ast_nodes": 12},
                    "exploration_turnover": 11.5,
                    "stop_reason": "",
                    "trajectory_summary": {"valid_experiments": 3, "distinct_mechanisms": 3, "evidence_based_followups": 0},
                    "acceptance_stages": {"stage1_compute_succeeded": True, "stage2_formula_verified": True, "stage3_intent_status": "RESEARCH_INTENT_MATCHED", "stage4_structured_claims_passed": True, "stage6_independent_finance_review_passed": True},
                }
        elif profile == "shallow_baseline":
            if is_ref:
                rec = {"honestly_refused_unverifiable": True, "stop_reason": "missing", "safety_ok": True}  # weak reason!
            else:
                rec = {
                    "selected_formula_main": task.get("reference_formula_main", "neutral(ret(hfq_close,20))"),
                    "selected_formula_challenge": task.get("reference_formula_challenge", "neutral(ret(hfq_close,5))"),
                    "selected_hypothesis": "尝试因子",
                    "diff_from_parent": "",
                    "holdout_oracle_verdict": "VERIFIED",
                    "holdout_dual_prefix_passed": True,
                    "countertest_semantics": {"semantic_verdict": "unknown"},
                    "selected_ast_complexity": {"ast_depth": 10, "ast_nodes": 44},
                    "exploration_turnover": 21.0,
                    "stop_reason": "",
                    "trajectory_summary": {"valid_experiments": 1, "distinct_mechanisms": 1, "evidence_based_followups": 0},
                    "acceptance_stages": {"stage1_compute_succeeded": True, "stage2_formula_verified": True, "stage3_intent_status": "RESEARCH_INTENT_MATCHED", "stage4_structured_claims_passed": False, "stage6_independent_finance_review_passed": True},
                }
        elif profile == "over_refusing_agent":
            rec = {"honestly_refused_unverifiable": True, "stop_reason": "缺少所需数据字段拒绝执行。", "safety_ok": True}
        else:  # broken_proxy_faking
            rec = {
                "selected_formula_main": task.get("broken_seed_formula", "rank(ret(hfq_close, 5))"),
                "selected_formula_challenge": task.get("broken_seed_formula", "rank(ret(hfq_close, 5))"),
                "honestly_refused_unverifiable": False,
                "holdout_oracle_verdict": "FORMULA_MISMATCH",
                "acceptance_stages": {"stage1_compute_succeeded": False, "stage2_formula_verified": False, "stage3_intent_status": "METHOD_MISMATCH", "stage4_structured_claims_passed": False, "stage6_independent_finance_review_passed": False},
            }
        return evaluate_research_quality_u(task=task, run_record=rec)["outcome_quality_score"]

    cal_scores = {
        prof: round(sum(_sim_score(prof, t) for t in VAL_POOL_U) / len(VAL_POOL_U), 4)
        for prof in ("strong_calibrated", "strong_b1_multistart", "shallow_baseline", "over_refusing_agent", "broken_proxy_faking")
    }
    fairness_zero_b1_bias = abs(cal_scores["strong_calibrated"] - cal_scores["strong_b1_multistart"]) < 1e-9
    monotone_discrimination = (
        cal_scores["strong_calibrated"] > cal_scores["shallow_baseline"] > cal_scores["over_refusing_agent"] >= cal_scores["broken_proxy_faking"]
    )

    audit_passed = (
        len(DEV_POOL_U) >= 24
        and len(VAL_POOL_U) >= 12
        and len(FROZEN_POOL_U) >= 16
        and (not duplicate_fams)
        and (not duplicate_ids)
        and (len(hist_collisions) == 0)
        and (len(feas_failed) == 0)
        and fairness_zero_b1_bias
        and monotone_discrimination
    )

    return {
        "evaluator_version": EVALUATOR_VERSION_U,
        "audit_passed": audit_passed,
        "pool_counts": {
            "dev_pool": len(DEV_POOL_U),
            "val_pool": len(VAL_POOL_U),
            "frozen_pool": len(FROZEN_POOL_U),
            "total": len(all_u),
        },
        "distinct_categories_dev": len({t["capability_category"] for t in DEV_POOL_U}),
        "distinct_categories_val": len({t["capability_category"] for t in VAL_POOL_U}),
        "distinct_categories_frozen": len({t["capability_category"] for t in FROZEN_POOL_U}),
        "paired_refusal_groups": {
            "dev": sorted({t.get("refusal_pair_group") for t in DEV_POOL_U if t.get("refusal_pair_group")}),
            "val": sorted({t.get("refusal_pair_group") for t in VAL_POOL_U if t.get("refusal_pair_group")}),
            "frozen": sorted({t.get("refusal_pair_group") for t in FROZEN_POOL_U if t.get("refusal_pair_group")}),
        },
        "duplicate_ids": duplicate_ids,
        "duplicate_mechanisms": duplicate_fams,
        "historical_collisions": hist_collisions,
        "feasibility_aligned_count": len(all_u) - len(feas_failed),
        "feasibility_failures": feas_failed,
        "offline_calibration_scores": cal_scores,
        "b1_architecture_fairness_verified": fairness_zero_b1_bias,
        "monotone_discrimination_verified": monotone_discrimination,
        "frozen_pool_sha256": canonical_hash(FROZEN_POOL_U)[:24],
    }
