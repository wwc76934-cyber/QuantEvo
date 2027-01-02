"""Read-only follow-up. Reconcile routed phases and evaluate P1 even for unsubmitted work."""
import json
import sqlite3
from collections import Counter, defaultdict

from . import LAB, OUT, DESIGN, read, require
from .reason import decision
from quantevo.p05i.binding import metrics
from quantevo.p05i.control import roles, evidence
from quantevo.p05i.finalize import publish
from quantevo.p05n.facts import ledger


def secondary(root, state):
    r = roles(state)
    if set(r) != {'main', 'challenge', 'bt'}:
        return None
    records = evidence(root, state, True)
    hashes = {t['experiment']: t['code'] for t in state['tools']}
    book = ledger(r, records, hashes)
    result = {'historical_screen_only': book['verdict'],
              'failed': [g['label'] for g in book['gates'] if not g['passed']]}
    if state.get('protocol_p'):
        d = state['definition']
        alt = metrics(records[r['challenge']])
        result.update(purpose=d['purpose'], expected=d['expected'],
                      outcome=decision(d['purpose'], d['expected'], alt['mean_ic'], alt['nw_t10']),
                      paired_difference='unknown')
    return result


def revisions(root, state):
    """Requested edits only. A new draft requires the checkpoint digest to change."""
    drafts = {d['after']: d for d in state.get('drafts', {}).values()}
    edits = []
    previous = {}
    for event in state.get('native_calls', []):
        if event['action'] != 'interpret':
            continue
        n = event['call']
        ans = read(root / f'answers/{n}.json')
        candidates = [x for x in ans['tool_calls'] if x['function']['name'] == 'interpret']
        if len(candidates) != 1:
            continue
        try:
            parts = json.loads(candidates[0]['function']['arguments'])
        except (ValueError, TypeError):
            continue
        if not isinstance(parts, dict):
            continue
        changed = sorted(k for k, v in parts.items() if previous.get(k) != v)
        if not event.get('error'):
            previous.update(parts)
        edits.append(dict(call=n, sent=sorted(parts), changed=changed,
                          checkpoint=n in drafts, errors=len(drafts[n]['errors']) if n in drafts else None))
    return edits


def run():
    results = read(OUT / 'summary.json')
    study = results['cases']
    rows = defaultdict(Counter)
    outcomes = {}
    for task in study:
        root = LAB / 'runs' / ('k-' + task)
        state = read(root / 'state.json')
        outcomes[task] = secondary(root, state)
        publish(OUT / 'runs' / task / 'edits.json', revisions(root, state))
    with sqlite3.connect((LAB / 'ledger/shared.sqlite3').as_uri() + '?mode=ro', uri=True) as db:
        db.row_factory = sqlite3.Row
        for ticket in db.execute('select * from tickets order by rowid'):
            uid, role = ticket['run_id'], ticket['role']
            require(ticket['model'] == DESIGN['model'], 'model changed')
            if role == 'n_design':
                group = 'diagnostic-' + uid.rsplit('-', 1)[1]
                phase = 'interpret'
            else:
                matches = [task for task in study if uid == 'k-'+task or uid.startswith('k-'+task+'-')]
                require(len(matches) == 1, 'unassigned ticket')
                task, = matches
                group = task.split('-')[1]
                phase = role
                if role == 'research':
                    turn = read(OUT / 'runs' / task / 'reasoning.json')[ticket['attempt_index']-1]
                    phase = turn['phase'] + ('-on' if turn['thinking'] else '-off')
            counter = rows[group + '/' + phase]
            counter.update(calls=1, micro=ticket['charged_micro'])
            if ticket['state'] in ('settled', 'bound_exceeded'):
                reasoning = ticket['reasoning_tokens'] or 0
                counter.update(inputs=ticket['prompt_tokens'], reasoning=reasoning,
                               visible=ticket['completion_tokens'] - reasoning)
            else:
                counter.update(uncertain=1)
    require(sum(x['micro'] for x in rows.values()) == results['micro'], 'amount mismatch')
    require(sum(x['calls'] for x in rows.values()) == results['tickets'], 'count mismatch')
    publish(OUT / 'analysis.json', dict(phases=dict(sorted(rows.items())), secondary=outcomes))


if __name__ == '__main__':
    run()
