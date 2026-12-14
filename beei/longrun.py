"""Exploratory long-run diagnostics on a cost proxy, never structural causality."""
import numpy as np
from statsmodels.tsa.stattools import adfuller, coint
from statsmodels.tsa.vector_ar.vecm import VECM
from .ingest import validate_weeks

def diagnostics(rows):
    groups={'through_2017':lambda y:y<2018,'2018_2022':lambda y:2018<=y<=2022,
            '2023_onward':lambda y:y>=2023}
    out=[]
    for label, fn in groups.items():
        subset=[r for r in rows if fn(r['date'].year)]
        validate_weeks(subset,context=f'longrun {label}',minimum=16)
        p=np.array([r['price'] for r in subset])
        c=p-np.array([r['beei_proxy'] for r in subset])
        if any(not np.isfinite(u).all() or np.ptp(u)==0 or np.ptp(np.diff(u))==0 for u in (p,c)):
            raise ValueError(f'longrun {label}: invalid or constant series; provide variable finite observations')
        tests={n:{'level':float(adfuller(u,regression='ct',maxlag=4,autolag=None)[1]),
                  'difference':float(adfuller(np.diff(u),regression='c',maxlag=4,autolag=None)[1])}
               for n,u in [('price',p),('proxy',c)]}
        eligible=all(a['level']>=.05 and a['difference']<.05 for a in tests.values())
        stat,prob,_=coint(p,c,trend='c',maxlag=4,autolag=None)
        out.append({'regime':label,'n':len(subset),'adf_p':tests,'i1_gate':eligible,
                    'eg_stat':float(stat),'eg_p_nominal':float(prob),'vecm':None})
        if eligible and prob<.05/len(groups):
            fit=VECM(np.column_stack([p,c]), k_ar_diff=4,coint_rank=1,deterministic='ci').fit()
            out[-1]['vecm']={'alpha_price':float(fit.alpha[0,0]),'alpha_proxy':float(fit.alpha[1,0]),
                             'p_alpha_price':float(fit.pvalues_alpha[0,0]),
                             'p_alpha_proxy':float(fit.pvalues_alpha[1,0])}
    return out
