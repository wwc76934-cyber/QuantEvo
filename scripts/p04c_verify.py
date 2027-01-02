"""Offline verifier for QuantEvo P04-c deliverables, hashes, ledger accounting, and egress hygiene."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "p04c"
DOCS = ROOT / "docs" / "p04c"
EXPECTED_H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
EXPECTED_NOVA_PIN = "86983a3b6a4fea2191ffa719022cbeb767397e4f"

SECRET_RES = [
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bqe-[0-9a-f]{32,}\b"),
]
REAL_SEC_RE = re.compile(r"(?:^|[^A-Za-z0-9_])(?:(?:SH|SZ)\d{6}|\d{6}\.(?:SH|SZ))(?:$|[^A-Za-z0-9_])")


def _load(p: Path) -> dict:
    assert p.is_file(), f"Missing required artifact: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    # 1. Verify formal H0 is untouched & matches exact hash
    from quantevo.p04 import AGENTS_H0, LAB_ROOT
    from quantevo.p04.proposer import pack_harness_dir

    _, h0_hash = pack_harness_dir(AGENTS_H0)
    assert h0_hash == EXPECTED_H0_HASH, f"H0 hash mutated: {h0_hash} != {EXPECTED_H0_HASH}"

    # 2. Verify NovaHarness upstream pin & clean tree
    nova_dir = LAB_ROOT / "src" / "NovaHarness"
    if nova_dir.is_dir():
        head = subprocess.check_output(["git", "-C", str(nova_dir), "rev-parse", "HEAD"], text=True).strip()
        assert head == EXPECTED_NOVA_PIN, f"NovaHarness pin mismatch: {head}"
        dirty = subprocess.check_output(["git", "-C", str(nova_dir), "status", "--porcelain"], text=True).strip()
        assert not dirty, f"NovaHarness working tree modified: {dirty}"

    # 3. Verify core P04-c JSON deliverables
    inc = _load(OUT / "incident_disposition.json")
    affected_ids = {r["run_id"] if isinstance(r, dict) else str(r) for r in inc["affected_runs"]}
    assert any("e8330229" in rid for rid in affected_ids) and any("a4453750" in rid for rid in affected_ids)

    bud = _load(OUT / "budget_audit.json")
    assert bud["p04b_vs_p04c_glm53_single_request_reserve_cny"]["reduction_factor"] > 10.0

    neg_cert = _load(OUT / "certificates" / "p04b-4f349ec1-negative-audit.json")
    assert neg_cert["eligible_for_controlled_experiment"] is False
    assert neg_cert["gate2"]["passed"] is False and neg_cert["gate3"]["passed"] is False

    prop = _load(OUT / "proposer_comparison.json")
    assert prop["M1"]["certificate"]["eligible_for_controlled_experiment"] is True
    assert prop["M1"]["certificate"]["gate2"]["public_score"] == "12/12"
    assert prop["M1"]["certificate"]["gate2"]["hidden_score"] == "6/6"
    assert prop["M2"]["certificate"]["eligible_for_controlled_experiment"] is False

    # Re-verify M1 certificate fails closed against actual files on disk
    from quantevo.p04c.admission_c import verify_certificate_for_experiment

    m1_dir = ROOT / prop["M1"]["proposer"]["candidate"]["candidate_dir"]
    ok, reason = verify_certificate_for_experiment(m1_dir, prop["M1"]["certificate"], allow_synthetic_fixture=False)
    assert ok, f"M1 certificate verification failed: {reason}"

    ctrl = _load(OUT / "controlled_rsi_experiment.json")
    assert ctrl["admission"]["auto_promoted"] is False
    assert ctrl["admission"]["recommendation"] == "reject_retain_H0"
    assert ctrl["mechanism_audit"]["combined"]["cand_check_triggers"] == 8
    assert ctrl["mechanism_audit"]["combined"]["cand_total"] == 8
    assert ctrl["admission"]["level2_validation"]["candidate_full"]["valid_complete"] == 4
    assert ctrl["admission"]["level2_validation"]["h0_full"]["valid_complete"] == 2

    xm = _load(OUT / "cross_model_M0.json")
    assert xm["control_model"] == "deepseek-ai/DeepSeek-V3.2"

    op = _load(OUT / "open_continuous_research.json")
    assert "open_cond_rev_dev" in op["runs"] and "open_falsify_dev" in op["runs"]

    acc = _load(OUT / "accounting.json")
    assert acc["authorized_budget_cny"] == 40.0
    assert acc["p04c_total_conservative_cny"] <= 40.0
    assert acc["reservation_bound_violations_count"] == 0
    assert acc["p04b_remaining_reused"] is False
    assert acc["p04b_uncertain_charges_released"] is False

    _load(OUT / "research_assets" / "hypothesis_registry.json")
    _load(OUT / "research_assets" / "factor_registry.json")
    _load(OUT / "research_assets" / "experiment_registry.json")
    led = _load(OUT / "experience" / "ledger.json")
    assert led["private_test_content_included"] is False
    lr = _load(OUT / "learning_readiness" / "audit.json")
    assert lr["ready_for_formal_model_training"] is False

    # 4. Verify required docs exist
    for doc in ("P04c_Report.md", "Trusted_Boundary_and_Models.md", "Open_Research_Assets.md"):
        assert (DOCS / doc).is_file(), f"Missing doc: {doc}"

    # 5. Scan ALL public P04-c outputs & docs for leaked secrets or real SH/SZ security IDs
    leaks = []
    for base in (OUT, DOCS):
        for fp in base.rglob("*"):
            if not fp.is_file() or fp.suffix.lower() in (".parquet", ".png", ".pdf"):
                continue
            txt = fp.read_text(encoding="utf-8", errors="replace")
            for pat in SECRET_RES:
                if pat.search(txt):
                    leaks.append((str(fp.relative_to(ROOT)), f"secret:{pat.pattern}"))
            if REAL_SEC_RE.search(txt):
                leaks.append((str(fp.relative_to(ROOT)), "real_security_id"))
    assert not leaks, f"Secret/egress leaks found in public P04-c artifacts: {leaks[:10]}"

    print(
        json.dumps(
            {
                "p04c_verify": "PASSED",
                "h0_hash": h0_hash,
                "nova_pin": EXPECTED_NOVA_PIN,
                "p04c_total_conservative_cny": acc["p04c_total_conservative_cny"],
                "bound_violations": acc["reservation_bound_violations_count"],
                "m1_cert_valid": ok,
                "secret_or_id_leaks": 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
