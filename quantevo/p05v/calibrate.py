"""Open calibration only. No fixtures imported by the live agent."""
import csv
import json
from collections import Counter
from pathlib import Path

from quantevo.p05t.intent_contract import derive_intent_contract, verify_research_intent
from quantevo.p05u import canonical_hash

from . import OUT, ROOT
from .benchmark import TASKS
from .cases import CASES
from .intent import ALT, GAP, MATCH, MISSING, WRONG, Contract, Target as T, inspect_pair

G = "hfq_open/lag(hfq_close,1)-1"
I = "hfq_close/hfq_open-1"
R = "ret(hfq_close,1)"
S = "(hfq_high-hfq_low)/hfq_open"
P = "(hfq_close-hfq_low)/(hfq_high-hfq_low)"


def avg(x, n):
    return f"rolling_mean({x},{n})"


def channel(n):
    lo = f"rolling_min(hfq_low,{n})"
    return f"(hfq_close-{lo})/(rolling_max(hfq_high,{n})-{lo})"


def ratio(x, n):
    return f"rolling_mean({x},5)/rolling_mean({x},{n})"


def wrap(x):
    return f"neutral({x})"


# Independent author controls: primary, competitor, equivalent, near-miss.
FIXTURES = {
    "wicks": (avg("(emin(hfq_open,hfq_close)-hfq_low)/hfq_open", 9),
              avg("(hfq_high-emax(hfq_open,hfq_close))/hfq_open", 9),
              "rolling_sum((emin(hfq_close,hfq_open)-hfq_low)/hfq_open,9)/9",
              avg("(hfq_close-hfq_low)/hfq_open", 9)),
    "turbulence": ("-rolling_std(turn,16)", "-rolling_mean(turn,16)",
                   "-1*rolling_std(turn,16)", "-rolling_std(turn,15)"),
    "absolute_moves": (avg(f"abs({G})", 14), avg(f"abs({I})", 14), f"rolling_sum(abs({G}),14)/14",
                       f"abs(rolling_mean({G},14))"),
    "flow": (avg(f"turn*({I})", 11), avg(f"turn*({G})", 11), avg(f"({I})*turn", 11),
             avg(f"lag(turn,1)*({I})", 11)),
    "worst": (f"rolling_min({G},18)", f"rolling_min({I},18)", f"-rolling_max(-({G}),18)",
              f"rolling_min({G},19)"),
    "channel": (channel(37), avg(P, 37), "safe_div(hfq_close-rolling_min(hfq_low,37),"
                "rolling_max(hfq_high,37)-rolling_min(hfq_low,37))", channel(36)),
    "expansion": (ratio("turn", 28), ratio("amount", 28), "safe_div(rolling_mean(turn,5),rolling_mean(turn,28))",
                  ratio("turn", 27)),
    "dispersion": (f"-rolling_std({I},13)", f"-rolling_std({G},13)", f"-rolling_std(-({I}),13)",
                   f"rolling_std({I},13)"),
    "range": (avg(S, 8), avg(f"abs({R})", 8), f"rolling_sum({S},8)/8", avg(S, 9)),
    "participation": (avg("delta(turn,1)", 17), avg("turn", 17), avg("turn-lag(turn,1)", 17),
                      avg("delta(turn,2)", 17)),
}

OPEN = [
    Contract(T("amount_ratio", 22, -1), T("volume_ratio", 22, -1)),
    Contract(T("spread", 12), T("session", 12)),
    Contract(T("turn_cv", 15, -1), T("span_vol", 15, -1)),
]

tail = f"rolling_max({R},20)+rolling_min({R},20)"
shock = "volume/rolling_mean(volume,5)*(" + S + ")"
# Historical witness manifest only, never a dispatch table for evaluation.
WITNESSES = {
    "dev_u01": (T("position", 20), T("span", 20), avg(P, 20), avg(S, 20)),
    "dev_u07": (T("reversal3", 5, -1), T("reversal3", 25, -1),
                "-rolling_mean(ret(hfq_close,3),5)", "-rolling_mean(ret(hfq_close,3),25)"),
    "dev_u11": (T("momentum", 20), T("momentum", 20, -1), avg(R, 20), "-" + avg(R, 20)),
    "val_u04": (T("shock", 5), T("shock", 20), avg(shock, 5), avg(shock, 20)),
    "eval_u04": (T("channel", 60), T("momentum", 60), channel(60), avg(R, 60)),
    "eval_u08": (T("tail", 20), T("scaled_tail", 20), tail, f"({tail})*turn/rolling_mean(turn,20)"),
    "eval_u09": (T("abs_return", 20, -1), T("turnover", 20),
                 "-rolling_mean(abs(ret(hfq_close,1)),20)", avg("turn", 20)),
}


def old(q, a, b):
    return verify_research_intent(question=q, main_expr=a, challenge_expr=b)["intent_status"]


def calibration():
    result = {}
    for task in TASKS:
        c = task.contract
        if c.missing:
            assert inspect_pair(c, "", "") == MISSING
            result[task.name] = MISSING
            continue
        a, b, eq, bad = map(wrap, FIXTURES[task.name])
        pairs = [(a, b), (eq, b), (bad, b), (a, bad)]
        statuses = [inspect_pair(c, *pair) for pair in pairs]
        prior = [old(task.question, *pair) for pair in pairs]
        assert statuses == [MATCH, MATCH, WRONG, WRONG], (task.name, statuses)
        assert not set(prior[:2]) & {WRONG, "INSUFFICIENT_SPECIFICATION", ALT}, (task.name, prior)
        result[task.name] = dict(old=prior, new=statuses)
    for c, (_, _, _, a, b) in zip(OPEN, CASES, strict=True):
        assert inspect_pair(c, wrap(a), wrap(b)) == MATCH
    return result


def history(u):
    out = {}
    with (ROOT / "experiments/p05u/acceptance/tasks.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 107
    for prefix, (main, comp, a, b) in WITNESSES.items():
        sample = [r for r in rows if r["task"].startswith(prefix + "_")]
        tid = sample[0]["task"]
        q = json.loads(next((u / "trees").glob(tid + "_*_tree.json")).read_bytes())["goal"]
        contract = derive_intent_contract(q)
        assert not any((contract.required_observables, contract.required_temporal_endpoints,
                        contract.required_structural_relations))
        c = Contract(main, comp, outer="", exhaustive=False)
        legacy = old(q, wrap(a), wrap(b))
        assert legacy == "FORMULA_COMPUTATION_CORRECT" and inspect_pair(c, wrap(a), wrap(b)) == MATCH
        observations = Counter()
        for r in sample:
            path = u / "task_ckpts" / f"{tid}_{r['arm']}_rep0.json"
            val = json.loads(path.read_bytes())["value"]
            assert canonical_hash(val) == r["checkpoint"]
            if "intent" in r["failed"]:
                observations[inspect_pair(c, val["selected_formula_main"], val["selected_formula_challenge"])] += 1
        out[tid] = dict(question=q, previous=legacy, witness=MATCH, observed_formula_only=observations)
    return out


if __name__ == "__main__":
    import sys
    data = dict(calibration=calibration(), history=history(Path(sys.argv[1])))
    (OUT / "calibration.json").write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    print({k: v["observed_formula_only"] for k, v in data["history"].items()})
