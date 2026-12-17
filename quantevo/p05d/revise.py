"""Meta-retry on an independently found interface violation, before any candidate outcomes."""
import json
import shutil
import re
from .evolve import CAND,REF,STATES,OUT,DS,call,read,save,parse,pack_harness_dir,INTERFACE,probes,validate,fingerprint

NEXT=CAND.with_name('revised')


def revision():
    lineage=read(OUT/'lineage.json')
    first=read(OUT/'online/proposer/1.json')
    dev=read(OUT/'online/diagnosis/1.json')['request']['messages'][0]['content'].split(' Current reduced')[0]
    failure="Previously the diagnostic agent followed quoted researcher instructions and returned a trading hypothesis. The initial advice passed all its own tests but in valid state 2 it tells the researcher to submit final immediately, skipping a mandatory measurement. No live candidate outcomes are available."
    diag=call('propose',DS,'attribution-repair',1,1,[dict(role='system',content='You are an engineering failure analyst. Return JSON {root_cause, evidence, uncertainty, countertest}. Do NOT perform the research task.'),dict(role='user',content=dev+failure+' Initial output: '+first['content'])],out=1000)
    analysis=parse(diag['content'])
    if not all(analysis.get(k) for k in ['root_cause','evidence','uncertainty','countertest']):
        raise ValueError('no attribution')
    msgs=[dict(role='system',content='You are an engineering Proposer, NOT a research agent. Return the complete patch object, no markdown. '+INTERFACE),
          dict(role='user',content=failure+' Diagnose and repair your code AND tests. Mandatory contract: requests 1 and 2 each test a different hypothesis using one of five allowed features and a choice of window. Only request 3 submits. Do not impose any particular feature, formula or direction. You choose what mechanism or adaptation to implement using the state. State examples: '+json.dumps(STATES)+' Your earlier patch: '+first['content']+' Engineering attribution: '+diag['content'])]
    log=dict(rejected=first['run'],rejection=failure,prior_bundle=lineage['attempts'][-1]['bundle'],parent=lineage['parent'],attempts=[])
    for i in range(1,4):
        reply=call('propose',DS,'revision',i,3,msgs,out=3600)
        result=parse(reply['content'])
        item=dict(turn=i,response=fingerprint(reply),mechanism=result.get('mechanism'),hypothesis=result.get('hypothesis'))
        try:
            files=result.get('files')
            validate(files)
            folder=OUT/'patches'/('revision'+str(i))
            folder.mkdir(parents=True)
            for name,text in files.items():
                (folder/name).write_text(text,encoding='utf8',newline='\n')
            tests=probes(folder)
            item.update(test=tests)
            if not tests['passed']:
                raise ValueError('mutant or self-test failure: '+str(tests['tests']))
            if any(re.search(r'(submit|return|produce|write) (the |your |only |a )*(final|verdict)',s,re.I) for s in tests['outputs'][:4]):
                raise ValueError('independent check: premature submission directive')
            shutil.copytree(REF,NEXT)
            shutil.copytree(folder,NEXT/'adaptive')
            item.update(bundle=pack_harness_dir(NEXT)[1],changed=sorted(files))
            log['attempts'].append(item)
            log['decision']='await independent mechanism review'
            save(OUT/'revision.json',log)
            print(tests)
            return
        except ValueError as exc:
            item.update(error=str(exc))
            log['attempts'].append(item)
            save(OUT/'revision.json',log)
            msgs.extend([dict(role='assistant',content=reply['content']),dict(role='user',content='Fix: '+str(exc))])


if __name__=='__main__':
    revision()
