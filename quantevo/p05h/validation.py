"""Bounded scheduling for the prospectively locked validation grid. No retries."""
import subprocess,sys,time,os
from .online import RUNS,ledger,read,OUT

ORDER=['3-B1','4-H1','4-B2_new','3-H1','4-B1','3-B2_new']


def main():
    if os.environ.get('P05H_AUTHORIZED')!='20' or not read(OUT/'precheck.json')['passed']:
        raise PermissionError('No candidate clearance or authorization')
    until=time.monotonic()+6000
    active={}
    pending=ORDER.copy()
    while pending or active:
        if time.monotonic()>until:raise TimeoutError('validation scheduling timeout')
        for name,p in list(active.items()):
            if p.poll() is not None:
                if p.returncode:raise RuntimeError('stopped at '+name)
                del active[name]
        other=sum(not (p/'acceptance.json').exists() for p in RUNS.glob('h-*') if p.name[2:] not in active)
        if pending and other+len(active)<2:
            label=pending.pop(0)
            root=RUNS/('h-'+label)
            if root.exists():continue
            balance=ledger().summary()
            if balance['breaker_tripped'] or balance['remaining_cny']<3:raise PermissionError('stop before next pair')
            active[label]=subprocess.Popen([sys.executable,'-X','utf8','-m','quantevo.p05h.online',label])
        time.sleep(5)


if __name__=='__main__':main()
