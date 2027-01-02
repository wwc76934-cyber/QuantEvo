"""A1 changes the researcher's public context and tool adapter, never the reviewer."""
import ast
import json
from functools import lru_cache

import numpy as np

from quantevo.p05q.grammar import compile_graph_q, infer_unit
from quantevo.p05q.llm_client import extract_json_object
from quantevo.p05q.oracle import IndependentOracleEngine, make_synthetic_panel
from quantevo.p05r.strict_types import validate_proposal_payload

WINDOWS = {"lag", "delta", "ret", "rolling_mean", "rolling_sum", "rolling_std",
           "rolling_min", "rolling_max", "ts_rank"}
PLAN = """
先逐项确认主对象、对照、单位、时间端点、正负号、平滑次序，再提出可证伪的经济假说。
把两条链及窗口写入 method，明确竞争机制写入 hypothesis。采用题目要求的竞争检验，勿互换两者。
先完成直接基线。修复必须保留原对象、符号、窗口和对照，仅解决具体错误。
每日先算时序统计，再做一次外层截面操作。行业去均值用 neutral(x)，负号在其内部。
禁止 neutral(rank(x))、-rank(x)、rolling_mean(rank(x),n)。不得把截面移到别处冒充等价。
每个 formula 字段只有一个可解析表达式，解释写在 method；不能使用变量别名、中文标点、^ 或幂运算，平方用 x*x。
算子只收位置参数。lag(x,n)、ret(x,n)、rolling_std(x,n)；ret 为简单收益。波动用样本标准差。
分母可能为零用 safe_div，不加微量常数。除非明确要求，不改变窗口、不引入条件筛选。
若已有完整可用的主对照且没有新的必要检验，直接 stop，不做窗口搜索或同义改写。
"""
CLAIMS = """
每条要求 claim_id、claim_type、statement、evidence_refs、confidence、scope、limitations。
独立陈述原始相关、控制后相关与不确定性、对照、换手和费后超额，分别绑定实际键。
至少覆盖 main.mean_ic、main.full_ic、main.full_ctrl_t10、challenge.mean_ic、bt.turnover、
bt.excess_0x 和 bt.excess_1x。给出按程序判据支持或不支持的结论。不要把相关说成归因。
禁止把对照也有信号解释为主项有增量贡献。缺少条件比较时注明不能识别机制。
"""


def positional(expr):
    """Lower explicit integer windows and squares of pure expressions only."""
    if len(expr) > 800 or "#" in expr or "\n" in expr:
        return expr
    root = ast.parse(expr.strip(), mode="eval")
    if len(list(ast.walk(root))) > 140:
        return expr
    changed = False
    for node in ast.walk(root):
        if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow)
                and isinstance(node.right, ast.Constant) and type(node.right.value) is int and node.right.value == 2
                and not any(isinstance(t, ast.Pow) for t in ast.walk(node.left))):
            node.op = ast.Mult()
            node.right = node.left
            changed = True
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or len(node.keywords) != 1:
            continue
        key = node.keywords[0]
        if (node.func.id in WINDOWS and len(node.args) == 1 and key.arg in {"window", "n"}
                and isinstance(key.value, ast.Constant) and type(key.value.value) is int):
            node.args.append(key.value)
            node.keywords.clear()
            changed = True
    return ast.unparse(root) if changed else expr


@lru_cache(maxsize=6)
def panel(days, seed):
    return make_synthetic_panel(n_dates=days, n_stocks=45, active_stocks=42, seed=seed)


def preflight(a, b):
    _, meta = compile_graph_q(a, b)
    for x in (a, b):
        infer_unit(ast.parse(x.strip(), mode="eval").body)
    days = ((meta["lookback"] + 127) // 64) * 64
    if days > 640:
        return  # Full numerical evaluation remains mandatory.
    for seed in (19, 71):
        m, c, _ = IndependentOracleEngine(panel(days, seed)).evaluate_pair(
            main_expr=a, challenge_expr=b, min_names=4)
        if (np.isfinite(m) & np.isfinite(c)).sum().sum() < 30:
            return
        if not np.allclose(m, c, equal_nan=True, rtol=1e-10, atol=1e-12):
            return
    raise ValueError("主项和对照数值相同，按原题分别检查定义和时间关系")


class ResearchChat:
    def __init__(self, send, improved):
        self.send = send
        self.improved = improved
        self.note = ""
        self.changes = []
        self.claims = {}
        self.review_input = None
        self.attempts = []

    def __call__(self, run_id, chain_id, role, messages):
        msgs = [dict(m) for m in messages]
        proposing = role.endswith("_propose")
        if self.improved and proposing:
            msgs[0]["content"] += PLAN
            if self.note:
                msgs[-1]["content"] += "\n上次预检反馈：" + self.note
        if self.improved and role.endswith("_claims"):
            msgs[0]["content"] += CLAIMS
        if role == "independent_review":
            self.review_input = json.loads(msgs[-1]["content"])
        response, cost = self.send(run_id, chain_id, role, msgs)
        self.note = ""
        try:
            obj = extract_json_object(response["content"])
            if proposing:
                p = validate_proposal_payload(obj)
                if p["stop"]:
                    return response, cost
                a, b = p["formula_main"], p["formula_challenge"]
                if self.improved:
                    pair = (positional(a), positional(b))
                    if pair != (a, b):
                        compile_graph_q(*pair)
                        self.changes.append(dict(run=run_id, before=[a, b], after=list(pair)))
                        a, b = pair
                        obj.update(formula_main=a, formula_challenge=b)
                        response = dict(response, content=json.dumps(obj, ensure_ascii=False))
                self.attempts.append((a, b))
                if self.improved:
                    preflight(a, b)
            elif role.endswith("_claims"):
                claims = obj["claims"]
                if isinstance(claims, list) and all(isinstance(c, dict) for c in claims):
                    for c in claims:
                        self.claims[str(c.get("claim_id"))] = c
        except (KeyError, TypeError, ValueError, SyntaxError, AttributeError, RecursionError) as e:
            # Keep the exact response for the original bounded retry path.
            self.note = str(e)[:300]
            if proposing and self.improved:
                if "outermost" in self.note:
                    self.note += "。请重新决定金融定义。行业去均值只调用一次，在时序计算全部完成之后。"
                elif "syntax" in self.note or "positional" in self.note:
                    self.note += "。展开变量别名，去掉解释和赋值。平方用相同的两个带括号表达式相乘。"
        return response, cost
