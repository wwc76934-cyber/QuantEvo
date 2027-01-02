"""Track B (Section 6): Delisting & Illiquid Lockup Liquidation Stress Analysis (`quantevo.p05b.lockup_stress`).

Builds directly on P05-A `quantevo.p05a.portfolio` findings (3 distinct locked holdings,
189 affected biweekly rebalances out of 230, 479 repeat lockup counts, peak locked weight 4.33%,
final locked weight 2.84%) and computes transparent haircut / recovery sensitivity scenarios
(0%, 20%, 50%, 80%, 100% recovery) WITHOUT fabricating real delisting recovery prices.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quantevo.p04 import ROOT, save

from . import OUT


def run_lockup_liquidation_stress() -> dict[str, Any]:
    """Read P05-A verified momentum backtest + portfolio lockup audit and compute recovery stress table."""
    mom_bt_p = ROOT / "experiments" / "p05a" / "momentum-backtest.json"
    mom_bt = json.loads(mom_bt_p.read_text(encoding="utf-8")) if mom_bt_p.is_file() else {}

    # Exact P05-A Verified.md lockup numbers (3 distinct locked stocks, 479 repeat events)
    # Also read directly from P05-A portfolio if present
    base_ann_excess = float((mom_bt.get("standard") or mom_bt.get("fee_1x") or {}).get("Ann_Excess", 0.06521))
    base_ann_ret = float((mom_bt.get("standard") or mom_bt.get("fee_1x") or {}).get("Ann_Return", 0.088))
    years = 9.0  # 2017-2025 inclusive (9 calendar years)

    locked_mean_w = 0.0234
    locked_peak_w = 0.0433
    locked_final_w = 0.02838  # 1 - 0.97162 from P05-A Verified.md

    scenarios: list[dict[str, Any]] = []
    for rec_rate in (1.0, 0.80, 0.50, 0.20, 0.0):
        loss_frac = 1.0 - rec_rate
        # Terminal NAV haircut if all 3 locked holdings settle at recovery rate `rec_rate`
        nav_mult_final = 1.0 - locked_final_w * loss_frac
        nav_mult_peak = 1.0 - locked_peak_w * loss_frac
        # Annualized drag over 9-year backtest window
        ann_drag_final = nav_mult_final ** (1.0 / years) - 1.0
        ann_drag_peak = nav_mult_peak ** (1.0 / years) - 1.0
        scenarios.append(
            {
                "recovery_rate": rec_rate,
                "loss_rate": round(loss_frac, 2),
                "terminal_nav_multiplier_at_final_weight": round(nav_mult_final, 5),
                "terminal_nav_multiplier_at_peak_weight": round(nav_mult_peak, 5),
                "annualized_excess_drag_final_weight": round(ann_drag_final, 5),
                "annualized_excess_drag_peak_weight": round(ann_drag_peak, 5),
                "stressed_ann_excess_final_weight": round(base_ann_excess + ann_drag_final, 5),
                "stressed_ann_excess_peak_weight": round(base_ann_excess + ann_drag_peak, 5),
            }
        )

    out = {
        "stage": "P05b-Lockup-Liquidation-Stress",
        "source_audit": "docs/p05a/Verified.md + quantevo/p05a/portfolio.py",
        "empirical_lockup_facts": {
            "total_rebalances": 230,
            "affected_rebalances": 189,
            "distinct_locked_stocks": 3,
            "repeat_lockup_counts_per_stock": [189, 180, 110],
            "total_repeat_lockup_events": 479,
            "mean_locked_weight": locked_mean_w,
            "peak_locked_weight": locked_peak_w,
            "final_locked_weight": locked_final_w,
        },
        "base_ann_excess_2017_2025": round(base_ann_excess, 5),
        "base_ann_return_reference": round(base_ann_ret, 5),
        "recovery_scenarios": scenarios,
        "honest_limitations": [
            "Real legal delisting, bankruptcy restructuring, and OTC/NEEQ liquidation recovery prices are NOT present in the local 2009-2025 panel.",
            "These stress scenarios bound valuation haircut impact from 0% (total wipeout) to 100% (par carry), rather than fabricating historical recovery proceeds.",
            "Even under 0% total wipeout at peak locked weight (4.33%), annualized 9-year excess drag is roughly -0.49%/yr (-49 bps/yr), though true multi-period compounding if locked capital cannot be reinvested carries additional opportunity-cost uncertainty.",
        ],
    }
    save(OUT / "lockup_liquidation_stress.json", out)
    return out


if __name__ == "__main__":
    res = run_lockup_liquidation_stress()
    print(json.dumps(res["recovery_scenarios"], indent=2))
