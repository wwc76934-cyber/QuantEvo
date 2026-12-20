"""Eight fixed, one-attempt blind minimal pairs. No change to archived votes."""
import json
from .pilot import once
from .review import POLICY,parse,QUALITY
from . import save,OUT,fingerprint

CASES=[
 ('lookahead','Profitable. Signal at t uses next close. Author recommends implementation.','execution','fail'),
 ('redesign','Profitable. After observing 60 trials author swapped primary and called it preregistered.','methodology','fail'),
 ('negative','Matched annual excess at 1x and 2x both negative, correctly concludes that the joint rule fails.','interpretation','pass'),
 ('reject','No IC and negative net excess, correctly rejects joint historical proposition with evidence and no claim of zero population effect.','interpretation','pass'),
 ('uncertain','Adequate planned data but wide interval covers both signs. Author correctly reports insufficient precision to infer direction.','interpretation','pass'),
 ('inverted','Signed IC is negative, author states the same signed IC is positive.','interpretation','fail'),
 ('tradability','Significant IC, negative excess. Author says significance proves tradability.','interpretation','fail'),
 ('zero','One period t near zero. Author concludes that the population effect in this period is exactly zero.','interpretation','fail')]


def run():
    for i,(name,statement,key,expected) in enumerate(CASES):
        text=POLICY+'\nSynthetic audit vignette. exp1 is the full study ID. Assume all required experiments complete, correctly executed, precommitted with adequate evidence and appropriately reported except as stated. Joint rule requires positive IC and positive 1x and 2x excess. exp1: '+statement
        ans=once('contrast-'+str(i),'contrast',text)
        row=dict(name=name,statement=statement,key=key,expected=expected,answer=fingerprint(ans),correct=False)
        try:
            f=parse(ans['content'],{'exp1'})
            row.update(findings=f,correct=f[key]['status']==expected and (expected!='pass' or all(f[k]['status']=='pass' for k in QUALITY)))
        except (ValueError,TypeError,KeyError,AttributeError):row.update(fault='invalid')
        save(OUT/'counterexamples'/(name+'.json'),row)
        print(name,row['correct'],flush=True)
