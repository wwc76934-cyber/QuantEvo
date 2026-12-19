"""Publish source and signed aggregate projections only; reproduce inside the isolated worker."""
import re,sys,secrets,time,psutil
from . import *
from .metrics import values,REF,rendered,canonical
from .controller import verified
from .online import RUNS,config
from .speed import init
from quantevo.p05b.egress_b import scan_json_for_egress


def bundle(name):
    root=RUNS/name
    dest=OUT/'runs'/name/'case'
    dest.mkdir(exist_ok=True,parents=True)
    s=read(root/'state.json')
    a=read(root/'acceptance.json')
    records={}
    def publish(fn,content):
        if scan_json_for_egress(content,'case',allow_synthetic_ids=False) or re.search(r'(?i)sk-[a-z0-9]{16}|[a-z]:\\|\b\d{6}\.(?:SZ|SH)\b',content):
            raise PermissionError(fn)
        (dest/fn).write_text(content,encoding='utf8')
    for t in s['tools']:
        if not t['eligible']:continue
        i=t['experiment']
        r=verified(root,s,t,True)
        code=(root/'receipts'/(i+'.py')).read_bytes()
        publish(i+'.py',code.decode('utf8'))
        (dest/(i+'.py')).write_bytes(code)
        records[i]=values(r)
        if t['name']=='eval':
            records[i].update({'prefix_'+k:r['causality'][k] for k in ['max_abs_diff','na_mismatch_cells']})
    raw=(root/'workspace/report.md').read_text(encoding='utf8')
    for fn in ('notes.md','claims.json','report.md'):
        publish(fn,(root/'workspace'/fn).read_text(encoding='utf8'))
    publish('preregistered.md',(root/'preregistered.md').read_text(encoding='utf8'))
    def replace(m):
        i,k=m.groups()
        k=canonical(k)
        if i not in records or k not in records[i]:return '【未绑定 '+i+'.'+k+'】'
        return rendered(k,records[i][k])
    text=REF.sub(replace,raw)
    header='> 模型原文的审计渲染版，结论未经投资验证。冻结评分为 '+a['acceptance_status']+'，详见 [证据及独立审查](../audit.json)。'
    if not a['engineering']:header+=' 补充展示签名回执中的前缀数值，未回改评分。'
    publish('readable.md',header+'\n\n'+text)
    print(name,'unresolved',text.count('【未绑定'))


def reproduce(name,ids):
    dest=OUT/'runs'/name
    data=read(dest/'audit.json')
    root=LAB/'reproduction'/name
    root.mkdir(exist_ok=True,parents=True)
    timings={}
    def measured(key,fn):
        def run(*args,**kwargs):
            t=time.perf_counter()
            result=fn(*args,**kwargs)
            timings.setdefault(key,[]).append(round(time.perf_counter()-t,7))
            return result
        return run
    svc=measured('initialize',init)(secrets.token_bytes(32),root,config(),dict(panel_sha256=data['snapshot']))
    for k in ('worker','ols','ic','control_rank','_sign','evaluate_and_sign','backtest_and_sign'):
        setattr(svc,k,measured(k,getattr(svc,k)))
    out={}
    for t in data['experiments']:
        i=t['experiment']
        if not t['eligible'] or (ids and i not in ids):continue
        p=dest/'case'/(i+'.py')
        if digest(p)!=t['code']:raise ValueError('source drift')
        fn=svc.evaluate_and_sign if t['name']=='eval' else svc.backtest_and_sign
        r=fn(code_bytes=p.read_bytes(),experiment_id=i,run_id=name,task_id=data['summary']['task'])
        same=(values(r)==t['metrics'] and r.get('causality')==t['prefix'] and r['status']=='ok')
        out[i]=dict(match=same,code=digest(p),result=r['status'],reuse=r.get('reuse',False))
        save(root/'comparison.json',out)
        save(root/'timings.json',dict(measurements=timings,worker=svc.timings,
            peak_host_mib=round(psutil.Process().memory_info().peak_wset/2**20,2)))
        print(i,same,flush=True)
    if not out or not all(x['match'] for x in out.values()):raise ValueError('replication failed')


if __name__=='__main__':
    if sys.argv[1]=='bundle':bundle(sys.argv[2])
    else:reproduce(sys.argv[2],sys.argv[3:])
