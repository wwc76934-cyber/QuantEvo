"""Shared publication gate and a public-only W planner."""
import json
from quantevo.p05v.harness import ResearchChat
from quantevo.p05w.agent import Planner
from .review import decode, material, messages, strict


class Chat:
    def __init__(self, send, question, improved, report):
        self.send = send
        self.report = report
        self.question = question
        self.public_question = question.replace("未乘","不乘")
        self.hypothesis = None
        self.audit = None
        self.review_input = None
        self.trace = []
        self.inner = (Planner(self.dispatch,self.public_question) if improved
                      else ResearchChat(self.dispatch,False))
        self.claims = self.inner.claims
        self.changes = self.inner.changes

    def shortlist(self,question,nodes):
        if question!=self.question:
            raise RuntimeError("question drift")
        return self.inner.shortlist(self.public_question,nodes)

    def dispatch(self, run_id, chain_id, role, msgs):
        response,cost = self.send(run_id,chain_id,role,msgs)
        try:
            obj = strict(response["content"])
            if not isinstance(obj,dict):
                raise ValueError("root")
            if role.endswith("_claims"):
                claims = obj["claims"]
                if not isinstance(claims,list) or not claims or len({c["claim_id"] for c in claims})!=len(claims):
                    raise ValueError("claims")
                for c in claims:
                    if not all(isinstance(c[k],str) and c[k].strip() for k in
                               ("claim_id","claim_type","statement","confidence","scope")):
                        raise ValueError("claim_type")
                    if not isinstance(c["evidence_refs"],list) or not all(isinstance(k,str) for k in c["evidence_refs"]):
                        raise ValueError("refs")
        except (KeyError,TypeError,ValueError,RecursionError) as exc:
            self.trace.append(dict(role=role, error=type(exc).__name__))
            # Underlying bounded author retry. The unmodified response lives in calls/.
            return dict(response,content="{}"),cost
        return response,cost

    def __call__(self, run_id,chain_id,role,msgs):
        if role=="independent_review":
            data = json.loads(msgs[-1]["content"])
            report = self.report.read_text(encoding="utf8")
            if data["report"]!=report[:6000] or data["question"]!=self.question:
                raise RuntimeError("report binding drift")
            self.review_input = dict(data,report=report)
            b = data["canonical_evidence_bundle"]
            fm = b["formula_meta"]
            packet = material(self.question,fm["main_expr"],fm["challenge_expr"],
                              b["signed_facts"],report,b["eval_window"],self.hypothesis)
            resp,cost = self.send(run_id,chain_id,"semantic_x",messages(packet))
            log = self.audit = decode(resp["content"])
            valid = log["outcome"]=="PASS"
            result = log["normalized"] if not log["errors"] else None
            # Lossless negative bridge to the legacy report validator. No second model decision.
            reasons = result["issues"] if result else log["errors"]
            adapter = dict(pass_finance=valid,pass_semantics=valid,issues=reasons,
                           summary=result["reason"] if result else "审核协议错误")
            return dict(resp,content=json.dumps(adapter,ensure_ascii=False)),cost
        if role.endswith("_claims"):
            self.hypothesis = json.loads(msgs[1]["content"])["selected_hypothesis"]
        if self.inner.improved:
            msgs = [dict(m) for m in msgs]
            if role.endswith("_claims"):
                msgs[0]["content"] += (
                    "以用户问题为原假设，即使实测相反也不得把假设改成实测方向。逐字核对最终公式分母、"
                    "滞后、统计窗口，把行业内相对高值与样本相关性分开。只报告确已做的检验。"
                    "说明风险暴露及两倍成本。对照同向不能证明增量。缺少联合检验就明确保留机制判断。")
            if role.endswith("_propose"):
                msgs[0]["content"] += ("行业信息由 neutral 算子自动取得。复核上轮定义与题面，"
                                      "发现错误请在 diff_from_parent 说明依据并重做；负IC本身无需修正。")
        return self.inner(run_id,chain_id,role,msgs)
