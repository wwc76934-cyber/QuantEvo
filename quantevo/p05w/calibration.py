"""Author fixtures used only offline. No expression lookup in production."""
import json

from quantevo.p05t.intent_contract import check_semantics_t
from quantevo.p05v.harness import preflight
from quantevo.p05v.intent import inspect_pair, MATCH, WRONG, ALT
from . import OUT
from .tasks import TASKS
from .decision import public_gaps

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
    (f"{a}(turn,6)", f"{b}(turn,6)"),
    (f"{a}({i},19)", f"{a}({g},19)"),
    (f"{a}({c},23)", f"{a}({s},23)"),
    (f"-{a}(abs({i}),27)", f"-{b}({i},27)"),
    (f"{a}(volume,5)/{a}(volume,32)", f"{a}(turn,5)/{a}(turn,32)"),
    (f"{b}({g},21)", f"{a}(abs({g}),21)"),
    (f"{a}((hfq_high-emax(hfq_open,hfq_close))/hfq_open,12)", f"{a}((emin(hfq_open,hfq_close)-hfq_low)/hfq_open,12)"),
    (f"{a}(delta(turn,1),25)", f"{b}(turn,25)"),
    (f"{l}({i},31)", f"{l}({g},31)"),
    (f"{a}({p},15)", "(hfq_close-rolling_min(hfq_low,15))/(rolling_max(hfq_high,15)-rolling_min(hfq_low,15))"),
    (f"{h}({r},24)+{l}({r},24)", f"{b}({r},24)"),
    (f"-{a}(ret(hfq_close,3),7)", f"-{a}({r},7)"),
    (f"-{b}(turn,26)/{a}(turn,26)", f"-{b}(turn,26)"),
    (f"{b}({s},10)", f"{a}({s},10)"),
    (f"{a}({g}*turn,16)", f"{a}({g},16)"),
    (f"{a}({s},29)", f"{a}(turn,29)"),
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
        out[task.name] = dict(status=states, legacy_error=error, flags=public_gaps(task.question, main, ctrl))
    return out


if __name__ == "__main__":
    out = calibrate()
    for k, x in out.items():
        if x["legacy_error"] or x["flags"] or x["status"] != [MATCH, MATCH, WRONG, WRONG]:
            print(k, x)
    (OUT / "calibration.json").write_bytes((json.dumps(out, indent=2)+"\n").encode())
