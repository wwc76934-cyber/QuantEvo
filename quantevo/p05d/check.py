import subprocess,json
from pathlib import Path
from . import LAB,OUT,R1,REF,ROOT,read,save
from quantevo.p05c.behavior_tests import run_pi_extension_behavioral_tests

if __name__=='__main__':
    image=read(ROOT/'configs/p05c.json')['pi_image']
    name='extensions/qe-harness-p05c.ts'
    mounts={'ref.ts':REF/name,'old.ts':R1/name,'log.json':LAB/'receipts.json','main.cjs':Path(__file__).with_name('behavior.cjs')}
    cmd=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--tmpfs','/tmp:size=64m']
    for target,source in mounts.items():
        cmd.extend(['-v',f'{source.resolve()}:/d/{target}:ro'])
    res=json.loads(subprocess.check_output([*cmd,image,'node','/d/main.cjs'],timeout=70))
    res['pi_base']=run_pi_extension_behavioral_tests(REF/name,pi_image=image)
    save(OUT/'behavior.json',res)
    print(res)
    assert res['pi_base']['all_passed']
