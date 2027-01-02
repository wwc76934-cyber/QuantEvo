"""Instrument timer explicitly in separate offline replays; leave the experiment arms frozen."""
import time
from .prefix import panel,run_isolated_factor_worker
from . import B1,save,digest,OUT


def main():
    args,_=panel('143c9034')
    out={}
    for i in range(1,5):
        source=B1/'receipts'/('exp%d.py'%i)
        start=time.monotonic()
        try:
            run_isolated_factor_worker(source.read_bytes(),*args,compact_worker=True,diagnose_timeout=True)
            result='completed'
        except ValueError as exc:result=str(exc)
        out[i]=dict(code=digest(source),result=result,elapsed=round(time.monotonic()-start,2))
        save(OUT/'diagnostics.json',out)
        print(i,result,flush=True)


if __name__=='__main__':main()
