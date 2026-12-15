"""Offline package integrity checks. Never import candidate or research artifacts."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'experiments/p04b'


def read(path):
    return json.loads(path.read_text('utf8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    assert __debug__
    frozen=read(BASE/'freeze-r3.json')
    for rel,expected in frozen['hashes'].items():
        p=ROOT/rel
        if rel.startswith('.lab/') and not p.exists():
            print('local licensed panel unavailable, hash check skipped')
            continue
        assert sha(p)==expected,rel
    assert frozen['parent']==read(BASE/'selection.json')['parent']
    by_id={}
    for record in (BASE/'smoke').glob('*.json'):
        x=read(record)
        assert x['feedback_json'] and x['function']
        for item in x['receipts']:
            by_id[item['ticket']]=item
    runs={p.name:p for p in (BASE/'runs').iterdir()}
    for d in runs.values():
        ctl=read(d/'controller.json')
        m=read(d/'run.json')
        assert m['id']==d.name and ctl['termination']==m['status']
        arc=read(d/'archive.json')
        assert len(arc['tracked_experiments'])==arc['tracked_count']
        for f,h in ctl['artifacts'].items():
            assert Path(f).name==f and sha(d/f)==h
        for x in ctl['snapshots']:
            if x['matched']:
                assert re.fullmatch('[a-f0-9]{64}',x['hash']) and sha(d/(x['hash']+'.txt'))==x['hash']
        for item in read(d/'usage.json'):
            if 'ticket' in item:
                assert item['ticket'] not in by_id
                by_id[item['ticket']]=item
    for role in (BASE/'roles').glob('*.json'):
        for item in read(role)['usage']:
            if 'ticket' in item:
                assert item['ticket'] not in by_id
                by_id[item['ticket']]=item
    book=read(BASE/'cost.json')
    charges=Counter()
    for x in book['calls']:
        receipt=by_id.pop(x['id'],None)
        if receipt:
            assert receipt['run']==x['run'] and receipt['book_state']==x['state']
            assert round(receipt['cost_cny']*1e6)==x['cost']
        else:
            assert x['state']=='uncertain' and not x['has_gateway_receipt']
        charges[x['run']]+=x['cost']
    assert not by_id and sum(charges.values())==round(book['total_cny']*1e6)<=20000000
    comparison=read(BASE/'comparison.json')
    assert sorted(runs)==sorted(r['run_id'] for r in comparison['rows'])
    for r in comparison['rows']:
        assert charges[r['run_id']]==round(r['cost_cny']*1e6)
        if r['status'].startswith('infra'):
            assert not r['valid_complete']
    egress=read(BASE/'egress.json')['runs']
    assert set(egress)==set(runs) and not any(x['r3_replay_with_identifier'] for x in egress.values())
    assert read(BASE/'inputs/propose-M0.json')==read(BASE/'inputs/propose-M1.json')
    assert not read(BASE/'admission.json')['auto_promoted']
    for f in (BASE/'candidates').glob('*/candidate.json'):
        record=read(f)
        assert record['parent_harness_hash']==frozen['parent']
        # Windows text writer added one CR before each LF, including existing CRLF.
        bundle=(f.parent/'harness.bundle').read_bytes()
        assert record['candidate_harness_hash'] in {
            hashlib.sha256(b).hexdigest() for b in (bundle,bundle.replace(b'\r\n',b'\n'))}
    for f in BASE.rglob('*'):
        if f.is_file():
            assert not f.is_symlink()
            assert f.suffix not in ('.db','.parquet','.csv','.env')
            assert not re.search(r'(?i)(?:sk-|qe-)[a-z0-9_-]{18,}|bearer\s+[a-z0-9_-]{15,}|(?:sh|sz)[.:-]?\d{6}|\b[036]\d{5}[.](?:sh|sz)|\b[cd]:\\|hidden_seed|shared_cuts|perturbed_instrument|/vault/',f.read_text('utf8')),f
    print('Verified',len(runs),'runs,',len(book['calls']),'tickets, conservative CNY',book['total_cny'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    verify()
