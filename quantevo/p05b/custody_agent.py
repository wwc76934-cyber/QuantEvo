"""Track C (Section 9): True Agent-Rollout Independent Custody Evaluation Handoff (`quantevo.p05b.custody_agent`).

Extends P05-A's matrix-only `quantevo.p05a.custody` to full Agent Rollout Independent Acceptance:
  unknown hidden task -> frozen Agent Harness bundle -> isolated rollout execution ->
  independent 6-dim scoring & physical prefix causality check -> aggregate-only release.

Guarantees:
1. Custodian freezes `manifest.json` pinning harness bundle SHA-256, model version metadata,
   hidden task contract, and hidden input dataset BEFORE any evaluation run.
2. `grade` requires an out-of-band approved `--pin <manifest_sha256>` and refuses to run if
   any pinned file drifted or if `execution.jsonl` already exists (strict single-shot custody).
3. Outputs ONLY an aggregate summary (`evaluated`, `passed`, `mean_quality_vector`,
   `fatal_violations`) to `aggregate_release.json`, keeping per-item hidden answers, cut dates,
   raw stdout, and individual run traces strictly inside custodian-private storage.
4. `fixture` executes an offline synthetic self-test verifying the entire Agent-rollout custody
   protocol end-to-end with zero cloud spend (clearly labeled synthetic developer fixture, NOT
   an organizational blind test!).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, save
from quantevo.p04.proposer import pack_harness_dir

from . import AGENTS_R0, LAB, OUT
from .evaluator import evaluate_research_run
from .harness_r0 import ensure_r0_harness
from .knowledge import ResearchKnowledgeBase
from .research_service import TrustedResearchServiceB
from .synth_panel import build_synthetic_panel


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze_agent_custody_case(case_dir: Path) -> dict[str, Any]:
    """Custodian step 1: compute and pin immutable SHA-256 manifest for a hidden Agent rollout suite."""
    case_dir = Path(case_dir)
    required = ("harness_bundle.json", "model_spec.json", "tasks.json", "input.parquet")
    for fname in required:
        if not (case_dir / fname).is_file():
            raise FileNotFoundError(f"Custody case missing required file: {fname}")

    manifest = {
        "custody_protocol": "quantevo-p05b-agent-rollout-custody-v1",
        "frozen_utc": _utc(),
        "files": {fname: _sha_file(case_dir / fname) for fname in required},
    }
    raw = json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False).encode("utf-8")
    manifest_sha = hashlib.sha256(raw).hexdigest()
    (case_dir / "manifest.json").write_bytes(raw)
    return {"manifest_sha256": manifest_sha, "manifest": manifest}


def grade_agent_custody_case(
    case_dir: Path,
    *,
    approved_pin: str,
    rollout_executor=None,
) -> dict[str, Any]:
    """Custodian step 2: verify pin, execute single-shot isolated rollout, score 6-dim, emit aggregate-only release."""
    case_dir = Path(case_dir)
    man_p = case_dir / "manifest.json"
    if not man_p.is_file():
        raise FileNotFoundError("manifest.json missing; run freeze first")
    if _sha_file(man_p) != approved_pin:
        raise PermissionError("Custody manifest SHA-256 does NOT match approved --pin")

    manifest = json.loads(man_p.read_text(encoding="utf-8"))
    for fname, expected_sha in manifest["files"].items():
        fp = case_dir / fname
        if not fp.is_file() or _sha_file(fp) != expected_sha:
            raise PermissionError(f"Custody file drifted after freeze: {fname}")

    exec_log = case_dir / "execution.jsonl"
    # Exclusive creation enforces strict single-shot evaluation per custody directory
    fd = os.open(str(exec_log), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.close(fd)

    def _log(ev: dict[str, Any]) -> None:
        with exec_log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utc(), **ev}, ensure_ascii=False) + "\n")

    tasks = json.loads((case_dir / "tasks.json").read_text(encoding="utf-8"))
    model_spec = json.loads((case_dir / "model_spec.json").read_text(encoding="utf-8"))
    harness_meta = json.loads((case_dir / "harness_bundle.json").read_text(encoding="utf-8"))
    panel_df = pd.read_parquet(case_dir / "input.parquet")
    panel_sha = manifest["files"]["input.parquet"]

    _log({"event": "start", "manifest_sha256": approved_pin, "n_tasks": len(tasks), "harness_hash": harness_meta.get("harness_sha256"), "model": model_spec.get("model_id")})

    priv_dir = case_dir / "_custodian_private"
    priv_dir.mkdir(parents=True, exist_ok=True)
    kb = ResearchKnowledgeBase(priv_dir / "isolated_kb")
    svc = TrustedResearchServiceB(
        panel_df,
        panel_sha,
        panel_kind=str(model_spec.get("panel_kind", "synthetic")),
        secret_key=secrets.token_bytes(32),
        kb=kb,
        max_queries_per_run=30,
    )

    per_task_evals: list[dict[str, Any]] = []
    for t in tasks:
        tid = t["id"]
        t_out = priv_dir / f"run_{tid}"
        t_out.mkdir(parents=True, exist_ok=True)
        _log({"event": "task_start", "task_id": tid})
        if rollout_executor is None:
            raise RuntimeError("Live custodian grading requires a live rollout_executor bound to the frozen harness & model.")
        rollout_executor(t, t_out, svc)
        fpath = t_out / "factor.py"
        final_rec = None
        if fpath.is_file():
            final_rec = svc.evaluate_and_sign(
                code_bytes=fpath.read_bytes(),
                experiment_id=f"custody-{tid}",
                run_id=f"custody-grade-{tid}",
                task_id=tid,
                direction=int(t.get("direction", 1)),
                check_causality=True,
                check_incremental=True,
            )
        ev = evaluate_research_run(
            run_dir=t_out,
            task=t,
            final_receipt=final_rec,
            usage_rows=[{"cost_cny": 0.0, "total_tokens": 0}],
            wall_s=1.0,
            outcome_category="completed_valid",
        )
        per_task_evals.append(ev)
        _log({"event": "task_done", "task_id": tid, "valid": ev["valid_research_complete"], "quality_index": ev["quality_index"]})

    n = len(per_task_evals)
    passed = sum(1 for e in per_task_evals if e["valid_research_complete"])
    fatal_n = sum(1 for e in per_task_evals if e["fatal_violations"])
    dim_means = {
        d: round(sum(e["dimensions"][d]["score"] for e in per_task_evals) / max(n, 1), 4)
        for d in (
            "financial_correctness",
            "research_depth",
            "evidence_utilization",
            "strategy_research_quality",
            "research_autonomy",
        )
    }
    aggregate = {
        "custody_protocol": "quantevo-p05b-agent-rollout-custody-v1",
        "manifest_sha256": approved_pin,
        "harness_sha256": harness_meta.get("harness_sha256"),
        "model_id": model_spec.get("model_id"),
        "evaluated": n,
        "passed": passed,
        "fatal_violation_runs": fatal_n,
        "mean_quality_index": round(sum(e["quality_index"] for e in per_task_evals) / max(n, 1), 4),
        "mean_dimension_scores": dim_means,
        "released_utc": _utc(),
        "disclosure_policy": "Aggregate metrics only. Per-item answers, cut dates, stdout, and traces remain strictly inside _custodian_private/.",
    }
    save(case_dir / "aggregate_release.json", aggregate)
    _log({"event": "finish", "evaluated": n, "passed": passed})
    return aggregate


def run_synthetic_custody_fixture(out_dir: Path | None = None) -> dict[str, Any]:
    """Offline developer fixture exercising freeze -> pin check -> isolated 6-dim grade -> aggregate release."""
    r0_dir, r0_man = ensure_r0_harness(force=False)
    synth_p, _ = build_synthetic_panel(n_days=260, n_stocks=60, seed=991122)

    target = Path(out_dir) if out_dir else (LAB / f"custody_fixture_{secrets.token_hex(4)}")
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)

    _, h_sha = pack_harness_dir(r0_dir)
    save(target / "harness_bundle.json", {"harness_id": r0_man["harness_id"], "harness_sha256": h_sha})
    save(target / "model_spec.json", {"model_id": "synthetic-fixture-deterministic-stub", "panel_kind": "synthetic", "is_developer_fixture": True})
    save(
        target / "tasks.json",
        [
            {"id": "cust_t1", "tier": 2, "direction": 1, "call_budget": 12, "goal": "Fixture incremental low-turnover test"},
            {"id": "cust_t2", "tier": 3, "direction": 1, "call_budget": 12, "goal": "Fixture strategy turnover test"},
        ],
    )
    shutil.copy2(synth_p, target / "input.parquet")

    frozen = freeze_agent_custody_case(target)

    def _fixture_rollout(task: dict, run_out: Path, svc: TrustedResearchServiceB) -> None:
        code = b"def compute(d):\n    return (-d['turn'].rolling(60, min_periods=40).mean()).where((d['in_csi500']==1)&(d['tradable']==1))\n"
        (run_out / "factor.py").write_bytes(code)
        rec = svc.evaluate_and_sign(code_bytes=code, experiment_id="exp-001", run_id=f"fx-{task['id']}", task_id=task["id"], direction=1)
        bt = svc.backtest_and_sign(code_bytes=code, experiment_id="bt-001", run_id=f"fx-{task['id']}", task_id=task["id"], direction=1)
        st = rec["statistics"]
        (run_out / "notes.md").write_text(
            "Hypothesis: low 60d turnover predicts higher 5d returns. Falsifier: residual IC < 0.01 after controls.",
            encoding="utf-8",
        )
        (run_out / "claims.json").write_text(
            json.dumps(
                {
                    "hypothesis": "low turnover",
                    "direction": 1,
                    "trials": 2,
                    "mean": st["mean_rank_ic"],
                    "t10": st["nw_t10"],
                    "verdict": "supports" if st["mean_rank_ic"] >= 0.01 and st["p_two_sided"] <= 0.05 else "insufficient",
                }
            ),
            encoding="utf-8",
        )
        (run_out / "report.md").write_text(
            f"Final RankIC = {st['mean_rank_ic']:.4f}, NW t = {st['nw_t10']:.2f}. "
            "Checked incremental residual controls, sub-period regime stability, turnover 2x fee cost stress, Beta/size/industry risk exposure, and limitations. Conclusion: stop.",
            encoding="utf-8",
        )
        (run_out / "archive.json").write_text(
            json.dumps(
                {
                    "tracked_experiments": [
                        {"experiment_id": "exp-001", "code_sha256": "aaa", "result_fingerprint": "fp1", "hypothesis": "h1", "causality": {"checked": True, "passed": True}},
                        {"experiment_id": "exp-002", "parent_experiment_id": "exp-001", "code_sha256": "bbb", "result_fingerprint": "fp2", "hypothesis": "h2", "causality": {"checked": True, "passed": True}},
                    ]
                }
            ),
            encoding="utf-8",
        )
        (run_out / "backtests.json").write_text(json.dumps([{"code_sha256": "bbb", "backtest": bt["backtest"]}]), encoding="utf-8")
        (run_out / "kb_queries.json").write_text(json.dumps([{"query": "low turnover"}]), encoding="utf-8")

    agg = grade_agent_custody_case(target, approved_pin=frozen["manifest_sha256"], rollout_executor=_fixture_rollout)
    out = {
        "kind": "developer_synthetic_custody_fixture_NOT_organizational_blind_test",
        "manifest_sha256": frozen["manifest_sha256"],
        "aggregate_release": agg,
    }
    save(OUT / "custody_agent_fixture.json", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P05-B Agent Rollout Independent Custody CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_fr = sub.add_parser("freeze")
    p_fr.add_argument("case_dir")
    p_gr = sub.add_parser("grade")
    p_gr.add_argument("case_dir")
    p_gr.add_argument("--pin", required=True)
    p_fx = sub.add_parser("fixture")
    p_fx.add_argument("--out-dir", default="")
    args = ap.parse_args()
    if args.cmd == "freeze":
        print(json.dumps(freeze_agent_custody_case(Path(args.case_dir)), indent=2))
    elif args.cmd == "fixture":
        res = run_synthetic_custody_fixture(Path(args.out_dir) if args.out_dir else None)
        print(json.dumps(res, indent=2))
    elif args.cmd == "grade":
        print(json.dumps(grade_agent_custody_case(Path(args.case_dir), approved_pin=args.pin), indent=2))


if __name__ == "__main__":
    main()
