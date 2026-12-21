"""Exercise actual CLI parsers and Pi with a local, scripted decision source."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from . import LAB, OUT, activate, read, save


def run():
    activate()
    from quantevo.p05k import cli,pilot
    from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
    from quantevo.p05i.audit import require
    from quantevo.p05i.finalize import publish

    def command(name):
        with patch.object(sys,'argv',['quantevo',name,'demo']):
            cli.main()

    def action(n,request):
        if n==1:command('pause')
        return dict(tool_calls=[dict(id=f'pause{n}',type='function',
            function=dict(name='bash',arguments=json.dumps(dict(command='pwd'))))])

    cfg=pilot.config()
    with tempfile.TemporaryDirectory(dir=LAB) as tmp,patch.object(pilot,'RUNS',Path(tmp)):
        root=prepare_session_g(name='k-demo',question='offline pause',arm='L',
            base_dir=Path(tmp),cfg=cfg,task_id='demo',run_mode='mock_sse_replay',
            extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,
                 j=True,k=True,prefix_claim_check=True,workbench=True,mode='semi-open',chain_cap=1.5,
                 remaining_cny=1.5))
        (root/'config/prompt').write_text(pilot.prompt('offline pause','L','semi-open',1.5),encoding='utf8')
        s=read(root/'state.json')
        s['config']=snapshot_digest(root/'config')
        save(root/'state.json',s)
        paused=run_session_g(root,fixture=action,cfg=cfg)['state']
        require(paused['status']=='interrupted' and (root/'pause').exists(),'pause did not interrupt')
        with contextlib.redirect_stdout(io.StringIO()) as output:command('monitor')
        status=json.loads(output.getvalue())
        require(status['calls']==1 and status['status']=='interrupted','monitor')
        with patch.object(pilot,'driver',return_value=None),patch.object(pilot,'run_session_g',
              side_effect=lambda root,**kwargs:run_session_g(root,fixture=action,**kwargs)):
            command('resume')
        resumed=read(root/'state.json')
        require(resumed['calls']==3 and resumed.get('draft_stop') and not (root/'pause').exists(),'resume')
        publish(OUT/'commands.json',dict(scripted=True,paid=False,monitor=status['status'],
            at_pause=paused['calls'],after_resume=resumed['calls'],stop=resumed['stop_reason']))


if __name__=='__main__':run()
