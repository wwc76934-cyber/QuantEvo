"""Use explicit subcommands for the study. All other commands use the G interface."""
import argparse,json,sys,uuid,traceback
from . import read,OUT,RUNS
from .pilot import launch,location,execute
from quantevo.p05i.audit import require


def main():
    argv=sys.argv[1:]
    commands=['research','trial','contrast','monitor','pause','resume','assess','ask','export','replay','evolve','challenge','reference','score']
    if argv and (argv[0]=='legacy' or argv[0] not in commands+['-h','--help']):
        from quantevo.p05g.cli import main as legacy
        return legacy(argv[1:] if argv[0]=='legacy' else argv)
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='cmd',required=True)
    r=sub.add_parser('research')
    r.add_argument('question')
    if OUT.name=='p05p':r.add_argument('--reasoning',choices=['A','B','C'],default='A')
    if OUT.name in ('p05n','p05o','p05p'):r.add_argument('--preflight-plan',action='store_true')
    if OUT.name in ('p05l','p05m','p05n','p05o','p05p'):
        r.add_argument('--harness',choices=['P','O','N'] if OUT.name=='p05p' else ['N','O'] if OUT.name=='p05o' else ['M','N','T'] if OUT.name=='p05n' else ['L','M'] if OUT.name=='p05m' else ['K','L'],required=True)
        r.add_argument('--supersedes')
        r.add_argument('--reason')
    r.add_argument('--id',default='job-'+uuid.uuid4().hex[:10])
    r.add_argument('--mode',choices=['controlled','semi-open','open'],default='semi-open')
    r.add_argument('--budget',type=float,default=1.5,help='researcher chain CNY; audit chains charged separately')
    for cmd in ('trial','reference','replay'):
        sub.add_parser(cmd).add_argument('jobs',nargs='+')
    for cmd in ('contrast','score','evolve','challenge'):sub.add_parser(cmd)
    for cmd in ('monitor','pause','resume','assess','ask','export'):
        q=sub.add_parser(cmd)
        q.add_argument('id')
        if cmd=='ask':q.add_argument('question')
        if cmd=='export':q.add_argument('dest')
    a=p.parse_args()
    if OUT.name in ('p05l','p05m','p05n','p05o','p05p'):
        if a.cmd in ('evolve','challenge','contrast','trial'):p.error('use research in this study')
        if a.cmd=='research':
            from quantevo.p05l.design import revision
            preview=getattr(a,'preflight_plan',False)
            if preview and a.harness!='N':p.error('--preflight-plan requires N')
            return launch(a.id,a.question,a.mode,a.harness,a.budget,workbench=True,revision=revision(a),preview=preview,reasoning=getattr(a,'reasoning','A'))
    if a.cmd=='research':return launch(a.id,a.question,a.mode,budget=a.budget,workbench=True)
    if a.cmd=='contrast':
        from .contrast import run
        return run()
    if a.cmd=='trial':
        tasks=read(OUT/'tasks.json')
        for slug in a.jobs:
            task,arm,*_=slug.split('-')
            mode,question=tasks[task]
            try:launch(slug,question,mode,arm.upper())
            except PermissionError:raise
            except Exception:traceback.print_exc()
        return
    if a.cmd=='pause':
        root=location(a.id)
        require(read(root/'state.json')['status'] in ('running','awaiting_model'),'not running')
        (root/'pause').touch()
        return
    if a.cmd=='resume':
        root=location(a.id)
        require(read(root/'state.json')['status'] in ('interrupted','ready'),'only interrupted or unstarted sessions')
        (root/'pause').unlink(missing_ok=True)
        return execute(root)
    if a.cmd in ('evolve','challenge'):
        from . import rsi
        return getattr(rsi,a.cmd)()
    from .workbench import dispatch
    return dispatch(a)
