"""Unified research CLI with the original G commands preserved."""
import sys


def main():
    if '--study-l' in sys.argv[2:]:
        from quantevo.p05l import activate
        activate()
        sys.argv.remove('--study-l')
    from quantevo.p05k.cli import main as run
    return run()

if __name__ == "__main__":
    raise SystemExit(main())
