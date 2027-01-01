"""Author fixtures used only offline. No expression lookup in production."""
import json

from quantevo.p05t.intent_contract import check_semantics_t
from quantevo.p05v.harness import preflight
from quantevo.p05v.intent import inspect_pair, MATCH, WRONG
from . import OUT
from .tasks import TASKS
from quantevo.p05w.decision import public_gaps

i = "(hfq_close/hfq_open-1)"
g = "(hfq_open/lag(hfq_close,1)-1)"
r = "ret(hfq_close,1)"
s = "((hfq_high-hfq_low)/hfq_open)"
c = "((hfq_high-hfq_low)/hfq_close)"
p = "(hfq_close-hfq_low)/(hfq_high-hfq_low)"
a = "rolling_mean"
b = "rolling_std"
l = "rolling_min"
h = "rolling_max"
FIXTURES = [
    (f"{b}(turn,21)",f"{a}(turn,21)"),
    (f"{b}({i},26)",f"{a}({i},26)"),
    (f"{a}({g},17)",f"{a}(turn,17)"),
    (f"{a}(delta(turn,1),22)",f"{a}({r},22)"),
    (f"{b}({i},14)",f"{a}(abs({i}),14)"),
    (f"{a}(volume,5)/{a}(volume,27)",f"{a}(amount,5)/{a}(amount,27)"),
    (f"{l}({g},35)",f"{a}({r},35)"),
    (f"{a}({s},13)",f"{a}(turn,13)"),
    (f"{a}({i}-{g},20)",f"{a}({g},20)"),
    (f"-{b}({g},15)",f"-{b}({r},15)"),
    (f"{a}((emin(hfq_open,hfq_close)-hfq_low)/hfq_open,30)",f"{a}({s},30)"),
    (f"{a}({i}*turn,25)",f"{a}(turn,25)"),
    ("(hfq_close-rolling_min(hfq_low,31))/(rolling_max(hfq_high,31)-rolling_min(hfq_low,31))",f"{a}(turn,31)"),
    (f"{h}({r},18)+{l}({r},18)",f"{a}(abs({r}),18)"),
]


def pair(idx):
    return tuple(f"neutral({x})" for x in FIXTURES[idx])


def calibrate():
    out = {}
    for idx, task in enumerate(TASKS[:len(FIXTURES)]):
        main, ctrl = pair(idx)
        value = FIXTURES[idx][0]
        probes = [(main, ctrl), (f"neutral(-(-({value})))", ctrl),
                  (f"neutral(-({value}))", ctrl), (ctrl, main)]
        states = [inspect_pair(task.contract, *x) for x in probes]
        try:
            for m, k in probes[:2]:
                preflight(m, k)
                check_semantics_t(question=task.question, main=m, challenge=k)
            error = ""
        except Exception as exc:
            error = str(exc)[:130]
        out[task.name] = dict(status=states, legacy_error=error, flags=public_gaps(task.question.replace('未乘','不乘'), main, ctrl))
    return out


if __name__ == "__main__":
    out = calibrate()
    for k, x in out.items():
        if x["legacy_error"] or x["flags"] or x["status"] != [MATCH, MATCH, WRONG, WRONG]:
            print(k, x)
    (OUT / "reachable.json").write_bytes((json.dumps(out, indent=2)+"\n").encode())
