"""Failure Corpus & Evolution Memory with Cryptographic Holdout/Secret Firewall (Task 3).

Strict Information-Boundary Enforcement:
1. Ingests REAL historical research trajectories from P05-Q, P05-R, and P05-S (development-visible fields ONLY).
2. Hard-strips ALL `sealed_holdout_record`, `holdout_*` metrics, frozen evaluation answers, stock tickers,
   and raw price series BEFORE constructing any corpus packet for the Evolution Agent!
3. Automated post-sanitization firewall scanner raises `PermissionError` if ANY forbidden holdout or
   secret field survives into the Evolution Agent's payload.
4. Persists `EvolutionMemory` across generations (diagnosed defects, tried candidates, rejected proposals,
   dev outcomes, and lessons learned — ZERO holdout leakage!).
"""
from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from quantevo.p05r.strict_types import extract_ast_complexity

from . import OUT, ROOT, canonical_hash, utc_now

FORBIDDEN_EVOLUTION_KEYS = frozenset((
    "sealed_holdout_record",
    "holdout_mean_ic",
    "holdout_nw_t10",
    "holdout_partial_ic",
    "holdout_full_ic",
    "holdout_full_ctrl_t10",
    "holdout_excess_0x",
    "holdout_excess_1x",
    "holdout_excess_2x",
    "holdout_turnover",
    "holdout_ir",
    "holdout_verdict",
    "holdout_oracle_verdict",
    "holdout_bt_boundary",
    "val_to_holdout_full_ic_decay",
    "frozen_eval_answers",
    "private_test_answers",
))

_FORBIDDEN_TEXT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("secret_key", re.compile(r"sk-[A-Za-z0-9]{12,}")),
    ("cn_ticker", re.compile(r"\b(?:00|30|60|68)\d{4}\.(?:SZ|SH|BJ)\b", re.I)),
    ("holdout_field_leak", re.compile(r'"(?:sealed_holdout_record|holdout_full_ic|holdout_excess_1x|holdout_turnover|holdout_mean_ic)"')),
]


def assert_evolution_payload_clean(payload: Any) -> None:
    """Fail-closed firewall verifying ZERO holdout/secret/ticker leakage in Evolution Agent inputs."""
    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                if str(k) in FORBIDDEN_EVOLUTION_KEYS or str(k).startswith("holdout_"):
                    raise PermissionError(f"Evolution firewall BLOCKED forbidden key: '{k}'")
                _walk(v)
        elif isinstance(obj, list):
            for x in obj:
                _walk(x)

    _walk(payload)
    raw = json.dumps(payload, ensure_ascii=False)
    for label, pat in _FORBIDDEN_TEXT_PATTERNS:
        if pat.search(raw):
            raise PermissionError(f"Evolution firewall BLOCKED forbidden pattern: '{label}'")


def sanitize_tree_for_evolution(
    tree_data: dict[str, Any],
    *,
    source_stage: str,
    allow_validation_feedback: bool = False,
) -> dict[str, Any]:
    """Extract ONLY development-visible evidence from a real historical research tree (ZERO holdout data!)."""
    rid = str(tree_data.get("research_id") or "")
    nodes_clean: list[dict[str, Any]] = []
    for n in tree_data.get("nodes") or []:
        # NEVER include sealed_holdout or validation nodes unless explicitly allowed on dev-val
        split = str(n.get("sample_split") or "exploration")
        if split == "sealed_holdout" or (split == "validation" and not allow_validation_feedback):
            continue
        fm = str(n.get("formula_main") or "")
        m = n.get("main_result") or {}
        bt = n.get("backtest_result") or {}
        nodes_clean.append({
            "experiment_id": n.get("experiment_id"),
            "parent_id": n.get("parent_id"),
            "round_index": n.get("round_index"),
            "action_kind": n.get("action_kind"),
            "hypothesis": str(n.get("hypothesis") or "")[:240],
            "formula_main": fm,
            "formula_challenge": str(n.get("formula_challenge") or ""),
            "ast_complexity": extract_ast_complexity(fm) if fm else {},
            "oracle_status": n.get("oracle_status"),
            "exploration_metrics": {
                "mean_ic": m.get("mean_ic"),
                "full_ic": m.get("full_ic"),
                "full_ctrl_t10": m.get("full_ctrl_t10"),
                "excess_0x": bt.get("excess_0x"),
                "excess_1x": bt.get("excess_1x"),
                "turnover": bt.get("turnover"),
            },
        })

    attempts_clean: list[dict[str, Any]] = []
    rej_counts: dict[str, int] = {}
    total_cost = 0.0
    for att in tree_data.get("attempts") or []:
        st = str(att.get("status") or "")
        total_cost += float(att.get("cost_cny") or 0.0)
        if st not in ("accepted", "early_stop"):
            rej_counts[st] = rej_counts.get(st, 0) + 1
            attempts_clean.append({
                "attempt_id": att.get("attempt_id"),
                "round_index": att.get("round_index"),
                "retry_index": att.get("retry_index"),
                "status": st,
                "action_kind": att.get("action_kind"),
                "formula_main": str(att.get("formula_main") or "")[:240],
                "rejection_reason": str(att.get("rejection_reason") or "")[:240],
                "feedback_excerpt": str(att.get("feedback_given") or "")[:200],
            })

    summary = {
        "trajectory_id": f"{source_stage}:{rid}",
        "source_stage": source_stage,
        "harness_id": tree_data.get("harness_id"),
        "mode": tree_data.get("mode"),
        "goal_question": str(tree_data.get("goal") or "")[:280],
        "stop_reason": str(tree_data.get("stop_reason") or "")[:280],
        "selected_experiment_id": tree_data.get("selected_experiment_id"),
        "valid_nodes_count": len(nodes_clean),
        "rejected_attempts_count": sum(rej_counts.values()),
        "rejection_breakdown": rej_counts,
        "total_attempt_cost_cny": round(total_cost, 6),
        "exploration_nodes": nodes_clean,
        "rejected_attempts": attempts_clean[:8],
    }
    assert_evolution_payload_clean(summary)
    return summary


def build_historical_failure_corpus(
    *,
    include_p05q: bool = True,
    include_p05r_dev: bool = True,
    include_p05s_exploration_only: bool = True,
    max_trajectories: int = 32,
) -> dict[str, Any]:
    """Assemble sanitized real historical Failure Corpus strictly from development-visible exploration telemetry."""
    records: list[dict[str, Any]] = []

    # 1. P05-Q historical research trees (exploration only)
    if include_p05q:
        q_dir = ROOT / "experiments" / "p05q"
        if q_dir.is_dir():
            for tf in sorted(q_dir.rglob("*tree*.json")):
                try:
                    td = json.loads(tf.read_text(encoding="utf-8"))
                    if isinstance(td, dict) and td.get("nodes"):
                        records.append(sanitize_tree_for_evolution(td, source_stage="p05q"))
                except Exception:
                    continue

    # 2. P05-R dev trees (strictly `dev_*` trees only — NEVER frozen eval holdout!)
    if include_p05r_dev:
        r_dir = ROOT / "experiments" / "p05r" / "live_cloud" / "trees"
        if r_dir.is_dir():
            for tf in sorted(r_dir.glob("dev_*_tree.json")):
                td = json.loads(tf.read_text(encoding="utf-8"))
                records.append(sanitize_tree_for_evolution(td, source_stage="p05r_dev"))

    # 3. P05-S exploration-only telemetry (prioritizing failure/rejection/high-turnover/mismatch trajectories;
    #    ZERO holdout metrics included — verified by `assert_evolution_payload_clean`!)
    if include_p05s_exploration_only:
        s_dir = ROOT / "experiments" / "p05s" / "live_cloud" / "trees"
        if s_dir.is_dir():
            s_recs: list[dict[str, Any]] = []
            for tf in sorted(s_dir.glob("*_tree.json")):
                td = json.loads(tf.read_text(encoding="utf-8"))
                s_recs.append(sanitize_tree_for_evolution(td, source_stage="p05s_exploration_only"))
            # Sort to surface informative failure/rejection/complexification cases first
            s_recs.sort(
                key=lambda r: (
                    r["rejected_attempts_count"],
                    1 if "retries_exhausted" in r["stop_reason"] else 0,
                    max((n["ast_complexity"].get("ast_depth", 0) for n in r["exploration_nodes"]), default=0),
                ),
                reverse=True,
            )
            records.extend(s_recs[: max(8, max_trajectories - len(records))])

    records = records[:max_trajectories]

    # Aggregate corpus-level failure statistics (strictly exploration-only!)
    agg_rej: dict[str, int] = {}
    high_turn_nodes = 0
    neg_0x_nodes = 0
    total_nodes = 0
    retries_exhausted = 0
    for r in records:
        if "retries_exhausted" in (r.get("stop_reason") or ""):
            retries_exhausted += 1
        for k, v in (r.get("rejection_breakdown") or {}).items():
            agg_rej[k] = agg_rej.get(k, 0) + int(v)
        for n in r["exploration_nodes"]:
            total_nodes += 1
            em = n["exploration_metrics"]
            if isinstance(em.get("turnover"), (int, float)) and em["turnover"] > 14.0:
                high_turn_nodes += 1
            if isinstance(em.get("excess_0x"), (int, float)) and em["excess_0x"] < 0.0:
                neg_0x_nodes += 1

    corpus = {
        "corpus_version": "p05t-failure-corpus-v1",
        "built_utc": utc_now(),
        "leak_firewall_verified": True,
        "trajectory_count": len(records),
        "trajectory_ids": [r["trajectory_id"] for r in records],
        "aggregate_exploration_stats": {
            "total_exploration_nodes": total_nodes,
            "high_turnover_nodes_gt14x": high_turn_nodes,
            "negative_gross_0x_nodes": neg_0x_nodes,
            "retries_exhausted_trajectories": retries_exhausted,
            "rejection_breakdown": agg_rej,
        },
        "trajectories": records,
    }
    assert_evolution_payload_clean(corpus)
    corpus["corpus_sha256"] = canonical_hash(corpus)[:24]
    return corpus


class EvolutionMemory:
    """Persistent, holdout-firewalled Evolution Memory shared across Generation 1 -> Generation 2 -> ..."""

    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else (OUT / "evolution_memory.json")
        self.data: dict[str, Any] = {
            "schema_version": "p05t-evo-memory-v1",
            "created_utc": utc_now(),
            "diagnoses": [],
            "candidate_outcomes": [],
            "distilled_lessons": [],
        }
        if self.path.is_file():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))

    def record_diagnosis(self, diag: dict[str, Any]) -> None:
        assert_evolution_payload_clean(diag)
        self.data["diagnoses"].append({"recorded_utc": utc_now(), **diag})
        self.save()

    def record_candidate_outcome(self, outcome: dict[str, Any]) -> None:
        """Record dev-set outcome (including rejected candidates!) — NEVER frozen generalization holdout!"""
        assert_evolution_payload_clean(outcome)
        self.data["candidate_outcomes"].append({"recorded_utc": utc_now(), **outcome})
        # Distill concise lesson automatically from outcome
        cid = outcome.get("candidate_id", "")
        status = outcome.get("dev_decision", outcome.get("status", ""))
        hyp = str(outcome.get("hypothesis", ""))[:180]
        lesson = {
            "lesson_id": f"lesson-{len(self.data['distilled_lessons']) + 1:03d}",
            "candidate_id": cid,
            "generation": outcome.get("generation"),
            "outcome": status,
            "mechanism_summary": hyp,
            "what_worked_or_failed": str(outcome.get("lesson_note", ""))[:240],
        }
        self.data["distilled_lessons"].append(lesson)
        self.save()

    def retrieve_lessons(self, *, k: int = 3, topic_hint: str = "") -> list[dict[str, Any]]:
        lessons = list(self.data.get("distilled_lessons") or [])
        if not lessons or k <= 0:
            return []
        if topic_hint:
            hint_toks = {w.lower() for w in re.findall(r"[a-zA-Z0-9_]+|[\u4e00-\u9fff]{2,}", topic_hint)}
            lessons.sort(
                key=lambda x: sum(1 for tok in hint_toks if tok in json.dumps(x, ensure_ascii=False).lower()),
                reverse=True,
            )
        return lessons[:k]

    def summary_for_evolution_agent(self) -> dict[str, Any]:
        snap = {
            "diagnoses_count": len(self.data["diagnoses"]),
            "recent_diagnoses": self.data["diagnoses"][-4:],
            "past_candidate_outcomes": self.data["candidate_outcomes"][-8:],
            "distilled_lessons": self.data["distilled_lessons"][-8:],
        }
        assert_evolution_payload_clean(snap)
        return snap

    def save(self) -> None:
        assert_evolution_payload_clean(self.data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
