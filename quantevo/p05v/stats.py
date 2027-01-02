"""Task-level descriptive estimates. Unknown outcomes remain in denominators."""
from collections import Counter
from math import comb
import numpy as np

from .intent import ERROR, GAP


def rates(rows):
    answers = [r for r in rows if r["answerable"]]
    missing = [r for r in rows if not r["answerable"]]
    retry = [r for r in answers if r.get("failed_attempts", 0) > 0]

    def ratio(group, key):
        return [sum(r.get(key) is True for r in group), len(group)]

    n = ratio(answers, "delivered")[0]
    micro = sum(r["micro"] for r in rows)
    errors = sum(r["status"] == ERROR for r in rows)
    gaps = sum(r["status"] == GAP for r in rows)
    return dict(delivered=[n, len(answers)], all_delivery=[n, len(rows)],
                all_success=[n + ratio(missing, "correct_refusal")[0], len(rows)],
                first=ratio(answers, "first"), intent=ratio(answers, "intent"),
                numerical=ratio(answers, "numeric"), evidence=ratio(answers, "supported"),
                recovered_to_delivery=ratio(retry, "delivered"), false_refusal=ratio(answers, "refused"),
                correct_refusal=ratio(missing, "correct_refusal"), coverage=[len(rows)-errors-gaps, len(rows)],
                gaps=[gaps, len(rows)], errors=[errors, len(rows)], status=dict(Counter(r["status"] for r in rows)),
                seconds=sum(r["seconds"] for r in rows), calls=sum(r["calls"] for r in rows),
                cost_cny=micro/1e6, per_research_cny=micro/1e6/n if n else None)


def summarize(rows):
    result = {}
    for split in ("dev", "val", "frozen"):
        groups = {a: [r for r in rows if r["split"] == split and r["arm"] == a] for a in ("A0", "A1")}
        paired = [{r["task"]: int(r["delivered"]) for r in g if r["answerable"]} for g in groups.values()]
        a, b = paired
        if {r["task"] for r in groups["A0"]} != {r["task"] for r in groups["A1"]}:
            raise ValueError("missing task pair")
        if not a or a.keys() != b.keys() or any(len(g) != len({r["task"] for r in g}) for g in groups.values()):
            raise ValueError("missing or repeated pair")
        diffs = [b[k]-a[k] for k in sorted(a)]
        wins, losses = diffs.count(1), diffs.count(-1)
        n = wins + losses
        p = min(1., 2 * sum(comb(n, i) for i in range(min(wins, losses)+1)) / 2**n)
        samples = np.random.default_rng(51217).choice(diffs, (10000, len(diffs))).mean(axis=1)
        result[split] = dict(A0=rates(groups["A0"]), A1=rates(groups["A1"]),
            paired=dict(tasks=sorted(a), differences=diffs, mean=sum(diffs)/len(diffs),
                        bootstrap95=np.quantile(samples, [.025, .975]).tolist(), exact_mcnemar=p),
            observed_target=sum(b.values()) >= max(.85 * len(b), sum(a.values())))
    return result
