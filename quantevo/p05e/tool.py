"""Pi side of the local transport. No market data or signing material here."""
import argparse
import json
import urllib.request
from pathlib import Path

kind = Path(__file__).stem
parser = argparse.ArgumentParser()
parser.add_argument('--hypothesis',default='')
parser.add_argument('--label',default='')
parser.add_argument('--direction',type=int,choices=[1,-1],default=1)
parser.add_argument('query',nargs='?',default='')
args = vars(parser.parse_args())
if kind!='kb_query':
    args['code']=Path('factor.py').read_text()
r = urllib.request.Request('http://127.0.0.1:8199/'+kind,data=json.dumps(args).encode())
with urllib.request.urlopen(r,timeout=300) as res:
    item=json.load(res)
if 'receipt_version' not in item:
    print(item)
    raise SystemExit(int('error' in item))
print('QE_TRUSTED_RECEIPT_JSON:'+json.dumps(item,separators=(',',':')))
folder = Path('.qe_archive')
folder.mkdir(exist_ok=True)
import hashlib
record = dict(item,code_sha256=hashlib.sha256(args['code'].encode()).hexdigest(),
              hypothesis=args['hypothesis'],label=args['label'])
with (folder/('experiments.jsonl' if kind=='evaluate' else 'backtests.jsonl')).open('a') as f:
    f.write(json.dumps(record)+'\n')
