"""Zero-model-cost offline audit & verification for QuantEvo P04-c (Track A/B/C)."""
from __future__ import annotations

import json
from pathlib import Path

from quantevo.p04 import AGENTS_H0, NOVA_PIN, ROOT, read, save
from quantevo.p04.nova_bridge import verify_upstream
from quantevo.p04c import LAB, OUT, PARENT_H0_HASH
from quantevo.p04c.admission_c import verify_candidate_three_gates
from quantevo.p04c.budget import compute_request_reservation
from quantevo.p04c.incident import save_incident_disposition
from quantevo.p04c.synth_panel import generate_synthetic_panel


def main() -> None:
    meta = verify_upstream()
    assert meta["pin"] == NOVA_PIN and meta["clean"] is True
    cfg = read(ROOT / "configs" / "p04c.json")

    # 1. T01 Incident disposition (zero data re-transmission)
    inc = save_incident_disposition(security_regression_passed=True, real_data_authorized=False)

    # 2. Authorized synthetic panel manifest
    _, synth_manifest = generate_synthetic_panel(LAB / "synth_panel")
    save(OUT / "synth_panel_manifest.json", synth_manifest)

    # 3. T04 Budget reservation comparison (P04-b fixed-1M reserve vs P04-c per-request BookV3 reserve)
    sample_proposer_req = {
        "model": "zai-org/GLM-5.3",
        "messages": [{"role": "user", "content": "QuantEvo Proposer repair prompt. " * 400}],
        "max_tokens": 4096,
    }
    budget_cmp = {}
    for mkey, minfo in cfg["models"].items():
        cost_micro, toks_upper, br = compute_request_reservation(
            sample_proposer_req,
            effective_context_cap=minfo["effective_context_cap"],
            visible_output_cap=minfo["visible_output_cap"],
            reasoning_upper_cap=minfo["reasoning_upper_cap"],
            price_input=minfo["price_in"],
            price_output=minfo["price_out"],
        )
        budget_cmp[mkey] = {
            "model_id": minfo["id"],
            "price_in_out_cny_per_mtok": [minfo["price_in"], minfo["price_out"]],
            "p04c_sample_proposer_reserve_cny": round(cost_micro / 1e6, 6),
            "p04c_sample_tokens_upper": toks_upper,
            "breakdown": br,
        }
    p04b_cost = read(ROOT / "experiments" / "p04b" / "cost.json")
    budget_audit = {
        "p04b_historical_ledger_preserved": {
            "settled_count": p04b_cost["count"]["settled"],
            "settled_cny": round(p04b_cost["cost"]["settled"] / 1e6, 6),
            "uncertain_count": p04b_cost["count"]["uncertain"],
            "uncertain_cny": round(p04b_cost["cost"]["uncertain"] / 1e6, 6),
            "total_conservative_cny": p04b_cost["total_cny"],
            "uncertain_released_without_provider_bill": False,
        },
        "p04b_vs_p04c_glm53_single_request_reserve_cny": {
            "p04b_full_1m_context": 9.392128,
            "p04c_per_request_sample_proposer": budget_cmp["M2"]["p04c_sample_proposer_reserve_cny"],
            "reduction_factor": round(9.392128 / max(1e-6, budget_cmp["M2"]["p04c_sample_proposer_reserve_cny"]), 2),
        },
        "by_model": budget_cmp,
    }
    save(OUT / "budget_audit.json", budget_audit)

    # 4. T08/T09 Independent negative gate audit on P04-b `4f349ec1`
    orig_dir = ROOT / "experiments" / "p04b" / "candidates" / "reporting-M1-c01-trials-reconcile-4f349ec1"
    orig_cert = verify_candidate_three_gates(orig_dir, premise_verified=True, run_pi_reachability=False)
    save(OUT / "certificates" / "p04b-4f349ec1-negative-audit.json", orig_cert)

    print(
        json.dumps(
            {
                "nova_pin": meta["pin"],
                "incident_id": inc["incident_id"],
                "real_data_resumption_allowed": inc["real_market_data_api_resumption_allowed"],
                "glm53_reserve_cny": budget_cmp["M2"]["p04c_sample_proposer_reserve_cny"],
                "glm53_reduction_x": budget_audit["p04b_vs_p04c_glm53_single_request_reserve_cny"]["reduction_factor"],
                "p04b_4f349ec1_public": orig_cert["gate2"]["public_score"],
                "p04b_4f349ec1_hidden": orig_cert["gate2"]["hidden_score"],
                "p04b_4f349ec1_gate3": orig_cert["gate3"]["passed"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
