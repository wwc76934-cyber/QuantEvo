"""Only public task text, executed expressions and the author's signed aggregates."""
import ast
import re
from quantevo.p05w.decision import mode
from quantevo.p05x.agent import Chat

CONTEXT = (
    "运行器已按信号日自动限制动态成分和可交易样本，行业由 neutral 提供；不必也不能在公式中直接查询掩码。"
    "未来收益、风格控制、换手与费用由工具计算。分清引擎服务和公式可用原始字段。"
    "从未执行时不能声称已有结果。若只存在数值等价的表达形式，说明选择并检验。"
    "遇到真实缺失数据或无法识别的目标必须停止，指出所缺的具体观测，不允许代理。"
)
CONTROLS = (
    "本引擎的 partial_ic 对行业、流通市值对数、滚动 beta 做残差化；full_ic 的实际控制集合是行业、"
    "流通市值对数、ret5、vol10、low_turn60。两套控制不嵌套，都未单独加入本题竞争因子。"
    "报告里直接列明实做的控制。主对照分别测量，既不能证明独立增量，也不能证明没有增量。"
    "把待检验机制和观察事实分开，写出仍需何种条件比较。不要由乘积推断分量都高，"
    "也不要用下影线推断上影线或买卖意愿。经济假说不得表述成定义。"
    "换手与零、一、二倍费用放在 empirical_fact 并绑定相应证据。"
)
REFS = frozenset("main.mean_ic main.full_ic main.full_ctrl_t10 challenge.mean_ic bt.turnover bt.excess_0x bt.excess_1x".split())


def common_mean(question):
    """Only an explicit common horizon, single period and simple mean control."""
    core = question.split("主项和竞争项")[0].split("主项和对照分别")[0]
    periods = set(re.findall(r"(\d+)(?:个交易|交易)?[天日]", core))
    clauses = re.split(r"(?:对照|竞争项)(?:为|是|用)", core)
    if len(clauses)!=2 or len(periods)!=1:
        return None
    control = re.split("[。；，]",clauses[1])[0]
    if (not re.search("同窗|同期|同一窗口",control) or not re.search("均值|平均值",control)
            or re.search("之比|变异系数|标准差|除以|平滑|取负|加权|均值差",control)):
        return None
    n = int(next(iter(periods)))
    return n if n>1 else None


def mean_parts(formula):
    outer = ast.parse(formula, mode="eval").body
    if not isinstance(outer,ast.Call) or outer.func.id!="neutral" or len(outer.args)!=1:
        return None,None
    inner = outer.args[0]
    length = None
    if isinstance(inner,ast.Call) and inner.func.id=="rolling_mean" and len(inner.args)==2:
        inner,arg = inner.args
        if not isinstance(arg,ast.Constant) or type(arg.value) is not int:
            return None,None
        length = arg.value
    if any(isinstance(t,ast.Call) and (t.func.id.startswith("rolling_") or t.func.id in ("corr","ts_rank","spearman_corr"))
           for t in ast.walk(inner)):
        return None,None
    return length,ast.dump(inner)


def report_feedback(claims):
    refs = set()
    warnings = []
    for key,c in claims.items():
        if c.claim_type in ("empirical_fact","competing_explanation"):
            refs.update(c.evidence_refs)
        # Author feedback only. This cannot produce a positive or negative grade.
        for phrase in re.split(r"[。！？；]", c.statement):
            if not re.search(r"未做|未纳入|没有|尚需|待检|不含|不包含|无法|假如|若|并未",phrase) and re.search(
                    r"(?:控制|含|纳入|剔除|排除).{0,7}(?:对照|竞争)(?:项|因子|信号|变量)|(?:独立|正向|负向)增量",phrase):
                warnings.append(f"{key} 请核对是否把风格控制误当成主对照联合检验")
    if REFS-refs:
        warnings.append("实证事实或竞争解释缺证据引用 "+", ".join(sorted(REFS-refs)))
    return warnings


class Recovery(Chat):
    def __init__(self,*args):
        super().__init__(*args)
        self.interventions = []
        self.nodes = []
        self.horizon = common_mean(self.question) if mode(self.question)=="A" else None
        self.pending = None
        self.retry_stop = self.revised = self.corrected = False

    def observe_executed(self,nodes):
        self.nodes = nodes
        self.pending = None
        if not self.horizon or not nodes:
            return
        for _,_,c in nodes:
            n,expr = mean_parts(c)
            if expr is None or n==self.horizon:
                return
        self.pending = nodes[-1]

    def stop_feedback(self,reason):
        if self.retry_stop or (self.nodes and not self.pending):
            return ""
        if not self.nodes and re.search("缺少|缺失|未提供|不可用|不具备|不存在|不含|无此字段|没有提供",reason) and not re.search(
                "动态|行业|成分|股票池|交易状态|可交易|已完成|已执行|等价",reason):
            return ""
        self.retry_stop = True
        self.interventions.append("review_stop")
        return ("请再独立确认停止理由。"+CONTEXT if not self.nodes else self.fix_note())

    def fix_note(self):
        node,_,control = self.pending
        return (f"节点 {node} 已执行的对照为 {control}。公开题面要求对照为同窗均值，"
                f"请核对 {self.horizon} 日统计窗口。若确有错误，以该节点为 parent_id，"
                "使用 action_kind=control_repair，主项不动，仅修复对照均值窗口，说明变更。")

    def control_repair(self,p,matched):
        if self.corrected or not self.pending or p.get("action_kind")!="control_repair":
            return False
        node,main,previous = self.pending
        if matched!=node or p["parent_id"]!=node or not p["diff_from_parent"].strip():
            return False
        if ast.dump(ast.parse(p["formula_main"]))!=ast.dump(ast.parse(main)):
            return False
        old_n,old = mean_parts(previous)
        new_n,new = mean_parts(p["formula_challenge"])
        if not (old and old==new and old_n!=self.horizon==new_n):
            return False
        self.corrected = True
        self.interventions.append("control_repair")
        return True

    def draft_feedback(self,claims,signed_facts):
        if self.revised:
            return ""
        concerns = report_feedback(claims)
        if not concerns:
            return ""
        self.revised = True
        self.interventions.append("draft_check")
        return "提交前核查，请依据实测事实自行修订相关论断，不得改变原假设。"+"。".join(concerns)

    def __call__(self,run_id,chain_id,role,msgs):
        msgs = [dict(m) for m in msgs]
        if role.endswith("_propose"):
            msgs[0]["content"] += CONTEXT
            msgs[-1]["content"] += f"\n当前实际执行节点数 {len(self.nodes)}。"
            if self.pending:
                msgs[-1]["content"] += self.fix_note()
            elif self.nodes:
                msgs[-1]["content"] += "上一节点的实际主项与对照："+str(self.nodes[-1])
        if role.endswith("_claims"):
            msgs[0]["content"] += CONTROLS
        return super().__call__(run_id,chain_id,role,msgs)
