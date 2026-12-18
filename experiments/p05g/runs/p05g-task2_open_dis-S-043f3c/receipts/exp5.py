
def compute(d):
    import pandas as pd, numpy as np
    c = d["hfq_close"]
    r = c.pct_change()
    # 20d reversal residualized on 5d reversal? just test 60d reversal
    return -c.pct_change(60)
