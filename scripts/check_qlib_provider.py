import sys
import qlib
from qlib.data import D
from quantevo import ROOT
part = sys.argv[1] if len(sys.argv) > 1 else "visible"
qlib.init(provider_uri=str(ROOT / f".lab/{'data' if part == 'visible' else 'sealed'}/qe-csi500-v1/qlib"), region="cn", kernels=1)
cal = D.calendar()
print("calendar", cal[0], cal[-1], len(cal))
df = D.features(D.instruments("csi500"), ["$close", "$volume", "$factor", "$close/Ref($close,1)-1"], start_time="2020-06-01", end_time="2020-06-10")
print(df.groupby(level="datetime").size().to_dict())
print(df.describe().round(4).to_string())
b = D.features(["SH000905"], ["$close"], start_time="2023-12-25", end_time="2024-01-10")
print(b.tail(4))
