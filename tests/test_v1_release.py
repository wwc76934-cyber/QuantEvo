"""QuantEvo V1.0 Release, Credibility, Runtime, Consolidation & Workbench Integration Tests."""
from __future__ import annotations

import json
from pathlib import Path
import pytest

from quantevo.v1 import BASELINE_ID_V1, EVALUATOR_VERSION_V1, __version__
from quantevo.v1.acceptance import (
    V1_ANSWERABLE_TASKS,
    V1_OPEN_TASKS,
    V1_UNVERIFIABLE_TASKS,
    estimate_v1_acceptance_budget,
    run_offline_acceptance_verification,
)
from quantevo.v1.cases import list_curated_cases, replay_curated_case
from quantevo.v1.cli import main as cli_main
from quantevo.v1.config import QuantEvoConfig, generate_synthetic_market_panel, run_standalone_backtest_v1
from quantevo.v1.consolidation import audit_y11_real_report, recompute_historical_consolidation
from quantevo.v1.credibility import (
    analyze_formula_semantics_v1,
    build_deterministic_facts_v1,
    decode_review_v1,
    verify_claims_v1,
)
from quantevo.v1.runtime import QuantEvoRuntime


# ==============================================================================
# 1. All 9 Credibility Bug Classes & Real P05-Y `y11` Forensic Regression
# ==============================================================================

def test_y11_real_report_contradiction_caught_deterministically() -> None:
    """Reproduces P05-Y y11: main.mean_ic=-0.00378, challenge.mean_ic=-0.03460, yet c4 claimed '方向不同'."""
    res = audit_y11_real_report()
    assert res["main_mean_ic"] == pytest.approx(-0.00378, abs=1e-6)
    assert res["challenge_mean_ic"] == pytest.approx(-0.03460, abs=1e-6)
    assert res["true_direction_relation"] == "same_sign"
    assert res["v1_verifier_passed"] is False
    assert "DIRECTION_COMPARISON_ERROR" in res["detected_issue_codes"]
    assert "CROSS_CLAIM_DIRECTION_CONTRADICTION" in res["detected_issue_codes"]


def test_credibility_engine_fixes_all_9_bug_classes() -> None:
    sf = {
        "main.mean_ic": 0.014,
        "main.nw_t10": 2.1,
        "challenge.mean_ic": -0.022,
        "challenge.nw_t10": -3.1,
        "main.full_ic": 0.007,
        "main.full_ctrl_t10": 1.3,
        "main.partial_ic": 0.009,
        "main.partial_t": 1.6,
        "bt.excess_0x": 0.012,
        "bt.excess_1x": -0.018,
        "bt.excess_2x": -0.045,
        "bt.turnover": 12.5,
    }
    fs = build_deterministic_facts_v1(
        signed_facts=sf,
        main_expr="neutral(rolling_mean(turn, 20))",
        challenge_expr="neutral(rolling_std(turn, 20))",
        executed_nodes_count=2,
        programmatic_verdict="rejects",
        joint_control_executed=False,
    )
    assert fs["deterministic_comparisons"]["main_vs_challenge_raw_ic_relation"] == "opposite_sign"

    # Bug 1: Scoped competitor raw IC MUST PASS (fixes P05-Y's 70% false-rejection misbinding!)
    ok_claims = [
        {"claim_id": "c2", "claim_type": "empirical_fact", "statement": "主项原始IC为正，竞争项原始IC为负，两者方向相反。", "evidence_refs": ["main.mean_ic", "challenge.mean_ic"]},
        {"claim_id": "c3", "claim_type": "empirical_fact", "statement": "完整控制IC为正；零倍费用超额为正，一倍费用超额为负。", "evidence_refs": ["main.full_ic", "bt.excess_0x", "bt.excess_1x"]},
    ]
    assert verify_claims_v1(claims=ok_claims, facts_sheet=fs)["passed"] is True

    # Bug 2: Wrong sign comparison & intra-report contradiction
    bad_cmp = [
        {"claim_id": "c2", "claim_type": "empirical_fact", "statement": "主项原始IC为正，竞争项原始IC为负。", "evidence_refs": ["main.mean_ic", "challenge.mean_ic"]},
        {"claim_id": "c4", "claim_type": "competing_explanation", "statement": "对照项与主项原始IC方向一致。", "evidence_refs": ["main.mean_ic", "challenge.mean_ic"]},
    ]
    v_cmp = verify_claims_v1(claims=bad_cmp, facts_sheet=fs)
    codes_cmp = {i["code"] for i in v_cmp["issues"]}
    assert "DIRECTION_COMPARISON_ERROR" in codes_cmp
    assert "CROSS_CLAIM_DIRECTION_CONTRADICTION" in codes_cmp

    # Bug 3: Close-to-close return falsely called pure "日内波动" (x08)
    fs_c2c = build_deterministic_facts_v1(
        signed_facts=sf, main_expr="neutral(-rolling_mean(abs(ret(hfq_close, 1)), 28))",
        challenge_expr="neutral(-rolling_std(ret(hfq_close, 1), 28))", executed_nodes_count=1,
    )
    v_c2c = verify_claims_v1(
        claims=[{"claim_id": "c1", "claim_type": "empirical_fact", "statement": "主项直接衡量28日日内波动水平。", "evidence_refs": ["main.mean_ic"]}],
        facts_sheet=fs_c2c,
    )
    assert any(i["code"] == "RETURN_ENDPOINT_CONFUSION" for i in v_c2c["issues"])

    # Bug 4: `negative(x)` truncation confused with unary `-x` (yb)
    sem_neg = analyze_formula_semantics_v1("neutral(negative(spearman_corr(safe_div(hfq_open, lag(hfq_close, 1)) - 1, turn, 20)))")
    assert sem_neg["has_negative_truncation"] is True
    fs_neg = build_deterministic_facts_v1(signed_facts=sf, main_expr=sem_neg["formula"], challenge_expr="neutral(turn)", executed_nodes_count=3)
    v_neg = verify_claims_v1(
        claims=[{"claim_id": "c1", "claim_type": "hypothesis", "statement": "秩相关高值在主项取负号后预测较高收益。", "evidence_refs": ["main.mean_ic"]}],
        facts_sheet=fs_neg,
    )
    assert any(i["code"] == "NEGATIVE_TRUNCATION_SEMANTICS_ERROR" for i in v_neg["issues"])

    # Bug 6: Claiming joint control without executing it (x01/x14/x15)
    v_jc = verify_claims_v1(
        claims=[{"claim_id": "c3", "claim_type": "empirical_fact", "statement": "完整控制已包含本题竞争项，证明主项具有显著独立增量。", "evidence_refs": ["main.full_ic"]}],
        facts_sheet=fs,
    )
    assert any(i["code"] == "UNEXECUTED_JOINT_CONTROL_CLAIM" for i in v_jc["issues"])

    # Bug 7: 0 executed nodes yet completion wording (x07/y02)
    fs_zero = build_deterministic_facts_v1(signed_facts=sf, main_expr="neutral(turn)", challenge_expr="neutral(volume)", executed_nodes_count=0)
    v_zero = verify_claims_v1(claims=[], facts_sheet=fs_zero, stop_reason="已执行并报告最终结果。")
    assert any(i["code"] == "EXECUTION_STATUS_MISMATCH" for i in v_zero["issues"])

    # Bug 8: Reviewer JSON benign `*_note` extras recovered cleanly (y10), while conflicts STILL fail closed!
    good_with_notes = json.dumps({
        "version": "X1.2",
        "definition": "ok", "direction": "ok", "association": "ok", "comparison": "ok",
        "mechanism": "ok", "increment": "ok", "cost": "ok", "evidence": "ok",
        "definition_note": "verified", "cost_note": "verified",
        "issues": [], "reason": "核对通过",
    }, ensure_ascii=False)
    dec_ok = decode_review_v1(good_with_notes)
    assert dec_ok["outcome"] == "PASS" and len(dec_ok["quarantined_extras"]) == 2

    bad_nested = json.dumps({"version": "X1.2", "definition": "ok", "bad_obj": {"definition": "error"}, "issues": [], "reason": "bad"})
    assert decode_review_v1(bad_nested)["outcome"] == "EVAL_ERROR"


# ==============================================================================
# 2. Portable Zero-Path Config, Standalone Backtest, Runtime Mode 1 & Fail-Closed Mode 2
# ==============================================================================

def test_portable_config_default_experimental_off_and_standalone_backtest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for k in ("QUANTEVO_API_KEY", "LLM_API_KEY", "SILICONFLOW_API_KEY", "QUANTEVO_SECRET_ENV", "QUANTEVO_DATA_DIR", "QUANTEVO_PANEL_NPZ"):
        monkeypatch.delenv(k, raising=False)
    cfg = QuantEvoConfig.from_env(work_dir=tmp_path / "ws")
    assert cfg.enable_experimental_experience is False
    assert cfg.enable_experimental_online_memory is False
    assert cfg.enable_experimental_rsi is False
    assert cfg.has_live_credentials() is False

    # Mode 2 MUST fail closed cleanly without credentials
    rt = QuantEvoRuntime(cfg)
    with pytest.raises(PermissionError):
        rt.run_live_research(question="测试日内低波动因子")

    # Standalone vectorized backtest runs completely independently on synthetic panel
    panel, _ = generate_synthetic_market_panel(n_dates=160, n_stocks=60, seed=11)
    factor = -panel["turn"].rolling(10).mean()
    dates = panel["hfq_close"].index
    bt = run_standalone_backtest_v1(factor, panel, eval_start=str(dates[20].date()), eval_end=str(dates[-5].date()), top_k=15)
    assert bt["status"] == "ok"
    assert bt["boundary_audit"]["purge_gap_respected"] is True
    assert bt["boundary_audit"]["first_signal_date"] < bt["boundary_audit"]["first_exec_date"]
    assert len(bt["curve_1x"]["dates"]) > 20


def test_offline_demo_cli_export_and_curated_cases(tmp_path: Path) -> None:
    ws = tmp_path / "cli_ws"
    assert cli_main(["doctor", "--work-dir", str(ws)]) == 0
    assert cli_main(["demo", "--work-dir", str(ws)]) == 0
    assert cli_main(["list", "--work-dir", str(ws)]) == 0

    rt = QuantEvoRuntime(QuantEvoConfig(work_dir=ws))
    runs = rt.list_runs()
    assert len(runs) == 1
    rid = runs[0]["run_id"]
    rec = rt.get_run(rid)
    assert rec["is_synthetic"] is True
    assert rec["oracle_verdict"] == "VERIFIED"
    assert rec["prefix_causality"]["passed"] is True
    assert rec["credibility_audit"]["passed"] is True

    exp_md = tmp_path / "exported.md"
    assert cli_main(["export", rid, "--out", str(exp_md), "--work-dir", str(ws)]) == 0
    assert exp_md.is_file() and "OFFLINE_SYNTHETIC_DEMO" in exp_md.read_text(encoding="utf-8")

    # All 3 curated real cases replay cleanly offline!
    cases = list_curated_cases()
    assert len(cases) == 3
    for c in cases:
        rep = replay_curated_case(c["case_id"])
        assert rep["mode"] == "HISTORICAL_REPLAY"
        assert rep["formula_main"] and rep["formula_challenge"]
        assert rep["claims_count"] >= 4


# ==============================================================================
# 3. Historical Consolidation Recomputation & Frozen V1.0 Acceptance Suite
# ==============================================================================

def test_historical_consolidation_recomputes_111_vs_130_exact_invariants() -> None:
    cons = recompute_historical_consolidation()
    cs = cons["candidate_selection_replay_audit"]["frozen_w_x_y_combined"]
    assert cs["trajectories_with_qualified_candidate"] == 130
    assert cs["unique_frozen_questions_across_w_x_y"] == 38
    assert cs["S0_exploration_backtest_retained"] == 111
    assert cs["S1_first_candidate_protected_retained"] == 130
    assert cs["S2_public_intent_priority_retained"] == 130

    assert cons["p05x_summary"]["frozen_delivery"]["A2"]["delivered"] == 7
    assert cons["p05x_summary"]["frozen_delivery"]["A0"]["delivered"] == 1
    assert cons["p05y_summary"]["frozen_delivery"]["Y0"]["delivered"] == 10
    assert cons["p05y_summary"]["frozen_delivery"]["Y3"]["delivered"] == 1
    assert cons["p05w_summary"]["total_charged_cny"] == pytest.approx(3.393672, abs=1e-6)
    assert cons["p05x_summary"]["total_charged_cny"] == pytest.approx(2.061606, abs=1e-6)
    assert cons["p05y_summary"]["total_charged_cny"] == pytest.approx(6.479198, abs=1e-6)


def test_v1_offline_acceptance_suite_20_tasks_10_faults_and_under_10_cny_budget(tmp_path: Path) -> None:
    assert len(V1_ANSWERABLE_TASKS) == 20
    assert len(V1_UNVERIFIABLE_TASKS) == 4
    assert len(V1_OPEN_TASKS) == 3

    acc = run_offline_acceptance_verification(work_dir=tmp_path / "acc_ws")
    assert acc["answerable_tasks_contract_verified"] == 20
    assert acc["fault_injection_passed"] == 10
    assert acc["all_offline_checks_passed"] is True

    bud = estimate_v1_acceptance_budget()
    assert bud["recommended_cap_cny"] <= 10.0
    assert bud["option_2_paired_v1_vs_baseline_51_runs"]["estimated_upper_bound_cny"] < 10.0


# ==============================================================================
# 4. Integrated Web/Desktop Backend API Verification
# ==============================================================================

def test_integrated_web_workbench_backend_v1_endpoints(tmp_path: Path) -> None:
    fastapi = pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from apps.server.main import create_app

    repo_root = Path(__file__).resolve().parents[1]
    app = create_app(repo_root=repo_root, data_dir=tmp_path / "ui_data")
    client = TestClient(app)

    h = client.get("/api/health")
    assert h.status_code == 200 and h.json()["version"] == __version__ and h.json()["baseline_id"] == BASELINE_ID_V1

    cases_r = client.get("/api/v1/cases")
    assert cases_r.status_code == 200 and len(cases_r.json()["cases"]) == 3

    c1 = client.get("/api/v1/cases/case1-low-volatility-cost")
    assert c1.status_code == 200 and c1.json()["v1_credibility_recheck"]["passed"] is True

    demo_r = client.post("/api/v1/demo", json={})
    assert demo_r.status_code == 200
    d_body = demo_r.json()
    assert d_body["status"] == "DELIVERED_OFFLINE_DEMO"
    assert d_body["oracle_verdict"] == "VERIFIED"
    assert len(d_body["backtest_curve_1x"]["dates"]) > 20

    runs_r = client.get("/api/v1/runs")
    assert runs_r.status_code == 200 and len(runs_r.json()["runs"]) >= 1
