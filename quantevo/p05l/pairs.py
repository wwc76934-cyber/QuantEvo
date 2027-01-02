"""Matched multi-turn wrapper. The oracle, test panels and target classifications stay private."""
import difflib
import hashlib
import runpy
import sys
import time

from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from . import LAB, OUT, activate, digest, fingerprint, read, save
from .isolation import execute, agrees

PRIVATE = LAB/'private'
SOURCE = PRIVATE/'oracle.py'
QUESTIONS = [
    '在动态中证500中，最近一段时间日内振幅相对自身历史的变化，是否具有可交易的五日截面预测力？请自主确定经济假说、方向、公式和窗口，并用剔除一种潜在混淆暴露的同样本反证检验解释边界。',
    '在动态中证500中，近期成交额在时间上的集中程度，能否识别具有五日预测力且经交易成本考验的信号？请自主提出经济方向、公式和窗口，并设计同样本反证以区分一种竞争解释。'
]
API = """d is a Python dict[str, pandas.DataFrame]. Example: x=d['amount'] is already 2-D float64 (T dates, N stocks), x.index dates, x.columns securities. No .to_frame(), no pd.to_numeric(frame). axis=0 down time, axis=1 across stocks. Align date Series to index explicitly. Where required, filter the joint sample BEFORE a cross-sectional statistic and mask output too. Preserve window endpoints, nonfinite rules and units. Diagnose the specific cause in a # comment; preserve already-correct code byte for byte."""
BASE = """One isolated synthetic Python repair. d maps each field to a date by security pandas DataFrame, keys hfq_high, hfq_low, hfq_close, hfq_open, amount, turn, volume, tradable, in_csi500. Keep every date and column, return aligned float64 frame. Active means both tradable and in_csi500 equal one on that date. Outside the requested sample return NaN. Return only Python defining compute(d), with pandas and numpy imports, one comment explaining root cause. No files/network. If the original is correct return only KEEP. Requirement: """


def evaluate(code,fixtures,expected):
    try:
        checks = [agrees(execute(code,d),y,1e-10) for d,y in zip(fixtures,expected,strict=True)]
    except ValueError as exc:
        return dict(executable=False,verified=False,error=str(exc)[:210])
    return dict(executable=True,verified=all(checks),error='' if all(checks) else 'formula or valid sample differs from specification')


def run(live):
    activate()
    from quantevo.p05k.pilot import once
    from quantevo.p05k.recovery import diagnose
    if live:
        require(read(OUT/'freeze.json')['oracle']==digest(SOURCE),'private fixture changed')
    mod = runpy.run_path(str(SOURCE))
    fixtures = mod['fixtures']()
    cases = {}
    for i,(spec,frag) in enumerate(mod['CASES']):
        name = f'p{i+1}'
        base = mod['HEAD']+frag+'\n'
        expected = [mod['oracle'](i,d) for d in fixtures]
        path = PRIVATE/(name+'.json')
        start = read(path)['initial'] if live else evaluate(base,fixtures,expected)
        hidden = dict(plan=spec,source=base,initial=start,
            inputs=[[hashlib.sha256(d[k].tobytes()).hexdigest() for k in sorted(d)] for d in fixtures],
            expected=[hashlib.sha256(x.tobytes()).hexdigest() for x in expected])
        if live:require(read(path)==hidden,'fixture drift')
        else:save(path,hidden)
        cases[name]=fingerprint(hidden)
        print(name,start,flush=True)
    lock = dict(cases=cases,oracle=digest(SOURCE),questions=QUESTIONS,harness=digest(__file_path()),
        model='deepseek-ai/DeepSeek-V4.1-Flash',temperature=.4,rounds=3,controls=2)
    if not live:
        require(sum(read(PRIVATE/(k+'.json'))['initial']['verified'] for k in cases)==2,'controls')
        if (OUT/'freeze.json').exists():require(lock==read(OUT/'freeze.json'),'already sealed')
        else:publish(OUT/'freeze.json',lock)
        return
    require(lock==read(OUT/'freeze.json'),'protocol drift')
    for i,name in enumerate(cases):
        h = read(PRIVATE/(name+'.json'))
        expected = [mod['oracle'](i,d) for d in fixtures]
        for arm in ('KL' if i%2==0 else 'LK'):
            path = OUT/'pairs'/(name+'-'+arm+'.json')
            if path.exists():continue
            code = h['source']
            result = h['initial']
            steps = []
            for n in range(1,4):
                uid = f'pair-{name}-{arm}-{n}'
                err = result['error'] or 'No runtime error. Inspect conformance.'
                kind,hint = diagnose(err)
                msg = BASE+h['plan']+'\nSource:\n'+code+'\nObserved: '+err
                msg += '\nDiagnosis: '+kind+'; '+hint if arm=='K' else '\n'+API
                ans = once(uid,'synthetic_repair',msg)
                raw = (ans.get('content') or '').strip()
                new = code if raw=='KEEP' else raw.removeprefix('```python').removeprefix('```').removesuffix('```').strip()+'\n'
                tick = time.monotonic()
                result = evaluate(new,fixtures,expected)
                changed = code.strip()!=new.strip()
                steps.append(dict(ticket=uid,answer=fingerprint(ans),source=new,changed=changed,
                    diff=list(difflib.unified_diff(code.splitlines(),new.splitlines(),lineterm='')),
                    diagnosis=[x for x in new.splitlines() if '#' in x],observed=err,
                    seconds=round(time.monotonic()-tick+ans['model_wait_s'],3),
                    usage=ans.get('usage',{}).get('total_tokens'),micro=ans['settlement']['charged_micro'],
                    fault=ans.get('fault'),**result))
                code=new
                if result['verified'] or ans.get('fault'):break
            row=dict(case=name,arm=arm,plan=h['plan'],original=h['source'],initial=h['initial'],
                     commitment=cases[name],steps=steps,first=steps[0]['verified'],last=result['verified'],
                     modified=any(s['changed'] for s in steps),micro=sum(s['micro'] for s in steps))
            publish(path,row)
            print(name,arm,row['first'],row['last'],len(steps),row['micro'],flush=True)


def __file_path():
    from pathlib import Path
    return Path(__file__)


if __name__=='__main__':
    require(sys.argv[1:] in (['freeze'],['live']),'choose freeze or live')
    run(sys.argv[1]=='live')
