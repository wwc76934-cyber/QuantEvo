"""Aligned replay retains both original evaluation errors and corrected results."""
from .drill import *


def replay(code,p):
    f=worker_p04(code,p)
    ref=formula_p04(p,'vol')
    part=worker_p04(code,p[p.date<=ref.index[240]])
    return dict(vol_matches=bool(same(f,ref)),stable=bool(same(part.reindex(columns=f.columns),f.iloc[:241])),
        truncated_columns=len(part.columns),full_columns=len(f.columns))


if __name__=='__main__':
    p=load_visible_slice()
    for f in (OUT/'drills').glob('*.txt'):
        try:
            r=replay(f.read_bytes(),p)
        except (ValueError,OSError) as exc:
            r={'replay_error':type(exc).__name__}
        save(f.with_suffix('.json'),r)
        print(f.name,r)
