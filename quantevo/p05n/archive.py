"""Recover sealed designs by digest, never execute shell text or rewrite original reports."""
import ast
import hashlib
import json
from . import LAB,OUT,read,digest
from quantevo.p05i.finalize import publish
from quantevo.p05i.control import getfile


def extract(command,prior):
    if 'python3 -c "' in command:
        literal=command.split('python3 -c "',1)[1].split('"',1)[0]
        command+="\n<<'PY'\n"+literal+"\nPY"
    for marker in ("<<'EOF'\n",'<<EOF\n',"<<'PY'\n"):
        if marker not in command:continue
        pre,block=command.split(marker,1)
        body=block.split('\n'+marker[2:].strip().strip("'"),1)[0]
        if 'notes.md' in pre:
            yield body
            try:
                doc=json.loads(body)
                if isinstance(doc,dict) and 'signal' in doc:
                    prior.clear()
                    prior.update(doc)
            except ValueError:pass
        if len(body)>30000:continue
        try:tree=ast.parse(body)
        except (SyntaxError,ValueError):continue
        for node in tree.body:
            if isinstance(node,ast.Assign) and isinstance(node.value,ast.Dict):
                try:data=ast.literal_eval(node.value)
                except (TypeError,ValueError):continue
                if isinstance(data,dict) and 'signal' in data:
                    prior.clear()
                    prior.update(data)
                    for indent in (None,1,2,4):
                        yield json.dumps(data,indent=indent)
                        yield json.dumps(data,indent=indent,ensure_ascii=False)
            if isinstance(node,ast.Assign) and len(node.targets)==1 and prior:
                t=node.targets[0]
                if isinstance(t,ast.Subscript) and getattr(t.value,'id',None) in ('n','d'):
                    try:
                        k=ast.literal_eval(t.slice)
                        if k in prior:prior[k]=ast.literal_eval(node.value)
                    except (TypeError,ValueError):continue
        if prior:
            for indent in (None,1,2,4):
                for ascii_only in (True,False):yield json.dumps(prior,indent=indent,ensure_ascii=ascii_only)


def candidates(root,s):
    for p in (root/'preregistered.md',root/'workspace/notes.md'):
        if getfile(p):yield getfile(p)
    prior={}
    for i in range(1,s['calls']+1):
        if s['status']=='budget_stopped' and not (root/f'answers/{i}.json').exists():break
        for tool in read(root/f'answers/{i}.json').get('tool_calls',[]):
            try:args=json.loads(tool['function']['arguments'])
            except (TypeError,ValueError):continue
            if not isinstance(args,dict):continue
            if str(args.get('path','')).endswith('notes.md') and type(args.get('content'))==str:
                yield args['content']
                try:
                    doc=json.loads(args['content'])
                    if isinstance(doc,dict):prior=doc
                except ValueError:pass
            if 'notes.md' in str(args.get('command')):yield from extract(args['command'],prior)


def recover(root,s):
    wanted=s['preregistration']['first_notes_sha256']
    if not wanted:return None
    for text in candidates(root,s):
        for raw in (text,text.strip(),text.rstrip()+'\n'):
            if hashlib.sha256(raw.encode()).hexdigest()==wanted:return raw
    return None


def run():
    results={}
    for p in sorted((LAB/'runs').glob('k-*/engineering.json')):
        root=p.parent
        s=read(root/'state.json')
        task=s['task_id']
        dest=OUT/'runs'/task
        key=s['preregistration']['first_notes_sha256']
        note=recover(root,s)
        if note:publish(dest/'sealed.md',note)
        for name in ('factor.py','variant.py','partial.md','signals.py','discussion.json'):
            src=root/'workspace'/name
            if getfile(src):publish(dest/'last'/(name+'.txt'),src.read_bytes())
        ready=bool(getfile(root/'workspace/notes.md'))
        results[task]=dict(seal=key,archived=bool(note),final_matches=bool(ready and key==digest(root/'workspace/notes.md')),
            plan_error=s.get('plan_error'),discussion_error=s.get('discussion_error'),stop=s.get('stop_reason'))
        print(task,bool(key),bool(note),results[task]['final_matches'])
    publish(OUT/'archive.json',results)


if __name__=='__main__':run()
