"""Open deterministic studies. No model or unseen agent scores."""
import json
from . import LAB, ROOT, OUT
from quantevo.p05q.holdout import CandidateLock
from quantevo.p05t.evaluator_t import UnifiedEvaluatorT
from quantevo.p05u import canonical_hash
from quantevo.p05u.runner_u import _panel_digest

CASES = [
    ("沉寂后的流动性补偿", "成交额近期相对过去一个月萎缩，是否预示随后补偿？以同期成交股数萎缩为竞争解释。",
     "相对缩量越强，后续收益越高。若股数同样有效，金额特有机制缺乏证据。",
     "-rolling_mean(amount,5)/rolling_mean(amount,22)", "-rolling_mean(volume,5)/rolling_mean(volume,22)"),
    ("日内承接与隔夜跳空", "近十二天日内收益相对隔夜收益的优势能否预测接下来一周收益？与单纯日内强势比较。",
     "日内强于隔夜意味着持续买盘，单独日内收益可能已解释主要变化。",
     "rolling_mean(hfq_close/hfq_open - hfq_open/lag(hfq_close,1),12)",
     "rolling_mean(hfq_close/hfq_open-1,12)"),
    ("换手稳定与振幅稳定", "低换手变异系数是否预示更高收益？用近十五天日内相对振幅的稳定性检验共同风险解释。",
     "交易参与稳定意味着较低的抛售压力。振幅标准差低也可能反映同一风险。",
     "-rolling_std(turn,15)/rolling_mean(turn,15)", "-rolling_std((hfq_high-hfq_low)/hfq_open,15)"),
]


def study_plan():
    return dict(cases=CASES, data=_panel_digest(), outer="neutral", direction=1,
                rule="no selection, T six gates plus countertest, compare signed IC descriptively",
                stages=["exploration", "validation", "sealed_holdout"], min_names=40)


def main():
    plan = study_plan()
    sha = canonical_hash(plan)
    home = LAB / "open" / sha
    home.mkdir(parents=True, exist_ok=True)
    assert json.loads((OUT / "open_plan.json").read_bytes())["sha"] == sha
    engine = UnifiedEvaluatorT(vault_dir=home, repo_root=ROOT)
    for i, (_, question, hypothesis, a, b) in enumerate(CASES, 1):
        pair = dict(question=question, hypothesis=hypothesis, main_expr=f"neutral({a})", challenge_expr=f"neutral({b})")
        for split in plan["stages"]:
            rid = f"case{i}"
            print(rid, split, flush=True)
            if split == "sealed_holdout":
                if not (home / f"{rid}_sealed.json").exists():
                    lock = CandidateLock.create(research_id=rid, selected_experiment_id=rid, **pair,
                        selection_rationale="fixed before computation", total_exploration_trials=1)
                    engine.open_sealed_holdout_once(lock, candidate_id=rid, harness_spec_sha256=sha,
                                                    protocol_sha256=sha)
            else:
                path = home / f"{rid}_{split}.json"
                if not path.exists():
                    r = engine.evaluate_on_split(split_name=split, full_universe_oracle=True, **pair)
                    path.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
