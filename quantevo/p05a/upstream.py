"""Inventory pinned local research sources without copying data or dependency code."""
import subprocess
from . import LAB,OUT,save


def inventory():
    result={}
    for repo,path in {
        'NovaHarness':'src/evaluator/benchmark/ff_judge.py','AlphaBench':'agent/generator_qlib.py',
        'QBench':'grader/evaluate_q01.py','QuantitativeFinance-Bench':'.github/scripts/run_eval.py',
        'QuantaAlpha':'quantaalpha/app/benchmark/factor/eval.py','RD-Agent':'rdagent/app/benchmark/factor/eval.py',
        'qlib':'qlib/backtest/backtest.py','pi':'packages/agent/src/agent-loop.ts'}.items():
        def git(*args):
            return subprocess.check_output(['git','-C',str(LAB.parent/'src'/repo),*args],text=True,encoding='utf8').strip()
        files=git('ls-tree','-r','--name-only','HEAD').splitlines()
        code=git('show','HEAD:'+path)
        names=[x.split('(')[0][:75] for x in code.splitlines() if x.startswith(('class ','def ','export async function '))]
        license=git('show','HEAD:LICENSE').strip()[:60] if 'LICENSE' in files else 'no root LICENSE'
        result[repo]=dict(url=git('remote','get-url','origin'),sha=git('rev-parse','HEAD'),
            date=git('show','-s','--format=%cs','HEAD'),file=path,blob=git('rev-parse','HEAD:'+path),
            symbols=names[:5],license_header=license)
        print(repo,license.splitlines()[0],names[:3])
    save(OUT/'quant-upstreams.json',result)


if __name__=='__main__':
    inventory()
