import argparse, csv, json, urllib.request, hashlib
from pathlib import Path
from .ingest import SOURCE, read_inputs, energy_rows, weeks_asof
from .receipts import STATISTICAL_SECTIONS, compare_with_archive, statistical_digest
from .inference import causal_diagnostics, forecast_scores
from .longrun import diagnostics
from .simulation import run_scenarios
from .visualization import historical, scenarios

def download(root, accept_revision=False, include_recent=False):
    root.mkdir(exist_ok=True,parents=True)
    links={k:(u,h) for k,(u,_,h) in SOURCE.items()}
    if include_recent:
        from .current import RECENT_SOURCES
        links.update(RECENT_SOURCES)
    for k,(url,expected) in links.items():
        dest=root/k
        if not dest.exists():
            req=urllib.request.Request(url,headers={'User-Agent':'BEEI research reproduction/0.1'})
            with urllib.request.urlopen(req,timeout=60) as f:
                data=f.read(40_000_001)
            if len(data)>40_000_000: raise ValueError(f'{k}: unexpected download size')
        else:
            data=dest.read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        if digest!=expected and (not accept_revision or k=='coin'):
            raise ValueError(f"{k}: changed snapshot ({digest}), use original or explicitly accept a new vintage")
        if not dest.exists():
            tmp=dest.with_suffix('.partial')
            tmp.write_bytes(data); tmp.replace(dest)

def table(path,rows):
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)

def auto_report(res):
    cov=res['coverage']
    lines=['# Ricevuta statistica generata', '',
           'Snapshot descrittivo. Revisioni delle fonti non equivalgono a un archivio point-in-time.','',
           f"Serie giornaliera prezzo+protocollo: {cov['market_complete_start']} → {cov['market_complete_end']} (UTC)."]
    lines+=['','## Risultati walk-forward: tariffa USA oltre il modello di rete','',
            '| Target | Periodo | Settimane | ΔR² sul modello rete | IC 95% ΔMSE |','|---|---|---:|---:|---:|']
    for target,groups in res['forecasts'].items():
        for period,g in groups.items():
            r=g['energy_vs_network']; l,h=r['loss_improvement_ci95']
            lines.append(f"| {target} | {period} | {r['n']} | {100*r['incremental_r2']:+.3f}% | [{l:.7g}, {h:.7g}] |")
    return '\n'.join(lines)+'\n'

def run(root,output):
    output.mkdir(exist_ok=True,parents=True)
    daily,world,rates,manifest=read_inputs(root)
    complete=[d for d,r in sorted(daily.items()) if all(r.get(k) is not None for k in
                ('PriceUSD','HashRate','IssTotNtv','FeeTotNtv','SplyCur','BlkCnt'))]
    rows=list(weeks_asof(daily,rates))
    sim=run_scenarios()
    all_forecasts={}
    receipts=[{'date':r['date'].isoformat(),'target_date':r['target_date'].isoformat(),
               'protocol_date':r['protocol_date'].isoformat()} for r in rows]
    for k in ('target','target_hash','target_vol'):
        scores,pred=forecast_scores(rows,k)
        all_forecasts[k]=scores
        for i,r in enumerate(rows):
            receipts[i][k]=r[k]
            for m,vs in pred.items():
                if vs[i]==vs[i]: receipts[i][f'{k}_{m}']=vs[i]
    result={'protocol':'beei-pilot-1','vintage':{'id':'pilot-1-historical','sources':['coin','ember','eiaapi'],
            'recent_mobile_sources_used':False},'sources':manifest,
            'coverage':{'market_complete_start':complete[0].isoformat(),'market_complete_end':complete[-1].isoformat(),
                        'market_complete_rows':len(complete),'weekly_origins':len(rows),
                        'weekly_first':rows[0]['date'].isoformat(),'weekly_last':rows[-1]['date'].isoformat()},
            'world_annual_gross_twh':{y:v for y,v in sorted(world.items()) if y>=2010},
            'granger_hac':causal_diagnostics(rows),'longrun':diagnostics(rows),'forecasts':all_forecasts,
            'simulation':{s:{str(r['day']):r for r in sim if r['scenario']==s and r['day'] in (27,28,195)}
                          for s in dict.fromkeys(r['scenario'] for r in sim)}}
    episodes=list(energy_rows(daily,world,rates))
    table(output/'daily_research.csv',episodes)
    table(output/'weekly_predictions.csv',receipts)
    table(output/'simulation.csv',sim)
    (output/'statistics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (output/'results.md').write_text(auto_report(result),encoding='utf-8')
    historical(episodes,output)
    scenarios(sim,output)
    return result

def run_recent(root,output):
    from .current import RECENT_VINTAGE, recent
    with (Path(root)/'ember').open(newline='') as f:
        world={int(r['Year']):float(r['Generation (TWh)']) for r in csv.DictReader(f)
               if r['Area']=='World' and r['Electricity source']=='Demand'}
    c,manifest=recent(root,world)
    result={'vintage':RECENT_VINTAGE,'sources':manifest,'recent':c}
    output.mkdir(exist_ok=True,parents=True)
    (output/'recent_calibration.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    lines=['# Calibrazione recente: vintage separata', '',
           f"Hashrate recente, media 30 giorni fino al {c['latest_complete_end']}: {c['hashrate_eh_s_30d']:.2f} EH/s.",
           '', '| Scenario | GW | TWh annualizzati | % rispetto a domanda lorda 2025 |',
           '|---|---:|---:|---:|']
    for k,r in c['scenario_sensitivity'].items():
        lines.append(f"| {k} | {r['gw']:.2f} | {r['annualized_twh']:.1f} | {r['pct_of_2025_world_gross_demand']:.3f}% |")
    (output/'recent_calibration.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return result

def main():
    p=argparse.ArgumentParser(description='Reproducible Bitcoin energy / price pilot')
    p.add_argument('--inputs',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--download',action='store_true')
    p.add_argument('--accept-revision',action='store_true',help='allow mutable upstream vintages (not exact reproduction)')
    p.add_argument('--recent-calibration',action='store_true')
    p.add_argument('--compare-archive',type=Path)
    a=p.parse_args()
    if a.download:download(a.inputs,a.accept_revision,a.recent_calibration)
    result=run(a.inputs,a.output)
    print(json.dumps(result['coverage'],indent=2))
    if a.compare_archive:
        diffs=compare_with_archive(result,json.loads(a.compare_archive.read_text(encoding='utf-8')))
        if diffs:
            print('archive comparison: differences')
            print('\n'.join(diffs))
            raise SystemExit(1)
        print('archive comparison: identical')
    if a.recent_calibration: run_recent(a.inputs,a.output)

if __name__=='__main__':main()
