"""Fixed examples plus the single observed precheck and Y3 delivery. No new market runs."""
import json
import re
from .audit import read,y


def examples():
    result=read(y.OUT/"live_results.json")
    assert not result["interim"]
    root=y.LAB/"paired"/result["protocol"]
    tasks={t.name:t for t in y.TASKS}
    out=y.ROOT/"docs/p05y/reports"
    out.mkdir(exist_ok=True)
    data=[]
    for name,arm in [("yc1","Y3"),("y01","Y3"),("yb","Y3"),("y06","Y4"),("y11","Y3")]:
        row,=[r for r in result["rows"] if (r["task"],r["arm"])==(name,arm)]
        rid=f"{name}_{arm}_rep0"
        folder=root/rid
        path=folder/"reports"/(rid+"_report.md")
        assert y.x.digest(path)==row["report_sha"]
        tree=read(folder/"trees"/(rid+"_tree.json"))
        trace=read(folder/"journal.json")
        assert trace["question"]==tree["goal"]==tasks[name].question
        nodes=[{k:n[k] for k in ("experiment_id","parent_id","method","hypothesis","formula_main",
                 "formula_challenge","diff_from_parent","action_kind")} for n in tree["nodes"]]
        case=dict(task=name,arm=arm,question=tree["goal"],nodes=nodes,selection=row["selected"],
                  outcome=row["outcome"],proposals=trace["proposals"],retrieval=trace["retrieval"],
                  readback=trace["readback"],warnings=trace["warnings"],receipts=[
                     {k:e[k] for k in ("phase","status","period","receipt","comparison","style","portfolio") if k in e}
                     for e in trace["events"]],tickets=row["tickets"],report_sha=row["report_sha"])
        if re.search(r"\d{6}\.(SZ|SH|BJ)|[A-Z]:[/\\]|\bsk-|\.lab|股票代码|个股代码|github_pat_",
                     json.dumps(case,ensure_ascii=False)+path.read_text(encoding="utf8")):
            raise RuntimeError("review required")
        data.append(case)
        (out/(name+".md")).write_bytes(path.read_bytes())
    (y.OUT/"cases.json").write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())


if __name__=="__main__":
    examples()
