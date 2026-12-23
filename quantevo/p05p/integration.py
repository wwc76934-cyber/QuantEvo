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
                base_dir=Path(tmp),cfg=cfg,task_id='smoke',egress_scope='synthetic_only',run_mode='mock_sse_replay',
                extra_state=dict(mechanism=False,strict_sample=True,inference_checks=True,j=False,
                    metric_sign_guard=True,method_scope_v2=True,k=True,prefix_claim_check=True,
                    workbench=True,mode='semi-open',chain_cap=1.5,remaining_cny=1.5))
            text=prompt('offline diagnostic',arm,'semi-open',1.5,p=True)
            (root/'config/prompt').write_text(text,encoding='utf8')
            s=read(root/'state.json')
            from .native import install
            install(root)
            s['pair_preview']=True
            s['protocol_p']=True
            s['config']=snapshot_digest(root/'config')
            save(root/'state.json',s)
            def action(n,req):
                calls=[('define_pair',dict(purpose='robustness',expected='positive',main='lag(std(ret(hfq_close,1),20),5)',
                        challenge='mean(ret(hfq_close,1),7)',hypothesis='synthetic only',rival='another example')),
                    ('measure_pair',{}),('portfolio',dict(reason='Fixed synthetic test of the original direction, no inference.')),
                    ('interpret',dict(method='Synthetic isolated discussion patch for test use only.'))]
                assert 'unavailable' in [t['function']['name'] for t in req['tools']]
                if n>len(calls):return dict(interrupt=True)
                op,a=calls[n-1]
                return dict(tool_calls=[dict(id=f'test{n}',type='function',
                    function=dict(name=op,arguments=json.dumps(a)))])
            # Never pass synthetic Top20 or short history off as the real multi-period Top50 protocol.
            s=run_session_g(root,fixture=action,cfg=cfg)['state']
            assert s['panel_kind']=='synthetic'
            if not s['calls']:print((root/'stderr').read_text('utf8')[-600:])
            print(s['status'],s.get('stop_reason'),s.get('native_calls'))
            assert s['preregistration']['preregistered_before_first_eval']
            assert len(s['tools'])==3 and all(t['eligible'] for t in s['tools'])
            assert 'method' in s['parts']
            log[arm]=dict(panel=s['panel_kind'],sealed=True,actions=s['native_calls'],
                          accepted=[t['name'] for t in s['tools']])
    publish(OUT/'synthetic_pi.json',log)


if __name__=='__main__':run()
