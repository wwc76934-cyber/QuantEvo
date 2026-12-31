"""All registered slots remain in the primary denominator, including interrupted runs."""
from collections import Counter
from quantevo.p05w.stats import paired
from quantevo.p05v.intent import ERROR,GAP

INFRA = {"TRANSPORT_ERROR","BUDGET_EXHAUSTED","NOT_STARTED"}
UNCOVERED = INFRA | {"EVAL_GAP","EVAL_ERROR"}


def classify(r,audit,open_ok=True):
    if r["status"] in (ERROR,GAP):
        return ("EVAL_ERROR" if r["status"]==ERROR else GAP,"oracle",r["status"])
    if r["correct_refusal"]:
        return ("CORRECT_REFUSAL","availability","missing_data")
    if not open_ok:
        return ("EVAL_ERROR","discovery","invalid_review")
    if audit and audit["outcome"]!="PASS":
        return (audit["outcome"],"semantic",audit["errors"] or
                [k for k,v in audit["normalized"].items() if v in ("error","unknown")] or ["issues"])
    if r["delivered"] and audit and audit["outcome"]=="PASS":
        return ("DELIVERED","report","verified")
    if r.get("selected") and not audit:
        return ("EVAL_ERROR","semantic","missing_review")
    if r.get("selected"):
        return ("RESEARCH_FAILED","report","evidence_or_tool_gate")
    return ("RESEARCH_FAILED","selection" if r.get("generated") else "proposal",r["status"])


def group(rows):
    n = len(rows)
    counts = Counter(r["outcome"] for r in rows)
    done = n-sum(counts[k] for k in UNCOVERED)
    successes = counts["DELIVERED"]
    total = sum(r.get("micro",0) for r in rows)/1e6
    return dict(status=dict(counts),coverage=[done,n],conditional=[successes,done],delivery=[successes,n],
                infra=[sum(counts[k] for k in INFRA),n],eval_errors=[counts["EVAL_ERROR"],n],
                retained=[sum(bool(r.get(k)) for r in rows) for k in ("submitted","generated")],
                cost_cny=total,per_success=total/successes if successes else None,
                calls=sum(r.get("calls",0) for r in rows),seconds=sum(r.get("seconds",0) for r in rows))


def summarize(rows):
    result = {}
    for arm in ("A0","A2"):
        cohort = [r for r in rows if r["split"]=="frozen" and r["arm"]==arm and r["mode"]=="A"]
        result[arm] = dict(answerable=group([r for r in cohort if r["answerable"]]),
                           refusal=group([r for r in cohort if not r["answerable"]]),all=group(cohort))
    normal = [r for r in rows if r["mode"]=="A" and r["split"]=="frozen" and r["answerable"]]
    if normal and len({(r["task"],r["arm"]) for r in normal})==len(normal):
        result["paired"] = paired(*[[r for r in normal if r["arm"]==a] for a in ("A0","A2")])
        result["paired"].pop("bonferroni_two")
    result["open"] = group([r for r in rows if r["mode"]=="B"])
    return result
