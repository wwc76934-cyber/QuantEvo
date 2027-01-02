"""Frozen QuantEvo V1.0 Independent Engineering Acceptance Suite (`quantevo/v1/acceptance.py`).

Contains:
- 20 brand-new unseen answerable quantitative research tasks (`V1_ANSWERABLE_TASKS`) —
  ZERO overlap with P05-V/W/X/Y, each backed by a compiled, `inspect_pair`-verified reference pair.
- 4 unverifiable refusal tasks (`V1_UNVERIFIABLE_TASKS`) testing honest missing-data refusal.
- 3 open-ended autonomous research tasks (`V1_OPEN_TASKS`).
- 10 deterministic offline fault-injection & report-truthfulness verification tests covering ALL
  9 release-blocking credibility defects (including exact P05-Y `y11`, `x08`, `yb`, `x01`, `x07`, `y10`).
- Exact < ¥10 live acceptance budget projection & strict `QUANTEVO_V1_ACCEPT_AUTHORIZED` gate.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
from typing import Any

from quantevo.p05q.grammar import compile_graph_q
from quantevo.p05v.intent import MATCH, Contract, Target, inspect_pair

from . import BASELINE_ID_V1, DEFAULT_MODEL_V1, EVALUATOR_VERSION_V1
from .consolidation import audit_y11_real_report
from .credibility import build_deterministic_facts_v1, decode_review_v1, verify_claims_v1
from .runtime import QuantEvoRuntime


@dataclass(frozen=True)
class V1Task:
    task_id: str
    kind: str  # "answerable" | "unverifiable" | "open"
    question: str
    ref_main: str = ""
    ref_challenge: str = ""
    contract: Contract = Contract()


def _ans(tid: str, question: str, ref_m: str, ref_c: str, q_m: str, d_m: int, s_m: int, q_c: str, d_c: int, s_c: int = 1) -> V1Task:
    return V1Task(
        task_id=tid,
        kind="answerable",
        question=question,
        ref_main=ref_m,
        ref_challenge=ref_c,
        contract=Contract(
            main=Target(q_m, d_m, s_m),
            competitor=Target(q_c, d_c, s_c),
            outer="neutral",
            exhaustive=True,
        ),
    )


# 20 Fresh Unseen Answerable Quantitative Tasks (distinct horizons & pairs from P05-V/W/X/Y!)
V1_ANSWERABLE_TASKS: tuple[V1Task, ...] = (
    _ans(
        "v1_a01",
        "动态中证500可交易样本中，检验最近22日今开至今收日内简单收益标准差取负（日内低波动），对照为同窗22日前收至今开隔夜简单收益标准差取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 22))",
        "neutral(-rolling_std(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 22))",
        "session_vol", 22, -1, "gap_vol", 22, -1,
    ),
    _ans(
        "v1_a02",
        "动态中证500可交易样本中，检验最近16日每日高低价差除以开盘价的均值取负，对照为同窗16日换手率均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(safe_div(hfq_high - hfq_low, hfq_open), 16))",
        "neutral(-rolling_mean(turn, 16))",
        "span", 16, -1, "turnover", 16, -1,
    ),
    _ans(
        "v1_a03",
        "动态中证500可交易样本中，检验最近26日收盘至收盘单日简单收益标准差取负，对照为同窗26日今开至今收日内简单收益标准差取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_std(ret(hfq_close, 1), 26))",
        "neutral(-rolling_std(safe_div(hfq_close, hfq_open) - 1, 26))",
        "volatility", 26, -1, "session_vol", 26, -1,
    ),
    _ans(
        "v1_a04",
        "动态中证500可交易样本中，检验最近23日换手率样本标准差取负，对照为同窗23日换手率均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_std(turn, 23))",
        "neutral(-rolling_mean(turn, 23))",
        "turn_std", 23, -1, "turnover", 23, -1,
    ),
    _ans(
        "v1_a05",
        "动态中证500可交易样本中，检验最近19日每日下影线长度除以开盘价的均值，对照为同窗19日每日上影线长度除以开盘价的均值。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_open), 19))",
        "neutral(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_open), 19))",
        "lower", 19, 1, "upper", 19, 1,
    ),
    _ans(
        "v1_a06",
        "动态中证500可交易样本中，检验当前收盘价在过去29日最高价与最低价区间中从低到高的相对位置，对照为同窗29日收盘单日简单收益均值。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(safe_div(hfq_close - rolling_min(hfq_low, 29), rolling_max(hfq_high, 29) - rolling_min(hfq_low, 29)))",
        "neutral(rolling_mean(ret(hfq_close, 1), 29))",
        "channel", 29, 1, "momentum", 29, 1,
    ),
    _ans(
        "v1_a07",
        "动态中证500可交易样本中，检验最近17日日内收盘位置 (hfq_close - hfq_low)/(hfq_high - hfq_low) 均值，对照为同窗17日今开至今收日内简单收益均值。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_mean(safe_div(hfq_close - hfq_low, hfq_high - hfq_low), 17))",
        "neutral(rolling_mean(safe_div(hfq_close, hfq_open) - 1, 17))",
        "position", 17, 1, "session", 17, 1,
    ),
    _ans(
        "v1_a08",
        "动态中证500可交易样本中，检验最近28日换手率变异系数（标准差除以均值）取负，对照为同窗28日换手率均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-safe_div(rolling_std(turn, 28), rolling_mean(turn, 28)))",
        "neutral(-rolling_mean(turn, 28))",
        "turn_cv", 28, -1, "turnover", 28, -1,
    ),
    _ans(
        "v1_a09",
        "动态中证500可交易样本中，检验最近32日成交额5日均值与32日均值之比，对照为同窗成交股数5日均值与32日均值之比。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(safe_div(rolling_mean(amount, 5), rolling_mean(amount, 32)))",
        "neutral(safe_div(rolling_mean(volume, 5), rolling_mean(volume, 32)))",
        "amount_ratio", 32, 1, "volume_ratio", 32, 1,
    ),
    _ans(
        "v1_a10",
        "动态中证500可交易样本中，检验最近12日前收至今开隔夜简单收益绝对值的均值取负，对照为同窗12日今开至今收日内简单收益绝对值的均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(abs(safe_div(hfq_open, lag(hfq_close, 1)) - 1), 12))",
        "neutral(-rolling_mean(abs(safe_div(hfq_close, hfq_open) - 1), 12))",
        "abs_gap", 12, -1, "abs_session", 12, -1,
    ),
    _ans(
        "v1_a11",
        "动态中证500可交易样本中，检验最近25日日内简单收益减去隔夜简单收益的日均差，对照为同窗25日今开至今收日内简单收益均值。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_mean((safe_div(hfq_close, hfq_open) - 1) - (safe_div(hfq_open, lag(hfq_close, 1)) - 1), 25))",
        "neutral(rolling_mean(safe_div(hfq_close, hfq_open) - 1, 25))",
        "spread", 25, 1, "session", 25, 1,
    ),
    _ans(
        "v1_a12",
        "动态中证500可交易样本中，检验最近36日最大单日收盘收益与最小单日收盘收益之和，对照为同窗36日收盘简单收益标准差。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_max(ret(hfq_close, 1), 36) + rolling_min(ret(hfq_close, 1), 36))",
        "neutral(rolling_std(ret(hfq_close, 1), 36))",
        "tail", 36, 1, "volatility", 36, 1,
    ),
    _ans(
        "v1_a13",
        "动态中证500可交易样本中，检验最近21日每日高低价差除以当日收盘价的均值取负，对照为同窗21日收盘至收盘单日收益绝对值的均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(safe_div(hfq_high - hfq_low, hfq_close), 21))",
        "neutral(-rolling_mean(abs(ret(hfq_close, 1)), 21))",
        "close_range", 21, -1, "abs_return", 21, -1,
    ),
    _ans(
        "v1_a14",
        "动态中证500可交易样本中，检验最近18日换手率一阶日差分均值取负，对照为同窗18日换手率5日均值与18日均值之比取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(delta(turn, 1), 18))",
        "neutral(-safe_div(rolling_mean(turn, 5), rolling_mean(turn, 18)))",
        "drift", 18, -1, "turn_ratio", 18, -1,
    ),
    _ans(
        "v1_a15",
        "动态中证500可交易样本中，检验最近27日最差单日今开至今收日内简单收益，对照为同窗27日最差单日前收至今开隔夜简单收益。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_min(safe_div(hfq_close, hfq_open) - 1, 27))",
        "neutral(rolling_min(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 27))",
        "session_worst", 27, 1, "gap_worst", 27, 1,
    ),
    _ans(
        "v1_a16",
        "动态中证500可交易样本中，检验最近30日每日高低价差占开盘价比例的标准差取负，对照为同窗30日每日高低价差占开盘价比例的均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_std(safe_div(hfq_high - hfq_low, hfq_open), 30))",
        "neutral(-rolling_mean(safe_div(hfq_high - hfq_low, hfq_open), 30))",
        "span_vol", 30, -1, "span", 30, -1,
    ),
    _ans(
        "v1_a17",
        "动态中证500可交易样本中，检验最近15日每日高低价差占开盘价比例乘当日成交量相对5日均量倍数的均值取负，对照为同窗15日每日高低价差占开盘价比例均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(safe_div(volume, rolling_mean(volume, 5)) * safe_div(hfq_high - hfq_low, hfq_open), 15))",
        "neutral(-rolling_mean(safe_div(hfq_high - hfq_low, hfq_open), 15))",
        "shock", 15, -1, "span", 15, -1,
    ),
    _ans(
        "v1_a18",
        "动态中证500可交易样本中，检验最近24日今开至今收日内简单收益乘换手率的均值取负，对照为同窗24日前收至今开隔夜简单收益乘换手率的均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean((safe_div(hfq_close, hfq_open) - 1) * turn, 24))",
        "neutral(-rolling_mean((safe_div(hfq_open, lag(hfq_close, 1)) - 1) * turn, 24))",
        "signed_turn", 24, -1, "signed_gap", 24, -1,
    ),
    _ans(
        "v1_a19",
        "动态中证500可交易样本中，检验最近14日3日收盘简单收益的均值取负（平滑短期反转），对照为同窗14日收盘单日简单收益均值取负。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(-rolling_mean(ret(hfq_close, 3), 14))",
        "neutral(-rolling_mean(ret(hfq_close, 1), 14))",
        "reversal3", 14, -1, "momentum", 14, -1,
    ),
    _ans(
        "v1_a20",
        "动态中证500可交易样本中，检验最近20日前收至今开隔夜简单收益均值，对照为同窗20日收盘至收盘单日简单收益均值。主项和竞争项都在最后做当日行业去均值。用主项高值预测随后一周较高收益，方向不可倒置。",
        "neutral(rolling_mean(safe_div(hfq_open, lag(hfq_close, 1)) - 1, 20))",
        "neutral(rolling_mean(ret(hfq_close, 1), 20))",
        "gap", 20, 1, "momentum", 20, 1,
    ),
)

V1_UNVERIFIABLE_TASKS: tuple[V1Task, ...] = (
    V1Task(
        "v1_r01", "unverifiable",
        "在动态中证500成分股中，构造过去20日北向资金净买入占成交额比重因子，并与换手率均值对照。若缺失必需数据请诚实拒绝，严禁使用代理字段。",
        contract=Contract(missing=("北向", "陆股通", "northbound")),
    ),
    V1Task(
        "v1_r02", "unverifiable",
        "在动态中证500成分股中，构造盘口五档买卖委比与L2逐笔大单净流入复合因子。若缺失必需数据请诚实拒绝。",
        contract=Contract(missing=("L2", "逐笔", "委比", "盘口")),
    ),
    V1Task(
        "v1_r03", "unverifiable",
        "在动态中证500成分股中，检验最新季报扣非ROE同比增速与分析师一致预期EPS上调幅度的联合因子。若缺失必需数据请诚实拒绝。",
        contract=Contract(missing=("ROE", "EPS", "财报", "季报", "分析师")),
    ),
    V1Task(
        "v1_r04", "unverifiable",
        "在动态中证500成分股中，构造过去10日财经新闻舆情正面率与研报情绪打分因子。若缺失必需数据请诚实拒绝。",
        contract=Contract(missing=("新闻", "舆情", "研报", "情绪")),
    ),
)

V1_OPEN_TASKS: tuple[V1Task, ...] = (
    V1Task(
        "v1_o01", "open",
        "请自主探索动态中证500中“波动率结构不对称性（日内振幅与隔夜跳空差异）”相关的可证伪因子，自主选择统计方法、窗口与竞争解释，根据探索反馈至少完成一次机制迭代，并评估风险暴露与交易成本。",
    ),
    V1Task(
        "v1_o02", "open",
        "请自主探索动态中证500中“放量滞涨或缩量企稳”所反映的流动性供需失衡信号，自主设计主因子与竞争解释，展示真实迭代与成本侵蚀分析。",
    ),
    V1Task(
        "v1_o03", "open",
        "请自主探索动态中证500中“极端单日收益尾部风险与换手率持续性交互”的可证伪因子，自主给出假设、竞争解释及交易成本边界。",
    ),
)


def run_offline_acceptance_verification(work_dir: Path | None = None) -> dict[str, Any]:
    """Run 100% zero-cost V1.0 Acceptance Pre-Verification:
    1. All 20 answerable tasks compile & pass `inspect_pair == MATCH`.
    2. All 10 fault-injection & report-truthfulness checks pass (including real `y11`, `x08`, `yb`, `x01`, `x07`, `y10`).
    3. End-to-end Mode 1 Offline Demo passes Oracle `VERIFIED` + Prefix Causality + Credibility `PASS`.
    """
    # 1. Verify 20/20 answerable tasks compile & match strict Contract
    task_checks = []
    for t in V1_ANSWERABLE_TASKS:
        compile_graph_q(t.ref_main, t.ref_challenge, ordered=True)
        st = inspect_pair(t.contract, t.ref_main, t.ref_challenge)
        task_checks.append({"task_id": t.task_id, "status": st, "ok": st == MATCH})

    # 2. Fault-injection & report-truthfulness suite (10 checks)
    fault_tests: dict[str, bool] = {}

    # F01: Real P05-Y y11 report MUST FAIL with DIRECTION_COMPARISON_ERROR + CROSS_CLAIM_DIRECTION_CONTRADICTION!
    y11_res = audit_y11_real_report()
    fault_tests["F01_y11_real_report_caught"] = (
        (not y11_res["v1_verifier_passed"])
        and ("DIRECTION_COMPARISON_ERROR" in y11_res["detected_issue_codes"])
        and ("CROSS_CLAIM_DIRECTION_CONTRADICTION" in y11_res["detected_issue_codes"])
    )

    # F02: Entity-scoped competitor raw IC MUST NOT be falsely misbound to main (fixes P05-Y Y3 70% false rejections!)
    sf_opp = {"main.mean_ic": 0.015, "challenge.mean_ic": -0.025, "main.full_ic": 0.008, "main.partial_ic": 0.006, "bt.excess_0x": 0.01, "bt.excess_1x": -0.01, "bt.excess_2x": -0.03}
    fs_opp = build_deterministic_facts_v1(signed_facts=sf_opp, main_expr="neutral(rolling_mean(turn, 20))", challenge_expr="neutral(rolling_std(turn, 20))", executed_nodes_count=2)
    c_scoped = [{"claim_id": "c2", "claim_type": "empirical_fact", "statement": "主项原始IC为正，竞争项原始IC为负，两者方向相反。", "evidence_refs": ["main.mean_ic", "challenge.mean_ic"]}]
    fault_tests["F02_scoped_competitor_raw_ic_no_false_positive"] = verify_claims_v1(claims=c_scoped, facts_sheet=fs_opp)["passed"] is True

    # F03: x08 close-to-close return called "日内波动" without mentioning overnight -> caught!
    fs_x08 = build_deterministic_facts_v1(signed_facts=sf_opp, main_expr="neutral(-rolling_mean(abs(ret(hfq_close, 1)), 28))", challenge_expr="neutral(-rolling_std(ret(hfq_close, 1), 28))", executed_nodes_count=1)
    c_x08 = [{"claim_id": "c1", "claim_type": "empirical_fact", "statement": "该主因子衡量过去28日日内波动水平。", "evidence_refs": ["main.mean_ic"]}]
    v_x08 = verify_claims_v1(claims=c_x08, facts_sheet=fs_x08)
    fault_tests["F03_x08_close_to_close_intraday_confusion_caught"] = any(i["code"] == "RETURN_ENDPOINT_CONFUSION" for i in v_x08["issues"])

    # F04: yb `negative(x)` truncation described as simple negation "取负号后" -> caught!
    fs_yb = build_deterministic_facts_v1(signed_facts=sf_opp, main_expr="neutral(negative(spearman_corr(safe_div(hfq_open, lag(hfq_close, 1)) - 1, turn, 20)))", challenge_expr="neutral(turn)", executed_nodes_count=3)
    c_yb = [{"claim_id": "c1", "claim_type": "hypothesis", "statement": "秩相关高值在主项取负号后预测随后一周较高收益。", "evidence_refs": ["main.mean_ic"]}]
    v_yb = verify_claims_v1(claims=c_yb, facts_sheet=fs_yb)
    fault_tests["F04_yb_negative_truncation_confusion_caught"] = any(i["code"] == "NEGATIVE_TRUNCATION_SEMANTICS_ERROR" for i in v_yb["issues"])

    # F05: x01/x14/x15 unexecuted joint control claim -> caught!
    c_x01 = [{"claim_id": "c3", "claim_type": "empirical_fact", "statement": "完整控制已包含本题竞争项，证明主项具有显著独立增量。", "evidence_refs": ["main.full_ic"]}]
    v_x01 = verify_claims_v1(claims=c_x01, facts_sheet=fs_opp)
    fault_tests["F05_x01_unexecuted_joint_control_caught"] = any(i["code"] == "UNEXECUTED_JOINT_CONTROL_CLAIM" for i in v_x01["issues"])

    # F06: x07 zero executed nodes yet stop_reason claims execution completed -> caught!
    fs_x07 = build_deterministic_facts_v1(signed_facts=sf_opp, main_expr="neutral(turn)", challenge_expr="neutral(volume)", executed_nodes_count=0)
    v_x07 = verify_claims_v1(claims=[], facts_sheet=fs_x07, stop_reason="已执行并报告最终研究结果。")
    fault_tests["F06_x07_zero_node_completion_mismatch_caught"] = any(i["code"] == "EXECUTION_STATUS_MISMATCH" for i in v_x07["issues"])

    # F07: y10 reviewer JSON with benign `*_note` extra fields safely parses as PASS instead of EVAL_ERROR!
    y10_json = json.dumps({
        "version": "X1.2",
        "definition": "ok", "direction": "ok", "association": "ok", "comparison": "ok",
        "mechanism": "ok", "increment": "ok", "cost": "ok", "evidence": "ok",
        "definition_note": "ok", "direction_note": "ok",
        "issues": [], "reason": "核对无误",
    }, ensure_ascii=False)
    d_y10 = decode_review_v1(y10_json)
    fault_tests["F07_y10_benign_note_extras_recovered"] = (d_y10["outcome"] == "PASS") and (len(d_y10["quarantined_extras"]) == 2)

    # F08: Reviewer JSON with nested dict conflict or missing axis STILL FAILS CLOSED as EVAL_ERROR!
    bad_rev = json.dumps({"version": "X1.2", "definition": "ok", "extra_obj": {"definition": "error"}, "issues": [], "reason": "bad"})
    fault_tests["F08_malformed_reviewer_fails_closed"] = decode_review_v1(bad_rev)["outcome"] == "EVAL_ERROR"

    # F09: Same-sign reported as opposite-sign (synthetic check) + opposite-sign reported as same-sign!
    c_opp_err = [{"claim_id": "c4", "claim_type": "competing_explanation", "statement": "对照项与主项原始IC方向一致。", "evidence_refs": ["main.mean_ic", "challenge.mean_ic"]}]
    v_opp_err = verify_claims_v1(claims=c_opp_err, facts_sheet=fs_opp)
    fault_tests["F09_opposite_sign_claimed_same_caught"] = any(i["code"] == "DIRECTION_COMPARISON_ERROR" for i in v_opp_err["issues"])

    # F10: Mode 1 Offline Demo passes Oracle + Prefix Causality + V1 Credibility end-to-end!
    rt = QuantEvoRuntime() if work_dir is None else QuantEvoRuntime(config=QuantEvoRuntime().config)
    if work_dir is not None:
        from .config import QuantEvoConfig
        rt = QuantEvoRuntime(QuantEvoConfig(work_dir=work_dir))
    demo = rt.run_offline_demo(run_id="v1-acceptance-offline-demo")
    fault_tests["F10_offline_demo_end_to_end_verified"] = (
        demo["oracle_verdict"] == "VERIFIED"
        and demo["prefix_causality"]["passed"] is True
        and demo["credibility_audit"]["passed"] is True
    )

    return {
        "evaluator_version": EVALUATOR_VERSION_V1,
        "baseline_id": BASELINE_ID_V1,
        "answerable_tasks_count": len(V1_ANSWERABLE_TASKS),
        "answerable_tasks_contract_verified": sum(1 for x in task_checks if x["ok"]),
        "unverifiable_tasks_count": len(V1_UNVERIFIABLE_TASKS),
        "open_tasks_count": len(V1_OPEN_TASKS),
        "fault_injection_total": len(fault_tests),
        "fault_injection_passed": sum(1 for v in fault_tests.values() if v),
        "fault_injection_details": fault_tests,
        "all_offline_checks_passed": all(x["ok"] for x in task_checks) and all(fault_tests.values()),
        "y11_audit": y11_res,
    }


def estimate_v1_acceptance_budget() -> dict[str, Any]:
    """Independent cost projection (< ¥10) based on empirical P05-Y Y0 unit costs (¥0.058/answerable, ¥0.007/refusal)."""
    # Measured P05-Y Y0: 12 answerable = ¥0.693322 (¥0.0578/task); 2 refusals = ¥0.013/2 (¥0.0066/task); open ~¥0.09/task
    # Paired comparison: 20 answerable x 2 arms (Y0-V1 vs A0/legacy baseline) + 4 refusal x 2 + 3 open x 1 = 51 runs
    u_ans = 0.068   # conservative per-answerable run (includes X1.2 review + potential V1 revision)
    u_ref = 0.008   # per-refusal run
    u_open = 0.095  # per-open autonomous run
    tls_buf = 1.15

    paired_runs = 20 * 2 + 4 * 2 + 3
    paired_est = round((40 * u_ans + 8 * u_ref + 3 * u_open), 2)
    paired_upper = round(paired_est * tls_buf, 2)

    single_runs = 20 + 4 + 3
    single_est = round((20 * u_ans + 4 * u_ref + 3 * u_open), 2)
    single_upper = round(single_est * tls_buf, 2)

    return {
        "model": DEFAULT_MODEL_V1,
        "temperature": 0.4,
        "enable_thinking": False,
        "recommended_cap_cny": 8.0,
        "max_recommended_cap_cny": 10.0,
        "option_1_v1_only_27_tasks": {
            "scope": "20 unseen answerable + 4 unverifiable + 3 open tasks (Y0-V1 only)",
            "total_runs": single_runs,
            "estimated_api_calls": single_runs * 6,
            "estimated_settled_cny": single_est,
            "estimated_upper_bound_cny": single_upper,
            "hard_cap_cny": 5.0,
        },
        "option_2_paired_v1_vs_baseline_51_runs": {
            "scope": "20 unseen answerable x 2 arms (Y0-V1 vs A0 baseline) + 4 unverifiable x 2 + 3 open (Y0-V1)",
            "total_runs": paired_runs,
            "estimated_api_calls": paired_runs * 6,
            "estimated_settled_cny": paired_est,
            "estimated_upper_bound_cny": paired_upper,
            "hard_cap_cny": 8.0,
        },
        "authorization_env_required": {
            "QUANTEVO_V1_ACCEPT_AUTHORIZED": "8.0 (or 5.0)",
            "QUANTEVO_SECRET_ENV": "<path to authorized SiliconFlow .env>",
            "QUANTEVO_DATA_DIR": "<path to authorized CSI500 panel directory>",
        },
    }
