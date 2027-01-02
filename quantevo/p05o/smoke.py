"""Actual offline Pi sessions. No paid transport or real study fixtures."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from . import activate,LAB,OUT,read,save


def run():
    activate()
    from quantevo.p05k.pilot import config,prompt
    from quantevo.p05g.runtime import prepare_session_g,run_session_g,snapshot_digest
    from quantevo.p05i.finalize import publish
    log={}
    for arm in ('O',):
        with TemporaryDirectory(dir=LAB) as tmp:
            cfg=config()
            root=prepare_session_g(name='smoke-'+arm.lower(),question='offline diagnostic',arm=arm,
                base_dir=Path(tmp),cfg=cfg,task_id='smoke',run_mode='mock_sse_replay',
                extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=True,
                    metric_sign_guard=True,method_scope_v2=True,k=True,prefix_claim_check=True,
                    workbench=True,mode='semi-open'))
            text=prompt('offline diagnostic',arm,'semi-open',1.5)
            (root/'config/prompt').write_text(text,encoding='utf8')
            s=read(root/'state.json')
            from .native import install, TOOLS
            install(root)
            s['pair_preview']=True
            s['config']=snapshot_digest(root/'config')
            save(root/'state.json',s)
            def action(n,req):
                assert {x['function']['name'] for x in req['tools']}==TOOLS
                if n==1:
                    assert req['messages'][1]['content'][0]['text'].strip()==text.strip()
                    (root/'pause').touch()
                if n>4:return dict(content='stop')
                return dict(tool_calls=[dict(id=f'test{n}',type='function',
                    function=dict(name='define_pair',arguments=json.dumps(dict(
                        main='lag(std(ret(hfq_close,1),20),5)' if n==1 else 'bad',
                        challenge='ret(hfq_close,7)',hypothesis='synthetic only',rival='another example'))))])
            one=run_session_g(root,fixture=action,cfg=cfg)['state']
            if not one['calls']:print((root/'stderr').read_text('utf8')[-500:])
            print(one['status'],one.get('stop_reason'),one['calls'],one.get('native_calls'))
            assert one['status']=='interrupted' and one['calls']==1
            (root/'pause').unlink()
            s=run_session_g(root,fixture=action,cfg=cfg)['state']
            assert s.get('draft_stop') and s['calls']==4 and s['definition']['lookback']==26 and not s['valid_complete']
            log[arm]=dict(prompt=len(text),calls=s['calls'],pause=one['status'],stop=s['stop_reason'])
    publish(OUT/'pi.json',log)
    print(log)


if __name__=='__main__':run()
