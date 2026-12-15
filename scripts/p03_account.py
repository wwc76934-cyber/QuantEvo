"""Operator review of a single interrupted request. Never refund or retry the request."""
import json
import sqlite3
import sys
from contextlib import closing
from quantevo.p03 import LAB,OUT,read,save


def charge(ticket):
    folder=LAB/'ledger'
    rows=[json.loads(line) for line in (folder/'ledger.jsonl').read_text().splitlines()]
    rec, = [r for r in rows if r.get('ticket')==ticket]
    if rec['status']!=599 or rec['book_state']!='uncertain':
        raise ValueError('Only a reviewed transport disconnect can be accounted this way')
    body=(folder/'bodies'/rec['run']/('%05d.resp.txt'%rec['seq'])).read_bytes()
    if not body.startswith((b"RemoteDisconnected(",b"URLError(ConnectionRefusedError(")):
        raise ValueError('Inspect this error separately')
    if any((LAB/'tickets').iterdir()):
        raise RuntimeError('Active grants')
    with closing(sqlite3.connect(folder/'p03.db')) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute("select count(*) from calls where state='pending'").fetchone()[0]:
            raise RuntimeError('Outstanding requests')
        before=db.execute('select count(*),sum(cost),sum(tokens) from calls').fetchone()
        updated=db.execute("""update calls set state='charged_max' where id=? and state='uncertain'
                     and cost=611328 and tokens=134144 and run=?""",(ticket,rec['run']))
        if updated.rowcount!=1:
            raise RuntimeError('wrong ticket')
        after=db.execute('select count(*),sum(cost),sum(tokens) from calls').fetchone()
        if before!=after:
            raise RuntimeError('accounting mismatch')
        reason='RemoteDisconnected' if body.startswith(b'Remote') else 'ConnectionRefusedError'
        save(OUT/f'charge-{ticket}.json',dict(original=rec,reason=reason+'; fully charged, no refund',
            state='charged_max',units=['requests','microcny','token bound'],before=before,after=after))


if __name__=='__main__':
    charge(int(sys.argv[1]))
