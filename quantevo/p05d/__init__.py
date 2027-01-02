"""P05-D development only. Do not import or mount custody assets."""
from quantevo.p04 import ROOT, LAB_ROOT, read, save, digest, AGENTS_H0
from quantevo.p05a.bindings import fingerprint
OUT=ROOT/'experiments/p05d'
OLD=ROOT/'experiments/p05c'
LAB=LAB_ROOT/'p05d'
REF=ROOT/'agents/p05d/reference'
R1=ROOT/'agents/p05c/r1_shadow'
BASE='d72712d6bf4f6cc58e8ede9b87d1b36fcdea7703'
SHADOW='276789332ec1dcb6d7dfb49133617de9abbb8c17990fa98486e7977e1e2c9136'
