"""Offline verification script for QuantEvo P04 (zero model cost, zero mutation)."""
from __future__ import annotations

import json
from pathlib import Path

from quantevo.p04 import AGENTS_H0, NOVA_PIN, OUT, ROOT, read
from quantevo.p04.experience_ledger import FORBIDDEN_PRIVATE_MARKERS, QuantExperienceLedger
from quantevo.p04.nova_bridge import verify_upstream
from quantevo.p04.proposer import pack_harness_dir


def main() -> None:
    meta = verify_upstream()
    assert meta["pin"] == NOVA_PIN and meta["clean"] is True

    required = [
        OUT / "nova_integration.json",
        OUT / "diagnostics_benchmark.json",
        OUT / "p03_open_trajectory_chain.json",
        OUT / "experience" / "ledger.json",
        OUT / "learning_readiness" / "readiness_audit.json",
    ]
    for p in required:
        assert p.is_file(), f"Missing P04 artifact: {p}"
        _ = read(p)

    # Verify zero private test leakage in Experience Ledger
    ledger_txt = (OUT / "experience" / "ledger.json").read_text(encoding="utf-8")
    for m in FORBIDDEN_PRIVATE_MARKERS:
        assert m not in ledger_txt, f"Private marker leaked in ledger: {m}"

    bundle_txt, h0_hash = pack_harness_dir(AGENTS_H0)
    assert len(bundle_txt) > 500

    ledger = QuantExperienceLedger()
    rendered = ledger.render_for_proposer()
    assert "p03-H2" in rendered and "p03-H3" in rendered

    print(
        f"PASS P04 offline verify | nova={NOVA_PIN[:8]} | h0_sha={h0_hash[:12]} | "
        f"ledger_entries={len(ledger.load_entries())}"
    )


if __name__ == "__main__":
    main()
