"""Scripted decisions with actual Pi, never scored as autonomous research."""
import json
import tempfile
from pathlib import Path
from . import activate, LAB, OUT, save, read, digest


def run():
    activate()
    from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
    from quantevo.p05k.pilot import config,prompt
    from quantevo.p05i.audit import require
    from quantevo.p05k.cli import main
    import sys
    cfg=config()
    log={}
    for name,cmds,count in [('repeat',['pwd'],3),('loop',['pwd','ls'],6),
            ('rewrite',['echo hello > foo','echo hello > foo # same'],6),
            ('artifact',['echo x > partial.md; echo hello > report.md # '+str(i) for i in range(6)],4)]:
        with tempfile.TemporaryDirectory(dir=LAB) as tmp:
            root=prepare_session_g(name='smoke-'+name,question='offline diagnostic',arm='L',
                base_dir=Path(tmp),cfg=cfg,task_id='smoke',run_mode='mock_sse_replay',
                extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=True,
                k=True,prefix_claim_check=True,workbench=True,mode='semi-open'))
            text=prompt('offline diagnostic','L','semi-open',1.5)
            (root/'config/prompt').write_text(text,encoding='utf8')
            s=read(root/'state.json')
            s['config']=snapshot_digest(root/'config')
            save(root/'state.json',s)
            def action(n,req):
                if n==1:
                    require(any(isinstance(m['content'],list) and m['content'][0]['text'].strip()==text.strip()
                                for m in req['messages']),'prompt not delivered')
                    (root/'pause').touch()
                if n>7:return dict(content='done')
                return dict(tool_calls=[dict(id=f'test{n}',type='function',
                    function=dict(name='bash',arguments=json.dumps(dict(command=cmds[(n-1)%len(cmds)]))))])
            first=run_session_g(root,fixture=action,cfg=cfg)['state']
            require(first['status']=='interrupted' and first['calls']==1,'pause')
            (root/'pause').unlink()
            second=run_session_g(root,fixture=action,cfg=cfg)['state']
            log[name]=dict(pause=first['status'],calls=second['calls'],stop=second.get('stop_reason'),
                scripted=True,commands=cmds,activity=second.get('activity_log',[]))
            print(name,second['calls'],second.get('stop_reason'),flush=True)
            require(second.get('draft_stop') and second['calls']==count and not second['valid_complete'],'guard')
    save(OUT/'pi.json',log)


if __name__=='__main__':run()
