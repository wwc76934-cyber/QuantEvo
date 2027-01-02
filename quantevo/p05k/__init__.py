"""P05-K. A separate namespace for all studies and tickets."""
from quantevo.p05i import ROOT,PANEL,LAB as PREV,OUT as OLD,read,save,digest,fingerprint
LAB=PREV.parent/'p05k'
OUT=OLD.parent/'p05k'
RUNS=LAB/'runs'
CAP=20
DB=LAB/'ledger/shared.sqlite3'
