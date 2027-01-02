"""Post-lock measurements only. No output of this module is visible to research agents."""
import sqlite3
import re
from collections import Counter
from contextlib import closing
from . import runner
from .state import warning
from .runner import x, ARMS


def diagnosis(home,row,task):
    rid = task.name+"_"+row["arm"]+"_rep0"
    path = home/rid
    if not (path/"research.json").exists():
        return {}
    log = x.read(path/"trees"/(rid+"_tree.json"))
    file = path/"journal.json"
    j = x.read(file) if file.exists() else {}
    attempts = log["attempts"]
    marks = [row["judgments"][n["experiment_id"]] for n in log["nodes"]]
    matched = [v==x.MATCH for v in marks]
    initial_error = bool(matched and not matched[0])
    corrected = initial_error and any(matched[1:])
    harmful = bool(matched and matched[0] and any(
        not ok and n["action_kind"]=="control_repair" for ok,n in zip(matched,log["nodes"])))
    report = path/"reports"/(rid+"_report.md")
    flags = None
    if report.exists():
        main = next((n["formula_main"] for n in log["nodes"] if n["experiment_id"]==row["selected"]),"")
        lines = [s for s in report.read_text(encoding="utf8").splitlines() if s.startswith("- **[")]
        if lines:
            flags = sorted({f for s in lines for f in warning(s,main)})
    claims_done = bool(re.search("已完成|已在.*完成|已报告|均已.*计算",log.get("stop_reason") or ""))
    repeated = Counter(a["status"] for a in attempts if a["status"].startswith("rejected"))
    events = j.get("events",[])
    audits = []
    for e in events:
        if e["phase"]=="exploration" and e["status"]=="EXECUTED":
            audits.append(any(e["main"]==n["formula_main"] and e["control"]==n["formula_challenge"]
                              and e["panel"]==n["data_snapshot"] for n in log["nodes"]))
        if e["phase"]=="report":
            audits.append(e["receipt"]==row.get("receipt"))
    proposals = j.get("proposals",[])
    fixes = [p for p in proposals if p.get("change")]
    hits = j.get("retrieval",[])
    answered=j.get("readback",[])
    return dict(readback=[sum(a["correct"] for a in answered),sum(a["answered"] for a in answered),len(answered)],
                duplicate=any("DUPLICATE_EXPERIMENT" in str(a.get("rejection_reason")) for a in attempts),
                alert_fixed=bool(j.get("warnings") and flags==[]),
                initial_error=initial_error,initial_correct=bool(matched and matched[0]),
                corrected=corrected,harmful_repair=harmful,report_flags=flags,
                false_completion=not log["nodes"] and claims_done,
                repeated=any(v>1 for v in repeated.values()),
                state_links=[sum(audits),len(audits)],retrieval=hits,
                stages=[(e["phase"],e["status"]) for e in events],
                attempted_revision=bool(fixes),wrong_to_right_delivered=corrected and row["delivered"],
                evidence_bound=bool(row.get("receipt")),draft_flags=j.get("drafts",[]),
                plan_completed=bool(row.get("selected") and report.exists() and row.get("review")),
                attempts=len(attempts))


def analyze(result,home,tasks):
    by_name={t.name:t for t in tasks}
    with closing(sqlite3.connect((runner.LAB/"ledger.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        for row in result["rows"]:
            rid = row["task"]+"_"+row["arm"]+"_rep0"
            p,c,r=db.execute("select sum(prompt_tokens),sum(completion_tokens),sum(reasoning_tokens) "
                "from tickets where chain_id=?",(rid,)).fetchone()
            row.update(tokens=dict(prompt=p,completion=c,reasoning=r),
                       diagnostics=diagnosis(home,row,by_name[row["task"]]))
    metrics = {}
    for arm in ARMS:
        rows=[r for r in result["rows"] if r["arm"]==arm and r["mode"]=="A"
              and r["split"]=="frozen" and r["answerable"]]
        data=[r["diagnostics"] for r in rows if r["diagnostics"]]
        reports=[d for d in data if d["report_flags"] is not None]
        links=[d["state_links"] for d in data]
        count=lambda k:sum(d[k] for d in data)
        metrics[arm]=dict(all=len(rows),observed=len(data),
            completed=[count("plan_completed"),len(rows)],
            false_completion=[count("false_completion"),len(data)],
            natural_recovery=[count("corrected"),count("initial_error")],
            corrected_delivery=[count("wrong_to_right_delivered"),count("corrected")],
            harmful_repair=[count("harmful_repair"),count("initial_correct")],
            repeated_failure=[count("repeated"),len(data)],
            report_alerts=[sum(bool(d["report_flags"]) for d in reports),len(reports)],
            joint_alerts=[sum("joint_not_run" in d["report_flags"] for d in reports),len(reports)],
            state_readback=[sum(d["readback"][i] for d in data) for i in range(3)],
            duplicate=[count("duplicate"),len(data)],
            state_binding=[sum(a for a,b in links),sum(b for a,b in links)],
            tokens={k:sum(r["tokens"][k] or 0 for r in rows) for k in ("prompt","completion","reasoning")})
    delta=result["summary"]["paired"].get("Y2_Y3",{}).get("deltas",{})
    metrics["negative_transfer"]=[sum(v<0 for v in delta.values()),len(delta)]
    comp = {r["task"]:r for r in result["rows"] if r["arm"]=="Y2"}
    matched = []
    for r in result["rows"]:
        if r["arm"]!="Y3" or not r["answerable"] or r["split"]!="frozen" or r["mode"]!="A":
            continue
        parent=comp[r["task"]]
        d,p=r["diagnostics"],parent["diagnostics"]
        if d.get("retrieval") and p:
            matched.append(dict(task=r["task"],delta=int(r["delivered"])-int(parent["delivered"]),
                           difference_micro=r["micro"]-parent["micro"],
                           duplicate_avoided=p["duplicate"] and not d["duplicate"],
                           duplicate_added=d["duplicate"] and not p["duplicate"],
                           corrected=d["corrected"] and not p["corrected"],
                           changed_attempts=d["attempts"]!=p["attempts"]))
    metrics["exposed_pairs"]=matched
    result["diagnostics"]=metrics
