"""Publish the review gate decision for the two completed H0 searches."""
from . import OUT,CFG,read,save
from .check_reporting import ID


def decide():
    gate=read(OUT/'reviews'/(ID+'.json'))
    if gate['paid_eligible'] or (OUT/'trial-plan.json').exists():
        raise ValueError('eligible proposal or trial requires a separate controlled review')
    failures={}
    for key in ('M0','M1'):
        for stage in ('propose','repair'):
            label=stage+'-'+key
            result=read(OUT/'roles'/(label+'.json'))['result']
            if result['outcome']=='proposed' or result['static_checks']['passed']:
                raise ValueError('unexpected proposal requires review')
            failures[label]=dict(outcome=result['outcome'],errors=result['static_checks']['errors'],
                premise='Verified',code='NOT_EVALUATED',runtime='NOT_EVALUATED')
    save(OUT/'admission.json',dict(admission_status='hold_before_level1',parent=CFG['parent'],
        reason='No complete delivery patch. Reporting checker passed 9/12, literal command failed in Pi layout. No causal evidence on the mechanisms.',
        delivery=failures,reporting=dict(id=ID,premise=gate['verified'],static=gate['static']['passed'],
        failed_examples=[k for k,v in gate['tests'].items() if not v['passed']],runtime=gate['runtime_pass']),
        level1='NOT_EVALUATED',level2='NOT_EVALUATED',interaction='UNIDENTIFIABLE',
        private_custody=False,auto_promoted=False,review_required=True,rollback='Mount agents/p04/h0 only. Keep R3 gateway minimization.'))


if __name__=='__main__':
    decide()
