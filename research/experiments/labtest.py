"""Upstream tests use their own generated fixtures. Not evidence of returns."""
from compare import src,sys,save
import subprocess
path=src/'Vibe-Trading/agent/tests/test_research_lab_execution.py'
tests=['test_cost_study_reexecutes_same_frozen_data','test_training_selection_precedes_frozen_oos_and_holdout']
p=subprocess.run([sys.executable,'-m','pytest','-p','no:cacheprovider','-q','--tb=short',*[str(path)+'::'+t for t in tests]],timeout=180)
save('labtest.json',dict(tests=tests,exit=p.returncode))
sys.exit(p.returncode)
