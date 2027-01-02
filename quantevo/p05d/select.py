"""One pre-registered candidate, interleaved identity sham. No online policy mutation."""
from .arena import PLAN,sample,DS
from .evolve import invoke,DRIVER,STATES,pack_harness_dir
from .revise import NEXT
from . import OUT,REF,read,save
import time


def policy(arm):
    active=arm=='C'
    folder=NEXT/'adaptive' if active else REF
    extra=' '.join(x.read_text('utf8') for x in sorted(folder.glob('*.txt'))) if active else ''
    def advise(state):
        code=DRIVER if active else DRIVER.replace("require('/bundle/advice.js')","(()=> '')")
        text=invoke(folder,code,[state])
        if type(text)!=list or len(text)!=1 or not isinstance(text[0],str) or len(text[0])>420:
            raise ValueError('hook output')
        return text[0]+extra
    return advise


def run():
    frozen=read(OUT/'revision.json')['attempts'][-1]['bundle']
    if pack_harness_dir(NEXT)[1]!=frozen or pack_harness_dir(REF)[1]!=PLAN['reference']:
        raise ValueError('harness drift')
    check=[dict(s,elapsed=17,waits=[8],wall=93) for s in STATES]
    outputs=invoke(NEXT/'adaptive',DRIVER,check)
    if not all(('final' not in a and 'hypothesis' in a) if i<4 else 'final' in a for i,a in enumerate(outputs)):
        raise ValueError('independent phase test')
    if 'failed' not in outputs[2] or 'failed' in outputs[1]:
        raise ValueError('feedback sensitivity')
    save(OUT/'independent-check.json',dict(bundle=frozen,outputs=outputs))
    for i,(task,order) in enumerate(zip(PLAN['selection'],PLAN['order'])):
        for arm in order:
            sample(task,PLAN['seed']+100+i,arm,DS,'selection',f'sel-{i}-{arm}',advice=policy(arm))
    for arm,hint in [('off',''),('recipe','Synthetic memory: a prior success used momentum smooth 1 and reversal smooth 5.'),
                     ('counter','Synthetic memory: A raw association may be due to size. Seek a counterexample and test conditional on turnover. Do not copy prior recipes.')]:
        sample('open',PLAN['seed']+200,arm,DS,'memory','memory-'+arm,memory=hint)


if __name__=='__main__':
    run()
