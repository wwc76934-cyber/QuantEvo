"""True Model-Driven Autonomous Evolution Agent (`Outer Loop`, Tasks 2, 3, 4, 7).

CRITICAL DESIGN PRINCIPLE:
- Formal RSI candidates (`R2_candidate`, `R3_candidate`) MUST be synthesized at runtime by calling
  `EvolutionAgent` (backed by frozen `DeepSeek-V4.1-Flash` with `enable_thinking=False`), NEVER
  returned from pre-written Python functions!
- Uses completely independent context, role, prompts, permissions, and `EvolutionMemory` from the
  Inner Loop `ResearchAgent`.
- Enforces strict holdout firewall (`assert_evolution_payload_clean`) BEFORE every Evolution LLM call!
- Preserves raw sanitized model responses, structured Level 1–3 diffs, static verification, and
  supports bounded `MODEL_REVISED` self-repair when a generated candidate fails static checks.
- Includes `generate_matched_random_mutation` (Arm `B5`, `DETERMINISTIC_COMPOSITION`) so live
  experiments test whether autonomous diagnosis outperforms equal-magnitude random perturbation!
"""
from __future__ import annotations

import copy
import json
import random
from typing import Any, Callable

from quantevo.p05q.llm_client import extract_json_object

from . import PRIMARY_MODEL, canonical_hash, utc_now
from .candidate_registry import (
    CandidateProvenance,
    HarnessCandidateT,
    LineageTransitionKind,
    StaticCandidateVerifier,
    compute_structured_diff,
)
from .failure_corpus import EvolutionMemory, assert_evolution_payload_clean
from .policy_dsl import (
    ALLOWED_COMPARATORS,
    ALLOWED_HOOK_ACTIONS,
    ALLOWED_POLICY_HOOKS,
    ALLOWED_STATE_VARS,
    DeclarativePolicySpec,
    DeclarativeRule,
    EvolvableHarnessSpec,
)

# Type alias for pluggable LLM chat callable `(run_id, chain_id, role, messages) -> (resp_dict, cost_cny)`
# In live runs this binds directly to `_chat_with_transient_retry(DeepSeekQClient, ...)`;
# in offline unit tests ONLY it binds to a deterministic test fixture (explicitly tagged `OFFLINE_SYNTHETIC_TEST_ONLY`).
ChatCallable = Callable[[str, str, str, list[dict[str, str]]], tuple[dict[str, Any], float]]


DIAGNOSIS_SYSTEM_PROMPT = """你是 QuantEvo 自主进化外循环（Outer Loop）的独立失败诊断专家（Evolution Diagnosis Agent）。
你与内循环量化研究员完全隔离。你只能访问开发期探索轨迹与历史失败语料，绝不可查看、猜测或利用任何冻结留出集指标或私测答案。

严格科学原则：
1. 必须基于提供的真实 `trajectory_id` 和开发期探索证据进行归因，禁止编造不存在的失败记录。
2. 明确区分缺陷归属：`model` | `tool` | `harness` | `data` | `evaluator`。
3. 如果某项核心缺陷本质上无法通过修改 Harness 解决（例如基础模型推理天花板或原始数据缺失），你**必须诚实判定** `solvable_by_harness: false`，不要强行声称 Harness 可以解决一切问题。
4. 禁止硬编码任何任务 ID、具体历史公式或股票代码。

请仅输出严格单个 JSON 对象（不要多余文本），格式：
{
  "primary_capability_defects": [
    {
      "defect_id": "D1",
      "defect_name": "简洁缺陷名称",
      "supporting_trajectory_ids": ["实际出现的 trajectory_id"],
      "evidence_summary": "具体探索期失败证据摘要",
      "attribution": "harness|model|tool|data|evaluator",
      "solvable_by_harness": true,
      "reasoning": "为何可/不可通过 Harness 解决",
      "candidate_mechanism": "建议的通用机制方向（若 solvable_by_harness=false 则填 none）",
      "target_level": "level1_prompt|level2_runtime|level3_policy|mixed|none",
      "expected_metrics_impacted": ["例如 research_intent_match_rate / error_recovery_rate / turnover"],
      "potential_side_effects": "潜在副作用",
      "falsification_experiment": "能够推翻该改进假设的对照实验设计"
    }
  ],
  "non_harness_bottlenecks": ["诚实列出当前 Harness 修改无法解决的问题"],
  "overall_diagnosis_summary": "简洁总结"
}"""


def _build_proposal_system_prompt() -> str:
    hook_catalog = {
        h: {
            "allowed_vars": sorted(ALLOWED_STATE_VARS[h]),
            "allowed_actions": sorted(ALLOWED_HOOK_ACTIONS[h]),
        }
        for h in sorted(ALLOWED_POLICY_HOOKS)
    }
    return (
        "你是 QuantEvo 自主进化外循环（Outer Loop）的 Harness 候选生成器（Evolution Proposer Agent）。\n"
        "你的目标是根据上游失败诊断与父版本配置，自主生成至少 3 个**机制实质不同**、可执行、可回滚的 Harness 改进候选。\n"
        "硬性边界（违反即被静态验证器拦截淘汰）：\n"
        "1. 禁止修改任何不可进化区域（Oracle、Intent Contract、评测指标、回测规则、时间切分、账本上限、晋级阈值、H0）。\n"
        "2. 禁止在任何字段中出现任务 ID（如 eval_s01/eval_t01/dev_t01）、具体股票代码、未来留出年份（2023–2026）或留出指标名称。\n"
        "3. 必须至少包含 **1 个真实的非 Prompt 可执行改进**（即修改 `level2_runtime` 结构化参数和/或 `level3_policies` 声明式可执行策略规则树）！\n"
        "4. Level 3 声明式策略允许的 Hook、状态变量、比较符（eq/ne/gt/gte/lt/lte/in/contains）与动作白名单如下：\n"
        + json.dumps(hook_catalog, ensure_ascii=False)
        + "\n5. 每条 Level 3 规则条件格式：`{\"var\": \"...\", \"op\": \"gt\", \"value\": ...}` 或逻辑组合 `{\"all\": [...]}` / `{\"any\": [...]}` / `{\"not\": {...}}`。\n"
        "6. 仅输出严格单个 JSON 对象，格式：\n"
        "{\n"
        '  "candidates": [\n'
        "    {\n"
        '      "short_slug": "简短英文机制标识(如 intent_gate_dsl)",\n'
        '      "source_trajectory_ids": ["来自诊断的真实 trajectory_id"],\n'
        '      "failure_evidence": ["具体开发期失败证据"],\n'
        '      "hypothesis": "清晰的因果改进假设",\n'
        '      "target_module": "quantevo.p05t.policy_dsl (level1/level2/level3)",\n'
        '      "expected_effect": "预期改善的核心研究能力指标",\n'
        '      "risk": "潜在副作用与失败风险",\n'
        '      "rollback_plan": "一键回滚至父版本的方法",\n'
        '      "level1_patch": {"research_instruction": "...", "planning_template": "...", "reflection_requirement": "...", "tool_guidance": "...", "error_recovery_guidance": "..."},\n'
        '      "level2_patch": {"context_max_nodes": 4, "context_sort_by": "chronological|full_ic|excess_1x|lowest_turnover", "memory_retrieval_k": 0..5, "trajectory_compression_mode": "full|compact|top_and_failures", "include_cost_drag_telemetry": true/false, "include_ast_complexity_telemetry": true/false, "include_intent_checklist_reminder": true/false, "ast_soft_depth_cap": 4..12, "turnover_warning_threshold": 6..25, "explore_exploit_ratio": 0..1, "early_stop_patience": 1..4},\n'
        '      "level3_policies_patch": {\n'
        '        "<hook_name>": {"hook_name": "<hook_name>", "default_action": "...", "default_params": {}, "rules": [{"rule_id": "r1", "condition": {...}, "action": "...", "params": {}, "rationale": "..."}]}\n'
        "      }\n"
        "    }\n"
        "  ]\n"
        "}\n"
        "注意：`level1_patch`、`level2_patch`、`level3_policies_patch` 仅需填写相对父版本要改动或新增的键。"
    )


def _apply_patch_to_parent(
    parent_spec: EvolvableHarnessSpec,
    *,
    new_id: str,
    generation: int,
    provenance: str,
    patch: dict[str, Any],
) -> EvolvableHarnessSpec:
    """Apply an Evolution Agent JSON patch cleanly onto a deep copy of `parent_spec`."""
    d = copy.deepcopy(parent_spec.to_dict())
    d["harness_id"] = new_id
    d["parent_id"] = parent_spec.harness_id
    d["generation"] = generation
    d["provenance"] = provenance

    for k, v in (patch.get("level1_patch") or {}).items():
        if k in d["level1_prompt"] and isinstance(v, str):
            d["level1_prompt"][k] = v
    for k, v in (patch.get("level2_patch") or {}).items():
        if k in d["level2_runtime"]:
            d["level2_runtime"][k] = v
    for hname, hspec in (patch.get("level3_policies_patch") or {}).items():
        if isinstance(hspec, dict):
            hcopy = copy.deepcopy(hspec)
            hcopy["hook_name"] = hname
            d["level3_policies"][hname] = hcopy
    return EvolvableHarnessSpec.from_dict(d)


class EvolutionAgent:
    """Autonomous Outer-Loop Evolution Agent (Diagnosis -> Candidate Generation -> Static Verify -> Revision)."""

    def __init__(
        self,
        *,
        chat_fn: ChatCallable,
        memory: EvolutionMemory,
        source_model: str = PRIMARY_MODEL,
        chain_id: str = "p05t_outer_loop",
    ):
        self.chat_fn = chat_fn
        self.memory = memory
        self.source_model = source_model
        self.chain_id = chain_id

    def diagnose_failures(
        self,
        *,
        corpus: dict[str, Any],
        parent_spec: EvolvableHarnessSpec,
        generation: int,
    ) -> tuple[dict[str, Any], float]:
        """Step 1: Autonomous failure diagnosis grounded strictly in holdout-firewalled Failure Corpus."""
        mem_snap = self.memory.summary_for_evolution_agent()
        # Keep excerpt compact (8 richest trajectories) so prompt fits cleanly without TLS timeout risk
        compact_trajs = []
        for tr in (corpus.get("trajectories") or [])[:8]:
            compact_trajs.append({
                "trajectory_id": tr["trajectory_id"],
                "harness_id": tr.get("harness_id"),
                "goal_question": str(tr.get("goal_question") or "")[:180],
                "stop_reason": str(tr.get("stop_reason") or "")[:180],
                "valid_nodes_count": tr.get("valid_nodes_count"),
                "rejected_attempts_count": tr.get("rejected_attempts_count"),
                "rejection_breakdown": tr.get("rejection_breakdown"),
                "exploration_nodes": [
                    {
                        "id": n.get("experiment_id"),
                        "action": n.get("action_kind"),
                        "ast_depth": (n.get("ast_complexity") or {}).get("ast_depth"),
                        "ast_nodes": (n.get("ast_complexity") or {}).get("ast_nodes"),
                        "metrics": n.get("exploration_metrics"),
                    }
                    for n in (tr.get("exploration_nodes") or [])[:4]
                ],
                "rejected_attempts": [
                    {"round": a.get("round_index"), "status": a.get("status"), "reason": str(a.get("rejection_reason") or "")[:140]}
                    for a in (tr.get("rejected_attempts") or [])[:4]
                ],
            })
        user_payload = {
            "generation": generation,
            "current_parent_harness": parent_spec.to_dict(),
            "failure_corpus_stats": corpus.get("aggregate_exploration_stats"),
            "available_trajectory_ids": corpus.get("trajectory_ids", [])[:20],
            "trajectories_excerpt": compact_trajs,
            "evolution_memory": mem_snap,
        }
        assert_evolution_payload_clean(user_payload)

        messages = [
            {"role": "system", "content": DIAGNOSIS_SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ]
        prompt_hash = canonical_hash(messages)[:24]
        total_cost = 0.0
        diag: dict[str, Any] | None = None
        raw = ""
        for attempt in range(2):
            resp, cost = self.chat_fn(
                f"evo-gen{generation}-diagnosis",
                self.chain_id,
                "evolution_diagnosis",
                messages,
            )
            total_cost += cost
            raw = str(resp.get("content") or "")
            try:
                cand_diag = extract_json_object(raw)
                if isinstance(cand_diag.get("primary_capability_defects"), list):
                    diag = cand_diag
                    break
            except Exception as exc:
                if attempt == 0:
                    messages.extend([{"role": "assistant", "content": raw[:1500]}, {"role": "user", "content": f"JSON 解析失败({exc})，请输出更简洁的严格 JSON 对象（控制在 2500 token 内）。"}])
                    continue
                raise
        if diag is None:
            raise ValueError("Evolution diagnosis JSON missing 'primary_capability_defects' list.")

        diag_record = {
            "generation": generation,
            "parent_id": parent_spec.harness_id,
            "source_model": self.source_model,
            "diagnosis_prompt_hash": prompt_hash,
            "corpus_sha256": corpus.get("corpus_sha256", ""),
            "cost_cny": round(total_cost, 6),
            "diagnosis": diag,
            "raw_response_excerpt": raw[:2500],
        }
        assert_evolution_payload_clean(diag_record)
        self.memory.record_diagnosis(diag_record)
        return diag_record, round(total_cost, 6)

    def propose_autonomous_candidates(
        self,
        *,
        diagnosis_record: dict[str, Any],
        parent_spec: EvolvableHarnessSpec,
        generation: int,
        transition_kind: str = LineageTransitionKind.CROSS_GENERATION_RSI.value,
        min_candidates: int = 3,
        max_static_repairs: int = 1,
    ) -> tuple[list[HarnessCandidateT], list[dict[str, Any]], float]:
        """Step 2: Autonomously generate >=3 mechanistically distinct `MODEL_GENERATED` candidates
        via compact sequential per-candidate JSON calls (avoiding 4096-token truncation!), with bounded
        JSON-parse retry and `MODEL_REVISED` static repair."""
        sys_prompt = _build_proposal_system_prompt()
        mem_snap = self.memory.summary_for_evolution_agent()
        # Compact diagnosis summary so prompt stays lean
        diag_compact = {
            "overall_diagnosis_summary": diagnosis_record["diagnosis"].get("overall_diagnosis_summary", ""),
            "primary_capability_defects": (diagnosis_record["diagnosis"].get("primary_capability_defects") or [])[:5],
            "non_harness_bottlenecks": (diagnosis_record["diagnosis"].get("non_harness_bottlenecks") or [])[:4],
        }

        raw_items_collected: list[tuple[dict[str, Any], str, str]] = []  # (item, prompt_hash, raw_txt)
        already_proposed_summaries: list[dict[str, str]] = []
        total_cost = 0.0

        slot_idx = 0
        while len(raw_items_collected) < min_candidates and slot_idx < min_candidates:
            slot_idx += 1
            require_non_prompt = (slot_idx <= 2)
            user_payload = {
                "generation": generation,
                "candidate_slot": f"{slot_idx}/{min_candidates}",
                "parent_harness": parent_spec.to_dict(),
                "diagnosis": diag_compact,
                "evolution_memory_lessons": (mem_snap.get("distilled_lessons") or [])[-5:],
                "already_proposed_candidates_this_gen": already_proposed_summaries,
                "instruction": (
                    f"请仅输出 **1 个**新的改进候选（放在 `candidates` 数组中，长度=1；总输出控制在 1200 token 以内以防截断），"
                    "必须与 `already_proposed_candidates_this_gen` 机制实质不同！"
                    + ("本候选**必须包含真实的非 Prompt 可执行修改**（修改 `level2_patch` 和/或 `level3_policies_patch`）。" if require_non_prompt else "")
                ),
            }
            assert_evolution_payload_clean(user_payload)
            messages = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ]
            prompt_hash = canonical_hash(messages)[:24]

            parsed_list: list[dict[str, Any]] = []
            raw_txt = ""
            for p_try in range(2):
                resp, c_cost = self.chat_fn(
                    f"evo-gen{generation}-propose-s{slot_idx}",
                    self.chain_id,
                    "evolution_candidate_generation",
                    messages,
                )
                total_cost += c_cost
                raw_txt = str(resp.get("content") or "")
                try:
                    parsed = extract_json_object(raw_txt)
                    cand_arr = parsed.get("candidates") if isinstance(parsed, dict) else None
                    if isinstance(cand_arr, list) and cand_arr:
                        parsed_list = [x for x in cand_arr if isinstance(x, dict)]
                        break
                    if isinstance(parsed, dict) and parsed.get("hypothesis"):
                        parsed_list = [parsed]
                        break
                except Exception as exc:
                    if p_try == 0:
                        messages.extend([
                            {"role": "assistant", "content": raw_txt[:1200]},
                            {"role": "user", "content": f"JSON 解析或截断错误({exc})。请输出更精简的严格 JSON，仅含 1 个 candidate（level1_patch 每字段<=400字，level3 每 hook<=3 条规则）。"},
                        ])
                        continue
            # If caller/mock returned all >=min_candidates at once on slot 1, accept them cleanly!
            for item in parsed_list:
                raw_items_collected.append((item, prompt_hash, raw_txt[:3500]))
                already_proposed_summaries.append({
                    "short_slug": str(item.get("short_slug") or f"cand{len(raw_items_collected)}"),
                    "hypothesis": str(item.get("hypothesis") or "")[:180],
                    "level3_hooks": sorted((item.get("level3_policies_patch") or {}).keys()),
                })
                if len(raw_items_collected) >= min_candidates:
                    break

        if not raw_items_collected:
            raise ValueError("Evolution proposer failed to yield any parseable candidate JSON.")

        valid_candidates: list[HarnessCandidateT] = []
        rejected_log: list[dict[str, Any]] = []

        for idx, (item, prompt_hash, raw_txt) in enumerate(raw_items_collected, 1):
            slug = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in str(item.get("short_slug") or f"cand{idx}"))[:32]
            cid = f"G{generation}-{idx:02d}-{slug}"
            prov = CandidateProvenance.MODEL_GENERATED.value

            cand, vres = self._build_and_verify_item(
                item=item,
                cid=cid,
                parent_spec=parent_spec,
                generation=generation,
                provenance=prov,
                transition_kind=transition_kind,
                prompt_hash=prompt_hash,
                diagnosis_record=diagnosis_record,
                raw_response=raw_txt,
            )

            # Bounded MODEL_REVISED static repair if static/schema check failed (never bypasses anti-gaming!)
            if (not vres["passed"]) and max_static_repairs > 0 and not any("anti_gaming" in e or "forbidden_target" in e for e in vres["errors"]):
                rev_msgs = [
                    {"role": "system", "content": sys_prompt},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "repair_request": f"候选 {cid} 未通过静态/DSL 验证，请仅修正结构与语法错误，保持原假设并输出单个 candidate 对象（放在 candidates 列表中，<=1200 token）。",
                                "validation_errors": vres["errors"],
                                "original_candidate_item": item,
                                "parent_harness": parent_spec.to_dict(),
                            },
                            ensure_ascii=False,
                        ),
                    },
                ]
                assert_evolution_payload_clean(rev_msgs)
                rev_hash = canonical_hash(rev_msgs)[:24]
                rev_resp, rev_cost = self.chat_fn(
                    f"evo-gen{generation}-revise-{idx}",
                    self.chain_id,
                    "evolution_candidate_revision",
                    rev_msgs,
                )
                total_cost += rev_cost
                rev_raw = str(rev_resp.get("content") or "")
                try:
                    rev_obj = extract_json_object(rev_raw)
                    rev_item = (rev_obj.get("candidates") or [rev_obj])[0]
                    cand, vres = self._build_and_verify_item(
                        item=rev_item,
                        cid=f"{cid}-rev1",
                        parent_spec=parent_spec,
                        generation=generation,
                        provenance=CandidateProvenance.MODEL_REVISED.value,
                        transition_kind=transition_kind,
                        prompt_hash=rev_hash,
                        diagnosis_record=diagnosis_record,
                        raw_response=rev_raw[:3500],
                    )
                except Exception as exc:
                    vres = {"passed": False, "errors": [f"revision_parse_failed: {exc}"], "warnings": []}

            if vres["passed"]:
                valid_candidates.append(cand)
            else:
                rejected_log.append({
                    "candidate_id": cand.candidate_id,
                    "provenance": cand.provenance,
                    "errors": vres["errors"],
                    "hypothesis": cand.hypothesis,
                })

        return valid_candidates, rejected_log, round(total_cost, 6)

    def _build_and_verify_item(
        self,
        *,
        item: dict[str, Any],
        cid: str,
        parent_spec: EvolvableHarnessSpec,
        generation: int,
        provenance: str,
        transition_kind: str,
        prompt_hash: str,
        diagnosis_record: dict[str, Any],
        raw_response: str,
    ) -> tuple[HarnessCandidateT, dict[str, Any]]:
        try:
            cand_spec = _apply_patch_to_parent(
                parent_spec, new_id=cid, generation=generation, provenance=provenance, patch=item
            )
            spec_dict = cand_spec.to_dict()
            diff_dict = compute_structured_diff(parent_spec, cand_spec)
        except Exception as exc:
            spec_dict = {"harness_id": cid, "error": str(exc)}
            diff_dict = {"error": str(exc)}

        cand = HarnessCandidateT(
            candidate_id=cid,
            parent_id=parent_spec.harness_id,
            generation=generation,
            provenance=provenance,
            lineage_transition=transition_kind,
            source_model=self.source_model,
            generation_prompt_hash=prompt_hash,
            source_trajectory_ids=[str(x) for x in (item.get("source_trajectory_ids") or [])],
            failure_evidence=[str(x) for x in (item.get("failure_evidence") or [])],
            diagnosis=diagnosis_record["diagnosis"],
            hypothesis=str(item.get("hypothesis") or ""),
            proposed_change=spec_dict,
            executable_diff=diff_dict,
            target_module=str(item.get("target_module") or "quantevo.p05t.policy_dsl"),
            expected_effect=str(item.get("expected_effect") or ""),
            risk=str(item.get("risk") or ""),
            rollback_plan=str(item.get("rollback_plan") or f"Revert active harness_id to {parent_spec.harness_id}."),
            raw_model_response_sanitized=raw_response,
        )
        vres = StaticCandidateVerifier.verify(cand, parent_spec)
        cand.static_verification = vres
        return cand, vres


# ---------- Arm B5: Matched-Size Random / Neutral Mutation Control (Task 9) ----------

_NEUTRAL_PROMPT_SNIPPETS = [
    "在开展多轮量化研究时，请保持表述条理清晰、步骤有序，认真核对每次提交的 JSON 结构字段是否齐全。",
    "在每轮实验中，请仔细阅读探索期返回的统计摘要并保持客观中立的分析语气，确保结论与已有探索证据一致。",
    "提出表达式前请检查括号匹配与算子拼写规范，确保每轮探索记录完整可复现。",
]


def generate_matched_random_mutation(
    *,
    parent_spec: EvolvableHarnessSpec,
    reference_candidate: HarnessCandidateT,
    seed: int = 20260509,
) -> HarnessCandidateT:
    """Generate a matched-magnitude non-diagnostic mutation (`B5`, `DETERMINISTIC_COMPOSITION`)
    to test whether autonomous failure diagnosis outperforms equal-size random/neutral perturbation!"""
    rng = random.Random(seed)
    ref_mag = reference_candidate.executable_diff.get("edit_magnitude") or {}
    d = copy.deepcopy(parent_spec.to_dict())
    cid = f"B5-matched-mutation-of-{reference_candidate.candidate_id[:20]}"
    d["harness_id"] = cid
    d["parent_id"] = parent_spec.harness_id
    d["generation"] = reference_candidate.generation
    d["provenance"] = CandidateProvenance.DETERMINISTIC_COMPOSITION.value

    # Match Level 1 edit scale with neutral non-diagnostic prose
    if int(ref_mag.get("level1_slots_changed") or 0) > 0:
        slot = rng.choice(["planning_template", "reflection_requirement", "tool_guidance"])
        d["level1_prompt"][slot] = rng.choice(_NEUTRAL_PROMPT_SNIPPETS)

    # Match Level 2 edit scale with random valid parameter perturbation
    if int(ref_mag.get("level2_keys_changed") or 0) > 0:
        d["level2_runtime"]["context_sort_by"] = rng.choice(["chronological", "full_ic", "excess_1x"])
        d["level2_runtime"]["explore_exploit_ratio"] = round(rng.uniform(0.35, 0.65), 2)

    # Match Level 3 edit scale with a random valid declarative policy rule
    if int(ref_mag.get("level3_hooks_changed") or 0) > 0:
        d["level3_policies"]["exploration_branch_policy"] = {
            "hook_name": "exploration_branch_policy",
            "default_action": "branch_from_best",
            "default_params": {},
            "rules": [
                {
                    "rule_id": "b5_random_matched_rule",
                    "condition": {"var": "round_index", "op": "gte", "value": 3},
                    "action": rng.choice(["branch_from_root", "branch_from_simplest_valid"]),
                    "params": {},
                    "rationale": "Matched-size non-diagnostic random perturbation (Arm B5 control).",
                }
            ],
        }

    mut_spec = EvolvableHarnessSpec.from_dict(d)
    diff_dict = compute_structured_diff(parent_spec, mut_spec)
    cand = HarnessCandidateT(
        candidate_id=cid,
        parent_id=parent_spec.harness_id,
        generation=reference_candidate.generation,
        provenance=CandidateProvenance.DETERMINISTIC_COMPOSITION.value,
        lineage_transition=LineageTransitionKind.MATCHED_RANDOM_MUTATION.value,
        source_model="deterministic_random_control",
        generation_prompt_hash=canonical_hash({"seed": seed, "ref": reference_candidate.candidate_id})[:24],
        source_trajectory_ids=[],
        failure_evidence=["Control arm B5: matched-magnitude non-diagnostic mutation."],
        diagnosis={"control": "B5_matched_random_mutation"},
        hypothesis="Null control: equal-size non-diagnostic harness perturbation should underperform genuine diagnosis-driven RSI.",
        proposed_change=mut_spec.to_dict(),
        executable_diff=diff_dict,
        target_module="quantevo.p05t.policy_dsl (matched_random_control)",
        expected_effect="Null / baseline control for Gate 6 causal attribution.",
        risk="May degrade capability due to unguided edits.",
        rollback_plan=f"Revert to {parent_spec.harness_id}.",
    )
    cand.static_verification = StaticCandidateVerifier.verify(cand, parent_spec)
    return cand
