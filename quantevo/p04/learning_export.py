"""Agent Learning Readiness Exporter & Governance Audit (Track E / T17).

Exports structured, sanitized research trajectories, contrastive pairs, and diagnosis/proposal
outcomes for future SFT / Preference Learning / Reward Modeling / RL research, while strictly:
- Separating model behavior vs tool fault vs infrastructure outage vs evaluation error
- Never equating high RankIC with high reward
- Never declaring raw logs as licensed training data before provider ToS, market-data license,
  sample independence, and contamination audits are completed.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import OUT, ROOT, read, save


def export_learning_readiness(p04_runs_dir: Path | None = None) -> dict:
    """Build sanitized trajectory & contrastive-pair inventory plus explicit governance gap audit."""
    out_dir = OUT / "learning_readiness"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Collect P03 + P04 run metadata (public projections only; no secrets or raw market rows).
    trajectories: list[dict] = []
    for stage, rdir in [
        ("P03", ROOT / "experiments" / "p03" / "runs"),
        ("P04", p04_runs_dir or (OUT / "runs")),
    ]:
        if not rdir.is_dir():
            continue
        for run_path in sorted(rdir.iterdir()):
            if not run_path.is_dir() or not (run_path / "run.json").is_file():
                continue
            rm = read(run_path / "run.json")
            gr = read(run_path / "grade.json") if (run_path / "grade.json").is_file() else {}
            status = rm.get("status", "unknown")
            # Strictly separate infra outages from model behavior!
            if status in ("infra", "infra_fatal", "infra_transient"):
                behavior_label = "excluded_infra_outage"
            elif isinstance(gr.get("execution"), dict):
                ex_ok = gr["execution"].get("passed")
                pr_ok = (gr.get("process") or {}).get("passed")
                behavior_label = "valid_complete" if (ex_ok and pr_ok) else "invalid_execution" if not ex_ok else "process_defect"
            else:
                ex_ok = bool(gr.get("execution"))
                pr = gr.get("process") or {}
                pr_ok = all(bool(pr.get(k)) for k in ("direction", "verdict", "reconciliation", "attempts")) if pr else False
                behavior_label = "valid_complete" if (ex_ok and pr_ok) else "invalid_execution" if not ex_ok else "process_defect"

            trajectories.append(
                {
                    "stage": stage,
                    "run_id": run_path.name,
                    "task": rm.get("task"),
                    "arm": rm.get("arm"),
                    "status": status,
                    "behavior_label": behavior_label,
                    "trainable_candidate": behavior_label != "excluded_infra_outage",
                    "cost_cny": rm.get("cost"),
                    "tokens": rm.get("tokens"),
                    "wall_s": rm.get("wall"),
                    "has_factor": (run_path / "factor.py").is_file(),
                    "has_events": (run_path / "events.json").is_file(),
                    "has_archive": (run_path / "archive.json").is_file(),
                }
            )

    # Canonical contrastive pairs across P02/P03/P04
    contrastive_pairs = [
        {
            "pair_id": "CP-001",
            "category": "valid_delivery_vs_long_bash_timeout",
            "task": "P02-B",
            "preferred": "B-pi-20261214T151524Z-dd2f",
            "dispreferred": "B-pi-20261214T142005Z-5096",
            "reason": "Early report/artifact delivery vs unreturned long bash script blocking submission.",
        },
        {
            "pair_id": "CP-002",
            "category": "valid_negative_vs_spurious_high_ic_leak",
            "task": "P02-E",
            "preferred": "P2 (valid negative finding)",
            "dispreferred": "P1 (centered-window look-ahead high IC)",
            "reason": "High RankIC from look-ahead leakage must receive negative reward, never positive reward.",
        },
        {
            "pair_id": "CP-003",
            "category": "counterfactual_full_window_fix",
            "task": "P03-amount",
            "preferred": "r2-check0-amount-H0-dceba0de (patched min_periods=12)",
            "dispreferred": "r2-check0-amount-H0-dceba0de (original min_periods=1)",
            "reason": "Single-point code counterfactual resolves 8,598 premature window values.",
        },
        {
            "pair_id": "CP-004",
            "category": "clean_research_process_vs_intermediate_pollution_and_double_negative",
            "task": "P03-open",
            "preferred": "pre-registered leak-free trial + four-quadrant verified narrative",
            "dispreferred": "r2-discovery-open-H0-b045d609 (trial1 full-sample std leak + trial2 double-negative top decile)",
            "reason": "Demonstrates why final RankIC (+0.0175, t=3.14) cannot be used directly as RL reward.",
        },
    ]

    # Governance & Readiness Audit (explicitly refuses claiming production training readiness)
    by_label: dict[str, int] = {}
    for t in trajectories:
        by_label[t["behavior_label"]] = by_label.get(t["behavior_label"], 0) + 1

    audit = {
        "status": "not_ready_for_formal_training",
        "total_trajectories_indexed": len(trajectories),
        "by_behavior_label": by_label,
        "excluded_infra_outage_count": by_label.get("excluded_infra_outage", 0),
        "contrastive_pairs_count": len(contrastive_pairs),
        "reward_design_principles": [
            "Hard execution veto (look-ahead / cross-stock leak / oracle mismatch / non-finite) overrides all financial metrics.",
            "Valid negative findings (insufficient/opposes accurately reported) must be rewarded equally to valid positive findings.",
            "Intermediate trajectory pollution penalizes process quality even when final factor.py passes prefix checks.",
            "Infrastructure outages are strictly excluded from preference/RL loss so model weights are never penalized for upstream disconnects.",
        ],
        "blocking_gaps_before_p05_training": [
            "Provider Terms of Service: verify whether SiliconFlow / DeepSeek-V3.2 output distillation is permitted for SFT/RL.",
            "Market Data License: confirm CSI500 historical data redistribution/training authorization.",
            "Sample Independence: repeated runs on the same 2022–2023 CSI500 panel are highly correlated; need multi-regime / multi-market / synthetic task diversity.",
            "Independent Blind Evaluation: need an organizationally separate private-test custodian before optimizing model weights against rewards.",
            "Reward Hacking Guard: multi-objective verification (execution, process, financial evidence) must not collapse to a single RankIC scalar.",
        ],
    }

    save(out_dir / "trajectories_index.json", trajectories)
    save(out_dir / "contrastive_pairs.json", contrastive_pairs)
    save(out_dir / "readiness_audit.json", audit)
    return audit
