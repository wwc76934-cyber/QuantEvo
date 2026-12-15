"""Automated Failure Diagnosis integrating upstream NovaHarness `attr_agent` & `item_contrast` (Track B / T05–T07).

Direct upstream reuse (pinned commit 86983a3b6a4fea2191ffa719022cbeb767397e4f):
- `attr_agent.agent.Agent`: multi-round tool-using attribution loop with atomic call caching & replay
- `attr_agent.tools.Session`: trajectory inspection (`list_steps`, `show_step`, `grep_run`, `diff_runs`, `check_claim`, `harness_source`)
- `minibatch.item_contrast`: `compact`, `whole_run_failure`, `plan`
- `grade_rule.score`: rubric scoring for contrast planning

QuantEvo domain extension:
- `QuantDiagnosisSession` subclasses `attr_agent.tools.Session` to expose deterministic quantitative
  verification tools (`quant_prefix_check`, `quant_full_window`, `quant_four_quadrant`,
  `quant_two_stock`, `quant_patch_check`) without exposing private test data or secrets.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import AGENTS_H0, ROOT, digest_bytes, read, save
from .diagnostics import (
    check_full_window_property,
    check_prefix_leakage,
    check_single_point_patch,
    check_two_stock_monotonicity,
)
from .failure_chain import FAILURE_LAYERS, validate_diagnosis_record
from .judge import worker_p04, four_quadrant_check, load_visible_slice
from .nova_bridge import load_nova_modules


def materialize_nova_case(run_dir: Path, dest_dir: Path, *, rubric_decisions: list[dict] | None = None) -> Path:
    """Project a QuantEvo run directory into NovaHarness `attr_agent.tools` case layout (dev-only)."""
    from quantevo.p04b.projection import project, safe
    if rubric_decisions is not None:
        raise ValueError("Only independently recorded outcomes may be projected")
    if (run_dir/"archive.json").exists() and (run_dir/"run.json").exists():
        return project(run_dir,dest_dir)
    # Older data lacks the P04 controller contract. Never infer a pass from missing reasons.
    dest_dir.mkdir(parents=True,exist_ok=True)
    pi=dest_dir/"pi"
    pi.mkdir(exist_ok=True)
    lines=[]
    for name in ("factor.py","trial1.py.txt","claims.json","notes.md"):
        src=run_dir/name
        if src.is_file() and not src.is_symlink():
            lines.append(json.dumps({"type":"message_end","message":{"role":"assistant",
                "content":[{"type":"text","text":name+" "+safe(src.read_text("utf8")[:9000])}]}}))
    (pi/"events.jsonl").write_text("\n".join(lines)+"\n","utf8")
    report=run_dir/"report.md"
    save(dest_dir/"answer.json",{"answer":safe(report.read_text("utf8")[:4000]) if report.is_file() else ""})
    save(dest_dir/"grade.json",{"status":"not_evaluated","decisions":[]})
    return dest_dir


def build_quant_diagnosis_session(
    *,
    runs_map: dict[str, Path],
    factor_files: dict[str, Path],
    harness_source: str,
    panel=None,
    query: str = "",
):
    """Create a NovaHarness `attr_agent.tools.Session` extended with deterministic QuantEvo probes."""
    mods = load_nova_modules(verify=False)
    tools_mod = mods["attr_tools"]
    p = panel if panel is not None else load_visible_slice()

    class QuantDiagnosisSession(tools_mod.Session):
        def _wrap(self, res: dict) -> dict:
            return {"text": json.dumps(res, ensure_ascii=False), **res}

        def _call(self, tool, args):
            if tool.startswith("quant_"):
                if not isinstance(args, dict) or set(args) - {"run","window","cut_idx","old","new","kind"}:
                    return self._wrap({"error":"unsupported probe parameters"})
                path = factor_files.get(str(args.get("run") or "F"))
                if path and (path.is_symlink() or not path.is_file() or path.stat().st_size > 50000):
                    return self._wrap({"error":"unsafe factor source"})
            if tool == "quant_full_window":
                label = str(args.get("run") or "F")
                win = int(args.get("window") or 12)
                fp = factor_files.get(label)
                if not fp or not fp.is_file():
                    return self._wrap({"error": f"no factor file registered for {label}"})
                return self._wrap(check_full_window_property(fp.read_bytes(), p, expected_window=win, use_docker=True))
            if tool == "quant_prefix_check":
                label = str(args.get("run") or "F")
                cut = int(args.get("cut_idx") or 240)
                fp = factor_files.get(label)
                if not fp or not fp.is_file():
                    return self._wrap({"error": f"no factor file registered for {label}"})
                return self._wrap(check_prefix_leakage(fp.read_bytes(), p, cut_idx=cut, use_docker=True))
            if tool == "quant_four_quadrant":
                label = str(args.get("run") or "F")
                fp = factor_files.get(label)
                if not fp or not fp.is_file():
                    return self._wrap({"error": f"no factor file registered for {label}"})
                f = worker_p04(fp.read_bytes(), p)
                return self._wrap(four_quadrant_check(f, p))
            if tool == "quant_two_stock":
                label = str(args.get("run") or "F")
                fp = factor_files.get(label)
                if not fp or not fp.is_file():
                    return self._wrap({"error": f"no factor file registered for {label}"})
                return self._wrap(check_two_stock_monotonicity(fp.read_bytes(), use_docker=True))
            if tool == "quant_patch_check":
                label = str(args.get("run") or "F")
                fp = factor_files.get(label)
                if not fp or not fp.is_file():
                    return self._wrap({"error": f"no factor file registered for {label}"})
                return self._wrap(
                    check_single_point_patch(
                        fp.read_bytes(),
                        p,
                        str(args.get("old") or ""),
                        str(args.get("new") or ""),
                        str(args.get("kind") or "amount"),
                        use_docker=True,
                    )
                )
            return super()._call(tool, args)

    runs_obj = {k: tools_mod.Run(v, label=k) for k, v in runs_map.items()}
    hs = tools_mod.HarnessSource(texts={"parent_harness.bundle": harness_source}, freeform=True)
    return QuantDiagnosisSession(runs_obj, harness=hs, focal="F")


DIAGNOSIS_TASK = """You are a QUANTITATIVE RESEARCH FAILURE ATTRIBUTION AGENT running inside QuantEvo + NovaHarness.
Your goal is to diagnose WHY the focal run F failed (or suffered research-process contamination) using ONLY verifiable evidence from the trajectories, harness source, and deterministic quantitative verification tools.

Rules:
1. Distinguish observed failure, earliest locatable event, root cause hypothesis, and remediable harness lever.
2. You MUST inspect evidence with tools before concluding. Use BOTH NovaHarness trajectory tools (`list_steps`, `show_step`, `grep_run`, `diff_runs`, `harness_source`) AND QuantEvo executable probes when code is present:
   - `quant_full_window {{"run": "F", "window": 12}}`
   - `quant_prefix_check {{"run": "F", "cut_idx": 240}}`
   - `quant_four_quadrant {{"run": "F"}}`
   - `quant_two_stock {{"run": "F"}}`
   - `quant_patch_check {{"run": "F", "old": "...", "new": "...", "kind": "amount"|"vol"|"surge"|"mix"}}`
3. If evidence is insufficient or multiple causes interact without decisive proof, set `confidence` to `"insufficient_evidence"` or `"low"` and list `alternative_explanations`. NEVER fabricate certainty.
4. Your output is a testable cause hypothesis, NOT an authoritative verdict.

CASE CONTEXT:
- failure_id: {failure_id}
- task_id: {task_id}
- run_id: {run_id}
- observed_failure: {observed_failure}
- contrast_notes: {contrast_notes}
- valid failure_layers: {layers}
"""

DIAGNOSIS_FINAL_SPEC = """FINAL ANSWER FORMAT (reply with JSON only):
{
  "final": {
    "failure_id": "<string>",
    "task_id": "<string>",
    "run_id": "<string>",
    "observed_failure": "<string>",
    "earliest_locatable_event": "<step or code location>",
    "failure_layers": ["implementation" | "experiment" | "interpretation" | "research_decision" | "delivery_governance" | "data" | "statistics" | "environment_eval" | "unattributable"],
    "root_cause_hypothesis": "<concise testable mechanism>",
    "supporting_evidence": ["<O1 / exact observed metric or code line>"],
    "counter_evidence": ["<any observation that limits or contradicts this cause>"],
    "alternative_explanations": ["<plausible alternative cause>"],
    "verifiable_condition": "<concrete test or counterfactual that confirms/falsifies this cause>",
    "confidence": "high" | "medium" | "low" | "insufficient_evidence",
    "harness_improvable": true | false,
    "remediable_lever": "<what harness mechanism could prevent this without touching trusted judge/data>"
  }
}"""


def run_automated_diagnosis(
    *,
    transport,
    model: str,
    failure_id: str,
    task_id: str,
    run_id: str,
    observed_failure: str,
    focal_run_dir: Path,
    contrast_run_dir: Path | None,
    out_dir: Path,
    harness_source: str,
    factor_override: Path | None = None,
    panel=None,
    rounds: int = 3,
    actions: int = 3,
    max_new_calls: int = 6,
) -> dict:
    """Execute NovaHarness `attr_agent.agent.Agent` + `item_contrast` + QuantEvo probes on one failure."""
    mods = load_nova_modules(verify=False)
    ic = mods["item_contrast"]
    grade_rule = mods["grade_rule"]
    Agent = mods["attr_agent"].Agent

    out_dir = Path(out_dir)
    cases_root = out_dir / "cases"
    f_case = materialize_nova_case(focal_run_dir, cases_root / "F")
    runs_map: dict[str, Path] = {"F": f_case}
    factor_files: dict[str, Path] = {}
    f_code = factor_override or (focal_run_dir / "factor.py")
    if not f_code.is_file():
        f_code = focal_run_dir / "workspace" / "submission" / "factor.py"
    if f_code.is_file():
        factor_files["F"] = f_code

    contrast_notes = "No passing sibling rollout available for this task."
    if contrast_run_dir and contrast_run_dir.is_dir():
        r_case = materialize_nova_case(contrast_run_dir, cases_root / "R")
        runs_map["R"] = r_case
        r_code = contrast_run_dir / "factor.py"
        if r_code.is_file():
            factor_files["R"] = r_code
        f_score = grade_rule.score(read(f_case / "grade.json"))
        r_score = grade_rule.score(read(r_case / "grade.json"))
        ic.configure({"diagnosis": {"item_contrast": {"on": True}}})
        wr = ic.whole_run_failure(f_case, f_score)
        contrast_notes = f"Focal F score={f_score}, Reference R score={r_score}, whole_run_failure={wr}."

    session = build_quant_diagnosis_session(
        runs_map=runs_map,
        factor_files=factor_files,
        harness_source=harness_source,
        panel=panel,
        query=observed_failure,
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
    task_txt = DIAGNOSIS_TASK.format(
        failure_id=failure_id,
        task_id=task_id,
        run_id=run_id,
        observed_failure=observed_failure,
        contrast_notes=contrast_notes,
        layers=", ".join(FAILURE_LAYERS),
    )
    final = agent.run(session, task_txt, DIAGNOSIS_FINAL_SPEC, final_fallback=True)
    record = {
        "failure_id": failure_id,
        "task_id": task_id,
        "run_id": run_id,
        "observed_failure": observed_failure,
        "diagnosis": final,
        "schema_errors": validate_diagnosis_record(final) if isinstance(final, dict) else ["no_final_diagnosis"],
        "observations": [{"id": o[0], "tool": o[1], "args": o[2], "summary": str(o[3])[:400]} for o in session.obs],
        "usage": dict(agent.usage),
        "nova_components_used": [
            "attr_agent.agent.Agent",
            "attr_agent.tools.Session",
            "minibatch.item_contrast",
            "grade_rule.score",
        ],
    }
    save(out_dir / "diagnosis.json", record)
    return record
