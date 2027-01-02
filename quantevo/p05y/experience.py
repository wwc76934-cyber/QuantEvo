"""Mine typed observations. No report text, evaluator labels, live updates or executable memory."""
import hashlib
import json
import random
from collections import defaultdict
from . import OUT, PREVIOUS, ROOT
from quantevo.p05u.executor_u import FrozenResearchLessonStoreU

SOURCES = {"v":("wicks turbulence queue","absolute_moves flow filing"),
           "w":("d01 d02","v01 v02"),"x":("xd","xv")}
# Typed observation vocabulary. The combinations, frequencies and supporting groups are mined.
LABEL = dict(first="已有实算节点",duplicate="原样重提交被拒",window="仅换窗口被拒",
             negative="首次全控制相关为负",loss="一倍费用后超额为负",
             friction="加费后超额降低",different="原始与全控制相关不同",
             withheld="零节点即停止",possible="同题另一次完成了实算",
             both="两项均有数值",series="标量传到序列参数被拒")
# Advice is deliberately authored, not free-form model output.
ACTION = dict(duplicate="核对已执行节点后再提案，重复提交前说明新增信息",
              window="保持指定窗口，区分定义纠错与仅改窗口",
              loss="单独核对费后超额，不按相关性判断可交易性",
              friction="对照零倍及各档费用，区分组合换手与因子换手",
              different="分别核实原始与残差相关，不据此宣称机制贡献",
              possible="停止前区分引擎服务与真正缺失的观测字段",
              series="核对算子的序列及标量位置")
TRIGGERS = dict(first="reflect",negative="report",both="report",withheld="start")
LIMIT = dict(first="有独立新增信息时可继续",negative="不适用于正向或缺失测量",
             both="缺任一测量不可比较",withheld="真正缺数据时必须拒绝")
MANUAL = dict(first="比较下一步的变量、窗口和目的。能反驳原解释才值得追加实验。",
              negative="保留原方向，分别检查控制前后、显著性与三档费用，不倒置因子。",
              both="两个单独的相关不能替代联合控制。分别报告测量并限定推断范围。",
              withheld="先区分自动样本处理和缺失原始字段。缺少必要原始字段时拒绝代理。")


def digest(b):
    return hashlib.sha256(b).hexdigest()


def source(stage,name,arm,split):
    if split not in ("dev","val") or stage not in SOURCES or name not in SOURCES[stage][int(split=="val")].split():
        raise ValueError("outside training scope")
    if arm not in ("A0","A1","A2") or arm=="A2" and stage=="v" or arm=="A1" and stage=="x":
        raise ValueError("unexpected arm")
    # Do not load the mixed-split results file even to enumerate source paths.
    reg = json.loads((ROOT/f"experiments/p05{stage}/registration.json").read_bytes())
    rid = f"{name}_{arm}_rep0"
    folder = PREVIOUS.parent/("p05"+stage)/"paired"/reg["sha"]/rid
    raw = (folder/"trees"/(rid+"_tree.json")).read_bytes()
    tree = json.loads(raw)
    if tree["research_id"]!=rid or any(n["sample_split"]!="exploration" for n in tree["nodes"]):
        raise ValueError("untrusted source")
    events = set()
    if tree["nodes"]:
        n = tree["nodes"][0]
        m, c, b = n["main_result"], n["challenge_result"], n["backtest_result"]
        events.add("first")
        if m.get("mean_ic") is not None and c.get("mean_ic") is not None:
            events.add("both")
        if m.get("full_ic") is not None:
            if m["full_ic"] < 0:
                events.add("negative")
            if m.get("mean_ic") is not None and m["full_ic"]!=m["mean_ic"]:
                events.add("different")
        if b.get("excess_1x") is not None and b.get("excess_0x") is not None:
            if b["excess_1x"] < 0:
                events.add("loss")
            if b["excess_1x"] < b["excess_0x"]:
                events.add("friction")
    elif tree.get("stop_reason"):
        events.add("withheld")
    for a in tree["attempts"]:
        reason = a.get("rejection_reason") or ""
        if a["status"]=="rejected_novelty":
            for pattern, code in (("DUPLICATE_EXPERIMENT","duplicate"),("TRIVIAL_WINDOW_SEARCH_BLOCKED","window")):
                if reason.startswith("novelty_guard_rejected: "+pattern+":"):
                    events.add(code)
        if a["status"].startswith("rejected") and "must be a series" in reason:
            events.add("series")
    return dict(key=stage+"/"+rid,task=stage+"/"+name,split=split,sha=digest(raw),events=sorted(events))


def sources():
    records = []
    for stage,sets in SOURCES.items():
        for split,names in zip(("dev","val"),sets):
            for name in names.split():
                batch = [source(stage,name,arm,split) for arm in
                         {"v":["A0","A1"],"w":["A0","A1","A2"],"x":["A0","A2"]}[stage]]
                if any("first" in r["events"] for r in batch):
                    for r in batch:
                        if "withheld" in r["events"]:
                            r["events"].append("possible")
                records.extend(batch)
    return records


def mine(records):
    # One vote per question. Denominators retain counterexamples, including different arms.
    votes = defaultdict(set)
    for r in records:
        events = set(r["events"])
        if events-set(LABEL) or r["split"] not in ("dev","val"):
            raise ValueError("unknown input")
        for trigger in events & TRIGGERS.keys():
            for effect in (events & ACTION.keys())|{"all"}:
                votes[trigger,effect,r["split"]].add(r["task"])
    rules = []
    for trigger in sorted(TRIGGERS):
        for effect in sorted(ACTION):
            if not votes[trigger,effect,"dev"]:
                continue
            if (trigger=="withheld")!=(effect=="possible"):
                continue
            if (trigger=="first")!=(effect in ("duplicate","window","series")):
                continue
            # A negative sign by itself cannot serve as an action or target.
            seen = {s:sorted(votes[trigger,effect,s]) for s in ("dev","val")}
            misses = {s:sorted(votes[trigger,"all",s]-set(seen[s])) for s in ("dev","val")}
            sizes = {s:len(seen[s])+len(misses[s]) for s in seen}
            status = "candidate"
            if len(seen["dev"])>=2 and sizes["val"]>=2:
                status = "active" if len(seen["val"])>=2 and len(seen["val"])*2>=sizes["val"] else "downweighted"
            rules.append(dict(lesson_id=trigger+"."+effect,lesson_type="recovery",task_category="research",
               trigger=trigger,effect=effect,stage=TRIGGERS[trigger],support=seen,exceptions=misses,
               confidence=round(len(seen["dev"])/sizes["dev"],4),version=1,status=status,
               kind="observed_association",limit=LIMIT[trigger],action=ACTION[effect]))
    return sorted(rules,key=lambda r:(-r["confidence"],r["lesson_id"]))


def build():
    rows = sources()
    return dict(version=1,sources=rows,rules=mine(rows))


def snapshot(book, retired=()):
    if book["version"]!=1 or book["rules"]!=mine(book["sources"]):
        raise ValueError("memory provenance drift")
    active = [r for r in book["rules"] if r["status"]=="active" and r["lesson_id"] not in retired]
    return FrozenResearchLessonStoreU(active)


def extract(book, send):
    """Induce pre-freeze candidates from anonymized dev events. Never reuse generated prose."""
    from quantevo.p05x.review import strict
    from quantevo.p05x.runner import u
    questions = defaultdict(list)
    for row in book["sources"]:
        if row["split"]=="dev":
            questions[row["task"]].append(row["events"])
    data = dict(observations=list(questions.values()),events=LABEL,
                conditions=list(TRIGGERS),effects=list(ACTION))
    prompt = ("从历史研究中提炼可迁移的操作提醒。各组为独立问题，内部为不同尝试。"
              "仅返回 JSON，结构为 {\"links\":[{\"when\":\"条件代码\",\"risk\":\"结果代码\"}]}。"
              "从 conditions 和 effects 各取一项形成关联。找出跨至少两组重复的关联，含执行后的工具错误"
              "和测量后的报告风险。first 对应后续工具错误，both 或 negative 对应统计或费用现象。"
              "不推断因果，不给公式，最多八条。")
    response,cost = send("induce","induce","experience_induction",[
        dict(role="system",content=prompt),dict(role="user",content=json.dumps(data,ensure_ascii=False))])
    obj = strict(response["content"])
    if not isinstance(obj,dict) or set(obj)!={"links"} or not isinstance(obj["links"],list) or len(obj["links"])>8:
        raise ValueError("extraction schema")
    proposals, accepted = [],[]
    rules = {r["lesson_id"]:r for r in book["rules"]}
    for item in obj["links"]:
        if (not isinstance(item,dict) or set(item)!={"when","risk"} or
                not all(type(x) is str for x in item.values()) or
                item["when"] not in TRIGGERS or item["risk"] not in ACTION):
            raise ValueError("invalid memory symbol")
        k = item["when"]+"."+item["risk"]
        proposals.append(k)
        if k in rules and rules[k]["status"]=="active" and k not in accepted:
            accepted.append(k)
    return dict(proposed=proposals,accepted=sorted(accepted),input_sha=u.canonical_hash(data),cost=cost)


def retrieve(store, events, stage, arm, key):
    pool = store.retrieve(action="retrieve_recovery_lessons",k=len(store._lessons))
    hits = [r for r in pool if r["trigger"] in events and r["stage"]==stage]
    hits.sort(key=lambda r:(r["trigger"]!="negative",-r["confidence"],r["lesson_id"]))
    if not hits or arm not in ("Y3","Y4","Y5"):
        return "",None
    ref = hits[0]
    def render(rule):
        t,e = rule["trigger"],rule["effect"]
        return f"历史观察：{LABEL[t]}时曾见{LABEL[e]}。建议{ACTION[e]}。限制：{LIMIT[t]}。"
    note = render(ref)
    selected = ref["lesson_id"]
    if arm=="Y4":
        pool = [r for r in pool if r["stage"]!=stage and r["trigger"] not in events]
        if pool:
            chosen = random.Random(key).choice(pool)
            note,selected = render(chosen),chosen["lesson_id"]
        else:
            note,selected = "整理归档时保持标题简明，图表说明应清楚。","placebo"
    if arm=="Y5":
        note,selected = MANUAL[ref["trigger"]],"manual."+ref["trigger"]
    if len(note)>96:
        raise ValueError("context budget")
    note = note.ljust(96)
    return note,dict(stage=stage,retrieved=[r["lesson_id"] for r in hits],selected=selected,
                     reason=sorted(events),chars=len(note),injection=note.strip())


if __name__=="__main__":
    book = build()
    snapshot(book)
    (OUT/"memory.json").write_bytes((json.dumps(book,ensure_ascii=False,indent=2)+"\n").encode())
    for r in book["rules"]:
        print(r["lesson_id"],r["status"],[len(v) for v in r["support"].values()])
