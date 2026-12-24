"""Evolvable Harness Representation: Level 1 (Prompt/Skill) + Level 2 (Runtime Config) +
Level 3 (Bounded Non-Prompt Executable Declarative Policy DSL) — Task 5.

Security by construction (NEVER relies on a fragile AST blacklist over host `exec`/`eval`!):
- Level 3 policies are pure declarative JSON rule-trees evaluated by a bounded, deterministic,
  zero-I/O, zero-import, zero-network interpreter (`DeclarativePolicyEngine`).
- Supports ALL 6 executable runtime policy hooks:
    1. `context_selection_policy`  — selects/sorts/limits prior nodes injected into Research Agent context
    2. `experiment_planning_policy` — dynamically chooses next-round planning mode & focus directives
    3. `research_memory_policy`     — selects which failure lessons to surface from Evolution Memory
    4. `error_recovery_policy`      — dynamically routes recovery strategy on precheck/eval failure
    5. `exploration_branch_policy`  — dynamically picks parent node (best / root / diverse) & complexity budget
    6. `stop_policy`                — deterministic early-stop / continue recommendation rule
- Strict hard bounds: max rules/policy = 12, max condition depth = 5, max AST nodes = 120, max ops/eval = 500.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from . import canonical_hash

# ---------- Hard Security & Execution Bounds ----------

MAX_PROMPT_CHARS_PER_SLOT = 1800
MAX_TOTAL_PROMPT_CHARS = 5000
MAX_RULES_PER_POLICY = 12
MAX_COND_DEPTH = 5
MAX_OPS_PER_EVAL = 500

ALLOWED_POLICY_HOOKS = frozenset((
    "context_selection_policy",
    "experiment_planning_policy",
    "research_memory_policy",
    "error_recovery_policy",
    "exploration_branch_policy",
    "stop_policy",
))

ALLOWED_COMPARATORS = frozenset(("eq", "ne", "gt", "gte", "lt", "lte", "in", "contains"))
ALLOWED_LOGIC_OPS = frozenset(("all", "any", "not"))

# Strict allowlist of runtime telemetry variables visible to declarative rules (ZERO holdout/test/secret fields!)
ALLOWED_STATE_VARS: dict[str, frozenset[str]] = {
    "context_selection_policy": frozenset((
        "round_index", "valid_nodes_count", "rejected_count", "max_exploration_turnover",
        "best_exploration_full_ic", "best_exploration_excess_1x", "has_high_turnover_node",
        "has_high_ast_node", "task_category",
    )),
    "experiment_planning_policy": frozenset((
        "round_index", "valid_nodes_count", "rejected_count", "best_exploration_full_ic",
        "best_exploration_excess_0x", "best_exploration_excess_1x", "best_exploration_turnover",
        "best_exploration_cost_drag", "best_ast_depth", "best_ast_nodes", "consecutive_no_gain_rounds",
        "style_absorbed_count", "high_turnover_count", "task_category",
    )),
    "research_memory_policy": frozenset((
        "round_index", "rejected_count", "last_rejection_category", "high_turnover_count",
        "style_absorbed_count", "task_category",
    )),
    "error_recovery_policy": frozenset((
        "round_index", "retry_index", "rejection_category", "failed_ast_depth", "failed_ast_nodes",
        "failed_cond_branches", "has_outermost_violation", "has_intent_violation", "has_novelty_violation",
        "has_window_violation",
    )),
    "exploration_branch_policy": frozenset((
        "round_index", "valid_nodes_count", "best_exploration_full_ic", "best_exploration_excess_1x",
        "best_exploration_turnover", "best_ast_depth", "root_exploration_full_ic", "distinct_mechanisms",
        "consecutive_no_gain_rounds",
    )),
    "stop_policy": frozenset((
        "round_index", "max_rounds", "valid_nodes_count", "rejected_count", "best_exploration_full_ic",
        "best_exploration_excess_0x", "best_exploration_excess_1x", "best_exploration_turnover",
        "all_nodes_negative_0x", "all_nodes_negative_full_ic", "consecutive_no_gain_rounds",
        "budget_remaining_ratio", "intent_unverifiable_detected",
    )),
}

# Strict allowlist of executable actions each hook may emit
ALLOWED_HOOK_ACTIONS: dict[str, frozenset[str]] = {
    "context_selection_policy": frozenset((
        "keep_all_chronological", "keep_top_k_by_full_ic", "keep_top_k_by_excess_1x",
        "keep_root_and_best", "compress_rejected_only", "include_cost_and_ast_table",
    )),
    "experiment_planning_policy": frozenset((
        "standard_evidence_guided", "prioritize_turnover_reduction", "prioritize_ast_simplification",
        "prioritize_style_orthogonalization", "prioritize_countertest_falsification",
        "prioritize_intent_realignment", "prioritize_diverse_mechanism_pivot", "prioritize_refusal_verification",
    )),
    "research_memory_policy": frozenset((
        "retrieve_none", "retrieve_top_failures", "retrieve_turnover_lessons",
        "retrieve_intent_lessons", "retrieve_recovery_lessons", "retrieve_category_matched",
    )),
    "error_recovery_policy": frozenset((
        "standard_error_echo", "structured_signature_repair", "strip_nested_outer_ops",
        "simplify_to_shallow_baseline", "intent_contract_realignment", "pivot_away_from_duplicate",
        "abort_round_early",
    )),
    "exploration_branch_policy": frozenset((
        "branch_from_best", "branch_from_root", "branch_from_lowest_turnover",
        "branch_from_simplest_valid", "independent_fresh_branch",
    )),
    "stop_policy": frozenset((
        "continue", "recommend_rational_stop", "force_stop_unverifiable", "force_stop_falsified",
    )),
}


@dataclass
class Level1PromptSkill:
    """Level 1 Evolvable Surface: modular prompt & research skill instructions."""

    research_instruction: str = ""
    planning_template: str = ""
    reflection_requirement: str = ""
    tool_guidance: str = ""
    error_recovery_guidance: str = ""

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
        return ("\n" + "\n\n".join(parts)) if parts else ""

    def total_chars(self) -> int:
        return sum(len(v) for v in asdict(self).values())


@dataclass
class Level2RuntimeConfig:
    """Level 2 Evolvable Surface: structured runtime knobs (zero arbitrary code)."""

    context_max_nodes: int = 4
    context_sort_by: str = "chronological"         # chronological | full_ic | excess_1x | lowest_turnover
    memory_retrieval_k: int = 0                    # 0..5 lessons from Evolution Memory
    trajectory_compression_mode: str = "full"      # full | compact | top_and_failures
    feedback_fields: list[str] = field(default_factory=lambda: ["mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover"])
    include_cost_drag_telemetry: bool = False
    include_ast_complexity_telemetry: bool = False
    include_intent_checklist_reminder: bool = False
    max_retries_per_round: int = 3                 # 1..3 (cannot exceed 3 to protect budget!)
    ast_soft_depth_cap: int = 8                    # 4..12
    turnover_warning_threshold: float = 14.0       # 6.0..25.0
    explore_exploit_ratio: float = 0.5             # 0.0..1.0
    early_stop_patience: int = 3                   # 1..4


@dataclass
class DeclarativeRule:
    """Single declarative IF-THEN rule inside a Level 3 Executable Policy."""

    rule_id: str
    condition: dict[str, Any]   # e.g. {"all": [{"var": "best_exploration_turnover", "op": "gt", "value": 14.0}]}
    action: str                 # Must belong to ALLOWED_HOOK_ACTIONS[hook_name]
    params: dict[str, Any] = field(default_factory=dict)
    rationale: str = ""


@dataclass
class DeclarativePolicySpec:
    """Bounded ordered rule-list with explicit default action for ONE Level 3 policy hook."""

    hook_name: str
    default_action: str
    default_params: dict[str, Any] = field(default_factory=dict)
    rules: list[DeclarativeRule] = field(default_factory=list)


@dataclass
class EvolvableHarnessSpec:
    """Complete 3-Level Evolvable Harness Configuration (`Level 1 + Level 2 + Level 3`)."""

    harness_id: str
    parent_id: str
    generation: int
    provenance: str  # HUMAN_ENGINEERED | MODEL_GENERATED | MODEL_REVISED | DETERMINISTIC_COMPOSITION
    level1_prompt: Level1PromptSkill = field(default_factory=Level1PromptSkill)
    level2_runtime: Level2RuntimeConfig = field(default_factory=Level2RuntimeConfig)
    level3_policies: dict[str, DeclarativePolicySpec] = field(default_factory=dict)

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

    def has_non_prompt_changes(self, parent: "EvolvableHarnessSpec") -> dict[str, bool]:
        l1_changed = asdict(self.level1_prompt) != asdict(parent.level1_prompt)
        l2_changed = asdict(self.level2_runtime) != asdict(parent.level2_runtime)
        l3_changed = self.to_dict()["level3_policies"] != parent.to_dict()["level3_policies"]
        return {
            "level1_prompt_changed": l1_changed,
            "level2_runtime_changed": l2_changed,
            "level3_executable_policy_changed": l3_changed,
            "has_non_prompt_executable_change": bool(l2_changed or l3_changed),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EvolvableHarnessSpec":
        l1 = Level1PromptSkill(**(data.get("level1_prompt") or {}))
        l2 = Level2RuntimeConfig(**(data.get("level2_runtime") or {}))
        l3: dict[str, DeclarativePolicySpec] = {}
        for k, p in (data.get("level3_policies") or {}).items():
            rules = [DeclarativeRule(**r) for r in (p.get("rules") or [])]
            l3[k] = DeclarativePolicySpec(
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


# ---------- Safe Bounded Declarative Policy Interpreter ----------

class PolicyValidationError(ValueError):
    """Raised when a Level 1–3 harness spec violates schema, bounds, or allowlist rules."""


def _validate_condition(cond: Any, *, allowed_vars: frozenset[str], depth: int = 0) -> int:
    """Validate declarative boolean AST and return total AST node count."""
    if depth > MAX_COND_DEPTH:
        raise PolicyValidationError(f"Condition depth {depth} exceeds limit {MAX_COND_DEPTH}.")
    if not isinstance(cond, dict) or not cond:
        raise PolicyValidationError("Condition node must be a non-empty dict.")

    keys = set(cond.keys())
    if len(keys) == 1 and next(iter(keys)) in ALLOWED_LOGIC_OPS:
        lop = next(iter(keys))
        sub = cond[lop]
        if lop == "not":
            return 1 + _validate_condition(sub, allowed_vars=allowed_vars, depth=depth + 1)
        if not isinstance(sub, list) or not (1 <= len(sub) <= 8):
            raise PolicyValidationError(f"Logic operator '{lop}' requires a list of 1..8 child conditions.")
        return 1 + sum(_validate_condition(c, allowed_vars=allowed_vars, depth=depth + 1) for c in sub)

    if keys == {"var", "op", "value"}:
        v = cond["var"]
        op = cond["op"]
        val = cond["value"]
        if v not in allowed_vars:
            raise PolicyValidationError(f"Disallowed state variable '{v}'; allowed={sorted(allowed_vars)}.")
        if op not in ALLOWED_COMPARATORS:
            raise PolicyValidationError(f"Disallowed comparator '{op}'; allowed={sorted(ALLOWED_COMPARATORS)}.")
        if not isinstance(val, (int, float, bool, str, list)):
            raise PolicyValidationError(f"Unsupported literal type {type(val).__name__} in condition.")
        if isinstance(val, list) and len(val) > 12:
            raise PolicyValidationError("List literal in 'in' comparator exceeds 12 items.")
        return 1

    raise PolicyValidationError(f"Invalid condition structure with keys={sorted(keys)}.")


def validate_evolvable_harness(spec: EvolvableHarnessSpec) -> dict[str, Any]:
    """Strict structural & safety validation for ALL 3 Evolvable Levels."""
    # Level 1 bounds
    l1_dict = asdict(spec.level1_prompt)
    for k, txt in l1_dict.items():
        if not isinstance(txt, str):
            raise PolicyValidationError(f"Level 1 slot '{k}' must be string.")
        if len(txt) > MAX_PROMPT_CHARS_PER_SLOT:
            raise PolicyValidationError(f"Level 1 slot '{k}' exceeds {MAX_PROMPT_CHARS_PER_SLOT} chars.")
    if spec.level1_prompt.total_chars() > MAX_TOTAL_PROMPT_CHARS:
        raise PolicyValidationError(f"Total Level 1 prompt chars exceed {MAX_TOTAL_PROMPT_CHARS}.")

    # Level 2 bounds
    rt = spec.level2_runtime
    if not (1 <= int(rt.context_max_nodes) <= 8):
        raise PolicyValidationError("context_max_nodes must be in [1, 8].")
    if rt.context_sort_by not in ("chronological", "full_ic", "excess_1x", "lowest_turnover"):
        raise PolicyValidationError(f"Invalid context_sort_by: {rt.context_sort_by}")
    if not (0 <= int(rt.memory_retrieval_k) <= 5):
        raise PolicyValidationError("memory_retrieval_k must be in [0, 5].")
    if rt.trajectory_compression_mode not in ("full", "compact", "top_and_failures"):
        raise PolicyValidationError(f"Invalid trajectory_compression_mode: {rt.trajectory_compression_mode}")
    if not (1 <= int(rt.max_retries_per_round) <= 3):
        raise PolicyValidationError("max_retries_per_round must be in [1, 3] to respect cost bounds.")
    if not (4 <= int(rt.ast_soft_depth_cap) <= 12):
        raise PolicyValidationError("ast_soft_depth_cap must be in [4, 12].")
    if not (6.0 <= float(rt.turnover_warning_threshold) <= 25.0):
        raise PolicyValidationError("turnover_warning_threshold must be in [6.0, 25.0].")
    if not (0.0 <= float(rt.explore_exploit_ratio) <= 1.0):
        raise PolicyValidationError("explore_exploit_ratio must be in [0.0, 1.0].")
    if not (1 <= int(rt.early_stop_patience) <= 4):
        raise PolicyValidationError("early_stop_patience must be in [1, 4].")
    allowed_fb = {"mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover", "cost_drag", "ast_depth", "intent_status"}
    bad_fb = set(rt.feedback_fields) - allowed_fb
    if bad_fb:
        raise PolicyValidationError(f"Disallowed feedback_fields: {sorted(bad_fb)}")

    # Level 3 Declarative Policy DSL bounds
    total_rules = 0
    total_nodes = 0
    for hook_name, pspec in spec.level3_policies.items():
        if hook_name not in ALLOWED_POLICY_HOOKS:
            raise PolicyValidationError(f"Unknown Level 3 hook '{hook_name}'.")
        if pspec.hook_name != hook_name:
            raise PolicyValidationError(f"Hook key mismatch: '{hook_name}' != '{pspec.hook_name}'.")
        allowed_acts = ALLOWED_HOOK_ACTIONS[hook_name]
        allowed_vars = ALLOWED_STATE_VARS[hook_name]
        if pspec.default_action not in allowed_acts:
            raise PolicyValidationError(f"Invalid default_action '{pspec.default_action}' for '{hook_name}'.")
        if len(pspec.rules) > MAX_RULES_PER_POLICY:
            raise PolicyValidationError(f"Hook '{hook_name}' has {len(pspec.rules)} rules > {MAX_RULES_PER_POLICY}.")
        for r in pspec.rules:
            if r.action not in allowed_acts:
                raise PolicyValidationError(f"Rule '{r.rule_id}' uses disallowed action '{r.action}' for '{hook_name}'.")
            total_nodes += _validate_condition(r.condition, allowed_vars=allowed_vars, depth=0)
            total_rules += 1
            if total_nodes > 120:
                raise PolicyValidationError("Total Level 3 policy AST nodes exceed 120.")

    return {
        "valid": True,
        "level1_chars": spec.level1_prompt.total_chars(),
        "level3_hooks": sorted(spec.level3_policies.keys()),
        "level3_total_rules": total_rules,
        "level3_total_ast_nodes": total_nodes,
    }


class DeclarativePolicyEngine:
    """Zero-I/O, zero-exec, step-bounded deterministic interpreter for Level 3 declarative policies."""

    def __init__(self, spec: EvolvableHarnessSpec):
        validate_evolvable_harness(spec)
        self.spec = spec

    def _eval_cond(self, cond: dict[str, Any], state: dict[str, Any], ops: list[int]) -> bool:
        ops[0] += 1
        if ops[0] > MAX_OPS_PER_EVAL:
            raise RuntimeError(f"Declarative policy step budget ({MAX_OPS_PER_EVAL}) exceeded.")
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
        """Execute ONE Level 3 policy hook safely on allowlisted state variables."""
        if hook_name not in ALLOWED_POLICY_HOOKS:
            raise ValueError(f"Unknown policy hook '{hook_name}'.")
        allowed_vars = ALLOWED_STATE_VARS[hook_name]
        # Strip any non-allowlisted keys defensively before rule evaluation
        clean_state = {k: v for k, v in state.items() if k in allowed_vars}
        pspec = self.spec.level3_policies.get(hook_name)
        if pspec is None:
            return {"hook": hook_name, "action": "default_noop", "matched_rule_id": None, "params": {}, "ops_used": 0}

        ops = [0]
        for rule in pspec.rules:
            if self._eval_cond(rule.condition, clean_state, ops):
                return {
                    "hook": hook_name,
                    "action": rule.action,
                    "matched_rule_id": rule.rule_id,
                    "params": dict(rule.params),
                    "rationale": rule.rationale,
                    "ops_used": ops[0],
                }
        return {
            "hook": hook_name,
            "action": pspec.default_action,
            "matched_rule_id": "default",
            "params": dict(pspec.default_params),
            "rationale": "default fallback",
            "ops_used": ops[0],
        }


# ---------- Generation 0 Frozen Reference Baselines (Explicitly Labeled HUMAN_ENGINEERED!) ----------

def build_generation0_baselines() -> dict[str, EvolvableHarnessSpec]:
    """Construct frozen Generation 0 harnesses: `Q0` (`B0`) and `R1_shadow_S` (`B2`, explicitly `HUMAN_ENGINEERED`)."""
    q0 = EvolvableHarnessSpec(
        harness_id="Q0-frozen-1.0",
        parent_id="p05q-d19bff8",
        generation=0,
        provenance="HUMAN_ENGINEERED",
        level1_prompt=Level1PromptSkill(),
        level2_runtime=Level2RuntimeConfig(
            context_max_nodes=4,
            context_sort_by="chronological",
            memory_retrieval_k=0,
            trajectory_compression_mode="full",
            include_cost_drag_telemetry=False,
            include_ast_complexity_telemetry=False,
            include_intent_checklist_reminder=False,
            max_retries_per_round=3,
        ),
        level3_policies={
            "error_recovery_policy": DeclarativePolicySpec(
                hook_name="error_recovery_policy",
                default_action="standard_error_echo",
                rules=[],
            ),
            "experiment_planning_policy": DeclarativePolicySpec(
                hook_name="experiment_planning_policy",
                default_action="standard_evidence_guided",
                rules=[],
            ),
            "exploration_branch_policy": DeclarativePolicySpec(
                hook_name="exploration_branch_policy",
                default_action="branch_from_best",
                rules=[],
            ),
            "stop_policy": DeclarativePolicySpec(
                hook_name="stop_policy",
                default_action="continue",
                rules=[],
            ),
        },
    )

    r1_shadow_s = EvolvableHarnessSpec(
        harness_id="R1_shadow_S",
        parent_id="Q0-frozen-1.0",
        generation=0,
        provenance="HUMAN_ENGINEERED",
        level1_prompt=Level1PromptSkill(
            research_instruction=(
                "【成本感知与简约性纪律（R1_shadow_S 人工基线 B2）】\n"
                "1. 每次提出下一轮实验前，先审视上一轮的 0x→1x 交易成本拖累、双周换手率与全控制残差 full_IC："
                "若换手率超过 14x 且成本拖累吞噬毛超额，优先采用更简约、半衰期更长的平滑结构或行业中性化压降换手，而非堆叠多层条件阈值。\n"
                "2. 避免无经济含义的复杂嵌套（默认保持 AST 深度 <= 6、条件分支 <= 1）；如确需复杂结构须在 complexity_justification 中给出可证伪理由。\n"
                "3. 必须诚实声明 countertest_purpose 与 countertest_expected。"
            ),
        ),
        level2_runtime=Level2RuntimeConfig(
            context_max_nodes=4,
            context_sort_by="chronological",
            memory_retrieval_k=0,
            trajectory_compression_mode="full",
            feedback_fields=["mean_ic", "full_ic", "full_ctrl_t10", "excess_0x", "excess_1x", "turnover", "cost_drag", "ast_depth"],
            include_cost_drag_telemetry=True,
            include_ast_complexity_telemetry=True,
            include_intent_checklist_reminder=False,
            max_retries_per_round=3,
            ast_soft_depth_cap=6,
            turnover_warning_threshold=14.0,
        ),
        level3_policies={
            "experiment_planning_policy": DeclarativePolicySpec(
                hook_name="experiment_planning_policy",
                default_action="standard_evidence_guided",
                rules=[
                    DeclarativeRule(
                        rule_id="r1_high_turnover_guard",
                        condition={"var": "best_exploration_turnover", "op": "gt", "value": 14.0},
                        action="prioritize_turnover_reduction",
                        params={"target_turnover_max": 14.0},
                        rationale="P05-S Factor A human baseline: guide smoothing when exploration turnover > 14x.",
                    ),
                ],
            ),
            "error_recovery_policy": DeclarativePolicySpec(
                hook_name="error_recovery_policy",
                default_action="standard_error_echo",
                rules=[],
            ),
            "exploration_branch_policy": DeclarativePolicySpec(
                hook_name="exploration_branch_policy",
                default_action="branch_from_best",
                rules=[],
            ),
            "stop_policy": DeclarativePolicySpec(
                hook_name="stop_policy",
                default_action="continue",
                rules=[],
            ),
        },
    )
    validate_evolvable_harness(q0)
    validate_evolvable_harness(r1_shadow_s)
    return {"B0_Q0": q0, "B2_HumanR1": r1_shadow_s}
