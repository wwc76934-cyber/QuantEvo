"""Join visible Pi tool events to the first forwarded occurrence. Never open held-out tasks."""
import json
from collections import Counter, defaultdict
from . import OUT, LAB, read, save


def exposure(events, requests):
    seen = {}
    counts = Counter()
    for req in requests:
        for msg in req.get('messages', []):
            if msg.get('role') == 'tool' and msg.get('tool_call_id'):
                seen.setdefault(msg['tool_call_id'], str(msg.get('content')))
    for event in events:
        msg = event.get('message') or {}
        ident = msg.get('toolCallId')
        if not ident:
            continue
        raw = str(msg['content'])
        counts['tool_events'] += 1
        counts['matched'] += int(ident in seen)
        for label, marker in [('digest','[evidence-digest]'), ('urgent','[harness-r0c-urgent]')]:
            if marker not in raw:
                continue
            counts[label] += 1
            if ident not in seen:
                status = 'unobserved'
            elif marker in seen[ident]:
                status = 'forwarded'
            else:
                status = 'absent'
            counts[label+'_'+status] += 1
            if 'QE_TRUSTED_RECEIPT_JSON:' in raw:
                counts[label+'_receipt_'+status] += 1
    return counts


def main():
    base = LAB.parent/'p05c'
    totals = defaultdict(Counter)
    per_run = {}
    for name, meta in read(OUT/'regrade.json').items():
        if not name.startswith(('p05c-round1-', 'p05c-round2b_crossgen-')) or '/' in name or '\\' in name or '..' in name:
            continue
        logs = (base/'runs'/name/'normalized.jsonl').read_text('utf8').splitlines()
        requests = sorted((base/'ledger/bodies'/name).glob('*.req.json'))
        counts = exposure(map(json.loads, logs),map(read,requests))
        counts['runs'] = 1
        counts['requests'] = len(requests)
        per_run[name] = counts
        totals[meta['arm']].update(counts)
    assert len(per_run) == 45
    save(OUT/'delivery.json', dict(arms=totals, observations=per_run))
    print(dict(totals))


if __name__ == '__main__':
    main()
