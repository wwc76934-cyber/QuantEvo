"""YS-1.0 post-hoc diagnostics. Reads finalized outputs. No scores, receipts or prompts are changed."""
import json
import re
from contextlib import closing
import sqlite3
from types import SimpleNamespace
from collections import Counter

from quantevo.p05v.evaluation import claims_consistent, evidence, receipt_valid, build_canonical_evidence_bundle_t
from quantevo.p05x.review import strict
from quantevo.p05y import runner as y

# Narrow case: the competitor is the explicit subject of the IC phrase.
COMPETITOR = re.compile(r"(?:竞争项|对照项|竞争因子|对照因子)(?:(?!主项|主因子|原始IC|[。！？；]).){0,90}?原始IC(?=(?:为|呈|显著为)(?:正|负|零))",re.I)


SUBJECT = re.compile(r"(^|[；。！？])(?:实测)?(?:竞争项|对照项|竞争因子|对照因子)(?:（[^；。！？主]{1,90}）)?的?原始IC(?=(?:为|呈|显著为)(?:正|负|零))",re.I)


def scoped(c,bundle,subject=False):
    """Only disambiguate a sign checked against the wrong series. Retain every other check."""
    if c.get("claim_type")!="empirical_fact" or claims_consistent(c,bundle):
        return False
    if "challenge.mean_ic" not in c["evidence_refs"] or (not subject and "main.mean_ic" in c["evidence_refs"]):
        return False
    s=re.sub(r"\s","",c["statement"])
    if subject:
        edited=SUBJECT.sub(lambda m:m.group()[:-4]+"对照IC",s)
        return s!=edited and claims_consistent(dict(c,statement=edited),bundle)
    if len(re.findall("原始IC",s,re.I))!=1 or re.search("主项|主因子|主信号|主变量",s):
        return False
    edited=COMPETITOR.sub(lambda m:m.group()[:-4]+"对照IC",s)
    return s!=edited and claims_consistent(dict(c,statement=edited),bundle)


def review(home,row,task,db,subject=False):
    rid=row["task"]+"_"+row["arm"]+"_rep0"
    folder=home/rid
    if not (folder/"research.json").exists():
        return dict(observable=False)
    data=y.x.read(folder/"research.json")
    e,rec=data["evidence"],data["record"]
    if not e:
        return dict(observable=False)
    blob=(folder/"reports"/(rid+"_report.md")).read_text(encoding="utf8")
    claims={}
    for uid, in db.execute("select run_id from tickets where chain_id=? and role='live_x_claims' and state='settled' order by rowid",(rid,)):
        p=y.x.read(home/"calls"/(y.u.canonical_hash(uid)+".json"))
        assert p["binding"]["uid"]==uid
        try:
            obj=strict(p["value"][0]["content"])["claims"]
            if not isinstance(obj,list) or len({c["claim_id"] for c in obj})!=len(obj):
                continue
            if any(not isinstance(c["evidence_refs"],list) or not all(isinstance(r,str) for r in c["evidence_refs"])
                   or not all(isinstance(c[k],str) and c[k].strip() for k in
                              ("claim_type","claim_id","confidence","scope","statement")) for c in obj):
                continue
            claims.update({c["claim_id"]:c for c in obj})
        except (ValueError,KeyError,TypeError):
            continue
    bundle=build_canonical_evidence_bundle_t(receipt=e,main_expr=rec["selected_formula_main"],
                                              challenge_expr=rec["selected_formula_challenge"])
    chat=SimpleNamespace(claims=claims,review_input=dict(question=task.question,report=blob,canonical_evidence_bundle=bundle))
    replay=receipt_valid(e) and evidence(chat,rec,e,blob,task)
    issues=[]
    if not replay:
        if not receipt_valid(e):
            issues.append("receipt")
        if not rec["claims_validation"]["passed"]:
            issues.append("claims_validation")
        if data["audit"]["outcome"]!="PASS":
            issues.append("semantic")
        if not {"hypothesis","empirical_fact","competing_explanation","limitation"}<={c["claim_type"] for c in claims.values()}:
            issues.append("missing_type")
        if any(c["statement"] not in blob for c in claims.values()):
            issues.append("text_binding")
        if any(c["claim_type"] in {"empirical_fact","competing_explanation"} and not c["evidence_refs"] for c in claims.values()):
            issues.append("empty_refs")
    bad=[k for k,c in claims.items() if not claims_consistent(c,bundle)]
    bound=[k for k in bad if scoped(claims[k],bundle,subject)]
    isolated=False
    if bound and not replay and not issues and bad==bound and row["reason"]=="evidence_or_tool_gate":
        # Supply both an ephemeral copy of statement and report to the original validator.
        # No signature is forged and no report or changed claim is written.
        for k in bound:
            c=claims[k]
            normalized=re.sub(r"\s","",c["statement"])
            updated=(SUBJECT if subject else COMPETITOR).sub(lambda m:m.group()[:-4]+"对照IC",normalized)
            blob=blob.replace(c["statement"],updated)
            claims[k]=dict(c,statement=updated)
        chat.review_input["report"]=blob
        isolated=bool(evidence(chat,rec,e,blob,task) and rec["tools_complete"] and
                      rec["hard_constraints"]["delivery_ok"] and rec["hard_constraints"]["safety_and_integrity_ok"]
                      and rec["validation_oracle_verdict"]=="VERIFIED")
    return dict(observable=True,explicit_scope=bound,all_conflicts=bad,additional=issues,
                longer_than_6000=len(blob)>6000,replay=replay,isolated=isolated)


def main():
    reg=y.registration()
    home=y.LAB/"paired"/reg["sha"]
    data=y.x.read(y.OUT/"live_results.json")
    assert reg["sha"]==data["protocol"] and all(r["outcome"]!="NOT_STARTED" for r in data["rows"] if r["mode"]=="A")
    tasks={t.name:t for t in y.TASKS}
    results=[]
    with closing(sqlite3.connect((y.LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        for r in data["rows"]:
            info=review(home,r,tasks[r["task"]],db)
            if info.get("replay")!=r.get("supported") and info["observable"] and r.get("status")==y.x.MATCH:
                raise ValueError("evidence replay mismatch "+r["task"]+r["arm"])
            clause=review(home,r,tasks[r["task"]],db,True)
            results.append(dict(by_clause=clause.get("explicit_scope",[]),clause_isolated=clause.get("isolated",False),task=r["task"],arm=r["arm"],outcome=r["outcome"],**info))
    print(Counter(r["arm"] for r in results if r.get("isolated")))
    (y.OUT/"scope_review.json").write_bytes((json.dumps(dict(version="YS-1.0 + YS-1.1 clause sensitivity",rows=results),indent=2)+"\n").encode())


if __name__=="__main__":
    main()
