"""Freeze public research sources by Git SHA. No auth or local git hooks."""
import concurrent.futures as cf, datetime as dt, json, pathlib, subprocess, sys, requests, re
ROOT=pathlib.Path(__file__).resolve().parents[1]
src=ROOT/'.lab/src'
out=ROOT/'research/source_manifest'
def freeze(item):
    owner,repo=item.split('/')
    assert re.fullmatch(r'[\w.-]+/[\w.-]+',item) and not repo.startswith('.')
    url='https://github.com/'+item
    path=src/repo
    log={'repo':item,'url':url,'utc':dt.datetime.now(dt.timezone.utc).isoformat()}
    artifact=out/(repo+'.json')
    if artifact.exists():
        print(repo,'frozen manifest already exists, skipping')
        return
    def git(*args):
        return subprocess.check_output(['git',*args],stderr=subprocess.PIPE,timeout=200,text=True,encoding='utf-8',errors='replace').strip()
    try:
        if not path.exists():
            git('-c','core.longpaths=true','clone','--depth','1','--single-branch','--no-tags',url+'.git',str(path))
        sha,date,branch=git('-C',str(path),'log','-1','--format=%H %cI %D').split(' ',2)
        log.update(sha=sha,commit_date=date,branch=branch)
        for endpoint in ['', '/releases/latest']:
            try:
                r=requests.get('https://api.github.com/repos/'+item+endpoint,timeout=18)
                if not r.ok: log['api'+endpoint]=r.status_code;continue
                d=r.json()
                if endpoint: log.update(release=d['tag_name'],released=d['published_at'])
                else: log.update(license=(d.get('license') or {}).get('spdx_id'),archived=d['archived'],canonical=d['full_name'])
            except Exception as e: log['api'+endpoint]=type(e).__name__
        log['license_files']=[i.name for i in path.glob('*') if i.name.lower().startswith(('license','copying'))]
    except Exception as e:
        log['error']=str(getattr(e,'stderr',e)).replace(str(path),repo)[-450:]
    artifact.write_text(json.dumps(log,indent=2,ensure_ascii=False)+'\n','utf-8')
    print(repo,log.get('sha',log.get('error')),log.get('license'),log.get('release'),flush=True)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(max_workers=5) as pool: list(pool.map(freeze,sys.argv[1:]))
