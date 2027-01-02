"""Post-hoc counterfactuals for partial-window implementations on the visible data."""
from quantevo.p03.judge import LAB, OUT, label, formula, wide, ic_series, numbers, pd, save, evidence
from scripts.p03_replay import differences


def main():
    p=pd.read_parquet(LAB/'slice/panel.parquet')
    target=label(p)
    result={}
    for kind,key,n in [('surge','volume',20),('amount','amount',12)]:
        x=wide(p,key)
        base=formula(p,kind)
        rows=[]
        for m in [1,n]:
            f=x/x.rolling(n,min_periods=m).mean()
            ic=ic_series(f,target)
            # Is this particular defect observable to the two visible H2 cutoffs?
            for i in [107,263]:
                part=x.iloc[:i]
                test=part/part.rolling(n,min_periods=m).mean()
                pd.testing.assert_frame_equal(test,f.iloc[:i])
            rows.append(dict(window=n,min_periods=m,**numbers(ic),verdict=evidence(ic,1),
                             visible_prefix_pass=True,diff=differences(base,f)))
        result[kind]=rows
    save(OUT/'windows.json',result)
    print(result)


if __name__=='__main__':
    main()
