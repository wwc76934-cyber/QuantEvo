"""P1 Frozen Harness Value Validation Pilot (`quantevo/p05f/pilot.py`).

Executes or pre-flights the frozen 6-run interleaved pilot:
- Task 1 (`task1_mechanism_lowturn_mom`, exposed dev validation): B0 -> B1 -> S
- Task 2 (`task2_open_discovery`, new open dev task):            S -> B1 -> B0
Uniform per-run bounds: DeepSeek-V4.1-Flash, temperature=0.4, max 24 calls, max 1200s
(with 900s intermediate delivery checkpoint), 1.50 CNY per-run cap, 10.00 CNY pilot design cap.

Strictly enforces:
- Fail-closed `preflight_check(policy)` before ANY live paid cloud call.
- Zero cross-arm workspace/memory contamination.
- Strict `run_mode` separation (`assert_single_run_mode(..., "autonomous_model_run")`).
- Exploratory-only reporting (NEVER claims statistical significance or promotion from 6 runs).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import secrets
from typing import Any

from . import LAB, OUT, load_cfg, read, save
from .acceptance import assert_single_run_mode, evaluate_session_acceptance
from .autonomous import OpenAIChatDriver
from .billing import BillingLedgerF, UnlockPolicy, preflight_check
from .runtime import prepare_session, run_session


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def summarize_pilot_results(records: list[dict[str, Any]], *, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Summarize P1 6-run pilot: B1 vs B0, B1 vs S noise floor, per-task diffs, B3 ablation decision."""
    if records:
        assert_single_run_mode(records, "autonomous_model_run")

    by_arm: dict[str, list[dict[str, Any]]] = {"B0": [], "B1": [], "S": []}
    for r in records:
        arm = r.get("arm")
        if arm in by_arm:
            by_arm[arm].append(r)

    def _arm_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
        n = len(rows)
        if n == 0:
            return {"n": 0, "valid_complete": 0, "valid_rate": None, "total_cny": 0.0, "mean_wall_s": None}
        return {
            "n": n,
            "valid_complete": sum(1 for x in rows if x["acceptance"]["valid_complete"]),
            "valid_rate": round(sum(1 for x in rows if x["acceptance"]["valid_complete"]) / n, 4),
            "fatal_runs": sum(1 for x in rows if x["acceptance"]["fatal_violations"]),
            "total_cny": round(sum(float(x["state"]["cny"]) for x in rows), 6),
            "mean_wall_s": round(sum(float(x["state"]["elapsed"]) for x in rows) / n, 2),
            "mean_model_wait_s": round(sum(float(x["state"]["model_wait_s"]) for x in rows) / n, 2),
            "mean_calls": round(sum(int(x["state"]["calls"]) for x in rows) / n, 2),
            "mean_effective_experiments": round(
                sum(int(x["acceptance"]["dimensions"]["C_engineering_efficiency"]["effective_experiments"]) for x in rows) / n, 2
            ),
            "mean_citation_rate": round(
                sum(float(x["acceptance"]["dimensions"]["C_engineering_efficiency"]["report_citation_rate"]) for x in rows) / n, 4
            ),
        }

    s_b0 = _arm_stats(by_arm["B0"])
    s_b1 = _arm_stats(by_arm["B1"])
    s_sham = _arm_stats(by_arm["S"])

    b1_vs_b0_valid_delta = (
        round(s_b1["valid_rate"] - s_b0["valid_rate"], 4)
        if s_b1["valid_rate"] is not None and s_b0["valid_rate"] is not None
        else None
    )
    b1_vs_s_abs_noise = (
        round(abs(s_b1["valid_rate"] - s_sham["valid_rate"]), 4)
        if s_b1["valid_rate"] is not None and s_sham["valid_rate"] is not None
        else None
    )
    worth_b3_ablation = bool(
        b1_vs_b0_valid_delta is not None
        and b1_vs_s_abs_noise is not None
        and b1_vs_b0_valid_delta > max(0.0, b1_vs_s_abs_noise)
    )

    return {
        "stage": "P05-F-P1-Pilot-Summary",
        "scope_warning": "Exploratory 6-run pilot ONLY; NO statistical significance or formal promotion claim permitted.",
        "run_mode_verified": "autonomous_model_run" if records else "none_executed_yet",
        "arm_stats": {"B0": s_b0, "B1": s_b1, "S": s_sham},
        "b1_minus_b0_valid_rate": b1_vs_b0_valid_delta,
        "b1_vs_sham_abs_noise": b1_vs_s_abs_noise,
        "recommend_b3_ablation": worth_b3_ablation,
        "per_run": [
            {
                "run_id": r["state"]["run"],
                "task_id": r["state"]["task_id"],
                "arm": r["arm"],
                "process_status": r["state"]["status"],
                "acceptance_status": r["acceptance"]["acceptance_status"],
                "valid_complete": r["acceptance"]["valid_complete"],
                "fatal_violations": r["acceptance"]["fatal_violations"],
                "deficiencies": r["acceptance"]["deficiencies"],
                "calls": r["state"]["calls"],
                "elapsed_s": r["state"]["elapsed"],
                "model_wait_s": r["state"]["model_wait_s"],
                "cny": r["state"]["cny"],
                "checkpoint_900s": r["acceptance"].get("checkpoint_900s"),
            }
            for r in records
        ],
        "summarized_utc": _utc(),
    }


def run_p1_pilot(
    *,
    policy: UnlockPolicy,
    endpoint_url: str | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute the frozen 6-run interleaved P1 pilot (strictly gated by preflight + BillingLedgerF)."""
    c = cfg or load_cfg()
    is_local_http = bool(
        endpoint_url and (endpoint_url.startswith("http://127.0.0.1") or endpoint_url.startswith("http://localhost"))
    )
    if not is_local_http:
        pf = preflight_check(policy=policy, check_catalog=True, cfg=c)
        save(OUT / "preflight.json", pf)
        if not pf["ready_for_paid_cloud_run"]:
            raise PermissionError(
                "P1 live pilot blocked by preflight: " + ", ".join(b["code"] for b in pf["blockers"])
            )
        cap_cny = min(float(policy.authorized_paid_cny), float(c["billing"]["pilot_design_budget_cny"]))
    else:
        cap_cny = 0.0

    ledger = BillingLedgerF(
        db_path=LAB / "ledger" / "p05f_pilot.sqlite3",
        global_cap_cny=cap_cny,
        per_run_cap_cny=float(c["billing"]["per_run_cap_cny"]),
        cfg=c,
    )
    model_id = c["billing"]["primary_model"]
    driver = OpenAIChatDriver(
        model_id=model_id,
        ledger=ledger,
        unlock_policy=policy,
        endpoint_url=endpoint_url,
        temperature=float(c["runtime"]["temperature"]),
        cfg=c,
    )

    records: list[dict[str, Any]] = []
    pilot_base = LAB / "pilot_runs"
    for item in c["pilot"]["schedule"]:
        tid = item["task_id"]
        task_spec = c["pilot"]["tasks"][tid]
        for arm in item["order"]:
            run_name = f"p05f-p1-{tid[:14]}-{arm}-{secrets.token_hex(3)}"
            root = prepare_session(
                name=run_name,
                question=task_spec["question"],
                arm=arm,
                run_mode="autonomous_model_run" if not is_local_http else "scripted_replay",
                model_id=model_id,
                task_id=tid,
                base_dir=pilot_base,
                cfg=c,
            )
            res = run_session(root, driver=driver, task_spec=task_spec, cfg=c)
            records.append({"arm": arm, "run_mode": res["state"]["run_mode"], **res})

    summary = summarize_pilot_results(records, cfg=c) if not is_local_http else {
        "stage": "P05-F-P1-Local-Dry-Run",
        "run_mode": "scripted_replay",
        "runs": len(records),
    }
    summary["ledger"] = ledger.summary()
    save(OUT / ("pilot_results.json" if not is_local_http else "pilot_dry_run.json"), summary)
    return summary
