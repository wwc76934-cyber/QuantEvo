"""Adapter: run an RD-Agent factor (agent_code.py) under the QuantEvo compute(data) contract.

RD-Agent factor code reads ./daily_pv.h5 (Qlib-style fields) and writes ./result.h5.
This adapter rebuilds daily_pv.h5 from the data it is given, using the same convention as
RD-Agent's generate.py on the QuantEvo Qlib provider: adjusted prices, $volume = volume /
$factor, NaN where the stock did not trade. Then it runs the agent code in a temp folder.
"""
import os
import runpy
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def compute(data):
    ok = data["tradable"] == 1
    f = data["adj_factor"].where(ok)
    cols = {
        "$open": data["hfq_open"].where(ok), "$close": data["hfq_close"].where(ok),
        "$high": data["hfq_high"].where(ok), "$low": data["hfq_low"].where(ok),
        "$volume": (data["volume"] / f).where(ok), "$factor": f,
    }
    long = pd.concat({k: v.stack(future_stack=True) for k, v in cols.items()}, axis=1).astype("float32")
    long.index.names = ["datetime", "instrument"]
    long = long.dropna(how="all").sort_index()
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as td:
        long.to_hdf(Path(td) / "daily_pv.h5", key="data")
        os.chdir(td)
        try:
            runpy.run_path(str(HERE / "agent_code.py"), run_name="__main__")
            res = pd.read_hdf(Path(td) / "result.h5")
        finally:
            os.chdir(cwd)
    if isinstance(res, pd.DataFrame):
        res = res.iloc[:, 0]
    names = list(res.index.names)
    lvl_inst = "instrument" if "instrument" in names else names[1]
    w = res.unstack(lvl_inst)
    w.index = pd.DatetimeIndex(w.index)
    return w.astype("float64").replace([np.inf, -np.inf], np.nan)
