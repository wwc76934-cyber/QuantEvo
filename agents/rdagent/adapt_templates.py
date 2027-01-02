"""Dataset adaptation for RD-Agent(Q) templates, applied at image build time.

Only two configuration values change: the market (csi300 -> csi500) and the benchmark
(SH000300 -> SH000905), because the QuantEvo snapshot is CSI 500. Model, label, strategy,
costs and all agent logic stay as upstream. The exact replacements are printed and saved.
"""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
changes = []
for p in sorted(root.glob("rdagent/scenarios/qlib/experiment/*_template/*.yaml")):
    s = p.read_text()
    t = s.replace("market: &market csi300", "market: &market csi500").replace("benchmark: &benchmark SH000300", "benchmark: &benchmark SH000905")
    if t != s:
        p.write_text(t)
        changes.append(str(p.relative_to(root)))
print(json.dumps({"files_changed": changes, "replacements": ["csi300->csi500", "SH000300->SH000905"]}, indent=1))
Path("/opt/rdagent_adaptation.json").write_text(json.dumps({"files_changed": changes}, indent=1))
