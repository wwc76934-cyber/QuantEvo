"""Counts only. Never publish raw tool output, data samples or messages."""
import re
import json
from quantevo.p04.gateway_server import minimize_pi_tools
from . import LAB,OUT,save,read


def audit():
    records={}
    for path in sorted((OUT/'runs').iterdir()):
        f=LAB/'runs'/path.name/'normalized.jsonl'
        messages=[]
        for line in f.read_text('utf8').splitlines():
            m=json.loads(line)['message']
            if m['role']=='assistant':
                calls=[dict(id=a['id'],function=dict(name=a['name'],arguments=json.dumps(a['arguments'])))
                       for a in m['content'] if a['type']=='toolCall']
                messages.append(dict(role='assistant',tool_calls=calls))
            elif m['role']=='toolResult':
                messages.append(dict(role='tool',tool_call_id=m['toolCallId'],content=m['content']))
        projected=minimize_pi_tools(messages)
        ids=re.compile(r'(?i)(?:sh|sz)[.:-]?\d{6}|\b[036]\d{5}[.](?:sh|sz)')
        def count(items):
            return sum(bool(ids.search(str(x['content']))) for x in items if x['role']=='tool')
        after=count(projected)
        if after:
            raise ValueError('identifier leaked')
        records[path.name]=dict(policy='legacy' if path.name.startswith(('p04-base','p04-r2')) else 'R3',
            tool_outputs=sum(x['role']=='tool' for x in messages),local_outputs_with_identifier=count(messages),
            r3_replay_with_identifier=after,summaries=sum('Evaluation summary' in x.get('content','') for x in projected))
    save(OUT/'egress.json',dict(method='local toolResult replay; no provider request-body recording. Treat legacy examples as disclosed.',runs=records))


if __name__=='__main__':
    audit()
