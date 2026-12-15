"""Grade one wave at a time, separated from the funded launcher. No gateway access."""
import time
from quantevo.p03 import OUT, read, digest, save
from quantevo.p03.run import FREEZE, C, manifest
from quantevo.p03.judge import grade


def main():
    if manifest()!=read(FREEZE):
        raise RuntimeError('freeze mismatch')
    freeze=digest(FREEZE)
    last=time.monotonic()
    while time.monotonic()-last<640:
        complete=0
        for d in sorted((OUT/'runs').glob('r2-*')):
            if (d/'grade.json').exists():
                complete+=1
                continue
            meta=d/'run.json'
            if not meta.exists() or time.time()-meta.stat().st_mtime<5:
                continue
            m=read(meta)
            if m['freeze']!=freeze or m['status']=='starting':
                continue
            if manifest()!=read(FREEZE):
                raise RuntimeError('freeze mismatch')
            g=grade(d,C['tasks'][m['task']])
            save(d/'grade.json',g)
            print(d.name,g['execution'],g['process'],g['reasons'],flush=True)
            complete+=1
            last=time.monotonic()
        if complete>=len(read(FREEZE)['schedule'])-1:
            return
        time.sleep(10)


if __name__=='__main__':
    main()
