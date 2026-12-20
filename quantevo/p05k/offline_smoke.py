"""Real isolated Pi and scripted decisions, no model. Not research or RSI evidence."""
import tempfile
from pathlib import Path
from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
from quantevo.p05i.audit import require
from .pilot import prompt,config
from . import read,save,LAB,OUT,fingerprint


def run():
    cfg=config()
    log={}
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        for arm in ('J','E1','K'):
            root=prepare_session_g(name='smoke-'+arm,question='offline diagnostic',arm=arm,
                  base_dir=Path(tmp),cfg=cfg,task_id='smoke',run_mode='mock_sse_replay',
                  extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=True,
                  k=True,prefix_claim_check=True,workbench=arm=='K'))
            text=prompt('offline diagnostic',arm,'controlled',1.5)
            (root/'config/prompt').write_text(text,encoding='utf8')
            s=read(root/'state.json')
            s['config']=snapshot_digest(root/'config')
            save(root/'state.json',s)
            def action(n,req):
                if n==1:
                    require(any(isinstance(m['content'],list) and m['content'][0]['text'].strip()==text.strip()
                                for m in req['messages']),'prompt not delivered')
                    (root/'pause').touch()
                if n>1 and arm!='K' or n>4:return dict(content='done')
                return dict(tool_calls=[dict(id=f'test{n}',type='function',
                              function=dict(name='bash',arguments='{"command":"pwd"}'))])
            first=run_session_g(root,fixture=action,cfg=cfg)['state']
            require(first['status']=='interrupted' and first['calls']==1,'pause')
            (root/'pause').unlink()
            second=run_session_g(root,fixture=action,cfg=cfg)['state']
            if arm=='K':require(second.get('draft_stop') and second['calls']==3,'outer stop')
            require(second['calls']>1 and not second['valid_complete'],'resume')
            log[arm]=dict(prompt=fingerprint(text),pause=first['status'],calls_after_resume=second['calls'],
                          stop=second.get('stop_reason'),paid=False,scripted=True)
            print(arm,log[arm],flush=True)
    save(OUT/'offline_smoke.json',log)


if __name__=='__main__':run()
