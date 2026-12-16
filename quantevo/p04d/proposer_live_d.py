"""Stage 2A (T08, T09, T10): Live NovaHarness Attribution + Completion-Consistency-Gated Proposer (`M1` vs `M2`).

Runs:
1. Automated NovaHarness diagnosis on the two real P04-c failures:
   - `p04-l1-blk1-open_liquidity_dev-open_liquidity_dev-CAND-ddc254e1` (budget-squeeze right at call 14 after trials_reconcile caught 4!=3)
   - `p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f` (`opposes` vs `insufficient` statistical verdict error on near-zero RankIC +0.00013, p=0.988)
2. Completion-consistency-gated Freeform Proposer starting from `be959e32` on BOTH `M1` (`GLM-5.3-Flash`) and `M2` (`GLM-5.3`):
   - Enforces `verify_proposer_completion_consistency`: if the model emits `final` claiming code edits without real `write_file`/`edit_file` or matching-hash `run_public_tests`, rejects premature `final` and allows one bounded continuation (up to remaining call budget) or honest non-code decline.
3. Three-gate verification + Control-Plane HMAC-SHA256 certification (`cert_hmac.py`).
"""
from __future__ import annotations

import json
import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from quantevo.p04 import AGENTS_H0, ROOT, digest, read, save
from quantevo.p04.attribution import run_automated_diagnosis
from quantevo.p04.gateway_server import GatewayTransport
from quantevo.p04.nova_bridge import ensure_nova_on_path, load_nova_modules
from quantevo.p04.proposer import pack_harness_dir
from quantevo.p04c.admission_c import (
    run_public_reporting_probe_for_bundle,
    verify_candidate_three_gates,
)
from quantevo.p04c.permissions import canonicalize_and_check_path, check_candidate_bundle_p04c
from quantevo.p04c.runner_c import build_model_gateway_cfg
from quantevo.secrets import load_llm_secret

from . import BE959E32_ID, LAB, OUT, PARENT_H0_HASH
from .cert_hmac import (
    CERT_VERIFIER_VERSION,
    load_or_create_control_cert_key,
    sign_candidate_certificate,
)
from .gateway_d import start_docker_gateway_d
from .proposer_d import LEGITIMATE_NON_CODE_OUTCOMES, verify_proposer_completion_consistency


def _add_line_numbers(text: str, start: int, count: int) -> str:
    lines = text.splitlines()
    lo = max(1, start)
    hi = min(len(lines), lo + count - 1)
    if lo > len(lines):
        return f"(EOF: file has {len(lines)} lines)"
    return "\n".join(f"{i:4d}: {lines[i - 1]}" for i in range(lo, hi + 1))


def _extract_json(text: str) -> dict | None:
    s = (text or "").strip()
    if s.startswith("```"):
        lines = s.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        s = "\n".join(lines).strip()
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else None
    except Exception:
        pass
    i = s.find("{")
    if i >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(s[i:])
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None
    return None


def _normalize_actions(raw_acts: list) -> list[dict]:
    out = []
    for a in raw_acts:
        if not isinstance(a, dict) or not a.get("tool"):
            continue
        tool = str(a["tool"])
        if isinstance(a.get("args"), dict):
            args = dict(a["args"])
        else:
            args = {k: v for k, v in a.items() if k != "tool"}
        out.append({"tool": tool, "args": args})
    return out


def _runtime_env_digest(cfg: dict) -> str:
    payload = {
        "pi_image": cfg["pi_image"],
        "gateway_image": cfg["gateway_image"],
        "sandbox_image": cfg["sandbox_image"],
        "nova_pin": cfg["nova_pin"],
    }
    import hashlib

    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _contract_digest(cfg: dict) -> str:
    import hashlib

    return hashlib.sha256(
        json.dumps({"stage": cfg["stage"], "parent_h0_hash": cfg["parent_h0_hash"], "tasks": sorted(cfg["tasks"].keys())}, sort_keys=True).encode("utf-8")
    ).hexdigest()


def run_gated_proposer_d(
    *,
    transport: GatewayTransport,
    model: str,
    round_id: str,
    objective: str,
    parent_harness_dir: Path,
    starting_files_dir: Path,
    diagnoses: list[dict],
    experience_text: str,
    out_dir: Path,
    candidate_root: Path,
    pi_image: str,
    rounds: int = 12,
    actions: int = 6,
    max_new_calls: int = 18,
    max_tokens: int = 4096,
) -> dict[str, Any]:
    """NovaHarness Freeform Proposer with T10 deterministic completion-consistency gate."""
    ensure_nova_on_path(verify=False)
    mods = load_nova_modules(verify=False)
    bundle_mod = mods["bundle"]
    work_mod = mods["freeform_proposer"]

    parent_bundle, parent_hash = pack_harness_dir(parent_harness_dir)
    start_bundle, start_hash = pack_harness_dir(starting_files_dir)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = out_dir / "working_copy"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    work = work_mod.Work(start_bundle, work_dir)

    tool_log: list[dict[str, Any]] = []
    public_test_records: list[dict[str, Any]] = []
    consistency_rejections: list[dict[str, Any]] = []

    def _check_static_now() -> dict:
        cur = work.source()
        return check_candidate_bundle_p04c(parent_bundle, cur)

    def _run_pub_tests() -> str:
        if len(public_test_records) >= 5:
            return "ERROR: public test run limit (5) reached."
        cur = work.source()
        _, cur_hash = pack_harness_dir(work_dir)
        res = run_public_reporting_probe_for_bundle(cur, pi_image=pi_image)
        passed = bool(res.get("passed"))
        public_test_records.append({"tested_bundle_hash": cur_hash, "passed": passed, "score": res.get("score")})
        return json.dumps({"tested_bundle_hash": cur_hash[:12], "passed": passed, "score": res.get("score"), "failed_cases": res.get("failed_cases", [])}, ensure_ascii=False)

    def _tool_dispatch(name: str, args: dict) -> str:
        args = args or {}
        ok = True
        try:
            if name == "list_files":
                res = work.listing()
            elif name == "read_file":
                p = str(args.get("path") or "")
                fp = work_dir / p
                if not fp.is_file():
                    ok = False
                    res = f"ERROR: file not found: {p}"
                else:
                    line = max(1, int(args.get("line", 1)))
                    n = max(1, min(300, int(args.get("n", 150))))
                    res = _add_line_numbers(fp.read_text(encoding="utf-8", errors="replace"), line, n)
            elif name == "write_file":
                p = str(args.get("path") or "")
                pok, _norm, preason = canonicalize_and_check_path(p)
                if not pok:
                    ok = False
                    res = f"REFUSED_BY_BOUNDARY_GUARD: {preason}"
                else:
                    res = work.write(p, str(args.get("content") or ""))
            elif name == "edit_file":
                p = str(args.get("path") or "")
                pok, _norm, preason = canonicalize_and_check_path(p)
                if not pok:
                    ok = False
                    res = f"REFUSED_BY_BOUNDARY_GUARD: {preason}"
                else:
                    res = work.edit(p, str(args.get("old") or ""), str(args.get("new") or ""))
            elif name == "check_candidate":
                res = json.dumps(_check_static_now(), ensure_ascii=False)
            elif name == "run_public_tests":
                res = _run_pub_tests()
            else:
                ok = False
                res = f"ERROR: unknown tool {name}"
        except Exception as exc:
            ok = False
            res = f"ERROR: {type(exc).__name__}: {exc}"
        tool_log.append({"tool": name, "path": args.get("path"), "ok": ok})
        return res

    contract_text = (
        "VERIFIED RUNTIME CONTRACT (exact Docker container behavior):\n"
        "- Agent working directory: `/workspace` (factor.py, claims.json, report.md, notes.md, .qe_archive/experiments.jsonl).\n"
        "- Immutable evaluation entrypoint: `python /evaluate.py --hypothesis ... --decision ...`.\n"
        "- Candidate `checks/<name>.py` mounted read-only at `/checks/<name>.py` (ABSOLUTE path!).\n"
        "- Candidate `skills/*.md` are automatically appended to `base.md` in sorted filename order.\n"
        "- Notice `skills/budget_awareness.md` and `skills/verdict_alignment.md` ARE permitted (canonical path allowlist).\n"
        "- STRICT COMPLETION-CONSISTENCY PROTOCOL (T10): If you return `{\"final\": ...}` proposing code/harness edits, "
        "the host controller WILL REJECT your submission unless (1) you actually called `write_file`/`edit_file`, "
        "(2) working_copy has a real non-whitespace diff, AND (3) you ran `run_public_tests` on the EXACT final bundle hash "
        "(so run `run_public_tests` AFTER your final edit!). If you judge no code edit is warranted, return "
        "`{\"final\": {\"outcome\": \"insufficient_evidence_declined\", \"reason\": \"...\"}}`.\n"
        "- Output STRICT JSON ONLY: either `{\"actions\": [{\"tool\": \"...\", \"args\": {...}}, ...]}` or `{\"final\": {...}}`.\n"
        "- Available tools: `list_files`, `read_file` (args: path, line, n), `write_file` (args: path, content), "
        "`edit_file` (args: path, old, new), `check_candidate`, `run_public_tests`."
    )

    prompt = (
        "You are a QUANTITATIVE RESEARCH HARNESS PROPOSER (QuantEvo P04-d + NovaHarness Freeform Work).\n\n"
        f"OBJECTIVE:\n{objective}\n\n"
        f"{contract_text}\n\n"
        f"DIAGNOSIS EVIDENCE:\n{json.dumps(diagnoses, ensure_ascii=False, indent=2)}\n\n"
        f"EXPERIENCE LEDGER & PRIOR CONTEXT:\n{experience_text}\n\n"
        "Working copy currently holds `be959e32` (which already passes 12/12 public + 6/6 hidden trials tests). "
        "Inspect files first, design focused targeted improvements (or decline honestly), apply edits via `write_file`/`edit_file`, "
        "verify with `check_candidate` AND `run_public_tests`, then submit `{\"final\": {...}}`."
    )

    # Completion-consistency-enforced loop via NovaHarness GatewayTransport (`transport.call`)
    calls_dir = out_dir / "agent_calls"
    calls_dir.mkdir(parents=True, exist_ok=True)
    history_blocks: list[str] = [prompt]
    usage_tot = {"calls": 0, "cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0, "seconds": 0.0}
    final_obj = None
    outcome = "budget_exhausted_incomplete"
    sys_msg = (
        "You are QuantEvo P04-d Freeform Harness Proposer. Respond with a SINGLE valid JSON object only: "
        "either {\"actions\": [{\"tool\": \"...\", \"args\": {...}}]} or {\"final\": {...}}."
    )

    for rnd in range(rounds):
        if usage_tot["calls"] >= max_new_calls:
            break
        rd_dir = calls_dir / f"round-{rnd:02d}"
        remaining = min(rounds - rnd, max_new_calls - usage_tot["calls"])
        budget_banner = (
            f"[PROPOSER BUDGET STATUS: round {rnd + 1}/{rounds}, {remaining} calls remaining. "
            "Batch multiple read/write/check actions in one `actions` list to conserve calls. "
            "Reserve your final 2 calls for `check_candidate` + `run_public_tests` + `final`.]"
        )
        cur_prompt = "\n\n---\n\n".join(history_blocks + [budget_banner])
        try:
            raw_txt = transport.call(
                model=model,
                system=sys_msg,
                prompt=cur_prompt,
                call_dir=rd_dir,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            usage_tot["error"] = f"{type(exc).__name__}: {exc}"
            break
        rec_p = rd_dir / "receipt.json"
        u = read(rec_p) if rec_p.is_file() else {}
        usage_tot["calls"] += 1
        usage_tot["prompt_tokens"] += int(u.get("prompt_tokens", 0))
        usage_tot["completion_tokens"] += int(u.get("completion_tokens", 0))
        usage_tot["cost"] = round(usage_tot["cost"] + float(u.get("cost", 0.0)), 6)
        usage_tot["seconds"] = round(usage_tot["seconds"] + float(u.get("seconds", 0.0)), 3)

        parsed = _extract_json(raw_txt)
        if not isinstance(parsed, dict):
            history_blocks.append(f"ASSISTANT (round {rnd}):\n{raw_txt[:2000]}")
            history_blocks.append("HOST ERROR: Output must be a single valid JSON object with either `actions` or `final`.")
            continue

        if "final" in parsed and isinstance(parsed["final"], dict):
            fdict = parsed["final"]
            declared_outcome = str(fdict.get("outcome") or "proposed")
            if declared_outcome in LEGITIMATE_NON_CODE_OUTCOMES:
                outcome = declared_outcome
                final_obj = fdict
                break

            _, live_hash = pack_harness_dir(work_dir)
            cons = verify_proposer_completion_consistency(
                outcome="proposed",
                starting_files_dir=starting_files_dir,
                final_files_dir=work_dir,
                tool_invocation_log=tool_log,
                final_candidate_hash=live_hash,
                public_test_runs=public_test_records,
                require_public_tests=True,
            )
            if not cons["consistent"]:
                consistency_rejections.append({"round": rnd, "violations": cons["violations"], "live_hash": live_hash[:12]})
                history_blocks.append(f"ASSISTANT (round {rnd}):\n{raw_txt[:2000]}")
                history_blocks.append(
                    f"HOST COMPLETION-CONSISTENCY GATE REJECTED YOUR `final`: {cons['violations']}.\n"
                    "You claimed a code/harness proposal, but the host verified your working copy either has no real "
                    "write/edit calls, no semantic diff, or has not passed `run_public_tests` on the exact final bundle hash.\n"
                    "Execute `write_file`/`edit_file`, then `check_candidate` AND `run_public_tests` AFTER your last edit, "
                    "and then submit `final` — OR return `{\"final\": {\"outcome\": \"insufficient_evidence_declined\", \"reason\": \"...\"}}`."
                )
                continue

            outcome = "proposed"
            final_obj = fdict
            break

        acts = _normalize_actions(parsed.get("actions") or [])[:actions]
        if not acts:
            history_blocks.append(f"ASSISTANT (round {rnd}):\n{raw_txt[:2000]}")
            history_blocks.append("HOST ERROR: No valid actions found. Use `{\"actions\": [{\"tool\": \"...\", \"args\": {...}}]}` or `{\"final\": {...}}`.")
            continue

        obs = []
        for a in acts:
            res = _tool_dispatch(a["tool"], a.get("args") or {})
            obs.append({"tool": a["tool"], "path": (a.get("args") or {}).get("path"), "result": res[:6000]})
        history_blocks.append(f"ASSISTANT (round {rnd}):\n{raw_txt[:2000]}")
        history_blocks.append(f"TOOL RESULTS (round {rnd}):\n" + json.dumps(obs, ensure_ascii=False))

    res_out: dict[str, Any] = {
        "round_id": round_id,
        "model": model,
        "outcome": outcome,
        "usage": usage_tot,
        "tool_log": tool_log,
        "public_test_records": public_test_records,
        "consistency_rejections": consistency_rejections,
        "candidate": None,
    }

    if outcome == "proposed" and final_obj is not None:
        cand_bundle, cand_hash = pack_harness_dir(work_dir)
        static = check_candidate_bundle_p04c(parent_bundle, cand_bundle)
        raw_cid = str(final_obj.get("candidate_id") or f"{round_id}-cand").strip()
        safe_cid = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in raw_cid)[:48]
        cid = f"{round_id}-{safe_cid}-{cand_hash[:8]}"
        cdir = Path(candidate_root) / cid
        if cdir.exists():
            shutil.rmtree(cdir)
        (cdir / "files").mkdir(parents=True, exist_ok=True)
        bundle_mod.unpack(cand_bundle, cdir / "files")
        (cdir / "harness.bundle").write_text(cand_bundle, encoding="utf-8")
        diff_txt = bundle_mod.diff(parent_bundle, cand_bundle)
        (cdir / "patch.diff").write_text(diff_txt, encoding="utf-8")
        cand_rec = {
            "round_id": round_id,
            "model": model,
            "candidate_id": cid,
            "title": str(final_obj.get("title") or cid),
            "target_failure_mode": str(final_obj.get("target_failure_mode") or ""),
            "source_evidence": final_obj.get("source_evidence") or [],
            "mechanism_hypothesis": str(final_obj.get("mechanism_hypothesis") or ""),
            "difference_from_prior_rounds": str(final_obj.get("difference_from_prior_rounds") or ""),
            "expected_metrics": final_obj.get("expected_metrics") or [],
            "potential_side_effects": final_obj.get("potential_side_effects") or [],
            "parent_harness_hash": parent_hash,
            "starting_bundle_hash": start_hash,
            "candidate_harness_hash": cand_hash,
            "changed_files": static.get("changed_files", []),
            "change_summary": static.get("change_summary", ""),
            "static_checks": static,
            "completion_consistency_verified": True,
            "consistency_rejections_before_pass": len(consistency_rejections),
            "generation_usage": usage_tot,
            "public_test_records": public_test_records,
            "candidate_dir": str(cdir.relative_to(ROOT)).replace("\\", "/"),
            "human_review_status": "pending_human_review",
        }
        save(cdir / "candidate.json", cand_rec)
        res_out["candidate"] = cand_rec
    elif final_obj is not None:
        res_out["non_code_final"] = final_obj

    save(out_dir / "proposer_result.json", res_out)
    return res_out


def run_stage2a_diagnosis_and_gated_proposer(*, budget_cny: float = 40.0, models: list[str] | None = None) -> dict:
    cfg = read(ROOT / "configs" / "p04d.json")
    secret_env = load_llm_secret()
    ledger_dir = LAB / "ledger"
    tickets_dir = LAB / "tickets"
    cert_key = load_or_create_control_cert_key()
    env_dig = _runtime_env_digest(cfg)
    ctr_dig = _contract_digest(cfg)

    # 1. Automated NovaHarness diagnosis (M1 GLM-5.3-Flash) on the two real P04-c failures (resume if already saved!)
    diag_summary_path = OUT / "diagnosis_summary.json"
    if diag_summary_path.is_file():
        diag_results = read(diag_summary_path).get("diagnoses") or []
        print(f"[DIAG-RESUMED] loaded {len(diag_results)} completed diagnoses from {diag_summary_path.name}", flush=True)
    else:
        diag_results = []
        gw_cfg_m1 = build_model_gateway_cfg(cfg, "M1", run_calls=24, run_cny=2.5, stage_cap_cny=budget_cny)
        gw_name, gw_handle = start_docker_gateway_d(
            gw_cfg_m1,
            gateway_image=cfg["gateway_image"],
            ledger_dir=ledger_dir,
            tickets_dir=tickets_dir,
            secret_env=secret_env,
            port=18100,
        )
        try:
            tok = "qe-" + secrets.token_hex(24)
            gw_handle.issue_grant(tok, run="p04d-diag-M1", task="diagnosis", block="diag", deadline=time.time() + 480, role="diagnosis")
            try:
                tr = GatewayTransport(gw_handle.gw_url, tok, timeout_s=140.0, stream=True)
                tr.rates = (cfg["models"]["M1"]["price_in"], cfg["models"]["M1"]["price_out"])
                h_bundle, _ = pack_harness_dir(ROOT / "experiments" / "p04c" / "candidates" / BE959E32_ID / "files")

                diag_targets = [
                    (
                        "p04d-diag-budget-ddc254e1",
                        "open_liquidity_dev",
                        "p04-l1-blk1-open_liquidity_dev-open_liquidity_dev-CAND-ddc254e1",
                        "p04-l1-blk0-open_liquidity_dev-open_liquidity_dev-CAND-6de19537",
                        "Candidate `be959e32` invoked /checks/trials_reconcile.py on call 14 and caught declared=4 != archived=3 (one earlier evaluate.py raised ValueError and was not archived), then hit the 14-call limit (`status=agent_limit`) before repairing claims.json.",
                    ),
                    (
                        "p04d-diag-verdict-7832046f",
                        "open_falsify_dev",
                        "p04-open-open_falsify_dev-open_falsify_dev-M1-7832046f",
                        "p04-l1-blk0-open_liquidity_dev-open_liquidity_dev-CAND-6de19537",
                        "Agent built clean leak-free OLS residualized liquidity instability factor (days=459, mean RankIC=+0.00013, NW t=+0.0147, p=0.98825), correctly concluded incremental predictability vanished, but wrote verdict='opposes' instead of protocol-defined 'insufficient' (since |mean|<0.01 and p>0.05; 'opposes' requires statistically significant opposite-sign evidence).",
                    ),
                ]
                for fid, tid, focal_id, contrast_id, obs in diag_targets:
                    d_res = run_automated_diagnosis(
                        transport=tr,
                        model=cfg["models"]["M1"]["id"],
                        failure_id=fid,
                        task_id=tid,
                        run_id=focal_id,
                        observed_failure=obs,
                        focal_run_dir=ROOT / "experiments" / "p04c" / "runs" / focal_id,
                        contrast_run_dir=ROOT / "experiments" / "p04c" / "runs" / contrast_id,
                        out_dir=OUT / "diagnosis" / fid,
                        harness_source=h_bundle,
                    )
                    diag_results.append(d_res)
                    print(f"[DIAG] {fid} cost={d_res.get('usage', {}).get('cost', 0):.4f} ok={bool(d_res.get('diagnosis'))}", flush=True)
            finally:
                gw_handle.revoke_grant(tok)
        finally:
            subprocess.run(["docker", "stop", gw_name], capture_output=True)

        save(diag_summary_path, {"diagnoses": diag_results})

    # 2. Completion-Consistency-Gated Proposer Comparison (`M1` Flash vs `M2` GLM-5.3)
    mkeys = models or ["M1", "M2"]
    start_dir = ROOT / "experiments" / "p04c" / "candidates" / BE959E32_ID / "files"
    experience_text = (
        "PRIOR VERIFIED CANDIDATE ALREADY LOADED: `be959e32` (`checks/trials_reconcile.py` + `base.md`).\n"
        "- `be959e32` passed 12/12 public + 6/6 hidden trials tests and triggered 8/8 (100%) in live Flash experiments.\n"
        "- On Level 2 unseen validation tasks it scored 4/4 (100%) vs H0 2/4 (50%) at 0.674x cost.\n"
        "- HOWEVER, on Level 1 (`blk1-open_liquidity_dev`, `ddc254e1`), the agent spent 13 calls iterating on 4 factors "
        "and only called `python /checks/trials_reconcile.py` on call 14 — it caught `4 != 3` but immediately hit the "
        "14-call cap (`agent_limit`) before it could fix `claims.json`!\n"
        "- SECOND REAL FAILURE (`open_falsify_dev`, `7832046f`): Agent got `mean=+0.00013, t10=+0.0147, p=0.988` "
        "(zero effect) and labeled `verdict='opposes'` instead of `'insufficient'`. The frozen verdict rule is:\n"
        "  * Require days >= 100, |mean| >= 0.01, and two-sided normal p <= 0.05 (|t10| >= 1.96) for directional evidence.\n"
        "  * If directional evidence matches assigned `direction` (+1 -> mean > 0; -1 -> mean < 0): verdict = 'supports'.\n"
        "  * If directional evidence is statistically significant in the OPPOSITE sign of `direction`: verdict = 'opposes'.\n"
        "  * Otherwise (|mean| < 0.01 OR p > 0.05 OR days < 100): verdict = 'insufficient' (NEVER 'opposes' for a null/zero result!).\n"
        "- CRITICAL: Keep ALL existing 12/12 public + 6/6 hidden `checks/trials_reconcile.py` strictness intact! "
        "You may add a concise `skills/budget_and_verdict.md` (auto-appended to base.md!) and/or an optional helper check "
        "such as `checks/verdict_check.py` (invoked via absolute path `python /checks/verdict_check.py`), AND instruct "
        "reserving the final 2 model requests (e.g. by call 11 of 14) to write claims.json + run `/checks/trials_reconcile.py` "
        "(and verdict check if added) so there is always headroom to fix any mismatch before the call limit!"
    )
    objective = (
        "Build on `be959e32` (loaded in your working copy) to address BOTH verified P04-c failures: "
        "(1) budget-squeeze late checking (`ddc254e1`, where `/checks/trials_reconcile.py` caught a mismatch on call 14 with 0 calls left to fix it), "
        "and (2) statistical verdict misclassification (`7832046f`, labeling null/insignificant RankIC=+0.00013 as `opposes` instead of `insufficient`). "
        "Preserve 100% compatibility with `checks/trials_reconcile.py` (all 12 public tests must pass!). "
        "Remember: under the T10 completion-consistency gate, you MUST actually execute `write_file`/`edit_file` AND run `run_public_tests` "
        "AFTER your last edit before returning `final`."
    )

    prop_results: dict[str, Any] = {}
    for idx, mk in enumerate(mkeys):
        m_info = cfg["models"][mk]
        run_cny = 6.0 if mk == "M2" else 2.5
        gw_cfg = build_model_gateway_cfg(cfg, mk, run_calls=22, run_cny=run_cny, stage_cap_cny=budget_cny)
        gwn, gwh = start_docker_gateway_d(
            gw_cfg,
            gateway_image=cfg["gateway_image"],
            ledger_dir=ledger_dir,
            tickets_dir=tickets_dir,
            secret_env=secret_env,
            port=18101 + idx,
        )
        try:
            tok = "qe-" + secrets.token_hex(24)
            gwh.issue_grant(tok, run=f"p04d-prop-{mk}", task="proposer_d", block=f"prop-{mk}", deadline=time.time() + 600, role="proposer")
            try:
                tr = GatewayTransport(gwh.gw_url, tok, timeout_s=140.0, stream=True)
                tr.rates = (m_info["price_in"], m_info["price_out"])
                prop = run_gated_proposer_d(
                    transport=tr,
                    model=m_info["id"],
                    round_id=f"p04d-{mk}",
                    objective=objective,
                    parent_harness_dir=AGENTS_H0,
                    starting_files_dir=start_dir,
                    diagnoses=[d.get("diagnosis") or d for d in diag_results],
                    experience_text=experience_text,
                    out_dir=OUT / "proposer" / mk,
                    candidate_root=OUT / "candidates",
                    pi_image=cfg["pi_image"],
                    rounds=cfg["proposer_budget"]["rounds"],
                    actions=cfg["proposer_budget"]["actions_per_round"],
                    max_new_calls=cfg["proposer_budget"]["max_new_calls"],
                    max_tokens=m_info["visible_output_cap"],
                )
            finally:
                gwh.revoke_grant(tok)

            signed_cert = None
            if prop.get("outcome") == "proposed" and prop.get("candidate"):
                cdir = ROOT / prop["candidate"]["candidate_dir"]
                raw_cert = verify_candidate_three_gates(
                    cdir,
                    premise_verified=True,
                    model_key="M1",
                    tasks=["amount_dev", "open_liquidity_dev"],
                    run_pi_reachability=True,
                    is_synthetic_test_fixture=False,
                )
                signed_cert = sign_candidate_certificate(
                    raw_cert,
                    secret_key=cert_key,
                    runtime_env_digest=env_dig,
                    data_task_contract_hash=ctr_dig,
                    verifier_version=CERT_VERIFIER_VERSION,
                )
                save(OUT / "certificates" / f"{prop['candidate']['candidate_id']}.json", signed_cert)
                print(
                    f"[PROP-{mk}] {prop['candidate']['candidate_id']} | rej={len(prop['consistency_rejections'])} "
                    f"G1={signed_cert['gate1']['passed']} G2={signed_cert['gate2']['public_score']}/{signed_cert['gate2']['hidden_score']} "
                    f"G3={signed_cert['gate3']['passed']} eligible={signed_cert['eligible_for_controlled_experiment']} cost={prop['usage']['cost']:.4f}",
                    flush=True,
                )
            else:
                print(f"[PROP-{mk}] outcome={prop.get('outcome')} rej={len(prop['consistency_rejections'])} cost={prop['usage']['cost']:.4f}", flush=True)

            prop_results[mk] = {"model": m_info["id"], "proposer": prop, "signed_certificate": signed_cert, "gateway_health": gwh.health()}
        finally:
            subprocess.run(["docker", "stop", gwn], capture_output=True)

    # Also HMAC-sign `be959e32` under P04-d control-plane certificate so it is certified on equal footing!
    be_dir = ROOT / "experiments" / "p04c" / "candidates" / BE959E32_ID
    be_raw_cert = read(ROOT / "experiments" / "p04c" / "certificates" / f"{BE959E32_ID}.json")
    be_signed = sign_candidate_certificate(
        be_raw_cert,
        secret_key=cert_key,
        runtime_env_digest=env_dig,
        data_task_contract_hash=ctr_dig,
        verifier_version=CERT_VERIFIER_VERSION,
    )
    save(OUT / "certificates" / f"{BE959E32_ID}.p04d_signed.json", be_signed)

    summary = {"diagnoses": diag_results, "proposers": prop_results, "be959e32_signed_cert_eligible": be_signed["eligible_for_controlled_experiment"]}
    save(OUT / "stage2a_diagnosis_proposer.json", summary)
    return summary


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="M1,M2")
    ap.add_argument("--rounds", type=int, default=18)
    ap.add_argument("--tag", default="")
    args = ap.parse_args()
    mkeys = [x.strip() for x in args.models.split(",") if x.strip()]
    if args.tag:
        # Targeted single-model budget-aware Proposer run (e.g. M1-r2)
        cfg = read(ROOT / "configs" / "p04d.json")
        secret_env = load_llm_secret()
        diag_results = read(OUT / "diagnosis_summary.json")["diagnoses"]
        start_dir = ROOT / "experiments" / "p04c" / "candidates" / BE959E32_ID / "files"
        cert_key = load_or_create_control_cert_key()
        mk = mkeys[0]
        m_info = cfg["models"][mk]
        gw_cfg = build_model_gateway_cfg(cfg, mk, run_calls=22, run_cny=2.5, stage_cap_cny=40.0)
        gwn, gwh = start_docker_gateway_d(
            gw_cfg,
            gateway_image=cfg["gateway_image"],
            ledger_dir=LAB / "ledger",
            tickets_dir=LAB / "tickets",
            secret_env=secret_env,
            port=18105,
        )
        try:
            tok = "qe-" + secrets.token_hex(24)
            gwh.issue_grant(tok, run=f"p04d-prop-{args.tag}", task="proposer_d", block=f"prop-{args.tag}", deadline=time.time() + 600, role="proposer")
            try:
                tr = GatewayTransport(gwh.gw_url, tok, timeout_s=140.0, stream=True)
                tr.rates = (m_info["price_in"], m_info["price_out"])
                exp_txt = (
                    "PRIOR VERIFIED CANDIDATE LOADED: `be959e32` (`checks/trials_reconcile.py` + `base.md`, 12/12 public + 6/6 hidden).\n"
                    "TARGET FAILURES:\n"
                    "1) `ddc254e1`: agent spent 13/14 calls iterating, ran `/checks/trials_reconcile.py` on call 14, caught 4!=3, hit 14-call cap before fixing `claims.json`.\n"
                    "2) `7832046f`: agent got mean=+0.00013, t10=+0.0147, p=0.988 (null) and wrote verdict='opposes' instead of 'insufficient'.\n"
                    "   Frozen rule: require days>=100, |mean|>=0.01, p<=0.05 (|t10|>=1.96) for directional supports/opposes; otherwise ALWAYS insufficient.\n"
                    "Batch multiple actions per round! Keep `checks/trials_reconcile.py` intact, add `skills/budget_and_verdict.md` (and/or `checks/verdict_check.py`), "
                    "update `base.md`, run `check_candidate` + `run_public_tests` AFTER your last edit, then return `final` JSON."
                )
                obj_txt = (
                    "Extend `be959e32` to solve BOTH (1) budget-squeeze late checking (reserve final 2 model calls for claims.json + /checks/trials_reconcile.py + fix) "
                    "and (2) statistical verdict misclassification (supports/opposes/insufficient strictly by days>=100, |mean|>=0.01, p<=0.05). "
                    "Batch actions to finish cleanly within 18 rounds and pass `run_public_tests` before `final`."
                )
                prop = run_gated_proposer_d(
                    transport=tr,
                    model=m_info["id"],
                    round_id=f"p04d-{args.tag}",
                    objective=obj_txt,
                    parent_harness_dir=AGENTS_H0,
                    starting_files_dir=start_dir,
                    diagnoses=[d.get("diagnosis") or d for d in diag_results],
                    experience_text=exp_txt,
                    out_dir=OUT / "proposer" / args.tag,
                    candidate_root=OUT / "candidates",
                    pi_image=cfg["pi_image"],
                    rounds=args.rounds,
                    actions=6,
                    max_new_calls=args.rounds,
                    max_tokens=m_info["visible_output_cap"],
                )
            finally:
                gwh.revoke_grant(tok)
            signed_cert = None
            if prop.get("outcome") == "proposed" and prop.get("candidate"):
                cdir = ROOT / prop["candidate"]["candidate_dir"]
                raw_cert = verify_candidate_three_gates(
                    cdir,
                    premise_verified=True,
                    model_key="M1",
                    tasks=["amount_dev", "open_liquidity_dev"],
                    run_pi_reachability=True,
                    is_synthetic_test_fixture=False,
                )
                signed_cert = sign_candidate_certificate(
                    raw_cert,
                    secret_key=cert_key,
                    runtime_env_digest=_runtime_env_digest(cfg),
                    data_task_contract_hash=_contract_digest(cfg),
                    verifier_version=CERT_VERIFIER_VERSION,
                )
                save(OUT / "certificates" / (prop["candidate"]["candidate_id"] + ".json"), signed_cert)
                print(
                    f"[ARM_C] {prop['candidate']['candidate_id']} G1={signed_cert['gate1']['passed']} "
                    f"G2={signed_cert['gate2']['public_score']}/{signed_cert['gate2']['hidden_score']} "
                    f"G3={signed_cert['gate3']['passed']} eligible={signed_cert['eligible_for_controlled_experiment']} "
                    f"cost={prop['usage']['cost']:.4f}",
                    flush=True,
                )
            else:
                print(f"[ARM_C] outcome={prop.get('outcome')} rej={prop['consistency_rejections']} cost={prop['usage']['cost']:.4f}", flush=True)
            s2a = read(OUT / "stage2a_diagnosis_proposer.json")
            s2a["proposers"][args.tag] = {"model": m_info["id"], "proposer": prop, "signed_certificate": signed_cert, "gateway_health": gwh.health()}
            save(OUT / "stage2a_diagnosis_proposer.json", s2a)
        finally:
            subprocess.run(["docker", "stop", gwn], capture_output=True)
    else:
        run_stage2a_diagnosis_and_gated_proposer(models=mkeys)
