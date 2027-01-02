"""Compile a restricted expression tree to one vectorized pair. No dynamic evaluation."""
import ast

from dataclasses import dataclass
from quantevo.p05m.contract import FIELDS


@dataclass(frozen=True)
class Node:
    code:str
    history:int
    fields:frozenset
    cross:str=''


class Graph:
    def __init__(self,ordered=False):
        self.ordered=ordered
        self.steps=[]
        self.nodes={}

    def emit(self,code,n,fields):
        if n>252:raise ValueError(f'minimum observations {n} exceeds 252; shorten windows')
        if code not in self.nodes:
            var='x'+str(len(self.steps))
            self.steps.append(f'{var} = {code}')
            self.nodes[code]=Node(var,n,fields)
        return self.nodes[code]

    def parse(self,raw):
        if not isinstance(raw,str) or not 0<len(raw)<=600:raise ValueError('formula needs 1..600 characters')
        if '#' in raw or '\n' in raw:raise ValueError('one expression, no comments')
        t=ast.parse(raw.strip(),mode='eval')
        if len(list(ast.walk(t)))>100:raise ValueError('reduce expression to 100 nodes')
        x=self.walk(t.body,True)
        if not x.fields:raise ValueError('expected a time by security matrix')
        return x

    def walk(self,t,outer=False):
        if isinstance(t,ast.Name) and t.id in FIELDS and t.id!='industry_id':
            # The physical cache stores most columns as float32. Promote before
            # doing arithmetic, since casts after rolling/ranking are too late.
            return self.emit("d["+repr(t.id)+"].astype(\"float64\")",1,frozenset([t.id]))
        if isinstance(t,ast.Constant) and type(t.value) in (int,float) and abs(t.value)<=1e8:
            return Node(repr(t.value),0,frozenset())
        if isinstance(t,ast.UnaryOp) and isinstance(t.op,ast.USub):
            a=self.walk(t.operand)
            return self.emit('-'+a.code,a.history,a.fields)
        if isinstance(t,ast.BinOp) and isinstance(t.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
            a,b=self.walk(t.left),self.walk(t.right)
            op={ast.Add:'+',ast.Sub:'-',ast.Mult:'*',ast.Div:'/'}[type(t.op)]
            if not (a.fields or b.fields):raise ValueError('use one scalar constant')
            den=b.code
            if op=='/':
                if not b.fields:
                    if not isinstance(t.right,ast.Constant) or not t.right.value:raise ValueError('use nonzero scalar denominator')
                else:den+=f'.where({den} != 0)'
            return self.emit(f'{a.code} {op} {den}',max(a.history,b.history),a.fields|b.fields)
        if not isinstance(t,ast.Call) or not isinstance(t.func,ast.Name) or t.keywords or not t.args:
            raise ValueError('use field names and supported positional operators only')
        op=t.func.id
        a=self.walk(t.args[0])
        if not a.fields:raise ValueError('first argument must be a series')
        x=a.code
        if len(t.args)==1:
            if outer and op in ('rank','neutral'):
                return Node(x,a.history,a.fields|({'industry_id'} if op=='neutral' else set()),op)
            code={'abs':f'{x}.abs()','log':f'np.log({x}.where({x}>0))','sign':f'np.sign({x})',
                  'sqrt':f'np.sqrt({x}.where({x}>=0))','positive':f'{x}.clip(lower=0)'}.get(op)
            if code:return self.emit(code,a.history,a.fields)
        arity=3 if op=='corr' else 2
        if len(t.args)!=arity:raise ValueError(f'{op} expects {arity} inputs or must be outermost rank/neutral')
        w=getattr(t.args[-1],'value',None)
        if type(w)!=int or not 1<=w<=252:raise ValueError('window/lag must be a positive integer <=252')
        roll=f'{x}.rolling({w},min_periods={w})'
        if op in ('mean','sum','min','max','std'):
            if self.ordered and op in ('mean','sum'):
                suffix=f' / {w}' if op=='mean' else ''
                return self.emit(f'_ordered_sum({x}, {w})'+suffix,a.history+w-1,a.fields)
            if op=='std' and w<2:raise ValueError('sample SD requires two observations')
            return self.emit(roll+'.'+op+'('+('ddof=1' if op=='std' else '')+')',a.history+w-1,a.fields)
        if op in ('lag','delta','ret'):
            y=f'{x}.shift({w})'
            code={'lag':y,'delta':f'{x} - {y}','ret':f'{x} / {y}.where({y} != 0) - 1'}[op]
            return self.emit(code,a.history+w,a.fields)
        if op=='corr':
            b=self.walk(t.args[1])
            if not b.fields or w<2:raise ValueError('corr needs two matrices and window >=2')
            y=b.code
            code=(f'{roll}.corr({y}).where(({roll}.max() > {roll}.min()) & '
                  f'({y}.rolling({w}).max() > {y}.rolling({w}).min()))')
            return self.emit(code,max(a.history,b.history)+w-1,a.fields|b.fields)
        raise ValueError('unknown operator '+op)


def compile_graph(main,challenge,*,ordered=False):
    g=Graph(ordered)
    a,b=g.parse(main),g.parse(challenge)
    if a==b:raise ValueError('identical expressions; choose a distinct countertest')
    fields=sorted(a.fields|b.fields)
    lines=['import numpy as np','import pandas as pd','','def signals(d):']
    if ordered and any('_ordered_sum(' in step for step in g.steps):
        lines[3:3]=['def _ordered_sum(frame, window):',
            '    data = frame.to_numpy(dtype="float64")',
            '    out = np.full(data.shape, np.nan)',
            '    n = len(data) - window + 1',
            '    if n > 0:',
            '        out[window-1:] = data[:n]',
            '        for i in range(1, window):',
            '            out[window-1:] += data[i:i+n]',
            '    return pd.DataFrame(out, index=frame.index, columns=frame.columns)','']
    lines+=['    '+s for s in g.steps]
    if 'industry_id' in fields:
        lines+=["    valid = np.isfinite(d['industry_id'])"]
        lines+=['    return '+a.code+'.where(valid), '+b.code+'.where(valid)']
    else:lines+=['    return '+a.code+', '+b.code]
    if a.cross or b.cross:
        # Membership and joint eligibility are applied by the pair wrapper first.
        lines+=['','def transform(a,b,d):']
        for v,t in [('a',a),('b',b)]:
            if t.cross=='rank':lines+=[f'    {v} = {v}.rank(axis=1,method="average",pct=True)']
            if t.cross=='neutral':
                lines+=[f"    {v} = {v}.apply(lambda row: row - row.groupby(d['industry_id'].loc[row.name]).transform('mean'),axis=1)"]
        lines+=['    return a,b']
    info=dict(fields=fields,windows=[a.history,b.history],lookback=max(a.history,b.history))
    return '\n'.join(lines)+'\n',info
