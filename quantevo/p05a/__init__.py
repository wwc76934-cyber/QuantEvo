"""P05-A. Control plane only. Never import rollout or candidate artifacts."""
from quantevo.p04 import ROOT, LAB_ROOT, read, digest, save, AGENTS_H0
OUT=ROOT/'experiments/p05a'
LAB=LAB_ROOT/'p05a'
PARENT='e03e4c76ee3f82a55dad2954c971de73d076cc56'
PANEL=LAB_ROOT/'p04d/panel_long_2009_2025.parquet'
