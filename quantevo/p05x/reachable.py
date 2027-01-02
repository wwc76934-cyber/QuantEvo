"""Author fixtures used only offline. No expression lookup in production."""
import json

from quantevo.p05t.intent_contract import check_semantics_t
from quantevo.p05v.harness import preflight
from quantevo.p05v.intent import inspect_pair, MATCH, WRONG, ALT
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
shock=f"(volume/{a}(volume,5)*{s})"
tail=f"({h}({r},34)+{l}({r},34))"
FIXTURES = [
    (f"{a}({shock},13)",f"{a}({s},13)"),
    (f"-{l}({i},22)",f"{a}(abs({i}),22)"),
    (f"{a}(turn,18)",f"{a}({r},18)"),
    (f"{a}({shock},33)",f"{b}(turn,33)"),
    (f"{a}({i}-{g},12)",f"{a}({r},12)"),
    (f"{a}(amount,5)/{a}(amount,14)",f"{a}(volume,5)/{a}(volume,14)"),
    (f"{a}(delta(turn,1),20)",f"{b}(turn,20)/{a}(turn,20)"),
    (f"{a}({i}*turn,17)",f"{a}({i},17)"),
    (f"{l}({g},11)",f"{a}({g},11)"),
    (f"-{a}(abs({r}),28)",f"-{b}({r},28)"),
    (f"{a}((emin(hfq_open,hfq_close)-hfq_low)/hfq_open,16)",f"{a}({p},16)"),
    (f"{tail}*turn/{a}(turn,34)",tail),
    (f"{a}(abs({g}),9)",f"{a}(abs({r}),9)"),
    ("(hfq_close-rolling_min(hfq_low,19))/(rolling_max(hfq_high,19)-rolling_min(hfq_low,19))",f"{a}({r},19)"),
    (f"{a}((hfq_high-emax(hfq_open,hfq_close))/hfq_open,36)",f"{a}({c},36)"),
    (f"-{b}({r},8)",f"-{b}({s},8)"),
    (f"{a}(ret(hfq_close,3),27)",f"{a}({i},27)"),
    (f"-{a}({g}*turn,24)",f"-{b}({g},24)"),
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
