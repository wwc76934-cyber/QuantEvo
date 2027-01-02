"""Read-only historical defects and independent retrieval checks. No live API, no vault."""
import json
from collections import Counter
from quantevo.p05x import LAB as OLD, OUT as BEFORE
from quantevo.p05y import OUT
from quantevo.p05y.experience import snapshot, retrieve, build
from quantevo.p05y.state import warning
from quantevo.p05y.agent import common_mean, mean_parts


def read(p):
    return json.loads(p.read_bytes())


def historical():
    data = read(BEFORE/"live_results.json")
    root = OLD/"paired"/data["protocol"]
    out = []
    for r in data["rows"]:
        rid = r["task"]+"_"+r["arm"]+"_rep0"
        folder = root/rid
        row = dict(run=rid,outcome=r["outcome"],generated=r.get("generated"),submitted=r.get("submitted"))
        out.append(row)
        if not (folder/"research.json").exists():
            continue
        tree = read(folder/"trees"/(rid+"_tree.json"))
        rec = read(folder/"research.json")
        row["node_count"]=len(tree["nodes"])
        row["audited"]=bool(rec["audit"])
        if not tree["nodes"]:
            reason=tree.get("stop_reason") or ""
            row["claims_complete"]=any(t in reason for t in ("已经完成","已报告","完整完成"))
            row["mask_concern"]=any(t in reason for t in ("掩码","可交易性","成分股标识"))
        elif common_mean(tree["goal"]):
            n,expr=mean_parts(tree["nodes"][0]["formula_challenge"])
            if expr:
                row["control_window"]=[n,common_mean(tree["goal"])]
        if rec["audit"]:
            a=rec["audit"]
            row["protocol_error"]=bool(a["errors"])
            row["semantic"]=a["outcome"]
            row["claims"]=[m["code"] for m in rec["record"]["claims_validation"]["errors"]]
            path=folder/"reports"/(rid+"_report.md")
            row["warnings"]={str(i+1):flags for i,s in enumerate(path.read_text(encoding="utf8").splitlines())
                 if s.startswith("- **[") and (flags:=warning(s,rec["record"]["selected_formula_main"]))}
    return out


def diagnostics():
    rows=historical()
    book=build()
    if book!=read(OUT/"memory.json"):
        raise RuntimeError("source changed")
    store=snapshot(book)
    replay=[]
    for r in book["sources"]:
        if r["split"]!="val":
            continue
        for stage,scope in (("reflect",{"first"}),("report",{"negative","both"})):
            events=scope.intersection(r["events"])
            for arm in ("Y2","Y3","Y4","Y5"):
                _,log=retrieve(store,events,stage,arm,r["key"])
                selected=log["selected"] if log else None
                replay.append(dict(key=r["key"],stage=stage,arm=arm,selected=selected,
                   relevant=bool(log and (selected in log["retrieved"] or arm=="Y5")),
                   observed=None if arm=="Y5" else bool(log and selected.split(".")[-1] in r["events"])))
    return dict(history=rows,check_only=replay)


if __name__=="__main__":
    results=diagnostics()
    (OUT/"diagnosis.json").write_bytes((json.dumps(results,ensure_ascii=False,indent=2)+"\n").encode())
    print(Counter(r["outcome"] for r in results["history"]))
    for arm in ("Y2","Y3","Y4","Y5"):
        checks=[r for r in results["check_only"] if r["arm"]==arm and r["selected"]]
        print(arm,len(checks),sum(r["relevant"] for r in checks),sum(bool(r["observed"]) for r in checks))
