"""Offline reconstruction of a J submission, with no private Pi trace or cloud."""
import sys
from quantevo.p05i.case import reproduce
from . import LAB,OUT,TASKS
from .facts import add_periods
from .replicate import reference

if __name__=='__main__':
    for task in sys.argv[1:]:
        reproduce(task,lab=LAB,out=OUT,tasks=TASKS,reconstruct=reference,append_periods=add_periods)
