"""Selection sees only question text and exploration nodes. No import of benchmarks or graders."""
import ast
import re
from dataclasses import dataclass

from quantevo.p05r.evaluator_r import score_candidate_r


def mode(question):
    if re.search(r"自主(?:发现|寻找|提出|探索)|自行选择|不限因子", question):
        return "B" if not re.search(r"指定因子|必须先验证|首先验证", question) else "A"
    return "A"


def integer(text):
    if text.isdigit():
        return int(text)
    digits = "零一二三四五六七八九"
    a, sep, b = text.partition("十")
    if sep:
        return (digits.index(a) if a else 1) * 10 + (digits.index(b) if b else 0)
    return digits.index(a)


def windows(text):
    return {integer(x) for x in re.findall(r"(\d+|[一二三四五六七八九]?十[一二三四五六七八九]?|[一二三四五六七八九])(?:个交易日|天|日)", text)}


def profile(expr):
    root = ast.parse(expr.strip(), mode="eval").body
    nodes = list(ast.walk(root))
    ops = [n.func.id for n in nodes if isinstance(n, ast.Call)]
    spans = {n.args[-1].value for n in nodes if isinstance(n, ast.Call)
             and n.func.id.startswith(("rolling_", "ret", "ts_rank", "lag", "delta", "corr"))
             and isinstance(n.args[-1], ast.Constant) and n.args[-1].value > 1}
    names = {n.id for n in nodes if isinstance(n, ast.Name)} - set(ops)
    def orientation(n):
        if isinstance(n, ast.UnaryOp):
            return (-1 if isinstance(n.op, ast.USub) else 1) * orientation(n.operand)
        if isinstance(n, ast.Call) and n.func.id in {"neutral", "rank", "cs_zscore", "rolling_mean", "rolling_sum"}:
            return orientation(n.args[0])
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Mult, ast.Div)):
            return orientation(n.left) * orientation(n.right)
        return 1
    negative = orientation(root) < 0
    family = (tuple(sorted(names)), tuple(sorted(set(ops) - {"safe_div", "neutral", "rank", "cs_zscore"})))
    return spans, set(ops), names, negative, family


def public_gaps(question, expr, control):
    core = re.split("主项和(?:竞争项|对照)分别|报告中", question)[0].split("样本中，")[-1]
    main = re.split(r"[，。；？](?:以[^，。；？]*(?:对照|竞争)|竞争|对照|另|并用|同时用)|与日内|与同窗(?!均值的负值)", core)[0]
    wanted = windows(core)
    gaps = []
    for name, formula in (("primary", expr), ("competition", control)):
        spans, ops, fields, neg, _ = profile(formula)
        if wanted and (spans - wanted or not spans.intersection(wanted)):
            gaps.append(name + ":window")
        if "行业去均值" in question and "neutral" not in ops:
            gaps.append(name + ":industry")
        if name == "competition":
            clauses = re.split(r"[，。；？](?=对照|竞争|以[^，。；？]*对照)", core)
            if len(clauses) > 1:
                target = re.split("[，。；？]", clauses[1])[0]
                for term, field in (("换手", "turn"), ("成交额", "amount"), ("成交量", "volume"),
                                    ("隔夜", "hfq_open"), ("收盘", "hfq_close")):
                    excluded = re.search(r"(?:不乘|不含|不用|剔除)" + term, target)
                    if excluded and field in fields:
                        gaps.append("competition:exclude_" + field)
                    elif term in target and not excluded and field not in fields:
                        gaps.append("competition:" + field)
                if "标准差" in target and "rolling_std" not in ops:
                    gaps.append("competition:dispersion")
            continue
        if neg != bool(re.search("负值|取负|反向|越低|低波动", main)):
            gaps.append("direction")
        for term, field in (("换手", "turn"), ("成交额", "amount"), ("隔夜", "hfq_open"),
                            ("日内简单收益", "hfq_close"), ("高低", "hfq_high"), ("成交量", "volume")):
            if term in main and field not in fields:
                gaps.append(field)
        for term, op in (("标准差|波动的负", "rolling_std"), ("最差|最小", "rolling_min"),
                         ("最高价", "rolling_max"), ("绝对值", "abs")):
            if re.search(term, main) and op not in ops:
                gaps.append(op)
        if "日差分" in main and not ("delta" in ops or "lag" in ops):
            gaps.append("change")
        if ("今开至今收" in main or "日内简单收益" in main) and not {"hfq_open", "hfq_close"} <= fields:
            gaps.append("intraday")
        if "高低" in main and "hfq_low" not in fields:
            gaps.append("low")
        if "日差分" in main and "rolling_mean" not in ops and "rolling_sum" not in ops:
            gaps.append("change_mean")
        if "之比" in main and not wanted.issubset(spans):
            gaps.append("ratio_windows")
        if "隔夜" in main and "lag" not in ops:
            gaps.append("previous_close")
    return gaps


@dataclass(frozen=True)
class Candidate:
    key: str
    parent: str | None
    main: str
    control: str
    score: tuple
    hypothesis: str

    @classmethod
    def from_node(cls, node):
        m = node["main_result"]
        metrics = {k: m.get(k) for k in ("mean_ic", "full_ic", "full_ctrl_t10")}
        metrics["excess_1x"] = (node["backtest_result"] or {}).get("excess_1x")
        return cls(node["experiment_id"], node.get("parent_id"), node["formula_main"],
                   node["formula_challenge"], score_candidate_r(metrics), node["hypothesis"])

    @property
    def family(self):
        return profile(self.main)[-1]


def decide(question, candidates, strategy="S2"):
    if strategy not in {"S0", "S1", "S2"}:
        raise ValueError(strategy)
    ordered = sorted(candidates, key=lambda x: x.score, reverse=True)
    discovery = mode(question) == "B"
    gaps = {c.key: public_gaps(question, c.main, c.control) if not discovery else [] for c in candidates}
    if strategy == "S1" and candidates:
        ordered = candidates[:1] + [c for c in ordered if c != candidates[0]]
    if strategy == "S2" and not discovery:
        ordered.sort(key=lambda c: len(gaps[c.key]))
    if strategy == "S2" and discovery and ordered:
        ordered = ordered[:1] + sorted(ordered[1:], key=lambda c: c.family == ordered[0].family)
    selected = [c.key for c in ordered[:2]]
    lineage = []
    for c in candidates:
        issues = gaps[c.key]
        kind = ("discovery" if discovery else "original_hypothesis" if not issues else
                "robustness_variant" if all("window" in i for i in issues) else "alternative_hypothesis")
        lineage.append(dict(id=c.key, parent=c.parent, relation=kind, control="competing_hypothesis",
                            gaps=issues, submitted=c.key in selected))
    return selected, lineage
