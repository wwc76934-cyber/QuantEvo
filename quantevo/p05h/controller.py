"""Host-owned registry. The Pi container cannot write this directory."""
import time, json, hashlib, gc
from statistics import median
from quantevo.p05g.runtime import _utc,verify_receipt
from quantevo.p05b.egress_b import scan_json_for_egress
from . import read,save,digest,fingerprint
from .metrics import values
from .speed import init,HINTS


def verified(root,s,t,archive=False):
    r=read(root/'receipts'/(t['experiment']+'.json'))
    ok,_=verify_receipt(r,(root/'key').read_bytes(),expected_run_id=s['run'],
        expected_task_id=s['task_id'],now=r['issued_at'] if archive else None)
    if not (ok and fingerprint(r)==t['source'] and r['experiment_id']==t['experiment']
            and digest(root/'receipts'/(t['experiment']+'.py'))==t['code']
            and t['code'].startswith(r['factor_code_sha256'])
            and s['panel_sha256'].startswith(r['data_snapshot_sha256'])):
        raise ValueError('registry signature or lineage mismatch')
    return r


def valid(s):
    return {t['experiment']:t for t in s['tools'] if t['eligible']}


def budget(s,elapsed):
    v=valid(s)
    ev=[t for t in v.values() if t['name']=='eval' and not t['reuse']]
    need=['legA','legB','add','interaction'] if s['mechanism'] else ['main','challenge']
    missing=sorted(set(need)-{t['role'] for t in ev})
    chosen=s.get('selected')
    matched=any(t['name']=='bt' and (not chosen or t['code']==chosen['selected_code_hash']) for t in v.values())
    def cost(k,prior):
        obs=[t['seconds'] for t in s['tools'] if t['name']==k and not t['reuse'] and t['status']=='ok']
        return max(prior,median(obs[-3:]) if obs else 0)
    call=max(10,s['model_wait_s']/max(s['calls'],1))
    closing=3+int(not matched)
    reserve=closing*call+45+(0 if matched else cost('bt',55))
    free=s['limit']-s['calls']
    tools=16-len(s['tools'])
    money=s['remaining_cny']
    sec=s['max_seconds']-elapsed
    price=max(.025,s['cny']/max(s['calls'],1))
    branch=cost('eval',85)+call*2+(55 if matched else 0)
    can=(sec>=reserve+branch and free>=closing+2 and tools>=2 and money>=.21+(closing+2)*price and not chosen)
    stage=('VERIFY & DELIVER' if matched else 'BACKTEST') if chosen else (
        'SELECT then FREEZE or document Partial' if not can or (not missing and ev) else
        'PLAN' if not s['tools'] else 'CHALLENGE' if ev else 'EVALUATE')
    return dict(model_calls_including_next=free,seconds_left=int(sec),tools_left=tools,cny_left=round(money,4),
        missing_roles=missing,recent_seconds=[t['seconds'] for t in s['tools'][-3:]],stage=stage,
        close_reserve=dict(seconds=round(reserve),calls=closing,cny=round(.21+price*closing,3),tools=int(not matched)),
        extra_branch_seconds=round(branch),allow_eval=can,fixed_last3_allow=free>3,matched_bt=matched)


def project(root,s,clean,elapsed):
    old={item['id'] for d in s['delivery'] if (root/'answers'/f"{d['call']}.json").exists() for item in d['summaries']}
    want=s.pop('query',[])
    fresh=[]
    index=[]
    for t in s['tools']:
        eid=t['experiment']
        index.append([eid,t['role'],t['code'][:8],t['eligible']])
        if eid in old and eid not in want:continue
        r=verified(root,s,t)
        item=dict(id=eid,kind=t['name'],role=t['role'],eligible=t['eligible'],reuse=t['reuse'],code=t['code'][:16],
            source=t['source'][:16],snapshot=r['data_snapshot_sha256'],metrics=values(r))
        if r.get('causality'):item['prefix']={k:v for k,v in r['causality'].items() if k!='error'}
        if t['status']!='ok':item['error']=diagnosis(r)
        fresh.append(item)
    packet=dict(verified_summary=fresh,index_id_role_hash_eligible=index,selected=s.get('selected',{}).get('selected_experiment_id'))
    plan=budget(s,elapsed)
    s.setdefault('plans',[]).append(plan)
    if s['arm'] in ('H1','H1R'):packet['lifecycle']=plan
    if s['arm']=='H1R':
        from .repair import board
        packet.update(board(root,s,plan))
    if scan_json_for_egress(packet,'registry',allow_synthetic_ids=False):raise PermissionError('registry egress denied')
    clean['messages'].append(dict(role='user',content='Controller (requested or new records only; get IDs to recall): '+json.dumps(packet,separators=(',',':'))))
    return fresh


def diagnosis(r):
    msg=r.get('error','')
    if any(msg.endswith(h) and msg.startswith(k+' at factor.py line ') for k,h in HINTS.items()):
        return msg
    if msg.startswith(('AxisMismatch:','ReturnType:','NonFinite:','Memory or time limit:',
                       'TimeoutError: isolated worker exceeded ')):return msg
    return 'Check finite coverage, rolling warmup, schema and resource limits.'


def dispatch(root,s,cfg,b,svc,elapsed):
    def err(reason):return {'error':reason},svc
    if elapsed>=s['max_seconds']:return {'interrupt':True},svc
    if not isinstance(b,dict) or set(b)-{'action','ids','hypothesis','label','direction','reason','role'} or len(str(b))>3000:
        return err('use research.py')
    a=b.get('action')
    ids=b.get('ids',[])
    if not isinstance(ids,list) or any(type(i)!=str for i in ids) or b.get('direction')!='1':return err('direction must be 1')
    eligible=valid(s)
    if a=='list':return {'eligible':list(eligible)},svc
    if a=='get':
        if not set(ids)<={t['experiment'] for t in s['tools']}:return err('unknown experiment')
        s['query']=sorted(set(s.get('query',[])+ids))
        return {'scheduled':ids},svc
    if a not in ('eval','bt','select') or len(ids)>1 or (a=='eval' and ids):return err('invalid action/ids')
    ws=root/'workspace'
    p=ws/'factor.py'
    if not p.is_file() or p.is_symlink() or p.resolve().parent!=ws.resolve() or not 0<p.stat().st_size<=30000:return err('need factor.py <=30KB')
    code=p.read_bytes()
    selected=s.get('selected')
    if a!='eval':
        eid=ids[0] if ids else next((i for i,t in reversed(eligible.items()) if t['name']=='eval' and t['code']==digest(p)),None)
        if eid not in eligible or eligible[eid]['name']!='eval':return err('choose eligible eval ID')
        if selected and selected['selected_experiment_id']!=eid:return err('selection frozen')
        t=eligible[eid]
        verified(root,s,t)
        code=(root/'receipts'/(eid+'.py')).read_bytes()
        if a=='select':
            if not str(b.get('reason','')).strip() or selected:return err('provide --reason; select only once')
            s['selected']=dict(selected_experiment_id=eid,selected_code_hash=t['code'],matched_evaluation=eid,
                selection_reason=b['reason'],matched_backtest=next((i for i,o in eligible.items() if o['name']=='bt' and o['code']==t['code']),None))
            p.write_bytes(code)
            return {'frozen':eid},svc
    if len(s['tools'])>=16:return err('tool limit')
    if a=='eval' and selected:return err('frozen: finish report')
    plan=budget(s,elapsed)
    if s['arm'] in ('H1','H1R') and ((a=='eval' and not plan['allow_eval']) or (a=='bt' and
            (plan['seconds_left']<90 or plan['model_calls_including_next']<2 or plan['cny_left']<.23 or
             any(t['name']=='bt' and t['code']==eligible[eid]['code'] for t in eligible.values())))):
        s.setdefault('blocked',[]).append([a,plan])
        return err('reserve for closing: use available evidence or document partial')
    pr=s['preregistration']
    if not pr['first_experiment_utc']:
        pr['first_experiment_utc']=_utc()
        if pr['preregistered_before_first_eval']:
            (root/'preregistered.md').write_bytes((ws/'notes.md').read_bytes())
    start=time.monotonic()
    if svc is None:svc=init((root/'key').read_bytes(),root,cfg,s)
    exp='exp'+str(len(s['tools'])+1)
    fn=svc.evaluate_and_sign if a=='eval' else svc.backtest_and_sign
    r=fn(code_bytes=code,experiment_id=exp,run_id=s['run'],task_id=s['task_id'],direction=1)
    gc.collect()
    save(root/'receipts'/(exp+'.json'),r)
    (root/'receipts'/(exp+'.py')).write_bytes(code)
    role=b.get('role')
    if role not in ('legA','legB','add','interaction','main','challenge'):role='other'
    ok=r['status']=='ok' and (a=='bt' or r.get('causality',{}).get('passed') is True)
    row=dict(name=a,experiment=exp,role=role if a=='eval' else 'bt:'+eid,code=hashlib.sha256(code).hexdigest(),
        hypothesis=b.get('hypothesis') or b.get('label'),source=fingerprint(r),status=r['status'],eligible=ok,
        seconds=round(time.monotonic()-start,3),reuse=r.get('reuse',False),at_call=s['calls'])
    verified(root,s,row)
    s['query_index']=r['query_index']
    s['tools'].append(row)
    if ok and selected and a=='bt':selected['matched_backtest']=exp
    return {'registered':exp,'eligible':ok,'result':'see controller next request' if r['status']=='ok' else diagnosis(r)},svc
