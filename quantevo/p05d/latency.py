from pathlib import Path
import json,subprocess
from . import OLD,OUT,R1,ROOT,save,read


if __name__=='__main__':
    ext='extensions/qe-harness-p05c.ts'
    paths={'p.ts':R1/ext,'f.ts':next((OLD/'candidates').glob('*897c740e'))/'files'/ext,
           'main.cjs':Path(__file__).with_name('latency.cjs'),'a.js':ROOT/'agents/p05d/revised/adaptive/advice.js'}
    cmd=['docker','run','--rm','--read-only','--network','none','--cap-drop','ALL','--tmpfs','/tmp:size=64m']
    for target,p in paths.items():
        cmd+=['-v',f'{p.resolve()}:/d/{target}:ro']
    result=json.loads(subprocess.check_output([*cmd,read(ROOT/'configs/p05c.json')['pi_image'],'node','/d/main.cjs'],timeout=45))
    save(OUT/'latency.json',result)
    print({k:sum(x['early'] for x in v) for k,v in result['runs'].items()})
