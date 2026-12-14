"""Fetch audited source commits for the isolated experiments, never rewrite an existing checkout."""
from pathlib import Path
import subprocess,json,re,sys
root=Path(__file__).resolve().parents[1]
folder=root/'research/source_manifest'
src=root/'.lab/src'
src.mkdir(parents=True,exist_ok=True)
def git(path,*args):
    return subprocess.check_output(['git','-C',str(path),*args],text=True,encoding='utf-8').strip()
items=['RD-Agent','QuantaAlpha','Vibe-Trading','QBench','NovaHarness']
for name in items:
    d=json.loads((folder/(name+'.json')).read_text('utf8'))
    sha=d['sha']
    assert re.fullmatch('[a-f0-9]{40}',sha) and re.fullmatch(r'[\w.-]+/[\w.-]+',d['repo'])
    p=src/name
    if not p.exists():
        if '--fetch' not in sys.argv: raise SystemExit('Missing '+name+' (use --fetch)')
        p.mkdir()
        git(p,'init','-q')
        git(p,'fetch','--depth','1','https://github.com/'+d['repo']+'.git',sha)
        git(p,'-c','core.longpaths=true','checkout','--detach',sha)
    if git(p,'rev-parse','HEAD')!=sha or git(p,'status','--porcelain','--untracked-files=no'):
        raise SystemExit('Different or modified checkout: '+name)
    print(name,sha)
