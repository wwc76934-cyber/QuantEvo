"""Conservative dimensional analysis of the O grammar, before looking at returns."""
import ast
from dataclasses import dataclass
from fractions import Fraction
from quantevo.p05o.graph import Graph

# Currency, shares, adjustment basis, turnover points. Date t closes the bar.
FIELDS={**{f'hfq_{k}':(1,-1,1,0) for k in ('open','high','low','close')},
        'amount':(1,0,0,0),'volume':(0,1,0,0),'turn':(0,0,0,1),
        'float_mv':(1,0,0,0)}
ZERO=(0,0,0,0)


@dataclass(frozen=True)
class Unit:
    dims:tuple=ZERO
    log:bool=False
    scalar:bool=False

    def price(self):
        return self.dims[:2]==(1,-1)


def combine(a,b,sign):
    return tuple(x+sign*y for x,y in zip(a,b))


def compatible(x,y):
    if x.price() and y.price() and x.dims[2]!=y.dims[2]:
        raise ValueError('raw transaction price and adjusted quote differ. Need raw close or verified adjustment factor. Report unavailable, never infer volume.')


def infer(t):
    if isinstance(t,ast.Constant):return Unit(scalar=True)
    if isinstance(t,ast.Name):return Unit(FIELDS[t.id])
    if isinstance(t,ast.UnaryOp):return infer(t.operand)
    if isinstance(t,ast.BinOp):
        a,b=infer(t.left),infer(t.right)
        compatible(a,b)
        if isinstance(t.op,(ast.Add,ast.Sub)):
            if (a.dims,a.log)!=(b.dims,b.log):
                raise ValueError(f'cannot add or subtract unlike units {a.dims} and {b.dims}. Use comparable levels or changes')
            return Unit() if a.log and isinstance(t.op,ast.Sub) else a
        if a.scalar and isinstance(t.op,ast.Mult):return b
        if b.scalar:return a
        if a.log or b.log:raise ValueError('use log differences before multiplication or division')
        dims=combine(a.dims,b.dims,-1 if isinstance(t.op,ast.Div) else 1)
        if dims[2] and (dims[0]==0 or dims[2]!=dims[0]):
            raise ValueError('unmatched price adjustment. Use same-basis quotes, not amount divided by adjusted price')
        return Unit(dims)
    op=t.func.id
    a=infer(t.args[0])
    if op=='corr':
        compatible(a,infer(t.args[1]))
        return Unit()
    if op in ('rank','sign','ret'):return Unit()
    if op in ('delta','std','neutral') and a.log:return Unit()
    if op=='log':
        if a.log:raise ValueError('nested logarithms unsupported')
        return Unit(a.dims,True)
    if op=='sqrt':return Unit(tuple(Fraction(x,2) for x in a.dims))
    return a


def inspect(expr):
    Graph().parse(expr)
    u=infer(ast.parse(expr.strip(),mode='eval').body)
    return dict(dimensions=list(map(str,u.dims)),log=u.log,available='close t')


def feasibility(question,main,challenge):
    from quantevo.p05m.contract import required
    info=[inspect(x) for x in (main,challenge)]
    graph=Graph().parse(main)
    missing=required(question)-graph.fields
    if missing:raise ValueError('primary lacks requested observable '+','.join(sorted(missing))+'; no proxy substitution')
    if '隔夜' in question and not {'hfq_open','hfq_close'}<=graph.fields:
        raise ValueError('overnight requires open t and close t-1')
    if '日内收益' in question and not {'hfq_open','hfq_close'}<=graph.fields:
        raise ValueError('intraday return requires open and close of the same session')
    if '成交' in question and '均价' in question and '收盘' in question:
        raise ValueError('raw close unavailable to worker. Declare unidentifiable unless a verified same-basis field is available')
    return info
