"""Post-registration descriptive checks. Needs only the public W export, no model or panel."""
import json
from pathlib import Path
from collections import Counter

FOLDER = Path(__file__).resolve().parent
MATCH = "RESEARCH_INTENT_MATCHED"


def selection(rows, strategy):
    kept = wrong = seats = families = 0
    for r in rows:
        choice = r["ablations"][strategy]
        assert len(choice) == len(r["shortlist"])
        nodes = {n["id"]: n for n in r["nodes"]}
        kept += any(r["judgments"][k] == MATCH for k in choice)
        wrong += sum(r["judgments"][k] != MATCH for k in choice)
        seats += len(choice)
        families += len({nodes[k]["family"] for k in choice})
    can = sum(r["generated"] for r in rows)
    return dict(generated=can, kept=kept, lost=can-kept, wrong=wrong, seats=seats, families=families)


def describe(rows):
    trees = [r for r in rows if "nodes" in r]
    reviews = [r["review_diagnostic"] for r in trees if "review_diagnostic" in r]
    return dict(n=len(rows), trees=len(trees), nodes=sum(len(r["nodes"]) for r in trees),
                families=sum(r["families"] for r in trees),
                changed_to_match=[r["task"]+r["arm"] for r in trees if r["generated"]
                                  and r["judgments"][r["nodes"][0]["id"]] != MATCH],
                choices={s: selection(trees, s) for s in ("S0", "S1", "S2")},
                review_count=len(reviews), missing=sum(bool(z["missing"]) for z in reviews),
                flags=Counter(k for z in reviews for k in z["rejected"]),
                nested=sum(z["nested_only"] for z in reviews),
                nested_after_prior=sum(r.get("pre_review", False) and r["review_diagnostic"]["nested_only"]
                                       for r in trees))


def main():
    data = json.loads((FOLDER / "live_results.json").read_bytes())
    reg = json.loads((FOLDER / "registration.json").read_bytes())
    rows = data["rows"]
    if not __debug__:
        raise RuntimeError("assertions required")
    assert reg["sha"] == data["protocol"]
    assert [[r["task"],r["arm"]] for r in rows] == reg["plan"]["order"]
    assert sum(r["micro"] for r in rows) == data["billing"]["total_micro"]
    assert sum(r["calls"] for r in rows) == data["billing"]["attempts"]
    normal = [r for r in rows if r["split"] == "frozen" and r["mode"] == "A" and r["answerable"]]
    output = {"all": describe(normal)}
    for arm in ("A0","A1","A2"):
        group = [r for r in normal if r["arm"] == arm]
        output[arm] = describe(group)
        for k in ("generated","submitted","pre_review","delivered"):
            assert [sum(r.get(k) is True for r in group),len(group)] == data["summary"]["frozen"]["groups"][arm][k]
    # M = no match, L = generated but lost, P = prior gate failed, R = additional review failed.
    def label(r):
        if r.get("error"):
            return "X"
        return next((tag for k,tag in zip(("generated","submitted","pre_review","delivered"),"MLPR")
                     if not r.get(k)), "D")
    output["paired"] = {name:{r["arm"]:label(r) for r in normal if r["task"]==name}
                        for name in sorted({r["task"] for r in normal})}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
