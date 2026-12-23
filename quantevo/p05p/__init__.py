"""Study context assembled once in a dedicated Python process."""
import os
from pathlib import Path
from quantevo.p05i import LAB as PREV,OUT as OLD,read,save,digest,fingerprint
from quantevo.p05i.audit import require

LAB=PREV.parent/'p05p'
OUT=OLD.parent/'p05p'
DESIGN=read(OUT/'design.json')
MAX=6.5


def activate():
    import sys
    from quantevo import p05k,p05l
    if any(k.startswith(('quantevo.p05k.','quantevo.p05l.')) for k in sys.modules):
        raise RuntimeError('one runtime per process')
    personal=os.getenv('QE_PERSONAL_ROOT')
    if personal:
        root=Path(personal).resolve()
        lab=root/'p05p'
        out=root/'reports/p05p'
        db=Path(os.environ['QE_PERSONAL_LEDGER']).resolve()
        require(root in db.parents and lab.resolve()!=LAB.resolve() and
                not db.is_relative_to(PREV.parent.resolve()) and not root.is_relative_to(PREV.parent.resolve()),
                'separate personal directories required')
        cap=float(os.environ.get('QE_PERSONAL_CAP','0'))
    else:
        lab,out,db=LAB,OUT,LAB/'ledger/shared.sqlite3'
        cap=float(os.getenv('P05P_AUTHORIZED','0'))
        require(0<=cap<=MAX and read(OLD.parent/'p05o/summary.json')['cumulative_micro']==DESIGN['prior'],'prior or cap')
    for m in (p05k,p05l):
        m.LAB,m.OUT,m.CAP=lab,out,cap
    p05k.RUNS=lab/'runs'
    p05k.DB=db
    lab.mkdir(parents=True,exist_ok=True)


def authorize(lab,db,cap):
    if os.getenv('QE_PERSONAL_ROOT'):
        require(cap>0 and os.getenv('QE_PERSONAL_CONSENT')=='explicit' and lab!=LAB,'personal budget required')
    else:
        require(lab==LAB and db==LAB/'ledger/shared.sqlite3' and 0<cap<=MAX
            and float(os.getenv('P05P_AUTHORIZED','0'))==cap,'P05-P authorization required')


def route(mode,request,previous):
    """Two paid reasoning decisions at most. No reasoning content is persisted."""
    import json
    if mode=='A' or sum(r['thinking'] for r in previous)>=2:return False
    board=json.loads(request['messages'][-1]['content'].split('task. ',1)[1])
    interpreted='bt' in board['roles']
    if mode=='B':
        return not previous or (interpreted and not any(r['phase']=='interpret' for r in previous))
    if mode!='C':raise ValueError('mode')
    conflict=interpreted and len(set(board.get('tests',{}).values()))>1
    blocked=bool(board.get('locations') or board.get('problem') or board.get('corrections'))
    return bool(conflict or (blocked and previous and previous[-1]['blocked']))


def schedule(root,n,request):
    import json
    s=read(root/'state.json')
    path=root/'reasoning.json'
    log=read(path) if path.exists() else []
    require(len(log)==n-1,'reasoning sequence drift')
    b=json.loads(request['messages'][-1]['content'].split('task. ',1)[1])
    enabled=route(s['reasoning'],request,log)
    phase='interpret' if 'bt' in b['roles'] else 'design' if not b.get('definition') else 'execution'
    log.append(dict(phase=phase,thinking=enabled,request=fingerprint(request),
                    blocked=bool(b.get('locations') or b.get('problem') or b.get('corrections'))))
    save(path,log)
    return enabled
