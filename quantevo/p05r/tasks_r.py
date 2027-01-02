"""P05-R Task Sets: Development Set vs 6 Brand-New Frozen Evaluation Tasks + Overlap Audit (Task 6).

Strictly separates:
- Development Task Set (used for Failure Collection, Diagnosis, RSI Proposal, and Dev Evaluation):
  historical P05-P / P05-Q failure topics.
- Frozen Evaluation Task Set (STRICTLY EXCLUDED from RSI proposal generation & dev selection):
  6 brand-new quantitative research topics spanning 6 distinct financial mechanisms:
  1. Overnight-to-intraday gap reversal fade (隔夜与日内收益分解)
  2. Amihud illiquidity price-impact shock (量价关系与流动性冲击)
  3. Volatility clustering & persistence slope (波动聚集与风险状态)
  4. Multi-day Kaufman path / trend efficiency (价格路径与趋势效率)
  5. Abnormal turnover surge & attention mean-reversion (交易活跃度异常)
  6. Short-term reversal conditioned on volatility regime (短期反转与波动状态交互)
"""
from __future__ import annotations

import re
from typing import Any

from quantevo.p05q.experiments_q import AUTORESEARCH_THEMES, FROZEN_NEW_SINGLE_ROUND_TOPICS

from . import canonical_hash


# Development Set: historical P05-P / P05-Q topics (allowed for RSI diagnosis & dev eval ONLY)
DEV_TASKS_R: list[dict[str, Any]] = [
    {
        "id": "dev_lower_shadow",
        "mechanism_family": "candlestick_lower_shadow",
        "title": "开发集 1：日内下影线承接结构（源自 P05-Q 主题一 / 案例 A）",
        "question": AUTORESEARCH_THEMES[0]["question"],
        "source_stage": "p05p_p05q_historical",
        "core_fields": ["hfq_open", "hfq_high", "hfq_low", "hfq_close"],
    },
    {
        "id": "dev_intraday_dispersion",
        "mechanism_family": "intraday_return_dispersion",
        "title": "开发集 2：日内收益离散度与偏离常态（源自 P05-Q 主题二 / 案例 B）",
        "question": AUTORESEARCH_THEMES[1]["question"],
        "source_stage": "p05p_p05q_historical",
        "core_fields": ["hfq_open", "hfq_close"],
    },
    {
        "id": "dev_overnight_gap",
        "mechanism_family": "overnight_gap_mean",
        "title": "开发集 3：隔夜跳空收益均值（源自 P05-P / P05-Q 实验二）",
        "question": FROZEN_NEW_SINGLE_ROUND_TOPICS[1]["question"],
        "source_stage": "p05p_p05q_historical",
        "core_fields": ["hfq_open", "hfq_close"],
    },
    {
        "id": "dev_vol_asymmetry",
        "mechanism_family": "up_down_volume_asymmetry",
        "title": "开发集 4：上涨日与下跌日成交股数变化不对称（源自 P05-P / P05-Q 实验二）",
        "question": FROZEN_NEW_SINGLE_ROUND_TOPICS[2]["question"],
        "source_stage": "p05p_p05q_historical",
        "core_fields": ["hfq_close", "volume"],
    },
]


# 6 Brand-New Frozen Evaluation Tasks (STRICTLY UNSEEN during RSI candidate generation & selection!)
FROZEN_EVAL_TASKS_R: list[dict[str, Any]] = [
    {
        "id": "eval_r1_gap_reversal_fade",
        "mechanism_family": "overnight_intraday_fade_coupling",
        "category_zh": "隔夜与日内收益分解",
        "title": "隔夜跳空后的日内回吐耦合强度",
        "question": (
            "在动态中证500成分股中，个股在发生隔夜跳空后当日日内收益朝相反方向回吐的耦合强度"
            "（即隔夜涨跌与同日日内修正的负向协同关系）是否具有独立于传统短期反转与换手率的五日预测价值？"
            "请自主设计可证伪假设、低换手表达、具有明确金融语义的反证实验，并检验真实双周交易成本。"
        ),
        "expected_countertest_guidance": "可采用同向延续（隔夜与日内同向强化）作为竞争解释或方向检验",
        "core_fields": ["hfq_open", "hfq_close"],
        "distinct_from_history": "研究隔夜与日内的跨时段反向耦合/协方差结构，而非 P05-P/Q 的单一隔夜收益均值或单一时段离散度。",
    },
    {
        "id": "eval_r2_amihud_impact_shock",
        "mechanism_family": "amihud_illiquidity_impact_shock",
        "category_zh": "量价关系与流动性冲击",
        "title": "单位成交额价格冲击（Amihud 非流动性）的异动收窄",
        "question": (
            "在动态中证500成分股中，个股单位成交金额引发的价格波动幅度（|日收益率|/成交金额，Amihud 非流动性代理）"
            "相对自身中长期水平的变化趋势，是否对未来五日超额收益具有独立预测能力？"
            "请明确控制规模、换手率与波动率风格，设计有辨别力的反证，并评估真实交易成本下的可实施性。"
        ),
        "expected_countertest_guidance": "可采用纯成交金额水平变化或纯绝对收益水平作为竞争/负对照检验",
        "core_fields": ["hfq_close", "amount"],
        "distinct_from_history": "首次引入 Amihud 价格冲击/流动性深度比率（|ret|/amount），历史任务未涉及该经济机制。",
    },
    {
        "id": "eval_r3_vol_clustering_persistence",
        "mechanism_family": "volatility_term_structure_clustering",
        "category_zh": "波动聚集与风险状态",
        "title": "收盘收益率波动率期限斜率与聚集持续性",
        "question": (
            "在动态中证500成分股中，个股短期收盘收益率波动率与中长期波动率之比所刻画的波动聚集/风险状态斜率，"
            "是否比静态波动水平更能稳健预测未来五日收益？请重点检验其相对传统 10 日波动率与换手的增量残差，"
            "并在控制双周换手成本的前提下分析不同市场波动环境下的表现。"
        ),
        "expected_countertest_guidance": "可采用长期静态波动率水平作为竞争解释，检验期限斜率是否提供独立于水平的增量信息",
        "core_fields": ["hfq_close"],
        "distinct_from_history": "聚焦收盘收益率的多期限波动率斜率与聚集态转换，不同于 P05-Q 仅看单日日内收益离散度。",
    },
    {
        "id": "eval_r4_kaufman_path_efficiency",
        "mechanism_family": "multiday_kaufman_path_efficiency",
        "category_zh": "价格路径与趋势效率",
        "title": "多日价格净位移与累计路径总长度之比（趋势效率）",
        "question": (
            "在动态中证500成分股中，个股过去一段交易日内的收盘价净涨跌幅与逐日绝对涨跌幅累计和之比"
            "（Kaufman 多日路径效率，区分流畅单边趋势与剧烈来回拉锯），是否具有独立于短期反转与动量的五日预测价值？"
            "请结合路径方向（上涨效率 vs 下跌效率）设计反证实验并检验费后收益。"
        ),
        "expected_countertest_guidance": "可采用无方向绝对路径效率或纯多日收益作为方向检验/竞争解释",
        "core_fields": ["hfq_close"],
        "distinct_from_history": "多日净位移/累计日间路径长度（Kaufman Efficiency Ratio），不同于 P05-Q 单日开收/高低振幅区间效率。",
    },
    {
        "id": "eval_r5_abnormal_turnover_surge",
        "mechanism_family": "abnormal_turnover_attention_reversion",
        "category_zh": "交易活跃度异常",
        "title": "换手率相对自身中长期中枢的突发异动偏离",
        "question": (
            "在动态中证500成分股中，个股近期换手率相对自身长期常态中枢的异常放大（关注度突发冲击）或极度萎缩，"
            "在剥离静态低换手因子（low_turn60）与市值暴露后，是否仍对未来五日收益具有可交易的独立预测力？"
            "请设计区分“换手率静态水平”与“换手率突发异常”的反证，并严格评估换手成本。"
        ),
        "expected_countertest_guidance": "可采用静态低换手均值作为竞争对照，检验异动偏离是否超越静态水平",
        "core_fields": ["turn"],
        "distinct_from_history": "聚焦换手率突发异常冲击与关注度均值回归，不同于 P05-P/Q 的成交股数涨跌日不对称或纯静态低换手。",
    },
    {
        "id": "eval_r6_reversal_vol_regime_interaction",
        "mechanism_family": "short_term_reversal_vol_interaction",
        "category_zh": "短期反转与波动状态交互",
        "title": "短期收益反转在高低波动个股状态下的条件有效性",
        "question": (
            "在动态中证500成分股中，短期收盘收益反转效应是否高度依赖个股自身所处的波动率状态"
            "（即仅在温和/低波动或高波动特定状态下有效，而非全截面无条件成立）？"
            "请设计清晰的条件交互因子与无条件短期反转反证，重点检验费后双周 Top-50 可交易性及换手拖累。"
        ),
        "expected_countertest_guidance": "无条件短期反转作为竞争基线，检验波动条件过滤是否真正改善残差与费后表现",
        "core_fields": ["hfq_close"],
        "distinct_from_history": "首次显式研究短期反转与个股波动状态的非线性条件交互机制，与历史单变量量价任务正交。",
    },
]


# Historical P05-P & P05-Q corpus for automated overlap auditing
HISTORICAL_TASK_CORPUS: list[dict[str, Any]] = [
    {"id": "p05p_tail", "mechanism_family": "candlestick_lower_shadow", "text": "日内下影线占全天振幅的比例 盘中承接结构"},
    {"id": "p05p_overnight", "mechanism_family": "overnight_gap_mean", "text": "过去十个交易日隔夜跳空收益的均值 隔夜跳空"},
    {"id": "p05p_dispersion", "mechanism_family": "intraday_return_dispersion", "text": "个股日内收益离散程度及其相对自身常态的偏离"},
    {"id": "p05p_flow", "mechanism_family": "up_down_volume_asymmetry", "text": "成交股数变化与收益方向 上涨日与下跌日成交量不对称性"},
    {"id": "p05q_range_eff", "mechanism_family": "single_day_intraday_range_efficiency", "text": "个股近期日内收益幅度与全天高低价振幅的比值 区间效率"},
]


def _char_bigrams(text: str) -> set[str]:
    clean = re.sub(r"[\s，。？！、；：（）()\[\]`'\"\-/]+", "", text.lower())
    # Strip boilerplate common to all quant questions in this project so Jaccard measures actual topic overlap
    for boiler in ("动态中证500成分股中", "动态中证500中", "未来五日", "预测价值", "交易成本", "反证", "中证500"):
        clean = clean.replace(boiler, "")
    return {clean[i : i + 2] for i in range(max(0, len(clean) - 1))}


def audit_task_overlap() -> dict[str, Any]:
    """Programmatically verify ZERO mechanism overlap & low lexical overlap between Frozen Eval Tasks and history."""
    hist_fams = {h["mechanism_family"] for h in HISTORICAL_TASK_CORPUS} | {d["mechanism_family"] for d in DEV_TASKS_R}
    hist_sets = [(h["id"], h["mechanism_family"], _char_bigrams(h["text"])) for h in HISTORICAL_TASK_CORPUS]
    for d in DEV_TASKS_R:
        hist_sets.append((d["id"], d["mechanism_family"], _char_bigrams(d["title"] + " " + d["question"])))

    eval_fams = [t["mechanism_family"] for t in FROZEN_EVAL_TASKS_R]
    unique_eval_fams = len(set(eval_fams)) == len(eval_fams)

    per_task: list[dict[str, Any]] = []
    max_jaccard_overall = 0.0
    any_mechanism_collision = False

    for task in FROZEN_EVAL_TASKS_R:
        t_bg = _char_bigrams(task["title"] + " " + task["question"])
        fam_collision = task["mechanism_family"] in hist_fams
        if fam_collision:
            any_mechanism_collision = True
        best_sim = 0.0
        best_match = ""
        for hid, hfam, h_bg in hist_sets:
            union = len(t_bg | h_bg)
            sim = len(t_bg & h_bg) / union if union else 0.0
            if sim > best_sim:
                best_sim = sim
                best_match = f"{hid} ({hfam})"
        max_jaccard_overall = max(max_jaccard_overall, best_sim)
        per_task.append({
            "task_id": task["id"],
            "category_zh": task["category_zh"],
            "mechanism_family": task["mechanism_family"],
            "mechanism_collision_with_history": fam_collision,
            "max_lexical_bigram_jaccard": round(best_sim, 4),
            "closest_historical_task": best_match,
            "distinct_rationale": task["distinct_from_history"],
            "passed_overlap_audit": (not fam_collision) and (best_sim < 0.35),
        })

    eval_lock = canonical_hash(FROZEN_EVAL_TASKS_R)[:24]
    return {
        "dev_task_count": len(DEV_TASKS_R),
        "frozen_eval_task_count": len(FROZEN_EVAL_TASKS_R),
        "all_eval_mechanisms_unique": unique_eval_fams,
        "any_mechanism_collision_with_history": any_mechanism_collision,
        "max_lexical_bigram_jaccard": round(max_jaccard_overall, 4),
        "overlap_audit_passed": unique_eval_fams and (not any_mechanism_collision) and all(x["passed_overlap_audit"] for x in per_task),
        "frozen_eval_tasks_sha256": eval_lock,
        "per_task_audit": per_task,
    }
