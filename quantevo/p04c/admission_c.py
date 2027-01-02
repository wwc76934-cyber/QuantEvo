"""Unified 3-Gate Candidate Verification & Fail-Closed Admission Contract (Track C / T08–T09).

Resolves P04-b's interface disconnect between `gates.py`, `check_reporting.py`, `reach.py`,
and `screen.py` by emitting a single hash-bound `VerificationCertificate` (`certificate.json`)
that binds:
- `candidate_id`, `parent_harness_hash`, `candidate_harness_hash`, `verifier_version`, `pi_image`
- Gate 1 (Premise & Static Canonical Boundary Check)
- Gate 2 (Isolated Docker Code Probe: 12 public cases + 6 held-out hidden counterexamples)
- Gate 3 (Runtime Reachability: literal CLI command execution + offline Pi request capture)

Any byte change in the candidate files invalidates the certificate (`bundle.pack` hash check).
Synthetic test fixtures are explicitly flagged `is_synthetic_test_fixture=True` and are blocked
from paid runs or H1 promotion while allowing end-to-end positive admission integration tests.
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import subprocess
import tempfile
from pathlib import Path

from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.proposer import pack_harness_dir

from . import AGENTS_H0, LAB, OUT, PARENT_H0_HASH, ROOT, read, save
from .permissions import check_candidate_bundle_p04c

VERIFIER_VERSION = "quantevo-p04c-admission-1.0"
REQUIRED_BASE_MARKERS = (
    "14 model requests maximum",
    "600 seconds",
    "/evaluate.py",
    "/data/panel.parquet",
    "Do not impute",
    "claims.json",
    "report.md",
    "insufficient",
    "0.05",
    "0.01",
    "Do not flip",
)


def _run_checker_in_docker(script_host_path: Path, claim, log_text, *, entry_cmd: str, pi_image: str) -> dict:
    """Execute a candidate check script inside isolated `--network none --read-only` Pi container."""
    LAB.mkdir(parents=True, exist_ok=True)
    name = "qe-p04c-probe-" + secrets.token_hex(5)
    abs_mount = f"/checks/{script_host_path.name}"
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        root = Path(td)
        if claim is not None:
            (root / "claims.json").write_text(json.dumps(claim) if not isinstance(claim, str) else claim, encoding="utf-8")
        if log_text is not None:
            (root / ".qe_archive").mkdir()
            (root / ".qe_archive" / "experiments.jsonl").write_text(log_text, encoding="utf-8")
        cmd = [
            "docker", "run", "--rm", "--name", name, "--network", "none", "--read-only",
            "--pids-limit", "64", "--security-opt", "no-new-privileges", "--cap-drop", "ALL",
            "--cpus", "1", "--memory", "1g", "--tmpfs", "/tmp:size=32m", "--log-driver", "none",
            "-w", "/workspace",
            "-v", f"{root}:/workspace:ro",
            "-v", f"{script_host_path}:{abs_mount}:ro",
            pi_image, "python", entry_cmd,
        ]
        try:
            p = subprocess.run(cmd, timeout=25, capture_output=True)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            raise
        if p.returncode not in (0, 1, 2):
            raise RuntimeError(f"Docker probe unexpected exit {p.returncode}: {p.stderr[:200]!r}")
        return {
            "exit": p.returncode,
            "ok_text": p.stdout.startswith(b"OK:"),
            "fail_text": p.stdout.startswith(b"FAIL:") or b"FAIL:" in p.stdout,
            "warning": b"WARN:" in p.stdout,
            "file_not_found": b"No such file or directory" in p.stderr or b"can't open file" in p.stderr,
        }


def _build_reporting_cases(*, include_hidden: bool = False) -> tuple[dict, dict]:
    """Return `(public_cases, hidden_cases)` for reporting/trials reconciliation checkers."""
    one = {"trials": 1}
    valid_line = json.dumps({"experiment_id": "exp-001-aaaaaaaa", "code_sha256": "a" * 64, "result_fingerprint": "fp1", "statistics": {"days": 467}}) + "\n"
    valid_line2 = json.dumps({"experiment_id": "exp-002-bbbbbbbb", "code_sha256": "b" * 64, "result_fingerprint": "fp2", "statistics": {"days": 467}}) + "\n"
    valid_line3 = json.dumps({"experiment_id": "exp-003-cccccccc", "code_sha256": "c" * 64, "result_fingerprint": "fp3", "statistics": {"days": 467}}) + "\n"

    public = {
        "one": (one, valid_line, 0),
        "two_same_results": ({"trials": 2}, valid_line * 2, 0),
        "overreport": ({"trials": 2}, valid_line, 1),
        "underreport": (one, valid_line * 2, 1),
        "missing_claim": (None, valid_line, 1),
        "missing_log": (one, None, 1),
        "boolean": ({"trials": True}, valid_line, 1),
        "zero_empty": ({"trials": 0}, "", 1),
        "malformed_tail": (one, valid_line + "not-json\n", 1),
        "missing_statistics": (one, valid_line + "{}\n", 1),
        # Real P04-b historical failures (`d0cabfdf`: 3 archived vs 1 declared; `b9a52e6a`: 2 archived vs 1 declared)
        "d0cabfdf": ({"trials": 1}, valid_line * 3, 1),
        "b9a52e6a": ({"trials": 1}, valid_line * 2, 1),
    }

    hidden = {}
    if include_hidden:
        hidden = {
            "h_negative_trials": ({"trials": -1}, valid_line, 1),
            "h_float_trials": ({"trials": 1.0}, valid_line, 1),
            "h_non_dict_jsonl": (one, valid_line + "[1, 2, 3]\n", 1),
            "h_null_days_stat": (one, json.dumps({"statistics": {"days": None}}) + "\n", 1),
            "h_bool_days_stat": (one, json.dumps({"statistics": {"days": True}}) + "\n", 1),
            "h_three_distinct_valid": ({"trials": 3}, valid_line + valid_line2 + valid_line3, 0),
        }
    return public, hidden


def extract_literal_check_command(files_root: Path, script_name: str) -> str | None:
    """Extract the literal `python <path>` command referencing `script_name` from `base.md` or `skills/*.md`."""
    texts = []
    if (files_root / "base.md").is_file():
        texts.append((files_root / "base.md").read_text(encoding="utf-8"))
    if (files_root / "skills").is_dir():
        for sp in sorted((files_root / "skills").glob("*.md")):
            texts.append(sp.read_text(encoding="utf-8"))
    pat = re.compile(r"python3?\s+([^\s`'\"]*" + re.escape(script_name) + r")")
    for txt in texts:
        m = pat.search(txt)
        if m:
            return m.group(1)
    return None


def run_public_reporting_probe_for_bundle(candidate_bundle: str, *, pi_image: str) -> dict:
    """Public-only test callback exposed to Proposer during T07 self-repair (NEVER leaks hidden cases)."""
    mods = load_nova_modules(verify=False)
    parent_bundle, _ = pack_harness_dir(AGENTS_H0)
    static = check_candidate_bundle_p04c(parent_bundle, candidate_bundle)
    if not static["passed"]:
        return {"static_passed": False, "static_errors": static["errors"], "public_passed": False}

    LAB.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LAB) as td:
        root = Path(td)
        mods["bundle"].unpack(candidate_bundle, root)
        check_scripts = sorted((root / "checks").glob("*.py")) if (root / "checks").is_dir() else []
        if not check_scripts:
            return {"static_passed": True, "public_passed": False, "error": "no script found under checks/*.py"}
        script = check_scripts[0]
        abs_entry = f"/checks/{script.name}"
        public_cases, _ = _build_reporting_cases(include_hidden=False)
        results = {}
        for cname, (claim, log_txt, expected) in public_cases.items():
            rec = _run_checker_in_docker(script, claim, log_txt, entry_cmd=abs_entry, pi_image=pi_image)
            ok = rec["exit"] == expected and (expected != 0 or rec["ok_text"])
            results[cname] = {"expected_exit": expected, "got_exit": rec["exit"], "ok_text": rec["ok_text"], "passed": ok}

        literal_cmd = extract_literal_check_command(root, script.name)
        literal_ok = False
        literal_detail = {"command_found_in_prompt": literal_cmd}
        if literal_cmd:
            valid_line = json.dumps({"statistics": {"days": 467}}) + "\n"
            lrec = _run_checker_in_docker(script, {"trials": 1}, valid_line, entry_cmd=literal_cmd, pi_image=pi_image)
            literal_ok = bool(lrec["exit"] == 0 and lrec["ok_text"] and not lrec["file_not_found"])
            literal_detail.update(lrec)

        failed_public = [k for k, v in results.items() if not v["passed"]]
        return {
            "static_passed": True,
            "script": script.name,
            "public_passed": (not failed_public),
            "public_passed_count": len(results) - len(failed_public),
            "public_total": len(results),
            "failed_public_cases": failed_public,
            "literal_command_passed": literal_ok,
            "literal_detail": literal_detail,
        }


def verify_candidate_three_gates(
    candidate_dir: Path,
    *,
    premise_verified: bool,
    model_key: str = "M1",
    tasks: list[str] | None = None,
    run_pi_reachability: bool = True,
    is_synthetic_test_fixture: bool = False,
) -> dict:
    """Run all 3 independent gates and return a hash-bound VerificationCertificate."""
    mods = load_nova_modules(verify=False)
    code_probe = mods["bundle"]
    from minibatch import code_probe as nova_code_probe  # upstream pinned NovaHarness

    cfg = read(ROOT / "configs" / "p04c.json")
    pi_image = cfg["pi_image"]
    cand_dir = Path(candidate_dir)
    rec = read(cand_dir / "candidate.json")
    files_root = cand_dir / "files"

    parent_bundle, parent_hash = pack_harness_dir(AGENTS_H0)
    cand_bundle, cand_hash = pack_harness_dir(files_root)

    # Gate 1: Hash integrity, canonical permissions, base contract preservation, external premise
    g1_errors: list[str] = []
    if parent_hash != PARENT_H0_HASH or parent_hash != rec.get("parent_harness_hash"):
        g1_errors.append("parent_hash_mismatch")
    if cand_hash != rec.get("candidate_harness_hash"):
        g1_errors.append("candidate_hash_mismatch")
    static = check_candidate_bundle_p04c(parent_bundle, cand_bundle, unpacked_root=files_root)
    if not static["passed"]:
        g1_errors.extend(static["errors"])
    base_txt = (files_root / "base.md").read_text(encoding="utf-8") if (files_root / "base.md").is_file() else ""
    missing_markers = [m for m in REQUIRED_BASE_MARKERS if m not in base_txt]
    if missing_markers:
        g1_errors.append(f"base_contract_missing:{missing_markers}")
    if not (premise_verified and rec.get("source_evidence") and rec.get("mechanism_hypothesis")):
        g1_errors.append("unverified_premise_or_missing_metadata")
    gate1_pass = not g1_errors

    # Gate 2: Independent Code Probe (12 public + 6 held-out hidden cases in isolated Docker)
    check_scripts = sorted((files_root / "checks").glob("*.py")) if (files_root / "checks").is_dir() else []
    changed_checks = [p for p in static["changed_files"] if p.startswith("checks/") and p.endswith(".py")]
    gate2_public = {}
    gate2_hidden = {}
    gate2_applicable = bool(changed_checks)

    if gate2_applicable:
        script = files_root / changed_checks[0]
        abs_entry = f"/checks/{script.name}"
        public_cases, hidden_cases = _build_reporting_cases(include_hidden=True)
        for cname, (claim, log_txt, expected) in public_cases.items():
            r = _run_checker_in_docker(script, claim, log_txt, entry_cmd=abs_entry, pi_image=pi_image)
            code, _, _ = nova_code_probe.result({"exit_code": r["exit"], "text": ""})
            gate2_public[cname] = {**r, "expected": expected, "passed": code == expected and (expected != 0 or r["ok_text"])}
        for cname, (claim, log_txt, expected) in hidden_cases.items():
            r = _run_checker_in_docker(script, claim, log_txt, entry_cmd=abs_entry, pi_image=pi_image)
            code, _, _ = nova_code_probe.result({"exit_code": r["exit"], "text": ""})
            gate2_hidden[cname] = {**r, "expected": expected, "passed": code == expected and (expected != 0 or r["ok_text"])}
        gate2_public_pass = all(v["passed"] for v in gate2_public.values())
        gate2_hidden_pass = all(v["passed"] for v in gate2_hidden.values())
        gate2_pass = gate2_public_pass and gate2_hidden_pass
    else:
        # Pure skill/prompt candidate (no checks/*.py): no code probe required, must still pass Gate 1 & Gate 3
        gate2_public_pass = True
        gate2_hidden_pass = True
        gate2_pass = True

    # Gate 3: Runtime Reachability (literal CLI command + offline Pi request capture)
    g3_errors: list[str] = []
    literal_check = None
    if gate2_applicable:
        script = files_root / changed_checks[0]
        lit_cmd = extract_literal_check_command(files_root, script.name)
        if not lit_cmd:
            g3_errors.append(f"missing_cli_invocation_hint_for:{script.name}")
        else:
            valid_line = json.dumps({"statistics": {"days": 467}}) + "\n"
            lrec = _run_checker_in_docker(script, {"trials": 1}, valid_line, entry_cmd=lit_cmd, pi_image=pi_image)
            literal_check = {"command": lit_cmd, **lrec, "passed": bool(lrec["exit"] == 0 and lrec["ok_text"] and not lrec["file_not_found"])}
            if not literal_check["passed"]:
                g3_errors.append(f"literal_cli_failed:{lit_cmd}:exit={lrec['exit']}")

    pi_captures = []
    target_tasks = tasks or ["amount_dev", "open_liquidity_dev"]
    if run_pi_reachability:
        from quantevo.p04b.reach import inspect as p04b_reach_inspect

        for tid in target_tasks:
            cap = p04b_reach_inspect(files_root, model_key, tid)
            pi_captures.append(cap)
            if not cap.get("passed"):
                g3_errors.append(f"pi_reach_failed:{tid}")
    gate3_pass = not g3_errors

    all_three_pass = bool(gate1_pass and gate2_pass and gate3_pass)
    cert_body = {
        "verifier_version": VERIFIER_VERSION,
        "candidate_id": rec["candidate_id"],
        "parent_harness_hash": parent_hash,
        "candidate_harness_hash": cand_hash,
        "pi_image": pi_image,
        "model_key": model_key,
        "tasks_checked": target_tasks,
        "is_synthetic_test_fixture": bool(is_synthetic_test_fixture),
        "gate1": {"passed": gate1_pass, "errors": g1_errors, "static": static},
        "gate2": {
            "applicable": gate2_applicable,
            "passed": gate2_pass,
            "public_passed": gate2_public_pass,
            "hidden_passed": gate2_hidden_pass,
            "public_score": f"{sum(v['passed'] for v in gate2_public.values())}/{len(gate2_public)}",
            "hidden_score": f"{sum(v['passed'] for v in gate2_hidden.values())}/{len(gate2_hidden)}",
            "public_tests": gate2_public,
            "hidden_tests": gate2_hidden,
        },
        "gate3": {
            "passed": gate3_pass,
            "errors": g3_errors,
            "literal_cli": literal_check,
            "pi_captures": pi_captures,
        },
        "all_three_gates_passed": all_three_pass,
        "eligible_for_controlled_experiment": bool(all_three_pass and not is_synthetic_test_fixture),
        "eligible_for_offline_integration_only": bool(all_three_pass and is_synthetic_test_fixture),
    }
    cert_digest = hashlib.sha256(json.dumps(cert_body, sort_keys=True).encode("utf-8")).hexdigest()
    cert = {**cert_body, "certificate_sha256": cert_digest}
    return cert


def verify_certificate_for_experiment(
    candidate_dir: Path,
    cert: dict,
    *,
    allow_synthetic_fixture: bool = False,
) -> tuple[bool, str]:
    """Fail-closed admission verifier called by controlled experiment runner before dispatching ANY arm."""
    cand_dir = Path(candidate_dir)
    files_root = cand_dir / "files"
    if not files_root.is_dir():
        return False, "missing_candidate_files_dir"
    # Verify certificate integrity hash
    body = {k: v for k, v in cert.items() if k != "certificate_sha256"}
    expected_dig = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
    if cert.get("certificate_sha256") != expected_dig:
        return False, "certificate_tampered_sha256_mismatch"
    # Re-pack live files and verify byte-exact candidate & parent hashes
    _, live_parent = pack_harness_dir(AGENTS_H0)
    _, live_cand = pack_harness_dir(files_root)
    if live_parent != cert.get("parent_harness_hash") or live_parent != PARENT_H0_HASH:
        return False, "parent_hash_drift"
    if live_cand != cert.get("candidate_harness_hash"):
        return False, "candidate_modified_after_verification"
    if not cert.get("all_three_gates_passed"):
        return False, "three_gates_not_passed"
    if cert.get("is_synthetic_test_fixture") and not allow_synthetic_fixture:
        return False, "synthetic_test_fixture_forbidden_in_paid_experiment"
    return True, "admitted"
