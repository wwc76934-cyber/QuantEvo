"""Offline verifier for QuantEvo P04-d deliverables, HMAC certificates, accounting, and egress hygiene."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "experiments" / "p04d"
DOCS = ROOT / "docs" / "p04d"
EXPECTED_H0_HASH = "0cf4bf78540051dffde64c7459afeee317034c838e33036bcab19837c62cf5d6"
EXPECTED_NOVA_PIN = "86983a3b6a4fea2191ffa719022cbeb767397e4f"
ARM_C_ID = "p04d-M1-nova-be959e32-p04c-budget-verdict-d15f842f"

SECRET_RES = [
    re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bqe-[0-9a-f]{32,}\b"),
]
REAL_SEC_RE = re.compile(r"(?:^|[^A-Za-z0-9_])(?:(?:SH|SZ)\d{6}|\d{6}\.(?:SH|SZ))(?:$|[^A-Za-z0-9_])")


def _load(p: Path) -> dict:
    assert p.is_file(), f"Missing required artifact: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> None:
    from quantevo.p04 import AGENTS_H0, LAB_ROOT
    from quantevo.p04.proposer import pack_harness_dir
    from quantevo.p04d.cert_hmac import (
        CERT_VERIFIER_VERSION,
        load_or_create_control_cert_key,
        verify_signed_certificate,
    )
    from quantevo.p04d.proposer_live_d import _contract_digest, _runtime_env_digest

    # 1. Verify formal H0 immutability
    _, h0_hash = pack_harness_dir(AGENTS_H0)
    assert h0_hash == EXPECTED_H0_HASH, f"H0 hash mutated: {h0_hash}"

    # 2. Verify NovaHarness upstream pin & clean working tree
    nova_dir = LAB_ROOT / "src" / "NovaHarness"
    if nova_dir.is_dir():
        head = subprocess.check_output(["git", "-C", str(nova_dir), "rev-parse", "HEAD"], text=True).strip()
        assert head == EXPECTED_NOVA_PIN, f"NovaHarness pin mismatch: {head}"
        dirty = subprocess.check_output(["git", "-C", str(nova_dir), "status", "--porcelain"], text=True).strip()
        assert not dirty, f"NovaHarness dirty: {dirty}"

    # 3. Verify Track A data inventory & long-horizon manifest
    inv = _load(OUT / "data_inventory.json")
    assert inv["no_external_downloads_performed"] is True
    assert inv["sufficient_existing_data_for_p04d"] is True
    assert inv["total_assets_inventoried"] >= 5
    man = _load(OUT / "long_panel_manifest.json")
    assert man["trading_days"] == 4130 and man["instruments"] == 1681

    # 4. Verify Track B BookV3 empirical audit & control-plane HMAC certificate for Arm C
    cfg = _load(ROOT / "configs" / "p04d.json")
    b_aud = _load(OUT / "book_v3_empirical_audit.json")
    assert b_aud["observed_overruns"] == 0
    assert b_aud["estimator_epistemic_classification"] == "empirical_safety_estimate_NOT_mathematical_upper_bound"

    arm_c_cert = _load(OUT / "certificates" / f"{ARM_C_ID}.json")
    key_path = LAB_ROOT / "p04d" / "control" / "cert_hmac.key"
    hmac_verified = False
    if key_path.is_file():
        ok, reason = verify_signed_certificate(
            OUT / "candidates" / ARM_C_ID,
            arm_c_cert,
            secret_key=load_or_create_control_cert_key(key_path),
            expected_parent_hash=EXPECTED_H0_HASH,
            expected_runtime_env_digest=_runtime_env_digest(cfg),
            expected_data_task_contract_hash=_contract_digest(cfg),
            expected_verifier_version=CERT_VERIFIER_VERSION,
        )
        assert ok, f"Arm C HMAC certificate verification failed: {reason}"
        hmac_verified = True

    # 5. Verify Track C confirmatory E1, E2, E3 & strict admission
    e1 = _load(OUT / "e1_confirmatory_l1.json")
    assert e1["plan"]["overall_order_balance"]["AB"] == 6 and e1["plan"]["overall_order_balance"]["BA"] == 6
    assert e1["paired_analysis"]["arm_b"]["valid_complete"] == 12
    assert e1["cand_check_triggers"] == 12

    e2 = _load(OUT / "e2_four_arm_budget_interaction.json")
    assert e2["at_14_calls_trial_discrepancies"]["ARM_D"] == 0
    assert e2["at_20_calls_summary"]["ARM_C"]["valid_complete"] == 2

    e3 = _load(OUT / "e3_confirmatory_l2_and_admission.json")
    assert e3["two_level_admission"]["level1_screen"]["passed"] is True
    assert e3["two_level_admission"]["auto_promoted"] is False
    assert e3["two_level_admission"]["recommendation"] == "reject_retain_H0"

    # 6. Verify Track D long-horizon audits & autonomous 16y research
    liq = _load(OUT / "long_horizon_liquidity_audit.json")
    assert liq["rank_ic_by_split"]["7_combo_resid_vol10_ret5_size_ind"]["full_2010_2025"]["nw_t10"] < -5.0
    mf = _load(OUT / "multifactor_strategy_study.json")
    assert "ew_4f_low_turnover" in mf["minimal_strategy_backtests_2017_2025"]
    s3 = _load(OUT / "stage3_long_horizon_research.json")
    assert set(s3["runs"].keys()) == {"open_liq_16y_long", "open_multifactor_16y_long", "open_strategy_16y_long"}

    # 7. Verify Track E Reward Prototype, Registries, Experience Ledger, Learning Readiness & Accounting
    rw = _load(OUT / "reward_prototype_audit.json")
    assert rw["all_7_counterexample_defenses_passed"] is True

    acc = _load(OUT / "accounting.json")
    assert acc["authorized_budget_cny"] == 40.0
    assert acc["p04d_total_conservative_cny"] <= 40.0
    assert acc["reservation_bound_violations_count"] == 0
    assert acc["p04c_remaining_reused"] is False
    assert acc["prior_uncertain_charges_released"] is False

    _load(OUT / "research_assets" / "hypothesis_registry.json")
    _load(OUT / "research_assets" / "factor_registry.json")
    _load(OUT / "research_assets" / "experiment_registry.json")
    led = _load(OUT / "experience" / "ledger.json")
    assert led["private_test_content_included"] is False
    lr = _load(OUT / "learning_readiness" / "audit.json")
    assert lr["ready_for_p05_formal_training"] is False

    # 8. Verify docs & handoff script exist
    for doc in ("P04d_Report.md", "Data_Reuse_and_Gaps.md", "Trust_RSI_and_Strategy_Details.md", "DATA_COLLECTION_HANDOFF.md"):
        assert (DOCS / doc).is_file(), f"Missing doc: {doc}"
    assert (ROOT / "scripts" / "p04d_optional_fetch_2009_2013_financials.py").is_file()

    # 9. Secret & real security ID egress hygiene scan across ALL public P04-d files & docs
    leaks = []
    for base in (OUT, DOCS):
        for fp in base.rglob("*"):
            if not fp.is_file() or fp.suffix.lower() in (".parquet", ".npz", ".png", ".pdf"):
                continue
            txt = fp.read_text(encoding="utf-8", errors="replace")
            for pat in SECRET_RES:
                if pat.search(txt):
                    leaks.append((str(fp.relative_to(ROOT)), f"secret:{pat.pattern}"))
            if REAL_SEC_RE.search(txt):
                leaks.append((str(fp.relative_to(ROOT)), "real_security_id"))
    assert not leaks, f"Leaks detected in public P04-d artifacts: {leaks[:10]}"

    print(
        json.dumps(
            {
                "p04d_verify": "PASSED",
                "h0_hash": h0_hash,
                "nova_pin": EXPECTED_NOVA_PIN,
                "arm_c_hmac_verified": hmac_verified,
                "p04d_total_conservative_cny": acc["p04d_total_conservative_cny"],
                "bound_violations": acc["reservation_bound_violations_count"],
                "reward_7_hacks_passed": rw["all_7_counterexample_defenses_passed"],
                "secret_or_id_leaks": 0,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
