"""Real panel, development ONLY. No model responses, no sealed split or research delivery."""
import ast
import json

from quantevo.p05w.agent import Engine
from quantevo.p05x.recompute import verify
from . import LAB, OUT, ROOT
from .reachable import pair
from .tasks import TASKS, SEEDS


def check():
    engine = Engine(vault_dir=LAB/"development_check",repo_root=ROOT)
    output = []
    for i,t in enumerate(TASKS):
        if t.name not in SEEDS:
            continue
        if t.split!="dev":
            raise ValueError("development only")
        engine.begin(t,True)
        summary = []
        for main,control in (SEEDS[t.name],pair(i)):
            result = engine._execute_split(split_name="validation",question=t.question,
                hypothesis="受控对照窗口测试",main_expr=main,challenge_expr=control,
                countertest_purpose="competition",countertest_expected="positive",
                history="current",min_names=40,run_backtest=True,full_universe_oracle=True)
            summary.append(dict(main=main,control=control,screen=result["oracle"]["w_screen"],
                                computed=result["oracle"]["computation_verified"],
                                rank_ic=result["main"]["mean_ic"],control_ic=result["challenge"]["mean_ic"],
                                full_ic=result["main"]["full_ic"],coverage=result["main"]["coverage"]))
        if not all(s["computed"] for s in summary) or len({ast.dump(ast.parse(s["main"],mode="eval")) for s in summary})!=1:
            raise RuntimeError("unmatched")
        if [s["screen"] for s in summary]!=["METHOD_MISMATCH","RESEARCH_INTENT_MATCHED"]:
            raise RuntimeError("unexpected method status")
        output.append(dict(task=t.name,results=summary,independent=verify(engine,t,result,main,control)))
        print(t.name,summary,flush=True)
    return output


if __name__=="__main__":
    (OUT/"development.json").write_bytes((json.dumps(check(),indent=2)+"\n").encode())
