"""P05-I. Isolate experimental artifacts and accounting from P05-H."""
from quantevo.p05h import LAB as HLAB, OUT as HOUT, ROOT, PANEL, digest, read, save, fingerprint
LAB=HLAB.parent/'p05i'
OUT=HOUT.parent/'p05i'
RUNS=LAB/'runs'
CAP_MICRO=11_110_000
