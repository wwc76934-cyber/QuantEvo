"""Offline Unit, Security, Billing, Acceptance & Protocol Tests for QuantEvo P05-F (Zero Cloud Spend)."""
from __future__ import annotations

import json
from pathlib import Path
import secrets
import tempfile
import time

import pytest

from quantevo.p04 import AGENTS_H0
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.receipts import RECEIPT_VERSION, sign_receipt_payload
from quantevo.p05b.egress_b import RECEIPT_PREFIX
from quantevo.p05f import D0, D0_HASH, H0_HASH, R1_SHADOW_HASH, ROOT, fingerprint, load_cfg, read, save, validate_model_policy
from quantevo.p05f.acceptance import assert_single_run_mode, evaluate_session_acceptance, validate_session_comparisons
from quantevo.p05f.billing import BillingLedgerF, UnlockPolicy, compute_upper_bound_micro, preflight_check
from quantevo.p05f.cli import main as cli_main
from quantevo.p05f.delivery_v2 import project_v2


def test_frozen_baselines_and_banned_models():
    assert pack_harness_dir(AGENTS_H0)[1] == H0_HASH
    assert pack_harness_dir(ROOT / "agents/p05c/r1_shadow")[1] == R1_SHADOW_HASH
    assert pack_harness_dir(D0)[1] == D0_HASH
    assert read(ROOT / "experiments/p05d/decision.json")["billing_closed"] is True

    for bad in ("deepseek-ai/DeepSeek-V3.2", "Pro/deepseek-ai/DeepSeek-V3.2", "Qwen/Qwen2-0.5B-Instruct"):
        with pytest.raises(PermissionError):
            validate_model_policy(bad)
    validate_model_policy("deepseek-ai/DeepSeek-V4.1-Flash")


def test_billing_upper_bound_atomicity_idempotency_crash_hold_and_overshoot_breaker():
    cfg = load_cfg()
    # 1. Preflight MUST block paid cloud runs by default (zero new authorization)
    pf = preflight_check(policy=UnlockPolicy(), check_catalog=False, cfg=cfg)
    assert pf["ready_for_paid_cloud_run"] is False
    codes = {b["code"] for b in pf["blockers"]}
    assert codes == {
        "NO_NEW_PAID_AUTHORIZATION",
        "PROVIDER_CAP_OR_REASONING_BOUND_UNCONFIRMED",
        "DATA_EGRESS_SCOPE_UNCONFIRMED",
    }

    # 2. Upper bound MUST include reasoning_upper_tokens in addition to max_tokens
    payload = {"model": "deepseek-ai/DeepSeek-V4.1-Flash", "messages": [{"role": "user", "content": "hello"}], "max_tokens": 2048}
    ub = compute_upper_bound_micro(model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload, cfg=cfg)
    assert ub["output_upper_tokens"] == 2048 + 8192
    assert ub["upper_bound_micro"] > 2048 * 8

    with tempfile.TemporaryDirectory() as td:
        led = BillingLedgerF(db_path=Path(td) / "l.db", global_cap_cny=1.0, per_run_cap_cny=0.5, cfg=cfg)
        # Reserve attempt #1
        r1 = led.reserve(run_id="r1", chain_id="c1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)
        # Idempotency: duplicate (r1, 1) MUST raise ValueError
        with pytest.raises(ValueError, match="Duplicate"):
            led.reserve(run_id="r1", chain_id="c1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)
        # Crash / timeout hold: missing usage MUST keep full reserved_micro conservatively
        s1 = led.settle(run_id="r1", attempt_index=1, model_id="deepseek-ai/DeepSeek-V4.1-Flash", usage=None, status="timeout")
        assert s1["charged_micro"] == r1["reserved_micro"]
        assert s1["state"] == "uncertain"

        # Overshoot breaker: if actual usage exceeds reserved_micro, bill actual AND permanently trip breaker!
        r2 = led.reserve(run_id="r1", chain_id="c1", attempt_index=2, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)
        s2 = led.settle(
            run_id="r1",
            attempt_index=2,
            model_id="deepseek-ai/DeepSeek-V4.1-Flash",
            usage={"prompt_tokens": 100000, "completion_tokens": 50000},
            status="ok",
        )
        assert s2["breaker_tripped"] is True
        assert s2["state"] == "bound_exceeded"
        assert s2["charged_micro"] > r2["reserved_micro"]
        with pytest.raises(PermissionError, match="circuit breaker"):
            led.reserve(run_id="r1", chain_id="c1", attempt_index=3, model_id="deepseek-ai/DeepSeek-V4.1-Flash", payload=payload)


def test_delivery_v2_expired_ttl_resume_vs_fresh_expired_rejection():
    key = secrets.token_bytes(32)
    t0 = 1_800_000_000.0
    rec = sign_receipt_payload(
        {
            "receipt_version": RECEIPT_VERSION,
            "run_id": "run1",
            "task_id": "open",
            "receipt_kind": "factor_evaluation",
            "experiment_id": "exp1",
            "factor_code_sha256": "a" * 16,
            "nonce": "b" * 20,
            "expires_at": t0 + 100.0,
            "status": "ok",
            "statistics": {"mean_rank_ic": 0.031},
        },
        key,
    )
    src = fingerprint(rec)
    issued = {src: "a" * 64}
    msg = {"role": "tool", "tool_call_id": "tc1", "content": RECEIPT_PREFIX + json.dumps(rec)}
    body = {"model": "local-replay", "messages": [msg]}

    # 1. Fresh expired receipt with NO prior verified history MUST FAIL CLOSED
    with pytest.raises(ValueError):
        project_v2(body, key, "run1", "open", {}, issued, verified_history={}, now=t0 + 5000.0)

    # 2. Authenticate BEFORE expiry -> populates verified_history
    seen: dict = {}
    vhist: dict = {}
    clean1, ev1 = project_v2(body, key, "run1", "open", seen, issued, verified_history=vhist, now=t0 + 10.0)
    assert ev1["tc1"]["resumed_after_ttl"] is False
    assert src in vhist

    # 3. After multi-hour resume (t0 + 99999s > expires_at), previously verified historical receipt SUCCEEDS!
    clean2, ev2 = project_v2(body, key, "run1", "open", seen, issued, verified_history=vhist, now=t0 + 99999.0)
    assert ev2["tc1"]["resumed_after_ttl"] is True
    assert ev2["tc1"]["metrics"]["mean_ic"] == 0.031

    # 4. Tampered receipt or wrong tool_call_id STILL FAILS CLOSED even with verified_history!
    bad_msg = {"role": "tool", "tool_call_id": "tc_other", "content": RECEIPT_PREFIX + json.dumps(rec)}
    with pytest.raises(ValueError):
        project_v2({"model": "local-replay", "messages": [bad_msg]}, key, "run1", "open", seen, issued, verified_history=vhist, now=t0 + 99999.0)


def test_acceptance_distinguishes_report_available_and_catches_confounded_comparison():
    key = secrets.token_bytes(32)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "sess1"
        for sub in ("workspace", "receipts"):
            (root / sub).mkdir(parents=True)
        (root / "key").write_bytes(key)
        # Trivial report.md exists (`report_available`) with ZERO verified receipts -> MUST NOT be accepted_valid!
        (root / "workspace" / "report.md").write_text("Replay only.", encoding="utf-8")
        save(
            root / "state.json",
            {
                "run": "sess1",
                "task_id": "open",
                "arm": "B1",
                "run_mode": "scripted_replay",
                "status": "report_available",
                "calls": 2,
                "limit": 24,
                "elapsed": 12.0,
                "model_wait_s": 0.0,
                "cny": 0.0,
                "tools": [],
                "delivery": [],
            },
        )
        acc = evaluate_session_acceptance(root)
        assert acc["process_status"] == "report_available"
        assert acc["report_file_exists"] is True
        assert acc["acceptance_status"] == "completed_unverified_or_deficient"
        assert acc["valid_complete"] is False

    # Confounded comparison: changing BOTH signal AND rolling window at once MUST be flagged as confounded!
    base_d = {
        "authenticated": True, "prefix_pass": True, "panel": "p", "dates": "2010-2025",
        "pool": "dynamic_csi500", "label": "fwd5d", "cost": 0, "strategy": "rank_ic",
        "signal": "sigA", "exact_signal_fp": "fpA", "window": (20,), "controls": [],
    }
    conf_d = {**base_d, "signal": "sigB", "exact_signal_fp": "fpB", "window": (60,)}
    comp = validate_session_comparisons([
        {"experiment": "exp1", "kind": "factor_evaluation", "verified": True, "descriptor": base_d},
        {"experiment": "exp2", "kind": "factor_evaluation", "verified": True, "descriptor": conf_d},
    ])
    assert comp["has_valid_matched_comparison"] is False
    assert comp["has_confounded_only"] is True

    # Run-mode mixing MUST fail closed
    with pytest.raises(ValueError, match="Mixed run_modes"):
        assert_single_run_mode(
            [{"run_mode": "autonomous_model_run"}, {"run_mode": "scripted_replay"}],
            "autonomous_model_run",
        )


def test_cli_preflight_blocks_unpaid_cloud_cleanly():
    rc = cli_main(["preflight"])
    assert rc == 2  # blocked cleanly because paid authorization == 0
