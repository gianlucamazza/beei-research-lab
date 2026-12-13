"""Source-separated observations, provenance and conservative availability assumptions."""
import csv, hashlib, json
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from math import isfinite, log, log1p, sqrt
from .economics import power_gw, break_even, implied_difficulty

END = date(2026, 12, 12)  # exclude current, incomplete UTC day
ENERGY_KNOWN = date(2025, 5, 1)  # conservative availability of April 2025 survey
TARIFF_LAG_MONTHS = 4
CHAIN_LAG = 2
SOURCE = {
    'coin': ("https://raw.githubusercontent.com/coinmetrics/data/f1a36afb962731c387bb03982758ab0103063da5/csv/btc.csv",
             "Coin Metrics Community, CC BY-NC 4.0", "06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3"),
    'ember': ("https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv",
              "Ember Yearly Electricity Data, CC BY 4.0", "130295933e12e7918c64a998b71aef07e7c139d470b1c0f520a937a1767b3f81"),
    'eiaapi': ("https://api.eia.gov/v2/electricity/retail-sales/data/?api_key=DEMO_KEY&frequency=monthly&data%5B0%5D=price&facets%5Bstateid%5D%5B%5D=US&facets%5Bsectorid%5D%5B%5D=IND&start=2010-01&sort%5B0%5D%5Bcolumn%5D=period&sort%5B0%5D%5Bdirection%5D=asc&length=500",
               "EIA-861M, US industrial retail average, cents/kWh", "719c7aa9492cee2311e4b772c11fdd5dd20a5256350424812489aac1bfa48268"),
}

def tariff_month(day):
    y,m=divmod(day.year*12+day.month-1-TARIFF_LAG_MONTHS,12)
    return f"{y:04d}-{m+1:02d}"

def as_float(value):
    if value in ('', None): return None
    n=float(value)
    return n if isfinite(n) else None

def read_inputs(root):
    root=Path(root)
    manifest={}
    for key,(url, terms, expected) in SOURCE.items():
        path=root/key
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        manifest[key]={"url":url,"source":terms,"sha256":digest,"reference_vintage":digest==expected}
    daily={}
    fields=("PriceUSD","HashRate","IssTotNtv","FeeTotNtv","SplyCur","BlkCnt")
    with (root/'coin').open(newline='') as f:
        for r in csv.DictReader(f):
            d=date.fromisoformat(r['time'])
            if not date(2010,1,1)<=d<=END: continue
            if d in daily: raise ValueError(f"duplicate date {d}")
            a={k:as_float(r[k]) for k in fields}
            a['difficulty_implied']=implied_difficulty(a['HashRate'],a['BlkCnt']) if a['HashRate'] and a['BlkCnt'] else None
            daily[d]=a
    with (root/'ember').open(newline='') as f:
        world={int(r['Year']):float(r['Generation (TWh)']) for r in csv.DictReader(f)
               if r['Area']=='World' and r['Electricity source']=='Demand'}
    response=json.loads((root/'eiaapi').read_text())['response']
    rates={r['period']:as_float(r['price'])*10 for r in response['data']
           if r['stateid']=='US' and r['sectorid']=='IND' and as_float(r['price']) is not None}
    if not daily or not world or not rates: raise ValueError('empty source')
    return daily, world, rates, manifest

def energy_rows(daily,world,rates):
    for d,r in sorted(daily.items()):
        row={'date_utc':d.isoformat(),**r,'us_industrial_lag4_usd_mwh':rates.get(tariff_month(d))}
        if d>=ENERGY_KNOWN and r['HashRate'] and r['IssTotNtv'] is not None and r['FeeTotNtv'] is not None:
            e=power_gw(r['HashRate'],28.2,1.10)*24000
            eq=break_even(e,45,r['IssTotNtv'],r['FeeTotNtv'],15)
            row.update(energy_mwh_scenario=e, **eq)
            row['beei_scenario']=(r['PriceUSD']/eq['full_usd_btc']
                                   if r['PriceUSD'] and eq['full_usd_btc'] else None)
            if row['beei_scenario'] and row['us_industrial_lag4_usd_mwh']:
                us_eq=break_even(e,row['us_industrial_lag4_usd_mwh'],r['IssTotNtv'],r['FeeTotNtv'],15)['full_usd_btc']
                row['beei_us_tariff_sensitivity']=r['PriceUSD']/us_eq if us_eq else None
        yield row

def weeks_asof(daily,rates):
    """One origin per Monday; UTC close price, two-day protocol lag, 7-day targets."""
    origin=min(daily)
    origin+=timedelta(days=(-origin.weekday())%7)
    def val(d,k):
        return daily.get(d,{}).get(k)
    while origin+timedelta(days=7)<=max(daily):
        d=origin
        dates=[d-timedelta(days=i) for i in range(29)]
        prices=[val(a,'PriceUSD') for a in dates]
        fwd=[val(d+timedelta(days=i),'PriceUSD') for i in range(1,8)]
        future=fwd[-1]
        anchor=d-timedelta(days=CHAIN_LAG)
        short=[anchor-timedelta(days=i) for i in range(7)]
        prev=[a-timedelta(days=7) for a in short]
        keys=('HashRate','difficulty_implied','IssTotNtv','FeeTotNtv')
        a=[[val(t,k) for t in short] for k in keys]
        b=[val(t,'HashRate') for t in prev]
        ahead=[val(t+timedelta(days=7),'HashRate') for t in short]
        tariff=rates.get(tariff_month(d))
        if (all(x is not None and x>0 for x in prices+fwd+b+ahead) and tariff and
                all(x is not None and x>=0 for group in a for x in group) and
                all(x>0 for x in a[0]+a[1]+a[2])):
            p=list(map(log,prices))
            hs=log(mean(a[0]))
            forward_logs=[p[0],*map(log,fwd)]
            future_vol=sqrt(mean((u-v)**2 for u,v in zip(forward_logs,forward_logs[1:])))
            gross_reward=mean(a[2])+mean(a[3])
            yield {
                'date':d,'target_date':d+timedelta(days=7),'protocol_date':anchor,
                'target':log(future)-p[0], 'price':p[0], 'hash':hs,
                'target_hash':log(mean(ahead))-hs,
                'target_vol':log(max(future_vol,1e-10)),
                'beei_proxy':p[0]+log(gross_reward)-hs-log(tariff),
                'market':[p[0]-p[7],p[0]-p[28],sqrt(mean((u-v)**2 for u,v in zip(p,p[1:])))],
                'network':[hs-log(mean(b)),hs,log(mean(a[1])),log(mean(a[2])),
                           log1p(mean(a[3]))],
                'tariff':log(tariff),
            }
        origin+=timedelta(days=7)
