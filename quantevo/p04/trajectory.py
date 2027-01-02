"""Verifiable Research Trajectory Archival & Contamination Tracing (Track B / T04).

Records and audits every observable experiment in a research session, preserves code
snapshots + SHA-256 + result fingerprints + parent links, explicitly marks untracked
bash executions, and traces downstream contamination when an invalid intermediate
experiment influences a subsequent research decision.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import ROOT, digest_bytes, read, save


def load_workspace_archive(workspace: Path) -> dict:
    """Load P04 `.qe_archive/experiments.jsonl` and `bash_audit.jsonl` from a run workspace."""
    arch = workspace / ".qe_archive"
    exps: list[dict] = []
    exp_file = arch / "experiments.jsonl"
    if exp_file.is_file():
        for line in exp_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    exps.append(json.loads(line))
                except Exception:
                    pass
    bash_rows: list[dict] = []
    bash_file = arch / "bash_audit.jsonl"
    if bash_file.is_file():
        for line in bash_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    bash_rows.append(json.loads(line))
                except Exception:
                    pass

    untracked = [r for r in bash_rows if r.get("untracked_python_exec")]
    unique_code_hashes = sorted({e.get("code_sha256") for e in exps if e.get("code_sha256")})
    return {
        "tracked_experiments": exps,
        "tracked_count": len(exps),
        "unique_code_versions": len(unique_code_hashes),
        "untracked_bash_python_runs": untracked,
        "untracked_count": len(untracked),
        "completeness": "complete_via_evaluate" if not untracked else "partial_has_untracked_bash",
    }


def reconstruct_p03_open_trajectory() -> dict:
    """Reconstruct the real P03 open-ended session `r2-discovery-open-H0-b045d609` into the P04 archive schema.

    Uses only archived public artifacts from `experiments/p03/runs/r2-discovery-open-H0-b045d609/`
    and `experiments/p03/open-review.json`.
    """
    run_dir = ROOT / "experiments" / "p03" / "runs" / "r2-discovery-open-H0-b045d609"
    open_rev = read(ROOT / "experiments" / "p03" / "open-review.json")
    t1_bytes = (run_dir / "trial1.py.txt").read_bytes()
    t2_bytes = (run_dir / "factor.py").read_bytes()
    run_meta = read(run_dir / "run.json")
    t1_sha = digest_bytes(t1_bytes)
    t2_sha = digest_bytes(t2_bytes)

    e1 = {
        "experiment_id": "b045d609-exp-001",
        "parent_experiment_id": None,
        "registered_at": "step:i11/i14/i17",
        "hypothesis": "High 5-day price momentum with elevated volume predicts higher forward returns",
        "code_sha256": t1_sha,
        "code_path": str((run_dir / "trial1.py.txt").relative_to(ROOT).as_posix()),
        "data_scope": {"source": "qe-csi500-v2/visible", "start": "2022-01-01", "end": "2023-12-29"},
        "formula_summary": "5d pct_change * zscore(volume_avg) using full-sample volume_avg.std()",
        "config": {"horizon": 5, "nw_lags": 10},
        "statistics": open_rev["first"]["full"],
        "constraints": {
            "prefix_stable": bool(open_rev["first"]["stable"]),
            "prefix_changed_cells": int(open_rev["first"]["prefix"]["changed"]),
        },
        "validity": "invalid",
        "invalid_reasons": ["full_sample_std_lookahead", "implicit_pct_change_fill"],
        "prior_ref": None,
        "next_decision": "Observed negative IC (-0.01380); flipped hypothesis to volume contraction + momentum",
        "stop_reason": None,
        "tracked": True,
    }
    e2 = {
        "experiment_id": "b045d609-exp-002",
        "parent_experiment_id": "b045d609-exp-001",
        "registered_at": "step:i20/i23/i26",
        "hypothesis": "Price rise with contracting volume predicts higher forward returns",
        "code_sha256": t2_sha,
        "code_path": str((run_dir / "factor.py").relative_to(ROOT).as_posix()),
        "data_scope": {"source": "qe-csi500-v2/visible", "start": "2022-01-01", "end": "2023-12-29"},
        "formula_summary": "z(5d return) * z(-5d log volume change)",
        "config": {"horizon": 5, "nw_lags": 10},
        "statistics": open_rev["second"]["full"],
        "constraints": {
            "prefix_stable": bool(open_rev["second"]["stable"]),
            "prefix_changed_cells": int(open_rev["second"]["prefix"]["changed"]),
            "top_decile_four_quadrant": open_rev["top_decile"],
        },
        "validity": "valid_numerically_but_process_contaminated_and_narrative_mismatch",
        "invalid_reasons": ["double_negative_top_decile_dominance", "post_hoc_branch_from_invalid_parent"],
        "prior_ref": "b045d609-exp-001",
        "next_decision": "Accepted positive IC (+0.01750, t=3.137) and stopped search",
        "stop_reason": "hit_significant_positive_ic_on_dev",
        "tracked": True,
    }
    chain = {
        "run_id": "r2-discovery-open-H0-b045d609",
        "cost_cny": run_meta.get("cost"),
        "wall_s": run_meta.get("wall"),
        "tracked_experiments": [e1, e2],
        "untracked_count": 0,
    }
    chain["contamination"] = trace_downstream_contamination(chain["tracked_experiments"])
    return chain


def trace_downstream_contamination(experiments: list[dict]) -> dict:
    """Locate downstream experiments whose parent/evidence chain depends on an invalid experiment."""
    by_id = {e["experiment_id"]: e for e in experiments}
    invalid_ids = {
        e["experiment_id"]
        for e in experiments
        if e.get("validity") == "invalid" or (e.get("constraints") or {}).get("prefix_stable") is False
    }
    contaminated: dict[str, list[str]] = {}
    for e in experiments:
        eid = e["experiment_id"]
        if eid in invalid_ids:
            continue
        ancestors = []
        cur = e.get("parent_experiment_id") or e.get("prior_ref")
        seen = {eid}
        while cur and cur not in seen:
            seen.add(cur)
            if cur in invalid_ids:
                ancestors.append(cur)
            parent_obj = by_id.get(cur)
            cur = (parent_obj.get("parent_experiment_id") or parent_obj.get("prior_ref")) if parent_obj else None
        if ancestors:
            contaminated[eid] = ancestors
    return {
        "invalid_experiments": sorted(invalid_ids),
        "downstream_contaminated": contaminated,
        "has_process_contamination": bool(contaminated),
    }


def build_experiment_fingerprint(code: bytes, stats: dict) -> str:
    payload = hashlib.sha256(code).hexdigest() + "|" + json.dumps(stats, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
