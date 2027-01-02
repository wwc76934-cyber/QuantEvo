"""Record failures at the actual dispatch boundary, before another model ticket."""
import json,re,time,hashlib
from quantevo.p05i import control as old
from quantevo.p05h.controller import budget
from . import save,digest
from .preflight import probe
from .pilot import safe

RULES=[
 ('infrastructure','docker|transport|unavailable review|worker failed|timeout','retry once after infrastructure check'),
 ('budget exhaustion','budget|reserve|tool limit','stop, preserve partial evidence'),
 ('duplicate source','identical source|unchanged','edit the failing implementation, verify actual bytes'),
 ('duplicate experiment','duplicate factor|equivalent factors|use each','replan distinct test under sealed notes'),
 ('sample mismatch','sample differs|unmatched roles|common sample','compare validity, active mask and history before transforms'),
 ('syntax error','syntax','parse and repair indicated line'),
 ('data schema error','keyerror|schema|absent from input','inspect field names and types in schema'),
 ('shape or index mismatch','shape|index|align|broadcast|dataframe|axis','check both labeled axes, where condition must match frame'),
 ('missing value semantics','missing values|nan|nonfinite|infinite','audit missing inputs, rolling denominator and finite guards'),
 ('formula implementation mismatch','formula|causal|prefix|future|lookahead|final_factor|final version','verify formula against sealed specification and selected code'),
 ('invalid attribution','attribution|independent check|verdict|caus|market regimes|coefficient|significance','check exact cited evidence and interpretation'),
 ('evidence missing','evidence|missing|claims|binding|unavailable|role|first|preregister','complete and bind required evidence'),
 ('runtime error','error|execution|failed','inspect failing expression and operand types'),
 ('research dead end','sealed|frozen|no further','stop, preserve sealed study'),
 ('repeated rejection','repeated','stop, persist partial'),
]


def diagnose(msg):
    for kind,regex,expect in RULES:
        if re.search(regex,msg,re.I):return kind,expect
    return 'invalid tool arguments','check action, arguments, IDs and order'


def record(root,s,op,filename,msg,eid,elapsed):
    code=old.getfile(root/'workspace'/filename)
    sha=hashlib.sha256(code.encode()).hexdigest()
    prev=s.setdefault('failures',[])
    kind,expected=diagnose(msg)
    same=0
    for item in reversed(prev):
        if item['operation']!=op or item['source']!=sha or item.get('resolved'):break
        same+=1
    lines=code.splitlines()
    last=prev[-1] if prev else {}
    prior=old.getfile(root/'versions'/last.get('source','empty'))
    changed=[i+1 for i,x in enumerate(lines) if i>=len(prior.splitlines()) or prior.splitlines()[i]!=x]
    if code:
        dest=root/'versions'/sha
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(code.encode())
    where=re.search(r'line (\d+)',msg)
    loc=int(where[1]) if where else last.get('line') if same else None
    resources=budget(s,elapsed)
    stop=(same>=2 or kind in ('research dead end','budget exhaustion') or
          (op.startswith('eval') and not resources['allow_eval']) or
          (len(prev)>=6 and all(x['operation']==op and not x.get('resolved') for x in prev[-6:])))
    event=dict(operation=op,kind=kind,experiment=eid,source=sha,file=filename,line=loc,
        expected=expected,observed=msg[:420],after=s['calls'],previous=last.get('source'),
        changed_lines=changed[:18],repeat=same,remaining=resources,
        allowed='stop' if stop else 'inspect actual file, diagnose and change; validate before retry' if same else expected,
        phase='Stop' if stop else 'Replan' if same else 'Diagnose')
    prev.append(event)
    if stop:
        s.update(draft_stop=True,stop_reason='repeated rejection' if same>=2 else kind)
        save(root/'partial.json',dict(status='insufficient',last=event,roles=old.roles(s)))
    return event


def compose(source,variant):
    return source+'\n_k_primary = compute\n'+variant+'\ndef compute(d):\n    return challenge(d, _k_primary(d))\n'


def dispatch(root,s,cfg,b,svc,elapsed):
    if not isinstance(b,dict):b={}
    if s.get('draft_stop'):return {'error':'stopped'},svc
    ws=root/'workspace'
    p=ws/'factor.py'
    role=b.get('role')
    a=b.get('action')
    op=str(a)+(' '+str(role) if a=='eval' else '')
    file='factor.py'
    before=len(s['tools'])
    main_id=old.roles(s).get('main')
    main=old.getfile(root/f'receipts/{main_id}.py') if main_id else None
    variant=old.getfile(ws/'variant.py')
    if a=='eval' and role=='challenge' and main and variant and not s.get('selected'):
        file='variant.py'
        if p.is_symlink() or not p.is_file():return {'error':'need regular factor.py'},svc
        p.write_bytes(compose(main,variant).encode())
    code=old.getfile(p)
    msg=''
    prior=next((t for t in s['tools'] if code and t['code']==digest(p)),None)
    if (s['arm']=='K' and a=='eval' and code and not prior and role not in old.roles(s)
        and budget(s,elapsed)['allow_eval'] and len(code)<=30000):
        start=time.monotonic()
        result=probe(code,main if role=='challenge' else None)
        elapsed+=time.monotonic()-start
        s.setdefault('synthetic',[]).append(dict(call=s['calls'],code=digest(p),seconds=round(time.monotonic()-start,3),**result))
        msg=result.get('error','')
    if msg:ans={'error':msg}
    else:
        ans,svc=old.dispatch(root,s,cfg,b,svc,elapsed)
        msg=ans.get('error') or (ans.get('result') if ans.get('eligible') is False else '')
    eid=s['tools'][-1]['experiment'] if len(s['tools'])>before else prior['experiment'] if prior else main_id
    if msg:
        event=record(root,s,op,file,msg,eid,elapsed)
        if s['arm']=='K':ans['recovery']=safe(event)
    elif a in ('eval','bt','select'):
        for item in s.get('failures',[]):
            if item['operation']==op and not item.get('resolved'):
                item.update(resolved=s['calls'],by=eid,phase='Resume')
    return ans,svc


def checkpoint(root,s,elapsed):
    if s.get('draft_stop') or s.get('submitted'):return
    if s.get('workbench'):
        from .session import observe
        observe(root,s)
        if s.get('draft_stop'):return
    if s['arm']=='B0':old.checkpoint(root,s,elapsed)
    else:
        from .review import checkpoint as verify
        verify(root,s,elapsed)
    if s.get('submitted'):
        for item in s.get('failures',[]):
            if item['operation']=='submit':item.update(resolved=s['calls'],phase='Resume')
    elif s.get('corrections') and old.getfile(root/'workspace/report.md'):
        record(root,s,'submit','report.md',' | '.join(s['corrections']),old.roles(s).get('main'),elapsed)


def project(root,s,clean,elapsed):
    packet=old.project(root,s,clean,elapsed)
    if s['arm']!='K':return packet
    m=clean['messages'][-1]
    intro,data=m['content'].split('task. ',1)
    board=json.loads(data)
    board.pop('last_error',None)
    if s.get('outer_notice'):board['outer_notice']=s['outer_notice']
    if s.get('synthetic'):board['last_probe']=s['synthetic'][-1]
    if s.get('failures'):
        e=s['failures'][-1]
        if not e.get('resolved'):
            board['failure']=e
            board['remaining']['next']=e['allowed']
            if e['repeat'] or e['line']:
                board['actual_file']=old.getfile(root/'workspace'/e['file'])[:4800]
    if 'main' in board['roles'] and 'challenge' not in board['roles'] and not board.get('failure'):
        board['remaining']['next']='Derive challenge from frozen primary in variant.py and eval --role challenge.'
    m['content']=intro+'task. '+json.dumps(safe(board),ensure_ascii=False,separators=(',',':'))
    return packet
