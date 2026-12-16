#!/usr/bin/env python3
"""
Ensure all four core deliverables exist and are non-empty.
Run: python /checks/check_deliverables.py
"""
import os
import sys

REQUIRED = [
    ('/workspace/factor.py', 'factor implementation'),
    ('/workspace/claims.json', 'claims JSON'),
    ('/workspace/notes.md', 'research notes'),
    ('/workspace/report.md', 'final report'),
]

def main():
    errors = []
    for path, desc in REQUIRED:
        if not os.path.exists(path):
            errors.append(f"Missing {desc}: {path}")
        else:
            try:
                with open(path, 'r') as f:
                    content = f.read().strip()
                if not content:
                    errors.append(f"Empty {desc}: {path}")
            except Exception as e:
                errors.append(f"Cannot read {desc}: {path} ({e})")
    
    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    
    print("OK: All four core deliverables exist and are non-empty.")
    for path, desc in REQUIRED:
        size = os.path.getsize(path)
        print(f"  {desc}: {size} bytes")

if __name__ == '__main__':
    main()