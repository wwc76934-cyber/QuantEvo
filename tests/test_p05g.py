"""P05-G P0 Defect Regression, Security, Billing, Task-Paired Pilot & B2 Loading Tests (Zero Cloud Spend)."""
from __future__ import annotations

import json
from pathlib import Path
import secrets
import shutil
import tempfile

import pytest

from quantevo.p04 import AGENTS_H0
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.receipts import RECEIPT_VERSION, sign_receipt_payload
from quantevo.p05b.egress_b import RECEIPT_PREFIX
from quantevo.p05c.behavior_tests import run_pi_extension_behavioral_tests
from quantevo.p05g import D0, D0_HASH, H0_HASH, R1_SHADOW_HASH, ROOT, fingerprint, load_cfg, read, save
from quantevo.p05g.acceptance import evaluate_session_acceptance_g, extract_dynamic_comparison_descriptor
from quantevo.p05g.autonomous import OpenAIChatDriverG
from quantevo.p05g.billing import (
    SharedBillingLedgerG,
    UnlockPolicyG,
    is_strict_loopback_endpoint,
    verify_model_available_in_catalog,
)
from quantevo.p05g.delivery_v3 import project_v3
from quantevo.p05g.grounding import verify_report_grounding_v3
from quantevo.p05g.pilot import summarize_pilot_task_paired
from quantevo.p05g.runtime import export_research_bundle_g, prepare_session_g


def _sample_receipts():
    return {
        "exp1": {
            "experiment": "exp1",
            "data_snapshot": "snap_abc123456789",
            "code_sha256": "11111111111111112222222222222222",
            "receipt_fingerprint": "fp_exp1_exact",
            "metrics": {"mean_ic": 0.05087, "nw_t10": 9.3196},
        },
        "exp2": {
            "experiment": "exp2",
            "data_snapshot": "snap_abc123456789",
            "code_sha256": "33333333333333334444444444444444",
            "receipt_fingerprint": "fp_exp2_exact",
            "metrics": {"mean_ic": 0.04237, "nw_t10": 7.6798},
        },
        "exp3": {
            "experiment": "exp3",
            "data_snapshot": "snap_abc123456789",
            "code_sha256": "33333333333333334444444444444444",
            "receipt_fingerprint": "fp_exp3_exact",
            "metrics": {"excess_1x": 0.0224, "beta": 0.6749},
        },
    }


def _valid_claims(recs):
    return {
        "evidence_citations": [
            {
                "experiment_id": "exp1", "metric_name": "mean_ic", "signed_value": 0.05087, "unit": "decimal",
                "data_snapshot": "snap_abc123456789", "source_code_hash": "1111111111111111", "receipt_fingerprint": "fp_exp1_exact",
            },
            {
                "experiment_id": "exp2", "metric_name": "mean_ic", "signed_value": 0.04237, "unit": "decimal",
                "data_snapshot": "snap_abc123456789", "source_code_hash": "3333333333333333", "receipt_fingerprint": "fp_exp2_exact",
            },
            {
                "experiment_id": "exp3", "metric_name": "excess_1x", "signed_value": 2.24, "unit": "percent",
                "data_snapshot": "snap_abc123456789", "source_code_hash": "3333333333333333", "receipt_fingerprint": "fp_exp3_exact",
            },
        ]
    }


def test_3_1_grounding_v3_passes_valid_and_rejects_all_8_mandatory_negatives():
    recs = _sample_receipts()
    good_claims = _valid_claims(recs)
    good_report = (
        "exp1 mean_ic = 0.05087 (nw_t10 = 9.32)\n"
        "exp2 mean_ic = 0.04237 (nw_t10 = 7.68)\n"
        "exp3 excess_1x = 2.24%, beta = 0.67\n"
    )
    ok = verify_report_grounding_v3(good_report, good_claims, recs)
    assert ok["grounded"] is True, ok

    # Neg 1: IC sign flip (-0.05087 & -0.04237 vs +0.05087 & +0.04237) MUST BE REJECTED!
    neg1 = verify_report_grounding_v3("exp1 mean_ic = -0.05087\nexp2 mean_ic = -0.04237\n", good_claims, recs)
    assert neg1["grounded"] is False
    assert any("report_sign_flip" in e for e in neg1["report_errors"])

    # Neg 2: Return unit error (writing 0.0224% or decimal 2.24 instead of 2.24% / 0.0224)
    neg2a = verify_report_grounding_v3("exp1 mean_ic = 0.05087\nexp3 excess_1x = 0.0224%\n", good_claims, recs)
    assert neg2a["grounded"] is False and any("unit_error" in e for e in neg2a["report_errors"])
    neg2b = verify_report_grounding_v3("exp1 mean_ic = 0.05087\nexp3 excess_1x = 2.24\n", good_claims, recs)
    assert neg2b["grounded"] is False and any("unit_error" in e for e in neg2b["report_errors"])

    # Neg 3: Swapped metrics across exp1 and exp2
    neg3 = verify_report_grounding_v3("exp1 mean_ic = 0.04237\nexp2 mean_ic = 0.05087\n", good_claims, recs)
    assert neg3["grounded"] is False and any("report_experiment_swap" in e for e in neg3["report_errors"])

    # Neg 4: Wrong receipt_fingerprint in structured citations
    bad_fp = json.loads(json.dumps(good_claims))
    bad_fp["evidence_citations"][0]["receipt_fingerprint"] = "fp_wrong_receipt"
    neg4 = verify_report_grounding_v3(good_report, bad_fp, recs)
    assert neg4["grounded"] is False and any("receipt_fingerprint_mismatch" in e for e in neg4["all_errors"])

    # Neg 5: Valid claims.json paired with wrong report body (contradiction)
    neg5 = verify_report_grounding_v3("exp1 mean_ic = 0.09999\nexp2 mean_ic = 0.04237\n", good_claims, recs)
    assert neg5["grounded"] is False and any("report_value_mismatch" in e for e in neg5["report_errors"])

    # Neg 6: Number appearing merely as a substring of another number (`10.05087` or `20.04237`)
    neg6 = verify_report_grounding_v3("exp1 mean_ic = 10.05087\nexp2 mean_ic = 20.04237\n", good_claims, recs)
    assert neg6["grounded"] is False and neg6["unique_verified_metric_count"] == 0

    # Neg 7: Fabricated nonexistent experiment (`exp99`)
    neg7 = verify_report_grounding_v3(good_report + "exp99 mean_ic = 0.05087\n", good_claims, recs)
    assert neg7["grounded"] is False and any("nonexistent_experiment:exp99" in e for e in neg7["report_errors"])

    # Neg 8: Repeatedly citing the exact same metric to pad citation count
    dup_claims = {"evidence_citations": [good_claims["evidence_citations"][0]] * 5}
    neg8 = verify_report_grounding_v3("exp1 mean_ic = 0.05087\nexp1 mean_ic = 0.05087\n", dup_claims, recs)
    assert neg8["unique_verified_metric_count"] == 1
    assert neg8["structured_citations"]["duplicate_citations_ignored"] == 4
    assert neg8["grounded"] is False


def test_3_2_six_stage_acceptance_preregistration_and_dynamic_descriptor():
    # Dynamic descriptor extracts actual metadata without hardcoded strings
    rec_synth = {
        "receipt_kind": "factor_evaluation",
        "panel_sha256": "synth_sha_9999",
        "panel_kind": "synthetic",
        "evaluator_version": "test-ev-1",
        "direction": 1,
        "causality": {"passed": True},
        "statistics": {"days": 500, "mean_rank_ic": 0.02, "period_mean_rank_ic": {"p1": 0.02}},
    }
    desc = extract_dynamic_comparison_descriptor("def compute(d): return -d['turn'].rolling(20).mean()\n", rec_synth)
    assert desc["panel"] == "synth_sha_9999"
    assert desc["pool"] == "synthetic"
    assert "days:500" in desc["dates"]

    # Post-hoc notes.md (preregistered_before_first_eval=False) MUST fail Task-2 open discovery stage 4!
    key = secrets.token_bytes(32)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "posthoc"
        for sub in ("workspace", "receipts"):
            (root / sub).mkdir(parents=True)
        (root / "key").write_bytes(key)
        code = "def compute(d):\n    return -d['turn'].rolling(20).mean()\n"
        (root / "workspace" / "factor.py").write_bytes(code.encode("utf-8"))
        (root / "workspace" / "notes.md").write_text("Long post-hoc notes written AFTER eval..." * 20, encoding="utf-8")
        (root / "workspace" / "report.md").write_text("exp1 mean_ic = 0.04\nexp2 excess_1x = 2.00%\nlimitations\n", encoding="utf-8")
        import hashlib
        sha = hashlib.sha256(code.encode("utf-8")).hexdigest()
        r1 = sign_receipt_payload({"receipt_version": RECEIPT_VERSION, "run_id": "posthoc", "task_id": "t2", "receipt_kind": "factor_evaluation", "experiment_id": "exp1", "factor_code_sha256": sha[:16], "panel_sha256": "psha", "panel_kind": "synthetic", "nonce": "n1" * 10, "expires_at": 2e9, "status": "ok", "causality": {"passed": True}, "statistics": {"days": 200, "mean_rank_ic": 0.04}}, key)
        r2 = sign_receipt_payload({"receipt_version": RECEIPT_VERSION, "run_id": "posthoc", "task_id": "t2", "receipt_kind": "strategy_backtest", "experiment_id": "exp2", "factor_code_sha256": sha[:16], "panel_sha256": "psha", "panel_kind": "synthetic", "nonce": "n2" * 10, "expires_at": 2e9, "status": "ok", "backtest": {"fee_1x": {"Ann_Excess": 0.02, "IR": 0.5, "Ann_OneWay_Turnover": 2.0, "ExPost_Beta": 0.8}, "fee_0x_ann_excess": 0.03, "fee_2x_ann_excess": 0.01}}, key)
        save(root / "receipts/exp1.json", r1); (root / "receipts/exp1.py").write_bytes(code.encode("utf-8"))
        save(root / "receipts/exp2.json", r2); (root / "receipts/exp2.py").write_bytes(code.encode("utf-8"))
        save(root / "workspace/claims.json", {"evidence_citations": [
            {"experiment_id": "exp1", "metric_name": "mean_ic", "signed_value": 0.04, "unit": "decimal", "data_snapshot": "psha", "source_code_hash": sha[:16], "receipt_fingerprint": fingerprint(r1)},
            {"experiment_id": "exp2", "metric_name": "excess_1x", "signed_value": 2.0, "unit": "percent", "data_snapshot": "psha", "source_code_hash": sha[:16], "receipt_fingerprint": fingerprint(r2)},
        ]})
        save(root / "state.json", {
            "run": "posthoc", "task_id": "t2", "arm": "B1", "run_mode": "autonomous_cloud_model",
            "panel_sha256": "psha", "status": "report_available", "calls": 5, "limit": 24, "elapsed": 20.0,
            "model_wait_s": 5.0, "cny": 0.1,
            "preregistration": {"preregistered_before_first_eval": False},
            "tools": [
                {"name": "/evaluate", "experiment": "exp1", "code": sha, "source": fingerprint(r1), "status": "ok"},
                {"name": "/backtest", "experiment": "exp2", "code": sha, "source": fingerprint(r2), "status": "ok"},
            ],
        })
        acc = evaluate_session_acceptance_g(root, task_spec={"kind": "open_discovery"})
        assert acc["stages"]["3_engineering_evidence_verified"] is True
        assert acc["stages"]["4_financial_methodology_verified"] is False
        assert acc["stages"]["5_independent_semantic_review"] == "pending_blind_review"
        assert acc["valid_complete"] is False
        assert "open_discovery_requirement_unmet:control_plane_preregistered_before_first_eval" in acc["methodology_deficiencies"]


def test_3_3_task_paired_pilot_catches_100pct_b1_s_disagreement_and_integrity():
    def _mk(tid, arm, valid, mode="autonomous_cloud_model"):
        return {
            "state": {"run": f"{tid}-{arm}", "task_id": tid, "arm": arm, "run_mode": mode, "model": "deepseek-ai/DeepSeek-V4.1-Flash", "panel_sha256": "p1", "limit": 24, "max_seconds": 1200, "cny": 0.5, "elapsed": 100.0},
            "acceptance": {"valid_complete": bool(valid), "stages": {"1_tool_execution_ok": True, "2_research_assets_generated": True, "3_engineering_evidence_verified": bool(valid), "4_financial_methodology_verified": bool(valid)}},
        }

    # Exact Section 3.3 counterexample: Task1(B0=0,B1=1,S=0), Task2(B0=0,B1=0,S=1) -> B1/S disagreement MUST be 100%!
    recs = [
        _mk("t1", "B0", 0), _mk("t1", "B1", 1), _mk("t1", "S", 0),
        _mk("t2", "B0", 0), _mk("t2", "B1", 0), _mk("t2", "S", 1),
    ]
    res = summarize_pilot_task_paired(recs, expected_tasks=["t1", "t2"])
    assert res["integrity_valid"] is True
    assert res["b1_s_task_disagreement_rate"] == 1.0
    assert res["b1_vs_s"]["per_task"]["t1"]["abs_valid_diff"] == 1
    assert res["b1_vs_s"]["per_task"]["t2"]["abs_valid_diff"] == 1
    assert res["b1_vs_s"]["contingency"] == {"solo_B1_wins": 1, "solo_S_wins": 1, "both_pass": 0, "both_fail": 0}

    # Incomplete / mixed-mode set MUST block formal comparison
    bad_res = summarize_pilot_task_paired(recs[:-1], expected_tasks=["t1", "t2"])
    assert bad_res["formal_comparison_allowed"] is False
    assert len(bad_res["missing_runs"]) == 1


def test_3_4_data_billing_loopback_catalog_and_export_drift_controls():
    # 1. Strict loopback check blocks prefix spoofing!
    assert is_strict_loopback_endpoint("http://127.0.0.1:8080/v1") is True
    assert is_strict_loopback_endpoint("http://localhost:8080/v1") is True
    assert is_strict_loopback_endpoint("http://[::1]:8080/v1") is True
    assert is_strict_loopback_endpoint("http://localhost.evil.com/v1") is False
    assert is_strict_loopback_endpoint("http://127.0.0.1.attacker.com/v1") is False
    assert is_strict_loopback_endpoint("http://user:pass@127.0.0.1:8080/v1") is False

    # 2. synthetic_only MUST block real_16y receipts in project_v3!
    key = secrets.token_bytes(32)
    real_rec = sign_receipt_payload({"receipt_version": RECEIPT_VERSION, "run_id": "r1", "task_id": "open", "receipt_kind": "factor_evaluation", "experiment_id": "exp1", "panel_kind": "real_16y", "factor_code_sha256": "a" * 16, "nonce": "n" * 20, "expires_at": 2e9, "status": "ok", "statistics": {"mean_rank_ic": 0.03}}, key)
    body = {"model": "local-replay", "messages": [{"role": "tool", "tool_call_id": "t1", "content": RECEIPT_PREFIX + json.dumps(real_rec)}]}
    with pytest.raises(PermissionError, match="synthetic_only"):
        project_v3(body, key, "r1", "open", {}, {fingerprint(real_rec): "a" * 64}, egress_scope="synthetic_only")

    # 3. Catalog unavailable MUST block cloud calls!
    with pytest.raises(PermissionError, match="catalog unreachable"):
        verify_model_available_in_catalog("deepseek-ai/DeepSeek-V4.1-Flash", catalog_fn=lambda c: {"reachable": False, "error": "down"})

    # 4. Shared ledger: refuses duplicate settlement, holds conservative cost on partial usage / missing identity, trips breaker on identity mismatch!
    cfg = load_cfg()
    payload = {"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 512}
    with tempfile.TemporaryDirectory() as td:
        led = SharedBillingLedgerG(db_path=Path(td) / "shared.sqlite3", global_cap_cny=10.0, per_run_cap_cny=1.5, cfg=cfg)
        r1 = led.reserve(run_id="r1", chain_id="c1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)
        s1 = led.settle(run_id="r1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", usage={"prompt_tokens": 100, "completion_tokens": 0}, observed_models=["deepseek-ai/DeepSeek-V4.1-Flash"], status="ok")
        assert s1["state"] == "uncertain_partial_usage" and s1["charged_micro"] == r1["reserved_micro"]
        with pytest.raises(ValueError, match="Duplicate settlement"):
            led.settle(run_id="r1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", usage={"prompt_tokens": 100, "completion_tokens": 20}, observed_models=["deepseek-ai/DeepSeek-V4.1-Flash"])

        led.reserve(run_id="r1", chain_id="c1", attempt_index=2, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)
        s2 = led.settle(run_id="r1", attempt_index=2, model_id="deepseek-ai/DeepSeek-V4.1-Flash", usage={"prompt_tokens": 100, "completion_tokens": 50}, observed_models=["wrong/model"], status="ok")
        assert s2["breaker_tripped"] is True and s2["state"] == "identity_mismatch"


def test_7_3_real_b2_candidate_loading_behavioral_effect_and_export_recheck():
    # Frozen baselines untouched
    assert pack_harness_dir(AGENTS_H0)[1] == H0_HASH
    assert pack_harness_dir(ROOT / "agents/p05c/r1_shadow")[1] == R1_SHADOW_HASH
    assert pack_harness_dir(D0)[1] == D0_HASH

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        cand = tdir / "b2_cand"
        shutil.copytree(D0, cand)
        ext_p = cand / "extensions" / "qe-harness-p05c.ts"
        ext_p.write_text(ext_p.read_text(encoding="utf-8").replace("[harness-r0c]", "[B2-LOADED-ACTIVE]"), encoding="utf-8")
        save(cand / "memory_policy.json", {"enabled": True, "top_k": 4})

        root = prepare_session_g(
            name="b2-load-test",
            question="Verify B2 loads independent candidate directory",
            arm="B2",
            run_mode="mock_sse_replay",
            egress_scope="synthetic_only",
            candidate_dir=cand,
            base_dir=tdir / "work",
        )
        st = read(root / "state.json")
        assert st["harness_loading"]["loaded_bundle_sha256"] != D0_HASH
        assert "memory_policy.json" in st["harness_loading"]["loaded_harness_files"]
        assert st["harness_loading"]["memory_policy"]["top_k"] == 4
        assert "[B2-LOADED-ACTIVE]" in (root / "config" / "ext.ts").read_text(encoding="utf-8")

        # Real Docker Node/TS behavioral test proves B2's loaded extension changes actual runtime telemetry output!
        bres = run_pi_extension_behavioral_tests(root / "config" / "ext.ts")
        assert bres["all_passed"] is True, bres
        assert "[B2-LOADED-ACTIVE]" in bres["results"]["test2_normal_and_recovery"]["excerpt"]

        # Section 3.4 #9: Post-hoc workspace edit MUST invalidate stale status on export!
        (root / "workspace" / "report.md").write_text("edited after finish", encoding="utf-8")
        st["snapshot"] = "old_snapshot_hash_before_edit"
        save(root / "state.json", st)
        exp_man = export_research_bundle_g(root, tdir / "exported")
        assert exp_man["workspace_drifted_after_completion"] is True
        assert exp_man["valid_complete"] is False
        assert exp_man["acceptance_status"] == "invalidated_workspace_drift_after_completion"


def test_delivery_v3_ignores_non_line_prefix_receipt_literal():
    """Regression: `cat /evaluate.py` prints Python code containing `'QE_TRUSTED_RECEIPT_JSON:'` inline, NOT a receipt."""
    from quantevo.p05g.delivery_v3 import project_v3

    key = b"test-secret-key-32-bytes-0000001"
    body = {
        "model": "local-replay",
        "messages": [
            {"role": "user", "content": "Inspect /evaluate.py"},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "bash", "arguments": "{\"command\":\"cat /evaluate.py\"}"}}],
            },
            {
                "role": "tool",
                "tool_call_id": "c1",
                "content": "import json\nprint('QE_TRUSTED_RECEIPT_JSON:'+json.dumps(item))\n",
            },
        ],
    }
    clean, ev = project_v3(
        body,
        key,
        "run-reg",
        "task1",
        {},
        {},
        egress_scope="signed_aggregate_only",
        allowed_models={"local-replay"},
        digest=True,
    )
    assert ev == {}
    assert len(clean["messages"]) == 3


def test_pilot_kb_sanitization_blocks_task1_and_p05e_answer_leakage():
    """Section 5 anti-leakage: B1/S memory KB must NOT expose historical Task-1 or P05-E conclusions/numbers."""
    from quantevo.p05c.memory_v2 import DualMemoryStore
    from quantevo.p05g.runtime import prepare_session_g

    with tempfile.TemporaryDirectory() as td:
        root = prepare_session_g(
            name="kb-noleak-test",
            question="Task 1 test",
            arm="B1",
            run_mode="mock_sse_replay",
            egress_scope="synthetic_only",
            base_dir=Path(td),
        )
        store = DualMemoryStore(root / "memory", read_only=True)
        blob = json.dumps(store.load_financial(), ensure_ascii=False).lower()
        for forbidden in ("low_turn60", "ew_50_50", "b25ee50d", "0.04237", "open_buy", "开盘买压"):
            assert forbidden not in blob, f"Leaked forbidden token in KB: {forbidden}"
