"""Separate recent hashrate release from slower historical market snapshots."""
import json
from math import isfinite
from datetime import datetime, timezone, timedelta
from statistics import mean
from .economics import power_gw
from .ingest import END
from .provenance import read_snapshot, source_data

RECENT_VINTAGE={'id':'recent-calibration','separate_from':'pilot-1-historical','mutable_sources':True,
                'note':'Le calibrazioni recenti dell’hashrate provengono da endpoint mobili, sono una vintage distinta dalle ricevute storiche pilot-1 e non le riproducono né modificano.'}

RECENT_SOURCES={
 'mempool':('https://mempool.space/api/v1/mining/hashrate/1y',
            '6dfc77708c589ce49ea285f4d5b0328dc1ade0e283cffe01e954bd7f54f163cd'),
 'blockchain':('https://api.blockchain.info/charts/hash-rate?timespan=1year&format=json',
               'c07917b1829c0c52c8979a4c68c4fbdb5537a2da9a4ac31370bf6b3a8f8d5ae9'),
}
def recent(root,world, *, accept_revision=False):
    series={}
    manifests={}
    for name,(url,expected) in RECENT_SOURCES.items():
        raw,meta=read_snapshot(root,name,expected,accept_revision=accept_revision)
        manifests[name]={'url':url,**meta}
        with source_data(name):
            obj=json.loads(raw)
            if name=='mempool':
                values=[(r['timestamp'],float(r['avgHashrate'])/1e12) for r in obj['hashrates']]
            else:
                if obj['period']!='day' or obj['unit']!='Hash Rate TH/s': raise ValueError('chart unit changed')
                values=[(r['x'],float(r['y'])) for r in obj['values']]
            if not values: raise ValueError('empty current hash series')
            if any(not isfinite(h) or h<=0 for _,h in values):
                raise ValueError('hashrate must be finite and positive')
            dated={datetime.fromtimestamp(t,timezone.utc).date():h for t,h in values}
            if len(dated)!=len(values):raise ValueError('duplicate current hash date')
            series[name]=dated
    def window(name, end):
        dates=[end-timedelta(days=i) for i in range(30)]
        if any(d not in series[name] for d in dates):raise ValueError(f'{name}: missing current hash date; provide 30 consecutive days ending {end}')
        return mean(series[name][d] for d in dates)
    end=min(END,max(series['mempool']))
    common=min(end,max(series['blockchain']))
    primary=window('mempool',end)
    old=window('mempool',common)
    alt=window('blockchain',common)
    g=world.get(2025)
    if g is None or not isfinite(g) or g<=0:
        raise ValueError('ember: missing positive 2025 World Demand; restore a complete snapshot')
    factors={'low':(20,1.05),'illustrative_2024_asic':(28.2,1.10),'high':(35,1.20)}
    sensitivity={}
    for k,(eta,pue) in factors.items():
        gw=power_gw(primary,eta,pue)
        twh=gw*8760/1000
        sensitivity[k]={'joules_per_th':eta,'pue':pue,'gw':gw,'annualized_twh':twh,
                        'pct_of_2025_world_gross_demand':100*twh/g}
    return {'latest_complete_end':end.isoformat(),'hashrate_eh_s_30d':primary/1e6,
            'common_window_end':common.isoformat(),'mempool_common_eh_s':old/1e6,
            'blockchain_common_eh_s':alt/1e6,
            'world_2025_gross_demand_twh':g,'scenario_sensitivity':sensitivity}, manifests
