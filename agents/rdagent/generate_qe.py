"""Same as RD-Agent's factor_data_template/generate.py at 484776c, with one change:
the debug file takes the first 100 instruments that exist in 2018-2019. Upstream takes the
first 100 instruments of the full file, which fails on a point-in-time universe where many
of them have no 2018-2019 rows (KeyError observed in run rdagent-C-20261214T150852Z-1149).
"""
import qlib

qlib.init(provider_uri="~/.qlib/qlib_data/cn_data")

from qlib.data import D

instruments = D.instruments()
fields = ["$open", "$close", "$high", "$low", "$volume", "$factor"]
data = D.features(instruments, fields, freq="day").swaplevel().sort_index().loc["2008-12-29":].sort_index()

data.to_hdf("./daily_pv_all.h5", key="data")

debug = (
    D.features(instruments, fields, start_time="2018-01-01", end_time="2019-12-31", freq="day")
    .swaplevel()
    .sort_index()
)
present = set(debug.index.get_level_values("instrument"))
keep = [i for i in data.reset_index()["instrument"].unique() if i in present][:100]
debug = debug.swaplevel().loc[keep].swaplevel().sort_index()

debug.to_hdf("./daily_pv_debug.h5", key="data")
