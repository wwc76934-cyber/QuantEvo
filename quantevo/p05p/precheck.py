"""Post-study offline diagnostics. Does not change the frozen P1 execution path."""
import ast

from .semantics import inspect

ENDPOINTS = {
    'overnight': {('hfq_open', 0), ('hfq_close', 1)},
    'intraday': {('hfq_open', 0), ('hfq_close', 0)},
    'close_to_close': {('hfq_close', 0), ('hfq_close', 1)},
}


def endpoint(node):
    age = 0
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id == 'lag':
            age += node.args[1].value
        elif node.func.id != 'log':
            return None
        node = node.args[0]
    if isinstance(node, ast.Name) and node.id in ('hfq_open', 'hfq_close'):
        return node.id, age


def check_interval(expr, interval):
    """Check relative dates within a price contrast. Sign and interpretation still need review."""
    expected = ENDPOINTS[interval]
    try:
        info = inspect(expr)
    except ValueError as exc:
        if 'window/lag' in str(exc):
            raise ValueError('Rolling min/max require a window. For two series use '
                             '(x+y-abs(x-y))/2 or (x+y+abs(x-y))/2 for min or max.') from exc
        raise
    found = []
    for node in ast.walk(ast.parse(expr.strip(), mode='eval')):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Sub)):
            a, b = endpoint(node.left), endpoint(node.right)
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id in ('ret','delta')):
            a = endpoint(node.args[0])
            b = (a[0], a[1]+node.args[1].value) if a else None
        else:
            continue
        if a and b:
            offset = min(a[1], b[1])
            found.append({(field, age-offset) for field, age in (a,b)})
    if not found or any(pair != expected for pair in found):
        raise ValueError(f'Cannot certify a single {interval} interval. '
                         f'Check field and relative lag pairs against {sorted(expected)}.')
    return dict(**info, interval=interval, comparisons=len(found))
