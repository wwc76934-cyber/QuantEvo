#!/usr/bin/env python3
"""
Out-of-sample normalization guard for factor research.
Detects full-sample statistics (std, mean, quantile) used in rolling factor construction,
which can leak future information.
"""
import ast
import sys
from typing import Set, List, Tuple

class OutOfSampleGuard(ast.NodeVisitor):
    """AST visitor to detect full-sample statistical calls in factor code."""
    def __init__(self):
        self.full_sample_calls: Set[str] = set()
        self.rolling_calls: Set[str] = set()
        self.rolling_methods = {'rolling', 'expanding', 'ewm'}
        self.full_sample_stats = {'std', 'mean', 'quantile', 'median', 'max', 'min', 'sum', 'var', 'skew', 'kurt'}
        self.current_parent = None

    def visit_Call(self, node):
        # Check if this is a method call like df.std() or df['col'].std()
        if isinstance(node.func, ast.Attribute):
            attr_name = node.func.attr
            if attr_name in self.full_sample_stats:
                # Check if parent is a rolling/expanding/ewm call
                parent = self.current_parent
                is_rolling = False
                while parent:
                    if isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute):
                        if parent.func.attr in self.rolling_methods:
                            is_rolling = True
                            break
                    parent = getattr(parent, 'parent', None)
                if not is_rolling:
                    self.full_sample_calls.add(attr_name)
                else:
                    self.rolling_calls.add(attr_name)
        self.generic_visit(node)

    def visit(self, node):
        # Simple parent tracking
        old_parent = self.current_parent
        self.current_parent = node
        super().visit(node)
        self.current_parent = old_parent

def check_factor_code(code: str) -> Tuple[bool, List[str]]:
    """
    Returns (is_safe, warnings).
    is_safe = True if no full‑sample stats detected.
    warnings list contains descriptive messages.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False, ["Syntax error in factor code"]
    
    guard = OutOfSampleGuard()
    guard.visit(tree)
    
    warnings = []
    if guard.full_sample_calls:
        stats = ', '.join(sorted(guard.full_sample_calls))
        warnings.append(
            f"Detected full‑sample statistical calls ({stats}) without rolling window. "
            f"This may leak future information. Use df.rolling(window).{stats}() instead."
        )
    
    is_safe = len(guard.full_sample_calls) == 0
    return is_safe, warnings

if __name__ == "__main__":
    # Example: read from stdin or first argument
    import os
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'r') as f:
            code = f.read()
    else:
        code = sys.stdin.read()
    safe, warns = check_factor_code(code)
    for w in warns:
        print(f"WARNING: {w}", file=sys.stderr)
    sys.exit(0 if safe else 1)
