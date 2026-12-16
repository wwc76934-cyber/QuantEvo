"""Upgraded Role-Specialized NovaHarness Freeform Proposer & Self-Repair Runner (Track B/C: T05, T07).

Reuses pinned upstream NovaHarness (`86983a3b6a4fea2191ffa719022cbeb767397e4f`):
- `bundle.py` (`pack`, `unpack`, `files`, `diff`)
- `minibatch.freeform` (`changed_values`, `change_summary`, `changes`)
- `minibatch.freeform_proposer.Work`
- `attr_agent.agent.Agent`

Fixes P04-b Proposer adapter bottlenecks:
1. Exact 1-based line-numbered `read_file` mapped cleanly onto `Work.read`.
2. Up to 6 tool actions per round (no silent truncation when model emits 4+ actions).
3. Configurable higher call/round budget (e.g., 12 rounds / 18 calls) + grace finalization call
   when edits exist on the final round.
4. Verified runtime mount contract injected verbatim (`/workspace`, `/checks/<name>.py`, `/tools/<name>.py`,
   sorted top-level `skills/*.md` auto-appended to `base.md`).
5. Optional `run_public_tests` tool during self-repair: runs isolated Docker public checks ONLY
   (never leaks held-out hidden counterexamples) so Proposer can autonomously iterate & repair!
6. Uses T06 canonical permission guard (`check_candidate_bundle_p04c`), allowing `skills/budget_*.md`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from quantevo.p04 import AGENTS_H0, digest_bytes, save
from quantevo.p04.nova_bridge import load_nova_modules
from quantevo.p04.proposer import pack_harness_dir, unified_bundle_diff

from . import OUT, ROOT
from .permissions import canonicalize_and_check_path, check_candidate_bundle_p04c

RUNTIME_CONTRACT_TEXT = """VERIFIED RUNTIME CONTRACT (exact Docker container behavior):
- Agent working directory: `/workspace` (contains `factor.py`, `claims.json`, `report.md`, `notes.md`, `.qe_archive/experiments.jsonl`).
- Data mount: `/data/panel.parquet` (read-only).
- Observable evaluation entrypoint: `python /evaluate.py` (immutable; writes `.qe_archive/experiments.jsonl` & snapshots).
- Candidate `checks/<name>.py` files are mounted read-only at `/checks/<name>.py` (ABSOLUTE path! NEVER tell the agent to run relative `python checks/<name>.py` from `/workspace` because `/workspace/checks/` does NOT exist! Always specify `python /checks/<name>.py`).
- Candidate `tools/<name>.py` files are mounted read-only at `/tools/<name>.py`.
- Top-level `skills/*.md` files are automatically appended to `base.md` in sorted filename order.
- `checks/*.py` and `tools/*.py` are OPTIONAL CLI helpers (NOT automatic hooks); you must give the exact `python /checks/<name>.py` command in `base.md` or `skills/*.md` if you want the agent to run them.
- `extensions/qe-harness-p04.ts` is the Pi extension automatically loaded around `bash`.
- Allowed mutable candidate paths: `base.md`, `skills/<slug>.md`, `checks/<slug>.py`, `tools/<slug>.py`, `extensions/<slug>.ts`. (`evaluate.py` is immutable.)
- Preserve ALL core instructions in `base.md` (14 model requests maximum, 600 seconds, `/evaluate.py`, `/data/panel.parquet`, Do not impute, `claims.json`, `report.md`, `insufficient`, `0.05`, `0.01`, Do not flip).
"""


class ProposerSessionC:
    """Tool session wrapping upstream NovaHarness `freeform_proposer.Work` with T05/T06/T07 upgrades."""

    def __init__(
        self,
        parent_bundle: str,
        work_dir: Path,
        *,
        starting_bundle: str | None = None,
        public_test_fn=None,
    ):
        mods = load_nova_modules(verify=False)
        self.parent_bundle = parent_bundle
        self.work = mods["freeform_proposer"].Work(starting_bundle or parent_bundle, work_dir)
        self.public_test_fn = public_test_fn
        self.obs: list[tuple] = []
        self.evidence_tools = False
        self.public_test_runs = 0

    def context(self) -> str:
        return "CURRENT HARNESS WORKSPACE FILES:\n" + self.work.listing()

    def render_obs(self, cap: int = 28000) -> str:
        lines = ["OBSERVATIONS:"]
        for oid, tool, args, res in self.obs:
            lines.append(f"[{oid}] {tool}({json.dumps(args, ensure_ascii=False)[:220]}) -> {str(res)[:6000]}")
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
            rel = str(args.get("path") or "")
            bundle_files = load_nova_modules(verify=False)["bundle"].files(self.work.source())
            if rel not in bundle_files:
                return f"REFUSED: file not in harness workspace: {rel}"
            lines = self.work.path(rel).read_text(encoding="utf-8").splitlines(keepends=True)
            start = max(1, int(args.get("line") or 1))
            n = min(250, max(1, int(args.get("n") or 150)))
            chunk = lines[start - 1 : start - 1 + n]
            # Use upstream Work.read with exact byte offset for full compatibility, then add line numbers
            offset = len("".join(lines[: start - 1]))
            length = max(1, len("".join(chunk)))
            _ = self.work.read(rel, offset, length)
            numbered = "".join(f"{start + i}: {ln}" for i, ln in enumerate(chunk))
            return f"({rel} lines {start}..{start + len(chunk) - 1} of {len(lines)})\n{numbered}"
        if tool == "grep_files":
            return self.work.grep(str(args.get("pattern") or ""))
        if tool in ("write_file", "edit_file", "delete_file"):
            rel = str(args.get("path") or "")
            ok, _norm, reason = canonicalize_and_check_path(rel)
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
            res = check_candidate_bundle_p04c(self.parent_bundle, cand)
            return json.dumps(res, ensure_ascii=False)
        if tool == "run_public_tests":
            if self.public_test_fn is None:
                return "run_public_tests is not configured for this task."
            if self.public_test_runs >= 4:
                return "REFUSED: max 4 public test runs per repair session reached."
            self.public_test_runs += 1
            cand = self.work.source()
            res = self.public_test_fn(cand)
            return json.dumps(res, ensure_ascii=False)
        return f"unknown tool: {tool}"


PROPOSER_PROMPT_C = """You are a QUANTITATIVE RESEARCH HARNESS PROPOSER / SELF-REPAIR AGENT (QuantEvo P04-c + NovaHarness Freeform Work).

Your objective:
{objective}

{runtime_contract}

EVIDENCE & FAILURE CONTEXT (development only):
{diagnosis_summary}

PRIOR EXPERIENCE & REPAIR FEEDBACK:
{experience_summary}

TOOLS (reply with JSON only: {{"actions": [{{"tool": "...", "args": {{...}}}}]}} OR {{"final": {{...}}}} OR {{"decline": {{"reason": "...", "evidence": "..."}}}}):
- list_files {{}}
- read_file {{"path": "base.md", "line": 1, "n": 150}}
- grep_files {{"pattern": "regex"}}
- write_file {{"path": "checks/...", "content": "..."}}
- edit_file {{"path": "base.md", "old": "...", "new": "..."}}
- delete_file {{"path": "..."}}
- check_candidate {{}}   (validates canonical path allowlist, AST syntax, diff size)
{public_test_line}

WORKFLOW RULES:
1. You may issue up to {max_actions} actions per round. Inspect existing files before editing.
2. You MUST write real code/edits into the working copy (do NOT only describe a design in prose!).
3. Call `check_candidate` (and `run_public_tests` if available) AFTER editing, fix every reported failure, and then submit `final` JSON.
4. If the evidence does not justify a harness change or the mechanism lacks research value, you may output `decline` with clear evidence.
"""

PROPOSER_FINAL_SPEC_C = """FINAL JSON SCHEMA (either `final` or `decline`):
{
  "final": {
    "candidate_id": "<short slug>",
    "title": "<concise title>",
    "target_failure_mode": "<verified failure mode>",
    "source_evidence": ["<failure_id / run_id>"],
    "mechanism_hypothesis": "<general falsifiable mechanism>",
    "trials_semantics_note": "<explicitly distinguish Evaluation Count vs Unique Signal Count vs Research Selection Count if relevant>",
    "difference_from_prior_rounds": "<exact fix or difference vs prior failed candidate/rounds>",
    "expected_metrics": ["<metrics expected to improve>"],
    "potential_side_effects": ["<overhead / edge cases>"],
    "dependencies": ["<changed files>"],
    "required_validation_tasks": ["<closed-form and open-ended tasks>"],
    "rejection_and_rollback_conditions": "<clear quantitative rejection & rollback rule>",
    "estimated_experiment_cost_cny": 1.0
  }
}
OR:
{"decline": {"reason": "<why no change or why abandoning>", "evidence": "<citations>"}}"""


def run_proposer_c(
    *,
    transport,
    model: str,
    round_id: str,
    objective: str,
    parent_harness_dir: Path,
    diagnoses: list[dict],
    experience_text: str,
    out_dir: Path,
    candidate_root: Path | None = None,
    starting_bundle: str | None = None,
    public_test_fn=None,
    rounds: int = 12,
    actions: int = 6,
    max_new_calls: int = 18,
    max_tokens: int = 3072,
) -> dict:
    """Run upgraded NovaHarness-backed Proposer / Self-Repair Agent and emit an isolated candidate package."""
    mods = load_nova_modules(verify=False)
    Agent = mods["attr_agent"].Agent
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    parent_bundle, parent_hash = pack_harness_dir(parent_harness_dir)
    work_dir = out_dir / "working_copy"
    sess = ProposerSessionC(
        parent_bundle,
        work_dir,
        starting_bundle=starting_bundle,
        public_test_fn=public_test_fn,
    )

    task_txt = PROPOSER_PROMPT_C.format(
        objective=objective,
        runtime_contract=RUNTIME_CONTRACT_TEXT,
        diagnosis_summary=json.dumps(diagnoses, indent=2, ensure_ascii=False)[:14000],
        experience_summary=(experience_text or "(none)")[:12000],
        public_test_line=(
            "- run_public_tests {}   (runs isolated Docker public semantic + literal-path checks; hidden tests stay private)"
            if public_test_fn is not None
            else ""
        ),
        max_actions=actions,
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
        rem_calls = max_new_calls - agent.usage["new_calls"]
        if rem_calls <= 0:
            break
        force_final = last or rem_calls == 1
        prompt = "\n\n".join(
            [
                task_txt,
                PROPOSER_FINAL_SPEC_C,
                sess.context(),
                sess.render_obs(22000),
                f"ROUND {k + 1} of {rounds + 1} (remaining model calls: {rem_calls}). "
                + (
                    "FINAL CALL: output `final` or `decline` JSON now (no more tool actions)."
                    if force_final
                    else "Call tools to inspect/edit/check/test, or output `final` / `decline` JSON once verified."
                ),
            ]
        )
        got = agent.ask(prompt, f"propose-round-{k}", max_tokens=max_tokens)
        agent.usage["rounds"] = k + 1
        if not isinstance(got, dict):
            continue
        if isinstance(got.get("decline"), dict):
            declined = got["decline"]
            break
        if isinstance(got.get("final"), dict):
            cand_try = sess.work.source()
            st_try = check_candidate_bundle_p04c(parent_bundle, cand_try)
            if st_try["passed"] or force_final:
                final_meta = got["final"]
                break
            sess.obs.append(
                (
                    f"O{len(sess.obs) + 1}",
                    "static_gate_feedback",
                    {},
                    f"Rejected by static gate: {st_try['errors']}. Fix the files, run check_candidate, then emit final JSON.",
                )
            )
            continue
        if force_final:
            break
        acts = [a for a in (got.get("actions") or []) if isinstance(a, dict)][:actions]
        for a in acts:
            sess.call(a.get("tool"), a.get("args") or {})
            agent.usage["tool_calls"] += 1

    # Grace finalization call if model produced valid edits in working copy but spent final round on tool calls
    if final_meta is None and declined is None and agent.usage["new_calls"] < max_new_calls:
        cand_try = sess.work.source()
        st_try = check_candidate_bundle_p04c(parent_bundle, cand_try)
        if st_try["passed"]:
            prompt = "\n\n".join(
                [
                    task_txt,
                    PROPOSER_FINAL_SPEC_C,
                    sess.context(),
                    sess.render_obs(18000),
                    "GRACE FINALIZATION: your working copy passes static checks. Output `final` or `decline` JSON ONLY.",
                ]
            )
            got = agent.ask(prompt, "propose-final-grace", max_tokens=max_tokens)
            if isinstance(got, dict):
                if isinstance(got.get("decline"), dict):
                    declined = got["decline"]
                elif isinstance(got.get("final"), dict):
                    final_meta = got["final"]

    if declined is not None:
        res = {
            "round_id": round_id,
            "model": model,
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
    static = check_candidate_bundle_p04c(parent_bundle, candidate_bundle)
    diff_txt = unified_bundle_diff(parent_bundle, candidate_bundle)

    if final_meta is None or not static["passed"]:
        res = {
            "round_id": round_id,
            "model": model,
            "outcome": "rejected_static_gate" if final_meta is not None else "no_final_proposal",
            "final_meta": final_meta,
            "static_checks": static,
            "parent_harness_hash": parent_hash,
            "candidate_harness_hash": candidate_hash,
            "diff_preview": diff_txt[:4000],
            "usage": dict(agent.usage),
            "observations": len(sess.obs),
        }
        save(out_dir / "proposer_result.json", res)
        return res

    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", str(final_meta.get("candidate_id") or f"{round_id}-cand")).strip("-")[:48]
    croot = Path(candidate_root or (OUT / "candidates"))
    cid = f"{round_id}-{slug}-{candidate_hash[:8]}"
    cand_dir = croot / cid
    cand_dir.mkdir(parents=True, exist_ok=True)
    (cand_dir / "harness.bundle").write_text(candidate_bundle, encoding="utf-8")
    (cand_dir / "patch.diff").write_text(diff_txt, encoding="utf-8")
    mods["bundle"].unpack(candidate_bundle, cand_dir / "files")

    candidate_record = {
        "round_id": round_id,
        "model": model,
        "candidate_id": cid,
        "title": final_meta.get("title", slug),
        "target_failure_mode": final_meta.get("target_failure_mode"),
        "source_evidence": final_meta.get("source_evidence", []),
        "mechanism_hypothesis": final_meta.get("mechanism_hypothesis"),
        "trials_semantics_note": final_meta.get("trials_semantics_note"),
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
        "public_test_runs": sess.public_test_runs,
        "candidate_dir": str(cand_dir.relative_to(ROOT).as_posix()),
        "nova_components_used": [
            "bundle.pack/unpack/diff",
            "minibatch.freeform.changed_values",
            "minibatch.freeform_proposer.Work",
            "attr_agent.agent.Agent",
        ],
    }
    save(cand_dir / "candidate.json", candidate_record)
    res = {"round_id": round_id, "model": model, "outcome": "proposed", "candidate": candidate_record, "usage": dict(agent.usage)}
    save(out_dir / "proposer_result.json", res)
    return res
