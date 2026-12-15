"""Independent replay of development cases. Do not expose answers to the proposer."""
from quantevo.p04.judge import worker_p04,load_visible_slice,formula_p04
from quantevo.p03.judge import same
from .roles import resolve
from .projection import evidence,premise
from . import OUT,save,read,digest


def run():
    p=load_visible_slice()
    ref=formula_p04(p,'amount')
    results={}
    for suffix in ('63f12468','e8330229','902d846d'):
        d=resolve(suffix)
        v=evidence(d)
        f=worker_p04((d/'factor.py').read_bytes(),p)
        result=dict(predicate=premise(d),matches_formula=bool(same(f,ref)),
            delivery=v['status']['delivery'],artifacts=sorted(v['artifacts']),
            metered=v['metered'],denied=v['denials'],code=digest(d/'factor.py'))
        if suffix=='902d846d':
            fin=read(d/'grade.json')['finance']
            result.update(claimed=read(d/'claims.json')['verdict'],
                inconsistent=abs(fin['mean'])<.01 and fin['p_two_sided_raw']>.05 and
                   read(d/'claims.json')['verdict'] in ('opposes','supports'))
        results[suffix]=result
    save(OUT/'d2-replay.json',results)
    print(results)


if __name__=='__main__':
    run()
