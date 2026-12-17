"""Track A2 & D4: Real Pi Agent Hidden Evaluation Custody Runner (`quantevo.p05c.hidden_eval_runner`).

Freezes `R0-C` AND the best surviving P05-C Shadow/Candidate Harness onto the 3 brand-new
Hidden Evaluation tasks (`hid_skew_lowturn_16y`, `hid_ep_falsify_16y`, `hid_liq_smooth_strat_16y`)
that were NEVER shown to the Proposer, Attribution Agent, or Selection experiments.

Executes REAL containerized Pi Agent rollouts via `custody_real.py` with:
- Out-of-band manifest SHA-256 pinning
- Single-shot atomic `execution.jsonl` lock (`O_CREAT | O_EXCL`)
- Real metered token/CNY/wall-clock accounting (`usage.json`)
- Aggregate-only public release (`aggregate_release.json`)
- Honest `organizational_isolation: false` disclosure (developer-hosted custody verification).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from quantevo.p04 import ROOT, read, save

from . import LAB, OUT, PARENT_H0_HASH
from .custody_real import grade_custody_case_real_pi, prepare_and_freeze_custody_case
from .harness_r0c import ensure_r0c_and_sham

HIDDEN_TASKS = ("hid_skew_lowturn_16y", "hid_ep_falsify_16y", "hid_liq_smooth_strat_16y")


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_hidden_custody_comparison(
    *,
    research_model_key: str = "R_GLM53F",
    budget_cny: float = 31.55,
    candidate_harness_dir: Path | None = None,
    candidate_label: str = "",
) -> dict[str, Any]:
    cfg = read(ROOT / "configs" / "p05c.json")
    r0c_dir, _, _, _ = ensure_r0c_and_sham(force=False)
    tasks = [cfg["tasks"][tid] for tid in HIDDEN_TASKS]

    # Auto-detect best surviving shadow/candidate harness from `rsi_lineage_p05c.json` if not explicitly passed
    if candidate_harness_dir is None:
        lin_p = OUT / "rsi_lineage_p05c.json"
        if lin_p.is_file():
            lin = read(lin_p)
            if lin.get("r2_shadow"):
                candidate_harness_dir = ROOT / lin["r2_shadow"]["dir"]
                candidate_label = "R2_shadow"
            elif lin.get("r1_shadow"):
                candidate_harness_dir = ROOT / lin["r1_shadow"]["dir"]
                candidate_label = "R1_shadow"
            else:
                # Pick the highest quality_v2_delta certified candidate for honest hidden generalization check
                best_cand = None
                best_delta = -999.0
                for rnd in ("round1", "round1b_exp_driven"):
                    cp = OUT / f"controlled_rsi_{rnd}.json"
                    if cp.is_file():
                        co = read(cp)
                        d = float((co.get("summary") or {}).get("quality_v2_delta", -999.0))
                        if d > best_delta and co.get("candidate_dir"):
                            best_delta = d
                            best_cand = (Path(co["candidate_dir"]) / "files", f"{rnd}_best_unadmitted_cand")
                if best_cand and best_cand[0].is_dir():
                    candidate_harness_dir, candidate_label = best_cand

    custody_root = LAB / "custody_hidden"
    custody_root.mkdir(parents=True, exist_ok=True)

    # 1. Freeze & Grade R0-C on Hidden Evaluation Set
    c_r0c = custody_root / "case_r0c_hidden"
    f_r0c = prepare_and_freeze_custody_case(
        case_dir=c_r0c,
        harness_dir=r0c_dir,
        harness_label="R0-C",
        model_key=research_model_key,
        tasks=tasks,
        panel_kind="real_16y",
    )
    agg_r0c = grade_custody_case_real_pi(
        c_r0c,
        approved_pin=f_r0c["manifest_sha256"],
        budget_cny=budget_cny,
        port=18350,
        organizational_isolation=False,
    )

    # 2. Freeze & Grade Best Shadow/Candidate Harness on Hidden Evaluation Set (if available)
    agg_cand = None
    f_cand = None
    if candidate_harness_dir and candidate_harness_dir.is_dir():
        c_cand = custody_root / f"case_{candidate_label}_hidden"
        f_cand = prepare_and_freeze_custody_case(
            case_dir=c_cand,
            harness_dir=candidate_harness_dir,
            harness_label=candidate_label,
            model_key=research_model_key,
            tasks=tasks,
            panel_kind="real_16y",
        )
        agg_cand = grade_custody_case_real_pi(
            c_cand,
            approved_pin=f_cand["manifest_sha256"],
            budget_cny=budget_cny,
            port=18351,
            organizational_isolation=False,
        )

    delta_summary = None
    if agg_cand is not None:
        delta_summary = {
            "quality_v2_delta": round(agg_cand["mean_quality_v2"] - agg_r0c["mean_quality_v2"], 4),
            "passed_delta": int(agg_cand["passed"] - agg_r0c["passed"]),
            "fatal_delta": int(agg_cand["fatal_violation_runs"] - agg_r0c["fatal_violation_runs"]),
            "cost_ratio": round(agg_cand["real_total_cost_cny"] / max(agg_r0c["real_total_cost_cny"], 1e-6), 4),
            "dim_deltas": {
                k: round(agg_cand["mean_dimension_scores"][k] - agg_r0c["mean_dimension_scores"][k], 4)
                for k in agg_r0c["mean_dimension_scores"]
            },
        }

    out = {
        "stage": "P05c-Independent-Hidden-Custody-Evaluation",
        "custody_protocol": "quantevo-p05c-real-pi-custody-v2",
        "real_pi_agent_executed": True,
        "organizational_isolation": False,
        "isolation_disclosure": (
            "Executed via real containerized Pi Agent rollouts on 3 brand-new Hidden Evaluation tasks "
            "never shown to Attribution, Proposer, or Selection. Executed on developer's machine "
            "(organizational_isolation=False), so treated as developer-hosted custody verification rather "
            "than an externally isolated organizational blind test."
        ),
        "formal_h0_untouched": PARENT_H0_HASH,
        "hidden_task_ids": list(HIDDEN_TASKS),
        "model_key": research_model_key,
        "model_id": cfg["models"][research_model_key]["id"],
        "r0c_aggregate_release": agg_r0c,
        "candidate_label": candidate_label or None,
        "candidate_aggregate_release": agg_cand,
        "hidden_delta": delta_summary,
        "finished_utc": _utc(),
    }
    save(OUT / "hidden_custody_evaluation.json", out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--research-model", default="R_GLM53F")
    ap.add_argument("--budget-cny", type=float, default=31.55)
    ap.add_argument("--candidate-dir", default="")
    ap.add_argument("--candidate-label", default="")
    args = ap.parse_args()
    res = run_hidden_custody_comparison(
        research_model_key=args.research_model,
        budget_cny=args.budget_cny,
        candidate_harness_dir=Path(args.candidate_dir) if args.candidate_dir else None,
        candidate_label=args.candidate_label,
    )
    print(json.dumps({"r0c": res["r0c_aggregate_release"], "cand": res["candidate_aggregate_release"], "delta": res["hidden_delta"]}, indent=2))
