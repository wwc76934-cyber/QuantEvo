"""Exploratory human revision on exposed development tasks ONLY. No changes to scoring."""
from .metrics import values
from .controller import verified

METRICS=('mean_ic','nw_t10','partial_ic','partial_t','full_ic','full_ctrl_t10',
         'early_ic','mid_ic','late_ic','implied_turnover','corr_rolling_beta60',
         'excess_0x','excess_1x','excess_2x','beta','turnover','ir')


def board(root,s,plan):
    columns={}
    for t in s['tools']:
        if t['eligible'] and not t['reuse']:
            v=values(verified(root,s,t))
            columns[t['experiment']]={k:v[k] for k in METRICS if k in v}
    chosen=s.get('selected')
    missing=plan['missing_roles']
    if chosen:
        if chosen['matched_backtest']:
            action='Write claims.json and report.md now. Reference only table metric keys with literal {{expN.key}}. Deliver after writing.'
        else:action='Run bt on '+chosen['selected_experiment_id']+' now. No more eval.'
    elif columns and (not missing or not plan['allow_eval']):
        action='Select a previously tested eligible ID now using preregistered decision criteria. State limitations if roles missing.'
    else:
        action='Work on required roles '+str(missing)+'. Each requires a different, substantive design. Use float64, preserve axes.'
    return dict(comparison=columns,next_required_action=action,
        report_protocol='Use exact keys shown only. Controller handles numbers, hash and units. Do not quote numeric observations manually. No prefix placeholders. No get needed for visible evidence.')


INSTRUCTIONS="""
The controller carries a persistent small comparison table. Do not alternate get calls. Evidence is already visible in that table. Finish promptly once all required designs and one matched backtest are available. Decide from the pre-registered hypothesis, including direct evidence against it, rather than searching for winners.
d is a mapping of field names to identically shaped dates x stocks DataFrames. Return one DataFrame per eval. Use vectorized operations and avoid Python per-cell loops. Factor execution has a 55s limit. Use matching universes and fixed standardization across actual comparators. Primary falsification criteria should be testable with the available metrics. Discuss alternative mechanisms, uncertainty and selection bias without causal claims.
"""
