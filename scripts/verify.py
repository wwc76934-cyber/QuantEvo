"""Read-only validation of P01 evidence. Optional --data checks original development inputs."""
import csv,hashlib,json,re,sys,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
research=root/'research'
def read(f):return json.loads(f.read_text('utf8'))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def check(cond,msg):
    if not cond: raise ValueError(str(msg))
a,b,probe,rec,fail,lab,cov='20261214T115644Z-compare 20261214T115735Z-compare 20261214T120129Z-probes 20261214T120352Z-record 20261214T120422Z-labtest 20261214T120621Z-labtest 20261214T121054Z-coverage'.split()
total=0
for run in (a,b,probe,rec,fail,lab,cov):
    x=read(research/'traces'/(run+'.json'))
    check(x['exit']==int(run==fail) and x['tokens']==x['llm_calls']==x['charge_cny']==0,run)
    check((research/'traces'/(run+'.log')).stat().st_size>0,run)
    total+=x['seconds']
check(abs(total-275.938)<1e-6,total)
def result(run,name):return research/'results'/run/name
for f in ['inputs.json','daily.csv','diagnostic.csv']:
    check(digest(result(a,f))==digest(result(b,f)),f)
for f in ['feedback.json','components.json']:
    both=[read(result(run,f)) for run in (a,b)]
    for x in both:x.pop('seconds')
    check(both[0]==both[1],f)
rows=list(csv.DictReader(result(a,'daily.csv').open(encoding='utf8')))
check(len(rows)==len(set(row['datetime'] for row in rows))==480,'calendar')
for year,stats in read(result(a,'components.json'))['blocks'].items():
    block=[row for row in rows if row['datetime'].startswith(year)]
    check(len(block)==stats['days'] and sum(int(row['n']) for row in block)==stats['pairs'],year)
    for col,key in [('oracle','rank_ic'),('qlib_rank','qlib_rank_ic')]:
        check(abs(sum(float(row[col]) for row in block)/len(block)-stats[key])<1e-12,key)
check(sum(abs(float(t['oracle'])-float(t['qlib_rank']))>1e-12 for t in rows)==68,'precision')
q=read(result(probe,'probes.json'))
check(q['precision']['float32_mismatch_vs_qlib']==0 and q['nova']['required_counts']==[16,16,16,9],q)
check(q['qbench']['exit']==q['vibe']['exit']==read(result(lab,'labtest.json'))['exit']==0,'pytest')
r=read(result(rec,'record.json'))
metrics=dict(list(csv.reader(result(rec,'qlib_res.csv').open()))[1:])
key='1day.excess_return_with_cost.annualized_return'
check(r['parsed']['arr']==0 and float(metrics[key])==read(result(a,'feedback.json'))['input'][key]!=0,'metric loss')
c=read(result(cov,'coverage.json'))
check(c['stats']==dict(absent_next=20,early_end=20,later_seen=0,snapshots=101,sizes=[500]),'censoring')
if '--data' in sys.argv:
    raw=root/read(root/'configs/protocol.json')['data_root']
    inputs=read(result(a,'inputs.json'))['files']
    inputs.update({'members/'+k:v for k,v in c['snapshot_hash'].items()})
    for name,h in inputs.items():check(digest(raw/name)==h,name)
    print(len(inputs),'development files verified')
catalog=[read(f) for f in (research/'source_manifest').glob('*.json')]
repos=[d for d in catalog if isinstance(d,dict) and d.get('repo')]
check(len(repos)==23 and sum('sha' in d for d in repos)==17 and sum('metadata_sha' in d for d in repos)==5,'inventory')
for d in repos:
    if d.get('sha') or d.get('metadata_sha'):check(re.fullmatch('[0-9a-f]{40}',d.get('sha') or d.get('metadata_sha')),d['repo'])
weights=[25,20,20,15,10,10]
scored=0
for line in (root/'docs/Architecture_Decision.md').read_text('utf8').splitlines():
    if re.match(r'^\|[ABCD] ·',line):
        fields=line.split('|')
        expected=sum(int(v)*w for v,w in zip(fields[2:8],weights))/5
        check(expected==int(fields[8]),line)
        scored+=1
check(scored==6,'decision')
links=0
for f in [*root.glob('*.md'),*(root/'docs').glob('*.md'),*(research/'source_manifest').glob('*.md')]:
    content=f.read_text(encoding='utf-8')
    check(not re.search(r'\{(?:rd|qa|vt|nv|ql|ab|qb|qf):|§',content),f)
    for link in re.findall(r'\]\(([^)]+)\)',content):
        links+=1
        if link.startswith('https://'):
            m=re.search(r'github.com/[^/]+/([^/]+)/blob/([a-f0-9]{40})/([^#]+)',link)
            if m:
                name,sha,path=m.groups()
                src=root/'.lab/src'/name
                if src.exists() and read(research/'source_manifest'/(name+'.json')).get('sha')==sha:
                    check((src/path).is_file(),link)
        else:check((f.parent/link.split('#')[0]).exists(),(f,link))
manifest=root/'SHA256SUMS'
if manifest.exists():
    for line in manifest.read_text('utf8').splitlines():
        h,path=line.split('  ',1)
        check(digest(root/path)==h,path)
print('PASS',len(rows),'dates, 7 audit attempts,',round(total,3),'s,',links,'links scanned')
