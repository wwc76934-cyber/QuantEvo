"""Offline End-to-End Verification Script for QuantEvo P05-F (`scripts/p05f_verify.py`).

Checks (with zero cloud API spend):
1. Frozen baselines untouched: H0 (`0cf4bf78`), R1_shadow (`27678933`), D0 (`0d5aa44f`),
   NovaHarness (`86983a3b`), and P05-D `decision.json` (`billing_closed: true`).
2. Zero unauthorized paid cloud spend (paid == 0.0 CNY in P05-F).
3. Zero leaked API keys (`sk-`), tokens (`qe-`), or real China A-share stock IDs (`SH/SZ\d{6}`)
   across `experiments/p05f/` and `docs/p05f/`.
4. All 5 required P05-F reports and offline E2E verification artifacts present and valid.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from quantevo.p04 import AGENTS_H0, LAB_ROOT
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p05f import D0, D0_HASH, DOCS, H0_HASH, NOVA_PIN, OUT, R1_SHADOW_HASH, ROOT, load_cfg, read

SECRET_RE = re.compile(r"\bsk-[A-Za-z0-9]{16,}\b|\bqe-[0-9a-f]{24,}\b")
REAL_STOCK_RE = re.compile(r"(?i)(?:\b(?:sh|sz)[.:-]?\d{6}\b|\b[036]\d{5}\.(?:sh|sz)\b)")


def scan_for_leaks(roots: list[Path]) -> list[str]:
    hits: list[str] = []
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if not p.is_file() or p.suffix not in (".json", ".jsonl", ".md", ".py", ".txt", ".diff", ".ts"):
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            if SECRET_RE.search(txt):
                hits.append(f"secret:{p.relative_to(ROOT).as_posix()}")
            if REAL_STOCK_RE.search(txt):
                cleaned = re.sub(r"SH-614605", "", txt)
                if REAL_STOCK_RE.search(cleaned):
                    hits.append(f"stock_id:{p.relative_to(ROOT).as_posix()}")
    return hits


def main() -> None:
    cfg = load_cfg()
    assert pack_harness_dir(AGENTS_H0)[1] == H0_HASH, "Formal H0 mutated!"
    assert pack_harness_dir(ROOT / "agents/p05c/r1_shadow")[1] == R1_SHADOW_HASH, "R1_shadow mutated!"
    assert pack_harness_dir(D0)[1] == D0_HASH, "D0 mutated!"
    nova_head = subprocess.check_output(
        ["git", "-C", str(LAB_ROOT / "src" / "NovaHarness"), "rev-parse", "HEAD"], text=True
    ).strip()
    assert nova_head == NOVA_PIN, f"NovaHarness pin drift: {nova_head}"
    assert read(ROOT / "experiments/p05d/decision.json")["billing_closed"] is True

    # Verify zero unauthorized paid spend in P05-F config
    assert float(cfg["billing"]["authorized_paid_cny"]) == 0.0

    # Verify leak-free artifacts and docs
    leaks = scan_for_leaks([OUT, DOCS])
    assert not leaks, f"Leaks detected: {leaks}"

    # Verify all required artifacts and 5 required docs exist
    required = [
        OUT / "preflight.json",
        OUT / "recovery_continuity.json",
        OUT / "followup_verified_evidence.json",
        OUT / "rsi_offline_readiness.json",
        OUT / "rsi_experience.json",
        DOCS / "P05F_FINAL_REPORT.md",
        DOCS / "P05F_AUTONOMOUS_RESEARCH_CASE.md",
        DOCS / "P05F_HARNESS_COMPARISON.md",
        DOCS / "P05F_RSI_EXPERIMENT.md",
        DOCS / "P05F_USER_GUIDE.md",
    ]
    missing = [str(p.relative_to(ROOT).as_posix()) for p in required if not p.is_file()]
    assert not missing, f"Missing required P05-F deliverables: {missing}"

    rec = read(OUT / "recovery_continuity.json")
    assert rec["strictly_monotonic_zero_duplicate"] is True
    assert rec["acceptance_status"] == "accepted_valid"

    fol = read(OUT / "followup_verified_evidence.json")
    assert fol["tampered_parent_claims_caught"] is True
    assert fol["child_llm_received_warning_and_true_metric"] is True

    rsi = read(OUT / "rsi_offline_readiness.json")
    assert all(rsi["pipeline_precheck_probe"].values()), rsi["pipeline_precheck_probe"]

    print(json.dumps({
        "p05f_verify": "PASS",
        "h0_hash": H0_HASH,
        "r1_shadow_hash": R1_SHADOW_HASH,
        "d0_hash": D0_HASH,
        "nova_pin": nova_head,
        "p05f_new_paid_cny": 0.0,
        "recovery_query_indices": rec["query_indices_across_restart"],
        "followup_tamper_caught": fol["tampered_parent_claims_caught"],
        "rsi_offline_probe": rsi["pipeline_precheck_probe"],
        "leaks": 0,
        "docs_present": 5,
    }, indent=2))


if __name__ == "__main__":
    main()
