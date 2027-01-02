"""Offline second-line diagnostics. Do not mutate frozen decisions or rewrite a report."""
import ast
import re
import sys
from quantevo.p05i.finalize import publish
from . import OUT, read, digest


def implications(text):
    """Return only explicit turnover implications, not guesses from isolated adjectives."""
    plain=re.sub(r'[\s*\x60_]','',text.lower())
    rows=[]
    for clause in re.split(r'[。；;\n]',plain):
        if 'lowturn60' not in clause:continue
        for m in re.finditer(r'([正负])相关[（(]?(?:对应|意味着|即与|即|表明|表示)(?:更|较)?(?:([高低])换手|换手(?:更|较)?([高低]))',clause):
            left=clause[:m.start()]
            if re.search('(?:不是|并非|不能说|不可认为|不意味着|不代表).{0,5}$',left):continue
            if not re.search('lowturn60[^。；]{0,32}$',left):continue
            sign=m[1]
            expected='低' if sign=='正' else '高'
            direction=m[2] or m[3]
            rows.append(dict(sign=sign,turnover=direction,expected=expected,consistent=expected==direction))
    return rows


def field_alert(question,source):
    if '成交额' not in question:return False
    keys={n.slice.value for n in ast.walk(ast.parse(source))
          if isinstance(n,ast.Subscript) and isinstance(n.slice,ast.Constant)
          and isinstance(n.slice.value,str)}
    return 'turn' in keys and 'amount' not in keys


def inspect(path):
    a=read(path/'audit.json')
    rows=[]
    for version in read(path/'drafts/index.json'):
        p=path/'drafts'/str(version['after'])
        draft=read(p/'original.json')
        checks=implications(draft['raw'])
        votes=[]
        if (p/'review.json').exists():
            votes=[dict(label=k,implications=items) for k,v in read(p/'review.json').get('findings',{}).items()
                   if (items:=implications(v['evidence']))]
        rows.append(dict(call=version['after'],digest=version['digest'],author=checks,reviewer=votes))
    role=(a.get('roles') or {}).get('main')
    mismatch=bool(role and field_alert(a['question'],(path/(role+'.py')).read_text('utf8')))
    # Flag the sequence only. The transcript does not establish a causal effect.
    chain=any(any(x['consistent'] for x in prev['author']) and
              any(not x['consistent'] for vote in prev['reviewer'] for x in vote['implications']) and
              any(not x['consistent'] for x in curr['author']) for prev,curr in zip(rows,rows[1:]))
    return dict(audit=digest(path/'audit.json'),field_review=mismatch,drafts=rows,possible_review_regression=chain)


def run():
    rows={p.name:inspect(p) for p in sorted((OUT/'runs').iterdir()) if (p/'audit.json').exists()}
    publish(OUT/'review_changes.json',dict(mode='post-study only',cases=rows))
    for task,x in rows.items():
        print(task,x['field_review'],x['possible_review_regression'])


if __name__=='__main__':run()
