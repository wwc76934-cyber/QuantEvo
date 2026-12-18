"""P05-G Task-Paired Harness Validation Pilot & Integrity Validator (Section 3.3 & P2).

Fixes P05-F's `abs(mean(B1) - mean(S))` bug that masked per-task disagreement:
- Strictly pairs by `task_id`!
- On `Task1: B0=0,B1=1,S=0; Task2: B0=0,B1=0,S=1`: outputs `b1_s_task_disagreement_rate = 1.0` (100%)
  and `per_task_abs_diff = 1` on BOTH tasks!
- Validates completeness, uniqueness, model identity, data snapshot, budget cap, and `run_mode`
  BEFORE permitting any formal comparison summary.
- Shares ONE `SharedBillingLedgerG` across connectivity probe + all 6 pilot runs (10.00 CNY global cap).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import secrets
from typing import Any

from . import LAB, OUT, load_cfg, save
from .autonomous import OpenAIChatDriverG, run_connectivity_probe
from .billing import SharedBillingLedgerG, UnlockPolicyG, default_shared_ledger_path, preflight_check_g
from .runtime import prepare_session_g, run_session_g


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stage_score(rec: dict[str, Any]) -> int:
    """Count completed automated control-plane stages (0..4) for granular comparison alongside valid_complete."""
    st = (rec.get("acceptance") or {}).get("stages") or {}
    return sum(
        int(bool(st.get(k)))
        for k in (
            "1_tool_execution_ok",
            "2_research_assets_generated",
            "3_engineering_evidence_verified",
            "4_financial_methodology_verified",
        )
    )


def summarize_pilot_task_paired(
    records: list[dict[str, Any]],
    *,
    expected_tasks: list[str] | None = None,
    expected_arms: tuple[str, ...] = ("B0", "B1", "S"),
    expected_run_mode: str = "autonomous_cloud_model",
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Task-level paired comparison (B1 vs B0, B1 vs S) with strict pre-aggregation integrity checks."""
    c = cfg or load_cfg()
    tasks = expected_tasks or [item["task_id"] for item in c["pilot"]["schedule"]]

    integrity_errors: list[str] = []
    missing_runs: list[dict[str, str]] = []
    grid: dict[tuple[str, str], dict[str, Any]] = {}

    observed_models: set[str] = set()
    observed_panels: set[str] = set()
    observed_limits: set[tuple[int, int]] = set()
    observed_modes: set[str] = set()

    for r in records:
        st = r.get("state") or {}
        tid = str(st.get("task_id") or r.get("task_id") or "")
        arm = str(st.get("arm") or r.get("arm") or "")
        rmode = str(st.get("run_mode") or r.get("run_mode") or "")
        observed_modes.add(rmode)
        if rmode != expected_run_mode:
            integrity_errors.append(f"unexpected_run_mode:{tid}:{arm}:{rmode}!=expected:{expected_run_mode}")
        if st.get("model"):
            observed_models.add(str(st["model"]))
        if st.get("panel_sha256"):
            observed_panels.add(str(st["panel_sha256"]))
        if st.get("limit") and st.get("max_seconds"):
            observed_limits.add((int(st["limit"]), int(st["max_seconds"])))
        key = (tid, arm)
        if key in grid:
            integrity_errors.append(f"duplicate_task_arm_entry:{tid}:{arm}")
        else:
            grid[key] = r

    if len(observed_models) > 1:
        integrity_errors.append(f"mixed_models_across_arms:{sorted(observed_models)}")
    if len(observed_panels) > 1:
        integrity_errors.append(f"mixed_data_snapshots_across_arms:{sorted(observed_panels)}")
    if len(observed_limits) > 1:
        integrity_errors.append(f"mixed_budgets_across_arms:{sorted(observed_limits)}")

    for tid in tasks:
        for arm in expected_arms:
            if (tid, arm) not in grid:
                missing_runs.append({"task_id": tid, "arm": arm, "reason": "missing_from_records"})

    complete_set = (len(missing_runs) == 0) and (len(integrity_errors) == 0)

    def _pair_contingency(arm_l: str, arm_r: str) -> dict[str, Any]:
        per_task: dict[str, Any] = {}
        solo_l = solo_r = both_pass = both_fail = 0
        disagree = 0
        paired_n = 0
        for tid in tasks:
            rl = grid.get((tid, arm_l))
            rr = grid.get((tid, arm_r))
            if not (rl and rr):
                per_task[tid] = {"status": "incomplete_pair"}
                continue
            paired_n += 1
            vl = int(bool((rl.get("acceptance") or {}).get("valid_complete")))
            vr = int(bool((rr.get("acceptance") or {}).get("valid_complete")))
            sl = _stage_score(rl)
            sr = _stage_score(rr)
            cl = float((rl.get("state") or {}).get("cny", 0.0))
            cr = float((rr.get("state") or {}).get("cny", 0.0))
            tl = float((rl.get("state") or {}).get("elapsed", 0.0))
            tr = float((rr.get("state") or {}).get("elapsed", 0.0))
            if vl == 1 and vr == 0:
                solo_l += 1
                disagree += 1
            elif vl == 0 and vr == 1:
                solo_r += 1
                disagree += 1
            elif vl == 1 and vr == 1:
                both_pass += 1
            else:
                both_fail += 1
            per_task[tid] = {
                f"{arm_l}_valid": vl,
                f"{arm_r}_valid": vr,
                "valid_diff": vl - vr,
                "abs_valid_diff": abs(vl - vr),
                f"{arm_l}_stages": sl,
                f"{arm_r}_stages": sr,
                "stages_diff": sl - sr,
                "cost_diff_cny": round(cl - cr, 6),
                "time_diff_s": round(tl - tr, 2),
            }
        disagree_rate = round(disagree / paired_n, 4) if paired_n > 0 else None
        mean_diff = round((solo_l - solo_r) / paired_n, 4) if paired_n > 0 else None
        mean_abs_diff = round(disagree / paired_n, 4) if paired_n > 0 else None
        return {
            "paired_tasks": paired_n,
            "per_task": per_task,
            "mean_valid_diff": mean_diff,
            "mean_abs_valid_diff": mean_abs_diff,
            "task_disagreement_rate": disagree_rate,
            "contingency": {
                f"solo_{arm_l}_wins": solo_l,
                f"solo_{arm_r}_wins": solo_r,
                "both_pass": both_pass,
                "both_fail": both_fail,
            },
        }

    b1_vs_b0 = _pair_contingency("B1", "B0")
    b1_vs_s = _pair_contingency("B1", "S")

    return {
        "stage": "P05-G-Task-Paired-Pilot-Summary",
        "scope_warning": "Exploratory 6-run pilot ONLY; NO statistical significance or formal promotion claim permitted.",
        "integrity_valid": complete_set,
        "formal_comparison_allowed": complete_set,
        "integrity_errors": integrity_errors,
        "missing_runs": missing_runs,
        "observed_run_modes": sorted(observed_modes),
        "observed_models": sorted(observed_models),
        "observed_panels": sorted(observed_panels),
        "b1_vs_b0": b1_vs_b0,
        "b1_vs_s": b1_vs_s,
        "b1_s_task_disagreement_rate": b1_vs_s["task_disagreement_rate"],
        "per_run": [
            {
                "run_id": (r.get("state") or {}).get("run"),
                "task_id": (r.get("state") or {}).get("task_id"),
                "arm": (r.get("state") or {}).get("arm"),
                "run_mode": (r.get("state") or {}).get("run_mode"),
                "process_status": (r.get("state") or {}).get("status"),
                "acceptance_status": (r.get("acceptance") or {}).get("acceptance_status"),
                "valid_complete": (r.get("acceptance") or {}).get("valid_complete"),
                "stages_passed": _stage_score(r),
                "calls": (r.get("state") or {}).get("calls"),
                "elapsed_s": (r.get("state") or {}).get("elapsed"),
                "model_wait_s": (r.get("state") or {}).get("model_wait_s"),
                "cny": (r.get("state") or {}).get("cny"),
                "fatal_violations": (r.get("acceptance") or {}).get("fatal_violations"),
                "methodology_deficiencies": (r.get("acceptance") or {}).get("methodology_deficiencies"),
            }
            for r in records
        ],
        "summarized_utc": _utc(),
    }


def run_p2_pilot_g(
    *,
    policy: UnlockPolicyG,
    ledger_path: Path | None = None,
    skip_probe: bool = False,
    existing_completed_runs: dict[tuple[str, str], Path] | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute minimal connectivity probe + 6 interleaved real autonomous runs on one shared 10 CNY ledger.

    If `existing_completed_runs` maps `(task_id, arm) -> archived_run_dir`, that completed clean run is
    retained without re-running (no cherry-picking; preserves exact prior clean runs across restarts).
    """
    c = cfg or load_cfg()
    from . import read as _read
    pf = preflight_check_g(policy=policy, check_catalog=True, cfg=c)
    save(OUT / "preflight.json", pf)
    if not pf["ready_for_paid_cloud_run"]:
        raise PermissionError("P05-G live pilot blocked by preflight: " + ", ".join(b["code"] for b in pf["blockers"]))

    cap_cny = min(float(policy.authorized_paid_cny), float(c["billing"]["pilot_design_budget_cny"]))
    ledger = SharedBillingLedgerG(
        db_path=ledger_path or default_shared_ledger_path(),
        global_cap_cny=cap_cny,
        per_run_cap_cny=float(c["billing"]["per_run_cap_cny"]),
        cfg=c,
    )

    probe_res = None
    if not skip_probe:
        probe_res = run_connectivity_probe(policy=policy, ledger=ledger, cfg=c)
        if not probe_res.get("probe_passed"):
            raise RuntimeError(f"Connectivity probe failed before 6-run pilot: {probe_res}")
    elif (OUT / "connectivity_probe.json").is_file():
        probe_res = _read(OUT / "connectivity_probe.json")

    model_id = c["billing"]["primary_model"]
    driver = OpenAIChatDriverG(
        model_id=model_id,
        ledger=ledger,
        unlock_policy=policy,
        temperature=float(c["runtime"]["temperature"]),
        role="pilot_research",
        cfg=c,
    )

    records: list[dict[str, Any]] = []
    pilot_base = LAB / "pilot_runs"
    runs_out = OUT / "runs"
    runs_out.mkdir(parents=True, exist_ok=True)
    reuse_map = existing_completed_runs or {}
    for item in c["pilot"]["schedule"]:
        tid = item["task_id"]
        task_spec = c["pilot"]["tasks"][tid]
        for arm in item["order"]:
            if (tid, arm) in reuse_map:
                rdir = Path(reuse_map[(tid, arm)])
                st_clean = _read(rdir / "state_summary.json")
                acc = _read(rdir / "acceptance.json")
                records.append({"state": st_clean, "acceptance": acc})
                print(
                    f"[P05G-PILOT] Reused completed clean run {st_clean['run']} ({tid}, arm={arm}): "
                    f"status={st_clean['status']} acc={acc['acceptance_status']} valid={acc['valid_complete']}",
                    flush=True,
                )
                continue
            run_name = f"p05g-{tid[:14]}-{arm}-{secrets.token_hex(3)}"
            root = prepare_session_g(
                name=run_name,
                question=task_spec["question"],
                arm=arm,
                run_mode="autonomous_cloud_model",
                egress_scope=policy.egress_scope,
                model_id=model_id,
                task_id=tid,
                base_dir=pilot_base,
                cfg=c,
            )
            print(f"[P05G-PILOT] Starting {run_name} ({tid}, arm={arm}, scope={policy.egress_scope})", flush=True)
            res = run_session_g(root, driver=driver, task_spec=task_spec, cfg=c)
            records.append(res)

            # Archive sanitized deliverables immediately after each run
            rdir = runs_out / run_name
            rdir.mkdir(parents=True, exist_ok=True)
            for fname in ("notes.md", "factor.py", "claims.json", "report.md"):
                src = root / "workspace" / fname
                if src.is_file() and not src.is_symlink():
                    (rdir / fname).write_bytes(src.read_bytes())
            if (root / "checkpoint_900s.json").is_file():
                (rdir / "checkpoint_900s.json").write_bytes((root / "checkpoint_900s.json").read_bytes())
            st_clean = {k: v for k, v in res["state"].items() if k not in ("nonces", "verified_history")}
            save(rdir / "state_summary.json", st_clean)
            save(rdir / "acceptance.json", res["acceptance"])
            rec_out = rdir / "receipts"
            rec_out.mkdir(exist_ok=True)
            for rp in sorted((root / "receipts").glob("*.json")):
                (rec_out / rp.name).write_bytes(rp.read_bytes())
            for cp in sorted((root / "receipts").glob("*.py")):
                (rec_out / cp.name).write_bytes(cp.read_bytes())

            print(
                f"[P05G-PILOT] Done {run_name}: status={res['state']['status']} "
                f"acc={res['acceptance']['acceptance_status']} valid={res['acceptance']['valid_complete']} "
                f"calls={res['state']['calls']} wall={res['state']['elapsed']}s cny={res['state']['cny']}",
                flush=True,
            )
            partial = summarize_pilot_task_paired(records, expected_run_mode="autonomous_cloud_model", cfg=c)
            partial["connectivity_probe"] = probe_res
            partial["shared_ledger"] = ledger.summary()
            save(OUT / "pilot_results.json", partial)

    summary = summarize_pilot_task_paired(records, expected_run_mode="autonomous_cloud_model", cfg=c)
    summary["connectivity_probe"] = probe_res
    summary["shared_ledger"] = ledger.summary()
    save(OUT / "pilot_results.json", summary)
    return summary
