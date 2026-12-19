"""In-container client. No market data, keys or untrusted receipt parsing."""
import argparse, json, sys, urllib.request

p=argparse.ArgumentParser()
p.add_argument('action',choices=['eval','bt','select','list','get'])
p.add_argument('ids',nargs='*')
for flag in ['role','hypothesis','label','reason','direction']:
    p.add_argument('--'+flag,default='1' if flag=='direction' else '')
aliases={'/evaluate.py':['eval'],'/tools/backtest.py':['bt']}
args=p.parse_args(aliases.get(sys.argv[0],[])+sys.argv[1:])
request=urllib.request.Request('http://127.0.0.1:8199/research',json.dumps(vars(args)).encode(),
    headers={'Content-Type':'application/json'})
with urllib.request.urlopen(request,timeout=230) as response:
    print(response.read().decode())
