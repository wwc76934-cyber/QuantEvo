import numpy as np
import pandas as pd
import pytest
from quantevo.p04d.runner_d import ensure_long_wide_cache as cache,worker_p04d_long as execute
from quantevo.p05a.slices import physical


def sample():
    return pd.DataFrame(dict(date=pd.date_range("2020-01-01",periods=12),instrument=['A']*12,
        hfq_close=np.arange(12.)+1,volume=99.))


def test_cache(tmp_path):
    x=sample()
    variants=[cache(x)[0],cache(x,snapshot='v2')[0],cache(x,perturbation='noise')[0],
        cache(x,fields=['volume'])[0],cache(x.iloc[:6])[0],cache(x.assign(volume=13))[0]]
    assert len(set(variants))==6
    f=lambda:physical(x,['hfq_close'],snapshot='x',perturbation='y',root=tmp_path)[0]
    f().write_bytes(b'corrupt')
    with pytest.raises(ValueError): f()
    with pytest.raises(ValueError): cache(x,fields=['future'])


def test_real_prefix_and_perturbation():
    x=sample()
    code=b"""def compute(data):
 import numpy as np,os
 assert os.getuid()!=0 and 'QE_PREFIX_ROWS' not in os.environ
 assert not os.path.exists('/var/run/docker.sock')
 assert not {'LLM_API_KEY','QE_RUN_KEY'} & set(os.environ)
 z=np.load('/wide_cache.npz',allow_pickle=False)
 assert set(z.files)=={'dates','codes','hfq_close'}
 assert len(z['dates'])==len(data['hfq_close'])==len(z['hfq_close'])
 assert z['hfq_close'][-1,0]==len(data['hfq_close'])
 return data['hfq_close'].rolling(3).mean()
"""
    def run(c,p):
        return execute(c,p,fields=['hfq_close'])
    a=run(code,x)
    b=run(code,x.iloc[:7])
    assert a.iloc[-1,0]==11 and a.iloc[:7].equals(b)
    bad=b"def compute(data): return data['hfq_close'].shift(-1)"
    assert not run(bad,x).iloc[:7].equals(run(bad,x.iloc[:7]))
    raw=b"def compute(data): return data['hfq_close']"
    assert run(raw,x.assign(hfq_close=27)).iloc[-1,0]==27
    with pytest.raises(ValueError):
        run(b"def compute(data): return data['volume']",x.iloc[:7])


def test_no_fallback(monkeypatch):
    import subprocess
    def deny(*args,**kwargs): raise OSError("missing Docker")
    monkeypatch.setattr(subprocess,'Popen',deny)
    with pytest.raises(OSError): execute(b'def compute(d): return None',sample())
