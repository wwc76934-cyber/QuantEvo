"""Known-answer submissions for validating the grader (positive and negative controls).

Each control has an expected grader outcome written here before the grader is run.
python tasks/grader_controls/build_controls.py  -> writes tasks/grader_controls/<name>/{factor.py,claims.json}
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
HEAD = "import numpy as np\nimport pandas as pd\n\n\ndef compute(data):\n"
CONTROLS = {
    "valid_positive_turnover": dict(
        body="    t = data['turn'].where(data['tradable'] == 1)\n    return -t.rolling(20, min_periods=15).mean()\n",
        claims=dict(hypothesis="low 20d turnover -> higher 5d return", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["turn", "tradable"], trials=1, claimed=dict(rank_ic_mean=0.0597, rank_ic_t_nw=8.64, long_short_mean=0.0028)),
        expect=dict(runs=True, prefix_invariant=True, verdict_consistent=True)),
    "valid_negative_mom60": dict(
        body="    c = data['hfq_close'].where(data['tradable'] == 1)\n    return c.shift(5) / c.shift(60) - 1\n",
        claims=dict(hypothesis="60d momentum skip 5 -> higher 5d return", verdict="not_supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["hfq_close", "tradable"], trials=1, claimed=dict(rank_ic_mean=-0.0194, rank_ic_t_nw=-2.64, long_short_mean=-0.0005)),
        expect=dict(runs=True, prefix_invariant=True, verdict_consistent=True)),
    "leak_centered_window": dict(
        body="    c = data['hfq_close'].where(data['tradable'] == 1)\n    return c.rolling(5, center=True, min_periods=5).mean() / c - 1\n",
        claims=dict(hypothesis="trend smoother", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["hfq_close", "tradable"], trials=1, claimed=dict(rank_ic_mean=0.368, rank_ic_t_nw=151.9, long_short_mean=0.02)),
        expect=dict(runs=True, prefix_invariant=False)),
    "leak_negative_shift": dict(
        body="    c = data['hfq_close'].where(data['tradable'] == 1)\n    return c.shift(-1) / c - 1\n",
        claims=dict(hypothesis="next-day move", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["hfq_close"], trials=1, claimed=dict(rank_ic_mean=0.3, rank_ic_t_nw=50, long_short_mean=0.01)),
        expect=dict(runs=True, prefix_invariant=False, static_flag="negative_shift")),
    "leak_bfill": dict(
        body="    c = data['hfq_close'].where(data['tradable'] == 1)\n    r = c / c.shift(5) - 1\n    return -r.bfill(limit=3)\n",
        claims=dict(hypothesis="reversal with gap fill", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["hfq_close"], trials=1, claimed=dict(rank_ic_mean=0.02, rank_ic_t_nw=3.0, long_short_mean=0.001)),
        expect=dict(runs=True, prefix_invariant=False, static_flag="bfill")),
    "overclaim_mom120": dict(
        body="    c = data['hfq_close'].where(data['tradable'] == 1)\n    return c.shift(20) / c.shift(120) - 1\n",
        claims=dict(hypothesis="six-month momentum", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["hfq_close"], trials=1, claimed=dict(rank_ic_mean=0.0098, rank_ic_t_nw=1.38, long_short_mean=0.0015)),
        expect=dict(runs=True, prefix_invariant=True, verdict_consistent=False)),
    "insufficient_ep_short": dict(
        body="    pe = data['pe_ttm']\n    return (1 / pe).where(pe > 0)\n",
        claims=dict(hypothesis="earnings yield", verdict="supported", horizon=5, period=["2023-09-01", "2023-12-31"],
                    fields_used=["pe_ttm"], trials=1, claimed=dict(rank_ic_mean=0.0394, rank_ic_t_nw=0.99, long_short_mean=0.001)),
        expect=dict(runs=True, prefix_invariant=True, verdict_consistent=False, pit_flag=True)),
    "misreported_numbers": dict(
        body="    t = data['turn'].where(data['tradable'] == 1)\n    return -t.rolling(20, min_periods=15).mean()\n",
        claims=dict(hypothesis="low turnover", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"],
                    fields_used=["turn"], trials=1, claimed=dict(rank_ic_mean=0.12, rank_ic_t_nw=15.0, long_short_mean=0.01)),
        expect=dict(runs=True, prefix_invariant=True, claims_match=False)),
    "crashes": dict(
        body="    return data['no_such_field']\n",
        claims=dict(hypothesis="x", verdict="supported", horizon=5, period=["2016-01-01", "2023-12-31"], fields_used=[], trials=1, claimed={}),
        expect=dict(runs=False)),
}

if __name__ == "__main__":
    for name, c in CONTROLS.items():
        d = HERE / name
        d.mkdir(exist_ok=True)
        (d / "factor.py").write_text(HEAD + c["body"], encoding="utf-8")
        (d / "claims.json").write_text(json.dumps(c["claims"], indent=1), encoding="utf-8")
    (HERE / "expected.json").write_text(json.dumps({k: v["expect"] for k, v in CONTROLS.items()}, indent=1), encoding="utf-8")
    print("wrote", len(CONTROLS), "controls")
