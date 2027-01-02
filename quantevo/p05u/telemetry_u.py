"""Evolution Behavioral Telemetry & Non-Trigger Root-Cause Diagnostics (P05-U Task 3).

Tracks EVERY link in the causal chain:
  rule registered -> eligible -> condition matched -> action selected ->
  action applied (with consumed params) -> observable behavior changed vs parent ->
  recovery/outcome & intervention cost.

Explicitly separates INHERITED parent rules from AUTONOMOUS NEW rules (NEVER crediting inherited
parent rules as autonomous evolution gains!) and diagnoses EXACT reasons why rules did not trigger
so `EvolutionAgentU` can revise thresholds, fix dead rules, or delete useless overhead.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .policy_contract_u import (
    HOOK_ACTION_SPECS_U,
    DeclarativeRuleU,
    EvolvableHarnessSpecU,
    validate_condition_typed,
)


class NonTriggerReason(str):
    UNREACHABLE_CONDITION = "unreachable_condition"
    MISSING_INPUT_FIELD = "missing_input_field"
    ENUM_MISMATCH = "enum_mismatch"
    THRESHOLD_TOO_HIGH = "threshold_too_high"
    SHADOWED_BY_EARLIER_RULE = "shadowed_by_earlier_rule"
    ACTION_UNIMPLEMENTED = "action_unimplemented"
    INSUFFICIENT_STATE_SAMPLES = "insufficient_state_samples"
    DUPLICATE_NOOP_ACTION = "duplicate_noop_action"
    PARAMS_UNCONSUMED = "params_unconsumed"


@dataclass
class RuleTelemetryRecord:
    hook_name: str
    rule_id: str
    is_inherited: bool
    action: str
    execution_kind: str
    eligible_count: int = 0
    condition_matched_count: int = 0
    shadowed_count: int = 0
    action_selected_count: int = 0
    action_applied_count: int = 0
    behavior_changed_count: int = 0
    successful_recovery_count: int = 0
    failed_recovery_count: int = 0
    intervention_cost_cny: float = 0.0
    non_trigger_reasons: list[str] = field(default_factory=list)


class BehavioralTelemetryTrackerU:
    """Tracks complete per-rule and aggregate behavioral telemetry for ONE candidate vs its parent."""

    def __init__(self, *, candidate: EvolvableHarnessSpecU, parent: EvolvableHarnessSpecU):
        self.candidate = candidate
        self.parent = parent
        self.parent_rule_map: dict[tuple[str, str], DeclarativeRuleU] = {}
        for hname, pspec in parent.level3_policies.items():
            for r in pspec.rules:
                self.parent_rule_map[(hname, r.rule_id)] = r

        self.rules: dict[tuple[str, str], RuleTelemetryRecord] = {}
        self.inherited_rule_count = 0
        self.new_rule_count = 0
        self.total_hook_evaluations = 0
        self.level2_behavior_diffs: dict[str, int] = {}

        for hname, pspec in candidate.level3_policies.items():
            for r in pspec.rules:
                pr = self.parent_rule_map.get((hname, r.rule_id))
                is_inh = (pr is not None and pr.condition == r.condition and pr.action == r.action and pr.params == r.params)
                if is_inh:
                    self.inherited_rule_count += 1
                else:
                    self.new_rule_count += 1
                aspec = HOOK_ACTION_SPECS_U.get(hname, {}).get(r.action)
                ekind = aspec.execution_kind if aspec else "unknown"
                rec = RuleTelemetryRecord(
                    hook_name=hname,
                    rule_id=r.rule_id,
                    is_inherited=is_inh,
                    action=r.action,
                    execution_kind=ekind,
                )
                # Pre-tag static non-trigger reasons if any
                _, c_errs = validate_condition_typed(r.condition, hook_name=hname, rule_id=r.rule_id)
                for e in c_errs:
                    if "UNREACHABLE_ENUM" in e:
                        rec.non_trigger_reasons.append(NonTriggerReason.ENUM_MISMATCH)
                    elif "UNREACHABLE_THRESHOLD" in e:
                        rec.non_trigger_reasons.append(NonTriggerReason.UNREACHABLE_CONDITION)
                if r.action == pspec.default_action and r.params == pspec.default_params:
                    rec.non_trigger_reasons.append(NonTriggerReason.DUPLICATE_NOOP_ACTION)
                if aspec is None:
                    rec.non_trigger_reasons.append(NonTriggerReason.ACTION_UNIMPLEMENTED)
                elif any(pk not in aspec.consumed_params for pk in (r.params or {})):
                    rec.non_trigger_reasons.append(NonTriggerReason.PARAMS_UNCONSUMED)
                self.rules[(hname, r.rule_id)] = rec

    def record_hook_evaluation(
        self,
        *,
        hook_name: str,
        decision: dict[str, Any],
        action_applied: bool,
        behavior_changed_vs_parent: bool,
        intervention_cost_cny: float = 0.0,
    ) -> None:
        self.total_hook_evaluations += 1
        matched_ids = set(decision.get("all_matched_rule_ids") or [])
        shadowed_ids = set(decision.get("shadowed_rule_ids") or [])
        winner_id = decision.get("matched_rule_id")

        for (hk, rid), rec in self.rules.items():
            if hk != hook_name:
                continue
            rec.eligible_count += 1
            if rid in matched_ids:
                rec.condition_matched_count += 1
            if rid in shadowed_ids:
                rec.shadowed_count += 1
            if rid == winner_id:
                rec.action_selected_count += 1
                if action_applied:
                    rec.action_applied_count += 1
                if action_applied and behavior_changed_vs_parent:
                    rec.behavior_changed_count += 1
                rec.intervention_cost_cny = round(rec.intervention_cost_cny + float(intervention_cost_cny), 6)

    def record_recovery_outcome(self, *, hook_name: str, rule_id: str | None, succeeded: bool, cost_cny: float = 0.0) -> None:
        if not rule_id or (hook_name, rule_id) not in self.rules:
            return
        rec = self.rules[(hook_name, rule_id)]
        if succeeded:
            rec.successful_recovery_count += 1
        else:
            rec.failed_recovery_count += 1
        rec.intervention_cost_cny = round(rec.intervention_cost_cny + float(cost_cny), 6)

    def record_level2_diff(self, feature_name: str) -> None:
        self.level2_behavior_diffs[feature_name] = self.level2_behavior_diffs.get(feature_name, 0) + 1

    def finalize_non_trigger_diagnostics(self) -> None:
        """Infer exact runtime non-trigger reasons for every rule that never applied."""
        for rec in self.rules.values():
            if rec.action_selected_count > 0:
                continue
            reasons = list(rec.non_trigger_reasons)
            if rec.eligible_count == 0:
                reasons.append(NonTriggerReason.INSUFFICIENT_STATE_SAMPLES)
            elif rec.condition_matched_count > 0 and rec.shadowed_count >= rec.condition_matched_count:
                reasons.append(NonTriggerReason.SHADOWED_BY_EARLIER_RULE)
            elif not reasons:
                reasons.append(NonTriggerReason.THRESHOLD_TOO_HIGH)
            rec.non_trigger_reasons = sorted(set(reasons))

    def summary(self) -> dict[str, Any]:
        self.finalize_non_trigger_diagnostics()
        recs = list(self.rules.values())
        inh_applied = sum(r.action_applied_count for r in recs if r.is_inherited)
        new_applied = sum(r.action_applied_count for r in recs if not r.is_inherited)
        new_changed = sum(r.behavior_changed_count for r in recs if not r.is_inherited)
        return {
            "candidate_id": self.candidate.harness_id,
            "parent_id": self.parent.harness_id,
            "inherited_rule_count": self.inherited_rule_count,
            "new_rule_count": self.new_rule_count,
            "totals": {
                "eligible_count": sum(r.eligible_count for r in recs),
                "condition_matched_count": sum(r.condition_matched_count for r in recs),
                "action_selected_count": sum(r.action_selected_count for r in recs),
                "action_applied_count": sum(r.action_applied_count for r in recs),
                "behavior_changed_count": sum(r.behavior_changed_count for r in recs),
                "successful_recovery_count": sum(r.successful_recovery_count for r in recs),
                "failed_recovery_count": sum(r.failed_recovery_count for r in recs),
                "intervention_cost_cny": round(sum(r.intervention_cost_cny for r in recs), 6),
                "inherited_rule_applied_count": inh_applied,
                "new_rule_applied_count": new_applied,
                "new_rule_behavior_changed_count": new_changed,
            },
            "level2_behavior_diffs": dict(sorted(self.level2_behavior_diffs.items())),
            "per_rule": [asdict(r) for r in recs],
            "never_triggered_new_rules": [
                {"hook": r.hook_name, "rule_id": r.rule_id, "reasons": r.non_trigger_reasons}
                for r in recs
                if (not r.is_inherited) and r.action_selected_count == 0
            ],
        }

    def compact_feedback_for_evolution_agent(self) -> dict[str, Any]:
        """Compact, strictly holdout-free behavioral feedback packet for EvolutionAgentU."""
        s = self.summary()
        return {
            "candidate_id": s["candidate_id"],
            "inherited_rule_count": s["inherited_rule_count"],
            "new_rule_count": s["new_rule_count"],
            "new_rule_applied_count": s["totals"]["new_rule_applied_count"],
            "new_rule_behavior_changed_count": s["totals"]["new_rule_behavior_changed_count"],
            "successful_recovery_count": s["totals"]["successful_recovery_count"],
            "failed_recovery_count": s["totals"]["failed_recovery_count"],
            "intervention_cost_cny": s["totals"]["intervention_cost_cny"],
            "level2_behavior_diffs": s["level2_behavior_diffs"],
            "never_triggered_new_rules": s["never_triggered_new_rules"],
            "active_new_rules": [
                {
                    "hook": r["hook_name"],
                    "rule_id": r["rule_id"],
                    "applied": r["action_applied_count"],
                    "behavior_changed": r["behavior_changed_count"],
                    "rec_ok": r["successful_recovery_count"],
                    "rec_fail": r["failed_recovery_count"],
                }
                for r in s["per_rule"]
                if (not r["is_inherited"]) and r["action_selected_count"] > 0
            ],
        }
