"""P05-R Complete Research Trajectory Logging (Task 2).

Fixes P05-Q's critical telemetry gap where rejected LLM proposals (such as Theme 1 Round 2's
3 consecutive rejected attempts) were dropped instead of recorded in the research tree.

Every single model proposal — accepted OR rejected — is persisted with:
- attempt_id, round_index, retry_index, parent_id
- raw_proposal, formula_main, formula_challenge, ast_complexity
- status (`accepted | rejected_schema | rejected_syntax | rejected_semantics | rejected_novelty | early_stop | failed_eval`)
- rejection_reason, feedback_given, prompt_tokens, completion_tokens, cost_cny, elapsed_s
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from quantevo.p05q.research_tree import (
    ExperimentNode,
    ResearchTree,
    formula_exact_signature,
    formula_structural_skeleton,
)

from .strict_types import extract_ast_complexity


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class ProposalAttempt:
    attempt_id: str
    round_index: int
    retry_index: int
    parent_id: str | None
    action_kind: str
    raw_proposal: str
    formula_main: str = ""
    formula_challenge: str = ""
    hypothesis: str = ""
    countertest_purpose: str = "competition"
    countertest_expected: str = "positive"
    ast_complexity: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"  # accepted | rejected_schema | rejected_syntax | rejected_semantics | rejected_novelty | early_stop | failed_eval
    rejection_reason: str = ""
    feedback_given: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_cny: float = 0.0
    elapsed_s: float = 0.0
    linked_experiment_id: str | None = None
    created_utc: str = field(default_factory=_utc)


class FullResearchTreeR(ResearchTree):
    """ResearchTree extended to persist EVERY proposal attempt (accepted AND rejected) + complexity stats."""

    def __init__(self, *, research_id: str, goal: str, mode: str = "multi_round", harness_id: str = "Q0"):
        super().__init__(research_id=research_id, goal=goal, mode=mode)
        self.harness_id = harness_id
        self.attempts: list[ProposalAttempt] = []
        self.node_complexity: dict[str, dict[str, Any]] = {}
        self.node_countertest_meta: dict[str, dict[str, str]] = {}

    def record_attempt(self, attempt: ProposalAttempt) -> None:
        if attempt.formula_main and not attempt.ast_complexity:
            attempt.ast_complexity = extract_ast_complexity(attempt.formula_main)
        self.attempts.append(attempt)

    def add_node_with_meta(
        self,
        node: ExperimentNode,
        *,
        countertest_purpose: str = "competition",
        countertest_expected: str = "positive",
    ) -> None:
        self.add_node(node)
        self.node_complexity[node.experiment_id] = extract_ast_complexity(node.formula_main)
        self.node_countertest_meta[node.experiment_id] = {
            "purpose": countertest_purpose,
            "expected": countertest_expected,
        }

    def trajectory_summary(self) -> dict[str, Any]:
        total_attempts = len(self.attempts)
        accepted_attempts = sum(1 for a in self.attempts if a.status == "accepted")
        rejected_attempts = sum(1 for a in self.attempts if a.status.startswith("rejected_"))
        early_stop_attempts = sum(1 for a in self.attempts if a.status == "early_stop")

        # Count failure recoveries: rounds where retry_index > 0 eventually succeeded
        rounds_with_reject = {a.round_index for a in self.attempts if a.status.startswith("rejected_")}
        rounds_recovered = {
            a.round_index for a in self.attempts if a.status == "accepted" and a.round_index in rounds_with_reject
        }

        distinct_skeletons = len({n.skeleton_sig for n in self.nodes if n.skeleton_sig})
        evidence_followups = sum(
            1 for n in self.nodes[1:] if n.parent_id is not None and bool((n.evidence_trigger or "").strip())
        )
        # Invalid complexification: child has strictly higher AST depth/branches than parent AND worse exploration full_ic
        invalid_complex = 0
        for n in self.nodes:
            if not n.parent_id:
                continue
            p = self.get_node(n.parent_id)
            if p is None:
                continue
            cn = self.node_complexity.get(n.experiment_id) or extract_ast_complexity(n.formula_main)
            cp = self.node_complexity.get(p.experiment_id) or extract_ast_complexity(p.formula_main)
            more_complex = (
                cn.get("ast_depth", 0) > cp.get("ast_depth", 0)
                or cn.get("conditional_branches", 0) > cp.get("conditional_branches", 0)
                or cn.get("operator_count", 0) >= cp.get("operator_count", 0) + 4
            )
            fn_ic = n.main_result.get("full_ic")
            fp_ic = p.main_result.get("full_ic")
            if more_complex and isinstance(fn_ic, (int, float)) and isinstance(fp_ic, (int, float)) and fn_ic <= fp_ic:
                invalid_complex += 1

        return {
            "research_id": self.research_id,
            "harness_id": self.harness_id,
            "mode": self.mode,
            "total_model_attempts": total_attempts,
            "accepted_attempts": accepted_attempts,
            "rejected_attempts": rejected_attempts,
            "early_stop_attempts": early_stop_attempts,
            "valid_experiments": len(self.nodes),
            "distinct_mechanisms": distinct_skeletons,
            "evidence_based_followups": evidence_followups,
            "rounds_with_rejection": len(rounds_with_reject),
            "rounds_recovered_after_rejection": len(rounds_recovered),
            "recovery_success_rate": round(len(rounds_recovered) / len(rounds_with_reject), 4) if rounds_with_reject else None,
            "invalid_complexification_count": invalid_complex,
            "total_attempt_cost_cny": round(sum(a.cost_cny for a in self.attempts), 6),
            "total_prompt_tokens": sum(a.prompt_tokens for a in self.attempts),
            "total_completion_tokens": sum(a.completion_tokens for a in self.attempts),
            "rejection_breakdown": {
                st: sum(1 for a in self.attempts if a.status == st)
                for st in sorted({a.status for a in self.attempts if a.status.startswith("rejected_")})
            },
        }

    def to_dict(self) -> dict[str, Any]:
        base = super().to_dict()
        base["harness_id"] = self.harness_id
        base["attempts"] = [asdict(a) for a in self.attempts]
        base["node_complexity"] = self.node_complexity
        base["node_countertest_meta"] = self.node_countertest_meta
        base["trajectory_summary"] = self.trajectory_summary()
        return base

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "FullResearchTreeR":
        raw = json.loads(path.read_text(encoding="utf-8"))
        t = cls(
            research_id=raw["research_id"],
            goal=raw["goal"],
            mode=raw.get("mode", "multi_round"),
            harness_id=raw.get("harness_id", "Q0"),
        )
        t.created_utc = raw.get("created_utc", t.created_utc)
        t.selected_experiment_id = raw.get("selected_experiment_id")
        t.stop_reason = raw.get("stop_reason")
        t.memory = raw.get("memory", t.memory)
        t.sealed_holdout_record = raw.get("sealed_holdout_record")
        t.node_complexity = raw.get("node_complexity", {})
        t.node_countertest_meta = raw.get("node_countertest_meta", {})
        for nd in raw.get("nodes", []):
            t.nodes.append(ExperimentNode(**nd))
        for ad in raw.get("attempts", []):
            t.attempts.append(ProposalAttempt(**ad))
        return t
