"""Local-only P05-E. No provider credentials."""
from quantevo.p05a import ROOT, LAB_ROOT, PANEL, read, save, digest
from quantevo.p05a.bindings import fingerprint

LAB = LAB_ROOT / 'p05e'
OUT = ROOT / 'experiments/p05e'
D0 = ROOT / 'agents/p05d/reference'
PLAN = read(ROOT/'configs/p05e.json')
