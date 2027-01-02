"""Change only the minimum observations argument. Never replace an archived grade."""
import hashlib
import re
import pandas as pd
from quantevo.p03 import OUT, LAB, save, read
from quantevo.p03.judge import worker, formula, same
from scripts.p03_replay import differences


def main():
    p=pd.read_parquet(LAB/'slice/panel.parquet')
    result={}
    for d in sorted((OUT/'runs').iterdir()):
        meta=read(d/'run.json')
        if meta['task'] not in ('amount','surge') or not (d/'grade.json').exists():
            continue
        if 'oracle' not in read(d/'grade.json')['reasons']:
            continue
        code=(d/'factor.py').read_bytes()
        matches=list(re.finditer(rb'(?m)^[^#\n]*?\.rolling\([^#\n]*?min_periods\s*=\s*(1)\b',code))
        if len(matches)!=1:
            continue
        lo,hi=matches[0].span(1)
        length=12 if meta['task']=='amount' else 20
        changed=code[:lo]+str(length).encode()+code[hi:]
        original=worker(code,p)
        adjusted=worker(changed,p)
        target=formula(p,meta['task'])
        result[d.name]=dict(original_hash=hashlib.sha256(code).hexdigest(),line=code[:lo].count(b'\n')+1,
           old=1,new=length,original_matches=same(original,target),patched_matches=same(adjusted,target),
           difference=differences(original,adjusted))
    save(OUT/'counterfactual.json',result)
    print([(k,v['original_matches'],v['patched_matches']) for k,v in result.items()])


if __name__=='__main__':
    main()
