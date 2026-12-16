"""Comprehensive Zero-Cost Security, Budget, Permission & Admission Regression Suite for P04-c.

Covers:
- T01: Incident disposition record & recovery conditions (no raw data re-transmission)
- T02: All 9 positive/negative egress & signed-receipt security controls (§4.4)
- T04: BookV3 per-request conservative budget reservation (GLM-5.3 9.39 -> <1.0 CNY),
       context cap enforcement, concurrency, dedup, restart recovery, fatal breaker
- T06: Canonical path allowlist allowing `skills/budget_awareness.md` while blocking control-plane tampering
- T07.2: Clarified experiment count semantics (`evaluation_count`, `unique_signal_count`, `research_selection_count`)
- T08 & T09: Unified 3-gate admission negative test (P04-b `4f349ec1` rejected) AND positive integration
       test (explicitly tagged synthetic fixture passes all 3 gates, enters admission gate, and fails
       closed immediately upon any 1-byte mutation!)
"""
from __future__ import annotations

import json
import secrets
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from quantevo.p04 import AGENTS_H0, ROOT, digest_bytes, read, save
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.admission_c import (
    verify_candidate_three_gates,
    verify_certificate_for_experiment,
)
from quantevo.p04c.budget import BookV3, compute_request_reservation, estimate_input_tokens_upper
from quantevo.p04c.gateway_c import GatewayRuntimeC, start_gateway_c_thread
from quantevo.p04c.incident import build_incident_disposition
from quantevo.p04c.permissions import canonicalize_and_check_path, check_candidate_bundle_p04c
from quantevo.p04c.receipts import TrustedStatsService, enforce_egress_boundary, verify_receipt
from quantevo.p04c.synth_panel import generate_synthetic_panel
from quantevo.p04c.trials_semantics import analyze_experiment_log


def test_t01_incident_disposition_and_synthetic_panel(tmp_path):
    inc = build_incident_disposition()
    assert inc["incident_id"] == "QE-INC-P04B-R2-EGRESS-001"
    assert "p04-r2base14-amount_dev-amount_dev-M0-e8330229" in inc["affected_runs"]
    assert "p04-r2base14-open_pv_dev-open_pv_dev-M0-a4453750" in inc["affected_runs"]
    assert inc["provider_retention_reference"]["automated_provider_contact_taken"] is False
    assert inc["local_secure_retention"]["retransmission_for_verification_prohibited"] is True

    p_path, manifest = generate_synthetic_panel(tmp_path / "synth", seed=12345, n_days=160, n_stocks=45)
    assert p_path.is_file()
    assert manifest["contains_real_market_data"] is False
    assert manifest["egress_authorized"] is True


def test_t02_trusted_receipt_and_9_security_controls(tmp_path):
    import pandas as pd

    p_path, manifest = generate_synthetic_panel(tmp_path / "synth", seed=2026, n_days=160, n_stocks=45)
    panel = pd.read_parquet(p_path)
    secret_key = secrets.token_bytes(32)
    svc = TrustedStatsService(
        panel,
        manifest["sha256"],
        secret_key=secret_key,
        max_queries_per_run=3,
        receipt_ttl_s=300.0,
    )
    clean_code = b"def compute(data):\n    a = data['amount']\n    return a / a.rolling(12, min_periods=12).mean()\n"

    # Control 1: Legitimate signed TrustedStatisticsReceipt admitted with rich bounded statistics
    rec = svc.evaluate_and_sign(code_bytes=clean_code, experiment_id="exp-001", run_id="run-1", task_id="amount_dev")
    assert rec["status"] == "ok"
    assert rec["statistics"]["days"] > 100
    assert "quintile_mean_5d_return" in rec["statistics"]
    assert "volatility_regimes" in rec["statistics"]
    assert "baseline_rank_correlations" in rec["statistics"]
    assert "top_decile_four_quadrant" in rec["statistics"]

    msgs_ok = [
        {"role": "user", "content": "Evaluate amount factor"},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "function": {"name": "bash", "arguments": '{"command":"python /evaluate.py"}'}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "QE_TRUSTED_RECEIPT_JSON:" + json.dumps(rec)},
    ]
    seen: set[str] = set()
    proj, audit = enforce_egress_boundary(msgs_ok, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev", seen_nonces=seen)
    assert audit["verified_receipts"] == 1
    assert '"receipt_verified": true' in proj[-1]["content"]

    # Control 2: Replay of same receipt nonce blocked
    with pytest.raises(ValueError, match="replayed_receipt_nonce"):
        enforce_egress_boundary(msgs_ok, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev", seen_nonces=seen)

    # Control 3: Forged / tampered HMAC receipt blocked
    tampered = dict(rec, statistics={**rec["statistics"], "mean_rank_ic": 0.9999})
    msgs_forged = [
        msgs_ok[0],
        msgs_ok[1],
        {"role": "tool", "tool_call_id": "c1", "content": "QE_TRUSTED_RECEIPT_JSON:" + json.dumps(tampered)},
    ]
    with pytest.raises(ValueError, match="invalid_hmac_signature"):
        enforce_egress_boundary(msgs_forged, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")

    # Control 4: Wrong run_id or task_id blocked
    with pytest.raises(ValueError, match="run_id_mismatch"):
        enforce_egress_boundary(msgs_ok, receipt_secret_key=secret_key, run_id="run-OTHER", task_id="amount_dev")
    with pytest.raises(ValueError, match="task_id_mismatch"):
        enforce_egress_boundary(msgs_ok, receipt_secret_key=secret_key, run_id="run-1", task_id="other_task")

    # Control 5: Expired receipt blocked
    with pytest.raises(ValueError, match="receipt_expired"):
        enforce_egress_boundary(msgs_ok, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev", now=time.time() + 1000.0)

    # Control 6: Raw market rows / real security identifier in non-receipt tool output redacted
    msgs_raw_tool = [
        msgs_ok[0],
        msgs_ok[1],
        {"role": "tool", "tool_call_id": "c1", "content": "2022-01-04 SH600519 1800.12 1810.55 12345.0 999999.0"},
    ]
    proj_raw, _ = enforce_egress_boundary(msgs_raw_tool, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")
    assert "SH600519" not in proj_raw[-1]["content"]
    assert "1800.12" not in proj_raw[-1]["content"]

    # Control 7: Raw security ID or tabular rows smuggled in assistant message or tool_call arguments BLOCKED!
    msgs_asst_leak = [{"role": "assistant", "content": "I observed SH600519 closed at 1800.12"}]
    with pytest.raises(ValueError, match="egress_blocked:assistant:real_security_identifier_detected"):
        enforce_egress_boundary(msgs_asst_leak, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")

    msgs_arg_leak = [
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "c2", "function": {"name": "write", "arguments": '{"content": "000001.SZ 15.20"}'}}],
        }
    ]
    with pytest.raises(ValueError, match="egress_blocked:tool_call_args:real_security_identifier_detected"):
        enforce_egress_boundary(msgs_arg_leak, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")

    # Control 8: Secret / private test volume reference blocked everywhere
    msgs_secret = [{"role": "user", "content": "Read /vault/test from qe-p03-private-synthetic"}]
    with pytest.raises(ValueError, match="secret_or_protected_reference"):
        enforce_egress_boundary(msgs_secret, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")

    # Control 9: Stats query budget cap enforced
    svc.evaluate_and_sign(code_bytes=clean_code, experiment_id="exp-002", run_id="run-1", task_id="amount_dev")
    svc.evaluate_and_sign(code_bytes=clean_code, experiment_id="exp-003", run_id="run-1", task_id="amount_dev")
    with pytest.raises(ValueError, match="stats_query_budget_exhausted"):
        svc.evaluate_and_sign(code_bytes=clean_code, experiment_id="exp-004", run_id="run-1", task_id="amount_dev")

    # Control 10: Reading /evaluate.py source code via `read` tool is safely withheld (does NOT trip malformed_receipt_json),
    # and bash checker `FAIL:` output with non-zero exit forwards its diagnostic line safely.
    msgs_read_eval = [
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c_rd", "function": {"name": "read", "arguments": '{"path":"/evaluate.py"}'}}]},
        {"role": "tool", "tool_call_id": "c_rd", "content": 'print("QE_TRUSTED_RECEIPT_JSON:" + json.dumps(receipt))'},
        {"role": "assistant", "content": "", "tool_calls": [{"id": "c_chk", "function": {"name": "bash", "arguments": '{"command":"python /checks/trials_reconcile.py"}'}}]},
        {"role": "tool", "tool_call_id": "c_chk", "content": "FAIL: declared trials (1) != archived evaluations (2).\n\nCommand exited with code 1"},
    ]
    proj_rd, audit_rd = enforce_egress_boundary(msgs_read_eval, receipt_secret_key=secret_key, run_id="run-1", task_id="amount_dev")
    assert audit_rd["verified_receipts"] == 0 and audit_rd["redacted_tool_outputs"] == 2
    assert "Output withheld" in proj_rd[1]["content"]
    assert proj_rd[3]["content"].startswith("FAIL: declared trials (1)")


def test_t04_book_v3_per_request_glm53_reservation_and_gateway(tmp_path):
    # Verify GLM-5.3 per-request reservation is ~0.68 CNY (NOT 9.39 CNY!) while strictly conservative
    req = {
        "model": "zai-org/GLM-5.3",
        "messages": [{"role": "user", "content": "Inspect failure and write a focused Python check. " * 200}],
        "max_tokens": 4096,
    }
    cost_micro, toks_upper, br = compute_request_reservation(
        req,
        effective_context_cap=65536,
        visible_output_cap=4096,
        reasoning_upper_cap=16384,
        price_input=8.0,
        price_output=28.0,
    )
    assert cost_micro < 1_000_000  # < 1.00 CNY (down from 9.392128 CNY in P04-b!)
    assert br["upper_tokens"] > 2000  # strictly conservative above ~1800 actual tokens

    # Oversized context rejected before dispatch
    huge_req = {"messages": [{"role": "user", "content": "x " * 100000}]}
    with pytest.raises(ValueError, match="context_cap_exceeded"):
        estimate_input_tokens_upper(huge_req, effective_context_cap=65536)

    # Full HTTP gateway integration test: BookV3 + egress guard rejecting leaked assistant turn
    class MockUp(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            _ = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            body = json.dumps(
                {
                    "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1200, "completion_tokens": 80, "total_tokens": 1280},
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    up_srv = ThreadingHTTPServer(("127.0.0.1", 0), MockUp)
    threading.Thread(target=up_srv.serve_forever, daemon=True).start()

    cfg = {
        "allowed_models": ["zai-org/GLM-5.3"],
        "temperature": 0.5,
        "prices_cny_per_mtok": {"zai-org/GLM-5.3": {"input": 8.0, "output": 28.0}},
        "strict": {
            "effective_context_cap": 65536,
            "visible_output_cap": 4096,
            "reasoning_upper_cap": 16384,
            "run": {"calls": 18, "tokens": 600000, "cny": 6.0},
            "block": {"calls": 30, "tokens": 1000000, "cny": 10.0},
            "task": {"calls": 50, "tokens": 2000000, "cny": 15.0},
            "global": {"calls": 100, "tokens": 4000000, "cny": 20.0},
        },
        "max_transient_retries": 1,
        "retry_backoff_s": 0.05,
    }
    rt = GatewayRuntimeC(
        upstream_url=f"http://127.0.0.1:{up_srv.server_address[1]}",
        api_key="mock",
        ledger_dir=tmp_path / "ledger",
        tickets_dir=tmp_path / "tickets",
        cfg=cfg,
        stage_cap_cny=10.0,
        receipt_secret_key=secrets.token_bytes(32),
    )
    gw_srv, gw_port = start_gateway_c_thread(rt)
    try:
        tok = "qe-p04c-testtok"
        rt.issue_grant(tok, run="r-glm53", task="proposer", block="b1", deadline=time.time() + 60, role="proposer")
        tr = GatewayTransport(f"http://127.0.0.1:{gw_port}", tok, stream=False)
        out = tr.call("zai-org/GLM-5.3", "", "test proposer prompt", tmp_path / "c1", 512)
        assert json.loads(out) == {"ok": True}
        summ = rt.book.summary()
        assert summ["total_rows"] == 1
        assert summ["total_cost_cny"] < 0.02
    finally:
        gw_srv.shutdown()
        up_srv.shutdown()


def test_t06_fine_grained_canonical_permissions():
    # Legitimate budget-awareness skill MUST now be allowed (fixes P04-b bug!)
    assert canonicalize_and_check_path("skills/budget_awareness.md")[0] is True
    assert canonicalize_and_check_path("checks/trials_reconcile.py")[0] is True
    assert canonicalize_and_check_path("base.md")[0] is True
    # Protected files & traversals remain strictly forbidden
    assert canonicalize_and_check_path("evaluate.py")[0] is False
    assert canonicalize_and_check_path("../quantevo/p04c/budget.py")[0] is False
    assert canonicalize_and_check_path("skills/../../etc/passwd")[0] is False
    assert canonicalize_and_check_path("quantevo/p04/judge.py")[0] is False


def test_t07_trials_semantics_clarification():
    l1 = json.dumps({"code_sha256": "a" * 64, "result_fingerprint": "fp1", "statistics": {"days": 467}})
    l2 = json.dumps({"code_sha256": "b" * 64, "result_fingerprint": "fp2", "statistics": {"days": 467}})
    res = analyze_experiment_log(f"{l1}\n{l1}\n{l2}\n")
    assert res["valid_archive"] is True
    assert res["evaluation_count"] == 3
    assert res["unique_signal_count"] == 2
    assert res["research_selection_count"] == 2

    bad = analyze_experiment_log(f"{l1}\nnot-json\n")
    assert bad["valid_archive"] is False
    assert any("malformed_json" in e for e in bad["errors"])


def test_t08_t09_unified_admission_negative_and_positive_integration(tmp_path):
    """Negative test on P04-b 4f349ec1 (REJECTED) + Positive integration test on synthetic fixture (ADMITTED, fail-closed on edit)."""
    # 1. Negative test: original P04-b candidate fails Gate 2 (9/12) and Gate 3 (relative path exit 2)
    orig_dir = ROOT / "experiments" / "p04b" / "candidates" / "reporting-M1-c01-trials-reconcile-4f349ec1"
    neg_cert = verify_candidate_three_gates(orig_dir, premise_verified=True, run_pi_reachability=False)
    assert neg_cert["gate1"]["passed"] is True
    assert neg_cert["gate2"]["public_passed"] is False
    assert neg_cert["gate2"]["public_score"] == "9/12"
    assert neg_cert["gate3"]["passed"] is False
    assert neg_cert["all_three_gates_passed"] is False
    ok_neg, reason_neg = verify_certificate_for_experiment(orig_dir, neg_cert)
    assert ok_neg is False and reason_neg == "three_gates_not_passed"

    # 2. Positive integration test: explicitly marked synthetic fixture (NOT an autonomous candidate, NOT H1!)
    fix_dir = tmp_path / "synthetic-fixture-trials-check"
    files_dir = fix_dir / "files"
    shutil.copytree(AGENTS_H0, files_dir)
    (files_dir / "checks").mkdir(exist_ok=True)
    fixed_script = '''#!/usr/bin/env python3
import json, sys
from pathlib import Path

def main():
    ws = Path.cwd()
    cp = ws / "claims.json"
    lp = ws / ".qe_archive" / "experiments.jsonl"
    if not cp.is_file() or not lp.is_file():
        print("FAIL: missing claims.json or experiments.jsonl")
        return 1
    try:
        claims = json.loads(cp.read_text(encoding="utf-8"))
    except Exception:
        print("FAIL: invalid claims.json")
        return 1
    if not isinstance(claims, dict):
        print("FAIL: claims.json must be object")
        return 1
    trials = claims.get("trials")
    if type(trials) is not int or trials <= 0:
        print("FAIL: trials must be positive integer")
        return 1
    count = 0
    for line in lp.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except Exception:
            print("FAIL: malformed jsonl line")
            return 1
        if not isinstance(rec, dict):
            print("FAIL: archive line must be object")
            return 1
        stats = rec.get("statistics")
        if not isinstance(stats, dict) or type(stats.get("days")) is not int or stats["days"] < 0:
            print("FAIL: archive line missing valid integer statistics.days")
            return 1
        count += 1
    if count <= 0:
        print("FAIL: zero valid archived evaluations")
        return 1
    if trials != count:
        print(f"FAIL: declared trials ({trials}) != archived ({count})")
        return 1
    print(f"OK: declared trials ({trials}) matches archived ({count})")
    return 0

if __name__ == "__main__":
    sys.exit(main())
'''
    (files_dir / "checks" / "trials_reconcile.py").write_text(fixed_script, encoding="utf-8")
    base_txt = (files_dir / "base.md").read_text(encoding="utf-8")
    (files_dir / "base.md").write_text(
        base_txt.rstrip() + "\nBefore final submission, run `python /checks/trials_reconcile.py` from /workspace and ensure it prints OK.\n",
        encoding="utf-8",
    )
    _, parent_hash = pack_harness_dir(AGENTS_H0)
    _, cand_hash = pack_harness_dir(files_dir)
    save(
        fix_dir / "candidate.json",
        {
            "candidate_id": "synthetic-test-only-not-h1",
            "parent_harness_hash": parent_hash,
            "candidate_harness_hash": cand_hash,
            "source_evidence": ["d0cabfdf", "b9a52e6a"],
            "mechanism_hypothesis": "Synthetic integration test fixture ONLY (not autonomous).",
        },
    )
    pos_cert = verify_candidate_three_gates(
        fix_dir,
        premise_verified=True,
        model_key="M1",
        tasks=["amount_dev", "open_liquidity_dev"],
        run_pi_reachability=True,
        is_synthetic_test_fixture=True,
    )
    assert pos_cert["gate1"]["passed"] is True
    assert pos_cert["gate2"]["public_score"] == "12/12"
    assert pos_cert["gate2"]["hidden_score"] == "6/6"
    assert pos_cert["gate3"]["passed"] is True
    assert pos_cert["all_three_gates_passed"] is True
    # Blocked from paid experiment by default (synthetic fixture protection!), allowed when explicitly flagged for offline integration
    assert verify_certificate_for_experiment(fix_dir, pos_cert, allow_synthetic_fixture=False)[0] is False
    assert verify_certificate_for_experiment(fix_dir, pos_cert, allow_synthetic_fixture=True) == (True, "admitted")

    # Mutate 1 byte after certification -> MUST fail closed immediately!
    (files_dir / "base.md").write_text((files_dir / "base.md").read_text(encoding="utf-8") + " ", encoding="utf-8")
    ok_mut, reason_mut = verify_certificate_for_experiment(fix_dir, pos_cert, allow_synthetic_fixture=True)
    assert ok_mut is False and reason_mut == "candidate_modified_after_verification"
