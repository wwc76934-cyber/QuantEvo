"""P05-X. Independent acceptance namespace, reusing the Q-W research engine."""
from quantevo.p05w import LAB as W_LAB, ROOT

LAB = W_LAB.parent / "p05x"
OUT = ROOT / "experiments/p05x"
