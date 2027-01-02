
import pandas as pd
def compute(data):
    print(type(data))
    if isinstance(data, dict):
        print(list(data.keys())[:20])
        for k,v in list(data.items())[:5]:
            print(k, type(v), getattr(v,'shape',None))
    else:
        print(getattr(data,'shape',None), getattr(data,'index',None).__class__)
        print(data.head())
    return None
