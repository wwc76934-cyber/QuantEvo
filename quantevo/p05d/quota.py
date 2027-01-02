"""SQLite side constraints on BookV3. Count every dispatched attempt, including unbilled retries."""
import sqlite3
from contextlib import closing
from pathlib import Path


def bind(db_path,run,task,cap,*,family=None,original=None):
    if type(cap)!=int or cap<=0:
        raise ValueError('no_remaining_calls')
    family=family or run
    if original is None:
        original=cap
    if not 0<cap<=original:
        raise ValueError('invalid_cap')
    with closing(sqlite3.connect(db_path,timeout=15)) as db,db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS qe_family(id TEXT PRIMARY KEY,task TEXT NOT NULL,cap INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS qe_scope(run TEXT PRIMARY KEY,family TEXT NOT NULL,cap INTEGER NOT NULL);
        CREATE TRIGGER IF NOT EXISTS qe_attempt BEFORE INSERT ON calls
        WHEN EXISTS(SELECT 1 FROM qe_scope WHERE run=NEW.run)
        BEGIN
          SELECT CASE WHEN EXISTS(
            SELECT 1 FROM qe_scope s JOIN qe_family g ON g.id=s.family WHERE s.run=NEW.run AND
            (g.task!=NEW.task OR (SELECT count(*) FROM calls WHERE run=s.run)>=s.cap OR
             (SELECT count(*) FROM calls c JOIN qe_scope a USING(run) WHERE a.family=g.id)>=g.cap)
          ) THEN RAISE(ABORT,'task_attempt_budget_exhausted') END;
        END;
        """)
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT OR IGNORE INTO qe_family VALUES(?,?,?)',(family,task,original))
        if db.execute('SELECT task,cap FROM qe_family WHERE id=?',(family,)).fetchone()!=(task,original):
            raise ValueError('changed family authorization')
        db.execute('INSERT INTO qe_scope VALUES(?,?,?)',(run,family,cap))


def reconcile(db_path,run):
    with closing(sqlite3.connect(Path(db_path).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        n,c,t,u=db.execute("""SELECT count(*),coalesce(sum(cost),0),coalesce(sum(tokens),0),
            coalesce(sum(state IN ('uncertain','reserved','pending')),0) FROM calls WHERE run=?""",(run,)).fetchone()
        return dict(attempts=n,conservative_cny=c/1e6,tokens_reserved_or_used=t,uncertain_or_open=u)
