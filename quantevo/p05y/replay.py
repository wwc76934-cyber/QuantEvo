"""Read X proposals and reports only. No access to any old vault."""
import json
import hashlib
from types import SimpleNamespace
from pathlib import Path
from quantevo.p05x import LAB,OUT as BEFORE
from quantevo.p05x.review import strict
from quantevo.p05x.tasks import TASKS
from .agent import Recovery,report_feedback
from . import OUT


def read(p):
    return json.loads(p.read_bytes())


def replay():
    old = read(BEFORE/"live_results.json")
    root = LAB/"paired"/old["protocol"]
    questions = {t.name:t.question for t in TASKS}
    output = []
    for r in old["rows"]:
        if r["outcome"]=="TRANSPORT_ERROR" or r["mode"]!="A":
            continue
        task,arm=r["task"],r["arm"]
        rid=task+"_"+arm+"_rep0"
        work=root/rid
        chat=Recovery(None,questions[task],True,None)
        tree=read(work/"trees"/(rid+"_tree.json"))
        info=dict(task=task,arm=arm,outcome=r["outcome"],control_warning=False,
                  stop_check=False,report_warning=False)
        if tree["nodes"]:
            n=tree["nodes"][0]
            chat.observe_executed([(n["experiment_id"],n["formula_main"],n["formula_challenge"])])
            info["control_warning"]=bool(chat.pending)
        elif r["refused"]:
            info["stop_check"]=bool(chat.stop_feedback(tree["stop_reason"]))
        if r.get("selected"):
            claims={}
            count=0
            for t in r["tickets"]:
                if t["role"]!="live_x_claims" or t["state"]!="settled":
                    continue
                count+=1
                uid=f"v-{old['protocol'][:12]}-{rid}-claims-{count}"
                name=hashlib.sha256(json.dumps(uid).encode()).hexdigest()
                checkpoint=read(root/"calls"/(name+".json"))
                if checkpoint["binding"]["uid"]!=uid:
                    raise RuntimeError("response binding")
                for c in strict(checkpoint["value"][0]["content"])["claims"]:
                    claims[c["claim_id"]]=SimpleNamespace(**c)
            info["report_warning"]=bool(report_feedback(claims))
        output.append(info)
    return output


if __name__=="__main__":
    rows=replay()
    for k in ("control_warning","stop_check","report_warning"):
        print(k,[r["task"]+r["arm"] for r in rows if r[k]])
    (OUT/"replay.json").write_bytes((json.dumps(rows,indent=2)+"\n").encode())
