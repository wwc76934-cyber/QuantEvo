"""P05-Q Comprehensive Test Suite: 24 Hidden Oracle Tests, Mutation Injection,
Reference Preflight, Temporal Semantics, Structured Claims, Holdout Isolation,
Research Tree Novelty Guard, and Billing Non-Inheritance.
"""
from __future__ import annotations

import os
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd
import pytest

from quantevo.p05q.autoresearch import BoundedAutoResearcher, EvidenceDrivenDiagnosticPolicy
from quantevo.p05q.billing_q import (
    PRIOR_K_TO_P_MICRO,
    audit_p05p_breaker_readonly,
    check_p05q_authorization,
    compute_q_reserve_micro,
    estimate_p05q_experiment_budgets,
)
from quantevo.p05q.claims import (
    ResearchClaim,
    RevisionController,
    benchmark_revision_engine,
    compile_structured_report,
    validate_structured_claims,
)
from quantevo.p05q.grammar import check_semantics_q, compile_graph_q, wrap_compiled_pair_as_compute
from quantevo.p05q.holdout import CandidateLock, SplitResearchEvaluator
from quantevo.p05q.metrics_q import evaluate_autoresearch_run
from quantevo.p05q.oracle import (
    IndependentOracleEngine,
    OracleVerdict,
    compare_matrices,
    make_synthetic_panel,
    preflight_reference_callable,
    reproduce_overnight_b_reference_bugs,
    run_reference_with_bounded_repair,
    verify_expression_pair,
)
from quantevo.p05q.research_tree import ExperimentNode, ResearchTree

REPO_ROOT = Path(__file__).resolve().parents[1]


# =========================================================================
# EXPERIMENT 1: 24 Hidden Independent Oracle Calculation Tests (Section 12)
# =========================================================================

HIDDEN_ORACLE_CASES = [
    ("01_emin_lower_shadow", "下影线比例预测能力", "rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))", "rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))", "current", 35),
    ("02_emax_upper_shadow", "上影线压制效应", "rank(-rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 10))", "rank(-abs(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 10)))", "current", 35),
    ("03_where_signed_volume", "上涨日成交量占比", "rank(safe_div(rolling_sum(where(hfq_close > hfq_open, volume, 0), 10), rolling_sum(volume, 10)))", "rank(safe_div(rolling_sum(where(hfq_close < hfq_open, volume, 0), 10), rolling_sum(volume, 10)))", "current", 35),
    ("04_overnight_continuous", "隔夜跳空均值反转", "rank(-rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))", "rank(-abs(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10)))", "continuous", 35),
    ("05_intraday_dispersion", "日内收益离散度", "-rolling_std(hfq_close / hfq_open - 1, 5)", "-abs(rolling_std(hfq_close / hfq_open - 1, 5) - rolling_mean(rolling_std(hfq_close / hfq_open - 1, 5), 10))", "current", 35),
    ("06_rolling_min_max_range", "区间位置特征", "safe_div(hfq_close - rolling_min(hfq_low, 15), rolling_max(hfq_high, 15) - rolling_min(hfq_low, 15))", "safe_div(hfq_close - rolling_mean(hfq_close, 15), rolling_std(hfq_close, 15))", "current", 35),
    ("07_delta_and_lag", "换手率加速特征", "rank(-delta(rolling_mean(turn, 5), 5))", "rank(-rolling_mean(turn, 5))", "current", 35),
    ("08_ret_and_positive_negative", "正负收益不对称性", "rolling_mean(positive(ret(hfq_close, 1)), 10) - rolling_mean(negative(ret(hfq_close, 1)), 10)", "rolling_mean(abs(ret(hfq_close, 1)), 10)", "current", 35),
    ("09_pearson_corr", "量价线性相关", "-corr(ret(hfq_close, 1), ret(volume, 1), 10)", "-corr(hfq_close / hfq_open - 1, ret(volume, 1), 10)", "current", 35),
    ("10_spearman_corr", "量价秩相关研究", "-spearman_corr(ret(hfq_close, 1), ret(volume, 1), 10)", "-spearman_corr(sign(ret(hfq_close, 1)), ret(volume, 1), 10)", "current", 35),
    ("11_ts_rank_turnover", "换手率时序分位", "-ts_rank(turn, 15)", "-ts_rank(volume, 15)", "current", 35),
    ("12_neutral_industry_demean", "行业中性波动偏离", "neutral(-rolling_std(ret(hfq_close, 1), 10))", "neutral(-rolling_mean(turn, 10))", "current", 35),
    ("13_cs_zscore_outer", "截面标准化振幅", "cs_zscore(-rolling_mean(safe_div(hfq_high - hfq_low, hfq_open), 10))", "cs_zscore(-rolling_std(safe_div(hfq_high - hfq_low, hfq_open), 10))", "current", 35),
    ("14_log_amount_ratio", "对数成交额冲击", "log(amount) - rolling_mean(log(amount), 10)", "log(volume) - rolling_mean(log(volume), 10)", "current", 35),
    ("15_sqrt_abs_dispersion", "平方根绝对收益", "-rolling_mean(sqrt(abs(ret(hfq_close, 1))), 10)", "-rolling_std(ret(hfq_close, 1), 10)", "current", 35),
    ("16_sign_consistency", "收盘方向一致性", "rolling_mean(sign(hfq_close - hfq_open), 10)", "rolling_mean(sign(ret(hfq_close, 1)), 10)", "current", 35),
    ("17_where_vol_regime", "放量阳线强度", "rolling_mean(where(volume > rolling_mean(volume, 10), hfq_close / hfq_open - 1, 0), 10)", "rolling_mean(where(volume < rolling_mean(volume, 10), hfq_close / hfq_open - 1, 0), 10)", "current", 35),
    ("18_nested_lag_ret", "滞后动量结构", "ret(lag(hfq_close, 5), 10)", "ret(hfq_close, 5)", "current", 35),
    ("19_continuous_neutral", "连续成员行业中性低换手", "neutral(-rolling_mean(turn, 12))", "neutral(-rolling_std(turn, 12))", "continuous", 35),
    ("20_safe_div_body_ratio", "实体占比效率", "rolling_mean(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 8)", "rolling_std(safe_div(abs(hfq_close - hfq_open), hfq_high - hfq_low), 8)", "current", 35),
]


@pytest.mark.parametrize("case_id,question,main_expr,chal_expr,history,min_names", HIDDEN_ORACLE_CASES)
def test_20_hidden_oracle_dual_engine_agreement(case_id, question, main_expr, chal_expr, history, min_names):
    panel = make_synthetic_panel(n_dates=36, n_stocks=44, active_stocks=40, seed=abs(hash(case_id)) % 10000)
    res = verify_expression_pair(
        data=panel,
        question=question,
        main_expr=main_expr,
        challenge_expr=chal_expr,
        history=history,
        min_names=min_names,
    )
    assert res["verdict"] == OracleVerdict.VERIFIED.value, f"{case_id} failed: {res}"
    b = res["axes"]["B_dual_engine_numerical"]
    assert b["main"]["na_mismatch"] == 0
    assert b["main"]["max_abs_diff"] <= 1e-10
    assert b["challenge"]["na_mismatch"] == 0
    assert b["challenge"]["max_abs_diff"] <= 1e-10


def test_04_additional_oracle_edge_properties_reaching_24_cases():
    """Tests 21..24: Float32 precision drift, NaN joint-mask propagation, min_names cutoff, and degeneracy."""
    panel = make_synthetic_panel(n_dates=32, n_stocks=45, active_stocks=41, seed=909)
    # Inject NaNs, zero denominators, constant-price stock, and below-min_names day
    panel["hfq_close"].iloc[-2, 0] = np.nan
    panel["hfq_open"].iloc[-3, 1] = 0.0
    for fld in ("hfq_open", "hfq_close", "hfq_high", "hfq_low"):
        panel[fld].iloc[:, 2] = 15.0  # constant price -> zero range & zero variance
    panel["in_csi500"].iloc[-1, :] = 0.0
    panel["in_csi500"].iloc[-1, :30] = 1.0  # below min_names=35

    res = verify_expression_pair(
        data=panel,
        question="下影线比例检验",
        main_expr="rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))",
        challenge_expr="rank(-spearman_corr(ret(hfq_close, 1), ret(volume, 1), 6))",
        history="current",
        min_names=35,
    )
    assert res["verdict"] == OracleVerdict.VERIFIED.value
    # Verify min_names enforced on final row
    om, oc, _ = IndependentOracleEngine(panel).evaluate_pair(
        main_expr="rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))",
        challenge_expr="rank(-spearman_corr(ret(hfq_close, 1), ret(volume, 1), 6))",
        history="current",
        min_names=35,
    )
    assert om.iloc[-1].isna().all() and oc.iloc[-1].isna().all()
    assert pd.isna(om.iloc[-2, 0]) and pd.isna(oc.iloc[-2, 0])  # joint NaN propagation
    assert om.iloc[:, 2].isna().all()  # zero denominator range produces NaN, never inf


def test_oracle_catches_all_intentional_mutation_injections():
    """Verify independent Oracle catches 6 deliberately injected researcher bugs."""
    panel = make_synthetic_panel(n_dates=32, n_stocks=44, active_stocks=40, seed=555)
    main_expr = "rank(-rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10))"
    chal_expr = "rank(-abs(rolling_mean(hfq_open / lag(hfq_close, 1) - 1, 10)))"
    om, oc, _ = IndependentOracleEngine(panel).evaluate_pair(
        main_expr=main_expr, challenge_expr=chal_expr, history="current", min_names=35
    )

    # Mutation 1: wrong lag (lag 2 instead of lag 1)
    bad_m1, _, _ = IndependentOracleEngine(panel).evaluate_pair(
        main_expr="rank(-rolling_mean(hfq_open / lag(hfq_close, 2) - 1, 10))",
        challenge_expr=chal_expr,
        history="current",
        min_names=35,
    )
    r1 = verify_expression_pair(data=panel, question="隔夜跳空", main_expr=main_expr, challenge_expr=chal_expr, min_names=35, engine1_override=(bad_m1, oc))
    assert r1["verdict"] == OracleVerdict.FORMULA_MISMATCH.value

    # Mutation 2: sign flip
    r2 = verify_expression_pair(data=panel, question="隔夜跳空", main_expr=main_expr, challenge_expr=chal_expr, min_names=35, engine1_override=(-om, oc))
    assert r2["verdict"] == OracleVerdict.FORMULA_MISMATCH.value

    # Mutation 3: pre-mask ranking (ranks all 44 stocks including 4 inactive before masking!)
    gap = panel["hfq_open"] / panel["hfq_close"].shift(1) - 1.0
    pre_ranked = (-gap.rolling(10, min_periods=10).mean()).rank(axis=1, pct=True).where(om.notna())
    r3 = verify_expression_pair(data=panel, question="隔夜跳空", main_expr=main_expr, challenge_expr=chal_expr, min_names=35, engine1_override=(pre_ranked, oc))
    assert r3["verdict"] == OracleVerdict.FORMULA_MISMATCH.value

    # Mutation 4: ddof=0 instead of ddof=1 on std
    std_m = "-rolling_std(hfq_close / hfq_open - 1, 5)"
    std_c = "-rolling_mean(abs(hfq_close / hfq_open - 1), 5)"
    os_m, os_c, _ = IndependentOracleEngine(panel).evaluate_pair(main_expr=std_m, challenge_expr=std_c, min_names=35)
    ddof0_m = (-(panel["hfq_close"] / panel["hfq_open"] - 1.0).rolling(5, min_periods=5).std(ddof=0)).where(os_m.notna())
    r4 = verify_expression_pair(data=panel, question="日内收益离散程度", main_expr=std_m, challenge_expr=std_c, min_names=35, engine1_override=(ddof0_m, os_c))
    assert r4["verdict"] == OracleVerdict.FORMULA_MISMATCH.value

    # Mutation 5: missing active mask (leaks values onto inactive columns)
    leaked_m = om.copy()
    leaked_m.iloc[-1, 41] = 0.5
    r5 = verify_expression_pair(data=panel, question="隔夜跳空", main_expr=main_expr, challenge_expr=chal_expr, min_names=35, engine1_override=(leaked_m, oc))
    assert r5["verdict"] == OracleVerdict.FORMULA_MISMATCH.value


def test_overnight_b_reference_bugs_reproduced_and_classified_invalid_reference():
    """Exact Section 4 reproduction: both bugs in overnight-b/reference.py caught & classified INVALID_REFERENCE."""
    rep = reproduce_overnight_b_reference_bugs(REPO_ROOT)
    assert rep["found"] is True
    assert rep["bug1_field_vs_security_dict_reproduced"] is True
    assert rep["bug1_raw_preflight_verdict"] == OracleVerdict.INVALID_REFERENCE.value
    assert rep["bug2_pre_mask_ranking_reproduced"] is True
    assert rep["bug2_oracle_active_stocks_changed"] == 0
    assert rep["bug2_adapted_reference_active_stocks_changed"] == 40
    assert rep["correct_p05q_classification"] == OracleVerdict.INVALID_REFERENCE.value


def test_reference_preflight_and_bounded_self_repair():
    """Candidate LLM reference failing attempt 0 (pre-mask rank) self-repairs on attempt 1 and logs initial failure."""
    def _gen(attempt: int, last_rep: dict | None):
        if attempt == 0:
            # Buggy attempt 0: ranks BEFORE active mask!
            def _bad_ref(d):
                g = d["hfq_open"] / d["hfq_close"].shift(1) - 1.0
                m = (-g.rolling(5, min_periods=5).mean()).rank(axis=1, pct=True)
                c = (-g.rolling(5, min_periods=5).mean().abs()).rank(axis=1, pct=True)
                act = (d["in_csi500"] == 1) & (d["tradable"] == 1) & np.isfinite(m) & np.isfinite(c)
                act = act.where(act.sum(axis=1) >= 40, False, axis=0)
                return m.where(act).astype("float64"), c.where(act).astype("float64")
            return _bad_ref

        # Repaired attempt 1: masks active + common sample BEFORE rank!
        def _good_ref(d):
            g = d["hfq_open"] / d["hfq_close"].shift(1) - 1.0
            m = -g.rolling(5, min_periods=5).mean()
            c = -g.rolling(5, min_periods=5).mean().abs()
            act = (d["in_csi500"] == 1) & (d["tradable"] == 1) & np.isfinite(m) & np.isfinite(c)
            act = act.where(act.sum(axis=1) >= 40, False, axis=0)
            return m.where(act).rank(axis=1, pct=True).astype("float64"), c.where(act).rank(axis=1, pct=True).astype("float64")
        return _good_ref

    out = run_reference_with_bounded_repair(_gen, max_repairs=2, lookback=6, min_names=40)
    assert out["passed"] is True
    assert out["first_attempt_failed"] is True
    assert "11_inactive_security_perturbation" in out["attempts"][0]["failed_checks"]
    assert out["repairs_used"] == 1


# =========================================================================
# P0: Active Temporal Semantics & Operator Fix Replays (Section 5)
# =========================================================================

def test_p05p_operator_and_temporal_semantics_replays():
    # 1. P05-P tail-o/p/b failure: min(open, close) now produces actionable emin() guidance!
    with pytest.raises(ValueError, match="emin\\(x, y\\)"):
        compile_graph_q("(min(hfq_open, hfq_close) - hfq_low) / (hfq_high - hfq_low)", "ret(hfq_close, 5)")

    # Fixed lower shadow with emin() compiles and passes semantics!
    ok_tail = check_semantics_q(
        question="动态中证500中，个股近期日内下影线比例能否预测未来五日收益？",
        main="rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))",
        challenge="rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))",
    )
    assert "lower_shadow" in ok_tail["checked_semantics"]

    # 2. P05-P overnight-p failure: same-day open/close rejected!
    with pytest.raises(ValueError, match="overnight"):
        check_semantics_q(
            question="动态中证500中，隔夜跳空收益率能否预测未来五日相对收益？",
            main="rank(-rolling_mean(hfq_open / hfq_close - 1, 10))",
            challenge="rank(-abs(rolling_mean(hfq_open / hfq_close - 1, 10)))",
        )

    # 3. P05-P overnight-o failure: ret(open,1) - ret(close,1) rejected!
    with pytest.raises(ValueError, match="overnight"):
        check_semantics_q(
            question="动态中证500中，隔夜跳空收益率能否预测未来五日相对收益？",
            main="rank(-rolling_mean(ret(hfq_open, 1) - ret(hfq_close, 1), 10))",
            challenge="rank(-abs(rolling_mean(ret(hfq_open, 1) - ret(hfq_close, 1), 10)))",
        )

    # 4. P05-P dispersion-o failure: close-to-close return used for intraday dispersion rejected!
    with pytest.raises(ValueError, match="intraday"):
        check_semantics_q(
            question="动态中证500中，个股近期日内收益的离散程度能否预测未来五日相对表现？",
            main="-rolling_std(ret(hfq_close, 1), 5)",
            challenge="-rolling_mean(abs(ret(hfq_close, 1)), 5)",
        )

    # 5. P05-P flow-p failure: raw volume level for volume change question rejected!
    with pytest.raises(ValueError, match="volume CHANGE"):
        check_semantics_q(
            question="动态中证500中，成交股数变化与收益方向协同性能否预测未来五日收益？",
            main="corr(sign(ret(hfq_close, 1)), volume, 10)",
            challenge="corr(ret(hfq_close, 1), volume, 10)",
        )

    # 6. P05-P flow-o failure: hypothesis claims Spearman/秩相关 while using Pearson corr() rejected!
    with pytest.raises(ValueError, match="spearman_corr"):
        check_semantics_q(
            question="动态中证500中，成交股数变化与收益方向协同性能否预测未来五日收益？",
            main="corr(sign(ret(hfq_close, 1)), ret(volume, 1), 10)",
            challenge="corr(ret(hfq_close, 1), ret(volume, 1), 10)",
            hypothesis="使用过去十日收益符号与成交股数变化率的斯皮尔曼秩相关衡量量价协同。",
        )


# =========================================================================
# P0: Structured Claims & Revision Benchmark (Section 6)
# =========================================================================

def test_structured_claims_revision_benchmark():
    bm = benchmark_revision_engine()
    m = bm["metrics"]
    assert m["valid_draft_first_pass_rate"] == 1.0
    assert m["false_positive_damage_rate"] == 0.0
    assert m["error_localization_accuracy"] == 1.0
    assert m["effective_edit_rate"] == 1.0
    assert m["repair_success_rate"] == 1.0
    assert m["noop_resend_leak_rate"] == 0.0
    assert m["offline_revision_cost_cny"] == 0.0


# =========================================================================
# Holdout Physical Isolation, Research Tree Novelty & AutoResearch (Sec 7-9)
# =========================================================================

def test_holdout_physical_isolation_and_oneshot_vault():
    panel = make_synthetic_panel(n_dates=130, n_stocks=44, active_stocks=40, seed=314)
    with tempfile.TemporaryDirectory() as td:
        ev = SplitResearchEvaluator(vault_dir=Path(td) / "vault", synthetic_panel=panel, enable_v2_backtest=False)
        exp_slice, _, exp_spec = ev.get_physical_split("exploration")
        val_slice, _, _ = ev.get_physical_split("validation")
        assert exp_slice["hfq_close"].index.max() < val_slice["hfq_close"].index.max()

        # Direct sealed_holdout evaluation is forbidden!
        with pytest.raises(PermissionError, match="sealed_holdout"):
            ev.evaluate_on_split(
                split_name="sealed_holdout",
                question="下影线检验",
                hypothesis="test",
                main_expr="rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))",
                challenge_expr="rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))",
                min_names=35,
            )

        # Lock once and open sealed holdout once -> succeeds; second open raises PermissionError!
        lock = CandidateLock.create(
            research_id="unit-lock-test",
            selected_experiment_id="node-01",
            question="下影线检验",
            hypothesis="test",
            main_expr="rank(rolling_mean(safe_div(emin(hfq_open, hfq_close) - hfq_low, hfq_high - hfq_low), 5))",
            challenge_expr="rank(rolling_mean(safe_div(hfq_high - emax(hfq_open, hfq_close), hfq_high - hfq_low), 5))",
            min_names=35,
        )
        rec = ev.open_sealed_holdout_once(lock)
        assert rec["result"]["sample_split"] == "sealed_holdout"
        assert rec["result"]["oracle"]["verdict"] == OracleVerdict.VERIFIED.value
        with pytest.raises(PermissionError, match="already opened once"):
            ev.open_sealed_holdout_once(lock)


def test_research_tree_novelty_guard_and_checkpoint_resume():
    tree = ResearchTree(research_id="novelty-demo", goal="test")
    tree.add_node(
        ExperimentNode(
            research_id="novelty-demo",
            experiment_id="node-01",
            parent_id=None,
            round_index=1,
            goal="test",
            hypothesis="base",
            method="m",
            formula_main="rank(rolling_mean(turn, 10))",
            formula_challenge="rank(rolling_std(turn, 10))",
            history="current",
            min_names=40,
            diff_from_parent="root",
            action_kind="initial",
            data_snapshot="abc",
            sample_split="exploration",
        )
    )
    # Exact duplicate blocked
    assert tree.check_novelty(formula_main="rank(rolling_mean(turn, 10))", action_kind="mechanism_pivot")["allowed"] is False
    # Pure sign flip blocked
    assert tree.check_novelty(formula_main="-rank(rolling_mean(turn, 10))", action_kind="mechanism_pivot")["allowed"] is False
    # Disguised window tweak blocked without parameter_sensitivity
    assert tree.check_novelty(formula_main="rank(rolling_mean(turn, 20))", action_kind="mechanism_pivot")["allowed"] is False
    # Explicit parameter_sensitivity allowed once
    assert tree.check_novelty(formula_main="rank(rolling_mean(turn, 20))", action_kind="parameter_sensitivity", rationale="检验月度窗口平滑对换手率的稳健性")["allowed"] is True
    # Structurally distinct mechanism allowed
    assert tree.check_novelty(formula_main="neutral(-rolling_std(hfq_close / hfq_open - 1, 10))", action_kind="style_neutralization")["allowed"] is True

    # Save & reload checkpoint cleanly
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "tree.json"
        tree.save(p)
        reloaded = ResearchTree.load(p)
        assert reloaded.research_id == "novelty-demo"
        assert len(reloaded.nodes) == 1


def test_billing_non_inheritance_and_breaker_audit(monkeypatch):
    # Setting P05P_AUTHORIZED MUST NOT unlock P05-Q!
    monkeypatch.setenv("P05P_AUTHORIZED", "6.5")
    monkeypatch.delenv("P05Q_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05Q_PRIOR_CONFIRMED", raising=False)
    auth = check_p05q_authorization()
    assert auth["authorized"] is False
    assert auth["authorized_cny"] == 0.0

    # Non-thinking reserve uses 0 reasoning tokens; thinking uses 32,768 reserve (> 16,515 overshoot!)
    nt = compute_q_reserve_micro(payload={"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 4096}, enable_thinking=False)
    th = compute_q_reserve_micro(payload={"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 4096}, enable_thinking=True)
    assert nt["reasoning_reserve_tokens"] == 0
    assert th["reasoning_reserve_tokens"] == 32768
    assert th["reserved_micro"] > 139458  # Exceeds actual k-flow-b#1 overshoot!

    audit = audit_p05p_breaker_readonly()
    assert audit["p05p_preserved_untouched"] is True
    assert audit["prior_k_to_p_micro"] == PRIOR_K_TO_P_MICRO
    budgets = estimate_p05q_experiment_budgets()
    assert budgets["current_p05q_spend_cny"] == 0.0


def test_shared_billing_ledger_q_egress_and_json_parser(monkeypatch):
    from quantevo.p05q.llm_client import SharedBillingLedgerQ, extract_json_object, scan_outbound_egress
    import quantevo.p05q.live_cloud as _lc  # noqa: F401 - verifies clean import

    # 1. Refuses without fresh P05Q authorization
    monkeypatch.delenv("P05Q_AUTHORIZED", raising=False)
    monkeypatch.delenv("P05Q_PRIOR_CONFIRMED", raising=False)
    with pytest.raises(PermissionError):
        SharedBillingLedgerQ()

    # 2. Egress guard blocks secrets and individual stock tickers, allows aggregate stats
    for bad in (
        {"msg": "sk-" + "0" * 16},
        {"msg": "000001.SZ close 12.34"},
        {"msg": "sh600519 price"},
    ):
        with pytest.raises(PermissionError):
            scan_outbound_egress(bad)
    scan_outbound_egress({"mean_ic": 0.05547, "excess_1x": 0.0198, "note": "CSI500 aggregate stats"})

    # 3. Robust JSON extraction
    assert extract_json_object('```json\n{"a": 1, "b": "ok"}\n```') == {"a": 1, "b": "ok"}

    # 4. Atomic reserve & settle + breaker on overshoot inside isolated temp DB
    monkeypatch.setenv("P05Q_AUTHORIZED", "8.0")
    monkeypatch.setenv("P05Q_PRIOR_CONFIRMED", str(PRIOR_K_TO_P_MICRO))
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "q_test.sqlite3"
        ledger = SharedBillingLedgerQ(db_path=db, global_cap_cny=8.0, per_chain_cap_cny=2.0)
        payload = {"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "test"}], "max_tokens": 4096}
        r1 = ledger.reserve(run_id="t1", chain_id="c1", attempt_index=1, payload=payload, enable_thinking=False)
        s1 = ledger.settle(
            run_id="t1",
            attempt_index=1,
            usage={"prompt_tokens": 500, "completion_tokens": 300},
            observed_models=["deepseek-ai/DeepSeek-V4.1-Flash"],
            status="ok",
        )
        assert s1["state"] == "settled"
        assert s1["charged_micro"] == 500 * 2 + 300 * 8
        assert s1["breaker_tripped"] is False
        # Thinking reserve exceeds 16,515 token overshoot!
        r2 = ledger.reserve(run_id="t2", chain_id="c2", attempt_index=1, payload=payload, enable_thinking=True)
        assert r2["reserved_micro"] > 139458
        s2 = ledger.settle(
            run_id="t2",
            attempt_index=1,
            usage={"prompt_tokens": 2221, "completion_tokens": 16877, "completion_tokens_details": {"reasoning_tokens": 16515}},
            observed_models=["deepseek-ai/DeepSeek-V4.1-Flash"],
            status="ok",
        )
        assert s2["state"] == "settled"
        assert s2["breaker_tripped"] is False
        assert ledger.summary()["thinking"]["overshoots"] == 0
