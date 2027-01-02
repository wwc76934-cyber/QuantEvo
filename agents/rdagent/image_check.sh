#!/bin/bash
# Quick check of the RD-Agent image: shim, template adaptation, Qlib provider, package version.
conda env list
conda run -n rdagent4qlib --no-capture-output env | grep '^PATH='
cat /opt/rdagent_adaptation.json
python - <<'E'
import qlib
qlib.init(provider_uri="~/.qlib/qlib_data/cn_data", region="cn", logging_level=40)
from qlib.data import D
print("csi500 members on 2020-01-02:", len(D.list_instruments(D.instruments("csi500"), start_time="2020-01-02", end_time="2020-01-02")))
E
pip show rdagent | head -2
grep -n "market: &market\|benchmark: &benchmark" /opt/RD-Agent/rdagent/scenarios/qlib/experiment/factor_template/conf_baseline.yaml
