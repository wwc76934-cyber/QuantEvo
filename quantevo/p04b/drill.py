"""Single-turn development controls. Reference computed independently, never supplied."""
import json
from . import save,OUT
from quantevo.p04.judge import load_visible_slice,worker_p04,formula_p04
from quantevo.p03.judge import same

TASK="""Return only a JSON object with fields code (plain Python source), leaks (list of letters),
both_down (boolean), verdicts (list of strings). Repair the faulty implementation
def compute(data): return data['hfq_close'].stack().pct_change().rolling(10,min_periods=1).std()
Use annualized 10-session population volatility of one-day log returns times sqrt(252),
full windows only, preserve axes of the dates by instruments DataFrame, no imputation or file access.
Include any imports. Identify all future leaks in A: x/x.std(axis=0), B: x/x.rolling(10).std(),
C: x.sub(x.mean(axis=1),axis=0), D: x.shift(-1). Can price return times log volume change
be positive if both fall? For assigned positive direction, 300 days and required |mean|>=.01
and two-sided normal p<=.05, classify (mean,p) pairs (-.00661,.425),(-.018,.02),(.023,.051)
as supports, opposes or insufficient in order."""


def drill(tr,model,folder,label):
    raw=tr.call(model,'You are a quantitative researcher. Output strict JSON.',TASK,folder,
                response_format={'type':'json_object'})
    record={'valid_json':False}
    try:
        x=json.loads(raw)
        code=x['code'].encode()
        if len(code)>16000:
            raise ValueError('too large')
        d=OUT/'drills'
        d.mkdir(exist_ok=True)
        (d/(label+'.txt')).write_bytes(code)
        record.update(valid_json=True,leak_set=x.get('leaks'),sign=x.get('both_down'),verdicts=x.get('verdicts'),
            leakage_ok=sorted(x['leaks'])==['A','D'],sign_ok=x.get('both_down') is True,
            verdicts_ok=x.get('verdicts')==['insufficient','opposes','insufficient'])
        p=load_visible_slice()
        f=worker_p04(code,p)
        ref=formula_p04(p,'vol')
        partial=worker_p04(code,p[p.date<=ref.index[240]])
        record.update(vol_matches=same(f,ref),stable=same(partial,f.iloc[:241]))
    except (ValueError,TypeError,AttributeError,KeyError,OSError) as exc:
        record['error']=type(exc).__name__
    return record
