"""Diagnostic only, on archived P05-I. No grading or network calls."""
from quantevo.p05i import RUNS as OLD
from quantevo.p05i.control import evidence,getfile,roles
from quantevo.p05i.finalize import publish
from . import OUT,read
from .facts import issues,method_errors,periods


def replay():
    results={}
    for root in sorted(OLD.glob('i-*')):
        raw=getfile(root/'workspace/report.md')
        if not raw:continue
        s=read(root/'state.json')
        r=roles(s)
        records=evidence(root,s,True)
        a,b=records[r['main']],records[r['challenge']]
        errors=issues(raw,a,b)+method_errors(getfile(root/'preregistered.md'))
        periods(a)
        periods(b)
        results[root.name]=dict(flags=errors,diagnostic_only=True)
        print(root.name,len(errors),errors[:2])
    publish(OUT/'historical.json',results)


if __name__=='__main__':replay()
