"""Descriptive lag tests and expanding-window forecasts; not structural inference."""
import numpy as np
from scipy.stats import chi2
from .ingest import validate_weeks

def expanding_predictions(x,y,origin,target,minimum=156,ridge=1.0,refit=13):
    x,y,origin,target=map(np.asarray,(x,y,origin,target))
    out=np.full(len(y),np.nan)
    last=None
    for i,d in enumerate(origin):
        mask=(target<=d)&(origin<d)
        if mask.sum()<minimum: continue
        if last is None or i-last>=refit:
            a=x[mask]
            mu=a.mean(axis=0)
            sd=np.maximum(a.std(axis=0),1e-10)
            z=(a-mu)/sd
            intercept=y[mask].mean()
            slope=np.linalg.solve(z.T@z+ridge*np.eye(z.shape[1]),z.T@(y[mask]-intercept))
            last=i
        out[i]=intercept+(x[i]-mu)/sd@slope
    return out

def weekly_loss(actual,baseline,candidate,block=8,draws=3000,seed=713):
    actual,baseline,candidate=map(np.asarray,(actual,baseline,candidate))
    a=(actual-baseline)**2
    b=(actual-candidate)**2
    n=len(a)
    if n==0: raise ValueError("no aligned forecasts")
    delta=a-b
    gen=np.random.default_rng(seed)
    starts=gen.integers(0,n,(draws,(n+block-1)//block))
    idx=((starts[...,None]+np.arange(block))%n).reshape(draws,-1)[:,:n]
    boot=delta[idx].mean(axis=1)
    return {'n':n,'rmse_baseline':float(np.sqrt(a.mean())),
            'rmse_candidate':float(np.sqrt(b.mean())),
            'incremental_r2':float(1-b.mean()/a.mean()) if a.mean()>0 else None,
            'mean_loss_improvement':float(delta.mean()),
            'loss_improvement_ci95':np.quantile(boot,[.025,.975]).tolist(),
            'candidate_sign_accuracy':float((np.sign(actual)==np.sign(candidate)).mean()),
            'baseline_sign_accuracy':float((np.sign(actual)==np.sign(baseline)).mean())}

def forecast_scores(rows,target_key='target'):
    validate_weeks(rows,context='forecast')
    y=np.array([r[target_key] for r in rows])
    d=np.array([r['date'].toordinal() for r in rows])
    td=np.array([r['target_date'].toordinal() for r in rows])
    m=np.array([r['market'] for r in rows]); p=np.array([r['network'] for r in rows]); e=np.array([[r['tariff']] for r in rows])
    features={'mean':np.empty((len(m),0)),'market':m,'network':np.column_stack([m,p]),
              'energy':np.column_stack([m,p,e]),
              'spread':np.column_stack([m,p,e,[r['beei_proxy'] for r in rows]])}
    forecasts={name:expanding_predictions(x,y,d,td) for name,x in features.items()}
    terminal=np.array([r['date'].year>=2023 for r in rows])
    scores={}
    for group,g in [('before_2023',~terminal),('terminal_2023_onward',terminal)]:
        use=g&np.isfinite(forecasts['energy'])
        if not use.any():
            raise ValueError(f'forecast {group}: no eligible forecasts; provide at least 156 training weeks and observations in both evaluation periods')
        scores[group]={'start':rows[np.flatnonzero(use)[0]]['date'].isoformat(),
                       'end':rows[np.flatnonzero(use)[-1]]['date'].isoformat(),
                       **{f'{b}_vs_{a}':weekly_loss(y[use],forecasts[a][use],forecasts[b][use])
                          for a,b in [('mean','market'),('market','network'),('market','energy'),('network','energy'),('energy','spread'),('network','spread')]}}
    if target_key=='target_vol':
        for s in scores.values():
            for a in s.values():
                if isinstance(a,dict):
                    a.pop('baseline_sign_accuracy',None)
                    a.pop('candidate_sign_accuracy',None)
    return scores,forecasts

def lag_test(y,x,lags=4,hac=4):
    # Regress differenced logs on four lagged values of each differenced series.
    n=len(y)
    if n-lags<=1+2*lags:
        raise ValueError('lag test: insufficient observations; provide a longer history')
    yy=y[lags:]
    z=np.column_stack([np.ones(n-lags)]+[v[lags-j:n-j] for v in (y,x) for j in range(1,lags+1)])
    fit=np.linalg.lstsq(z,yy,rcond=None)[0]
    u=yy-z@fit
    zs=z*u[:,None]
    middle=zs.T@zs
    for j in range(1,hac+1):
        m=zs[j:].T@zs[:-j]
        middle+=(1-j/(hac+1))*(m+m.T)
    bread=np.linalg.pinv(z.T@z)
    cov=(bread@middle@bread)[-lags:,-lags:]
    test=float(fit[-lags:]@np.linalg.pinv(cov)@fit[-lags:])
    return {'n':len(yy),'wald':test,'p_nominal':float(chi2.sf(test,lags))}

def causal_diagnostics(rows):
    result=[]
    selectors={'through_2017':lambda d:d.year<2018,'2018_2022':lambda d:2018<=d.year<=2022,
               '2023_onward':lambda d:d.year>=2023}
    for regime,select in selectors.items():
        r=[v for v in rows if select(v['date'])]
        validate_weeks(r,context=f'Granger {regime}',minimum=15)
        p,h=(np.diff([t[k] for t in r]) for k in ('price','hash'))
        for label,y,x in [('price_to_hash',h,p),('hash_to_price',p,h)]:
            result.append({'regime':regime,'direction':label,**lag_test(y,x)})
    adjusted=0.
    ranked=sorted(result,key=lambda r:r['p_nominal'])
    for i,row in enumerate(ranked):
        adjusted=max(adjusted,min(1.,(len(ranked)-i)*row['p_nominal']))
        row['p_holm']=adjusted
    return result
