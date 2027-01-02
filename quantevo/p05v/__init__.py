"""P05-V. Research delivery, no evolution."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
LAB = Path(os.environ.get("QUANTEVO_LAB", ROOT.parent / "QuantEvo/.lab")) / "p05v"
OUT = ROOT / "experiments/p05v"
