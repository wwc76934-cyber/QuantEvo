"""Public planning and post-search verification are deliberately separate."""
from dataclasses import replace
import json

from quantevo.p05q.llm_client import extract_json_object
from quantevo.p05t.evaluator_t import UnifiedEvaluatorT
from quantevo.p05v.harness import ResearchChat, preflight
from quantevo.p05v.evaluation import Evaluator
from quantevo.p05v.intent import inspect_pair, MATCH, ALT, WRONG
from .decision import mode, decide, Candidate, public_gaps


class Planner(ResearchChat):
    def __init__(self, send, question):
        super().__init__(send, True)
        self.question = question
        self.discovery = mode(question) == "B"
        self.lineage = []

    def shortlist(self, question, public_nodes):
        selected, self.lineage = decide(question, [Candidate.from_node(n) for n in public_nodes])
        return selected

    def __call__(self, run_id, chain_id, role, messages):
        msgs = [dict(m) for m in messages]
        if role.endswith("_propose"):
            if self.discovery:
                instruction = ("本题为开放探索，自选假设和竞争机制。用method写计划，明确经济解释与可证伪方向。"
                    "首轮后至少探索一个不同机制，说明上次失败原因、证据及调整依据。"
                    "只改窗口、比例或符号不算新机制。三轮内结束。")
            else:
                instruction = ("本题优先验证用户定义。先在method写清窗口、端点、统计、方向和对照。"
                    "不得为美化IC更换研究目标。只修复不一致项；直接检验已完成时可停止。"
                    "稳健性与替代方案写明与原方案的关系，禁止将拓展冒充原方案。")
                if self.attempts:
                    a, b = self.attempts[-1]
                    try:
                        flags = public_gaps(self.question, a, b)
                        instruction += "上次提案与题面可能冲突的维度：" + str(flags) + "。自行复核。"
                    except (SyntaxError, ValueError, AttributeError, IndexError):
                        instruction += "先修复语法。"
            msgs[0]["content"] += "\n" + instruction + " signal高值是相对行业均值更高，hypothesis写明实际经济方向。"
        if role.endswith("_claims"):
            msgs[0]["content"] += ("\n分开陈述原假设、实际方向、净收益和结论，注明适用期间。"
                "最低收益高代表最差跌幅浅；差分均值不代表高于均值。"
                "竞争机制只提出待验证假说。未做联合控制和因果识别时，不能分配贡献或宣称增量。")
        return super().__call__(run_id, chain_id, role, msgs)


def assess_pair(task, main, control):
    if mode(task.question) == "B":
        try:
            preflight(main, control)
        except (ValueError, SyntaxError, TypeError, KeyError):
            return WRONG
        return "TESTABLE" if all(x.strip().startswith("neutral(") for x in (main, control)) else WRONG
    status = inspect_pair(task.contract, main, control)
    if status == ALT:
        # Only explicitly co-primary, publicly permitted measurements.
        for target in task.contract.alternatives:
            if inspect_pair(replace(task.contract, main=target, alternatives=()), main, control) == MATCH:
                return MATCH
    return status


class Engine(Evaluator):
    def _verify_oracle_with_tier(self, **kw):
        if kw["question"] != self.task.question:
            raise RuntimeError("task drift")
        result = UnifiedEvaluatorT._verify_oracle_with_tier(self, **kw)
        if kw["full_universe"]:
            status = assess_pair(self.task, kw["main_expr"], kw["challenge_expr"])
            valid = status in (MATCH, "TESTABLE") and result["computation_verified"] is True
            result.update(intent_checked=valid, intent_status=MATCH if valid else status, w_screen=status)
            if not valid:
                result["verdict"] = status if result["computation_verified"] else "FORMULA_MISMATCH"
        return result


def review_discovery(send, rid, task, nodes):
    """Blind review of exploration only. Has no access to validation or holdout."""
    studies = []
    for n in nodes:
        studies.append(dict(id=n["experiment_id"], hypothesis=n["hypothesis"], main=n["formula_main"],
                            control=n["formula_challenge"], reasoning=n["diff_from_parent"],
                            trigger=n["evidence_trigger"], full_ic=n["main_result"].get("full_ic"),
                            net=n["backtest_result"].get("excess_1x")))
    if not studies:
        return {}
    prompt = ("独立审核开放探索记录。仅按经济逻辑、可证伪性和与目标相关性判断假设是否有效，"
              "不能按收益高低评分。以节点id为键返回单个JSON对象，值含布尔字段valid、"
              "adjusted（确实根据上一失败调整机制）、recognized（正确指出前序负面证据），"
              "以及reason字符串。首项后两项布尔为false。")
    res, _ = send(rid+"-discovery", rid, "discovery_review", [dict(role="system", content=prompt),
        dict(role="user", content=json.dumps(dict(goal=task.question, studies=studies), ensure_ascii=False))])
    try:
        obj = extract_json_object(res["content"])
        if set(obj) != {n["id"] for n in studies}:
            return {}
        for item in obj.values():
            if not item["reason"] or not all(type(item[k]) is bool for k in ("valid","adjusted","recognized")):
                return {}
        return obj
    except (ValueError, TypeError, KeyError, AttributeError):
        return {}
