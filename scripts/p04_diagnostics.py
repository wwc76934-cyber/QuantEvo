"""Run zero-cost P04 offline audits: NovaHarness integration check, D0/D1/D2 diagnostics, learning readiness."""
from __future__ import annotations

import json
import sys

from quantevo.p04 import OUT, ROOT, read, save
from quantevo.p04.adapter import QuantEvoAdapter
from quantevo.p04.diagnostics import run_canonical_p03_diagnostics
from quantevo.p04.experience_ledger import QuantExperienceLedger
from quantevo.p04.judge import audit_private_custody
from quantevo.p04.learning_export import export_learning_readiness
from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.pool_admission import audit_pool_design
from quantevo.p04.trajectory import reconstruct_p03_open_trajectory


def main() -> None:
    cfg = read(ROOT / "configs" / "p04.json")
    mods = load_nova_modules(verify=True)
    meta = mods["_meta"]

    # Seed Experience Ledger from P03 read-only history
    ledger = QuantExperienceLedger()
    seeded = ledger.seed_from_p03()

    # Verify QuantEvoAdapter implements NovaHarness minibatch.adapters.Adapter
    adapter = QuantEvoAdapter(cfg, ledger=ledger)
    qs = adapter.questions()
    h0_bundle = adapter.initial_harness()
    pool_check = audit_pool_design(["C1", "C2", "C3"], {"C1": [], "C2": [], "C3": ["C1"]}, seed=cfg["seed"], n_rows=12)

    nova_audit = {
        "upstream": meta,
        "component_classification": {
            "directly_reused": [
                "src/evaluator/runtime/official/freeform/bundle.py (pack, unpack, files, diff)",
                "src/rsi/minibatch/adapters.py (Adapter base contract)",
                "src/rsi/minibatch/freeform.py (changed_values, change_summary, touched)",
                "src/rsi/minibatch/freeform_proposer.py (Work isolated working-copy editor)",
                "src/rsi/attr_agent/agent.py (Agent tool loop, caching, receipts)",
                "src/rsi/attr_agent/tools.py (Session, Run, Files, grep_run, diff_runs, check_claim)",
                "src/rsi/minibatch/item_contrast.py (compact, whole_run_failure, plan)",
                "src/rsi/minibatch/decision.py (matches)",
                "src/rsi/minibatch/pool.py (never_on, sample)",
                "src/rsi/factorial_fit.py (fit, estimable)",
                "src/rsi/grade_rule.py (score, passed)",
                "src/rsi/experience.py (load, save, render_pool)",
            ],
            "thin_adapters": [
                "quantevo/p04/nova_bridge.py (pin verification + non-invasive Windows fcntl lock shim)",
                "quantevo/p04/gateway_server.py:GatewayTransport (connects NovaHarness Agent to QuantEvo SQLite gateway)",
                "quantevo/p04/adapter.py:QuantEvoAdapter (bridges NovaHarness Adapter contract to Docker Pi & P04 Judge)",
                "quantevo/p04/attribution.py:materialize_nova_case (projects QuantEvo runs to NovaHarness case format)",
            ],
            "quant_domain_extensions": [
                "quantevo/p04/gateway_book.py (8-class fault isolation + conservative uncertain billing)",
                "quantevo/p04/judge.py (block-shared hidden probes, 4-dimension unaggregated grading, statistical tiers)",
                "quantevo/p04/trajectory.py (experiment chain snapshots, untracked bash flagging, contamination tracing)",
                "quantevo/p04/diagnostics.py (full-window, prefix truncation, 2-stock monotonicity, 4-quadrant, single-point patch)",
                "quantevo/p04/proposer.py:GuardedProposerSession (immutable trusted-plane path & content guard)",
                "quantevo/p04/pool_admission.py (Human Review Gate + private custody cap + outage sensitivity)",
            ],
            "not_introduced_in_p04": [
                "Unattended multi-lane auto-merge daemon (minibatch/loop.py auto-promotion disabled by Human Review Gate)",
                "Vector memory / automated long-term RAG memory",
                "Web/URL retrieval attribution stages (web-search specific)",
                "Automated SFT/RL weight training loop",
            ],
        },
        "adapter_check": {
            "adapter_name": adapter.name,
            "is_nova_adapter_subclass": isinstance(adapter, mods["adapters"].Adapter),
            "questions": qs,
            "h0_bundle_bytes": len(h0_bundle.encode("utf-8")),
            "p03_experience_seeded_now": seeded,
            "pool_design_audit": {
                "unreachable": pool_check["unreachable"],
                "switch_on_counts": pool_check["switch_on_counts"],
                "design_identifiable": pool_check["design_identifiable"],
            },
        },
        "private_custody": audit_private_custody(),
    }
    save(OUT / "nova_integration.json", nova_audit)

    # Reconstruct real P03 open trajectory contamination chain
    open_chain = reconstruct_p03_open_trajectory()
    save(OUT / "p03_open_trajectory_chain.json", open_chain)

    # Run canonical 5-case D0/D1/D2 quantitative diagnostics
    diag = run_canonical_p03_diagnostics(use_docker=False)

    # Export Agent Learning Readiness audit
    learning = export_learning_readiness()

    print(
        json.dumps(
            {
                "nova_pin": meta["pin"],
                "adapter_subclass": nova_audit["adapter_check"]["is_nova_adapter_subclass"],
                "diagnostics_d2_hits": diag["comparison_matrix"]["D2_contrastive_plus_executable_quant"]["cases_root_cause_localized"],
                "open_chain_contaminated": open_chain["contamination"]["has_process_contamination"],
                "learning_trajectories": learning["total_trajectories_indexed"],
                "private_volume_present": nova_audit["private_custody"]["volume_present"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
