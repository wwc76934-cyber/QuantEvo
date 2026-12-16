#!/usr/bin/env python3
"""
Delivery Guard & Research Quality Check

Ensures the agent produces a complete, grounded research report.
Checks for missing core deliverables, empty final answer, and verifies
that claims.json and report.md are backed by archived experiments.
"""
import json
import os
import sys
from pathlib import Path

def load_jsonl(path):
    """Load .jsonl file, return list of dicts."""
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]

def main():
    workspace = Path('/workspace')
    archive_dir = workspace / '.qe_archive'
    
    # 1. Check core deliverables exist
    required = ['factor.py', 'claims.json', 'report.md', 'notes.md']
    missing = [f for f in required if not (workspace / f).exists()]
    if missing:
        print(f"❌ Missing core deliverables: {missing}", file=sys.stderr)
        sys.exit(1)
    
    # 2. Check claims.json validity
    try:
        with open(workspace / 'claims.json', 'r') as f:
            claims = json.load(f)
        for key in ['hypothesis', 'direction', 'trials', 'mean', 't10', 'verdict']:
            if key not in claims:
                print(f"❌ claims.json missing required key: {key}", file=sys.stderr)
                sys.exit(1)
        # verdict must be one of three
        if claims['verdict'] not in ('supports', 'opposes', 'insufficient'):
            print(f"❌ claims.json verdict invalid: {claims['verdict']}", file=sys.stderr)
            sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ claims.json is invalid JSON: {e}", file=sys.stderr)
        sys.exit(1)
    
    # 3. Verify report.md is non‑empty and mentions key evidence
    report_path = workspace / 'report.md'
    with open(report_path, 'r', encoding='utf-8') as f:
        report_text = f.read()
    if len(report_text.strip()) == 0:
        print("❌ report.md is empty", file=sys.stderr)
        sys.exit(1)
    # Ensure report contains at least one metric reference
    if not any(word in report_text.lower() for word in ['rankic', 't10', 'p', 'turnover', 'backtest']):
        print("⚠️  report.md may lack quantitative evidence", file=sys.stderr)
    
    # 4. Load archived experiments & backtests
    experiments = load_jsonl(archive_dir / 'experiments.jsonl')
    backtests = load_jsonl(archive_dir / 'backtests.jsonl')
    
    # 5. Verify claims are grounded in archive
    if claims['trials'] != len(experiments):
        print(f"⚠️  claims.json trials={claims['trials']} but archived experiments={len(experiments)}", file=sys.stderr)
    
    # 6. Check for at least one backtest if verdict is 'supports' or 'opposes'
    if claims['verdict'] in ('supports', 'opposes') and len(backtests) == 0:
        print("⚠️  verdict is significant but no backtest performed", file=sys.stderr)
    
    # 7. Recommend head‑to‑head comparison if multiple backtests exist
    if len(backtests) >= 2:
        labels = [bt.get('label', '') for bt in backtests]
        if len(set(labels)) >= 2:
            print("💡 Multiple backtest variants detected. Consider adding a head‑to‑head comparison in report.md.")
    
    # 8. Check for sub‑period / regime analysis
    if experiments:
        last_exp = experiments[-1]
        if 'statistics' in last_exp and 'period_mean_rank_ic' in last_exp['statistics']:
            periods = last_exp['statistics']['period_mean_rank_ic']
            if len(periods) >= 2:
                print(f"✅ Sub‑period ICs available: {list(periods.keys())}")
            else:
                print("⚠️  Sub‑period analysis may be shallow")
    
    print("✅ Delivery guard passed: all deliverables present, claims valid, report non‑empty.")
    print(f"   Archived experiments: {len(experiments)}, backtests: {len(backtests)}")
    
if __name__ == '__main__':
    main()