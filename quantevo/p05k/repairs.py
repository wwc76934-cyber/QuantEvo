"""Novel synthetic repairs. One independent model answer per case. Hidden oracle stays local."""
import tempfile,time
from pathlib import Path
import numpy as np
import pandas as pd
from quantevo.p05b.research_service import run_isolated_factor_worker
from quantevo.p05i.finalize import publish
from . import LAB,OUT,read,fingerprint
from .pilot import once
from .recovery import diagnose
from .preflight import probe,sample,static
from .reference import extract

HEADER='import numpy as np\nimport pandas as pd\ndef compute(d):\n    '
CASES=[
 ('parse','Trailing 7-session mean adjusted close, all 7 required.',"return d['hfq_close'].rolling(7.mean()", 'syntax error'),
 ('schema','Daily adjusted high minus adjusted low.',"return d['hfq_high'] - d['low_adj']", 'data schema error'),
 ('axis','Return contemporaneous amount, no transform.',"return d['amount'].T",'shape or index mismatch'),
 ('leak','Trailing 9-session mean of share volume. Require all nine.',"return d['volume'].rolling(9,center=True).mean()", 'formula implementation mismatch'),
 ('guard','Divide adjusted close by amount, missing at zero or unavailable denominator.',"return d['hfq_close']/d['amount']", 'missing value semantics'),
 ('api','Trailing 6-session maximum turnover, require 6.',"return d['turn'].rolling(6).maximum()", 'runtime error')]


def oracle(path,i):
    with np.load(path) as z:
        def a(name):return pd.DataFrame(z[name])
        return [a('hfq_close').rolling(7).mean(),a('hfq_high')-a('hfq_low'),a('amount'),
                a('volume').rolling(9).mean(),a('hfq_close')/a('amount').replace(0,np.nan),
                a('turn').rolling(6).max()][i].to_numpy()


def run():
    for i,(case,spec,fragment,target) in enumerate(CASES):
        code=HEADER+fragment+'\n'
        start=time.monotonic()
        p=probe(code)
        cost=round(time.monotonic()-start,3)
        err=p.get('error','')
        kind,hint=diagnose(err) if err else ('unknown','inspect')
        prompt="""One isolated synthetic Python repair. d maps each field to a date by security pandas DataFrame, keys hfq_high, hfq_low, hfq_close, amount, turn, volume. Keep every date and column, return aligned float64 frame. No masks. Return only Python defining compute(d), with pandas and numpy imports, one comment explaining root cause. No files/network. Requirement: """+spec+'\nSource:\n'+code+'\nObserved: '+err+'\nDiagnosis: '+kind+'; '+hint
        ans=once('synthetic-'+case,'synthetic_repair',prompt)
        raw=(ans.get('content') or '').strip()
        new=raw.removeprefix('```python').removeprefix('```').removesuffix('```').strip()+'\n'
        ok=False
        if new and not static(new):
            with tempfile.TemporaryDirectory(dir=LAB) as td:
                path=Path(td)/'synthetic.npz'
                dates,codes,_=sample(path)
                try:
                    got=run_isolated_factor_worker(new.encode(),path,dates,codes,timeout_s=15,compact_worker=True)
                    ok=bool(np.allclose(got.to_numpy(),oracle(path,i),equal_nan=True,atol=1e-10,rtol=1e-10))
                except ValueError:pass
        row=dict(original=code,spec=spec,target=target,detected=bool(err),error=err,diagnosis=kind,correct=kind==target,
                 failed_seconds=cost,answer=fingerprint(ans),repair=new,verified=ok,repeated=code.strip()==new.strip(),
                 calls=1,charged_micro=ans['settlement']['charged_micro'])
        publish(OUT/'synthetic'/(case+'.json'),row)
        print(case,kind,ok,flush=True)


if __name__=='__main__':run()
