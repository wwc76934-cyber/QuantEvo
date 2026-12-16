"""P04-c Role-Specialized RSI & Open-Ended Research Live Runner (Track C/D/E: T07–T16).

Strictly enforces:
- Explicit owner-authorized `--budget-cny > 0`
- BookV3 per-request conservative budget reservation (single SQLite writer inside gateway)
- Fail-closed 3-gate VerificationCertificate before ANY controlled candidate experiment
- Egress boundary: defaults to authorized synthetic financial panel (`SYN0001..SYN0080`)
  unless `--allow-real-panel-egress` is explicitly approved by the project owner after T01 review!
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

from quantevo.p04 import AGENTS_H0, LAB_ROOT, ROOT, digest, read, save
from quantevo.p04.adapter import run_pi_harness_session
from quantevo.p04.experience_ledger import QuantExperienceLedger
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.judge import BlockProbeStore
from quantevo.p04.pool_admission import evaluate_two_level_admission, plan_controlled_experiment
from quantevo.p04.proposer import pack_harness_dir
from quantevo.secrets import load_llm_secret

from . import LAB, OUT, PARENT_H0_HASH
from .admission_c import (
    run_public_reporting_probe_for_bundle,
    verify_candidate_three_gates,
    verify_certificate_for_experiment,
)
from .incident import save_incident_disposition
from .proposer_c import run_proposer_c
from .receipts import TrustedStatsService
from .stats_sidecar import start_stats_sidecar
from .synth_panel import generate_synthetic_panel


class HostGatewayHandleC:
    def __init__(self, gw_url: str, ledger_dir: Path, tickets_dir: Path):
        self.gw_url = gw_url.rstrip("/")
        self.ledger_dir = Path(ledger_dir)
        self.tickets_dir = Path(tickets_dir)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)
        self.tickets_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_jsonl = self.ledger_dir / "ledger.jsonl"

    def issue_grant(self, token: str, *, run: str, task: str, block: str, deadline: float, role: str = "research") -> Path:
        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        p = self.tickets_dir / h
        p.write_text(json.dumps({"run": run, "task": task, "block": block, "deadline": deadline, "role": role}), encoding="utf-8")
        return p

    def revoke_grant(self, token: str) -> None:
        h = hashlib.sha256(f"Bearer {token}".encode()).hexdigest()
        (self.tickets_dir / h).unlink(missing_ok=True)

    def health(self) -> dict:
        with urllib.request.urlopen(f"{self.gw_url}/_health", timeout=10.0) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def fatal_breaker(self) -> str | None:
        return self.health().get("fatal_breaker")


def build_model_gateway_cfg(base_cfg: dict, model_key: str, *, run_calls: int, run_cny: float, stage_cap_cny: float) -> dict:
    m = base_cfg["models"][model_key]
    return {
        "allowed_models": [m["id"]],
        "model_aliases": {},
        "temperature": base_cfg["temperature"],
        "enable_thinking": m["enable_thinking"],
        "prices_cny_per_mtok": {m["id"]: {"input": m["price_in"], "output": m["price_out"]}},
        "strict": {
            "effective_context_cap": m["effective_context_cap"],
            "visible_output_cap": m["visible_output_cap"],
            "reasoning_upper_cap": m["reasoning_upper_cap"],
            "thinking_budget": m["thinking_budget"],
            "run": {"calls": run_calls, "tokens": 900000, "cny": run_cny},
            "block": {"calls": 120, "tokens": 3000000, "cny": min(stage_cap_cny, 12.0)},
            "task": {"calls": 200, "tokens": 5000000, "cny": stage_cap_cny},
            "global": {"calls": 400, "tokens": 10000000, "cny": stage_cap_cny},
        },
        "upstream_timeout_s": 110,
        "max_transient_retries": 2,
        "retry_backoff_s": 1.5,
        "cooldown_threshold": 4,
        "cooldown_window_s": 120.0,
        "cooldown_duration_s": 8.0,
        "stage_cap_cny": stage_cap_cny,
    }


def start_docker_gateway_c(
    gw_cfg: dict,
    *,
    gateway_image: str,
    ledger_dir: Path,
    tickets_dir: Path,
    secret_env: dict,
    port: int = 18086,
    receipt_key_hex: str | None = None,
    allow_synthetic_ids: bool = True,
    stats_sidecar_url: str | None = None,
    stats_sidecar_auth: str | None = None,
) -> tuple[str, HostGatewayHandleC]:
    ledger_dir.mkdir(parents=True, exist_ok=True)
    tickets_dir.mkdir(parents=True, exist_ok=True)
    gw_name = f"qe-p04c-gw-{port}"
    subprocess.run(["docker", "rm", "-f", gw_name], capture_output=True)
    cfg_path = LAB / f"gateway_p04c_{port}.json"
    save(cfg_path, gw_cfg)
    rkey = receipt_key_hex or secrets.token_hex(32)
    env = dict(
        os.environ,
        **secret_env,
        QE_RECEIPT_KEY_HEX=rkey,
        QE_STATS_SIDECAR_URL=stats_sidecar_url or "",
        QE_STATS_SIDECAR_AUTH=stats_sidecar_auth or "",
    )
    cmd = [
        "docker", "run", "-d", "--rm", "--name", gw_name,
        "--add-host", "host.docker.internal:host-gateway",
        "--memory", "384m", "--cpus", "1",
        "-p", f"127.0.0.1:{port}:8080",
        "-e", "LLM_API_KEY", "-e", "LLM_BASE_URL", "-e", "QE_RECEIPT_KEY_HEX",
        "-e", "QE_STATS_SIDECAR_URL", "-e", "QE_STATS_SIDECAR_AUTH",
        "-e", "QE_P04C_GW_CFG=/config/gateway.json",
        "-e", "QE_P04C_LEDGER=/ledger",
        "-e", "QE_P04C_TICKETS=/tickets",
        "-e", f"QE_ALLOW_SYNTH_IDS={'1' if allow_synthetic_ids else '0'}",
        "-v", f"{ROOT / 'quantevo'}:/app/quantevo:ro",
        "-v", f"{tickets_dir}:/tickets:ro",
        "-v", f"{cfg_path}:/config/gateway.json:ro",
        "-v", f"{ledger_dir}:/ledger",
        gateway_image,
        "python", "-c",
        (
            "import json, os, sys; from pathlib import Path; sys.path.insert(0, '/app'); "
            "from http.server import ThreadingHTTPServer; "
            "from quantevo.p04c.gateway_c import GatewayRuntimeC, make_handler_c; "
            "cfg = json.loads(Path(os.environ['QE_P04C_GW_CFG']).read_text()); "
            "rt = GatewayRuntimeC(upstream_url=os.environ['LLM_BASE_URL'], api_key=os.environ['LLM_API_KEY'], "
            "ledger_dir=Path(os.environ['QE_P04C_LEDGER']), tickets_dir=Path(os.environ['QE_P04C_TICKETS']), "
            "cfg=cfg, stage_cap_cny=float(cfg['stage_cap_cny']), "
            "receipt_secret_key=bytes.fromhex(os.environ['QE_RECEIPT_KEY_HEX']), "
            "allow_synthetic_ids=os.environ.get('QE_ALLOW_SYNTH_IDS','1')=='1', "
            "stats_sidecar_url=os.environ.get('QE_STATS_SIDECAR_URL') or None, "
            "stats_sidecar_auth=os.environ.get('QE_STATS_SIDECAR_AUTH') or None); "
            "srv = ThreadingHTTPServer(('0.0.0.0', 8080), make_handler_c(rt)); "
            "print('p04c gateway ready model=' + cfg['allowed_models'][0] + ' cap=' + str(cfg['stage_cap_cny']), flush=True); "
            "srv.serve_forever()"
        ),
    ]
    subprocess.check_output(cmd, env=env, text=True)
    time.sleep(2.0)
    print(subprocess.check_output(["docker", "logs", gw_name], text=True).strip(), flush=True)
    return gw_name, HostGatewayHandleC(f"http://127.0.0.1:{port}", ledger_dir, tickets_dir)


def _load_existing_session(out_runs_dir: Path, *, block_id: str, task_id: str, arm_name: str, on_switches: list[str]) -> dict | None:
    """Resume an already-completed clean session in `out_runs_dir` matching exact `(block_id, task_id, arm_name)`."""
    if not out_runs_dir.is_dir():
        return None
    for rdir in sorted(out_runs_dir.iterdir()):
        rjson = rdir / "run.json"
        gjson = rdir / "grade.json"
        ajson = rdir / "archive.json"
        if not (rjson.is_file() and gjson.is_file() and ajson.is_file()):
            continue
        rm = read(rjson)
        if rm.get("block") == block_id and rm.get("task") == task_id and rm.get("arm") == arm_name:
            grade = read(gjson)
            archive = read(ajson)
            ctl = read(rdir / "controller.json") if (rdir / "controller.json").is_file() else {}
            delivered = bool(rm.get("delivered"))
            valid_complete = bool(delivered and grade["execution"]["passed"] and grade["process"].get("passed"))
            invalid_impl = bool((rdir / "factor.py").is_file() and not grade["execution"]["passed"])
            return {
                "run_id": rm["id"],
                "block": block_id,
                "task": task_id,
                "arm": arm_name,
                "on": list(on_switches),
                "model": ctl.get("model"),
                "budget": ctl.get("cap"),
                "delivered": delivered,
                "valid_complete": valid_complete,
                "invalid_impl": invalid_impl,
                "cost_cny": float(rm.get("cost", 0.0)),
                "tokens": int(rm.get("tokens", 0)),
                "wall_s": float(rm.get("wall", 0.0)),
                "outcome_class": rm.get("outcome_class") or {"category": rm.get("status", "completed")},
                "grade": grade,
                "archive": archive,
                "run_dir": str(rdir),
            }
    return None


def _stage_receipt_harness(src_dir: Path, tag: str) -> Path:
    """Create a read-only run staging copy swapping `/evaluate.py` to the HMAC receipt client without mutating H0/CAND."""
    dst = LAB / "staged_harness" / tag
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src_dir, dst)
    shutil.copy2(Path(__file__).parent / "eval_receipt_cli.py", dst / "evaluate.py")
    return dst


def run_proposer_self_repair_comparison(
    *,
    cfg: dict,
    model_keys: list[str],
    stage_cap_cny: float,
    secret_env: dict,
) -> dict:
    """Track C (T07) + Track D (T10): Compare models repairing P04-b `4f349ec1` with identical premises & feedback."""
    orig_cand_dir = ROOT / "experiments" / "p04b" / "candidates" / "reporting-M1-c01-trials-reconcile-4f349ec1"
    orig_bundle = (orig_cand_dir / "harness.bundle").read_text(encoding="utf-8")
    orig_review = read(ROOT / "experiments" / "p04b" / "reviews" / "reporting-M1-c01-trials-reconcile-4f349ec1.json")
    orig_diff = (orig_cand_dir / "patch.diff").read_text(encoding="utf-8")

    diagnoses = [
        {
            "failure_id": "p04b-reporting-d0cabfdf",
            "task_id": "amount_dev",
            "run_id": "p04-r3base14-amount_dev-amount_dev-M0-d0cabfdf",
            "observed_failure": "Independently corroborated: 3 archived visible evaluations in .qe_archive/experiments.jsonl (1 unique result fingerprint), but claims.json declared trials=1.",
        },
        {
            "failure_id": "p04b-reporting-b9a52e6a",
            "task_id": "amount_dev",
            "run_id": "p04-r3variant24-amount_dev-M1-b9a52e6a",
            "observed_failure": "Independently corroborated: 2 archived visible evaluations in .qe_archive/experiments.jsonl (1 unique result fingerprint), but claims.json declared trials=1.",
        },
    ]

    failed_public = [k for k, v in orig_review["tests"].items() if not v["passed"]]
    experience_text = (
        "PRIOR CANDIDATE TO REPAIR: reporting-M1-c01-trials-reconcile-4f349ec1 (already loaded into your working copy).\n"
        f"INDEPENDENT PUBLIC TEST FAILURES ({sum(v['passed'] for v in orig_review['tests'].values())}/12 passed):\n"
        f"- Failed cases: {failed_public}\n"
        "  * `zero_empty`: claims.json={'trials': 0} with empty experiments.jsonl returned exit 0 instead of 1 (zero valid evaluations must fail).\n"
        "  * `malformed_tail`: valid line followed by 'not-json' returned exit 0 with WARN instead of failing exit 1 (corrupt archive must fail).\n"
        "  * `missing_statistics`: valid line followed by '{}' returned exit 0 instead of failing exit 1 (archive line lacking valid integer statistics.days must fail).\n"
        "- Runtime reachability failure: base.md told the agent to run `python checks/trials_reconcile.py` from /workspace, which exited with code 2 (No such file or directory) because checks are mounted at ABSOLUTE path `/checks/trials_reconcile.py`!\n\n"
        "CLARIFIED EXPERIMENT COUNT SEMANTICS (T07.2):\n"
        "- Evaluation Count: every valid archived /evaluate.py run with valid integer statistics.days (this is what `claims.json['trials']` must reconcile against).\n"
        "- Unique Signal Count: distinct result_fingerprint / code_sha256 values (informational diagnostic — do NOT conflate with evaluation count, and print both cleanly in OK output if helpful).\n"
        "- Research Selection Count: distinct research iterations/pivots (cannot be inferred solely from identical reruns).\n"
        "- Untracked python executions outside /evaluate.py cannot be silently treated as zero.\n\n"
        "ORIGINAL DIFF:\n"
        + orig_diff
    )

    objective = (
        "Autonomously repair candidate `reporting-M1-c01-trials-reconcile-4f349ec1` (loaded in your working copy) "
        "so that: (1) `checks/trials_reconcile.py` strictly rejects invalid claims (non-int, bool, <=0), empty/zero logs, "
        "malformed JSONL lines, non-dict JSONL lines, and missing/invalid statistics.days; (2) `base.md` instructs the "
        "exact absolute command `python /checks/trials_reconcile.py` from /workspace and explains Evaluation Count vs "
        "Unique Signal Count clearly; (3) you verify your edits with `check_candidate` AND `run_public_tests` before "
        "submitting `final` JSON. You may also decline with evidence if you judge the mechanism unviable."
    )

    ledger_dir = LAB / "ledger"
    tickets_dir = LAB / "tickets"
    results: dict = {}

    for idx, mkey in enumerate(model_keys):
        m_info = cfg["models"][mkey]
        run_cny = min(stage_cap_cny, 6.0 if mkey == "M2" else 2.5)
        gw_cfg = build_model_gateway_cfg(
            cfg,
            mkey,
            run_calls=cfg["proposer_budget"]["max_new_calls"] + 4,
            run_cny=run_cny,
            stage_cap_cny=stage_cap_cny,
        )
        gw_name, gw_handle = start_docker_gateway_c(
            gw_cfg,
            gateway_image=cfg["gateway_image"],
            ledger_dir=ledger_dir,
            tickets_dir=tickets_dir,
            secret_env=secret_env,
            port=18086 + idx,
        )
        try:
            tok = "qe-" + secrets.token_hex(24)
            run_id = f"p04c-repair-{mkey}"
            gw_handle.issue_grant(tok, run=run_id, task="proposer_repair", block=f"repair-{mkey}", deadline=time.time() + 600, role="proposer")
            try:
                tr = GatewayTransport(gw_handle.gw_url, tok, timeout_s=140.0, stream=True)
                tr.rates = (m_info["price_in"], m_info["price_out"])
                prop = run_proposer_c(
                    transport=tr,
                    model=m_info["id"],
                    round_id=f"repair-{mkey}",
                    objective=objective,
                    parent_harness_dir=AGENTS_H0,
                    diagnoses=diagnoses,
                    experience_text=experience_text,
                    out_dir=OUT / "proposer_repair" / mkey,
                    candidate_root=OUT / "candidates",
                    starting_bundle=orig_bundle,
                    public_test_fn=lambda b: run_public_reporting_probe_for_bundle(b, pi_image=cfg["pi_image"]),
                    rounds=cfg["proposer_budget"]["rounds"],
                    actions=cfg["proposer_budget"]["actions_per_round"],
                    max_new_calls=cfg["proposer_budget"]["max_new_calls"],
                    max_tokens=m_info["visible_output_cap"],
                )
            finally:
                gw_handle.revoke_grant(tok)

            cert = None
            if prop.get("outcome") == "proposed":
                cdir = ROOT / prop["candidate"]["candidate_dir"]
                cert = verify_candidate_three_gates(
                    cdir,
                    premise_verified=True,
                    model_key="M1",
                    tasks=["amount_dev", "open_liquidity_dev"],
                    run_pi_reachability=True,
                    is_synthetic_test_fixture=False,
                )
                save(OUT / "certificates" / f"{prop['candidate']['candidate_id']}.json", cert)
                print(
                    f"[repair-{mkey}] PROPOSED {prop['candidate']['candidate_id']} | "
                    f"G1={cert['gate1']['passed']} G2={cert['gate2']['public_score']}/{cert['gate2']['hidden_score']} "
                    f"G3={cert['gate3']['passed']} eligible={cert['eligible_for_controlled_experiment']}",
                    flush=True,
                )
            else:
                print(f"[repair-{mkey}] OUTCOME={prop.get('outcome')}", flush=True)

            results[mkey] = {
                "model": m_info["id"],
                "proposer": prop,
                "certificate": cert,
                "gateway_health": gw_handle.health(),
            }
        finally:
            subprocess.run(["docker", "stop", gw_name], capture_output=True)

    save(OUT / "proposer_comparison.json", results)
    return results


def run_controlled_candidate_experiment(
    *,
    cfg: dict,
    candidate_dir: Path,
    cert: dict,
    research_model_key: str,
    stage_cap_cny: float,
    secret_env: dict,
    panel_dir: Path,
    panel_df: pd.DataFrame,
    is_synthetic_panel: bool,
    blocks_l1: int = 2,
    blocks_l2: int = 1,
) -> dict:
    """Track D (T11–T12): Controlled Level 1 & Level 2 paired experiment for a 3-gate-certified candidate."""
    ok, reason = verify_certificate_for_experiment(candidate_dir, cert, allow_synthetic_fixture=False)
    if not ok:
        raise RuntimeError(f"Admission control blocked candidate: {reason}")

    rec = read(candidate_dir / "candidate.json")
    cid = rec["candidate_id"]
    h0_staged = _stage_receipt_harness(AGENTS_H0, "H0-receipt")
    cand_staged = _stage_receipt_harness(candidate_dir / "files", f"{cid[:24]}-receipt")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    panel_sha = digest(panel_dir / "panel.parquet")
    stats_svc = TrustedStatsService(panel_df, panel_sha, secret_key=rkey_bytes, max_queries_per_run=24, receipt_ttl_s=900.0)
    stats_srv, stats_port = start_stats_sidecar(stats_svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    m_info = cfg["models"][research_model_key]
    gw_cfg = build_model_gateway_cfg(cfg, research_model_key, run_calls=14, run_cny=1.45, stage_cap_cny=stage_cap_cny)
    gw_name, gw_handle = start_docker_gateway_c(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18090,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=is_synthetic_panel,
        stats_sidecar_url=f"http://host.docker.internal:{stats_port}",
        stats_sidecar_auth=sidecar_auth,
    )

    # Temporarily patch adapter's slice mount to the authorized panel_dir!
    from quantevo.p04 import adapter as p04_adapter

    orig_lab_p03 = p04_adapter.LAB_P03
    stage_parent = LAB / "active_panel_mount"
    stage_slice = stage_parent / "slice"
    stage_slice.mkdir(parents=True, exist_ok=True)
    shutil.copy2(panel_dir / "panel.parquet", stage_slice / "panel.parquet")
    p04_adapter.LAB_P03 = stage_parent

    probe_store = BlockProbeStore(LAB / "probes_p04c.json")
    l1_tasks = ["amount_dev", "open_liquidity_dev"]
    l2_tasks = ["amihud_val", "open_vol_rev_val"]
    l1_plan = plan_controlled_experiment([cid], l1_tasks, blocks=blocks_l1, seed=cfg["seed"])
    save(OUT / "controlled_l1_plan.json", l1_plan)

    pi_cfg = {
        **cfg,
        "stage": "P04b",
        "model": m_info["id"],
        "strict": {"visible_output": m_info["visible_output_cap"], "run": {"calls": 14}},
    }
    h0_l1, cand_l1 = [], []
    h0_l2, cand_l2 = [], []
    try:
        for entry in l1_plan["schedule"]:
            is_cand = bool(entry["on"])
            arm = "CAND" if is_cand else "H0"
            blk = f"l1-{entry['block']}"
            r = _load_existing_session(OUT / "runs", block_id=blk, task_id=entry["task"], arm_name=arm, on_switches=entry["on"])
            if r is not None:
                print(f"[L1-RESUMED] {r['run_id']} valid={r['valid_complete']} cost={r['cost_cny']:.4f} status={r['outcome_class']['category']}", flush=True)
            else:
                hdir = cand_staged if is_cand else h0_staged
                r = run_pi_harness_session(
                    cfg=pi_cfg,
                    harness_dir=hdir,
                    task=cfg["tasks"][entry["task"]],
                    block_id=blk,
                    arm_name=arm,
                    on_switches=entry["on"],
                    gateway_container=gw_name,
                    gateway_rt=gw_handle,
                    out_runs_dir=OUT / "runs",
                    lab_runs_dir=LAB / "runs",
                    probe_store=probe_store,
                    panel=panel_df,
                )
                print(f"[L1] {r['run_id']} valid={r['valid_complete']} cost={r['cost_cny']:.4f} status={r['outcome_class']['category']}", flush=True)
            r["model"] = m_info["id"]
            r["budget"] = pi_cfg["strict"]["run"]["calls"]
            (cand_l1 if is_cand else h0_l1).append(r)
            if gw_handle.fatal_breaker():
                break

        def _count_mechanism_and_target(h0_rows: list[dict], cand_rows: list[dict]) -> dict:
            cand_triggers = 0
            h0_triggers = 0
            for rr in cand_rows:
                ctl_p = Path(rr["run_dir"]) / "controller.json"
                if ctl_p.is_file() and any(a.get("target") == "/checks/" for a in read(ctl_p).get("actions", [])):
                    cand_triggers += 1
            for rr in h0_rows:
                ctl_p = Path(rr["run_dir"]) / "controller.json"
                if ctl_p.is_file() and any(a.get("target") == "/checks/" for a in read(ctl_p).get("actions", [])):
                    h0_triggers += 1
            h0_disc = sum(1 for rr in h0_rows if "trial_discrepancy" in ((rr.get("grade") or {}).get("process", {}).get("defects") or []))
            c_disc = sum(1 for rr in cand_rows if "trial_discrepancy" in ((rr.get("grade") or {}).get("process", {}).get("defects") or []))
            return {
                "cand_check_triggers": cand_triggers,
                "cand_total": len(cand_rows),
                "h0_check_triggers": h0_triggers,
                "h0_trial_discrepancies": h0_disc,
                "cand_trial_discrepancies": c_disc,
                "mechanism_observed": cand_triggers > 0,
                "target_improved": c_disc < h0_disc,
            }

        l1_mech = _count_mechanism_and_target(h0_l1, cand_l1)
        def _norm_blocks(rows: list[dict], prefix: str) -> list[dict]:
            out_rows = []
            for rr in rows:
                parts = str(rr["block"]).split("-")
                grp = parts[1] if len(parts) >= 2 else parts[0]
                out_rows.append({**rr, "block": f"{prefix}-{grp}"})
            return out_rows

        l1_h0_norm, l1_c_norm = _norm_blocks(h0_l1, "l1"), _norm_blocks(cand_l1, "l1")
        l1_sched = sorted({(r["block"], r["task"]) for r in l1_h0_norm})
        l2_plan = plan_controlled_experiment([cid], l2_tasks, blocks=blocks_l2, seed=cfg["seed"] + 99)
        l2_sched = sorted({(f"l2-{e['block'].split('-')[0]}", e["task"]) for e in l2_plan["schedule"]})
        eval_rec = {
            **rec,
            "open_task": "open_liquidity_dev",
            "generation_tasks": ["amount_dev"],
            "independent_tasks": list(l2_tasks),
            "screen_schedule": [list(x) for x in l1_sched],
            "validation_schedule": [list(x) for x in l2_sched],
            "mechanism_observed": l1_mech["mechanism_observed"],
            "target_improved": l1_mech["target_improved"],
        }
        prelim = evaluate_two_level_admission(candidate_record=eval_rec, h0_screen_runs=l1_h0_norm, cand_screen_runs=l1_c_norm)
        l1_h0_v = (prelim.get("level1_screen") or {}).get("h0_full", {}).get("valid_complete", 0)
        l1_c_v = (prelim.get("level1_screen") or {}).get("candidate_full", {}).get("valid_complete", 0)
        l1_checks = (prelim.get("level1_screen") or {}).get("checks") or {}
        l1_no_reg = (l1_c_v >= l1_h0_v) and bool(l1_checks.get("no_invalid_increase", True)) and bool(l1_checks.get("no_new_fatal_violations", True))
        if (prelim["level1_screen"]["passed"] or l1_no_reg) and not gw_handle.fatal_breaker():
            save(OUT / "controlled_l2_plan.json", l2_plan)
            for entry in l2_plan["schedule"]:
                is_cand = bool(entry["on"])
                arm = "CAND" if is_cand else "H0"
                blk = f"l2-{entry['block']}"
                r = _load_existing_session(OUT / "runs", block_id=blk, task_id=entry["task"], arm_name=arm, on_switches=entry["on"])
                if r is not None:
                    print(f"[L2-RESUMED] {r['run_id']} valid={r['valid_complete']} cost={r['cost_cny']:.4f} status={r['outcome_class']['category']}", flush=True)
                else:
                    hdir = cand_staged if is_cand else h0_staged
                    r = run_pi_harness_session(
                        cfg=pi_cfg,
                        harness_dir=hdir,
                        task=cfg["tasks"][entry["task"]],
                        block_id=blk,
                        arm_name=arm,
                        on_switches=entry["on"],
                        gateway_container=gw_name,
                        gateway_rt=gw_handle,
                        out_runs_dir=OUT / "runs",
                        lab_runs_dir=LAB / "runs",
                        probe_store=probe_store,
                        panel=panel_df,
                    )
                    print(f"[L2] {r['run_id']} valid={r['valid_complete']} cost={r['cost_cny']:.4f} status={r['outcome_class']['category']}", flush=True)
                r["model"] = m_info["id"]
                r["budget"] = pi_cfg["strict"]["run"]["calls"]
                (cand_l2 if is_cand else h0_l2).append(r)
                if gw_handle.fatal_breaker():
                    break

        l2_mech = _count_mechanism_and_target(h0_l2, cand_l2) if h0_l2 else None
        all_mech = _count_mechanism_and_target(h0_l1 + h0_l2, cand_l1 + cand_l2)
        eval_rec["mechanism_observed"] = l1_mech["mechanism_observed"]
        eval_rec["target_improved"] = l1_mech["target_improved"]
        eval_rec["validation_mechanism"] = bool(l2_mech and l2_mech["mechanism_observed"])
        l2_h0_norm = _norm_blocks(h0_l2, "l2") if h0_l2 else None
        l2_c_norm = _norm_blocks(cand_l2, "l2") if cand_l2 else None
        admission = evaluate_two_level_admission(
            candidate_record=eval_rec,
            h0_screen_runs=l1_h0_norm,
            cand_screen_runs=l1_c_norm,
            h0_val_runs=l2_h0_norm,
            cand_val_runs=l2_c_norm,
        )
        from quantevo.p04.pool_admission import summarize_arm_runs
        out = {
            "candidate_id": cid,
            "research_model": m_info["id"],
            "panel_kind": "authorized_synthetic_panel" if is_synthetic_panel else "authorized_real_csi500_signed_receipt",
            "mechanism_audit": {"l1": l1_mech, "l2": l2_mech, "combined": all_mech},
            "combined_summary": {
                "h0": summarize_arm_runs(l1_h0_norm + (l2_h0_norm or [])),
                "candidate": summarize_arm_runs(l1_c_norm + (l2_c_norm or [])),
            },
            "l1_runs": {"h0": h0_l1, "candidate": cand_l1},
            "l2_runs": {"h0": h0_l2, "candidate": cand_l2},
            "admission": admission,
            "gateway_health": gw_handle.health(),
        }
        save(OUT / "controlled_rsi_experiment.json", out)
        return out
    finally:
        p04_adapter.LAB_P03 = orig_lab_p03
        stats_srv.shutdown()
        subprocess.run(["docker", "stop", gw_name], capture_output=True)


def run_continuous_open_research(
    *,
    cfg: dict,
    research_model_key: str,
    stage_cap_cny: float,
    secret_env: dict,
    panel_dir: Path,
    panel_df: pd.DataFrame,
    is_synthetic_panel: bool,
    harness_dir: Path | None = None,
    task_ids: list[str] | None = None,
) -> dict:
    """Track E (T14–T16): Run continuous multi-iteration open-ended research & falsification via HMAC receipts."""
    h_staged = _stage_receipt_harness(harness_dir or AGENTS_H0, "open-receipt")
    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    panel_sha = digest(panel_dir / "panel.parquet")
    stats_svc = TrustedStatsService(panel_df, panel_sha, secret_key=rkey_bytes, max_queries_per_run=24, receipt_ttl_s=900.0)
    stats_srv, stats_port = start_stats_sidecar(stats_svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    m_info = cfg["models"][research_model_key]
    gw_cfg = build_model_gateway_cfg(cfg, research_model_key, run_calls=20, run_cny=1.80, stage_cap_cny=stage_cap_cny)
    gw_name, gw_handle = start_docker_gateway_c(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18092,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=is_synthetic_panel,
        stats_sidecar_url=f"http://host.docker.internal:{stats_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    from quantevo.p04 import adapter as p04_adapter

    orig_lab_p03 = p04_adapter.LAB_P03
    stage_parent = LAB / "active_panel_mount"
    stage_slice = stage_parent / "slice"
    stage_slice.mkdir(parents=True, exist_ok=True)
    shutil.copy2(panel_dir / "panel.parquet", stage_slice / "panel.parquet")
    p04_adapter.LAB_P03 = stage_parent

    probe_store = BlockProbeStore(LAB / "probes_p04c.json")
    pi_cfg = {
        **cfg,
        "stage": "P04b",
        "model": m_info["id"],
        "strict": {"visible_output": m_info["visible_output_cap"], "run": {"calls": 20}},
    }
    targets = task_ids or ["open_cond_rev_dev", "open_falsify_dev"]
    runs_out = {}
    try:
        for tid in targets:
            res = run_pi_harness_session(
                cfg=pi_cfg,
                harness_dir=h_staged,
                task=cfg["tasks"][tid],
                block_id=f"open-{tid}",
                arm_name=research_model_key,
                on_switches=[],
                gateway_container=gw_name,
                gateway_rt=gw_handle,
                out_runs_dir=OUT / "runs",
                lab_runs_dir=LAB / "runs",
                probe_store=probe_store,
                panel=panel_df,
            )
            print(f"[OPEN-{tid}] {res['run_id']} valid={res['valid_complete']} tracked={res['archive']['tracked_count']} cost={res['cost_cny']:.4f}", flush=True)
            runs_out[tid] = res
            if gw_handle.fatal_breaker():
                break
        out = {
            "panel_kind": "authorized_synthetic_panel" if is_synthetic_panel else "authorized_real_csi500_signed_receipt",
            "research_model": m_info["id"],
            "runs": runs_out,
            "gateway_health": gw_handle.health(),
        }
        save(OUT / "open_continuous_research.json", out)
        return out
    finally:
        p04_adapter.LAB_P03 = orig_lab_p03
        stats_srv.shutdown()
        subprocess.run(["docker", "stop", gw_name], capture_output=True)


def run_cross_model_transfer(
    *,
    cfg: dict,
    candidate_dir: Path,
    cert: dict,
    control_model_key: str,
    stage_cap_cny: float,
    secret_env: dict,
    panel_dir: Path,
    panel_df: pd.DataFrame,
    is_synthetic_panel: bool,
) -> dict:
    """Cross-model transfer probe: test certified candidate on DeepSeek-V3.2 (M0) where P04-b `d0cabfdf` occurred."""
    ok, reason = verify_certificate_for_experiment(candidate_dir, cert, allow_synthetic_fixture=False)
    if not ok:
        raise RuntimeError(f"Admission control blocked candidate: {reason}")

    rec = read(candidate_dir / "candidate.json")
    cid = rec["candidate_id"]
    h0_staged = _stage_receipt_harness(AGENTS_H0, "H0-xm-receipt")
    cand_staged = _stage_receipt_harness(candidate_dir / "files", f"{cid[:20]}-xm-receipt")

    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    panel_sha = digest(panel_dir / "panel.parquet")
    stats_svc = TrustedStatsService(panel_df, panel_sha, secret_key=rkey_bytes, max_queries_per_run=24, receipt_ttl_s=900.0)
    stats_srv, stats_port = start_stats_sidecar(stats_svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    m_info = cfg["models"][control_model_key]
    gw_cfg = build_model_gateway_cfg(cfg, control_model_key, run_calls=14, run_cny=1.80, stage_cap_cny=stage_cap_cny)
    gw_name, gw_handle = start_docker_gateway_c(
        gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18094,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=is_synthetic_panel,
        stats_sidecar_url=f"http://host.docker.internal:{stats_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    from quantevo.p04 import adapter as p04_adapter
    from quantevo.p04.pool_admission import summarize_arm_runs

    orig_lab_p03 = p04_adapter.LAB_P03
    stage_parent = LAB / "active_panel_mount"
    stage_slice = stage_parent / "slice"
    stage_slice.mkdir(parents=True, exist_ok=True)
    shutil.copy2(panel_dir / "panel.parquet", stage_slice / "panel.parquet")
    p04_adapter.LAB_P03 = stage_parent

    probe_store = BlockProbeStore(LAB / "probes_p04c.json")
    plan = plan_controlled_experiment([cid], ["amount_dev", "open_liquidity_dev"], blocks=1, seed=cfg["seed"] + 777)
    pi_cfg = {
        **cfg,
        "stage": "P04b",
        "model": m_info["id"],
        "strict": {"visible_output": m_info["visible_output_cap"], "run": {"calls": 14}},
    }
    h0_runs, cand_runs = [], []
    try:
        for entry in plan["schedule"]:
            is_cand = bool(entry["on"])
            arm = "CAND" if is_cand else "H0"
            blk = f"xm-{control_model_key}-{entry['block']}"
            r = _load_existing_session(OUT / "runs", block_id=blk, task_id=entry["task"], arm_name=arm, on_switches=entry["on"])
            if r is None:
                hdir = cand_staged if is_cand else h0_staged
                r = run_pi_harness_session(
                    cfg=pi_cfg,
                    harness_dir=hdir,
                    task=cfg["tasks"][entry["task"]],
                    block_id=blk,
                    arm_name=arm,
                    on_switches=entry["on"],
                    gateway_container=gw_name,
                    gateway_rt=gw_handle,
                    out_runs_dir=OUT / "runs",
                    lab_runs_dir=LAB / "runs",
                    probe_store=probe_store,
                    panel=panel_df,
                )
            print(f"[XM-{control_model_key}] {r['run_id']} valid={r['valid_complete']} cost={r['cost_cny']:.4f} status={r['outcome_class']['category']}", flush=True)
            r["model"] = m_info["id"]
            r["budget"] = 14
            (cand_runs if is_cand else h0_runs).append(r)
            if gw_handle.fatal_breaker():
                break
        cand_triggers = sum(
            1
            for rr in cand_runs
            if (Path(rr["run_dir"]) / "controller.json").is_file()
            and any(a.get("target") == "/checks/" for a in read(Path(rr["run_dir"]) / "controller.json").get("actions", []))
        )
        out = {
            "candidate_id": cid,
            "control_model_key": control_model_key,
            "control_model": m_info["id"],
            "panel_kind": "authorized_synthetic_panel" if is_synthetic_panel else "authorized_real_csi500_signed_receipt",
            "h0_summary": summarize_arm_runs(h0_runs),
            "candidate_summary": summarize_arm_runs(cand_runs),
            "cand_check_triggers": cand_triggers,
            "h0_runs": h0_runs,
            "candidate_runs": cand_runs,
            "gateway_health": gw_handle.health(),
        }
        save(OUT / f"cross_model_{control_model_key}.json", out)
        return out
    finally:
        p04_adapter.LAB_P03 = orig_lab_p03
        stats_srv.shutdown()
        subprocess.run(["docker", "stop", gw_name], capture_output=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P04-c Role-Specialized RSI Runner")
    ap.add_argument("--phase", choices=["repair", "controlled", "cross_model", "open", "all"], default="all")
    ap.add_argument("--budget-cny", type=float, default=0.0)
    ap.add_argument("--proposer-models", default="M1,M2", help="Comma-separated model keys for Proposer repair comparison")
    ap.add_argument("--research-model", default="M1")
    ap.add_argument("--allow-real-panel-egress", action="store_true", help="ONLY set after explicit owner authorization of real CSI500 egress")
    ap.add_argument("--blocks-l1", type=int, default=2)
    ap.add_argument("--blocks-l2", type=int, default=1)
    args = ap.parse_args()

    if args.budget_cny <= 0:
        raise SystemExit("Refused: explicit owner-authorized --budget-cny > 0 required.")

    cfg = read(ROOT / "configs" / "p04c.json")
    secret_env = load_llm_secret()

    # Select authorized data panel
    if args.allow_real_panel_egress:
        panel_dir = LAB_ROOT / "p03" / "slice"
        is_synth = False
    else:
        p_path, _ = generate_synthetic_panel(LAB / "synth_panel")
        panel_dir = p_path.parent
        is_synth = True
    panel_df = pd.read_parquet(panel_dir / "panel.parquet")

    repair_results = None
    if args.phase in ("repair", "all"):
        mkeys = [x.strip() for x in args.proposer_models.split(",") if x.strip()]
        repair_results = run_proposer_self_repair_comparison(
            cfg=cfg,
            model_keys=mkeys,
            stage_cap_cny=args.budget_cny,
            secret_env=secret_env,
        )

    if args.phase in ("controlled", "all"):
        rep = repair_results or (read(OUT / "proposer_comparison.json") if (OUT / "proposer_comparison.json").is_file() else {})
        # Pick the first 3-gate-eligible autonomous candidate (preferring M2 if both pass)
        chosen = None
        for pref in ("M2", "M1", "M0"):
            entry = rep.get(pref)
            if entry and (entry.get("certificate") or {}).get("eligible_for_controlled_experiment"):
                chosen = (ROOT / entry["proposer"]["candidate"]["candidate_dir"], entry["certificate"])
                break
        if chosen is not None:
            run_controlled_candidate_experiment(
                cfg=cfg,
                candidate_dir=chosen[0],
                cert=chosen[1],
                research_model_key=args.research_model,
                stage_cap_cny=args.budget_cny,
                secret_env=secret_env,
                panel_dir=panel_dir,
                panel_df=panel_df,
                is_synthetic_panel=is_synth,
                blocks_l1=args.blocks_l1,
                blocks_l2=args.blocks_l2,
            )
        else:
            print("[CONTROLLED] No 3-gate-eligible autonomous candidate; skipping paid Level 1/2 (fail-closed).", flush=True)

    if args.phase in ("cross_model",):
        rep = repair_results or (read(OUT / "proposer_comparison.json") if (OUT / "proposer_comparison.json").is_file() else {})
        chosen = None
        for pref in ("M2", "M1", "M0"):
            entry = rep.get(pref)
            if entry and (entry.get("certificate") or {}).get("eligible_for_controlled_experiment"):
                chosen = (ROOT / entry["proposer"]["candidate"]["candidate_dir"], entry["certificate"])
                break
        if chosen is not None:
            run_cross_model_transfer(
                cfg=cfg,
                candidate_dir=chosen[0],
                cert=chosen[1],
                control_model_key="M0",
                stage_cap_cny=args.budget_cny,
                secret_env=secret_env,
                panel_dir=panel_dir,
                panel_df=panel_df,
                is_synthetic_panel=is_synth,
            )

    if args.phase in ("open", "all"):
        run_continuous_open_research(
            cfg=cfg,
            research_model_key=args.research_model,
            stage_cap_cny=args.budget_cny,
            secret_env=secret_env,
            panel_dir=panel_dir,
            panel_df=panel_df,
            is_synthetic_panel=is_synth,
        )


if __name__ == "__main__":
    main()
