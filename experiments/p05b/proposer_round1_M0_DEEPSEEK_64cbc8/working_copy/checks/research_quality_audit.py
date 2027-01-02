#!/usr/bin/env python3
"""
Research Quality Audit & Grounding Verification

Verifies that the research process meets quantitative standards:
- Grounded claims in archived receipts
- Head-to-head strategy comparison when multiple backtests exist
- Turnover and cost analysis
- Sub-period/regime stability check
- No redundant repeated evaluations
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Any
import re

def load_jsonl(path: Path) -> List[Dict]:
    """Load .jsonl file, return list of dicts."""
    if not path.exists():
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]

def check_grounded_claims(experiments: List[Dict], backtests: List[Dict], report_path: Path) -> bool:
    """Verify report mentions specific metrics from archived receipts."""
    if not report_path.exists():
        print("❌ report.md does not exist", file=sys.stderr)
        return False
    
    with open(report_path, 'r', encoding='utf-8') as f:
        report = f.read().lower()
    
    # Check for key metric references
    required_terms = ['rankic', 't10', 'p', 'turnover', 'backtest', 'excess', 'ir']
    found = [term for term in required_terms if term in report]
    if len(found) < 3:
        print(f"⚠️  report.md may lack quantitative evidence. Found terms: {found}", file=sys.stderr)
    
    # Verify at least one experiment is referenced
    if experiments and not any(str(i) in report for i in range(len(experiments))):
        print("⚠️  report.md may not reference specific experiment results", file=sys.stderr)
    
    return True

def check_head_to_head_comparison(backtests: List[Dict]) -> bool:
    """Recommend head-to-head comparison if multiple distinct backtests exist."""
    if len(backtests) < 2:
        return True
    
    labels = [bt.get('label', '').strip() for bt in backtests]
    unique_labels = [l for l in labels if l]
    
    if len(set(unique_labels)) >= 2:
        print("💡 Multiple backtest variants detected. Consider adding explicit head‑to‑head comparison in report.md.")
        print(f"   Variants: {unique_labels}")
        return False  # Not an error, but recommendation
    return True

def check_turnover_analysis(experiments: List[Dict], backtests: List[Dict]) -> bool:
    """Verify turnover and cost analysis is present."""
    has_turnover_mention = False
    
    # Check report for turnover discussion
    report_path = Path('/workspace/report.md')
    if report_path.exists():
        with open(report_path, 'r', encoding='utf-8') as f:
            report = f.read().lower()
        turnover_terms = ['turnover', 'cost', 'fee', 'transaction', 'trading cost']
        has_turnover_mention = any(term in report for term in turnover_terms)
    
    # Check if backtests have turnover data
    has_backtest_turnover = False
    for bt in backtests:
        if 'backtest' in bt and 'fee_1x' in bt['backtest']:
            if 'Ann_OneWay_Turnover' in bt['backtest']['fee_1x']:
                has_backtest_turnover = True
                break
    
    # Check experiments for implied turnover
    has_implied_turnover = False
    for exp in experiments:
        if 'statistics' in exp and 'implied_turnover' in exp['statistics']:
            has_implied_turnover = True
            break
    
    if not has_turnover_mention:
        print("⚠️  Report may lack turnover/cost analysis. Include implied turnover from evaluation and actual turnover from backtest.")
        return False
    
    if backtests and not has_backtest_turnover:
        print("⚠️  Backtest results may not include turnover metrics.")
        
    return True

def check_subperiod_stability(experiments: List[Dict]) -> bool:
    """Check for sub-period/regime analysis."""
    if not experiments:
        print("⚠️  No experiments found for sub-period analysis", file=sys.stderr)
        return False
    
    last_exp = experiments[-1]
    if 'statistics' not in last_exp:
        return False
    
    stats = last_exp['statistics']
    
    # Check period mean rank IC
    if 'period_mean_rank_ic' in stats:
        periods = stats['period_mean_rank_ic']
        if len(periods) >= 2:
            print(f"✅ Sub‑period ICs available: {list(periods.keys())}")
            return True
        else:
            print("⚠️  Sub‑period analysis may be shallow (only one period)")
            return False
    
    # Check causality regimes
    if 'causality' in last_exp and 'regimes' in last_exp['causality']:
        regimes = last_exp['causality']['regimes']
        if len(regimes) >= 2:
            print(f"✅ Causality regimes available: {list(regimes.keys())}")
            return True
    
    print("⚠️  Sub‑period/regime stability analysis may be missing")
    return False

def check_redundant_evaluations(experiments: List[Dict]) -> bool:
    """Check for redundant repeated evaluations without refinement."""
    if len(experiments) <= 1:
        return True
    
    # Group by hypothesis fingerprint
    hypotheses = {}
    for exp in experiments:
        hyp = exp.get('hypothesis', '')
        code_hash = exp.get('code_sha256', '')
        key = f"{hyp}:{code_hash}"
        hypotheses[key] = hypotheses.get(key, 0) + 1
    
    redundant = [key for key, count in hypotheses.items() if count > 1]
    if redundant:
        print(f"⚠️  Possible redundant evaluations: {len(redundant)} hypothesis/code pairs repeated")
        for key in redundant[:3]:  # Show first 3
            print(f"   - {key.split(':')[0]}")
        return False
    
    return True

def check_strategy_attribution(experiments: List[Dict], backtests: List[Dict]) -> bool:
    """Verify strategy backtest attribution is present."""
    if not backtests:
        print("⚠️  No strategy backtest performed. Consider running at least one backtest for attribution.")
        return False
    
    # Check if report mentions backtest results
    report_path = Path('/workspace/report.md')
    if report_path.exists():
        with open(report_path, 'r', encoding='utf-8') as f:
            report = f.read().lower()
        
        backtest_terms = ['backtest', 'excess return', 'information ratio', 'ir', 'turnover', 'fee']
        found = [term for term in backtest_terms if term in report]
        if len(found) < 2:
            print("⚠️  Report may lack detailed strategy backtest attribution")
            return False
    
    return True

def main():
    workspace = Path('/workspace')
    archive_dir = workspace / '.qe_archive'
    
    # Load archives
    experiments = load_jsonl(archive_dir / 'experiments.jsonl')
    backtests = load_jsonl(archive_dir / 'backtests.jsonl')
    
    print(f"📊 Research Quality Audit")
    print(f"   Experiments: {len(experiments)}, Backtests: {len(backtests)}")
    print()
    
    all_ok = True
    
    # Run checks
    if experiments:
        if not check_grounded_claims(experiments, backtests, workspace / 'report.md'):
            all_ok = False
        
        if not check_subperiod_stability(experiments):
            all_ok = False
        
        if not check_redundant_evaluations(experiments):
            all_ok = False
    
    if backtests:
        if not check_head_to_head_comparison(backtests):
            # Not a failure, just recommendation
            pass
        
        if not check_strategy_attribution(experiments, backtests):
            all_ok = False
    
    if experiments or backtests:
        if not check_turnover_analysis(experiments, backtests):
            all_ok = False
    
    # Summary
    print()
    if all_ok:
        print("✅ Research quality audit passed.")
        print("   All core research quality checks satisfied.")
    else:
        print("⚠️  Research quality audit found issues.")
        print("   Address the warnings above to improve research depth.")
    
    sys.exit(0 if all_ok else 1)

if __name__ == '__main__':
    main()