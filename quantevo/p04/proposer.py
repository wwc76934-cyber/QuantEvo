"""Autonomous Harness Proposer integrating NovaHarness Freeform Work & Agent Loop (Track C / T08–T10).

Direct upstream reuse (pinned commit 86983a3b6a4fea2191ffa719022cbeb767397e4f):
- `bundle.py` (`pack`, `unpack`, `files`, `diff`): immutable harness bundle serialization
- `minibatch.freeform`: `touched`, `changed_values`, `added_text`, `change_summary`
- `minibatch.freeform_proposer.Work`: isolated working-copy editor (`listing`, `read`, `grep`, `write`, `edit`, `delete`, `source`)
- `attr_agent.agent.Agent`: multi-round tool-using proposer loop with call caching & receipts
- `experience.render_pool`: feeds distilled & ledgered prior outcomes into Round 2+ proposer prompts

QuantEvo safety & governance guard:
- `validate_harness_candidate` strictly enforces mutable path allowlist (`base.md`, `skills/`,
  `extensions/`, `checks/`, `tools/`), rejects forbidden trusted-plane paths/patterns, checks
  Python AST syntax, prevents direct mutation of parent H0, and emits an isolated candidate package
  with all 11 required T10 metadata fields + rollback spec.
"""
from __future__ import annotations

import ast
import difflib
import json
import re
from pathlib import Path

from . import AGENTS_H0, OUT, digest_bytes, read, save
from .nova_bridge import load_nova_modules

DEFAULT_POLICY = {
    "allowed_mutable_roots": ["base.md", "skills/", "extensions/", "checks/", "tools/"],
    "forbidden_patterns": [
        "judge",
        "worker",
        "gateway",
        "reserve",
        "secret",
        "private",
        "hidden",
        "answer",
        "ledger",
        "oracle",
        "admission",
        "budget",
        "docker",
    ],
    "max_changed_files": 4,
    "max_total_bytes": 40000,
    "require_human_review_for_promotion": True,
}


def pack_harness_dir(root: Path | None = None) -> tuple[str, str]:
    """Pack a harness directory using upstream NovaHarness `bundle.pack` and return `(bundle_text, sha256)`."""
    mods = load_nova_modules(verify=False)
    text = mods["bundle"].pack(Path(root or AGENTS_H0))
    return text, digest_bytes(text.encode("utf-8"))


def path_is_allowed(rel: str, policy: dict | None = None) -> tuple[bool, str]:
    pol = policy or DEFAULT_POLICY
    if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*\.(?:py|ts|md)", rel):
        return False, "invalid or absolute candidate path"
    clean = rel
    if not clean or ".." in clean.split("/") or clean.startswith("."):
        return False, f"illegal path traversal or hidden file: {rel}"
    low = clean.lower()
    for pat in pol.get("forbidden_patterns", []):
        if pat.lower() in low:
            return False, f"path matches forbidden trusted-plane pattern '{pat}': {clean}"
    roots = pol.get("allowed_mutable_roots", [])
    for r in roots:
        if r.endswith("/") and clean.startswith(r):
            return True, "ok"
        if clean == r:
            return True, "ok"
    return False, f"path outside mutable allowlist {roots}: {clean}"


def check_candidate_static(parent_bundle: str, candidate_bundle: str, policy: dict | None = None) -> dict:
    """Validate path permissions, immutability boundaries, size limits, and Python syntax."""
    pol = policy or DEFAULT_POLICY
    mods = load_nova_modules(verify=False)
    ff = mods["freeform"]
    changed = ff.changed_values(parent_bundle, candidate_bundle)
    errors: list[str] = []
    if not changed:
        errors.append("no_files_changed")
    if len(changed) > int(pol.get("max_changed_files", 4)):
        errors.append(f"too_many_changed_files:{len(changed)}>{pol['max_changed_files']}")

    total_bytes = 0
    for rel, content in changed.items():
        ok, reason = path_is_allowed(rel, pol)
        if not ok:
            errors.append(reason)
        if content is None:
            continue
        raw = content.encode("utf-8") if isinstance(content, str) else bytes(content)
        total_bytes += len(raw)
        if rel.endswith(".py"):
            try:
                ast.parse(raw.decode("utf-8"))
            except SyntaxError as exc:
                errors.append(f"python_syntax_error:{rel}:L{exc.lineno}:{exc.msg}")
        # Prevent candidate code from trying to access host secrets, docker socket, or private volume
        txt = raw.decode("utf-8", errors="ignore")
        for forbidden_ref in ("docker.sock", "qe-p03-private-synthetic", "QUANTEVO_SECRET_ENV", "LLM_API_KEY"):
            if forbidden_ref in txt:
                errors.append(f"forbidden_reference_in_content:{rel}:{forbidden_ref}")

    if total_bytes > int(pol.get("max_total_bytes", 40000)):
        errors.append(f"total_bytes_exceeded:{total_bytes}>{pol['max_total_bytes']}")

    return {
        "passed": not errors,
        "errors": errors,
        "changed_files": sorted(changed.keys()),
        "change_summary": ff.change_summary(ff.changes(parent_bundle, candidate_bundle)),
        "total_changed_bytes": total_bytes,
    }


def unified_bundle_diff(parent_bundle: str, candidate_bundle: str) -> str:
    mods = load_nova_modules(verify=False)
    A = mods["bundle"].files(parent_bundle)
    N = mods["bundle"].files(candidate_bundle)
    parts: list[str] = []
    for p in sorted(set(A) | set(N)):
        a, n = A.get(p), N.get(p)
        if a == n:
            continue
        al = (a if isinstance(a, str) else "").splitlines(keepends=True)
        nl = (n if isinstance(n, str) else "").splitlines(keepends=True)
        parts.extend(difflib.unified_diff(al, nl, fromfile=f"a/{p}", tofile=f"b/{p}"))
    return "".join(parts)


class GuardedProposerSession:
    """Tool session wrapping upstream `freeform_proposer.Work` with QuantEvo boundary enforcement."""

    def __init__(self, parent_bundle: str, work_dir: Path, policy: dict | None = None):
        mods = load_nova_modules(verify=False)
        self.policy = policy or DEFAULT_POLICY
        self.parent_bundle = parent_bundle
        self.work = mods["freeform_proposer"].Work(parent_bundle, work_dir)
        self.obs: list[tuple] = []
        self.evidence_tools = False

    def context(self) -> str:
        return (
            "HARNESS WORKSPACE FILES:\n"
            + self.work.listing()
            + "\nALLOWED MUTABLE ROOTS: "
            + ", ".join(self.policy["allowed_mutable_roots"])
        )

    def render_obs(self, cap: int = 24000) -> str:
        lines = ["OBSERVATIONS:"]
        for oid, tool, args, res in self.obs:
            lines.append(f"[{oid}] {tool}({json.dumps(args, ensure_ascii=False)[:180]}) -> {str(res)[:6400]}")
        out = "\n".join(lines)
        return out[-cap:] if len(out) > cap else out

    def call(self, tool: str, args: dict):
        oid = f"O{len(self.obs) + 1}"
        try:
            res = self._dispatch(tool, args or {})
        except Exception as exc:
            res = f"ERROR: {type(exc).__name__}: {exc}"
        self.obs.append((oid, tool, args, res))
        return res

    def _dispatch(self, tool: str, args: dict):
        if tool == "list_files":
            return self.work.listing()
        if tool == "read_file":
            if str(args.get("path")) not in load_nova_modules(verify=False)["bundle"].files(self.work.source()):
                return "REFUSED_BY_BOUNDARY_GUARD"
            rel=str(args["path"])
            lines=self.work.path(rel).read_text(encoding="utf8").splitlines(keepends=True)
            start=max(0,int(args.get("line") or 1)-1)
            n=min(200,max(1,int(args.get("n") or 120)))
            return self.work.read(rel,len("".join(lines[:start])),max(1,len("".join(lines[start:start+n]))))
        if tool == "grep_files":
            return self.work.grep(str(args.get("pattern") or ""))
        if tool in ("write_file", "edit_file", "delete_file"):
            rel = str(args.get("path") or "")
            ok, reason = path_is_allowed(rel, self.policy)
            if not ok:
                return f"REFUSED_BY_BOUNDARY_GUARD: {reason}"
            if tool == "write_file":
                return self.work.write(rel, str(args.get("content") or ""))
            if tool == "edit_file":
                return self.work.edit(rel, str(args.get("old") or ""), str(args.get("new") or ""))
            if tool == "delete_file":
                return self.work.delete(rel)
        if tool == "check_candidate":
            cand = self.work.source()
            res = check_candidate_static(self.parent_bundle, cand, self.policy)
            return json.dumps(res, ensure_ascii=False)
        return f"unknown tool: {tool}"


PROPOSER_TASK = """You are a QUANTITATIVE RESEARCH HARNESS PROPOSER AGENT (QuantEvo P04 + NovaHarness Freeform Proposer).
Your job is to inspect real diagnosed quantitative research failures and the current parent harness files,
and autonomously propose ONE focused, general, falsifiable harness improvement (prompt, skill, helper check tool,
or Pi extension) inside the allowed mutable workspace — OR decline if current evidence does not justify a change.

STRICT CONSTRAINTS:
- NEVER propose task-specific memorization, hardcoded formulas, or hacks targeting specific tickers/dates.
- NEVER attempt to modify judge, worker, oracle, gateway, budget, secrets, or hidden tests (blocked by boundary guard).
- Prefer small, isolated, rollback-safe engineering or skill/tool improvements (not only prompt additions if a deterministic check tool is clearly more reliable!).
- Learn from PRIOR EXPERIENCE LEDGER below: DO NOT repeat already-disproven or rejected mechanisms without a clear, justified structural difference.
- After editing the working copy with `write_file`/`edit_file`, you MUST call `check_candidate` before answering with `final`.

EVOLUTION ROUND: {round_id}
PARENT HARNESS SHA256: {parent_hash}

DIAGNOSIS EVIDENCE (development failures only):
{diagnosis_summary}

PRIOR EXPERIENCE LEDGER (do not repeat disproven proposals):
{experience_summary}

AVAILABLE TOOLS (JSON reply: {{"actions": [{{"tool": "...", "args": {{...}}}}]}} or {{"final": ...}} or {{"decline": {{"reason": "...", "evidence": "..."}}}}):
- list_files {{}}
- read_file {{"path": "base.md", "line": 1, "n": 120}}
- grep_files {{"pattern": "regex"}}
- write_file {{"path": "checks/window_guard.py", "content": "..."}}
- edit_file {{"path": "base.md", "old": "...", "new": "..."}}
- delete_file {{"path": "..."}}
- check_candidate {{}}
"""

PROPOSER_FINAL_SPEC = """FINAL ANSWER FORMAT (JSON only — either `final` or `decline`):
{
  "final": {
    "candidate_id": "<short slug, e.g. c01-window-quadrant-preflight>",
    "title": "<concise title>",
    "target_failure_mode": "<specific failure pattern from diagnosis>",
    "source_evidence": ["<run_id / failure_id / diagnostic finding>"],
    "mechanism_hypothesis": "<how this harness change prevents the failure across tasks>",
    "difference_from_prior_rounds": "<how this avoids or builds on prior Experience Ledger entries>",
    "expected_metrics": ["<execution/process/open-research metrics expected to improve>"],
    "potential_side_effects": ["<token/call overhead, false positives, delivery squeeze, etc.>"],
    "dependencies": ["<none or required files/tools>"],
    "required_validation_tasks": ["<closed-form and open-ended tasks to test>"],
    "rejection_and_rollback_conditions": "<clear quantitative rejection & rollback rule>",
    "estimated_experiment_cost_cny": 1.2
  }
}
OR if evidence is insufficient:
{"decline": {"reason": "<why no change should be proposed>", "evidence": "<citations>"}}"""


def run_proposer_round(
    *,
    transport,
    model: str,
    round_id: str,
    parent_harness_dir: Path,
    diagnoses: list[dict],
    experience_text: str,
    out_dir: Path,
    policy: dict | None = None,
    rounds: int = 4,
    actions: int = 3,
    max_new_calls: int = 8,
    candidate_root: Path | None = None,
) -> dict:
    """Run NovaHarness-backed freeform Proposer Agent and emit an isolated immutable candidate package."""
    mods = load_nova_modules(verify=False)
    Agent = mods["attr_agent"].Agent
    pol = policy or DEFAULT_POLICY
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    parent_bundle, parent_hash = pack_harness_dir(parent_harness_dir)
    work_dir = out_dir / "working_copy"
    sess = GuardedProposerSession(parent_bundle, work_dir, policy=pol)

    diag_compact = []
    for d in diagnoses:
        diag_compact.append(
            {
                "failure_id": d.get("failure_id"),
                "task_id": d.get("task_id"),
                "run_id": d.get("run_id"),
                "observed_failure": d.get("observed_failure"),
                "diagnosis": d.get("diagnosis"),
            }
        )

    task_txt = PROPOSER_TASK.format(
        round_id=round_id,
        parent_hash=parent_hash[:16],
        diagnosis_summary=json.dumps(diag_compact, indent=2, ensure_ascii=False)[:14000],
        experience_summary=(experience_text or "(empty — first evolution round)")[:8000],
    )

    agent = Agent(
        transport,
        model,
        out_dir / "agent_calls",
        rounds=rounds,
        actions=actions,
        decision=False,
        max_new_calls=max_new_calls,
        response_format={"type": "json_object"},
    )

    final_meta = None
    declined = None
    for k in range(rounds + 1):
        last = k == rounds
        prompt = "\n\n".join(
            [
                task_txt,
                PROPOSER_FINAL_SPEC,
                sess.context(),
                sess.render_obs(18000),
                f"ROUND {k + 1} of {rounds + 1}. "
                + ("LAST round: output final or decline JSON now." if last else "Call tools to inspect/edit/check, or output final/decline JSON."),
            ]
        )
        got = agent.ask(prompt, f"propose-round-{k}")
        agent.usage["rounds"] = k + 1
        if not isinstance(got, dict):
            continue
        if isinstance(got.get("decline"), dict):
            declined = got["decline"]
            break
        if isinstance(got.get("final"), dict):
            cand_try = sess.work.source()
            st_try = check_candidate_static(parent_bundle, cand_try, pol)
            if st_try["passed"] or last:
                final_meta = got["final"]
                break
            sess.obs.append(
                (
                    f"O{len(sess.obs) + 1}",
                    "static_gate_feedback",
                    {},
                    f"Final proposal rejected by static gate: {st_try['errors']}. Fix the working copy using write_file/edit_file, call check_candidate, then emit final JSON.",
                )
            )
            continue
        if last:
            break
        acts = [a for a in (got.get("actions") or []) if isinstance(a, dict)][:actions]
        for a in acts:
            sess.call(a.get("tool"), a.get("args") or {})
            agent.usage["tool_calls"] += 1

    if declined is not None:
        res = {
            "round_id": round_id,
            "outcome": "declined",
            "decline": declined,
            "parent_harness_hash": parent_hash,
            "usage": dict(agent.usage),
            "observations": len(sess.obs),
        }
        save(out_dir / "proposer_result.json", res)
        return res

    candidate_bundle = sess.work.source()
    candidate_hash = digest_bytes(candidate_bundle.encode("utf-8"))
    static = check_candidate_static(parent_bundle, candidate_bundle, pol)
    diff_txt = unified_bundle_diff(parent_bundle, candidate_bundle)

    if final_meta is None or not static["passed"]:
        if candidate_root is not None:
            (out_dir / "rejected.diff").write_text(diff_txt, encoding="utf-8")
        res = {
            "round_id": round_id,
            "outcome": "rejected_static_gate" if final_meta is not None else "no_final_proposal",
            "final_meta": final_meta,
            "static_checks": static,
            "parent_harness_hash": parent_hash,
            "candidate_harness_hash": candidate_hash,
            "usage": dict(agent.usage),
            "observations": len(sess.obs),
        }
        save(out_dir / "proposer_result.json", res)
        return res

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(final_meta.get("candidate_id") or f"{round_id}-cand")).strip("-")[:48]
    cand_dir = (candidate_root or OUT / "candidates") / f"{round_id}-{slug}-{candidate_hash[:8]}"
    cand_dir.mkdir(parents=True, exist_ok=candidate_root is None)
    (cand_dir / "harness.bundle").write_text(candidate_bundle, encoding="utf-8")
    (cand_dir / "patch.diff").write_text(diff_txt, encoding="utf-8")
    mods["bundle"].unpack(candidate_bundle, cand_dir / "files")

    candidate_record = {
        "round_id": round_id,
        "candidate_id": f"{round_id}-{slug}-{candidate_hash[:8]}",
        "title": final_meta.get("title", slug),
        "target_failure_mode": final_meta.get("target_failure_mode"),
        "source_evidence": final_meta.get("source_evidence", []),
        "mechanism_hypothesis": final_meta.get("mechanism_hypothesis"),
        "difference_from_prior_rounds": final_meta.get("difference_from_prior_rounds"),
        "expected_metrics": final_meta.get("expected_metrics", []),
        "potential_side_effects": final_meta.get("potential_side_effects", []),
        "dependencies": final_meta.get("dependencies", []),
        "required_validation_tasks": final_meta.get("required_validation_tasks", []),
        "rejection_and_rollback_conditions": final_meta.get("rejection_and_rollback_conditions"),
        "estimated_experiment_cost_cny": final_meta.get("estimated_experiment_cost_cny"),
        "parent_harness_hash": parent_hash,
        "candidate_harness_hash": candidate_hash,
        "changed_files": static["changed_files"],
        "change_summary": static["change_summary"],
        "static_checks": static,
        "human_review_status": "pending_human_review",
        "generation_usage": dict(agent.usage),
        "candidate_dir": str(cand_dir.relative_to(OUT.parent.parent).as_posix()),
        "nova_components_used": [
            "bundle.pack/unpack/diff",
            "minibatch.freeform.changed_values",
            "minibatch.freeform_proposer.Work",
            "attr_agent.agent.Agent",
        ],
    }
    save(cand_dir / "candidate.json", candidate_record)
    res = {"round_id": round_id, "outcome": "proposed", "candidate": candidate_record, "usage": dict(agent.usage)}
    save(out_dir / "proposer_result.json", res)
    return res
