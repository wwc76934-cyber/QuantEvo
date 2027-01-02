"""Exploratory post-selection only. Reallocate unused selection reserve, no change to total or eligibility."""
from . import OUT,read
from .arena import DS,GLM,sample,PLAN
from .select import policy
from .provider import call,PRICES,STAGE

EXTRA={'deepseek-ai/DeepSeek-V4-Pro':(12,24),'zai-org/GLM-5.3':(8,28),'moonshotai/Kimi-K2.7-Code':(6.5,27)}


def run():
    PRICES.update(EXTRA)
    STAGE.update(selection=4000000,transfer=3000000,frontier=800000)
    for i,(task,order) in enumerate([('repair',['DP','DC','GC','GP']),('regime',['GP','GC','DC','DP'])]):
        for label in order:
            sample(task,PLAN['seed']+300+i,label,DS if label[0]=='D' else GLM,'transfer','transfer-'+task+'-'+label,advice=policy(label[1]))
    tool=dict(type='function',function=dict(name='inspect_signal',description='Inspect a synthetic signal',
            parameters=dict(type='object',properties={'window':{'type':'integer'}},required=['window'])))
    for i,model in enumerate(EXTRA):
        call('frontier',model,'probe-'+str(i),1,1,
             [dict(role='user',content='Use the inspect_signal tool once with window 17. Do not reply in prose.')],tools=[tool],out=256)


if __name__=='__main__':
    run()
