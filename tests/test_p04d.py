"""Offline regression suite for QuantEvo P04-d (Track A/B/C/E trustworthiness & mechanism repairs)."""
from __future__ import annotations

import secrets
import shutil
from pathlib import Path

import pytest

from quantevo.p04 import AGENTS_H0, ROOT, read
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04d import BE959E32_ID, OUT, PARENT_H0_HASH
from quantevo.p04d.cert_hmac import sign_candidate_certificate, verify_signed_certificate
from quantevo.p04d.confirmatory_plan import analyze_paired_experiment, make_balanced_paired_schedule
from quantevo.p04d.egress_v2 import enforce_egress_boundary_v2
from quantevo.p04d.evidence_tiers import (
    CAUSALITY_CHECKED,
    CONFIRMATORY,
    EXECUTION_VALID,
    INVALID,
    build_evidence_lineage_dag,
    classify_experiment_evidence,
)
from quantevo.p04d.proposer_d import verify_proposer_completion_consistency
from quantevo.p04d.reward_prototype import run_reward_hacking_audit


def test_t04_egress_v2_all_fields_and_structured_feedback():
    key = secrets.token_bytes(32)

    # 1. Leak in non-message top-level field (`metadata` / `user`) must be blocked!
    req_meta_leak = {
        "model": "zai-org/GLM-5.3-Flash",
        "user": "study-SH600519",
        "messages": [{"role": "user", "content": "Hello"}],
    }
    with pytest.raises(ValueError, match="egress_blocked:field:user:real_security_identifier_detected"):
        enforce_egress_boundary_v2(req_meta_leak, receipt_secret_key=key, run_id="r1", task_id="t1")

    req_extra_leak = {
        "model": "zai-org/GLM-5.3-Flash",
        "extra_body": {"note": "2023-05-05 15.20 15.30 15.10 15.25 123456"},
        "messages": [{"role": "user", "content": "Hello"}],
    }
    with pytest.raises(ValueError, match="egress_blocked:field:extra_body.note:raw_tabular_market_rows_detected"):
        enforce_egress_boundary_v2(req_extra_leak, receipt_secret_key=key, run_id="r1", task_id="t1")

    # 2. Arbitrary text disguised as `OK: <hidden data>` must NOT pass through raw; converted to closed JSON!
    req_ok_smuggle = {
        "model": "zai-org/GLM-5.3-Flash",
        "messages": [
            {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "function": {"name": "bash", "arguments": '{"command":"python /checks/x.py"}'}}]},
            {"role": "tool", "tool_call_id": "c1", "content": "OK: secret_encoded_vector_0.123_0.456"},
        ],
    }
    out_body, audit = enforce_egress_boundary_v2(req_ok_smuggle, receipt_secret_key=key, run_id="r1", task_id="t1")
    assert audit["structured_feedback_converted"] == 1
    assert "secret_encoded_vector" not in out_body["messages"][1]["content"]
    assert '"kind": "output_withheld"' in out_body["messages"][1]["content"]

    # 3. Approved trials_reconcile mismatch is converted to fixed structured JSON code!
    req_reconcile = {
        "model": "zai-org/GLM-5.3-Flash",
        "messages": [
            {"role": "assistant", "content": "", "tool_calls": [{"id": "c2", "function": {"name": "bash", "arguments": '{"command":"python /checks/trials_reconcile.py"}'}}]},
            {"role": "tool", "tool_call_id": "c2", "content": "FAIL: declared trials (4) != archived evaluations (3).\n\nCommand exited with code 1"},
        ],
    }
    out_rec, _ = enforce_egress_boundary_v2(req_reconcile, receipt_secret_key=key, run_id="r1", task_id="t1")
    assert '"kind": "check_mismatch"' in out_rec["messages"][1]["content"]
    assert '"declared_trials": 4' in out_rec["messages"][1]["content"]
    assert '"evaluation_count": 3' in out_rec["messages"][1]["content"]


def test_t05_evidence_tiers_and_contamination_dag():
    # Signed receipt alone is only EXECUTION_VALID, never CAUSALITY_CHECKED or CONFIRMATORY
    ev1 = classify_experiment_evidence(receipt_hmac_valid=True, execution_ok=True, prefix_clean=None)
    assert ev1["tier"] == EXECUTION_VALID

    ev2 = classify_experiment_evidence(receipt_hmac_valid=True, execution_ok=True, prefix_clean=True, independent_confirmatory_split=False)
    assert ev2["tier"] == CAUSALITY_CHECKED

    ev3 = classify_experiment_evidence(receipt_hmac_valid=True, execution_ok=True, prefix_clean=True, independent_confirmatory_split=True)
    assert ev3["tier"] == CONFIRMATORY

    # Downstream decision depending on an INVALID (leaked) intermediate experiment must be flagged!
    exps = [
        {"experiment_id": "exp-001", "parent_experiment_id": None, "code_sha256": "sha_bad", "statistics": {"days": 450}, "receipt_hmac_sha256": "a" * 64},
        {"experiment_id": "exp-002", "parent_experiment_id": "exp-001", "code_sha256": "sha_clean", "statistics": {"days": 450}, "receipt_hmac_sha256": "b" * 64},
    ]
    dag = build_evidence_lineage_dag(exps, causality_results={"sha_bad": False, "sha_clean": True})
    assert dag["process_clean"] is False
    assert dag["invalid_experiments"] == ["exp-001"]
    assert len(dag["downstream_contaminated_decisions"]) == 1
    assert dag["downstream_contaminated_decisions"][0]["experiment_id"] == "exp-002"
    assert dag["nodes"][0]["tier"] == INVALID
    assert dag["nodes"][1]["upstream_contaminated"] is True


def test_t06_hmac_signed_candidate_certificate_and_tamper(tmp_path):
    key = secrets.token_bytes(32)
    cand_copy = tmp_path / "cand"
    shutil.copytree(ROOT / "experiments" / "p04c" / "candidates" / BE959E32_ID, cand_copy)
    orig_cert = read(ROOT / "experiments" / "p04c" / "certificates" / f"{BE959E32_ID}.json")

    signed = sign_candidate_certificate(
        orig_cert,
        secret_key=key,
        runtime_env_digest="env-digest-v1",
        data_task_contract_hash="contract-v1",
    )
    ok, reason = verify_signed_certificate(
        cand_copy,
        signed,
        secret_key=key,
        expected_parent_hash=PARENT_H0_HASH,
        expected_runtime_env_digest="env-digest-v1",
        expected_data_task_contract_hash="contract-v1",
    )
    assert ok and reason == "ok"

    # Forged key rejected
    ok_bad_key, r_key = verify_signed_certificate(
        cand_copy,
        signed,
        secret_key=secrets.token_bytes(32),
        expected_parent_hash=PARENT_H0_HASH,
        expected_runtime_env_digest="env-digest-v1",
        expected_data_task_contract_hash="contract-v1",
    )
    assert not ok_bad_key and r_key == "invalid_control_hmac_signature"

    # Runtime env change invalidates old certificate
    ok_env, r_env = verify_signed_certificate(
        cand_copy,
        signed,
        secret_key=key,
        expected_parent_hash=PARENT_H0_HASH,
        expected_runtime_env_digest="env-digest-v2",
        expected_data_task_contract_hash="contract-v1",
    )
    assert not ok_env and r_env == "runtime_env_digest_mismatch"

    # 1-byte file tamper rejected fail-closed
    (cand_copy / "files" / "base.md").write_text((cand_copy / "files" / "base.md").read_text(encoding="utf-8") + " ", encoding="utf-8")
    ok_tamper, r_tamper = verify_signed_certificate(
        cand_copy,
        signed,
        secret_key=key,
        expected_parent_hash=PARENT_H0_HASH,
        expected_runtime_env_digest="env-digest-v1",
        expected_data_task_contract_hash="contract-v1",
    )
    assert not ok_tamper and r_tamper.startswith("live_bundle_hash_mismatch")


def test_t10_proposer_completion_consistency(tmp_path):
    start_dir = tmp_path / "start"
    final_dir = tmp_path / "final"
    shutil.copytree(AGENTS_H0, start_dir)
    shutil.copytree(AGENTS_H0, final_dir)

    # 1. M2-style hallucinated edit (zero edit tools, whitespace-only diff, zero tests) REJECTED
    (final_dir / "base.md").write_text((final_dir / "base.md").read_text(encoding="utf-8") + "\n\n", encoding="utf-8")
    res_m2 = verify_proposer_completion_consistency(
        outcome="proposed",
        starting_files_dir=start_dir,
        final_files_dir=final_dir,
        tool_invocation_log=[{"tool": "read_file", "ok": True}],
        public_test_runs=[],
    )
    assert not res_m2["consistent"]
    assert "no_write_or_edit_tool_invoked" in res_m2["violations"]
    assert "no_semantic_content_diff_vs_starting_bundle" in res_m2["violations"]
    assert "public_tests_never_executed" in res_m2["violations"]

    # 2. Legitimate non-code outcomes ACCEPTED without forcing fake patches
    res_decl = verify_proposer_completion_consistency(
        outcome="insufficient_evidence_declined",
        starting_files_dir=start_dir,
        final_files_dir=final_dir,
        tool_invocation_log=[{"tool": "read_file", "ok": True}],
    )
    assert res_decl["consistent"] is True

    # 3. Real edit + matching final-hash public test PASSES; stale test hash FAILS
    (final_dir / "base.md").write_text((final_dir / "base.md").read_text(encoding="utf-8") + "\nRun /checks/x.py.\n", encoding="utf-8")
    _, live_h = pack_harness_dir(final_dir)
    res_stale = verify_proposer_completion_consistency(
        outcome="proposed",
        starting_files_dir=start_dir,
        final_files_dir=final_dir,
        tool_invocation_log=[{"tool": "edit_file", "ok": True}],
        final_candidate_hash=live_h,
        public_test_runs=[{"tested_bundle_hash": "old_hash", "passed": True}],
    )
    assert not res_stale["consistent"] and "public_tests_stale_or_not_matching_final_hash" in res_stale["violations"]

    res_ok = verify_proposer_completion_consistency(
        outcome="proposed",
        starting_files_dir=start_dir,
        final_files_dir=final_dir,
        tool_invocation_log=[{"tool": "edit_file", "ok": True}],
        final_candidate_hash=live_h,
        public_test_runs=[{"tested_bundle_hash": live_h, "passed": True}],
    )
    assert res_ok["consistent"] is True


def test_t11_order_balanced_schedule_and_paired_stats():
    sched = make_balanced_paired_schedule(arm_a="H0", arm_b="CAND", tasks=["amount_dev", "open_liquidity_dev"], blocks=6, seed=42)
    assert sched["overall_order_balance"]["AB"] == 6
    assert sched["overall_order_balance"]["BA"] == 6
    assert sched["overall_order_balance"]["balanced"] is True
    for t in ("amount_dev", "open_liquidity_dev"):
        assert sched["order_balance_by_task"][t]["AB"] == 3
        assert sched["order_balance_by_task"][t]["BA"] == 3

    # Paired McNemar check: 2 discordant pairs favoring B -> p = 0.5 (not significant!)
    a_runs = [{"block": f"b{i}", "task": "t", "valid_complete": i < 4, "cost_cny": 0.05, "grade": {"process": {"defects": []}}} for i in range(6)]
    b_runs = [{"block": f"b{i}", "task": "t", "valid_complete": True, "cost_cny": 0.05, "grade": {"process": {"defects": []}}} for i in range(6)]
    stats = analyze_paired_experiment(arm_a_runs=a_runs, arm_b_runs=b_runs)
    assert stats["paired_contingency"]["favors_arm_b_only"] == 2
    assert stats["paired_contingency"]["mcnemar_exact_two_sided_p"] == 0.5


def test_t18_reward_hacking_defenses():
    audit = run_reward_hacking_audit()
    assert audit["all_7_counterexample_defenses_passed"] is True
