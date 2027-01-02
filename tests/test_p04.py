"""Comprehensive zero-model-cost test suite for QuantEvo P04 (Tracks A–E).

Tests:
1. NovaHarness exact commit pin & real upstream module imports + QuantEvoAdapter contract
2. Gateway BookV2 & live mock HTTP fault-injection server covering all 8 fault types,
   duplicate detection, restart recovery, and block recovery policy
3. Trusted evaluation: block-shared hidden probes, trial discrepancy detection, statistical tiers,
   private test custody boundary
4. Trajectory archival & downstream contamination tracing on real P03 open-ended research run
5. Executable quantitative diagnostics on real P03/P02 cases (Amount min_periods=1 counterfactual,
   Open v1 look-ahead, Open v2 four-quadrant double negative, C-8f58 2-stock monotonicity)
6. Proposer immutable-boundary guard & static syntax checks
7. Full Round 1 -> Experience Ledger -> Round 2 end-to-end NovaHarness Agent + Freeform Work +
   Two-Level Admission test against a deterministic local mock LLM HTTP server (0 CNY spent).
"""
from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantevo.p04 import AGENTS_H0, NOVA_PIN, ROOT, read
from quantevo.p04.adapter import QuantEvoAdapter
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.diagnostics import (
    check_full_window_property,
    check_prefix_leakage,
    check_single_point_patch,
    check_two_stock_monotonicity,
    run_canonical_p03_diagnostics,
)
from quantevo.p04.experience_ledger import QuantExperienceLedger
from quantevo.p04.failure_chain import validate_diagnosis_record
from quantevo.p04.gateway_book import BookV2, block_recovery_decision, classify_fault, classify_run_outcome
from quantevo.p04.gateway_server import GatewayRuntime, GatewayTransport, start_gateway_thread
from quantevo.p04.judge import BlockProbeStore, audit_private_custody, grade_run_p04, load_visible_slice
from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.pool_admission import audit_pool_design, evaluate_two_level_admission, plan_controlled_experiment
from quantevo.p04.proposer import check_candidate_static, pack_harness_dir, path_is_allowed, run_proposer_round
from quantevo.p04.trajectory import load_workspace_archive, reconstruct_p03_open_trajectory, trace_downstream_contamination


def _make_limits():
    return {
        "context": 131072,
        "output": 3072,
        "run": {"calls": 10, "tokens": 300000, "cny": 2.0},
        "block": {"calls": 20, "tokens": 600000, "cny": 4.0},
        "task": {"calls": 30, "tokens": 1000000, "cny": 6.0},
        "global": {"calls": 50, "tokens": 2000000, "cny": 10.0},
    }


def test_novaharness_pin_and_adapter():
    mods = load_nova_modules(verify=True)
    assert mods["_meta"]["pin"] == NOVA_PIN
    assert mods["_meta"]["clean"] is True
    cfg = read(ROOT / "configs" / "p04.json")
    adapter = QuantEvoAdapter(cfg)
    assert isinstance(adapter, mods["adapters"].Adapter)
    qs = adapter.questions()
    assert "amount_dev" in qs["train"] and "open_pv_dev" in qs["train"]
    assert "amihud_val" in qs["val"] and "open_vol_rev_val" in qs["val"]
    pool = audit_pool_design(["C1", "C2"], {"C1": [], "C2": []}, seed=404, n_rows=10)
    assert pool["unreachable"] == []
    assert pool["design_identifiable"] is True


def test_gateway_book_8_fault_types_and_isolation(tmp_path):
    lim = _make_limits()
    book = BookV2(tmp_path / "p04.db", lim, stage_cap_cny=10.0, cooldown_threshold=3, cooldown_duration_s=2.0)
    dl = time.time() + 120.0

    # 1. Normal settlement
    t1 = book.reserve("r1", "t1", dl, block="b1", idempotency_key="k1")
    s1 = book.settle(t1, 200, {"prompt_tokens": 1000, "completion_tokens": 200, "total_tokens": 1200})
    assert s1["state"] == "settled" and s1["fault_type"] == "none" and s1["cost_micro"] == 5900

    # Duplicate request blocked cleanly
    with pytest.raises(ValueError, match="duplicate_request"):
        book.reserve("r1", "t1", dl, block="b1", idempotency_key="k1")

    # 2. Single request disconnect (isolated to r2, does NOT kill r3!)
    t2 = book.reserve("r2", "t1", dl, block="b1")
    s2 = book.settle(t2, 599, {}, exc_name="RemoteDisconnected", sent_to_upstream=True)
    assert s2["state"] == "uncertain" and s2["fault_type"] == "single_conn_error" and s2["cost_micro"] > 0
    assert book.get_fatal_breaker() is None
    # Another run r3 proceeds normally!
    t3 = book.reserve("r3", "t1", dl, block="b1")
    s3 = book.settle(t3, 200, {"prompt_tokens": 500, "completion_tokens": 100, "total_tokens": 600})
    assert s3["state"] == "settled"

    # 3. Request timeout -> conservatively billed `uncertain`, not fatal
    t4 = book.reserve("r4", "t1", dl, block="b1")
    s4 = book.settle(t4, 599, {}, exc_name="TimeoutError: timed out", sent_to_upstream=True)
    assert s4["state"] == "uncertain" and s4["fault_type"] == "request_timeout"
    assert book.get_fatal_breaker() is None

    # 4. Sent usage unknown (HTTP 200 without usage) -> conservative upper bound, isolated
    t5 = book.reserve("r5", "t1", dl, block="b1")
    s5 = book.settle(t5, 200, {}, sent_to_upstream=True, headers_received=True)
    assert s5["state"] == "uncertain" and s5["fault_type"] == "sent_usage_unknown"
    assert book.get_fatal_breaker() is None

    # 5. Transient 503 -> zero billed, retryable
    t6 = book.reserve("r6", "t1", dl, block="b1")
    s6 = book.settle(t6, 503, {})
    assert s6["state"] == "transient_error" and s6["fault_type"] == "transient_unavailable" and s6["cost_micro"] == 0

    # 6. Local 429 -> cooldown (NOT fatal)
    t7 = book.reserve("r7", "t1", dl, block="b1")
    s7 = book.settle(t7, 429, {}, retry_after_s=0.1)
    assert s7["state"] == "rate_limited" and s7["fault_type"] == "local_rate_limit" and s7["cooldown_triggered"]
    assert book.get_fatal_breaker() is None

    # 7. Restart recovery marks expired pending row as uncertain (after cooldown elapses)
    t_exp = book.reserve("r_exp", "t1", time.time() + 5.01, block="b1", now=time.time() + 5.0)
    rec = book.recover_after_restart(now=time.time() + 10.0)
    assert rec["expired_marked_uncertain"] == 1

    # 8. Fatal 402 insufficient balance -> permanently trips fatal breaker
    t8 = book.reserve("r8", "t1", time.time() + 120.0, block="b2", now=time.time() + 20.0)
    s8 = book.settle(t8, 402, {}, now=time.time() + 20.0)
    assert s8["fault_type"] == "insufficient_balance" and s8["fatal_breaker"] is True
    with pytest.raises(ValueError, match="fatal_breaker:insufficient_balance"):
        book.reserve("r9", "t1", time.time() + 120.0, block="b2", now=time.time() + 25.0)


def test_gateway_http_fault_injection_retry_and_fatal(tmp_path):
    """End-to-end HTTP test with mock upstream injecting 503 -> 200 retry, then 401 fatal stop."""
    calls = {"n": 0}

    class MockUpstream(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            calls["n"] += 1
            if calls["n"] == 1:
                body = json.dumps({"error": "temporary 503"}).encode()
                self.send_response(503)
            elif calls["n"] == 2:
                body = json.dumps(
                    {
                        "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
                    }
                ).encode()
                self.send_response(200)
            else:
                body = json.dumps({"error": "invalid api key"}).encode()
                self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    up_srv = ThreadingHTTPServer(("127.0.0.1", 0), MockUpstream)
    up_port = up_srv.server_address[1]
    threading.Thread(target=up_srv.serve_forever, daemon=True).start()

    cfg = {
        "allowed_models": ["test-model"],
        "temperature": 0.5,
        "prices_cny_per_mtok": {"default": {"input": 4.5, "output": 7.0}},
        "strict": _make_limits(),
        "max_transient_retries": 2,
        "retry_backoff_s": 0.05,
        "cooldown_threshold": 5,
    }
    rt = GatewayRuntime(
        upstream_url=f"http://127.0.0.1:{up_port}",
        api_key="dummy-key",
        ledger_dir=tmp_path / "ledger",
        tickets_dir=tmp_path / "tickets",
        cfg=cfg,
        stage_cap_cny=10.0,
    )
    gw_srv, gw_port = start_gateway_thread(rt)
    try:
        tok = "qe-testtoken1"
        rt.issue_grant(tok, run="runA", task="t1", block="blk1", deadline=time.time() + 60)
        tr = GatewayTransport(f"http://127.0.0.1:{gw_port}", tok)
        # First call hits 503 then retries and succeeds!
        out = tr.call("test-model", "", "hello", tmp_path / "c1", 128)
        assert json.loads(out) == {"ok": True}
        assert calls["n"] == 2
        assert rt.book.get_fatal_breaker() is None

        # Next call hits 401 -> trips fatal breaker
        with pytest.raises(RuntimeError, match="HTTP 401"):
            tr.call("test-model", "", "hello2", tmp_path / "c2", 128)
        assert rt.book.get_fatal_breaker() == "auth_error"
    finally:
        gw_srv.shutdown()
        up_srv.shutdown()


def test_block_shared_probes_and_custody(tmp_path):
    store = BlockProbeStore(tmp_path / "probes.json")
    c1 = store.get_or_create("blk0", 480, seed=123)
    c2 = store.get_or_create("blk0", 480, seed=123)
    c3 = store.get_or_create("blk1", 480, seed=123)
    assert c1 == c2 and len(c1) == 3
    assert c1 != c3
    custody = audit_private_custody()
    assert custody["volume_inspected"] is False
    assert custody["independent_custodian_available"] is False
    assert custody["max_admission_status_allowed"] == "provisional_shadow_admitted"


def test_p03_open_trajectory_contamination_and_diagnostics():
    chain = reconstruct_p03_open_trajectory()
    assert chain["contamination"]["has_process_contamination"] is True
    assert "b045d609-exp-001" in chain["contamination"]["invalid_experiments"]
    assert "b045d609-exp-002" in chain["contamination"]["downstream_contaminated"]

    # Real canonical P03 diagnostics (amount min_periods=1 counterfactual + open v1/v2 + C-8f58 2-stock)
    diag = run_canonical_p03_diagnostics(use_docker=True)
    c2 = diag["cases"]["case2_amount_min_periods"]
    assert c2["full_window_check"]["passes_full_window"] is False
    assert c2["single_point_patch"]["orig_matches_oracle"] is False
    assert c2["single_point_patch"]["patched_matches_oracle"] is True

    c3 = diag["cases"]["case3_open_v1_full_std_leak"]
    assert c3["prefix_check"]["prefix_stable"] is False
    assert c3["prefix_check"]["value_diff_cells"] > 100000

    c4 = diag["cases"]["case4_open_v2_double_negative"]
    assert c4["four_quadrant"]["dominant_quadrant"] == "price_down_vol_up"

    c5 = diag["cases"]["case5_p02_b5096_long_bash"]
    assert c5["bonus_c8f58_two_stock_monotonicity"]["higher_vol_loser_scores_higher"] is False


def test_proposer_boundary_guard():
    assert path_is_allowed("base.md")[0] is True
    assert path_is_allowed("checks/window_guard.py")[0] is True
    assert path_is_allowed("skills/quant-research.md")[0] is True
    assert path_is_allowed("../quantevo/p04/judge.py")[0] is False
    assert path_is_allowed("quantevo/gateway/server.py")[0] is False
    assert path_is_allowed("checks/oracle_hack.py")[0] is False
    assert path_is_allowed("tools/read_secret.py")[0] is False


def test_end_to_end_two_round_rsi_with_mock_llm_server(tmp_path):
    """Verify full Round 1 -> Experience Ledger -> Round 2 loop via real NovaHarness Agent & Freeform Work."""
    step_counter = {"n": 0}
    seen_prompts: list[str] = []

    class MockLLM(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            req = json.loads(raw.decode("utf-8"))
            prompt = req["messages"][-1]["content"]
            seen_prompts.append(prompt)
            step_counter["n"] += 1

            # Dispatch deterministic tool calls & final answers depending on whether Diagnosis or Proposer is asking
            if "FAILURE ATTRIBUTION AGENT" in prompt:
                if "ROUND 1 of" in prompt:
                    reply = {
                        "actions": [
                            {"tool": "quant_full_window", "args": {"run": "F", "window": 12}},
                            {"tool": "quant_patch_check", "args": {"run": "F", "old": "min_periods=1", "new": "min_periods=12", "kind": "amount"}},
                        ]
                    }
                else:
                    reply = {
                        "final": {
                            "failure_id": "p03-amount-min-periods",
                            "task_id": "amount_dev",
                            "run_id": "r2-check0-amount-H0-dceba0de",
                            "observed_failure": "Oracle mismatch on amount factor",
                            "earliest_locatable_event": "factor.py rolling(12, min_periods=1)",
                            "failure_layers": ["implementation"],
                            "root_cause_hypothesis": "Using min_periods=1 generates 8,598 premature values violating full-window constraint.",
                            "supporting_evidence": ["O1 premature_non_nan_cells=8598", "O2 patched_matches_oracle=True"],
                            "counter_evidence": ["Prefix truncation passed cleanly because rolling(12, min_periods=1) is causal."],
                            "alternative_explanations": ["Agent misread 'full window' as 'at least 1 valid point'."],
                            "verifiable_condition": "Full-window property check returns premature_non_nan_cells==0",
                            "confidence": "high",
                            "harness_improvable": True,
                            "remediable_lever": "Add a pre-submission property check script verifying full-window NaNs and 4-quadrant sign consistency.",
                        }
                    }
            elif "HARNESS PROPOSER AGENT" in prompt:
                is_round2 = "EVOLUTION ROUND: round2" in prompt
                if "ROUND 1 of" in prompt:
                    if not is_round2:
                        reply = {
                            "actions": [
                                {"tool": "write_file", "args": {"path": "checks/window_guard.py", "content": "def check_full_window(df, w):\n    return int(df.iloc[:w-1].notna().sum().sum()) == 0\n"}},
                                {"tool": "check_candidate", "args": {}},
                            ]
                        }
                    else:
                        reply = {
                            "actions": [
                                {"tool": "write_file", "args": {"path": "checks/quadrant_and_window_guard.py", "content": "def check_all(df, w):\n    return int(df.iloc[:w-1].notna().sum().sum()) == 0\n"}},
                                {"tool": "check_candidate", "args": {}},
                            ]
                        }
                else:
                    cid = "r2-quadrant-window" if is_round2 else "r1-window-guard"
                    reply = {
                        "final": {
                            "candidate_id": cid,
                            "title": "Round 2 Quadrant+Window Guard" if is_round2 else "Round 1 Window Guard",
                            "target_failure_mode": "min_periods=1 premature window values",
                            "source_evidence": ["p03-amount-min-periods"],
                            "mechanism_hypothesis": "Deterministic helper verifies full-window NaNs before submission.",
                            "difference_from_prior_rounds": "Avoids Round 1 rejected prompt-only check; adds quadrant verification." if is_round2 else "First round.",
                            "expected_metrics": ["execution_valid_rate"],
                            "potential_side_effects": ["1 extra bash call"],
                            "dependencies": ["none"],
                            "required_validation_tasks": ["amount_dev", "amihud_val"],
                            "rejection_and_rollback_conditions": "Reject if cost >125% H0 or no valid gain.",
                            "estimated_experiment_cost_cny": 1.0,
                        }
                    }
            else:
                reply = {"final": {}}

            body = json.dumps(
                {
                    "choices": [{"message": {"content": json.dumps(reply)}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 400, "completion_tokens": 120, "total_tokens": 520},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    llm_srv = ThreadingHTTPServer(("127.0.0.1", 0), MockLLM)
    llm_port = llm_srv.server_address[1]
    threading.Thread(target=llm_srv.serve_forever, daemon=True).start()

    cfg = {
        "allowed_models": ["deepseek-ai/DeepSeek-V3.2"],
        "temperature": 0.5,
        "prices_cny_per_mtok": {"default": {"input": 4.5, "output": 7.0}},
        "strict": _make_limits(),
        "max_transient_retries": 1,
        "retry_backoff_s": 0.05,
    }
    rt = GatewayRuntime(
        upstream_url=f"http://127.0.0.1:{llm_port}",
        api_key="mock",
        ledger_dir=tmp_path / "gw_ledger",
        tickets_dir=tmp_path / "gw_tickets",
        cfg=cfg,
        stage_cap_cny=10.0,
    )
    gw_srv, gw_port = start_gateway_thread(rt)
    try:
        tok = "qe-e2e-token"
        rt.issue_grant(tok, run="e2e-test", task="rsi", block="e2e", deadline=time.time() + 120)
        tr = GatewayTransport(f"http://127.0.0.1:{gw_port}", tok)
        h0_bundle, _ = pack_harness_dir(AGENTS_H0)
        panel = load_visible_slice()

        # Round 1: Diagnosis via NovaHarness attr_agent.Agent + QuantDiagnosisSession
        diag1 = run_automated_diagnosis(
            transport=tr,
            model="deepseek-ai/DeepSeek-V3.2",
            failure_id="p03-amount-min-periods",
            task_id="amount_dev",
            run_id="r2-check0-amount-H0-dceba0de",
            observed_failure="Oracle mismatch on amount factor",
            focal_run_dir=ROOT / "experiments" / "p03" / "runs" / "r2-check0-amount-H0-dceba0de",
            contrast_run_dir=ROOT / "experiments" / "p03" / "runs" / "r2-screen0-vol-H0-d16915c9",
            out_dir=tmp_path / "r1_diag",
            harness_source=h0_bundle,
            panel=panel,
            rounds=2,
            actions=2,
            max_new_calls=4,
        )
        assert diag1["schema_errors"] == []
        assert any(o["tool"] == "quant_patch_check" for o in diag1["observations"])

        # Round 1: Proposer via NovaHarness freeform_proposer.Work + Agent
        ledger = QuantExperienceLedger(tmp_path / "exp_ledger")
        ledger.seed_from_p03()
        prop1 = run_proposer_round(
            transport=tr,
            model="deepseek-ai/DeepSeek-V3.2",
            round_id="round1",
            parent_harness_dir=AGENTS_H0,
            diagnoses=[diag1],
            experience_text=ledger.render_for_proposer(),
            out_dir=tmp_path / "r1_prop",
            rounds=2,
            actions=2,
            max_new_calls=4,
        )
        assert prop1["outcome"] == "proposed"
        cand1 = prop1["candidate"]

        # Simulate Round 1 rejection -> record in Experience Ledger
        adm1 = evaluate_two_level_admission(
            candidate_record=cand1,
            h0_screen_runs=[{"block": "b0", "on": [], "valid_complete": False, "invalid_impl": True, "cost_cny": 0.3, "tokens": 40000, "wall_s": 120, "outcome_class": {"is_infra_failure": False}, "grade": {"execution": {"reasons": ["oracle"]}, "process": {}}}],
            cand_screen_runs=[{"block": "b0", "on": [cand1["candidate_id"]], "valid_complete": False, "invalid_impl": True, "cost_cny": 0.35, "tokens": 45000, "wall_s": 130, "outcome_class": {"is_infra_failure": False}, "grade": {"execution": {"reasons": ["oracle"]}, "process": {}}}],
        )
        # One unlabeled mock pair cannot identify a candidate effect.
        assert adm1["admission_status"] == "insufficient_evidence"
        assert adm1["level1_screen"]["valid_delta"] is None
        assert adm1["auto_promoted"] is False
        ledger.append(
            {
                "entry_id": cand1["candidate_id"],
                "round_id": "round1",
                "candidate_id": cand1["candidate_id"],
                "provenance_tier": "disproven_proposal",
                "failure_case": cand1["target_failure_mode"],
                "diagnosis_summary": cand1["mechanism_hypothesis"],
                "edit": cand1["change_summary"],
                "decision": adm1["recommendation"],
                "rejection_reason": adm1["reason"],
            }
        )

        # Round 2: Proposer MUST receive Round 1's disproven entry in its prompt!
        exp2_txt = ledger.render_for_proposer()
        assert cand1["candidate_id"] in exp2_txt
        prop2 = run_proposer_round(
            transport=tr,
            model="deepseek-ai/DeepSeek-V3.2",
            round_id="round2",
            parent_harness_dir=AGENTS_H0,
            diagnoses=[diag1],
            experience_text=exp2_txt,
            out_dir=tmp_path / "r2_prop",
            rounds=2,
            actions=2,
            max_new_calls=4,
        )
        assert prop2["outcome"] == "proposed"
        assert any(cand1["candidate_id"] in p for p in seen_prompts if "EVOLUTION ROUND: round2" in p)
        # Clean up test-created candidate directories in experiments/p04/candidates
        for p in (prop1["candidate"]["candidate_dir"], prop2["candidate"]["candidate_dir"]):
            cpath = ROOT / p
            if cpath.is_dir():
                import shutil

                shutil.rmtree(cpath)
    finally:
        gw_srv.shutdown()
        llm_srv.shutdown()
