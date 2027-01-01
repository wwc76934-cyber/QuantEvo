"""Verify all receipts and prices against the original Y manifest and private evidence."""
import json
from types import SimpleNamespace

from experiments.p05x.audit import check_runs, checked, read
from quantevo.p05y import runner as y
from quantevo.p05x.review import decode


def audit():
    if not __debug__:
        raise RuntimeError("assertions required")
    reg = y.registration()
    assert reg==read(y.OUT/"registration.json")
    sha = reg["sha"]
    home = y.LAB/"paired"/sha
    binding,probe = checked(home/"probe.json")
    assert binding==dict(protocol=sha)
    assert [p["outcome"] for p in probe]==["PASS","PASS","SEMANTIC_REJECTED"]
    for p in probe:
        assert dict(case=p["case"],cost=p["cost"],**decode(p["raw"]))==p
    binding,induction = checked(home/"induction.json")
    assert binding==dict(protocol=sha)
    def replay(run,chain,role,messages):
        uid = f"v-{sha[:12]}-{run}-1"
        b,value = checked(home/"calls"/(y.u.canonical_hash(uid)+".json"))
        assert b["messages"]==y.u.canonical_hash(messages)
        return value
    assert y.extract(read(y.OUT/"memory.json"),replay)==induction
    view = SimpleNamespace(LAB=y.LAB,ROOT=y.ROOT,TASKS=y.TASKS,CAP=y.CAP,
                           MODEL=y.x.MODEL,digest=y.x.digest,Engine=y.x.Engine,summarize=y.summarize)
    result = check_runs(view,y.plan(),sha,[{k:p[k] for k in ("case","cost","outcome")} for p in probe],
                        "see separate injected rows","Y3",False)
    result["induction"]=induction
    assert sum(r["micro"] for r in result["rows"])+round((induction["cost"]+sum(p["cost"] for p in probe))*1e6)==result["costs"]
    from quantevo.p05y import metrics
    metrics.analyze(result,home,y.TASKS)
    return result


if __name__=="__main__":
    result = audit()
    (y.OUT/"live_results.json").write_bytes((json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
    print(result["billing"])
