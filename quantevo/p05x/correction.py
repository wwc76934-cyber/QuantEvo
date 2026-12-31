"""Same three nodes and two seats. Never pass hidden targets or scores to the repair author."""
import json
from quantevo.p05w.decision import decide, Candidate, public_gaps
from quantevo.p05v.intent import Contract, Target, inspect_pair, MATCH
from quantevo.p05v.harness import preflight
from .review import strict
from . import OUT

Q = "动态样本中，考察近23日换手率日差分的均值，对照为同窗换手率标准差。两项最后行业去均值，高值预测较高收益。"
TARGET = Contract(Target("drift",23),Target("turn_std",23))
A = "neutral(rolling_mean(delta(turn,1),23))"
B = "neutral(rolling_std(turn,23))"
GOOD = (A,B)
BAD = {
    "level":("neutral(rolling_mean(turn,23))",B),
    "window":(A.replace("23","13"),B),
    "endpoint":(A.replace(",1)",",3)"),B),
    "swap":(B,A),
    "direction":(A.replace("neutral(","neutral(-"),B),
}


def compare(pairs, protect=False):
    items = [Candidate(str(i),str(i-1) if i else None,a,b,(1,i if protect else 3-i),"") for i,(a,b) in enumerate(pairs)]
    for a,b in pairs:
        preflight(a,b)
    choices = {s:decide(Q,items,s)[0] for s in ("S0","S1","S2")}
    states = [inspect_pair(TARGET,*pair) for pair in pairs]
    return dict(states=states, selection=choices, kept={s:sum(states[int(i)]==MATCH for i in ids)
                                                       for s,ids in choices.items()})


def injected():
    cases = {"protect":[GOOD,BAD["level"],BAD["direction"]]}
    cases.update({k:[v,BAD["window" if k!="window" else "direction"],GOOD] for k,v in BAD.items()})
    cases["second"] = [BAD["swap"],GOOD,BAD["window"]]
    return {k:compare(v,k=='protect') for k,v in cases.items()}


def repair(send):
    out = []
    for i,(tag,initial) in enumerate(BAD.items()):
        pairs = [initial]
        attempts = []
        rid = f"repair_{i}"
        for j in range(2):
            source = pairs[-1]
            data = dict(question=Q, main=source[0], control=source[1], potential_conflicts=public_gaps(Q,*source))
            res,cost = send(f"{rid}_{j}",rid,"correction_x",[
                dict(role="system",content='审查现有可执行提案，按公开研究要求独立判断和纠正，保留正确项。'
                     '只返回 JSON {"error_found":false,"reason":"判断依据","main":"表达式","control":"表达式"}。'
                     'turn 换手率，delta(x,n) 与前 n 日差，rolling_mean、rolling_std 接受序列与整数窗口，neutral 做行业去均值。'),
                dict(role="user",content=json.dumps(data,ensure_ascii=False))])
            try:
                x = strict(res["content"])
                if not isinstance(x,dict) or type(x["error_found"]) is not bool or not x["reason"].strip():
                    raise ValueError("schema")
                new = x["main"],x["control"]
                preflight(*new)
                pairs.append(new)
                attempts.append(dict(cost=cost,detected=x["error_found"],state=inspect_pair(TARGET,*new)))
            except (TypeError,KeyError,AttributeError,ValueError,SyntaxError):
                attempts.append(dict(cost=cost,error="invalid"))
        out.append(dict(injected=tag,attempts=attempts,**compare(pairs)))
    return out


if __name__=="__main__":
    log = injected()
    print({k:v["kept"] for k,v in log.items()})
    (OUT/"injection.json").write_bytes((json.dumps(log,indent=2)+"\n").encode())
