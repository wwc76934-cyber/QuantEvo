"""P03 single authoritative book. Amounts in millionths of CNY. In-flight rows survive restart."""
import math
import sqlite3
import time
from contextlib import closing, contextmanager

class Book:
    def __init__(self, path, limits, prior):
        self.path, self.limits = path, limits
        self.cap = min(20_000_000, 40_000_000 - math.ceil(prior*1e6))
        with self.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS calls
             (id INTEGER PRIMARY KEY, run TEXT, task TEXT, cost INTEGER, tokens INTEGER,
              state TEXT, ts REAL, deadline REAL)""")

    @contextmanager
    def tx(self):
        with closing(sqlite3.connect(self.path,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def reserve(self, run, task, deadline):
        # Bound a single generation by the provider context plus hard completion limit.
        now = time.time()
        limit = self.limits
        tokens = limit['context'] + limit['output']
        amount = math.ceil(limit['context']*4.5+limit['output']*7)
        with self.tx() as db:
            # No refund after an ambiguous disconnect, even if relay was killed.
            db.execute("UPDATE calls SET state='uncertain' WHERE state='pending' AND deadline<?",(now,))
            if now>=deadline or db.execute("SELECT 1 FROM calls WHERE state IN ('uncertain','blocked')").fetchone():
                raise ValueError('deadline or circuit breaker')
            for kind,ident,cap in [('run',run,limit['run']),('task',task,limit['task']),('global',None,limit['global'])]:
                sql='SELECT count(*),coalesce(sum(cost),0),coalesce(sum(tokens),0) FROM calls'
                n,c,t=db.execute(sql if ident is None else sql+' WHERE '+kind+'=?',() if ident is None else (ident,)).fetchone()
                if n>=cap['calls'] or t+tokens>cap['tokens'] or c+amount>min(self.cap,round(cap['cny']*1e6)):
                    raise ValueError(kind+' budget')
            return db.execute("INSERT INTO calls VALUES(NULL,?,?,?,?,?,?,?)",
                              (run,task,amount,tokens,'pending',now,deadline)).lastrowid

    def settle(self, ticket, status, usage):
        with self.tx() as db:
            row=db.execute("SELECT cost,tokens,state FROM calls WHERE id=?",(ticket,)).fetchone()
            if not row or row[2]!='pending':
                raise ValueError('invalid or closed reservation')
            c,t,state=*row[:2],'uncertain'
            i,o=usage.get('prompt_tokens'),usage.get('completion_tokens')
            if status in (401,402,403,429):
                state='blocked'
            elif status==200 and type(i)==type(o)==int and 0<i<=self.limits['context'] and 0<=o<=self.limits['output'] and usage.get('total_tokens')==i+o:
                c,t,state=math.ceil(i*4.5+o*7),i+o,'settled'
            db.execute("UPDATE calls SET cost=?,tokens=?,state=? WHERE id=?",(c,t,state,ticket))
            return c,t,state
