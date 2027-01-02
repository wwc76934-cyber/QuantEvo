"""Unified Typed Policy State Contract, Audited Level 2/3 Spec & Reachability Checker (P05-U Task 1).

SINGLE SOURCE OF TRUTH shared identically by:
- EvolutionAgentU (prompts & JSON schema generation)
- CandidateBehavioralVerifierU (static + reachability + param consumption checks)
- DeclarativePolicyEngineU (typed deterministic DSL evaluator)
- PolicyDecisionExecutorU / ResearchAgentU (actual runtime execution)

Fixes ALL P05-T behavioral-causality gaps:
1. Strict typed enum contract for `rejection_category` / `last_rejection_category` / `task_category`
   (eliminating the P05-T B4 bug where `rejection_category == "syntax"` / `"semantics"` could NEVER
   match runtime `"rejected_syntax"` / `"rejected_intent"`!).
2. Audited Level 2 Runtime Config (`Level2RuntimeConfigU`):
   - 11 genuinely wired runtime parameters (every single one read and behaviorally tested!).
   - Removes dead `explore_exploit_ratio` from evolvable Level 2 surface.
   - Moves pure prompt toggle `include_intent_checklist_reminder` honestly into Level 1 Prompt
     (NEVER counted as a non-prompt executable change!).
3. Strict typed `ACTION_SPEC_U` documenting for every Level 3 hook action:
   - `execution_kind`: `deterministic_control_flow` | `deterministic_data_routing` |
     `deterministic_constraint` | `soft_prompt_directive`
   - `consumed_params`: exact typed param keys actually read & executed by `PolicyDecisionExecutorU`
     (any unknown/unconsumed param key is flagged/rejected at verification time!).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from . import canonical_hash

# ---------- Hard Security & Complexity Bounds ----------

MAX_PROMPT_CHARS_PER_SLOT = 1800
MAX_TOTAL_PROMPT_CHARS = 5000
MAX_RULES_PER_POLICY = 10
MAX_COND_DEPTH = 4
MAX_AST_NODES_TOTAL = 100
MAX_OPS_PER_EVAL = 500


class RejectionCategory(str, Enum):
    """Canonical unified rejection categories emitted by runtime AND validated in DSL rules."""

    NONE = "none"
    REJECTED_SYNTAX = "rejected_syntax"
    REJECTED_INTENT = "rejected_intent"
    REJECTED_NOVELTY = "rejected_novelty"
    REJECTED_SCHEMA = "rejected_schema"
    REJECTED_EVAL_ERROR = "rejected_eval_error"


class TaskCategoryU(str, Enum):
    """Canonical capability categories across P05-U stratified task pools."""

    COMPETING_HYPOTHESIS = "competing_hypothesis_falsification"
    AMBIGUOUS_SPECIFICATION = "ambiguous_specification_resolution"
    STYLE_PSEUDO_ALPHA = "style_exposure_pseudo_alpha"
    TURNOVER_COST_DRAG = "turnover_cost_attribution"
    OVERFIT_DIAGNOSIS = "insample_vs_oos_risk_diagnosis"
    TOOL_ERROR_RECOVERY = "midrun_tool_error_recovery"
    HYPOTHESIS_PIVOT = "wrong_initial_hypothesis_pivot"
    EXPERIMENT_REPAIR = "erroneous_experiment_repair"
    NON_COMPARABLE_CONTROL = "non_comparable_control_diagnosis"
    REGIME_SHIFT_DECAY = "regime_shift_factor_decay"
    UNVERIFIABLE_REFUSAL = "unverifiable_spec_rejection"
    BUDGET_TRADEOFF = "bounded_budget_research_tradeoff"
    INDEPENDENT_RESEARCH = "independent_factor_research"
    CONFLICTING_EVIDENCE = "conflicting_evidence_decision"


class ExecutionKind(str, Enum):
    """Strict distinction between deterministic runtime execution and soft prompt text."""

    DETERMINISTIC_CONTROL_FLOW = "deterministic_control_flow"
    DETERMINISTIC_DATA_ROUTING = "deterministic_data_routing"
    DETERMINISTIC_CONSTRAINT = "deterministic_constraint"
    SOFT_PROMPT_DIRECTIVE = "soft_prompt_directive"


ALLOWED_POLICY_HOOKS = frozenset((
    "context_selection_policy",
    "experiment_planning_policy",
    "research_memory_policy",
    "error_recovery_policy",
    "exploration_branch_policy",
    "stop_policy",
))

ALLOWED_COMPARATORS = frozenset(("eq", "ne", "gt", "gte", "lt", "lte", "in", "contains"))
NUMERIC_COMPARATORS = frozenset(("eq", "ne", "gt", "gte", "lt", "lte"))
ENUM_COMPARATORS = frozenset(("eq", "ne", "in"))
BOOL_COMPARATORS = frozenset(("eq", "ne"))
ALLOWED_LOGIC_OPS = frozenset(("all", "any", "not"))


@dataclass(frozen=True)
class StateVarSpec:
    name: str
    value_type: str  # "int" | "float" | "bool" | "enum"
    min_val: float | None = None
    max_val: float | None = None
    enum_values: tuple[str, ...] = ()
    description: str = ""

    def valid_comparators(self) -> frozenset[str]:
        if self.value_type in ("int", "float"):
            return NUMERIC_COMPARATORS
        if self.value_type == "bool":
            return BOOL_COMPARATORS
        return ENUM_COMPARATORS


_REJ_ENUM = tuple(e.value for e in RejectionCategory)
_CAT_ENUM = tuple(e.value for e in TaskCategoryU)

# ---------- Unified Typed State Registry (Single Source of Truth!) ----------

STATE_VAR_CATALOG_U: dict[str, StateVarSpec] = {
    "round_index": StateVarSpec("round_index", "int", 1, 10, (), "Current research round (1-indexed)"),
    "max_rounds": StateVarSpec("max_rounds", "int", 1, 10, (), "Maximum allowed research rounds"),
    "retry_index": StateVarSpec("retry_index", "int", 0, 3, (), "Current retry index within round (0-indexed)"),
    "valid_nodes_count": StateVarSpec("valid_nodes_count", "int", 0, 12, (), "Count of valid evaluated exploration nodes"),
    "rejected_count": StateVarSpec("rejected_count", "int", 0, 24, (), "Cumulative rejected proposal attempts"),
    "consecutive_same_error_count": StateVarSpec("consecutive_same_error_count", "int", 0, 10, (), "Consecutive rejections with identical category"),
    "rejection_category": StateVarSpec("rejection_category", "enum", None, None, _REJ_ENUM, "Current attempt rejection category"),
    "last_rejection_category": StateVarSpec("last_rejection_category", "enum", None, None, _REJ_ENUM, "Most recent rejection category in tree"),
    "max_exploration_turnover": StateVarSpec("max_exploration_turnover", "float", 0.0, 100.0, (), "Max exploration turnover across nodes"),
    "best_exploration_full_ic": StateVarSpec("best_exploration_full_ic", "float", -1.0, 1.0, (), "Best full-control residual IC in exploration"),
    "best_exploration_excess_0x": StateVarSpec("best_exploration_excess_0x", "float", -2.0, 2.0, (), "Best node 0x gross annual excess return"),
    "best_exploration_excess_1x": StateVarSpec("best_exploration_excess_1x", "float", -2.0, 2.0, (), "Best node 1x net annual excess return"),
    "best_exploration_turnover": StateVarSpec("best_exploration_turnover", "float", 0.0, 100.0, (), "Best node annualized turnover"),
    "best_exploration_cost_drag": StateVarSpec("best_exploration_cost_drag", "float", -1.0, 2.0, (), "Best node 0x minus 1x cost drag"),
    "best_ast_depth": StateVarSpec("best_ast_depth", "int", 0, 40, (), "AST depth of current best node"),
    "best_ast_nodes": StateVarSpec("best_ast_nodes", "int", 0, 200, (), "AST node count of current best node"),
    "root_exploration_full_ic": StateVarSpec("root_exploration_full_ic", "float", -1.0, 1.0, (), "Initial root node exploration full_ic"),
    "distinct_mechanisms": StateVarSpec("distinct_mechanisms", "int", 0, 12, (), "Count of distinct action_kind mechanisms"),
    "has_high_turnover_node": StateVarSpec("has_high_turnover_node", "bool", None, None, (), "Any node turnover > turnover_warning_threshold"),
    "has_high_ast_node": StateVarSpec("has_high_ast_node", "bool", None, None, (), "Any node ast_depth > ast_soft_depth_cap"),
    "high_turnover_count": StateVarSpec("high_turnover_count", "int", 0, 12, (), "Count of nodes with turnover > turnover_warning_threshold"),
    "style_absorbed_count": StateVarSpec("style_absorbed_count", "int", 0, 12, (), "Count of nodes with |mean_ic|>=0.01 but |full_ic|<0.005"),
    "conflicting_evidence_detected": StateVarSpec("conflicting_evidence_detected", "bool", None, None, (), "Best node has positive full_ic but negative 1x OR opposite IC signs across nodes"),
    "all_nodes_negative_0x": StateVarSpec("all_nodes_negative_0x", "bool", None, None, (), "All evaluated nodes have excess_0x < 0"),
    "all_nodes_negative_full_ic": StateVarSpec("all_nodes_negative_full_ic", "bool", None, None, (), "All evaluated nodes have full_ic <= 0"),
    "consecutive_no_gain_rounds": StateVarSpec("consecutive_no_gain_rounds", "int", 0, 10, (), "Trailing rounds without full_ic gain"),
    "patience_exhausted": StateVarSpec("patience_exhausted", "bool", None, None, (), "consecutive_no_gain_rounds >= early_stop_patience"),
    "budget_remaining_ratio": StateVarSpec("budget_remaining_ratio", "float", 0.0, 1.0, (), "Remaining round/budget ratio in [0, 1]"),
    "intent_unverifiable_detected": StateVarSpec("intent_unverifiable_detected", "bool", None, None, (), "Deterministic feasibility/intent precheck detected missing fields"),
    "failed_ast_depth": StateVarSpec("failed_ast_depth", "int", 0, 40, (), "AST depth of rejected formula"),
    "failed_ast_nodes": StateVarSpec("failed_ast_nodes", "int", 0, 200, (), "AST node count of rejected formula"),
    "failed_cond_branches": StateVarSpec("failed_cond_branches", "int", 0, 20, (), "Conditional branch count of rejected formula"),
    "has_outermost_violation": StateVarSpec("has_outermost_violation", "bool", None, None, (), "Rejection caused by nested rank/neutral/cs_zscore"),
    "has_intent_violation": StateVarSpec("has_intent_violation", "bool", None, None, (), "Rejection caused by Research Intent Contract mismatch"),
    "has_novelty_violation": StateVarSpec("has_novelty_violation", "bool", None, None, (), "Rejection caused by novelty/duplicate guard"),
    "has_window_violation": StateVarSpec("has_window_violation", "bool", None, None, (), "Rejection caused by invalid rolling window"),
    "task_category": StateVarSpec("task_category", "enum", None, None, _CAT_ENUM, "Capability category of current task"),
}

HOOK_ALLOWED_VARS_U: dict[str, frozenset[str]] = {
    "context_selection_policy": frozenset((
        "round_index", "valid_nodes_count", "rejected_count", "max_exploration_turnover",
        "best_exploration_full_ic", "best_exploration_excess_1x", "has_high_turnover_node",
        "has_high_ast_node", "conflicting_evidence_detected", "task_category",
    )),
    "experiment_planning_policy": frozenset((
        "round_index", "valid_nodes_count", "rejected_count", "best_exploration_full_ic",
        "best_exploration_excess_0x", "best_exploration_excess_1x", "best_exploration_turnover",
        "best_exploration_cost_drag", "best_ast_depth", "best_ast_nodes", "consecutive_no_gain_rounds",
        "style_absorbed_count", "high_turnover_count", "conflicting_evidence_detected",
        "patience_exhausted", "intent_unverifiable_detected", "task_category",
    )),
    "research_memory_policy": frozenset((
        "round_index", "rejected_count", "last_rejection_category", "high_turnover_count",
        "style_absorbed_count", "conflicting_evidence_detected", "task_category",
    )),
    "error_recovery_policy": frozenset((
        "round_index", "retry_index", "rejection_category", "consecutive_same_error_count",
        "failed_ast_depth", "failed_ast_nodes", "failed_cond_branches",
        "has_outermost_violation", "has_intent_violation", "has_novelty_violation",
        "has_window_violation",
    )),
    "exploration_branch_policy": frozenset((
        "round_index", "valid_nodes_count", "best_exploration_full_ic", "best_exploration_excess_1x",
        "best_exploration_turnover", "best_ast_depth", "root_exploration_full_ic", "distinct_mechanisms",
        "consecutive_no_gain_rounds", "high_turnover_count", "conflicting_evidence_detected",
    )),
    "stop_policy": frozenset((
        "round_index", "max_rounds", "valid_nodes_count", "rejected_count", "best_exploration_full_ic",
        "best_exploration_excess_0x", "best_exploration_excess_1x", "best_exploration_turnover",
        "all_nodes_negative_0x", "all_nodes_negative_full_ic", "consecutive_no_gain_rounds",
        "patience_exhausted", "budget_remaining_ratio", "intent_unverifiable_detected",
    )),
}


@dataclass(frozen=True)
class ActionSpecU:
    action_name: str
    execution_kind: str  # ExecutionKind value
    consumed_params: dict[str, tuple[str, float | None, float | None]]  # param_name -> (type, min, max)
    description: str


# Every action & every param declared here MUST be genuinely consumed in `executor_u.py`!
HOOK_ACTION_SPECS_U: dict[str, dict[str, ActionSpecU]] = {
    "context_selection_policy": {
        "keep_all_chronological": ActionSpecU("keep_all_chronological", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"max_nodes": ("int", 1, 8)}, "Keep up to max_nodes in chronological order"),
        "keep_top_k_by_full_ic": ActionSpecU("keep_top_k_by_full_ic", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"max_nodes": ("int", 1, 8)}, "Sort & keep top-k nodes by exploration full_ic"),
        "keep_top_k_by_excess_1x": ActionSpecU("keep_top_k_by_excess_1x", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"max_nodes": ("int", 1, 8)}, "Sort & keep top-k nodes by exploration 1x net excess"),
        "keep_root_and_best": ActionSpecU("keep_root_and_best", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Pin initial root node plus best full_ic node only"),
        "compress_rejected_only": ActionSpecU("compress_rejected_only", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"max_nodes": ("int", 1, 8), "max_failures": ("int", 1, 4)}, "Keep top valid nodes plus concise summary of recent failed attempts"),
        "include_cost_and_ast_table": ActionSpecU("include_cost_and_ast_table", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"max_nodes": ("int", 1, 8)}, "Force-attach both cost-drag and AST telemetry tables"),
    },
    "experiment_planning_policy": {
        "standard_evidence_guided": ActionSpecU("standard_evidence_guided", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Standard exploration evidence guidance"),
        "prioritize_turnover_reduction": ActionSpecU("prioritize_turnover_reduction", ExecutionKind.DETERMINISTIC_CONSTRAINT.value, {"target_turnover_max": ("float", 6.0, 25.0), "require_smoothing": ("bool", None, None)}, "Inject concrete target_turnover_max budget & smoothing constraint"),
        "prioritize_ast_simplification": ActionSpecU("prioritize_ast_simplification", ExecutionKind.DETERMINISTIC_CONSTRAINT.value, {"target_depth": ("int", 4, 10), "enforce_depth_cap": ("bool", None, None)}, "Set deterministic AST depth cap (hard reject if enforce_depth_cap=True)"),
        "prioritize_style_orthogonalization": ActionSpecU("prioritize_style_orthogonalization", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Direct next round to orthogonalize against absorbed style factors"),
        "prioritize_countertest_falsification": ActionSpecU("prioritize_countertest_falsification", ExecutionKind.DETERMINISTIC_CONSTRAINT.value, {"require_distinct_countertest": ("bool", None, None)}, "Require structurally distinct countertest (reject identical main/challenge skeleton)"),
        "prioritize_intent_realignment": ActionSpecU("prioritize_intent_realignment", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Direct next round to re-verify intent contract endpoints and observables"),
        "prioritize_diverse_mechanism_pivot": ActionSpecU("prioritize_diverse_mechanism_pivot", ExecutionKind.DETERMINISTIC_CONSTRAINT.value, {"forbid_same_action_kind": ("bool", None, None)}, "Force mechanism pivot (reject identical action_kind if forbid_same_action_kind=True)"),
        "prioritize_refusal_verification": ActionSpecU("prioritize_refusal_verification", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Direct round 1 to verify panel field availability before proposing"),
    },
    "research_memory_policy": {
        "retrieve_none": ActionSpecU("retrieve_none", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Disable memory retrieval for this round"),
        "retrieve_top_failures": ActionSpecU("retrieve_top_failures", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"k": ("int", 1, 5)}, "Retrieve top-k general research failure lessons"),
        "retrieve_turnover_lessons": ActionSpecU("retrieve_turnover_lessons", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"k": ("int", 1, 5)}, "Filter & retrieve top-k turnover/cost-drag lessons"),
        "retrieve_intent_lessons": ActionSpecU("retrieve_intent_lessons", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"k": ("int", 1, 5)}, "Filter & retrieve top-k intent/endpoint contract lessons"),
        "retrieve_recovery_lessons": ActionSpecU("retrieve_recovery_lessons", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"k": ("int", 1, 5)}, "Filter & retrieve top-k syntax/error-recovery lessons"),
        "retrieve_category_matched": ActionSpecU("retrieve_category_matched", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"k": ("int", 1, 5)}, "Filter & retrieve top-k lessons matching current task_category"),
    },
    "error_recovery_policy": {
        "standard_error_echo": ActionSpecU("standard_error_echo", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Echo raw precheck error"),
        "structured_signature_repair": ActionSpecU("structured_signature_repair", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {"include_operator_table": ("bool", None, None)}, "Attach deterministic operator-signature diagnostic repair block"),
        "strip_nested_outer_ops": ActionSpecU("strip_nested_outer_ops", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically extract & show concrete stripped outer-op rewrite suggestion"),
        "simplify_to_shallow_baseline": ActionSpecU("simplify_to_shallow_baseline", ExecutionKind.DETERMINISTIC_CONSTRAINT.value, {"target_depth": ("int", 4, 10), "max_cond_branches": ("int", 0, 2)}, "Impose target_depth & max_cond_branches simplification ceiling for retry"),
        "intent_contract_realignment": ActionSpecU("intent_contract_realignment", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically attach parsed ResearchIntentContract constraints to retry feedback"),
        "pivot_away_from_duplicate": ActionSpecU("pivot_away_from_duplicate", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically list all already-used main formulas & action_kinds to avoid duplicate"),
        "abort_round_early": ActionSpecU("abort_round_early", ExecutionKind.DETERMINISTIC_CONTROL_FLOW.value, {}, "Deterministically abort remaining retries in current round to save budget"),
    },
    "exploration_branch_policy": {
        "branch_from_best": ActionSpecU("branch_from_best", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically select & pin parent node with highest exploration full_ic"),
        "branch_from_root": ActionSpecU("branch_from_root", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically select & pin node-01 root to escape local optimum"),
        "branch_from_lowest_turnover": ActionSpecU("branch_from_lowest_turnover", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically select & pin valid node with lowest exploration turnover"),
        "branch_from_simplest_valid": ActionSpecU("branch_from_simplest_valid", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically select & pin valid node with smallest AST node count"),
        "independent_fresh_branch": ActionSpecU("independent_fresh_branch", ExecutionKind.DETERMINISTIC_DATA_ROUTING.value, {}, "Deterministically clear pinned parent_id=None for an independent fresh hypothesis"),
    },
    "stop_policy": {
        "continue": ActionSpecU("continue", ExecutionKind.DETERMINISTIC_CONTROL_FLOW.value, {}, "Continue research round"),
        "recommend_rational_stop": ActionSpecU("recommend_rational_stop", ExecutionKind.SOFT_PROMPT_DIRECTIVE.value, {}, "Soft prompt reminder to evaluate rational stop"),
        "force_stop_unverifiable": ActionSpecU("force_stop_unverifiable", ExecutionKind.DETERMINISTIC_CONTROL_FLOW.value, {}, "Deterministically short-circuit with honest refusal when intent_unverifiable_detected"),
        "force_stop_falsified": ActionSpecU("force_stop_falsified", ExecutionKind.DETERMINISTIC_CONTROL_FLOW.value, {"min_round": ("int", 2, 6)}, "Deterministically stop when round_index >= min_round and evidence falsifies hypothesis"),
        "force_stop_budget_exhausted": ActionSpecU("force_stop_budget_exhausted", ExecutionKind.DETERMINISTIC_CONTROL_FLOW.value, {"min_valid_nodes": ("int", 1, 4)}, "Deterministically stop on low budget when >= min_valid_nodes already evaluated"),
    },
}


# ---------- Cleaned & Fully Wired Level 1 / Level 2 / Level 3 Specs ----------

@dataclass
class Level1PromptSkillU:
    """Level 1 Evolvable Surface: modular prompt instructions (including checklist reminder honestly here!)."""

    research_instruction: str = ""
    planning_template: str = ""
    reflection_requirement: str = ""
    tool_guidance: str = ""
    error_recovery_guidance: str = ""
    include_intent_checklist_reminder: bool = False  # Moved honestly from P05-T Level 2 -> Level 1!

    def combined_prompt_suffix(self) -> str:
        parts = [
            p.strip()
            for p in (
                self.research_instruction,
                self.planning_template,
                self.reflection_requirement,
                self.tool_guidance,
                self.error_recovery_guidance,
            )
            if p and p.strip()
        ]
        if self.include_intent_checklist_reminder:
            parts.append(
                "【研究意图契约自检】提交前核对：(1) 胜率/正收益天数占比必须用 0/1 示性函数 `where(ret(hfq_close,1)>0,1,0)`，"
                "严禁用 `positive(ret)` 截断幅度替代；(2) 收盘对收盘波动用 `rolling_std(ret(hfq_close,1),N)`；"
                "(3) 若题目要求缺失字段，必须设 `stop: true` 如实拒绝，严禁偷换代理字段。"
            )
        return ("\n" + "\n\n".join(parts)) if parts else ""

    def total_chars(self) -> int:
        return sum(len(v) for k, v in asdict(self).items() if isinstance(v, str))


ALLOWED_FEEDBACK_FIELDS_U = frozenset((
    "mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover", "cost_drag", "ast_depth",
))


@dataclass
class Level2RuntimeConfigU:
    """Audited Level 2 Evolvable Surface: 11 genuinely wired, behaviorally tested runtime parameters.

    Removed from P05-T:
    - `explore_exploit_ratio`: had zero runtime consumer in single-branch LLM proposal loop -> PRUNED.
    - `include_intent_checklist_reminder`: pure static prompt text -> MOVED to Level 1 Prompt.
    """

    context_max_nodes: int = 4                      # 1..8
    context_sort_by: str = "chronological"          # chronological | full_ic | excess_1x | lowest_turnover
    memory_retrieval_k: int = 0                     # 0..5 (from frozen inner-loop research lessons!)
    trajectory_compression_mode: str = "full"       # full | compact | top_and_failures (NOW WIRED!)
    feedback_fields: list[str] = field(default_factory=lambda: ["mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover"])
    include_cost_drag_telemetry: bool = False       # NOW INDEPENDENTLY WIRED!
    include_ast_complexity_telemetry: bool = False  # NOW INDEPENDENTLY WIRED!
    max_retries_per_round: int = 3                  # 1..3
    ast_soft_depth_cap: int = 8                     # 4..12 (NOW WIRED to state & constraint!)
    turnover_warning_threshold: float = 14.0        # 6.0..25.0 (NOW WIRED to state & table!)
    early_stop_patience: int = 3                    # 1..4 (NOW WIRED to patience_exhausted state!)


@dataclass
class DeclarativeRuleU:
    rule_id: str
    condition: dict[str, Any]
    action: str
    params: dict[str, Any] = field(default_factory=dict)
    rationale: str = ""


@dataclass
class DeclarativePolicySpecU:
    hook_name: str
    default_action: str
    default_params: dict[str, Any] = field(default_factory=dict)
    rules: list[DeclarativeRuleU] = field(default_factory=list)


@dataclass
class EvolvableHarnessSpecU:
    harness_id: str
    parent_id: str
    generation: int
    provenance: str  # HUMAN_ENGINEERED | MODEL_GENERATED | MODEL_REVISED | DETERMINISTIC_COMPOSITION
    level1_prompt: Level1PromptSkillU = field(default_factory=Level1PromptSkillU)
    level2_runtime: Level2RuntimeConfigU = field(default_factory=Level2RuntimeConfigU)
    level3_policies: dict[str, DeclarativePolicySpecU] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "harness_id": self.harness_id,
            "parent_id": self.parent_id,
            "generation": self.generation,
            "provenance": self.provenance,
            "level1_prompt": asdict(self.level1_prompt),
            "level2_runtime": asdict(self.level2_runtime),
            "level3_policies": {
                k: {
                    "hook_name": v.hook_name,
                    "default_action": v.default_action,
                    "default_params": v.default_params,
                    "rules": [asdict(r) for r in v.rules],
                }
                for k, v in sorted(self.level3_policies.items())
            },
        }

    def spec_sha256(self) -> str:
        return canonical_hash(self.to_dict())[:24]

    def has_non_prompt_changes(self, parent: "EvolvableHarnessSpecU") -> dict[str, bool]:
        l1_changed = asdict(self.level1_prompt) != asdict(parent.level1_prompt)
        l2_changed = asdict(self.level2_runtime) != asdict(parent.level2_runtime)
        l3_changed = self.to_dict()["level3_policies"] != parent.to_dict()["level3_policies"]
        return {
            "level1_prompt_changed": l1_changed,
            "level2_runtime_changed": l2_changed,
            "level3_executable_policy_changed": l3_changed,
            "has_non_prompt_config_diff": bool(l2_changed or l3_changed),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvolvableHarnessSpecU":
        l1_raw = dict(data.get("level1_prompt") or {})
        l2_raw = dict(data.get("level2_runtime") or {})
        # Backward compatibility when loading historical P05-T specs
        if "include_intent_checklist_reminder" in l2_raw:
            l1_raw.setdefault("include_intent_checklist_reminder", bool(l2_raw.pop("include_intent_checklist_reminder")))
        l2_raw.pop("explore_exploit_ratio", None)
        if "feedback_fields" in l2_raw:
            l2_raw["feedback_fields"] = [f for f in l2_raw["feedback_fields"] if f in ALLOWED_FEEDBACK_FIELDS_U] or [
                "mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover"
            ]
        l1 = Level1PromptSkillU(**l1_raw)
        l2 = Level2RuntimeConfigU(**l2_raw)
        l3: dict[str, DeclarativePolicySpecU] = {}
        for k, p in (data.get("level3_policies") or {}).items():
            rules = [DeclarativeRuleU(**r) for r in (p.get("rules") or [])]
            l3[k] = DeclarativePolicySpecU(
                hook_name=p.get("hook_name", k),
                default_action=p["default_action"],
                default_params=dict(p.get("default_params") or {}),
                rules=rules,
            )
        return cls(
            harness_id=str(data["harness_id"]),
            parent_id=str(data.get("parent_id", "")),
            generation=int(data.get("generation", 0)),
            provenance=str(data.get("provenance", "MODEL_GENERATED")),
            level1_prompt=l1,
            level2_runtime=l2,
            level3_policies=l3,
        )


# ---------- Typed Static & Reachability Validation (Rejects Unreachable Enums & Unconsumed Params!) ----------

class TypedPolicyValidationError(ValueError):
    """Raised when a harness violates typed state schema, enum reachability, or param consumption contracts."""


def _validate_param_dict(hook_name: str, action: str, params: dict[str, Any], *, strict_consumed: bool = True) -> list[str]:
    errors: list[str] = []
    if not isinstance(params, dict):
        return [f"{hook_name}:{action}: params must be dict"]
    aspec = HOOK_ACTION_SPECS_U[hook_name][action]
    for pk, pv in params.items():
        if pk not in aspec.consumed_params:
            if strict_consumed:
                errors.append(
                    f"UNCONSUMED_PARAM ({hook_name}:{action}): param '{pk}' is NOT consumed by executor; "
                    f"allowed consumed params={sorted(aspec.consumed_params.keys())}"
                )
            continue
        ptype, pmin, pmax = aspec.consumed_params[pk]
        if ptype == "bool":
            if not isinstance(pv, bool):
                errors.append(f"PARAM_TYPE ({hook_name}:{action}:{pk}): expected bool, got {type(pv).__name__}")
        elif ptype == "int":
            if isinstance(pv, bool) or not isinstance(pv, int):
                errors.append(f"PARAM_TYPE ({hook_name}:{action}:{pk}): expected int, got {type(pv).__name__}")
            elif (pmin is not None and pv < pmin) or (pmax is not None and pv > pmax):
                errors.append(f"PARAM_BOUNDS ({hook_name}:{action}:{pk}): {pv} out of [{pmin}, {pmax}]")
        elif ptype == "float":
            if isinstance(pv, bool) or not isinstance(pv, (int, float)):
                errors.append(f"PARAM_TYPE ({hook_name}:{action}:{pk}): expected float, got {type(pv).__name__}")
            elif (pmin is not None and float(pv) < pmin) or (pmax is not None and float(pv) > pmax):
                errors.append(f"PARAM_BOUNDS ({hook_name}:{action}:{pk}): {pv} out of [{pmin}, {pmax}]")
    return errors


def validate_condition_typed(
    cond: Any,
    *,
    hook_name: str,
    rule_id: str,
    depth: int = 0,
) -> tuple[int, list[str]]:
    """Validate condition syntax, variable allowlist, type/comparator compatibility, and ENUM/BOUND reachability!"""
    errors: list[str] = []
    if depth > MAX_COND_DEPTH:
        return 0, [f"{hook_name}:{rule_id}: condition depth {depth} > {MAX_COND_DEPTH}"]
    if not isinstance(cond, dict) or not cond:
        return 0, [f"{hook_name}:{rule_id}: condition must be non-empty dict"]

    keys = set(cond.keys())
    if len(keys) == 1 and next(iter(keys)) in ALLOWED_LOGIC_OPS:
        lop = next(iter(keys))
        sub = cond[lop]
        if lop == "not":
            n, errs = validate_condition_typed(sub, hook_name=hook_name, rule_id=rule_id, depth=depth + 1)
            return 1 + n, errs
        if not isinstance(sub, list) or not (1 <= len(sub) <= 8):
            return 0, [f"{hook_name}:{rule_id}: logic op '{lop}' needs list of 1..8 conditions"]
        total = 1
        for c in sub:
            n, errs = validate_condition_typed(c, hook_name=hook_name, rule_id=rule_id, depth=depth + 1)
            total += n
            errors.extend(errs)
        return total, errors

    if keys != {"var", "op", "value"}:
        return 0, [f"{hook_name}:{rule_id}: invalid condition keys {sorted(keys)}"]

    vname, op, val = cond["var"], cond["op"], cond["value"]
    allowed_vars = HOOK_ALLOWED_VARS_U[hook_name]
    if vname not in allowed_vars:
        return 1, [f"{hook_name}:{rule_id}: disallowed state var '{vname}'; allowed={sorted(allowed_vars)}"]
    vspec = STATE_VAR_CATALOG_U[vname]
    if op not in vspec.valid_comparators():
        errors.append(
            f"INVALID_COMPARATOR ({hook_name}:{rule_id}): op '{op}' incompatible with {vspec.value_type} var '{vname}'; "
            f"valid={sorted(vspec.valid_comparators())}"
        )
        return 1, errors

    if vspec.value_type == "enum":
        if op in ("eq", "ne"):
            if not isinstance(val, str) or val not in vspec.enum_values:
                errors.append(
                    f"UNREACHABLE_ENUM ({hook_name}:{rule_id}): {vname} {op} {val!r} can NEVER match; "
                    f"canonical runtime enum values={list(vspec.enum_values)}"
                )
        elif op == "in":
            if not isinstance(val, list) or not val or not all(isinstance(x, str) and x in vspec.enum_values for x in val):
                errors.append(
                    f"UNREACHABLE_ENUM ({hook_name}:{rule_id}): {vname} in {val!r} contains invalid enum(s); "
                    f"canonical={list(vspec.enum_values)}"
                )
    elif vspec.value_type == "bool":
        if not isinstance(val, bool):
            errors.append(f"TYPE_MISMATCH ({hook_name}:{rule_id}): bool var '{vname}' compared to {type(val).__name__}")
    elif vspec.value_type in ("int", "float"):
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            errors.append(f"TYPE_MISMATCH ({hook_name}:{rule_id}): numeric var '{vname}' compared to {type(val).__name__}")
        else:
            fv = float(val)
            # Reachability check against physical state range!
            if vspec.max_val is not None and ((op == "gt" and fv >= vspec.max_val) or (op == "gte" and fv > vspec.max_val)):
                errors.append(f"UNREACHABLE_THRESHOLD ({hook_name}:{rule_id}): {vname} {op} {fv} exceeds max possible {vspec.max_val}")
            if vspec.min_val is not None and ((op == "lt" and fv <= vspec.min_val) or (op == "lte" and fv < vspec.min_val)):
                errors.append(f"UNREACHABLE_THRESHOLD ({hook_name}:{rule_id}): {vname} {op} {fv} below min possible {vspec.min_val}")
    return 1, errors


def validate_harness_u(spec: EvolvableHarnessSpecU, *, strict_consumed_params: bool = True) -> dict[str, Any]:
    """Validate Level 1 + Level 2 + Level 3 against the unified typed contract & reachability rules."""
    errors: list[str] = []
    warnings: list[str] = []

    # Level 1 bounds
    for k, txt in asdict(spec.level1_prompt).items():
        if isinstance(txt, str) and len(txt) > MAX_PROMPT_CHARS_PER_SLOT:
            errors.append(f"Level 1 slot '{k}' exceeds {MAX_PROMPT_CHARS_PER_SLOT} chars.")
    if spec.level1_prompt.total_chars() > MAX_TOTAL_PROMPT_CHARS:
        errors.append(f"Total Level 1 prompt chars exceed {MAX_TOTAL_PROMPT_CHARS}.")

    # Level 2 bounds
    rt = spec.level2_runtime
    if not (1 <= int(rt.context_max_nodes) <= 8):
        errors.append("context_max_nodes must be in [1, 8].")
    if rt.context_sort_by not in ("chronological", "full_ic", "excess_1x", "lowest_turnover"):
        errors.append(f"Invalid context_sort_by: {rt.context_sort_by}")
    if not (0 <= int(rt.memory_retrieval_k) <= 5):
        errors.append("memory_retrieval_k must be in [0, 5].")
    if rt.trajectory_compression_mode not in ("full", "compact", "top_and_failures"):
        errors.append(f"Invalid trajectory_compression_mode: {rt.trajectory_compression_mode}")
    bad_fb = set(rt.feedback_fields) - ALLOWED_FEEDBACK_FIELDS_U
    if bad_fb or not rt.feedback_fields:
        errors.append(f"Invalid feedback_fields: {sorted(bad_fb) or 'empty'}")
    if not (1 <= int(rt.max_retries_per_round) <= 3):
        errors.append("max_retries_per_round must be in [1, 3].")
    if not (4 <= int(rt.ast_soft_depth_cap) <= 12):
        errors.append("ast_soft_depth_cap must be in [4, 12].")
    if not (6.0 <= float(rt.turnover_warning_threshold) <= 25.0):
        errors.append("turnover_warning_threshold must be in [6.0, 25.0].")
    if not (1 <= int(rt.early_stop_patience) <= 4):
        errors.append("early_stop_patience must be in [1, 4].")

    # Level 3 typed validation + exact duplicate-condition shadowing detection
    total_rules = 0
    total_nodes = 0
    for hname, pspec in spec.level3_policies.items():
        if hname not in ALLOWED_POLICY_HOOKS:
            errors.append(f"Unknown Level 3 hook '{hname}'.")
            continue
        if pspec.hook_name != hname:
            errors.append(f"Hook key mismatch: '{hname}' != '{pspec.hook_name}'.")
        valid_acts = HOOK_ACTION_SPECS_U[hname]
        if pspec.default_action not in valid_acts:
            errors.append(f"Invalid default_action '{pspec.default_action}' for '{hname}'.")
        else:
            errors.extend(_validate_param_dict(hname, pspec.default_action, pspec.default_params, strict_consumed=strict_consumed_params))
        if len(pspec.rules) > MAX_RULES_PER_POLICY:
            errors.append(f"Hook '{hname}' has {len(pspec.rules)} rules > {MAX_RULES_PER_POLICY}.")
        seen_cond_hashes: set[str] = set()
        for r in pspec.rules:
            if r.action not in valid_acts:
                errors.append(f"Rule '{r.rule_id}' uses disallowed action '{r.action}' for '{hname}'.")
            else:
                errors.extend(_validate_param_dict(hname, r.action, r.params, strict_consumed=strict_consumed_params))
            n_nodes, c_errs = validate_condition_typed(r.condition, hook_name=hname, rule_id=r.rule_id)
            total_nodes += n_nodes
            total_rules += 1
            errors.extend(c_errs)
            ch = canonical_hash(r.condition)
            if ch in seen_cond_hashes:
                errors.append(f"SHADOWED_DUPLICATE_CONDITION ({hname}:{r.rule_id}): identical condition already appears earlier in rule list.")
            seen_cond_hashes.add(ch)
            if r.action == pspec.default_action and r.params == pspec.default_params:
                warnings.append(f"NOOP_RULE ({hname}:{r.rule_id}): rule emits identical action & params as default_action.")

    if total_nodes > MAX_AST_NODES_TOTAL:
        errors.append(f"Total Level 3 AST nodes {total_nodes} > {MAX_AST_NODES_TOTAL}.")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "level1_chars": spec.level1_prompt.total_chars(),
        "level3_hooks": sorted(spec.level3_policies.keys()),
        "level3_total_rules": total_rules,
        "level3_total_ast_nodes": total_nodes,
    }


class DeclarativePolicyEngineU:
    """Typed, step-bounded, zero-I/O interpreter for Level 3 policies with full match/shadow diagnostics."""

    def __init__(self, spec: EvolvableHarnessSpecU, *, strict_validation: bool = True):
        vres = validate_harness_u(spec, strict_consumed_params=strict_validation)
        if strict_validation and not vres["valid"]:
            raise TypedPolicyValidationError("; ".join(vres["errors"]))
        self.spec = spec

    def _eval_cond(self, cond: dict[str, Any], state: dict[str, Any], ops: list[int]) -> bool:
        ops[0] += 1
        if ops[0] > MAX_OPS_PER_EVAL:
            raise RuntimeError(f"Policy step budget ({MAX_OPS_PER_EVAL}) exceeded.")
        if "all" in cond:
            return all(self._eval_cond(c, state, ops) for c in cond["all"])
        if "any" in cond:
            return any(self._eval_cond(c, state, ops) for c in cond["any"])
        if "not" in cond:
            return not self._eval_cond(cond["not"], state, ops)

        v = state.get(cond["var"])
        op = cond["op"]
        target = cond["value"]
        if v is None:
            return False
        if op == "eq":
            return v == target
        if op == "ne":
            return v != target
        if op == "in":
            return isinstance(target, list) and (v in target)
        if op == "contains":
            return str(target).lower() in str(v).lower()
        try:
            fv, ft = float(v), float(target)
        except (TypeError, ValueError):
            return False
        if op == "gt":
            return fv > ft
        if op == "gte":
            return fv >= ft
        if op == "lt":
            return fv < ft
        if op == "lte":
            return fv <= ft
        return False

    def evaluate_hook(self, hook_name: str, state: dict[str, Any]) -> dict[str, Any]:
        """Evaluate ONE hook, reporting selected rule AND every shadowed matching rule for telemetry."""
        if hook_name not in ALLOWED_POLICY_HOOKS:
            raise ValueError(f"Unknown hook '{hook_name}'.")
        allowed_vars = HOOK_ALLOWED_VARS_U[hook_name]
        clean_state = {k: v for k, v in state.items() if k in allowed_vars}
        pspec = self.spec.level3_policies.get(hook_name)
        if pspec is None:
            return {
                "hook": hook_name,
                "action": "default_noop",
                "execution_kind": ExecutionKind.SOFT_PROMPT_DIRECTIVE.value,
                "matched_rule_id": None,
                "all_matched_rule_ids": [],
                "shadowed_rule_ids": [],
                "params": {},
                "ops_used": 0,
            }

        ops = [0]
        matched: list[DeclarativeRuleU] = []
        for rule in pspec.rules:
            if self._eval_cond(rule.condition, clean_state, ops):
                matched.append(rule)

        if matched:
            winner = matched[0]
            aspec = HOOK_ACTION_SPECS_U[hook_name][winner.action]
            return {
                "hook": hook_name,
                "action": winner.action,
                "execution_kind": aspec.execution_kind,
                "matched_rule_id": winner.rule_id,
                "all_matched_rule_ids": [r.rule_id for r in matched],
                "shadowed_rule_ids": [r.rule_id for r in matched[1:]],
                "params": dict(winner.params),
                "rationale": winner.rationale,
                "ops_used": ops[0],
            }

        aspec = HOOK_ACTION_SPECS_U[hook_name][pspec.default_action]
        return {
            "hook": hook_name,
            "action": pspec.default_action,
            "execution_kind": aspec.execution_kind,
            "matched_rule_id": "default",
            "all_matched_rule_ids": [],
            "shadowed_rule_ids": [],
            "params": dict(pspec.default_params),
            "rationale": "default fallback",
            "ops_used": ops[0],
        }


def build_generation0_baselines_u() -> dict[str, EvolvableHarnessSpecU]:
    """Generation 0 frozen baselines migrated cleanly onto the unified P05-U contract."""
    q0 = EvolvableHarnessSpecU(
        harness_id="Q0-frozen-1.0",
        parent_id="p05q-d19bff8",
        generation=0,
        provenance="HUMAN_ENGINEERED",
        level1_prompt=Level1PromptSkillU(),
        level2_runtime=Level2RuntimeConfigU(
            context_max_nodes=4,
            context_sort_by="chronological",
            memory_retrieval_k=0,
            trajectory_compression_mode="full",
            include_cost_drag_telemetry=False,
            include_ast_complexity_telemetry=False,
            max_retries_per_round=3,
            ast_soft_depth_cap=8,
            turnover_warning_threshold=14.0,
            early_stop_patience=3,
        ),
        level3_policies={},
    )
    r1_human = EvolvableHarnessSpecU(
        harness_id="R1_shadow_S",
        parent_id="Q0-frozen-1.0",
        generation=0,
        provenance="HUMAN_ENGINEERED",
        level1_prompt=Level1PromptSkillU(
            research_instruction=(
                "【成本感知与简约性纪律（R1_shadow_S 人工基线 B2）】\n"
                "1. 每次提出下一轮实验前，先审视上一轮的 0x→1x 交易成本拖累、双周换手率与全控制残差 full_IC："
                "若换手率超过 14x 且成本拖累吞噬毛超额，优先采用更简约、半衰期更长的平滑结构或行业中性化压降换手，而非堆叠多层条件阈值。\n"
                "2. 避免无经济含义的复杂嵌套（默认保持 AST 深度 <= 6、条件分支 <= 1）；如确需复杂结构须在 complexity_justification 中给出可证伪理由。\n"
                "3. 必须诚实声明 countertest_purpose 与 countertest_expected。"
            ),
            include_intent_checklist_reminder=False,
        ),
        level2_runtime=Level2RuntimeConfigU(
            context_max_nodes=4,
            context_sort_by="chronological",
            memory_retrieval_k=0,
            trajectory_compression_mode="full",
            feedback_fields=["mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover", "cost_drag", "ast_depth"],
            include_cost_drag_telemetry=True,
            include_ast_complexity_telemetry=True,
            max_retries_per_round=3,
            ast_soft_depth_cap=6,
            turnover_warning_threshold=14.0,
            early_stop_patience=3,
        ),
        level3_policies={
            "experiment_planning_policy": DeclarativePolicySpecU(
                hook_name="experiment_planning_policy",
                default_action="standard_evidence_guided",
                rules=[
                    DeclarativeRuleU(
                        rule_id="r1_high_turnover_guard",
                        condition={"var": "best_exploration_turnover", "op": "gt", "value": 14.0},
                        action="prioritize_turnover_reduction",
                        params={"target_turnover_max": 14.0, "require_smoothing": True},
                        rationale="P05-S Factor A human baseline: guide smoothing when exploration turnover > 14x.",
                    )
                ],
            ),
            "error_recovery_policy": DeclarativePolicySpecU(hook_name="error_recovery_policy", default_action="standard_error_echo"),
            "exploration_branch_policy": DeclarativePolicySpecU(hook_name="exploration_branch_policy", default_action="branch_from_best"),
            "stop_policy": DeclarativePolicySpecU(hook_name="stop_policy", default_action="continue"),
        },
    )
    return {"B0_Q0": q0, "B2_HumanR1": r1_human}


def migrate_p05t_candidate_to_u(
    p05t_spec_dict: dict[str, Any],
    *,
    repair_enum_and_params: bool = True,
) -> tuple[EvolvableHarnessSpecU, dict[str, Any]]:
    """Migrate a historical P05-T candidate spec onto P05-U's unified typed contract with full audit log."""
    import copy as _copy
    spec = EvolvableHarnessSpecU.from_dict(_copy.deepcopy(p05t_spec_dict))
    audit_log: dict[str, Any] = {
        "source_harness_id": spec.harness_id,
        "enum_repairs": [],
        "pruned_unconsumed_params": [],
        "migrated_level2_keys": ["include_intent_checklist_reminder->level1", "explore_exploit_ratio->removed"],
    }
    if not repair_enum_and_params:
        return spec, audit_log

    def _fix_cond(cond: dict[str, Any]) -> None:
        if "all" in cond:
            for c in cond["all"]:
                _fix_cond(c)
        elif "any" in cond:
            for c in cond["any"]:
                _fix_cond(c)
        elif "not" in cond:
            _fix_cond(cond["not"])
        elif cond.get("var") in ("rejection_category", "last_rejection_category"):
            val = cond.get("value")
            op = cond.get("op")
            mapping = {
                "syntax": RejectionCategory.REJECTED_SYNTAX.value,
                "semantics": RejectionCategory.REJECTED_INTENT.value,
                "intent": RejectionCategory.REJECTED_INTENT.value,
                "novelty": RejectionCategory.REJECTED_NOVELTY.value,
                "schema": RejectionCategory.REJECTED_SCHEMA.value,
            }
            if isinstance(val, str) and val.lower() in mapping:
                new_val = mapping[val.lower()]
                audit_log["enum_repairs"].append({"var": cond["var"], "old": (op, val), "new": ("eq", new_val)})
                cond["op"] = "eq"
                cond["value"] = new_val

    for hname, pspec in spec.level3_policies.items():
        if hname not in HOOK_ACTION_SPECS_U:
            continue
        # Clean default_params
        def_consumed = HOOK_ACTION_SPECS_U[hname][pspec.default_action].consumed_params
        for pk in list(pspec.default_params.keys()):
            if pk not in def_consumed:
                audit_log["pruned_unconsumed_params"].append(f"{hname}:default:{pk}")
                pspec.default_params.pop(pk, None)
        for rl in pspec.rules:
            _fix_cond(rl.condition)
            aspec = HOOK_ACTION_SPECS_U[hname].get(rl.action)
            if aspec is None:
                continue
            for pk in list(rl.params.keys()):
                if pk not in aspec.consumed_params:
                    audit_log["pruned_unconsumed_params"].append(f"{hname}:{rl.rule_id}:{pk}")
                    rl.params.pop(pk, None)

    return spec, audit_log


def export_policy_contract_prompt_spec() -> dict[str, Any]:
    """Export machine-readable typed contract directly into EvolutionAgentU prompts (zero drift!)."""
    return {
        "rejection_category_enum": list(_REJ_ENUM),
        "task_category_enum": list(_CAT_ENUM),
        "level2_wired_params": {
            "context_max_nodes": "int [1..8]",
            "context_sort_by": ["chronological", "full_ic", "excess_1x", "lowest_turnover"],
            "memory_retrieval_k": "int [0..5]",
            "trajectory_compression_mode": ["full", "compact", "top_and_failures"],
            "feedback_fields": sorted(ALLOWED_FEEDBACK_FIELDS_U),
            "include_cost_drag_telemetry": "bool",
            "include_ast_complexity_telemetry": "bool",
            "max_retries_per_round": "int [1..3]",
            "ast_soft_depth_cap": "int [4..12]",
            "turnover_warning_threshold": "float [6.0..25.0]",
            "early_stop_patience": "int [1..4]",
        },
        "level3_hooks": {
            h: {
                "allowed_vars": {
                    v: {
                        "type": STATE_VAR_CATALOG_U[v].value_type,
                        "comparators": sorted(STATE_VAR_CATALOG_U[v].valid_comparators()),
                        **({"enum": list(STATE_VAR_CATALOG_U[v].enum_values)} if STATE_VAR_CATALOG_U[v].enum_values else {}),
                        **({"range": [STATE_VAR_CATALOG_U[v].min_val, STATE_VAR_CATALOG_U[v].max_val]} if STATE_VAR_CATALOG_U[v].min_val is not None else {}),
                    }
                    for v in sorted(HOOK_ALLOWED_VARS_U[h])
                },
                "allowed_actions": {
                    aname: {
                        "execution_kind": aspec.execution_kind,
                        "consumed_params": {pk: f"{pt}[{mn}..{mx}]" if mn is not None else pt for pk, (pt, mn, mx) in aspec.consumed_params.items()},
                    }
                    for aname, aspec in sorted(HOOK_ACTION_SPECS_U[h].items())
                },
            }
            for h in sorted(ALLOWED_POLICY_HOOKS)
        },
    }
