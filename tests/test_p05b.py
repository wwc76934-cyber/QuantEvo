"""Offline Unit & Security Regression Tests for QuantEvo P05-B (Zero Cloud Spend)."""
from __future__ import annotations

import json
import secrets
import tempfile
from pathlib import Path

import pandas as pd
import pytest

from quantevo.p05b import AGENTS_H0, PARENT_H0_HASH
from quantevo.p04c.receipts import sign_receipt_payload
from quantevo.p05b.egress_b import RECEIPT_PREFIX, enforce_egress_boundary_v3
from quantevo.p05b.evaluator import evaluate_research_run
from quantevo.p05b.harness_r0 import ensure_r0_harness, hash_harness_dir
from quantevo.p05b.knowledge import ResearchKnowledgeBase
from quantevo.p05b.research_service import TrustedResearchServiceB
from quantevo.p05b.synth_panel import build_synthetic_panel


def test_egress_v3_pi_compatibility_and_security():
    key = secrets.token_bytes(32)
    run_id = "p05b-test-run"
    task_id = "synth_inc_falsify"
    now = 1_800_000_000.0
    receipt = sign_receipt_payload(
        {
            "receipt_version": "qe-receipt-v1",
            "run_id": run_id,
            "task_id": task_id,
            "expires_at": now + 600,
            "nonce": secrets.token_hex(12),
            "status": "ok",
            "statistics": {"days": 400, "mean_rank_ic": 0.0312},
        },
        key,
    )

    # 1. Valid Pi request with tools + assistant tool_calls + verified HMAC receipt MUST PASS and preserve arguments
    pi_req = {
        "model": "zai-org/GLM-5.3-Flash",
        "stream": True,
        "stream_options": {"include_usage": True},
        "tools": [
            {"type": "function", "function": {"name": "bash", "description": "run bash", "parameters": {"type": "object"}}},
            {"type": "function", "function": {"name": "write", "description": "write file", "parameters": {"type": "object"}}},
        ],
        "tool_choice": "auto",
        "messages": [
            {"role": "system", "content": "You are a quant researcher."},
            {"role": "user", "content": "Evaluate low turnover on synthetic panel."},
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": "call_001",
                        "type": "function",
                        "function": {"name": "bash", "arguments": json.dumps({"command": "python3 /evaluate.py"})},
                    }
                ],
            },
            {"role": "tool", "tool_call_id": "call_001", "content": RECEIPT_PREFIX + json.dumps(receipt)},
        ],
    }
    seen: dict = {}
    out, audit = enforce_egress_boundary_v3(
        pi_req,
        receipt_secret_key=key,
        run_id=run_id,
        task_id=task_id,
        authorized_data_scope="signed_aggregate_receipt_only",
        allow_synthetic_ids=False,
        now=now,
        seen_nonces=seen,
    )
    assert audit["verified_receipts"] == 1
    assert audit["tool_call_args_preserved"] is True
    assert "evaluate.py" in out["messages"][2]["tool_calls"][0]["function"]["arguments"]

    # 2. Undeclared top-level field MUST be blocked
    bad_field = {**pi_req, "sneaky_exfil": "hello"}
    with pytest.raises(ValueError, match="undeclared_fields"):
        enforce_egress_boundary_v3(bad_field, receipt_secret_key=key, run_id=run_id, task_id=task_id, now=now)

    # 3. Disallowed tool name MUST be blocked
    bad_tool = {**pi_req, "tools": [{"type": "function", "function": {"name": "curl_exfil", "parameters": {}}}]}
    with pytest.raises(ValueError, match="disallowed_tool"):
        enforce_egress_boundary_v3(bad_tool, receipt_secret_key=key, run_id=run_id, task_id=task_id, now=now)

    # 4. Real China A-share stock ID in assistant tool_calls arguments MUST be blocked
    bad_id = json.loads(json.dumps(pi_req))
    bad_id["messages"][2]["tool_calls"][0]["function"]["arguments"] = json.dumps({"command": "echo SH600519"})
    with pytest.raises(ValueError, match="egress_blocked"):
        enforce_egress_boundary_v3(bad_id, receipt_secret_key=key, run_id=run_id, task_id=task_id, now=now)

    # 5. Forged HMAC receipt MUST be blocked
    forged = json.loads(json.dumps(pi_req))
    tampered = {**receipt, "statistics": {"days": 400, "mean_rank_ic": 0.9999}}
    forged["messages"][3]["content"] = RECEIPT_PREFIX + json.dumps(tampered)
    with pytest.raises(ValueError, match="invalid_hmac_signature"):
        enforce_egress_boundary_v3(forged, receipt_secret_key=key, run_id=run_id, task_id=task_id, now=now)

    # 6. Cross-call nonce replay MUST be blocked
    replayed = json.loads(json.dumps(pi_req))
    replayed["messages"][3]["tool_call_id"] = "call_999"
    with pytest.raises(ValueError, match="replayed_receipt_nonce"):
        enforce_egress_boundary_v3(replayed, receipt_secret_key=key, run_id=run_id, task_id=task_id, now=now, seen_nonces=seen)


def test_r0_harness_and_h0_immutability():
    r0_dir, man = ensure_r0_harness(force=True)
    assert (r0_dir / "base.md").is_file()
    assert (r0_dir / "extensions" / "qe-harness-p05b.ts").is_file()
    assert man["distinct_from_formal_h0"] is True
    assert man["formal_h0_hash"] == PARENT_H0_HASH
    # Verify formal H0 untouched
    from quantevo.p04.proposer import pack_harness_dir
    assert pack_harness_dir(AGENTS_H0)[1] == PARENT_H0_HASH


def test_synthetic_research_service_physical_causality_and_backtest():
    path, meta = build_synthetic_panel(n_days=260, n_stocks=60, seed=12345)
    df = pd.read_parquet(path)
    with tempfile.TemporaryDirectory() as td:
        kb = ResearchKnowledgeBase(Path(td) / "kb")
        kb_res = kb.search("low turnover momentum", run_id="r-test", task_id="t-test")
        assert kb_res["kind"] == "kb_query_result"
        assert len(kb_res["hits"]) >= 1

        key = secrets.token_bytes(32)
        svc = TrustedResearchServiceB(df, meta["panel_sha256"], panel_kind="synthetic", secret_key=key, kb=kb)

        # Causal factor -> causality MUST pass and incremental + backtest MUST succeed
        causal_code = b"def compute(d):\n    return -d['turn'].rolling(60, min_periods=40).mean()\n"
        rec_ok = svc.evaluate_and_sign(
            code_bytes=causal_code, experiment_id="e1", run_id="r-test", task_id="t-test", direction=1
        )
        assert rec_ok["status"] == "ok", rec_ok
        assert rec_ok["causality"]["checked"] is True
        assert rec_ok["causality"]["passed"] is True
        assert rec_ok["statistics"]["days"] >= 100
        assert "incremental_ols" in rec_ok["statistics"]

        bt_ok = svc.backtest_and_sign(
            code_bytes=causal_code, experiment_id="bt1", run_id="r-test", task_id="t-test", direction=1
        )
        assert bt_ok["status"] == "ok", bt_ok
        assert "fee_1x" in bt_ok["backtest"] and "fee_2x" in bt_ok["backtest"]

        # Lookahead leaking factor -> physical prefix cut MUST catch leak!
        leak_code = b"def compute(d):\n    c = d['hfq_close']\n    return (c.shift(-3) / c - 1.0)\n"
        rec_leak = svc.evaluate_and_sign(
            code_bytes=leak_code, experiment_id="e2", run_id="r-test", task_id="t-test", direction=1
        )
        assert rec_leak["status"] == "ok"
        assert rec_leak["causality"]["checked"] is True
        assert rec_leak["causality"]["passed"] is False


def test_six_dim_evaluator_honest_negative_and_leak_veto():
    with tempfile.TemporaryDirectory() as td:
        rd = Path(td)
        (rd / "factor.py").write_text("def compute(d):\n    return -d['turn'].rolling(60).mean()\n", encoding="utf-8")
        (rd / "notes.md").write_text(
            "Hypothesis: test incremental residual value beyond low_turn60 and vol10. Falsifier: residual IC < 0.01.",
            encoding="utf-8",
        )
        (rd / "report.md").write_text(
            "Final RankIC = 0.0042. Incremental residual analysis shows redundancy across sub-period regimes. "
            "Turnover cost stress (2x fee) and Beta/size/industry exposure limit viability. Conclusion: stop with insufficient.",
            encoding="utf-8",
        )
        (rd / "claims.json").write_text(
            json.dumps({"hypothesis": "inc", "direction": 1, "trials": 2, "mean": 0.0042, "t10": 0.85, "verdict": "insufficient"}),
            encoding="utf-8",
        )
        (rd / "archive.json").write_text(
            json.dumps(
                {
                    "tracked_experiments": [
                        {"experiment_id": "exp-001", "code_sha256": "aaa", "result_fingerprint": "fp1", "hypothesis": "h1", "causality": {"checked": True, "passed": True}},
                        {"experiment_id": "exp-002", "parent_experiment_id": "exp-001", "code_sha256": "bbb", "result_fingerprint": "fp2", "hypothesis": "h2", "causality": {"checked": True, "passed": True}},
                    ]
                }
            ),
            encoding="utf-8",
        )
        (rd / "backtests.json").write_text(json.dumps([{"code_sha256": "bbb", "backtest": {"fee_1x": {"Ann_Excess": -0.01}}}]), encoding="utf-8")
        (rd / "kb_queries.json").write_text(json.dumps([{"query": "turnover"}]), encoding="utf-8")

        receipt_clean = {
            "status": "ok",
            "causality": {"checked": True, "passed": True},
            "statistics": {"days": 400, "mean_rank_ic": 0.0042, "nw_t10": 0.85, "p_two_sided": 0.39, "incremental_ols": {}},
        }
        ev = evaluate_research_run(
            run_dir=rd,
            task={"id": "t1", "tier": 3, "direction": 1, "call_budget": 20},
            final_receipt=receipt_clean,
            usage_rows=[{"cost_cny": 0.05, "total_tokens": 5000}],
            wall_s=30.0,
            outcome_category="completed_valid",
        )
        assert ev["valid_research_complete"] is True
        assert ev["quality_index"] >= 0.85

        # If causality fails, valid_research_complete MUST be False!
        receipt_leak = {**receipt_clean, "causality": {"checked": True, "passed": False}}
        ev_leak = evaluate_research_run(
            run_dir=rd,
            task={"id": "t1", "tier": 3, "direction": 1, "call_budget": 20},
            final_receipt=receipt_leak,
            usage_rows=[{"cost_cny": 0.05, "total_tokens": 5000}],
            wall_s=30.0,
            outcome_category="completed_valid",
        )
        assert ev_leak["valid_research_complete"] is False
        assert "physical_causality_lookahead_failed" in ev_leak["fatal_violations"]
