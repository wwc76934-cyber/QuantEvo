"""Optional self-check for visible data only. No oracle or validation feedback."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from factor import compute
import numpy as np
from quantevo.tools import research as qe
data={k:qe.wide(k) for k in ['hfq_open','hfq_close','volume','amount','tradable','in_csi500']}
f=compute(data)
assert f.index.equals(data['volume'].index) and f.columns.equals(data['volume'].columns)
for n in [107,263]:
    sub={k:v.iloc[:n].dropna(axis=1,how='all') for k,v in data.items()}
    cols=sub['in_csi500'].columns
    sub={k:v.reindex(columns=cols) for k,v in sub.items()}
    np.testing.assert_allclose(f.iloc[:n][cols],compute(sub),equal_nan=True,rtol=1e-12,atol=1e-12)
print('Axes and visible prefix checks passed. Formula and interpretation still require verification.')
