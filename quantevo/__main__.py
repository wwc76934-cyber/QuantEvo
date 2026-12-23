"""Unified research CLI with the original G commands preserved."""
import sys


def main():
    if '--study-p' in sys.argv[2:]:
        if sum(a.startswith('--study-') for a in sys.argv)!=1:raise SystemExit('Choose one study')
        from quantevo.p05p import activate
        activate()
        sys.argv.remove('--study-p')
    elif '--study-o' in sys.argv[2:]:
        if any(k in sys.argv for k in ('--study-n','--study-l','--study-m')):raise SystemExit('Choose one study')
        from quantevo.p05o import activate
        activate()
        sys.argv.remove('--study-o')
    elif '--study-n' in sys.argv[2:]:
        if '--study-l' in sys.argv or '--study-m' in sys.argv:raise SystemExit('Choose one study')
        from quantevo.p05n import activate
        activate()
        sys.argv.remove('--study-n')
    elif '--study-m' in sys.argv[2:]:
        if '--study-l' in sys.argv[2:]:
            raise SystemExit('Choose one study')
        from quantevo.p05m import activate
        activate()
        sys.argv.remove('--study-m')
    elif '--study-l' in sys.argv[2:]:
        from quantevo.p05l import activate
        activate()
        sys.argv.remove('--study-l')
    from quantevo.p05k.cli import main as run
    return run()

if __name__ == "__main__":
    raise SystemExit(main())
