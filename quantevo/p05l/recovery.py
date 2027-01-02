"""Root-specific recovery and progress checks shared by all L sessions."""
import ast
import difflib
import json
import re
import time

from quantevo.p05h.controller import budget
from quantevo.p05i import control
from quantevo.p05k.pilot import safe
from quantevo.p05k.recovery import compose, diagnose
from quantevo.p05k.review import checkpoint as review
from . import read, save, digest, fingerprint
from .isolation import probes


def stop(root,s,reason):
    s.update(draft_stop=True,stop_reason=reason)
    save(root/'partial.json',dict(status='insufficient',reason=reason,roles=control.roles(s)))


def observe(root,s):
    n=s['calls']
    path=root/f'answers/{n}.json'
    history=s.setdefault('activity_log',[])
    if not path.exists() or history and history[-1]['call']==n:return
    actions=[t['function'] for t in read(path).get('tool_calls',[])]
    if not actions:return
    ws=root/'workspace'
    progress=fingerprint([control.roles(s),bool(s.get('selected')),bool(s.get('submitted'))])
    files={f:fingerprint(control.getfile(ws/f).strip()) for f in
           ('notes.md','factor.py','variant.py','claims.json','report.md','signals.py','discussion.json') if control.getfile(ws/f)}
    entry=dict(call=n,progress=progress,files=fingerprint(files),action=fingerprint(actions))
    history.append(entry)
    recent=[]
    for x in reversed(history):
        if x['progress']!=progress:break
        recent.append(x)
    s.pop('outer_notice',None)
    def periodic(k):
        return all(v['action']==recent[i%k]['action'] and v['files']==recent[i%k]['files']
                   for i,v in enumerate(recent[:3*k]))
    repeats=len(recent)>=2 and periodic(1)
    loop=len(recent)>=4 and periodic(2)
    writes=bool(re.search(r'write|edit|>|tee |sed -i',json.dumps(actions)))
    identical=writes and files and len(recent)>=3 and all(x['files']==entry['files'] for x in recent[:3])
    if repeats or loop or identical:
        s['outer_notice']='No new evidence or artifact. Change the failing operation, continue from accepted roles or finish partial.md.'
        if ((repeats and len(recent)>=3) or (loop and len(recent)>=6) or
            (identical and len(recent)>=4 and recent[3]['files']==entry['files'])):
            stop(root,s,'repeated tool or cyclic artifact without progress')


def record(root,s,op,file,code,error,elapsed,eid=None):
    """One transition can advance at most one matching incident. No bulk resolution."""
    store=s.setdefault('incidents',{})
    kind,hint=diagnose(error)
    group=('infrastructure' if kind=='infrastructure' or 'unavailable or malformed' in error else
           'report' if op=='submit' else 'method' if re.search('sample|method|causal|formula|notes|duplicate factor',error)
           else 'code' if op.startswith('eval') else 'interface')
    loc=re.search(r'line (\d+)',error)
    lines=code.splitlines()
    pos=int(loc[1])-1 if loc else -1
    snippet=lines[pos].strip() if 0<=pos<len(lines) else ''
    cause=fingerprint([op,group,re.sub(r'line \d+','line',error),snippet])[:16]
    sha=fingerprint(code)
    save(root/'versions'/(sha+'.json'),dict(source=code))
    active=s.setdefault('pending',{})
    key=active.get(op)
    prev=store.get(key)
    if prev and prev['last']!=sha:
        old=read(root/'versions'/(prev['last']+'.json'))['source']
        attempts=prev['changes']
        costs=[read(root/f'answers/{i}.json') for i in range(prev['after']+1,s['calls']+1)]
        comments=[x for x in lines if x.strip().startswith('#') and x not in old.splitlines()]
        attempts.append(dict(before=prev['last'],after=sha,at=s['calls'],error=error,experiment=eid,
            diagnosis=comments,seconds=round(elapsed-prev['time'],3),
            token=sum((x.get('usage') or {}).get('total_tokens',0) for x in costs),
            micro=sum(x.get('settlement',{}).get('charged_micro',0) for x in costs),
            diff=list(difflib.unified_diff(old.splitlines(),lines,lineterm=''))))
        prev.update(last=sha,level=2 if comments else prev['level'])
        if not error:
            prev.update(level=3,rerun=eid,verification='pending independent method audit')
            active.pop(op)
    if not error:return
    item=store.setdefault(cause,dict(operation=op,category=group,original=error,first=sha,last=sha,
        file=file,level=1,changes=[],events=[],verification='unresolved'))
    item.update(after=s['calls'],time=elapsed,last=sha)
    item['events'].append(dict(call=s['calls'],source=sha))
    active[op]=cause
    s.setdefault('failures',[]).append(dict(operation=op,kind=kind,root=cause,after=s['calls'],
        repeat=len(item['events'])-1,source=sha,observed=error[:420]))
    s['notice']=dict(op=op,error=error[:500],line=snippet[:220],next=hint)
    if len(item['events'])>=3 and len({e['source'] for e in item['events'][-3:]})==1:
        stop(root,s,'three unchanged failures')


def normalized(code):
    try:return fingerprint(ast.dump(ast.parse(code)))
    except SyntaxError:return fingerprint(code.strip())


def dispatch(root,s,cfg,b,svc,elapsed):
    if not isinstance(b,dict) or s.get('draft_stop'):return {'error':'closed or invalid'},svc
    op=b.get('action','')
    role=b.get('role')
    ws=root/'workspace'
    p=ws/'factor.py'
    file='factor.py'
    roles=control.roles(s)
    main=control.getfile(root/f"receipts/{roles['main']}.py") if 'main' in roles else ''
    error=s.get('plan_error','')
    start=time.monotonic()
    if op=='eval' and not error:
        op='eval '+str(role)
        plan=budget(s,elapsed)
        if role in roles or s.get('selected'):error='already accepted; continue from existing roles'
        elif not plan['allow_eval']:
            stop(root,s,'reserve for close')
            return dict(error='reserve for close'),svc
        elif s['arm'] in ('N','T','O'):
            from quantevo.p05n.workbench import prepare
            file='signals.py'
            try:prepare(root,s,role,main)
            except (TypeError,SyntaxError,ValueError,KeyError) as exc:error=str(exc)[:220]
        elif role=='challenge':
            variant=control.getfile(ws/'variant.py')
            if not main or not variant or p.is_symlink() or not p.is_file():
                error='need accepted main, factor.py and variant.py defining challenge(d,primary)'
            else:p.write_bytes(compose(main,variant).encode())
        source=control.getfile(p)
        preview=s.get('pair_preview',False)
        if preview and not error and (not source or len(source)>30000):error='factor.py must fit 30 KB'
        if not error and source and len(source)<=30000 and (preview or s['preregistration']['preregistered_before_first_eval']):
            key=normalized(source)
            if preview:key=fingerprint([key,digest(ws/'notes.md')])
            cache=s.setdefault('tested',{})
            if key in cache:error=cache[key] or 'identical source, no new experiment'
            else:
                if s['arm'] in ('N','T','O'):
                    from quantevo.p05n.workbench import preflight
                    result=preflight(source,main if role=='challenge' else None,control.getfile(ws/'notes.md'),s)
                elif s['arm']=='M':
                    from quantevo.p05m.method import check
                    result=check(source,main if role=='challenge' else None,control.getfile(ws/'notes.md'),s['question'],
                                 strict=s.get('method_scope_v2',False))
                else:
                    result=probes(source,main if role=='challenge' else None)
                error=result['error']
                s.setdefault('synthetic',[]).append(dict(call=s['calls'],code=digest(p),
                    seconds=round(time.monotonic()-start,3),**result))
                if not re.search('Timeout|worker failed',error,re.I):cache[key]=error
                if preview and not error:
                    from quantevo.p05n.workbench import seal
                    error=seal(root,s,role,source,key)
    if s.get('plan_error'):op,file='plan','notes.md'
    code=control.getfile(ws/file)
    if error:ans=dict(error=error)
    else:
        ans,svc=control.dispatch(root,s,cfg,b,svc,elapsed+time.monotonic()-start)
        error=ans.get('error') or (ans.get('result') if ans.get('eligible') is False else '')
    if not error:s.pop('notice',None)
    if error or op in s.get('pending',{}):
        record(root,s,op,file,code,error,elapsed+time.monotonic()-start,ans.get('registered'))
    return ans,svc


def checkpoint(root,s,elapsed):
    if s.get('submitted') or s.get('draft_stop'):return
    observe(root,s)
    if s.get('draft_stop'):return
    if not s.get('plan_error') and 'plan' in s.get('pending',{}):
        record(root,s,'plan','notes.md',control.getfile(root/'workspace/notes.md'),'',elapsed)
    before=len(s.get('drafts',{}))
    if s['arm'] in ('N','T','O'):
        from quantevo.p05n.workbench import build
        if not build(root,s):return
    review(root,s,elapsed)
    if len(s.get('drafts',{}))>before:
        text=control.getfile(root/'workspace/report.md')+'\n'+control.getfile(root/'workspace/claims.json')
        record(root,s,'submit','report.md + claims.json',text,' | '.join(s.get('corrections',[])),elapsed)


def project(root,s,clean,elapsed):
    packet=control.project(root,s,clean,elapsed)
    m=clean['messages'][-1]
    intro,data=m['content'].split('task. ',1)
    board=json.loads(data)
    if s['arm'] in ('N','T','O'):
        from quantevo.p05n.workbench import project as focused
        focused(s,board)
        if s['arm']=='O':
            from quantevo.p05o.native import focus
            focus(s,board)
        m['content']=intro+'task. '+json.dumps(safe(board),ensure_ascii=False,separators=(',',':'))
        return packet
    if s['arm']=='M' and board['verified_metrics']:
        from quantevo.p05m.review import facts
        board['evidence_checks']=facts(board['roles'],board['verified_metrics'])
        if s.get('metric_sign_guard') and 'bt' in board['roles']:
            from quantevo.p05m.metric_signs import portfolio
            eid=board['roles']['bt']
            board['portfolio_signs']={eid:portfolio(board['verified_metrics'][eid],beta=s.get('method_scope_v2',False))}
    if s.get('plan_error'):board['remaining']['next']='Before sealing, correct '+s['plan_error']
    elif 'main' in board['roles'] and 'challenge' not in board['roles']:
        board['remaining']['next']='Write variant.py defining challenge(d, primary). eval --role challenge'
    if s.get('notice') and not board['corrections']:
        board.pop('last_error',None)
        board['problem']={k:v for k,v in s['notice'].items() if k!='next'}
    if s.get('outer_notice'):board['warning']=s['outer_notice']
    m['content']=intro+'task. '+json.dumps(safe(board),ensure_ascii=False,separators=(',',':'))
    return packet
