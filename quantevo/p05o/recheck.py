"""Run fresh local same-source checks on computed but unsubmitted studies."""
import sys
from . import LAB,OUT,read,activate


def run(tasks):
    activate()
    from quantevo.p05k.finalize import grade,database
    from quantevo.p05i.finalize import publish
    from quantevo.p05i.control import roles
    from quantevo.p05n import archive,replay
    replay.LAB,replay.OUT=LAB,OUT
    for task in tasks:
        root=LAB/'runs'/('k-'+task)
        s=read(root/'state.json')
        if s.get('submitted') or set(roles(s))!={'main','challenge','bt'}:continue
        if not (root/'engineering.json').exists():raise RuntimeError('unfinished')
        with database() as db:grade(db,task)
        sealed=archive.recover(root,s)
        if not sealed:raise RuntimeError('missing original method')
        publish(OUT/'runs'/task/'sealed.md',sealed)
        replay.run(task)


if __name__=='__main__':
    run(sys.argv[1:] or list(read(OUT/'summary.json')['cohort']))
