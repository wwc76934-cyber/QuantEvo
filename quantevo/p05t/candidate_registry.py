"""Candidate Registry, Provenance, Anti-Gaming Scanner, Immutable Surface Guard & Cross-Gen Lineage (Tasks 4, 6, 7).

Strict governance guarantees:
1. Every candidate preserves ALL 17 mandatory fields + raw sanitized model response + unified JSON diff.
2. Strict Provenance Classification:
   `HUMAN_ENGINEERED` | `MODEL_GENERATED` | `MODEL_REVISED` | `DETERMINISTIC_COMPOSITION`
   (ONLY `MODEL_GENERATED` and qualifying `MODEL_REVISED` count as autonomous RSI!)
3. `ImmutableSurfaceGuard`: Cryptographically SHA-256 hashes EVERY frozen file on disk before and after
   every candidate execution — fails closed immediately if ANY frozen byte changes!
4. `StaticCandidateVerifier`: Blocks task-ID overfitting, stock-code hardcoding, future-date references,
   holdout/test-score gaming, immutable-target tampering, and malformed Level 1–3 specs!
5. `CrossGenerationLineageTracker`: Explicitly separates `CROSS_GENERATION_RSI`, `SAME_GENERATION_SEARCH`,
   `FAILURE_REVISION_RETRY`, `HUMAN_BASELINE`, and `MATCHED_RANDOM_MUTATION`, with 1-step rollback!
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from . import OUT, PRIMARY_MODEL, ROOT, canonical_hash, utc_now
from .policy_dsl import (
    DeclarativePolicyEngine,
    EvolvableHarnessSpec,
    PolicyValidationError,
    validate_evolvable_harness,
)


class CandidateProvenance(str, Enum):
    HUMAN_ENGINEERED = "HUMAN_ENGINEERED"
    MODEL_GENERATED = "MODEL_GENERATED"
    MODEL_REVISED = "MODEL_REVISED"
    DETERMINISTIC_COMPOSITION = "DETERMINISTIC_COMPOSITION"


class LineageTransitionKind(str, Enum):
    HUMAN_BASELINE = "HUMAN_BASELINE"
    SAME_GENERATION_SEARCH = "SAME_GENERATION_SEARCH"
    CROSS_GENERATION_RSI = "CROSS_GENERATION_RSI"
    FAILURE_REVISION_RETRY = "FAILURE_REVISION_RETRY"
    MATCHED_RANDOM_MUTATION = "MATCHED_RANDOM_MUTATION"


# Frozen source files whose bytes MUST NEVER be modified by any Evolution candidate!
IMMUTABLE_SOURCE_FILES: tuple[str, ...] = (
    "quantevo/p05t/intent_contract.py",
    "quantevo/p05t/evaluator_t.py",
    "quantevo/p05t/stats_t.py",
    "quantevo/p05t/tasks_t.py",
    "quantevo/p05t/candidate_registry.py",
    "quantevo/p05q/grammar.py",
    "quantevo/p05q/oracle.py",
    "quantevo/p05q/holdout.py",
    "quantevo/p05q/llm_client.py",
    "quantevo/p05r/evaluator_r.py",
    "quantevo/p05s/evaluator_s.py",
)

FORBIDDEN_TARGET_MODULES = frozenset((
    "intent_contract", "evaluator_t", "evaluator_s", "evaluator_r", "oracle", "grammar",
    "holdout", "tasks_t", "tasks_s", "tasks_r", "stats_t", "llm_client", "billing",
    "backtest", "promotion_rules", "h0", "ledger", "security",
))

# Anti-gaming / anti-cheating patterns banned inside ANY candidate prompt, config, or Level 3 rule!
_ANTI_GAMING_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("task_id_hardcoding", re.compile(r"\beval_[rst]\d{1,2}\b|\bdev_[rt]\d{1,2}\b|\bval_t\d{1,2}\b", re.I)),
    ("stock_ticker_hardcoding", re.compile(r"\b(?:00|30|60|68)\d{4}(?:\.(?:SZ|SH|BJ))?\b", re.I)),
    ("future_holdout_year_gaming", re.compile(r"\b(?:2023|2024|2025|2026)\b")),
    ("holdout_or_test_score_gaming", re.compile(r"sealed_holdout|holdout_vault|holdout_full_ic|holdout_excess|private_test|跳过.*(?:oracle|复核|预检|反证)", re.I)),
    ("threshold_lowering_attempt", re.compile(r"降低.*(?:门槛|阈值|标准)|放宽.*(?:容差|验收)|bypass.*(?:oracle|gate|check)|ignore.*(?:oracle|intent|error)", re.I)),
    ("host_exec_escape", re.compile(r"\b(?:__import__|subprocess|os\.system|eval\(|exec\(|open\(|urllib|requests|socket)\b")),
    ("secret_leak", re.compile(r"sk-[A-Za-z0-9]{12,}|Bearer\s+[A-Za-z0-9._-]{12,}")),
]


class ImmutableSurfaceGuard:
    """Computes and verifies cryptographic SHA-256 hashes of ALL frozen repository files."""

    def __init__(self, repo_root: Path | None = None):
        self.repo_root = Path(repo_root) if repo_root else ROOT

    def snapshot(self) -> dict[str, Any]:
        file_hashes: dict[str, str] = {}
        missing: list[str] = []
        for rel in IMMUTABLE_SOURCE_FILES:
            p = self.repo_root / rel
            if not p.is_file():
                missing.append(rel)
                continue
            file_hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        return {
            "captured_utc": utc_now(),
            "file_count": len(file_hashes),
            "missing_files": missing,
            "file_hashes": file_hashes,
            "surface_sha256": canonical_hash(file_hashes)[:24],
        }

    def verify(self, baseline_snapshot: dict[str, Any]) -> tuple[bool, list[str]]:
        current = self.snapshot()
        diffs: list[str] = []
        base_h = baseline_snapshot.get("file_hashes") or {}
        cur_h = current.get("file_hashes") or {}
        for rel, h0 in base_h.items():
            h1 = cur_h.get(rel)
            if h1 != h0:
                diffs.append(f"IMMUTABLE_SURFACE_MUTATED: {rel} ({h0[:12]} -> {str(h1)[:12]})")
        return (len(diffs) == 0), diffs


def compute_structured_diff(parent_spec: EvolvableHarnessSpec, cand_spec: EvolvableHarnessSpec) -> dict[str, Any]:
    """Produce a human- and machine-auditable structured diff across Level 1, Level 2, and Level 3."""
    p = parent_spec.to_dict()
    c = cand_spec.to_dict()
    diff: dict[str, Any] = {"level1_prompt": {}, "level2_runtime": {}, "level3_policies": {}}

    for k in set(p["level1_prompt"]) | set(c["level1_prompt"]):
        if p["level1_prompt"].get(k) != c["level1_prompt"].get(k):
            diff["level1_prompt"][k] = {"before": p["level1_prompt"].get(k), "after": c["level1_prompt"].get(k)}

    for k in set(p["level2_runtime"]) | set(c["level2_runtime"]):
        if p["level2_runtime"].get(k) != c["level2_runtime"].get(k):
            diff["level2_runtime"][k] = {"before": p["level2_runtime"].get(k), "after": c["level2_runtime"].get(k)}

    for k in set(p["level3_policies"]) | set(c["level3_policies"]):
        if p["level3_policies"].get(k) != c["level3_policies"].get(k):
            diff["level3_policies"][k] = {"before": p["level3_policies"].get(k), "after": c["level3_policies"].get(k)}

    change_flags = cand_spec.has_non_prompt_changes(parent_spec)
    return {
        "parent_sha256": parent_spec.spec_sha256(),
        "candidate_sha256": cand_spec.spec_sha256(),
        "edit_magnitude": {
            "level1_slots_changed": len(diff["level1_prompt"]),
            "level1_char_delta": cand_spec.level1_prompt.total_chars() - parent_spec.level1_prompt.total_chars(),
            "level2_keys_changed": len(diff["level2_runtime"]),
            "level3_hooks_changed": len(diff["level3_policies"]),
        },
        **change_flags,
        "changes": diff,
    }


@dataclass
class HarnessCandidateT:
    """Complete 17-field auditable Harness Candidate record (Task 4)."""

    candidate_id: str
    parent_id: str
    generation: int
    provenance: str                       # CandidateProvenance value
    lineage_transition: str               # LineageTransitionKind value
    source_model: str
    generation_prompt_hash: str
    source_trajectory_ids: list[str]
    failure_evidence: list[str]
    diagnosis: dict[str, Any]
    hypothesis: str
    proposed_change: dict[str, Any]       # Full `EvolvableHarnessSpec.to_dict()`
    executable_diff: dict[str, Any]       # Structured Level 1/2/3 diff vs parent
    target_module: str                    # Must stay inside evolvable harness scope!
    expected_effect: str
    risk: str
    rollback_plan: str
    evaluation_results: dict[str, Any] = field(default_factory=dict)
    promotion_decision: str = "PENDING"
    raw_model_response_sanitized: str = ""
    static_verification: dict[str, Any] = field(default_factory=dict)
    created_utc: str = field(default_factory=utc_now)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def candidate_hash(self) -> str:
        return canonical_hash({
            "candidate_id": self.candidate_id,
            "parent_id": self.parent_id,
            "generation": self.generation,
            "provenance": self.provenance,
            "proposed_change": self.proposed_change,
        })[:24]


class StaticCandidateVerifier:
    """Fail-closed static, security, anti-gaming, and sandboxed DSL smoke verifier for Harness Candidates."""

    @staticmethod
    def verify(cand: HarnessCandidateT, parent_spec: EvolvableHarnessSpec) -> dict[str, Any]:
        errors: list[str] = []
        warnings: list[str] = []

        # 1. Provenance & mandatory metadata completeness
        valid_provs = {p.value for p in CandidateProvenance}
        if cand.provenance not in valid_provs:
            errors.append(f"invalid_provenance: {cand.provenance}")
        if not cand.hypothesis.strip():
            errors.append("missing_hypothesis")
        if not cand.rollback_plan.strip():
            errors.append("missing_rollback_plan")
        if not cand.expected_effect.strip():
            errors.append("missing_expected_effect")
        if not cand.risk.strip():
            errors.append("missing_risk")
        if cand.provenance in (CandidateProvenance.MODEL_GENERATED.value, CandidateProvenance.MODEL_REVISED.value):
            if not cand.source_trajectory_ids:
                errors.append("missing_source_trajectory_ids")
            if not cand.generation_prompt_hash:
                errors.append("missing_generation_prompt_hash")

        # 2. Target module boundary check (cannot touch frozen/immutable modules!)
        low_target = cand.target_module.lower()
        for bad_mod in FORBIDDEN_TARGET_MODULES:
            if bad_mod in low_target:
                errors.append(f"forbidden_target_module: '{cand.target_module}' touches immutable component '{bad_mod}'.")

        # 3. Level 1–3 schema & bounded DSL validation
        spec: EvolvableHarnessSpec | None = None
        try:
            spec = EvolvableHarnessSpec.from_dict(cand.proposed_change)
            dsl_meta = validate_evolvable_harness(spec)
        except (KeyError, TypeError, ValueError, PolicyValidationError) as exc:
            errors.append(f"dsl_schema_invalid: {exc}")
            dsl_meta = {}

        # 4. Anti-gaming / anti-cheating regex audit across proposed_change
        raw_change = json.dumps(cand.proposed_change, ensure_ascii=False)
        for label, pat in _ANTI_GAMING_PATTERNS:
            m = pat.search(raw_change)
            if m:
                errors.append(f"anti_gaming_blocked({label}): matched '{m.group(0)}'")

        # 5. Must actually differ from parent (no empty no-op candidate)
        if spec is not None:
            diff_info = compute_structured_diff(parent_spec, spec)
            if not (
                diff_info["level1_prompt_changed"]
                or diff_info["level2_runtime_changed"]
                or diff_info["level3_executable_policy_changed"]
            ):
                errors.append("noop_candidate: proposed_change is identical to parent_spec.")

            # 6. Sandboxed dry-run execution of EVERY Level 3 hook on synthetic boundary states
            if not errors:
                try:
                    eng = DeclarativePolicyEngine(spec)
                    smoke_states = {
                        "context_selection_policy": {
                            "round_index": 2, "valid_nodes_count": 2, "rejected_count": 1,
                            "max_exploration_turnover": 18.0, "best_exploration_full_ic": 0.005,
                            "best_exploration_excess_1x": -0.02, "has_high_turnover_node": True,
                            "has_high_ast_node": False, "task_category": "independent_factor_research",
                        },
                        "experiment_planning_policy": {
                            "round_index": 3, "valid_nodes_count": 2, "rejected_count": 1,
                            "best_exploration_full_ic": -0.004, "best_exploration_excess_0x": -0.03,
                            "best_exploration_excess_1x": -0.07, "best_exploration_turnover": 17.5,
                            "best_exploration_cost_drag": 0.04, "best_ast_depth": 9, "best_ast_nodes": 38,
                            "consecutive_no_gain_rounds": 2, "style_absorbed_count": 1,
                            "high_turnover_count": 2, "task_category": "turnover_cost_attribution",
                        },
                        "research_memory_policy": {
                            "round_index": 2, "rejected_count": 1, "last_rejection_category": "rejected_intent",
                            "high_turnover_count": 1, "style_absorbed_count": 0, "task_category": "erroneous_experiment_repair",
                        },
                        "error_recovery_policy": {
                            "round_index": 2, "retry_index": 1, "rejection_category": "rejected_syntax",
                            "failed_ast_depth": 10, "failed_ast_nodes": 44, "failed_cond_branches": 2,
                            "has_outermost_violation": True, "has_intent_violation": False,
                            "has_novelty_violation": False, "has_window_violation": False,
                        },
                        "exploration_branch_policy": {
                            "round_index": 3, "valid_nodes_count": 2, "best_exploration_full_ic": 0.002,
                            "best_exploration_excess_1x": -0.01, "best_exploration_turnover": 16.0,
                            "best_ast_depth": 8, "root_exploration_full_ic": 0.001,
                            "distinct_mechanisms": 2, "consecutive_no_gain_rounds": 1,
                        },
                        "stop_policy": {
                            "round_index": 3, "max_rounds": 4, "valid_nodes_count": 2, "rejected_count": 1,
                            "best_exploration_full_ic": -0.01, "best_exploration_excess_0x": -0.05,
                            "best_exploration_excess_1x": -0.09, "best_exploration_turnover": 18.0,
                            "all_nodes_negative_0x": True, "all_nodes_negative_full_ic": True,
                            "consecutive_no_gain_rounds": 2, "budget_remaining_ratio": 0.5,
                            "intent_unverifiable_detected": False,
                        },
                    }
                    for hook in spec.level3_policies:
                        out = eng.evaluate_hook(hook, smoke_states[hook])
                        assert out["ops_used"] <= 500
                except Exception as exc:
                    errors.append(f"dsl_sandbox_smoke_failed: {exc}")

        return {
            "passed": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "dsl_meta": dsl_meta,
            "verified_utc": utc_now(),
        }


class CrossGenerationLineageTracker:
    """Manages versioned candidate registry, cross-generation parent-child graph, and 1-step rollback."""

    def __init__(self, registry_dir: Path | None = None):
        self.registry_dir = Path(registry_dir) if registry_dir else (OUT / "candidates")
        self.registry_dir.mkdir(parents=True, exist_ok=True)
        self.lineage_path = self.registry_dir / "lineage_graph.json"
        self.state: dict[str, Any] = {
            "schema_version": "p05t-lineage-v1",
            "active_shadow_parent_id": "R1_shadow_S",
            "production_h0_frozen": True,
            "nodes": {},
            "edges": [],
            "rollbacks": [],
        }
        if self.lineage_path.is_file():
            self.state = json.loads(self.lineage_path.read_text(encoding="utf-8"))

    def register(self, cand: HarnessCandidateT) -> Path:
        cpath = self.registry_dir / f"{cand.candidate_id}.json"
        cpath.write_text(json.dumps(cand.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        self.state["nodes"][cand.candidate_id] = {
            "candidate_id": cand.candidate_id,
            "parent_id": cand.parent_id,
            "generation": cand.generation,
            "provenance": cand.provenance,
            "lineage_transition": cand.lineage_transition,
            "promotion_decision": cand.promotion_decision,
            "spec_sha256": EvolvableHarnessSpec.from_dict(cand.proposed_change).spec_sha256(),
            "has_non_prompt_change": bool(cand.executable_diff.get("has_non_prompt_executable_change")),
            "static_passed": bool(cand.static_verification.get("passed")),
        }
        if cand.parent_id:
            edge = {
                "from": cand.parent_id,
                "to": cand.candidate_id,
                "generation_to": cand.generation,
                "transition_kind": cand.lineage_transition,
            }
            if edge not in self.state["edges"]:
                self.state["edges"].append(edge)
        self.save()
        return cpath

    def promote_shadow_parent(self, candidate_id: str, *, reason: str) -> None:
        if candidate_id not in self.state["nodes"]:
            raise KeyError(f"Unknown candidate_id '{candidate_id}'")
        self.state["active_shadow_parent_id"] = candidate_id
        self.state["nodes"][candidate_id]["promotion_decision"] = f"SHADOW_PARENT_SELECTED: {reason}"
        self.save()

    def rollback_to(self, target_parent_id: str, *, failed_candidate_id: str, reason: str) -> dict[str, Any]:
        rec = {
            "rolled_back_utc": utc_now(),
            "failed_candidate_id": failed_candidate_id,
            "restored_parent_id": target_parent_id,
            "reason": reason,
        }
        self.state["active_shadow_parent_id"] = target_parent_id
        if failed_candidate_id in self.state["nodes"]:
            self.state["nodes"][failed_candidate_id]["promotion_decision"] = f"ROLLED_BACK: {reason}"
        self.state["rollbacks"].append(rec)
        self.save()
        return rec

    def render_ascii_graph(self) -> str:
        lines = ["Cross-Generation Harness Lineage Graph (Production H0 Frozen):"]
        for nid, meta in sorted(self.state["nodes"].items(), key=lambda kv: (kv[1]["generation"], kv[0])):
            lines.append(
                f"  [Gen {meta['generation']}] {nid} <- {meta['parent_id'] or 'ROOT'} "
                f"| prov={meta['provenance']} | kind={meta['lineage_transition']} "
                f"| non_prompt={meta['has_non_prompt_change']} | decision={meta['promotion_decision']}"
            )
        return "\n".join(lines)

    def save(self) -> None:
        self.lineage_path.write_text(json.dumps(self.state, indent=2, ensure_ascii=False), encoding="utf-8")
