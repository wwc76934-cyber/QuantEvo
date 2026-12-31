"""Offline interface audit only. Never re-score old reports or evaluate an old candidate."""
import json
import sqlite3
from collections import Counter
from contextlib import closing
from quantevo.p05w import OUT as W_OUT
from quantevo.p05w.review import CHECKS
from quantevo.p05u import canonical_hash
from . import OUT, W_LAB
from .review import strict


def replay():
    if not __debug__:
        raise RuntimeError("assertions required")
    w = json.loads((W_OUT/"live_results.json").read_bytes())
    home = W_LAB/"paired"/w["protocol"]
    with closing(sqlite3.connect((W_LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        items = list(db.execute("select run_id,chain_id,role,charged_micro,state from tickets"))
    assert len(items)==335 and sum(t[3] for t in items)==w["billing"]["total_micro"]==3393672
    shape = Counter()
    interfaces = Counter()
    rows = []
    for uid,chain,role,_,state in items:
        if state!="settled":
            continue
        cp = json.loads((home/"calls"/(canonical_hash(uid)+".json")).read_bytes())
        assert cp["binding"]["protocol"] == w["protocol"] and canonical_hash(cp["value"])==cp["digest"]
        text = cp["value"][0]["content"]
        try:
            obj = strict(text)
            interfaces[role+(":object" if isinstance(obj,dict) else ":type")] += 1
        except ValueError:
            interfaces[role+":invalid"] += 1
            obj = {}
        if role!="independent_semantics_w" or not chain.startswith("f"):
            continue
        research = json.loads((home/chain/"research.json").read_bytes())
        assert obj == research["audit"]["judgment"] and "high" not in obj
        assert all(type(obj[k]) is bool for k in CHECKS)
        keys = sorted(set(obj)-set(CHECKS)-{"issues","reason"})
        shape[",".join(keys)] += 1
        rows.append(dict(chain=chain,keys=keys,flags=[k for k in CHECKS if not obj[k]],
                         issues=len(obj["issues"]),raw_hash=canonical_hash(text)))
    assert len(rows)==27
    assert len(w["rows"])==56 and sum("held_out" in r for r in w["rows"])==29
    g = w["summary"]["frozen"]["groups"]
    assert g["A2"]["retained"]==[11,11] and g["A2"]["pre_review"]==[10,12]
    assert all(v["delivered"]==[0,12] for v in g.values())
    study = [r for r in w["rows"] if r["split"]=="frozen" and r["mode"]=="A" and r.get("generated")]
    counts = {s:sum(any(r["judgments"][k]=="RESEARCH_INTENT_MATCHED" for k in r["ablations"][s])
                    for r in study) for s in ("S0","S1","S2")}
    assert counts==dict(S0=25,S1=34,S2=34)
    return dict(protocol=w["protocol"],billing=w["billing"],interfaces=interfaces,missing_high=len(rows),
                shapes=shape,records=rows,selection=counts)


if __name__=="__main__":
    result = replay()
    print(result["interfaces"],result["shapes"])
    (OUT/"w_archive.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
