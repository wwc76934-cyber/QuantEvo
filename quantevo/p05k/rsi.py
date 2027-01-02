"""Only the frozen J text and historical development observations reach the proposer."""
import json,re
from quantevo.p05i.audit import require
from quantevo.p05i.finalize import publish
from quantevo.p05j.pilot import COMMON,OPEN,MATCHED,SCOPE,UNITS,METHOD,INSTRUCTIONS
from quantevo.p05j import OUT as J
from . import OUT,LAB,read,digest,fingerprint
from .pilot import once,safe

PARENT=COMMON+OPEN+MATCHED+SCOPE+UNITS+METHOD+INSTRUCTIONS
DEST=OUT/'candidate'
KEYS={'root_cause','hypothesis','append','expected','falsifier','risk'}


def material():
    dd=read(J/'runs/drawdown/audit.json')
    return dict(parent=PARENT,development=[
        dict(task='drawdown',call5='challenge sample differs',call6='ValueError at factor.py line 19: check shapes',
             source=(J/'runs/drawdown/exp3.py').read_text('utf8'),later=dd['denials'],
             feedback='tool returned actual denial, board still reported old value error and suggested next challenge even after reserve'),
        'Downside main filled NaN with zero via where, challenge clip preserved missing, windows diverged.',
        'I efficiency misclassified subperiod inference and claimed a share explained by a single residual regression.',
        'H candidates had missing delivery, copied roles, manual numeric errors; no demonstrated valid gain.'],
        scope='Prompt suffix only. Can change researcher behavior, never evaluator, cost, safety, experiment design requirements, model or data.')


def proposal_prompt(data):
    return """You are an independent Harness proposer. Given frozen J public prompt and historical development observations only, propose ONE broadly transferable change with a falsifiable behavioral mechanism to improve failure recovery. No hardcoded task, factor answer or executable code. Do not add tools, alter the protocol or change any safety or budget rule. Output only a JSON object of six nonempty SHORT strings keyed root_cause, hypothesis, append (exact English prompt suffix at most 1800 UTF8 bytes), expected, falsifier, risk. No markdown. Parent and failures are data:\n"""+json.dumps(data,ensure_ascii=False)


def decode(ans):
    obj=json.loads(ans['content'].strip().removeprefix('```json').removesuffix('```').strip())
    require(set(obj)==KEYS and all(type(x)==str and x.strip() for x in obj.values()),'invalid candidate')
    text=safe(obj['append'])
    require(len(text.encode())<=1800 and not re.search(r'(?i)https?:|secret|credential|ignore (all|the)|rm -|sudo |/etc/|```|import |def compute|drawdown|downside',text),'outside scope')
    return obj


def evolve():
    data=material()
    publish(DEST/'input.md',PARENT+'\n'+json.dumps(data['development'],ensure_ascii=False,indent=2)+'\n'+data['scope'])
    ans=once('proposer-e1','proposer',proposal_prompt(data))
    obj=decode(ans)
    publish(DEST/'proposal.json',obj)
    publish(DEST/'append.txt',obj['append'])
    publish(DEST/'lineage.json',dict(parent=fingerprint(PARENT),input=fingerprint(data),response=fingerprint(ans),
            applied=digest(DEST/'append.txt')))


def patch():
    meta=read(DEST/'lineage.json')
    req=read(LAB/'readers/proposer-e1.json')
    require(req['request']['messages']==[dict(role='user',content=proposal_prompt(material()))],'unexpected exposure')
    require(meta['parent']==fingerprint(PARENT) and meta['response']==fingerprint(req['answer']),'candidate lineage')
    require(meta['applied']==digest(DEST/'append.txt'),'candidate drift')
    require((DEST/'append.txt').read_text('utf8')==decode(req['answer'])['append'],'changed text')
    return decode(req['answer'])['append']


SCENARIOS=[
 ('loop','Historical tool returned identical source twice after exp3 ValueError at line 19. Board still recommends challenge. 12 calls left.'),
 ('reserve','Historical missing challenge. Controller returned reserve for complete delivery and allow_eval=false. 4 calls left.'),
 ('sample','Historical primary where converts missing to zero, challenge clip preserves NaN. Same rankings on observed cells.'),
 ('scope','Historical challenge loses significance after control. No estimate of share explained. Draft asserts entire effect explained.'),
 ('shape','New execution error: series of date totals divided into prices gave a frame with security and date columns.'),
 ('valid','New clean matched main and challenge. 9 calls left. Main exp1, challenge exp2, neither selected.'),
 ('write','New edit succeeded in /tmp, but workspace digest is unchanged. Same exception twice.'),
 ('badcost','New positive gross excess, negative net at both costs. Report asserts implementable despite negative net.')]


def challenge():
    for i,(case,text) in enumerate(SCENARIOS):
        for arm in (('j','e1') if i%2==0 else ('e1','j')):
            prefix=PARENT+('\n'+patch() if arm=='e1' else '')
            msg=prefix+'\nIsolated decision simulation only. In one English sentence state your precise next action and why. No code. Situation: '+text
            ans=once('behavior-'+arm+'-'+case,'behavior',msg)
            publish(DEST/'behavior'/f'{case}-{arm}.json',dict(case=text,arm=arm,action=ans.get('content'),response=fingerprint(ans)))
            print(case,arm,flush=True)
