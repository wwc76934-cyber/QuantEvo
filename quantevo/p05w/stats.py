from math import comb
import numpy as np
from quantevo.p05v.stats import rates


def paired(first, second):
    a, b = [{r["task"]: int(r["delivered"]) for r in group if r["answerable"]} for group in (first, second)]
    if not a or a.keys() != b.keys():
        raise ValueError("incomplete pair")
    diff = {k: b[k] - a[k] for k in sorted(a)}
    x = list(diff.values())
    k, m = x.count(1), x.count(-1)
    p = min(1., 2 * sum(comb(k+m, i) for i in range(min(k, m)+1)) / 2**(k+m))
    boot = np.random.default_rng(51218).choice(x, (10000, len(x))).mean(axis=1)
    return dict(deltas=diff, mean=sum(x)/len(x), bootstrap95=np.quantile(boot, [.025,.975]).tolist(),
                exact_mcnemar=p, bonferroni_two=min(1., p*2))


def summarize(rows):
    out = {}
    if len({(r["task"], r["arm"]) for r in rows}) != len(rows):
        raise ValueError("repeated task")
    for split in ("dev","val","frozen"):
        selected = [r for r in rows if r["split"] == split and r["mode"] == "A"]
        arms = {a: [r for r in selected if r["arm"] == a] for a in ("A0","A1","A2")}
        if not all({r["task"] for r in group} == {r["task"] for r in selected} for group in arms.values()):
            raise ValueError("unmatched")
        comparisons = {a: paired(arms[a], arms["A2"]) for a in ("A0", "A1")}
        record = {}
        for arm, items in arms.items():
            normal = [r for r in items if r["answerable"]]
            extra = {k: [sum(r.get(k) is True for r in normal), len(normal)] for k in
                     ("generated", "submitted", "direction", "semantic", "pre_review")}
            record[arm] = dict(rates(items), **extra)
            record[arm]["retained"] = [extra["submitted"][0], extra["generated"][0]]
        n, size = record["A2"]["delivered"]
        out[split] = dict(groups=record, paired=comparisons,
                          observed_target=n >= max(size*.85, record["A0"]["delivered"][0]))
    out["discovery"] = [r for r in rows if r["mode"] == "B"]
    return out
