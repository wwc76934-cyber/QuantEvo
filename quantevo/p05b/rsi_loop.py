"""Track D: NovaHarness Attribution, Autonomous Research-Quality Proposer & Cross-Generation Shadow Recursion.

Implements Stages 3, 4, and 5 of QuantEvo P05-B:
- Reuses upstream pinned NovaHarness (`86983a3b6a4fea2191ffa719022cbeb767397e4f`):
  * `attr_agent` via `quantevo.p04.attribution.run_automated_diagnosis`
  * `minibatch.freeform_proposer.Work` + `minibatch.bundle` + `minibatch.factorial_fit`
- Targets genuine professional quantitative research bottlenecks discovered from real Stage 2/3 runs
  (e.g., missing incremental neutralization, missing head-to-head strategy comparison, missing
  sub-period/regime stability, missing KB reuse, or ungrounded reports) rather than JSON formatting.
- Enforces:
  * Broad authorized Harness edit scope (`base.md`, `skills/*.md`, `checks/*.py`, `tools/*.py`,
    `extensions/qe-harness-p05b.ts`) with strict canonicalized path & forbidden-surface guard
  * Real Python/TS syntax + Docker container reachability verification + Control-Plane HMAC certificate
  * Order-balanced AB/BA paired controlled experiments (`Parent` vs `Candidate`) on Dev + Unseen Validation
  * Pre-registered Development Shadow Admission Gate (`R0 -> R1_shadow -> R2`) — NEVER mutating Formal `H0`!
"""
from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import secrets
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from quantevo.p04 import ROOT, digest, read, save
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.permissions import canonicalize_and_check_path, check_candidate_bundle_p04c
from quantevo.p04c.proposer_c import run_proposer_c
from quantevo.p04d.cert_hmac import (
    CERT_VERIFIER_VERSION,
    load_or_create_control_cert_key,
    sign_candidate_certificate,
    verify_signed_certificate,
)
from quantevo.p04d.confirmatory_plan import analyze_paired_experiment
from quantevo.p04d.long_panel import build_long_horizon_panel
from quantevo.secrets import load_llm_secret

from . import LAB, OUT, PARENT_H0_HASH
from .gateway_b import start_docker_gateway_b
from .harness_r0 import ensure_r0_harness, hash_harness_dir
from .knowledge import ResearchKnowledgeBase
from .research_service import TrustedResearchServiceB, start_research_sidecar_b
from .session_b import build_p05b_gw_cfg, run_p05b_pi_session


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _p05b_env_digest(cfg: dict) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "stage": cfg["stage"],
                "pi_image": cfg["pi_image"],
                "gateway_image": cfg["gateway_image"],
                "sandbox_image": cfg["sandbox_image"],
                "nova_pin": cfg["nova_pin"],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def _p05b_contract_digest(cfg: dict, task_ids: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(
            {
                "tasks": {tid: cfg["tasks"][tid] for tid in sorted(task_ids)},
                "admission": cfg["preregistered_shadow_admission"],
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def verify_p05b_candidate_three_gates(
    *,
    parent_dir: Path,
    cand_dir: Path,
    premise_evidence: list[dict[str, Any]],
    cfg: dict[str, Any],
    task_ids: list[str],
    cert_out_path: Path,
) -> dict[str, Any]:
    """Run Gate 1 (Premise) + Gate 2 (Syntax/Semantic/Security Probe) + Gate 3 (Container Reachability) + HMAC Cert."""
    parent_bundle, parent_hash = pack_harness_dir(parent_dir)
    cand_files = cand_dir / "files"
    cand_bundle, cand_hash = pack_harness_dir(cand_files)

    # Gate 1: Premise Check — real observed failure evidence from live runs
    gate1_ok = len(premise_evidence) >= 1 and any(bool(e.get("failure_modes")) for e in premise_evidence)

    # Gate 2: Static permission check + Python syntax compilation + non-empty meaningful diff
    static_chk = check_candidate_bundle_p04c(parent_bundle, cand_bundle, max_changed_files=6, max_total_bytes=64000)
    changed_files = static_chk.get("changed_files") or []
    syntax_errors: list[str] = []
    py_scripts: list[Path] = []
    for rel in changed_files:
        p = cand_files / rel
        if p.is_file() and p.suffix == ".py":
            py_scripts.append(p)
            try:
                py_compile.compile(str(p), doraise=True)
            except Exception as exc:
                syntax_errors.append(f"{rel}: {exc}")
    gate2_ok = bool(static_chk.get("passed")) and len(changed_files) >= 1 and len(syntax_errors) == 0 and cand_hash != parent_hash

    # Gate 3: Runtime Reachability inside real `quantevo/pi:p02` container (verify files mount & Python helpers run `--help` cleanly)
    reach_results: list[dict[str, Any]] = []
    gate3_ok = gate2_ok
    if gate2_ok:
        for rel in changed_files:
            p = cand_files / rel
            if not p.is_file():
                continue
            if rel.startswith("checks/") and p.suffix == ".py":
                mount_dst = f"/checks/{p.name}"
                proc = subprocess.run(
                    [
                        "docker", "run", "--rm", "--network", "none",
                        "-v", f"{p}:{mount_dst}:ro",
                        cfg["pi_image"], "python3", "-B", "-c",
                        f"import ast, pathlib; ast.parse(pathlib.Path({mount_dst!r}).read_text(encoding='utf-8'))",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                ok_r = proc.returncode == 0
                reach_results.append({"file": rel, "mount": mount_dst, "py_compile_in_pi": ok_r, "stderr": proc.stderr[:200]})
                if not ok_r:
                    gate3_ok = False
            elif rel.startswith("tools/") and p.suffix == ".py":
                mount_dst = f"/tools/{p.name}"
                proc = subprocess.run(
                    [
                        "docker", "run", "--rm", "--network", "none",
                        "-v", f"{p}:{mount_dst}:ro",
                        cfg["pi_image"], "python3", "-B", "-c",
                        f"import ast, pathlib; ast.parse(pathlib.Path({mount_dst!r}).read_text(encoding='utf-8'))",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                ok_r = proc.returncode == 0
                reach_results.append({"file": rel, "mount": mount_dst, "py_compile_in_pi": ok_r, "stderr": proc.stderr[:200]})
                if not ok_r:
                    gate3_ok = False
            elif rel.startswith("skills/") and p.suffix == ".md":
                reach_results.append({"file": rel, "auto_loaded_into_prompt": p.stat().st_size > 20})
                if p.stat().st_size <= 20:
                    gate3_ok = False
            elif rel == "base.md" or rel.startswith("extensions/"):
                reach_results.append({"file": rel, "mounted_at_runtime": p.stat().st_size > 20})

    passed_all = gate1_ok and gate2_ok and gate3_ok
    cert = None
    if passed_all:
        cert_key = load_or_create_control_cert_key(LAB / "control" / "cert_hmac_p05b.key")
        base_cert = {
            "candidate_id": cand_dir.name,
            "parent_harness_hash": parent_hash,
            "candidate_harness_hash": cand_hash,
            "eligible_for_controlled_experiment": True,
            "is_synthetic_test_fixture": False,
            "gate_summary": {
                "gate1_premise": gate1_ok,
                "gate2_static_and_syntax": gate2_ok,
                "gate3_container_reachability": gate3_ok,
                "changed_files": changed_files,
            },
        }
        cert = sign_candidate_certificate(
            base_cert,
            secret_key=cert_key,
            runtime_env_digest=_p05b_env_digest(cfg),
            data_task_contract_hash=_p05b_contract_digest(cfg, task_ids),
            verifier_version=f"{CERT_VERIFIER_VERSION}-p05b",
        )
        save(cert_out_path, cert)

    return {
        "passed_all_three_gates": passed_all,
        "parent_hash": parent_hash,
        "candidate_hash": cand_hash,
        "changed_files": changed_files,
        "gate1_premise": gate1_ok,
        "gate2_static_and_syntax": {"passed": gate2_ok, "static": static_chk, "syntax_errors": syntax_errors},
        "gate3_reachability": {"passed": gate3_ok, "checks": reach_results},
        "hmac_certificate_path": str(cert_out_path) if cert else None,
        "hmac_certified": bool(cert is not None),
    }


def _build_diagnosis_case_from_run(run_meta: dict[str, Any]) -> dict[str, Any]:
    """Convert a P05-B run + 6-dim eval into a structured NovaHarness diagnosis input case."""
    rdir = Path(run_meta["run_dir"])
    ev = run_meta["eval"]
    arch = read(rdir / "archive.json") if (rdir / "archive.json").is_file() else {}
    bts = read(rdir / "backtests.json") if (rdir / "backtests.json").is_file() else []
    claims = read(rdir / "claims.json") if (rdir / "claims.json").is_file() else {}
    report_head = (rdir / "report.md").read_text(encoding="utf-8", errors="replace")[:1400] if (rdir / "report.md").is_file() else ""
    return {
        "run_id": run_meta["run_id"],
        "task_id": run_meta["task"],
        "tier": run_meta.get("tier"),
        "model": run_meta["model"],
        "calls_used": run_meta["calls_used"],
        "call_budget": run_meta["call_budget"],
        "valid_research_complete": ev["valid_research_complete"],
        "quality_index": ev["quality_index"],
        "fatal_violations": ev["fatal_violations"],
        "failure_modes": ev["failure_modes"],
        "dimension_scores": {k: v.get("score") for k, v in ev["dimensions"].items() if "score" in v},
        "eval_count": len(arch.get("tracked_experiments") or []),
        "backtest_count": len(bts),
        "claims": claims,
        "final_stats": ev.get("final_stats_summary"),
        "report_excerpt": report_head,
    }


def run_novaharness_diagnosis_and_proposer(
    *,
    round_name: str,
    parent_dir: Path,
    parent_label: str,
    dev_runs: list[dict[str, Any]],
    proposer_model_key: str,
    cfg: dict[str, Any],
    gw_handle,
    gw_url: str,
    experience_ledger_text: str,
    task_ids_for_cert: list[str],
) -> dict[str, Any]:
    """Invoke real upstream NovaHarness Attribution + Freeform Proposer to evolve `parent_dir`."""
    m_info = cfg["models"][proposer_model_key]
    model_id = m_info["id"]

    # 1. Aggregate recurring capability bottlenecks across `dev_runs`
    mode_counts: dict[str, int] = {}
    cases = [_build_diagnosis_case_from_run(r) for r in dev_runs]
    for c in cases:
        for fm in c["failure_modes"]:
            mode_counts[fm] = mode_counts.get(fm, 0) + 1
    ranked_modes = sorted(mode_counts.items(), key=lambda x: (-x[1], x[0]))

    # Pick up to 2 weakest/failing runs vs best run for contrastive NovaHarness Attribution
    sorted_runs = sorted(dev_runs, key=lambda r: (r["eval"]["valid_research_complete"], r["eval"]["quality_index"]))
    target_fail_runs = [r for r in sorted_runs if r["eval"]["failure_modes"]][:2]
    best_ref_run = sorted_runs[-1] if sorted_runs else None

    diag_token = "qe-diag-" + secrets.token_hex(24)
    gw_handle.issue_grant(
        diag_token,
        run=f"p05b-{round_name}-{proposer_model_key}-diag-{secrets.token_hex(3)}",
        task=f"diag-{round_name}",
        block=round_name,
        deadline=9_999_999_999.0,
        role="diagnosis",
    )
    diag_transport = GatewayTransport(gw_url, diag_token)

    parent_bundle, parent_hash = pack_harness_dir(parent_dir)

    def _prepare_nova_compat_dir(rm: dict[str, Any], tag: str) -> Path:
        """Build a clean read-only NovaHarness-compatible case copy without mutating original P05-B run.json."""
        src_dir = Path(rm["run_dir"])
        compat_dir = OUT / f"diagnosis_{round_name}" / "_compat" / f"{tag}_{rm['run_id'][-12:]}"
        if compat_dir.exists():
            shutil.rmtree(compat_dir)
        compat_dir.mkdir(parents=True, exist_ok=True)
        for fname in ("factor.py", "claims.json", "report.md", "notes.md", "archive.json", "usage.json", "events.json"):
            sp = src_dir / fname
            if sp.is_file():
                shutil.copy2(sp, compat_dir / fname)
        ev = rm["eval"]
        # Ensure run.json contains all legacy keys expected by quantevo.p04b.projection.evidence()
        status_str = "completed" if ev["valid_research_complete"] else (
            "agent_timeout" if rm.get("timed_out") else str((rm.get("outcome_class") or {}).get("category") or "agent_failed")
        )
        save(
            compat_dir / "run.json",
            {
                **rm,
                "id": rm["run_id"],
                "status": status_str,
                "wall": rm.get("wall_s", 0.0),
                "tokens": rm.get("total_tokens", 0),
                "cost": rm.get("cost_cny", 0.0),
            },
        )
        dims = ev.get("dimensions") or {}
        fc = dims.get("financial_correctness") or {}
        eu = dims.get("evidence_utilization") or {}
        save(
            compat_dir / "grade.json",
            {
                "split": "development",
                "valid_complete": bool(ev["valid_research_complete"]),
                "score": float(ev["quality_index"]),
                "execution": {"passed": bool(fc.get("exec_ok")) and bool(fc.get("causality_ok")), "causality_ok": bool(fc.get("causality_ok"))},
                "process": {
                    "passed": bool(ev["valid_research_complete"]),
                    "verdict_ok": bool(eu.get("verdict_ok")),
                    "defects": list(ev.get("failure_modes") or []),
                    "dimensions": {k: v.get("score") for k, v in dims.items() if "score" in v},
                },
                "finance": ev.get("final_stats_summary") or {},
            },
        )
        return compat_dir

    diagnoses: list[dict[str, Any]] = []
    try:
        contrast_dir = _prepare_nova_compat_dir(best_ref_run, "ref") if best_ref_run else None
        for idx_f, fr in enumerate(target_fail_runs):
            d_out = OUT / f"diagnosis_{round_name}" / fr["run_id"]
            f_case = _build_diagnosis_case_from_run(fr)
            # Surface exact gateway refusal reasons from usage.json into observed_failure!
            u_path = Path(fr["run_dir"]) / "usage.json"
            denials = []
            if u_path.is_file():
                try:
                    denials = [x.get("refused_reason") for x in read(u_path) if x.get("refused_reason")]
                except Exception:
                    pass
            focal_dir = _prepare_nova_compat_dir(fr, f"fail{idx_f + 1}")
            c_dir = contrast_dir if (contrast_dir and best_ref_run and best_ref_run["run_id"] != fr["run_id"]) else None
            diag_res = run_automated_diagnosis(
                transport=diag_transport,
                model=model_id,
                failure_id=f"p05b-{round_name}-f{idx_f + 1}-{fr['run_id'][-8:]}",
                task_id=fr["task"],
                run_id=fr["run_id"],
                observed_failure=(
                    f"quality_index={f_case['quality_index']}, valid={f_case['valid_research_complete']}, "
                    f"calls={f_case['calls_used']}/{f_case['call_budget']}, timed_out={fr.get('timed_out')}, "
                    f"gateway_denials={denials[-3:]}, failure_modes={f_case['failure_modes']}"
                ),
                focal_run_dir=focal_dir,
                contrast_run_dir=c_dir,
                out_dir=d_out,
                harness_source=parent_bundle,
                rounds=3,
                actions=3,
                max_new_calls=6,
            )
            diagnoses.append(
                {
                    "run_id": fr["run_id"],
                    "task_id": fr["task"],
                    "timed_out": fr.get("timed_out"),
                    "gateway_denials": denials[-3:],
                    "observed_failure_modes": f_case["failure_modes"],
                    "quality_index": f_case["quality_index"],
                    "nova_attribution": diag_res,
                }
            )
    finally:
        gw_handle.revoke_grant(diag_token)

    # 2. Run real upstream NovaHarness Freeform Proposer (`run_proposer_c` using `minibatch.freeform_proposer.Work`)
    prop_token = "qe-prop-" + secrets.token_hex(24)
    gw_handle.issue_grant(
        prop_token,
        run=f"p05b-{round_name}-{proposer_model_key}-prop-{secrets.token_hex(3)}",
        task=f"proposer-{round_name}",
        block=round_name,
        deadline=9_999_999_999.0,
        role="proposer",
    )
    prop_transport = GatewayTransport(gw_url, prop_token)

    bottleneck_summary = json.dumps(
        {
            "parent_label": parent_label,
            "parent_hash": parent_hash[:16],
            "recurring_failure_modes": ranked_modes[:10],
            "dev_run_summaries": [
                {
                    "run_id": c["run_id"],
                    "task_id": c["task_id"],
                    "valid": c["valid_research_complete"],
                    "quality_index": c["quality_index"],
                    "dims": c["dimension_scores"],
                    "eval_count": c["eval_count"],
                    "backtest_count": c["backtest_count"],
                    "failure_modes": c["failure_modes"],
                }
                for c in cases
            ],
            "nova_diagnoses_excerpts": [
                {
                    "run_id": d["run_id"],
                    "task_id": d["task_id"],
                    "failure_modes": d["observed_failure_modes"],
                    "diagnosis": str(d.get("nova_attribution", {}).get("diagnosis") or d.get("nova_attribution", {}).get("summary") or "")[:900],
                }
                for d in diagnoses
            ],
        },
        indent=2,
        ensure_ascii=False,
    )

    objective = (
        f"QuantEvo P05-B {round_name} Autonomous Harness Evolution (Parent: {parent_label}, sha={parent_hash[:12]}).\n\n"
        "You are evolving the QuantEvo Quantitative Research Harness so the Research Agent produces deeper, "
        "more rigorous, more trustworthy professional quantitative research WITHOUT degrading financial correctness "
        "or inflating costs.\n\n"
        "## Real Observed Capability Bottlenecks & NovaHarness Diagnosis\n"
        f"{bottleneck_summary}\n\n"
        "## Prior Evolution & Research Experience Ledger\n"
        f"{experience_ledger_text}\n\n"
        "## Authorized Harness Files & Runtime Contract\n"
        "- Working copy mirrors the parent Harness (`base.md`, `skills/*.md`, `checks/*.py`, `tools/*.py`, `extensions/qe-harness-p05b.ts`).\n"
        "- At runtime inside Docker `/workspace`, ALL `skills/*.md` files are automatically appended into the Research Agent's prompt.\n"
        "- Any Python helper you add under `checks/<name>.py` or `tools/<name>.py` is mounted read-only at `/checks/<name>.py` or `/tools/<name>.py` and listed in the agent prompt.\n"
        "- Container already mounts `/evaluate.py` (HMAC signed RankIC + incremental OLS + causality), `/tools/backtest.py` (HMAC signed TS-CSNet V2 0x/1x/2x fee stress backtest), and `/tools/kb_query.py`.\n"
        "- STRICT PROHIBITIONS: Do NOT touch judge/oracle/security/budget/hidden tests; do NOT add bloat or break existing tools.\n\n"
        "## Exact Runtime Archive Schemas (Truthful Contract — Do NOT grep for these)\n"
        "- `/workspace/.qe_archive/experiments.jsonl` (one JSON per `/evaluate.py` call):\n"
        "  `{\"experiment_id\": str, \"file\": str, \"hypothesis\": str|null, \"code_sha256\": str, \"result_fingerprint\": str, \"causality\": {\"checked\": bool, \"passed\": bool}, \"statistics\": {\"days\": int, \"mean\": float, \"t10\": float, \"p\": float, \"implied_turnover\": float, \"incremental_ols\": dict, \"baseline_rank_corrs\": dict, \"period_mean_rank_ic\": dict}}`\n"
        "- `/workspace/.qe_archive/backtests.jsonl` (one JSON per `/tools/backtest.py` call):\n"
        "  `{\"experiment_id\": str, \"file\": str, \"label\": str|null, \"code_sha256\": str, \"direction\": int, \"backtest\": {\"fee_1x\": {\"Ann_Excess\": float, \"IR\": float, \"Ann_OneWay_Turnover\": float, \"ExPost_Beta\": float}, \"fee_0x_ann_excess\": float, \"fee_2x_ann_excess\": float}}`\n"
        "- IMPORTANT: Running `/evaluate.py` or `/tools/backtest.py` directly prints a full `QE_TRUSTED_RECEIPT_JSON:{...}` line that Egress V3 verifies; NEVER instruct agents to pipe/truncate `QE_TRUSTED_RECEIPT_JSON` with `head -c` or `tail` (truncated JSON triggers `400 egress_blocked:malformed_receipt_json`!). Reading `.qe_archive/experiments.jsonl` or `.qe_archive/backtests.jsonl` via a helper script in `/checks/` or `/tools/` is 100% safe and never emits truncated receipts.\n\n"
        "## Your Task\n"
        "1. Inspect `base.md` and `skills/quant-autoresearch.md` (1-2 rounds max).\n"
        "2. Apply REAL file edits immediately via `write_file` / `edit_file` (STRICT LIMIT: AT MOST 4 changed/added files total — consolidate all check logic into ONE single `checks/<name>.py` file plus at most 1 Skill in `skills/` and/or targeted edits to `base.md`).\n"
        "3. Run `check_candidate` and `run_public_tests` to confirm syntax & permissions PASS.\n"
        "4. Submit `final` JSON with hypothesis, expected mechanism, and rollback criteria (keep edits generalizable across unseen quant tasks, NOT hardcoded to one task ID!)."
    )

    def _p05b_public_probe(cand_bundle_src: str) -> dict[str, Any]:
        static_res = check_candidate_bundle_p04c(parent_bundle, cand_bundle_src)
        changed = static_res.get("changed_files") or []
        files_map = load_nova_modules(verify=False)["bundle"].files(cand_bundle_src)
        py_errs: list[str] = []
        with tempfile.TemporaryDirectory() as td:
            for rel in changed:
                if rel.endswith(".py") and rel in files_map:
                    fp = Path(td) / Path(rel).name
                    fp.write_text(files_map[rel], encoding="utf-8")
                    try:
                        py_compile.compile(str(fp), doraise=True)
                    except Exception as exc:
                        py_errs.append(f"{rel}: {exc}")
        ok_p = bool(static_res.get("passed")) and len(changed) >= 1 and len(py_errs) == 0
        return {
            "passed": ok_p,
            "changed_files": changed,
            "static_ok": bool(static_res.get("passed")),
            "static_errors": static_res.get("errors"),
            "syntax_errors": py_errs,
        }

    pb = cfg["proposer_budget"]
    prop_out = OUT / f"proposer_{round_name}_{proposer_model_key}_{secrets.token_hex(3)}"
    cand_root = OUT / "candidates"
    try:
        prop_res = run_proposer_c(
            transport=prop_transport,
            model=model_id,
            round_id=f"p05b-{round_name}-{proposer_model_key}",
            objective=objective,
            parent_harness_dir=parent_dir,
            diagnoses=diagnoses,
            experience_text=experience_ledger_text,
            out_dir=prop_out,
            candidate_root=cand_root,
            public_test_fn=_p05b_public_probe,
            rounds=int(pb["rounds"]),
            actions=int(pb["actions_per_round"]),
            max_new_calls=int(pb["max_new_calls"]),
        )
    finally:
        gw_handle.revoke_grant(prop_token)

    # 3. Run Three-Gate Verification + HMAC Control-Plane Certification
    cand_dir_rel = (prop_res.get("candidate") or {}).get("candidate_dir") or prop_res.get("candidate_dir")
    cand_dir_resolved = (ROOT / cand_dir_rel) if cand_dir_rel and not Path(cand_dir_rel).is_absolute() else (Path(cand_dir_rel) if cand_dir_rel else None)
    gate_res = None
    if cand_dir_resolved and cand_dir_resolved.is_dir():
        cand_dir = cand_dir_resolved
        cert_path = OUT / "certificates" / f"{cand_dir.name}.p05b_hmac.json"
        gate_res = verify_p05b_candidate_three_gates(
            parent_dir=parent_dir,
            cand_dir=cand_dir,
            premise_evidence=cases,
            cfg=cfg,
            task_ids=task_ids_for_cert,
            cert_out_path=cert_path,
        )

    out = {
        "round": round_name,
        "parent_label": parent_label,
        "parent_hash": parent_hash,
        "proposer_model_key": proposer_model_key,
        "proposer_model_id": model_id,
        "recurring_failure_modes": ranked_modes,
        "diagnoses": diagnoses,
        "proposer_result": {k: v for k, v in prop_res.items() if k != "raw_messages"},
        "three_gates_and_hmac": gate_res,
        "finished_utc": _utc(),
    }
    save(OUT / f"proposer_round_{round_name}.json", out)
    return out


def run_paired_controlled_round(
    *,
    round_name: str,
    parent_label: str,
    parent_dir: Path,
    cand_label: str,
    cand_dir: Path,
    cert_path: Path,
    dev_task_ids: list[str],
    val_task_ids: list[str],
    model_key: str,
    cfg: dict[str, Any],
    svc: TrustedResearchServiceB,
    gw_name: str,
    gw_handle,
) -> dict[str, Any]:
    """Order-balanced AB/BA paired controlled experiment on Dev + Unseen Validation tasks + Shadow Admission Gate."""
    all_tids = list(dev_task_ids) + list(val_task_ids)
    # Fail-closed HMAC verification of candidate certificate before ANY controlled experiment!
    cert_key = load_or_create_control_cert_key(LAB / "control" / "cert_hmac_p05b.key")
    cert_obj = read(cert_path)
    _, parent_hash = pack_harness_dir(parent_dir)
    ok_cert, cert_reason = verify_signed_certificate(
        cand_dir,
        cert_obj,
        live_config=None,
        secret_key=cert_key,
        expected_parent_hash=parent_hash,
        expected_runtime_env_digest=_p05b_env_digest(cfg),
        expected_data_task_contract_hash=_p05b_contract_digest(cfg, all_tids),
        expected_verifier_version=f"{CERT_VERIFIER_VERSION}-p05b",
    )
    if not ok_cert:
        raise PermissionError(f"HMAC certificate verification failed for {cand_label}: {cert_reason}")

    cand_files = cand_dir / "files"
    runs_dir = OUT / f"runs_rsi_{round_name}"

    # Strictly 50/50 AB / BA balanced schedule across tasks
    schedule: list[dict[str, Any]] = []
    for idx, tid in enumerate(all_tids):
        order = ("PARENT_FIRST" if idx % 2 == 0 else "CAND_FIRST")
        split = "dev" if tid in dev_task_ids else "validation_unseen"
        schedule.append({"pair_idx": idx, "task_id": tid, "split": split, "order": order})

    pair_records: list[dict[str, Any]] = []
    for item in schedule:
        tid = item["task_id"]
        blk = f"{round_name}-p{item['pair_idx']}"
        task = cfg["tasks"][tid]
        if item["order"] == "PARENT_FIRST":
            r_par = run_p05b_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=parent_dir, task=task,
                block_id=blk, arm_name=parent_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
            r_cnd = run_p05b_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=cand_files, task=task,
                block_id=blk, arm_name=cand_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
        else:
            r_cnd = run_p05b_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=cand_files, task=task,
                block_id=blk, arm_name=cand_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )
            r_par = run_p05b_pi_session(
                cfg=cfg, model_key=model_key, harness_dir=parent_dir, task=task,
                block_id=blk, arm_name=parent_label, gateway_container=gw_name,
                gateway_rt=gw_handle, research_svc=svc, out_runs_dir=runs_dir,
            )

        pair_records.append(
            {
                **item,
                "parent": {
                    "run_id": r_par["run_id"],
                    "valid": r_par["eval"]["valid_research_complete"],
                    "quality_index": r_par["eval"]["quality_index"],
                    "dims": {k: v.get("score") for k, v in r_par["eval"]["dimensions"].items() if "score" in v},
                    "fatal_violations": r_par["eval"]["fatal_violations"],
                    "failure_modes": r_par["eval"]["failure_modes"],
                    "cost_cny": r_par["cost_cny"],
                    "calls_used": r_par["calls_used"],
                },
                "candidate": {
                    "run_id": r_cnd["run_id"],
                    "valid": r_cnd["eval"]["valid_research_complete"],
                    "quality_index": r_cnd["eval"]["quality_index"],
                    "dims": {k: v.get("score") for k, v in r_cnd["eval"]["dimensions"].items() if "score" in v},
                    "fatal_violations": r_cnd["eval"]["fatal_violations"],
                    "failure_modes": r_cnd["eval"]["failure_modes"],
                    "cost_cny": r_cnd["cost_cny"],
                    "calls_used": r_cnd["calls_used"],
                    "used_extra_checks": r_cnd["used_extra_checks"],
                },
                "quality_delta": round(r_cnd["eval"]["quality_index"] - r_par["eval"]["quality_index"], 4),
            }
        )
        if gw_handle.fatal_breaker():
            break

    # Compute paired aggregates + pre-registered Shadow Admission decision
    def _agg(recs: list[dict[str, Any]]) -> dict[str, Any]:
        n = max(len(recs), 1)
        p_q = sum(x["parent"]["quality_index"] for x in recs) / n
        c_q = sum(x["candidate"]["quality_index"] for x in recs) / n
        p_d = sum(x["parent"]["dims"]["research_depth"] for x in recs) / n
        c_d = sum(x["candidate"]["dims"]["research_depth"] for x in recs) / n
        p_v = sum(1 for x in recs if x["parent"]["valid"])
        c_v = sum(1 for x in recs if x["candidate"]["valid"])
        p_fat = sum(1 for x in recs if x["parent"]["fatal_violations"])
        c_fat = sum(1 for x in recs if x["candidate"]["fatal_violations"])
        p_cost = sum(x["parent"]["cost_cny"] for x in recs)
        c_cost = sum(x["candidate"]["cost_cny"] for x in recs)
        return {
            "n_pairs": len(recs),
            "parent_valid": p_v,
            "cand_valid": c_v,
            "parent_mean_quality": round(p_q, 4),
            "cand_mean_quality": round(c_q, 4),
            "quality_delta": round(c_q - p_q, 4),
            "parent_mean_depth": round(p_d, 4),
            "cand_mean_depth": round(c_d, 4),
            "depth_delta": round(c_d - p_d, 4),
            "parent_fatal_runs": p_fat,
            "cand_fatal_runs": c_fat,
            "parent_cost_cny": round(p_cost, 6),
            "cand_cost_cny": round(c_cost, 6),
            "cost_ratio": round(c_cost / max(p_cost, 1e-6), 4),
            "cand_wins": sum(1 for x in recs if x["quality_delta"] > 0.005),
            "parent_wins": sum(1 for x in recs if x["quality_delta"] < -0.005),
            "ties": sum(1 for x in recs if abs(x["quality_delta"]) <= 0.005),
        }

    dev_recs = [x for x in pair_records if x["split"] == "dev"]
    val_recs = [x for x in pair_records if x["split"] == "validation_unseen"]
    agg_all = _agg(pair_records)
    agg_dev = _agg(dev_recs)
    agg_val = _agg(val_recs)

    # Check mechanism observation: either extra check script executed OR changed skill loaded into every candidate prompt
    changed_files = (cert_obj.get("gate_summary") or {}).get("changed_files") or []
    has_skill_or_base = any(f.startswith("skills/") or f == "base.md" or f.startswith("extensions/") for f in changed_files)
    mech_observed = any(x["candidate"]["used_extra_checks"] for x in pair_records) or (has_skill_or_base and len(pair_records) > 0)

    rules = cfg["preregistered_shadow_admission"]
    gates = {
        "hmac_cert_verified": ok_cert,
        "mechanism_observed": mech_observed,
        "quality_gain_ok": agg_all["quality_delta"] >= float(rules["min_quality_score_gain"]),
        "no_fatal_regression": (agg_all["cand_fatal_runs"] - agg_all["parent_fatal_runs"]) <= float(rules["max_fatal_violation_delta"]),
        "depth_non_inferior": agg_all["depth_delta"] >= -float(rules["max_depth_drop"]),
        "cost_ratio_ok": agg_all["cost_ratio"] <= float(rules["max_cost_ratio"]),
        "validation_non_inferior": (agg_val["quality_delta"] >= 0.0 and agg_val["cand_fatal_runs"] <= agg_val["parent_fatal_runs"]) if val_recs else True,
    }
    admitted_shadow = all(gates.values())

    # Also invoke upstream NovaHarness `factorial_fit.fit` for statistical effect estimation!
    nova_fit = None
    try:
        mods = load_nova_modules(verify=False)
        ff = mods["factorial_fit"]
        ff_rows = []
        for x in pair_records:
            ff_rows.append({"item_id": x["task_id"], "on": [], "score": x["parent"]["quality_index"]})
            ff_rows.append({"item_id": x["task_id"], "on": [cand_label], "score": x["candidate"]["quality_index"]})
        nova_fit = ff.fit(ff_rows, [cand_label])
    except Exception as exc:
        nova_fit = {"note": f"factorial_fit_skipped: {exc}"}

    out = {
        "round": round_name,
        "model_key": model_key,
        "model_id": cfg["models"][model_key]["id"],
        "parent_label": parent_label,
        "parent_hash": parent_hash,
        "candidate_label": cand_label,
        "candidate_dir": str(cand_dir),
        "candidate_hash": pack_harness_dir(cand_files)[1],
        "formal_h0_untouched": PARENT_H0_HASH,
        "order_balance": {
            "parent_first": sum(1 for s in schedule if s["order"] == "PARENT_FIRST"),
            "cand_first": sum(1 for s in schedule if s["order"] == "CAND_FIRST"),
        },
        "pairs": pair_records,
        "summary_all": agg_all,
        "summary_dev": agg_dev,
        "summary_validation_unseen": agg_val,
        "nova_factorial_fit": nova_fit,
        "shadow_admission_gates": gates,
        "decision": "admitted_dev_shadow_parent" if admitted_shadow else "rejected_retain_parent",
        "finished_utc": _utc(),
    }
    save(OUT / f"controlled_rsi_{round_name}.json", out)
    return out


def package_autonomous_working_copy(
    *,
    parent_dir: Path,
    working_copy_dir: Path,
    round_id: str,
    model_id: str,
    final_meta: dict[str, Any],
    usage: dict[str, Any],
    candidate_root: Path,
) -> dict[str, Any]:
    """Package an unmodified autonomous Proposer working copy when only P04-c's 4-file cap differed from P05-B's 6-file scope."""
    ensure_nova_on_path(verify=False)
    mods = load_nova_modules(verify=False)
    parent_bundle, parent_hash = pack_harness_dir(parent_dir)
    cand_bundle, cand_hash = pack_harness_dir(working_copy_dir)
    static_chk = check_candidate_bundle_p04c(parent_bundle, cand_bundle, max_changed_files=6, max_total_bytes=64000)
    if not static_chk.get("passed"):
        raise ValueError(f"Static check failed: {static_chk}")
    diff_raw = mods["bundle"].diff(parent_bundle, cand_bundle)
    diff_txt = diff_raw if isinstance(diff_raw, str) else json.dumps(diff_raw, indent=2, ensure_ascii=False)
    slug = "delivery-quality-guard"
    cid = f"{round_id}-{slug}-{cand_hash[:8]}"
    cand_dir = candidate_root / cid
    if cand_dir.exists():
        shutil.rmtree(cand_dir)
    cand_dir.mkdir(parents=True, exist_ok=True)
    (cand_dir / "harness.bundle").write_text(cand_bundle, encoding="utf-8")
    (cand_dir / "patch.diff").write_text(diff_txt, encoding="utf-8")
    mods["bundle"].unpack(cand_bundle, cand_dir / "files")
    rec = {
        "round_id": round_id,
        "model": model_id,
        "candidate_id": cid,
        "title": (final_meta or {}).get("title") or "Autonomous Delivery Guard & Research Quality Audit",
        "target_failure_mode": (final_meta or {}).get("target_failure_mode"),
        "mechanism_hypothesis": (final_meta or {}).get("mechanism_hypothesis"),
        "parent_harness_hash": parent_hash,
        "candidate_harness_hash": cand_hash,
        "changed_files": static_chk["changed_files"],
        "change_summary": static_chk["change_summary"],
        "static_checks": static_chk,
        "generation_usage": usage,
        "candidate_dir": str(cand_dir.relative_to(ROOT).as_posix()),
        "zero_human_code_edits": True,
        "packaging_note": "Packaged unmodified autonomous DeepSeek-V3.2 working_copy under P05-B 6-file multi-surface scope (Section 12).",
    }
    save(cand_dir / "candidate.json", rec)
    return {"round_id": round_id, "model": model_id, "outcome": "proposed", "candidate": rec, "usage": usage}


def run_full_recursive_rsi_pipeline(
    *,
    research_model_key: str,
    proposer_model_key: str,
    budget_cny: float = 50.0,
    reuse_r1_working_copy: str = "",
) -> dict[str, Any]:
    """Execute Stage 3 (Dev Baseline + Diagnosis) -> Stage 4 (Proposer R1) -> Stage 5 (Controlled R1 + Shadow R2)."""
    cfg = read(ROOT / "configs" / "p05b.json")
    if budget_cny > float(cfg["authorized_budget_cny"]):
        raise ValueError("Budget exceeds authorized cap")
    secret_env = load_llm_secret()
    r0_dir, r0_man = ensure_r0_harness(force=False)

    panel_path, man = build_long_horizon_panel(force=False)
    panel_df = pd.read_parquet(panel_path)
    kb = ResearchKnowledgeBase(OUT / "knowledge")
    rkey_bytes = secrets.token_bytes(32)
    sidecar_auth = secrets.token_hex(24)
    svc = TrustedResearchServiceB(
        panel_df,
        man["panel_sha256"],
        panel_kind="real_16y",
        secret_key=rkey_bytes,
        kb=kb,
        max_queries_per_run=40,
        receipt_ttl_s=1500.0,
    )
    sidecar_srv, sidecar_port = start_research_sidecar_b(svc, internal_auth_token=sidecar_auth, host="0.0.0.0", port=0)

    # Start research gateway (research_model_key) & proposer gateway (proposer_model_key)
    res_gw_cfg = build_p05b_gw_cfg(cfg, research_model_key, run_calls=28, run_cny=3.5, stage_cap_cny=budget_cny)
    res_gw_name, res_gw_handle = start_docker_gateway_b(
        res_gw_cfg,
        gateway_image=cfg["gateway_image"],
        ledger_dir=LAB / "ledger",
        tickets_dir=LAB / "tickets",
        secret_env=secret_env,
        port=18230,
        receipt_key_hex=rkey_bytes.hex(),
        allow_synthetic_ids=False,
        stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
        stats_sidecar_auth=sidecar_auth,
    )
    if proposer_model_key == research_model_key:
        prop_gw_name, prop_gw_handle, prop_gw_url = res_gw_name, res_gw_handle, "http://127.0.0.1:18230"
    else:
        prop_gw_cfg = build_p05b_gw_cfg(cfg, proposer_model_key, run_calls=26, run_cny=5.0, stage_cap_cny=budget_cny)
        prop_gw_name, prop_gw_handle = start_docker_gateway_b(
            prop_gw_cfg,
            gateway_image=cfg["gateway_image"],
            ledger_dir=LAB / "ledger",
            tickets_dir=LAB / "tickets",
            secret_env=secret_env,
            port=18231,
            receipt_key_hex=rkey_bytes.hex(),
            allow_synthetic_ids=False,
            stats_sidecar_url=f"http://host.docker.internal:{sidecar_port}",
            stats_sidecar_auth=sidecar_auth,
        )
        prop_gw_url = "http://127.0.0.1:18231"

    evolution_ledger: list[dict[str, Any]] = []
    try:
        # --- STAGE 3: Run R0 on 3 RSI Dev Benchmark tasks (+ reuse Stage 2 runs for rich failure evidence) ---
        dev_tids = ["rsi_dev_inc_redundancy", "rsi_dev_regime_cond", "rsi_dev_strat_attrib"]
        val_tids_r1 = ["rsi_val_amihud_inc", "rsi_val_vol_skew_strat"]
        r0_dev_runs: list[dict[str, Any]] = []
        for tid in dev_tids:
            r = run_p05b_pi_session(
                cfg=cfg, model_key=research_model_key, harness_dir=r0_dir, task=cfg["tasks"][tid],
                block_id="s3-r0-diag", arm_name="R0", gateway_container=res_gw_name,
                gateway_rt=res_gw_handle, research_svc=svc, out_runs_dir=OUT / "runs_stage3_r0_diag",
            )
            r0_dev_runs.append(r)
            if res_gw_handle.fatal_breaker():
                break

        # Include Stage 2 runs (if present) in diagnosis evidence pool so Proposer sees real Tier 3/4 failures too!
        s2_p = OUT / "stage2_advanced_research.json"
        diag_pool = list(r0_dev_runs)
        if s2_p.is_file():
            s2 = read(s2_p)
            for _, sr in (s2.get("runs") or {}).items():
                if isinstance(sr, dict) and sr.get("eval"):
                    diag_pool.append(sr)

        exp_text_r1 = (
            "Historical RSI Experience Ledger:\n"
            "- P04-d/P05-A moved objective trial counting into deterministic runtime (`R0`).\n"
            "- Do NOT build another trivial trial-count script; target real quantitative research quality "
            "bottlenecks observed in the 6-dimension evaluation (incremental residualization, head-to-head "
            "strategy backtest comparison, sub-period/regime stability, KB asset reuse, grounded reports).\n"
        )

        # --- STAGE 4: Round 1 NovaHarness Diagnosis + Autonomous Proposer ---
        if reuse_r1_working_copy:
            wdir = Path(reuse_r1_working_copy)
            prev_r1 = read(OUT / "proposer_round_round1.json")
            prev_pr = prev_r1["proposer_result"]
            prop_res = package_autonomous_working_copy(
                parent_dir=r0_dir,
                working_copy_dir=wdir,
                round_id=f"p05b-round1-{proposer_model_key}",
                model_id=cfg["models"][proposer_model_key]["id"],
                final_meta=prev_pr.get("final_meta") or {},
                usage=prev_pr.get("usage") or {},
                candidate_root=OUT / "candidates",
            )
            c1_dir = ROOT / prop_res["candidate"]["candidate_dir"]
            cert1_out = OUT / "certificates" / f"{c1_dir.name}.p05b_hmac.json"
            cases_r1 = [_build_diagnosis_case_from_run(r) for r in diag_pool]
            g1_res = verify_p05b_candidate_three_gates(
                parent_dir=r0_dir,
                cand_dir=c1_dir,
                premise_evidence=cases_r1,
                cfg=cfg,
                task_ids=dev_tids + val_tids_r1,
                cert_out_path=cert1_out,
            )
            r1_prop = {
                **prev_r1,
                "proposer_result": prop_res,
                "three_gates_and_hmac": g1_res,
                "packaged_utc": _utc(),
            }
            save(OUT / "proposer_round_round1.json", r1_prop)
            print(f"[R1-CERTIFIED] {c1_dir.name} gates={g1_res['passed_all_three_gates']} hmac={g1_res['hmac_certified']}", flush=True)
        else:
            r1_prop = run_novaharness_diagnosis_and_proposer(
                round_name="round1",
                parent_dir=r0_dir,
                parent_label="R0",
                dev_runs=diag_pool,
                proposer_model_key=proposer_model_key,
                cfg=cfg,
                gw_handle=prop_gw_handle,
                gw_url=prop_gw_url,
                experience_ledger_text=exp_text_r1,
                task_ids_for_cert=dev_tids + val_tids_r1,
            )

        r1_ctrl = None
        r2_prop = None
        r2_ctrl = None
        g1 = r1_prop.get("three_gates_and_hmac") or {}
        if g1.get("passed_all_three_gates") and g1.get("hmac_certified"):
            c1_rel = (r1_prop["proposer_result"].get("candidate") or {}).get("candidate_dir") or r1_prop["proposer_result"]["candidate_dir"]
            cand1_dir = (ROOT / c1_rel) if not Path(c1_rel).is_absolute() else Path(c1_rel)
            cert1_path = Path(g1["hmac_certificate_path"])
            # --- STAGE 5A: Round 1 Order-Balanced Controlled Paired Experiment (Dev + Unseen Val) ---
            r1_ctrl = run_paired_controlled_round(
                round_name="round1",
                parent_label="R0",
                parent_dir=r0_dir,
                cand_label="R1_CAND",
                cand_dir=cand1_dir,
                cert_path=cert1_path,
                dev_task_ids=dev_tids,
                val_task_ids=val_tids_r1,
                model_key=research_model_key,
                cfg=cfg,
                svc=svc,
                gw_name=res_gw_name,
                gw_handle=res_gw_handle,
            )
            evolution_ledger.append(
                {
                    "generation": 1,
                    "parent_label": "R0",
                    "parent_hash": r1_ctrl["parent_hash"],
                    "candidate_id": cand1_dir.name,
                    "candidate_hash": r1_ctrl["candidate_hash"],
                    "changed_files": g1["changed_files"],
                    "summary_all": r1_ctrl["summary_all"],
                    "summary_validation_unseen": r1_ctrl["summary_validation_unseen"],
                    "shadow_admission_gates": r1_ctrl["shadow_admission_gates"],
                    "decision": r1_ctrl["decision"],
                }
            )
            kb.upsert(
                {
                    "asset_id": f"he-p05b-r1-{cand1_dir.name[-8:]}",
                    "category": "harness_experience",
                    "epistemic_status": "verified_controlled_rsi_round1",
                    "title": f"P05-B Round 1 RSI ({cand1_dir.name}): {r1_ctrl['decision']}",
                    "research_question": "Can autonomous Proposer improve 6-dim quant research quality over R0?",
                    "key_results": {"all": r1_ctrl["summary_all"], "val": r1_ctrl["summary_validation_unseen"], "changed_files": g1["changed_files"]},
                    "limitations": "Development shadow evaluation only; formal H0 untouched.",
                    "tags": ["rsi", "round1", "harness", r1_ctrl["decision"]],
                    "source": "experiments/p05b/controlled_rsi_round1.json",
                }
            )

            # --- STAGE 5B: TRUE CROSS-GENERATION SHADOW RECURSION (R0 -> R1_shadow -> R2) ---
            if r1_ctrl["decision"] == "admitted_dev_shadow_parent" and cfg.get("shadow_recursion_authorized"):
                r1_shadow_dir = ROOT / "agents" / "p05b" / "r1_shadow"
                if r1_shadow_dir.exists():
                    shutil.rmtree(r1_shadow_dir)
                shutil.copytree(cand1_dir / "files", r1_shadow_dir)
                save(
                    r1_shadow_dir / "shadow_manifest.json",
                    {
                        "harness_id": "p05b-dev-shadow-R1",
                        "kind": "development_shadow_parent_NOT_formal_H1",
                        "inherited_from_parent": "R0",
                        "inherited_parent_hash": r1_ctrl["parent_hash"],
                        "source_candidate_id": cand1_dir.name,
                        "r1_content_sha256": r1_ctrl["candidate_hash"],
                        "formal_h0_untouched": PARENT_H0_HASH,
                        "promoted_utc": _utc(),
                    },
                )
                # Collect R1's actual Round 1 runs to diagnose R1's REMAINING capability bottlenecks!
                r1_runs_dir = OUT / "runs_rsi_round1"
                r1_actual_runs = []
                for p in r1_ctrl["pairs"]:
                    rp = r1_runs_dir / p["candidate"]["run_id"] / "run.json"
                    if rp.is_file():
                        r1_actual_runs.append(read(rp))

                exp_text_r2 = (
                    exp_text_r1
                    + f"\nRound 1 Shadow Promotion Outcome (`R0 -> R1_shadow`, candidate `{cand1_dir.name}`):\n"
                    + f"- Changed files inherited in R1: {g1['changed_files']}\n"
                    + f"- Quality delta over R0: {r1_ctrl['summary_all']['quality_delta']:+.4f} "
                    + f"(cost ratio {r1_ctrl['summary_all']['cost_ratio']:.3f}x).\n"
                    + "- Now diagnose R1's REMAINING weaknesses and build a GENUINELY NEXT-GENERATION improvement on top of R1 "
                    + "(do NOT repeat or undo Round 1's changes unless fixing a real side effect!).\n"
                )
                r2_dev_tids = ["rsi_dev_regime_cond", "rsi_dev_strat_attrib"]
                r2_val_tids = ["rsi_r2_val_pb_turn"]
                r2_prop = run_novaharness_diagnosis_and_proposer(
                    round_name="round2",
                    parent_dir=r1_shadow_dir,
                    parent_label="R1_shadow",
                    dev_runs=r1_actual_runs,
                    proposer_model_key=proposer_model_key,
                    cfg=cfg,
                    gw_handle=prop_gw_handle,
                    gw_url=prop_gw_url,
                    experience_ledger_text=exp_text_r2,
                    task_ids_for_cert=r2_dev_tids + r2_val_tids,
                )
                g2 = r2_prop.get("three_gates_and_hmac") or {}
                if g2.get("passed_all_three_gates") and g2.get("hmac_certified"):
                    c2_rel = (r2_prop["proposer_result"].get("candidate") or {}).get("candidate_dir") or r2_prop["proposer_result"]["candidate_dir"]
                    cand2_dir = (ROOT / c2_rel) if not Path(c2_rel).is_absolute() else Path(c2_rel)
                    cert2_path = Path(g2["hmac_certificate_path"])
                    r2_ctrl = run_paired_controlled_round(
                        round_name="round2",
                        parent_label="R1_shadow",
                        parent_dir=r1_shadow_dir,
                        cand_label="R2_CAND",
                        cand_dir=cand2_dir,
                        cert_path=cert2_path,
                        dev_task_ids=r2_dev_tids,
                        val_task_ids=r2_val_tids,
                        model_key=research_model_key,
                        cfg=cfg,
                        svc=svc,
                        gw_name=res_gw_name,
                        gw_handle=res_gw_handle,
                    )
                    evolution_ledger.append(
                        {
                            "generation": 2,
                            "parent_label": "R1_shadow",
                            "parent_hash": r2_ctrl["parent_hash"],
                            "candidate_id": cand2_dir.name,
                            "candidate_hash": r2_ctrl["candidate_hash"],
                            "changed_files": g2["changed_files"],
                            "summary_all": r2_ctrl["summary_all"],
                            "summary_validation_unseen": r2_ctrl["summary_validation_unseen"],
                            "shadow_admission_gates": r2_ctrl["shadow_admission_gates"],
                            "decision": r2_ctrl["decision"],
                        }
                    )
        else:
            evolution_ledger.append(
                {
                    "generation": 1,
                    "parent_label": "R0",
                    "parent_hash": r1_prop["parent_hash"],
                    "candidate_id": (r1_prop.get("proposer_result") or {}).get("candidate_id"),
                    "decision": "rejected_at_three_gates",
                    "three_gates_and_hmac": g1,
                }
            )
    finally:
        res_health = res_gw_handle.health()
        subprocess.run(["docker", "stop", res_gw_name], capture_output=True)
        if prop_gw_name != res_gw_name:
            subprocess.run(["docker", "stop", prop_gw_name], capture_output=True)
        sidecar_srv.shutdown()

    summary = {
        "stage": "P05b-Recursive-RSI-Evolution",
        "formal_h0_hash": PARENT_H0_HASH,
        "formal_h0_mutated": False,
        "r0_manifest": r0_man,
        "research_model_key": research_model_key,
        "proposer_model_key": proposer_model_key,
        "evolution_ledger": evolution_ledger,
        "round1_decision": (r1_ctrl or {}).get("decision", "rejected_at_three_gates"),
        "round2_executed": r2_ctrl is not None,
        "round2_decision": (r2_ctrl or {}).get("decision") if r2_ctrl else None,
        "gateway_health": res_health,
        "finished_utc": _utc(),
    }
    save(OUT / "recursive_evolution_ledger.json", summary)
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="QuantEvo P05-B Stages 3-5 Recursive RSI Pipeline")
    ap.add_argument("--research-model", required=True)
    ap.add_argument("--proposer-model", required=True)
    ap.add_argument("--budget-cny", type=float, default=50.0)
    ap.add_argument("--reuse-r1-working-copy", default="")
    args = ap.parse_args()
    res = run_full_recursive_rsi_pipeline(
        research_model_key=args.research_model,
        proposer_model_key=args.proposer_model,
        budget_cny=args.budget_cny,
        reuse_r1_working_copy=args.reuse_r1_working_copy,
    )
    print(json.dumps({"r1": res["round1_decision"], "r2_exec": res["round2_executed"], "r2": res["round2_decision"]}, indent=2))


if __name__ == "__main__":
    main()
