"""Unified QuantEvo V1.0 CLI entrypoint (`python -m quantevo`), preserving legacy `--study-*` compatibility."""
from __future__ import annotations

import sys


def main() -> int:
    legacy_flags = ("--study-l", "--study-m", "--study-n", "--study-o", "--study-p")
    if any(f in sys.argv[1:] for f in legacy_flags):
        if "--study-p" in sys.argv[2:]:
            if sum(a.startswith("--study-") for a in sys.argv) != 1:
                raise SystemExit("Choose one study")
            from quantevo.p05p import activate
            activate()
            sys.argv.remove("--study-p")
        elif "--study-o" in sys.argv[2:]:
            if any(k in sys.argv for k in ("--study-n", "--study-l", "--study-m")):
                raise SystemExit("Choose one study")
            from quantevo.p05o import activate
            activate()
            sys.argv.remove("--study-o")
        elif "--study-n" in sys.argv[2:]:
            if "--study-l" in sys.argv or "--study-m" in sys.argv:
                raise SystemExit("Choose one study")
            from quantevo.p05n import activate
            activate()
            sys.argv.remove("--study-n")
        elif "--study-m" in sys.argv[2:]:
            if "--study-l" in sys.argv[2:]:
                raise SystemExit("Choose one study")
            from quantevo.p05m import activate
            activate()
            sys.argv.remove("--study-m")
        elif "--study-l" in sys.argv[2:]:
            from quantevo.p05l import activate
            activate()
            sys.argv.remove("--study-l")
        from quantevo.p05k.cli import main as legacy_run
        return legacy_run()

    from quantevo.v1.cli import main as v1_main
    return v1_main()


if __name__ == "__main__":
    raise SystemExit(main())
