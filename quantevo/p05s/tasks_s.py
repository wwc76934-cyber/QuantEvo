"""P05-S N=12 Truly Unseen Frozen Evaluation Tasks + Strict Overlap Audit vs P05-P, P05-Q, and P05-R.

Guarantees:
1. ZERO overlap with ANY previously holdout-opened task from P05-P, P05-Q, or P05-R (`eval_r1, r3, r4, r5, r6`).
2. `eval_s01_amihud_illiquidity_trend` restores the Amihud illiquidity topic whose holdout was NEVER opened
   in P05-R (it failed preflight before running Exploration), paired with 11 brand-new orthogonal mechanisms -> N=12!
3. At N=12 paired tasks, two-sided exact binomial sign tests can reach p < 0.05 (10/12 -> p=0.0386, 11/12 -> p=0.0063),
   overcoming P05-R's exploratory small-N (N=5/6) statistical ceiling.
4. Every task is 100% split-invariant on our real 2009–2025 CSI500 panel (`hfq_*`, `amount`, `volume`, `turn`, `industry_id`).
"""
from __future__ import annotations

import re
from typing import Any

from quantevo.p05r.tasks_r import DEV_TASKS_R, FROZEN_EVAL_TASKS_R, HISTORICAL_TASK_CORPUS

from . import canonical_hash
from .evaluator_s import required_primary_observables_s


FROZEN_EVAL_TASKS_S: list[dict[str, Any]] = [
    {
        "id": "eval_s01_amihud_illiquidity_trend",
        "mechanism_family": "amihud_illiquidity_trend",
        "category_zh": "流动性与价格冲击",
        "title": "Amihud 单位成交额价格冲击的相对变化趋势",
        "question": (
            "在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）"
            "相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？"
            "请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。"
        ),
        "expected_countertest_guidance": "可采用纯成交金额变化或纯绝对收益水平作为竞争解释/负对照",
        "expected_required_fields": ["amount"],
        "holdout_previously_opened": False,
        "note": "P05-R 中因 required(question) 误将控制换手率判为主式必含字段而从未进入探索/验证/留出，本阶段首次真实运行。",
    },
    {
        "id": "eval_s02_close_location_value_drift",
        "mechanism_family": "close_location_value_drift",
        "category_zh": "尾盘定价与收盘位置",
        "title": "收盘价在当日高低区间的相对位置（CLV）中期偏移",
        "question": (
            "在动态中证500成分股中，个股收盘价在当日最高价与最低价区间内的相对位置"
            "（Close Location Value = (2*close - high - low)/(high - low) 的中期均值或变化），"
            "是否反映尾盘资金承接或出货压力并对未来五日收益具有独立预测价值？请设计方向或竞争反证并检验换手与成本。"
        ),
        "expected_countertest_guidance": "可采用简单收盘收益率或纯高低振幅作为竞争解释",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s03_parkinson_vs_cc_vol_ratio",
        "mechanism_family": "intraday_range_vs_cc_vol_ratio",
        "category_zh": "波动结构分解",
        "title": "高低振幅波动与收盘对收盘波动率之比（日内噪声比）",
        "question": (
            "在动态中证500成分股中，个股基于最高价/最低价振幅衡量的日内波动幅度（log(high/low) 滚动均值）"
            "与传统收盘对收盘收益率标准差之比，是否刻画了日内无方向噪声摩擦并对未来五日收益具有独立于静态波动率的预测能力？"
            "请设计竞争反证并检验双周交易成本。"
        ),
        "expected_countertest_guidance": "可采用传统收盘波动率水平作为竞争解释",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s04_return_tail_asymmetry_skew",
        "mechanism_family": "return_tail_asymmetry_skew",
        "category_zh": "收益分布偏度与彩票效应",
        "title": "中期日收益率上行极值与下行极值的不对称偏度",
        "question": (
            "在动态中证500成分股中，个股过去一段交易日内最大单日涨幅与最大单日跌幅（或正收益幅度与负收益幅度均值）的不对称性"
            "（彩票型右偏偏好代理），在剥离传统短期反转与波动率风格后，是否对未来五日超额收益具有可交易的预测价值？"
            "请设计明确金融语义的反证并评估换手与成本。"
        ),
        "expected_countertest_guidance": "可采用对称极值之和（总极端幅度）作为竞争/负对照检验",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s05_volume_price_divergence_corr",
        "mechanism_family": "price_amount_change_divergence",
        "category_zh": "量价协同与背离",
        "title": "收盘收益率与成交金额变化的滚动量价相关性",
        "question": (
            "在动态中证500成分股中，个股日收盘收益率与当日成交金额变化率之间的中期滚动相关性"
            "（区分量价齐升/缩量下跌的协同结构与放量滞涨/缩量虚涨的背离结构），"
            "是否具有独立于反转、换手率与波动率的五日预测价值？请设计有辨别力的反证并评估双周成本。"
        ),
        "expected_countertest_guidance": "可采用收益率与原始成交金额水平相关性作为竞争检验",
        "expected_required_fields": ["amount"],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s06_high_price_proximity_anchoring",
        "mechanism_family": "rolling_high_anchoring_proximity",
        "category_zh": "行为锚定与阻力效应",
        "title": "当前收盘价距离中期阶段高点的相对接近度（高点锚定）",
        "question": (
            "在动态中证500成分股中，个股当前收盘价与其过去中期（如 60 至 120 个交易日）最高收盘价的比值"
            "（投资者高点锚定效应代理），在剥离传统动量与短期反转风格后，是否仍对未来五日超额收益具有独立预测能力？"
            "请设计距低点接近度等反证并评估双周交易成本。"
        ),
        "expected_countertest_guidance": "可采用距中期低点的相对位置作为竞争/方向反证",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s07_downside_semivolatility_share",
        "mechanism_family": "downside_semivolatility_share",
        "category_zh": "下行风险不对称",
        "title": "下跌日负收益振幅占总收益波动之比（下行风险份额）",
        "question": (
            "在动态中证500成分股中，个股过去一段交易日内下跌日负收益率绝对值累计（或下行半波动）占全部交易日绝对收益率累计之比，"
            "是否比无方向总波动率更能捕捉恐慌抛压与下行风险补偿？请明确控制传统 10 日波动率与短期反转，设计反证并评估费后表现。"
        ),
        "expected_countertest_guidance": "可采用上行正收益振幅占比作为方向检验或无方向总波动作为竞争解释",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s08_turnover_volatility_stability",
        "mechanism_family": "turnover_dispersion_stability",
        "category_zh": "交易活跃度稳定性",
        "title": "换手率自身的波动率与变异系数（筹码交易稳定性）",
        "question": (
            "在动态中证500成分股中，个股中期换手率的标准差与均值之比（换手率变异系数，衡量交易活跃度是否平稳而非脉冲式游资炒作），"
            "在剥离静态低换手因子（low_turn60）与市值后，是否对未来五日收益具有独立可交易预测价值？"
            "请设计静态换手均值作为竞争对照并检验真实成本。"
        ),
        "expected_countertest_guidance": "可采用静态低换手均值作为竞争解释，验证二阶稳定性是否超越一阶水平",
        "expected_required_fields": ["turn"],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s09_momentum_consistency_winrate",
        "mechanism_family": "frog_in_the_pan_momentum_consistency",
        "category_zh": "动量持续性与路径平滑",
        "title": "中期动量的正收益天数一致性（温水煮青蛙效应）",
        "question": (
            "在动态中证500成分股中，个股中期（如 20 至 60 日）累计涨跌幅结合日度正收益天数占比所刻画的“温水煮青蛙”式平滑连续上涨特征，"
            "与少数交易日暴涨驱动的跳跃式动量相比，是否具有更优的未来五日风险调整预测力？请设计反证并评估换手成本。"
        ),
        "expected_countertest_guidance": "可采用单纯累计涨幅或跳跃式极端单日涨幅作为竞争解释",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s10_open_excursion_asymmetry",
        "mechanism_family": "intraday_up_down_excursion_asymmetry",
        "category_zh": "盘中多空冲击失衡",
        "title": "开盘后向上冲高幅度与向下探底幅度的不对称比",
        "question": (
            "在动态中证500成分股中，个股盘中相对开盘价的最大向上冲高幅度 (high/open - 1) 与最大向下探底幅度 (1 - low/open) 之间的中期不对称差值，"
            "是否反映了盘中买盘/卖盘主动冲击的持续失衡并对未来五日收益具备独立预测力？请设计反证并检验双周换手成本。"
        ),
        "expected_countertest_guidance": "可采用无方向盘中总振幅 (high/low - 1) 作为竞争/负对照检验",
        "expected_required_fields": [],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s11_up_day_amount_inflow_share",
        "mechanism_family": "up_day_amount_inflow_share",
        "category_zh": "资金净流入结构",
        "title": "中期上涨日成交金额占总成交金额之比（主动资金流入代理）",
        "question": (
            "在动态中证500成分股中，个股过去一段交易日内收盘上涨日的成交金额总和占全部交易日成交金额总和之比"
            "（区分资金净流入累积与资金净流出派发），在剥离短期反转、换手率与市值暴露后，是否具有可交易的五日预测价值？"
            "请设计下跌日成交额占比或纯成交额增长作为反证并评估真实交易成本。"
        ),
        "expected_countertest_guidance": "可采用下跌日成交金额占比作为方向检验或纯等权上涨天数占比作为竞争检验",
        "expected_required_fields": ["amount"],
        "holdout_previously_opened": False,
    },
    {
        "id": "eval_s12_turnover_per_return_churn",
        "mechanism_family": "turnover_per_return_churn_friction",
        "category_zh": "筹码滞涨与换手弹性",
        "title": "高换手滞涨摩擦（单位绝对收益所消耗的换手率）",
        "question": (
            "在动态中证500成分股中，个股中期累计换手率与绝对价格变动幅度之比（衡量单位价格波动消耗了多少筹码换手，识别高换手滞涨派发 vs 低换手轻松推动），"
            "在控制静态换手率与波动率暴露后，是否对未来五日超额收益具有独立预测价值？请设计竞争反证并严格检验费后表现。"
        ),
        "expected_countertest_guidance": "可采用纯绝对收益率水平或纯换手率均值作为竞争解释",
        "expected_required_fields": ["turn"],
        "holdout_previously_opened": False,
    },
]


def _char_bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\s，。？！、；：（）()\[\]`'\"\-/]+", "", text.lower())
    for boiler in ("动态中证500成分股中", "动态中证500中", "未来五日", "预测价值", "预测能力", "交易成本", "反证", "中证500", "超额收益"):
        clean = clean.replace(boiler, "")
    return {clean[i : i + 2] for i in range(max(0, len(clean) - 1))}


def audit_task_overlap_s() -> dict[str, Any]:
    """Verify ZERO mechanism collision vs ALL P05-P, P05-Q, AND P05-R holdout-opened tasks + verify P0 Fix #1 bindings!"""
    # P05-R tasks that ALREADY opened holdout (eval_r2 never opened holdout, became eval_s01)
    p05r_opened = [t for t in FROZEN_EVAL_TASKS_R if t["id"] != "eval_r2_amihud_impact_shock"]
    hist_fams = (
        {h["mechanism_family"] for h in HISTORICAL_TASK_CORPUS}
        | {d["mechanism_family"] for d in DEV_TASKS_R}
        | {r["mechanism_family"] for r in p05r_opened}
    )
    hist_sets = [(h["id"], h["mechanism_family"], _char_bigrams(h["text"])) for h in HISTORICAL_TASK_CORPUS]
    for d in DEV_TASKS_R:
        hist_sets.append((d["id"], d["mechanism_family"], _char_bigrams(d["title"] + " " + d["question"])))
    for r in p05r_opened:
        hist_sets.append((r["id"], r["mechanism_family"], _char_bigrams(r["title"] + " " + r["question"])))

    eval_fams = [t["mechanism_family"] for t in FROZEN_EVAL_TASKS_S]
    unique_fams = len(set(eval_fams)) == len(eval_fams)

    per_task: list[dict[str, Any]] = []
    max_jaccard = 0.0
    any_collision = False
    all_req_match = True

    for task in FROZEN_EVAL_TASKS_S:
        t_bg = _char_bigrams(task["title"] + " " + task["question"])
        fam_col = task["mechanism_family"] in hist_fams
        if fam_col:
            any_collision = True
        best_sim = 0.0
        best_match = ""
        for hid, hfam, h_bg in hist_sets:
            u = len(t_bg | h_bg)
            sim = len(t_bg & h_bg) / u if u else 0.0
            if sim > best_sim:
                best_sim = sim
                best_match = f"{hid} ({hfam})"
        max_jaccard = max(max_jaccard, best_sim)

        obs_req = sorted(required_primary_observables_s(task["question"]))
        exp_req = sorted(task["expected_required_fields"])
        req_ok = obs_req == exp_req
        if not req_ok:
            all_req_match = False

        per_task.append({
            "task_id": task["id"],
            "category_zh": task["category_zh"],
            "mechanism_family": task["mechanism_family"],
            "mechanism_collision_with_opened_history": fam_col,
            "max_lexical_bigram_jaccard": round(best_sim, 4),
            "closest_opened_historical_task": best_match,
            "required_primary_observables_detected": obs_req,
            "expected_required_fields": exp_req,
            "preflight_binding_exact_match": req_ok,
            "passed_audit": (not fam_col) and (best_sim < 0.35) and req_ok,
        })

    return {
        "frozen_eval_task_count": len(FROZEN_EVAL_TASKS_S),
        "all_eval_mechanisms_unique": unique_fams,
        "any_mechanism_collision_with_opened_history": any_collision,
        "all_preflight_observable_bindings_exact": all_req_match,
        "max_lexical_bigram_jaccard": round(max_jaccard, 4),
        "overlap_audit_passed": unique_fams and (not any_collision) and all_req_match and all(x["passed_audit"] for x in per_task),
        "frozen_eval_tasks_sha256": canonical_hash(FROZEN_EVAL_TASKS_S)[:24],
        "per_task_audit": per_task,
    }
