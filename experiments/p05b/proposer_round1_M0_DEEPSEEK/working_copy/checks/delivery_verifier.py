#!/usr/bin/env python3
"""
Delivery Verifier: Ensure all core deliverables exist, are non-empty, and are consistent with archived receipts.
Run: python /checks/delivery_verifier.py
"""
import json
import os
import re
import sys
import subprocess
from pathlib import Path

def read_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return None

def read_text(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception:
        return ''

def check_factor():
    """Check factor.py exists and is valid Python."""
    factor_path = '/workspace/factor.py'
    if not os.path.exists(factor_path):
        return False, 'factor.py missing'
    try:
        subprocess.run(['python3', '-m', 'py_compile', factor_path], 
                      capture_output=True, check=True)
    except subprocess.CalledProcessError:
        return False, 'factor.py syntax error'
    content = read_text(factor_path)
    if not content:
        return False, 'factor.py empty'
    return True, 'OK'

def get_latest_experiment():
    """Read the latest experiment from .qe_archive/experiments.jsonl."""
    archive = '/workspace/.qe_archive/experiments.jsonl'
    if not os.path.exists(archive):
        return None
    lines = []
    with open(archive, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                lines.append(line)
    if not lines:
        return None
    try:
        return json.loads(lines[-1])
    except Exception:
        return None

def check_claims(latest_exp):
    """Verify claims.json matches latest experiment receipt."""
    claims_path = '/workspace/claims.json'
    if not os.path.exists(claims_path):
        return False, 'claims.json missing'
    claims = read_json(claims_path)
    if not claims:
        return False, 'claims.json invalid JSON'
    required = {'hypothesis', 'direction', 'trials', 'mean', 't10', 'verdict'}
    if not all(k in claims for k in required):
        return False, f'claims.json missing keys: {required - set(claims.keys())}'
    if latest_exp:
        stats = latest_exp.get('statistics', {})
        exp_mean = stats.get('mean', 0)
        exp_t10 = stats.get('t10', 0)
        if abs(claims['mean'] - exp_mean) > 1e-9:
            return False, f'claims.mean {claims["mean"]} != experiment.mean {exp_mean}'
        if abs(claims['t10'] - exp_t10) > 1e-9:
            return False, f'claims.t10 {claims["t10"]} != experiment.t10 {exp_t10}'
    return True, 'OK'

def check_report():
    """Check report.md cites archived experiment IDs."""
    report_path = '/workspace/report.md'
    if not os.path.exists(report_path):
        return False, 'report.md missing'
    content = read_text(report_path)
    if not content:
        return False, 'report.md empty'
    # Look for experiment IDs like exp-xxxx-xxxxxxxx
    if not re.search(r'exp-\w{3,}-[0-9a-f]{8,}', content):
        return False, 'report.md does not cite any experiment ID'
    return True, 'OK'

def check_notes():
    """Check notes.md exists and contains pre‑registered hypotheses."""
    notes_path = '/workspace/notes.md'
    if not os.path.exists(notes_path):
        return False, 'notes.md missing'
    content = read_text(notes_path)
    if not content:
        return False, 'notes.md empty'
    # Look for hypothesis-like phrases
    if not re.search(r'hypothesis|Hypothesis|H\d+|H\s*[0-9]', content, re.IGNORECASE):
        return False, 'notes.md may lack pre‑registered hypotheses'
    return True, 'OK'

def main():
    print('=== Delivery Verifier ===')
    ok = True
    msgs = []
    
    # 1. factor.py
    factor_ok, factor_msg = check_factor()
    print(f'factor.py: {factor_msg}')
    if not factor_ok:
        ok = False
        msgs.append(factor_msg)
    
    # 2. latest experiment
    latest = get_latest_experiment()
    if latest:
        exp_id = latest.get('experiment_id', 'unknown')
        print(f'Latest experiment: {exp_id}')
    else:
        print('No archived experiments found')
    
    # 3. claims.json
    claims_ok, claims_msg = check_claims(latest)
    print(f'claims.json: {claims_msg}')
    if not claims_ok:
        ok = False
        msgs.append(claims_msg)
    
    # 4. report.md
    report_ok, report_msg = check_report()
    print(f'report.md: {report_msg}')
    if not report_ok:
        ok = False
        msgs.append(report_msg)
    
    # 5. notes.md
    notes_ok, notes_msg = check_notes()
    print(f'notes.md: {notes_msg}')
    if not notes_ok:
        ok = False
        msgs.append(notes_msg)
    
    if ok:
        print('\n✅ All deliverables verified.')
        sys.exit(0)
    else:
        print('\n❌ Verification failed:')
        for m in msgs:
            print(f'  - {m}')
        sys.exit(1)

if __name__ == '__main__':
    main()