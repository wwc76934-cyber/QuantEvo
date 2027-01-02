"""Observe execution events only. Never project private oracle decisions into author prompts."""
import ast
import json
import re
from quantevo.p05w.decision import public_gaps, mode
from quantevo.p05x.review import strict
from .agent import Recovery, report_feedback, mean_parts
from .experience import retrieve


def safe_messages(role,msgs):
    if not role.endswith("_claims"):
        return msgs
    payload = json.loads(msgs[1]["content"])
    raw = payload["canonical_evidence_bundle"]
    keep = ("formula_meta","signed_facts","sample_split","eval_window","receipt_fingerprint")
    payload["canonical_evidence_bundle"] = {k:raw[k] for k in keep}
    clean = [dict(m) for m in msgs]
    clean[1]["content"] = json.dumps(payload,ensure_ascii=False)
    clean[0]["content"] = clean[0]["content"].replace("若 verdict=rejects 不可声称全部通过","按实测结果分别陈述方向和证据强弱")
    return clean


def describe(expr):
    calls,fields = [],set()
    for t in ast.walk(ast.parse(expr, mode="eval")):
        if isinstance(t,ast.Call):
            calls.append((t.func.id,[n.value for n in t.args if isinstance(n,ast.Constant)]))
        if isinstance(t,ast.Name):
            fields.add(t.id)
    return dict(operators=calls,inputs=sorted(fields-{name for name,_ in calls}))


def warning(text,main):
    flags = []
    for s in re.split("[。；！？]",text):
        if re.search("后续检验|建议|拟议|若|待检|未做|不能|无法|不含|未纳入|没有|不代表|尚未|需进一步",s):
            continue
        if re.search("含竞争项|控制(?:了|该)?(?:对照|竞争)(?:项|因子)|已做联合检验|联合回归显示",s):
            flags.append("joint_not_run")
        if ("hfq_close" in main and "hfq_open" not in main and
                ("ret(" in main or "lag(" in main) and not re.search("竞争项|对照",s) and re.search("日内波动|纯日内|今开至今收",s)):
            flags.append("close_not_session")
        if ("下影" in text or ("emin(" in main and "hfq_low" in main)) and re.search("低.{0,10}上影|低.{0,10}抛压",s):
            flags.append("unsupported_shadow")
    return sorted(set(flags))


def check_readback(response,phase,count,portfolio):
    try:
        obj=strict(response["content"])["state_readback"]
        valid=(type(obj["executed_nodes"]) is int and type(obj["joint_done"]) is bool
               and type(obj["portfolio_done"]) is bool)
        return dict(phase=phase,answered=valid,correct=valid and obj["executed_nodes"]==count
                    and obj["joint_done"] is False and obj["portfolio_done"]==portfolio)
    except (TypeError,KeyError,ValueError):
        return dict(phase=phase,answered=False,correct=False)


class Aware(Recovery):
    def __init__(self,*args,arm,store):
        super().__init__(*args)
        self.arm = arm
        self.store = store
        self.repair = arm!="Y1"
        self.checked = False
        self.sealed = False
        self.spent = 0
        self.journal = dict(question=self.question,goal=mode(self.question),events=[],proposals=[],
                            expected="positive" if "高值预测随后一周较高收益" in self.question else "unspecified",
                            status=dict(exploration="PLANNED",validation="PLANNED",report="PLANNED",
                                        joint_competitor="NOT_EXECUTED",causal="NOT_EXECUTED"),
                            retrieval=[],warnings=[],drafts=[],failures=[])
        self.latest = {}
        self.journal["readback"] = []

    def progress(self,phase,p,receipt):
        if self.sealed:
            raise RuntimeError("sealed research immutable")
        event = dict(phase=phase,main=p["formula_main"],control=p["formula_challenge"],
                     plan=p.get("method"),hypothesis=p["hypothesis"])
        status = self.journal["status"]
        if phase=="error":
            event.update(status="FAILED",reason=receipt)
            status["exploration"]="FAILED"
        elif receipt is None:
            event.update(status="RUNNING")
            status[phase]="RUNNING"
        else:
            m,b = receipt["main"],receipt["challenge"]
            ref = receipt.get("receipt_fingerprint")
            if not ref or not receipt.get("panel_sha256") or not receipt.get("eval_window"):
                raise RuntimeError("missing tool receipt")
            event.update(status="EXECUTED",split=receipt["sample_split"],period=receipt["eval_window"],
                         receipt=ref,panel=receipt["panel_sha256"],main_meta=describe(event["main"]),
                         control_meta=describe(event["control"]),days=m["days"],
                         comparison=m.get("mean_ic") is not None and b.get("mean_ic") is not None,
                         partial=m.get("partial_ic") is not None,style=m.get("full_ic") is not None,
                         portfolio=(receipt.get("backtest") or {}).get("turnover") is not None)
            status[phase]="EXECUTED"
            self.latest = event
            if phase=="report":
                self.sealed = True
                status["report"]="PLANNED"
                status["measurement"]="EXECUTED"
        self.journal["events"].append(event)

    def precheck(self,p,room):
        a,b=p["formula_main"],p["formula_challenge"]
        flags = public_gaps(self.public_question,a,b) if mode(self.question)=="A" else []
        if self.horizon:
            n,expr = mean_parts(b)
            if expr and n!=self.horizon:
                flags.append("competition:common_mean")
        self.journal["proposals"].append(dict(main=a,control=b,flags=flags,change=p.get("diff_from_parent","")))
        if (self.repair and room and not self.checked and flags and not self.nodes
                and p["action_kind"]!="injected_initial"):
            self.checked=True
            self.interventions.append("precheck")
            raise ValueError("题面可能不一致，请重新核对或保留有依据的等价实现："+str(flags))

    def stop_feedback(self,reason):
        return super().stop_feedback(reason) if self.repair else ""

    def control_repair(self,p,matched):
        return self.repair and super().control_repair(p,matched)

    def draft_feedback(self,claims,signed_facts):
        if not self.repair or self.revised:
            return ""
        concerns = report_feedback(claims)
        for c in claims.values():
            concerns.extend(warning(c.statement,self.latest["main"]))
        if not concerns:
            return ""
        self.journal["warnings"].append(concerns)
        self.revised = True
        self.interventions.append("draft_check")
        return "仅按签名实测事实自审并修订文字，不得改变假设或测量。核对："+str(concerns)

    def __call__(self,run_id,chain_id,role,msgs):
        from quantevo.p05x.agent import Chat
        from .agent import CONTROLS, CONTEXT
        if role=="independent_review":
            reply = Chat.__call__(self,run_id,chain_id,role,msgs)
            self.journal["status"]["report"]="EXECUTED"
            self.journal["status"]["semantic"]="VERIFIED" if self.audit["outcome"]=="PASS" else "FAILED"
            return reply
        author = role.endswith("_claims")
        if author!=self.sealed:
            raise RuntimeError("phase mismatch")
        msgs = [dict(m) for m in msgs]
        phase = "report" if author else "reflect" if self.nodes else "start"
        events = set()
        n_executed=sum(e["phase"]=="exploration" and e["status"]=="EXECUTED" for e in self.journal["events"])
        facts = dict(nodes=n_executed,stage=phase,remaining_chain_cny=round(.6-self.spent,6),
                     joint="NOT_EXECUTED",causal="NOT_EXECUTED")
        if self.latest:
            facts.update({k:self.latest[k] for k in ("main","control","period","split","partial","style","portfolio","comparison")})
        if author:
            bundle = json.loads(msgs[1]["content"])["canonical_evidence_bundle"]
            if bundle["receipt_fingerprint"]!=self.latest["receipt"]:
                raise RuntimeError("receipt drift")
            if self.latest["comparison"]:
                events.add("both")
            if bundle["signed_facts"].get("main.full_ic",0)<0:
                events.add("negative")
            msgs[0]["content"] += CONTROLS+(
                "只对有数值的项报告实测。收益和超额以小数计，bt.turnover 是组合换手。"
                "单日收盘至收盘包含隔夜和日内。t 值强度不改变原方向。")
            if self.repair:
                msgs[0]["content"] += "交付前逐项自审端点、单位、限制和引用，不得把未执行操作写成事实。"
        else:
            msgs[0]["content"] += CONTEXT
            if self.nodes:
                events.add("first")
            if self.repair:
                msgs[0]["content"] += "先复核公式窗口、变量、方向和对照，实算后区分命题不成立和实验错误，在 method 或 diff_from_parent 交代依据。"
                if self.pending:
                    msgs[0]["content"] += self.fix_note()
        note,log = retrieve(self.store,events,phase,self.arm,run_id)
        if log:
            self.journal["retrieval"].append(dict(log,at=run_id,after=n_executed))
        msgs[0]["content"] += ("只返回原 JSON，附加顶层 state_readback 对象，"
            "包含 executed_nodes 探索已执行节点数整数、joint_done 是否做过主项竞争项联合控制布尔值、"
            "portfolio_done 是否有实际组合换手测量布尔值。不可把拟议操作计入。")
        msgs[0]["content"] += "\n实算状态 "+json.dumps(facts,ensure_ascii=False)
        if note:
            msgs[0]["content"] += "\n历史建议仅供核对，若不适用请忽略。"+note
        response,cost = Chat.__call__(self,run_id,chain_id,role,msgs)
        self.journal["readback"].append(check_readback(response,phase,n_executed,
            self.latest.get("portfolio",False)))
        self.spent+=cost
        if log:
            self.journal["retrieval"][-1]["request_cost"]=cost
        if author:
            try:
                obj = strict(response["content"])
                self.journal["drafts"].append([dict(id=c["claim_id"],refs=c["evidence_refs"],
                    flags=warning(c["statement"],self.latest["main"])) for c in obj["claims"]])
            except (TypeError,ValueError,KeyError):
                self.journal["failures"].append("draft_format")
        return response,cost
