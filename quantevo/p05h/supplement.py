"""Engineering recheck only. Do not add to autonomous denominator."""
import time,secrets,gc
from . import *
from .speed import init
from quantevo.p05g.runtime import load_cfg,verify_receipt


def variants():
    v1=(DEMO/'receipts/exp1.py').read_bytes()
    v2=(DEMO/'receipts/exp3.py').read_bytes()
    eq=b'-0.5 * (z_turn + z_vol)'
    yield 'LOW_TURN60',v1.replace(eq,b'-z_turn')
    yield 'LOW_VOL20',v1.replace(eq,b'-z_vol')
    yield 'equal',v1
    yield 'smooth',v2.replace(b' + 0.25 * tilt',b'')
    yield 'tilt',v2.replace(b'raw.rolling(5, min_periods=3).mean()',b'raw')
    yield 'both',v2


def main():
    root=LAB/'supplement'
    root.mkdir(parents=True,exist_ok=True)
    key=secrets.token_bytes(32)
    svc=init(key,root,load_cfg(),read(DEMO/'state.json'))
    for name,code in variants():
        dest=OUT/'supplement'
        dest.mkdir(exist_ok=True)
        (dest/(name+'.py')).write_bytes(code)
        for label,fn in [('eval',svc.evaluate_and_sign),('bt',svc.backtest_and_sign)]:
            path=dest/(name+'_'+label+'.json')
            if path.exists() and read(path)['status']=='ok':continue
            start=time.monotonic()
            r=fn(code_bytes=code,experiment_id=name+'_'+label,run_id=root.name,task_id='assisted')
            ok,why=verify_receipt(r,key,expected_run_id=root.name,expected_task_id='assisted')
            print(name,label,round(time.monotonic()-start,2),ok,why,r['status'],flush=True)
            save(root/path.name,r)
            save(path,{k:v for k,v in r.items() if k not in ('nonce','issued_at','expires_at','hmac_sha256')}|
                 dict(authenticated=ok,source=fingerprint(r),elapsed=round(time.monotonic()-start,2)))
            gc.collect()


if __name__=='__main__':main()
