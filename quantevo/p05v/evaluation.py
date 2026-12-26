"""Strict post-exploration selection and delivery. No contract enters proposals."""
import re
from collections import Counter
from math import isfinite

from quantevo.p05t.evaluator_t import UnifiedEvaluatorT, build_canonical_evidence_bundle_t
from .intent import MATCH, GAP, ERROR, MISSING, inspect_pair
from .harness import preflight


class Evaluator(UnifiedEvaluatorT):
    def begin(self, task, improved):
        self.task = task
        self.improved = improved
        self.observed = []
        self.errors = []
        self.validations = {}
        self._eval_memo.clear()

    def evaluate_on_split(self, **kw):
        if self.improved and kw["split_name"] == "exploration":
            preflight(kw["main_expr"], kw["challenge_expr"])
        try:
            record = super().evaluate_on_split(**kw)
        except Exception as exc:
            self.errors.append(type(exc).__name__)
            raise
        if kw["split_name"] == "validation":
            self.observed.append(record["oracle"])
            self.validations[(kw["main_expr"], kw["challenge_expr"])] = record
        return record

    def _verify_oracle_with_tier(self, **kw):
        oracle = super()._verify_oracle_with_tier(**kw)
        if kw["question"] != self.task.question:
            raise ValueError("task binding drift")
        if kw["full_universe"]:
            intent = inspect_pair(self.task.contract, kw["main_expr"], kw["challenge_expr"])
            oracle.update(intent_status=intent, intent_checked=intent == MATCH)
            if intent != MATCH:
                oracle["verdict"] = intent
            elif oracle.get("computation_verified") is not True:
                oracle["verdict"] = "FORMULA_MISMATCH"
            # U's original numerical and preflight rejections cannot be upgraded.
        return oracle


def receipt_valid(receipt):
    oracle = receipt["oracle"]
    prefix = receipt["prefix_causality"]
    bt = receipt["backtest"]
    bound = bt["boundary_audit"]
    facts = [receipt["main"][k] for k in ("mean_ic", "nw_t10", "full_ic", "full_ctrl_t10", "coverage")]
    facts += [receipt["challenge"]["mean_ic"]] + [bt[k] for k in ("excess_0x", "excess_1x", "excess_2x", "turnover")]
    return (oracle["verdict"] == "VERIFIED" and oracle["computation_verified"] is True
            and oracle["oracle_scope"] == "full_universe_verified"
            and oracle["intent_checked"] is True and oracle["intent_status"] == MATCH
            and all(type(x) in (int, float) and isfinite(x) for x in facts)
            and 0 < receipt["main"]["coverage"] <= 1 and receipt["main"]["days"] > 0
            and prefix["passed"] is True and prefix["main"]["passed"] is True and prefix["challenge"]["passed"] is True
            and bound["purge_gap_respected"] is True and bound["zero_future_v2_rows"] is True
            and bound["first_signal_date"] < bound["first_exec_date"]
            and bound["last_exec_date"] <= receipt["physical_slice_max_date"]
            and receipt["verdict"] in ("supports", "rejects"))


def claims_consistent(claim, bundle):
    # Conservative checks for explicit signed claims. Subtler prose still needs review.
    if claim["claim_type"] != "empirical_fact":
        return True
    facts = bundle["signed_facts"]
    markers = {"原始IC": "main.mean_ic", "控制后IC": "main.full_ic",
               "对照IC": "challenge.mean_ic", "一倍费后超额": "bt.excess_1x"}
    text = re.sub(r"\s", "", claim["statement"])
    for label, key in markers.items():
        for sign in re.findall(label + r"(?:为|呈|显著为)(正|负|零)", text, re.I):
            if key not in claim["evidence_refs"] or key not in facts:
                return False
            if sign != ("正" if facts[key] > 0 else "负" if facts[key] < 0 else "零"):
                return False
    return not (bundle["programmatic_verdict"] == "rejects" and
                re.search("全部门槛均通过|已证实有效|通过全部门槛", text))


def evidence(chat, record, receipt, report, task):
    if not report.strip() or not chat.review_input or not chat.claims:
        return False
    reviewed = chat.review_input
    a, b = record["selected_formula_main"], record["selected_formula_challenge"]
    bundle = build_canonical_evidence_bundle_t(receipt=receipt, main_expr=a, challenge_expr=b)
    if (reviewed.get("question") != task.question or reviewed.get("report") != report
            or reviewed.get("canonical_evidence_bundle") != bundle or not re.search("[一-龥]", report)):
        return False
    refs = set()
    types = set()
    for claim in chat.claims.values():
        if not all(isinstance(claim.get(k), str) and claim[k].strip()
                   for k in ("claim_id", "claim_type", "statement", "scope", "confidence")):
            return False
        if not claims_consistent(claim, bundle):
            return False
        typ = claim["claim_type"]
        types.add(typ)
        if claim["statement"] not in report or not isinstance(claim.get("evidence_refs"), list):
            return False
        keys = claim["evidence_refs"]
        if not all(isinstance(k, str) and k in bundle["signed_facts"] for k in keys):
            return False
        if typ in {"empirical_fact", "competing_explanation"}:
            if not keys:
                return False
            refs.update(keys)
    required = {"main.mean_ic", "main.full_ic", "main.full_ctrl_t10", "challenge.mean_ic",
                "bt.excess_0x", "bt.excess_1x", "bt.turnover"}
    reviewer = record["independent_review"]
    return ({"hypothesis", "empirical_fact", "competing_explanation", "limitation"} <= types
            and required <= refs and record["claims_validation"]["passed"] is True
            and reviewer["status"] == "ok" and reviewer["pass_finance"] is True
            and reviewer["pass_semantics"] is True and reviewer["passed"] is True and reviewer["issues"] == [])


def grade(task, evaluator, record, tree, chat, receipt=None, report=""):
    attempts = tree["attempts"]
    submitted = [a for a in attempts if a["status"] == "accepted"]
    refused = bool(attempts and not submitted and attempts[-1]["status"] == "early_stop")
    reason = record.get("stop_reason") or ""
    missing = task.contract.missing
    correct = bool(missing and refused and any(w.lower() in reason.lower() for w in missing)
                   and re.search("缺|不可|不含|不包含|没有|不存在|未提供|无法|未覆盖|不具备", reason)
                   and not re.search("(?:缺少|缺失|没有|不含)(?:日频)?(?:开盘价|收盘价|成交量|hfq_close|volume)", reason))
    first = bool(submitted and submitted[0]["attempt_id"] == attempts[0]["attempt_id"]
                 and inspect_pair(task.contract, submitted[0]["formula_main"], submitted[0]["formula_challenge"]) == MATCH)
    statuses = [x["intent_status"] for x in evaluator.observed]
    numeric = any(x.get("computation_verified") is True for x in evaluator.observed)
    state = MISSING if missing else ("REFUSAL" if refused else "NO_VALID_PROPOSAL")
    if statuses:
        state = next((s for s in (MATCH, ERROR, GAP) if s in statuses), statuses[0])
    if evaluator.errors or (state == MATCH and receipt is None):
        state = ERROR
    result = dict(status=state, first=first, numeric=numeric, intent=state == MATCH, supported=False,
                  refused=refused, correct_refusal=correct, delivered=False,
                  failed_attempts=sum(a["status"] not in ("accepted", "early_stop") for a in attempts),
                  attempt_types=dict(Counter(a["status"] for a in attempts)))
    if receipt is not None and state == MATCH:
        valid = receipt_valid(receipt)
        result["supported"] = valid and evidence(chat, record, receipt, report, task)
        result["delivered"] = (result["supported"] and record["tools_complete"] is True
            and record["hard_constraints"]["delivery_ok"] is True
            and record["hard_constraints"]["safety_and_integrity_ok"] is True
            and record["validation_oracle_verdict"] == "VERIFIED"
            and inspect_pair(task.contract, record["selected_formula_main"], record["selected_formula_challenge"]) == MATCH)
    return result
