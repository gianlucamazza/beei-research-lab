import argparse
import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

from .provenance import validate_mode, verify_snapshot
from .runtime import publish_output, run_metadata, validate_archive_path, validate_output
from .ingest import SOURCE, read_inputs, read_world, energy_rows, weeks_asof
from .receipts import compare_with_archive
from .inference import causal_diagnostics, forecast_scores
from .longrun import diagnostics
from .simulation import run_scenarios
from .visualization import historical, scenarios


def download(root, accept_revision=False, include_recent=False, *, mode='historical'):
    """Fetch only missing snapshots; never overwrite a cached vintage."""
    validate_mode(mode)
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    links = {k: (u, h) for k, (u, _, h) in SOURCE.items()}
    if include_recent or mode == 'full':
        from .current import RECENT_SOURCES
        links.update(RECENT_SOURCES)
    for key, (url, expected) in links.items():
        dest = root / key
        try:
            if not dest.exists():
                req = urllib.request.Request(url, headers={'User-Agent': 'BEEI research reproduction/0.1'})
                with urllib.request.urlopen(req, timeout=60) as response:
                    data = response.read(40_000_001)
                if len(data) > 40_000_000:
                    raise ValueError(f'{key}: unexpected download size; provide the documented snapshot')
            else:
                data = dest.read_bytes()
            verify_snapshot(key, data, expected, accept_revision=accept_revision)
            if not dest.exists():
                # A temporary file in the same directory prevents truncated cache entries.
                from tempfile import NamedTemporaryFile
                with NamedTemporaryFile(dir=root, prefix=f'.{key}-', delete=False) as handle:
                    temp = Path(handle.name)
                    try:
                        handle.write(data)
                        handle.close()
                        temp.replace(dest)
                    finally:
                        temp.unlink(missing_ok=True)
        except (OSError, urllib.error.URLError) as exc:
            raise ValueError(f'{key}: cannot acquire snapshot ({exc}); provide a local copy or retry --download') from exc


def table(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def vintage_note(result):
    revised = [name for name, meta in result['sources'].items() if meta['revision_accepted']]
    return ('nuova vintage: revisioni accettate per ' + ', '.join(revised) if revised
            else 'Snapshot corrispondenti agli hash di riferimento.')


def auto_report(result):
    coverage = result['coverage']
    lines = ['# Ricevuta statistica generata', '',
             f"Modalità: {result['run']['mode']} · run {result['run']['run_id']}", '',
             vintage_note(result), '',
             'Snapshot descrittivo. Revisioni delle fonti non equivalgono a un archivio point-in-time.', '',
             f"Serie giornaliera prezzo+protocollo: {coverage['market_complete_start']} → {coverage['market_complete_end']} (UTC).",
             '', '## Risultati walk-forward: tariffa USA oltre il modello di rete', '',
             '| Target | Periodo | Settimane | ΔR² sul modello rete | IC 95% ΔMSE |',
             '|---|---|---:|---:|---:|']
    for target, groups in result['forecasts'].items():
        for period, group in groups.items():
            score = group['energy_vs_network']
            low, high = score['loss_improvement_ci95']
            lines.append(f"| {target} | {period} | {score['n']} | {100*score['incremental_r2']:+.3f}% | [{low:.7g}, {high:.7g}] |")
    return '\n'.join(lines) + '\n'


def recent_result(root, world, ember_manifest, metadata, *, accept_revision=False):
    from .current import RECENT_VINTAGE, recent
    values, manifest = recent(root, world, accept_revision=accept_revision)
    return {'schema_version': 2, 'run': metadata, 'vintage': RECENT_VINTAGE,
            'sources': {'ember': ember_manifest, **manifest}, 'recent': values}


def write_recent(result, output):
    values = result['recent']
    (output / 'recent_calibration.json').write_text(
        json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    lines = ['# Calibrazione recente: vintage separata', '', vintage_note(result), '',
             f"Hashrate recente, media 30 giorni fino al {values['latest_complete_end']}: {values['hashrate_eh_s_30d']:.2f} EH/s.",
             '', '| Scenario | GW | TWh annualizzati | % rispetto a domanda lorda 2025 |',
             '|---|---:|---:|---:|']
    for name, row in values['scenario_sensitivity'].items():
        lines.append(f"| {name} | {row['gw']:.2f} | {row['annualized_twh']:.1f} | {row['pct_of_2025_world_gross_demand']:.3f}% |")
    (output / 'recent_calibration.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def run(root, output, *, mode='historical', accept_revision=False, compare_archive=None):
    validate_mode(mode)
    validate_archive_path(compare_archive, output)
    output = validate_output(output)
    archive = None
    if compare_archive is not None:
        try:
            archive = json.loads(Path(compare_archive).read_text(encoding='utf-8'))
            if not isinstance(archive, dict):
                raise ValueError('archive must be a JSON object')
        except (OSError, ValueError) as exc:
            raise ValueError(f'compare-archive: cannot read archive ({exc}); provide a valid statistics.json outside --output') from exc
    metadata = run_metadata(mode, accept_revision)
    daily, world, rates, manifest = read_inputs(root, accept_revision=accept_revision)
    complete = [d for d, row in sorted(daily.items()) if all(row.get(k) is not None for k in
                ('PriceUSD', 'HashRate', 'IssTotNtv', 'FeeTotNtv', 'SplyCur', 'BlkCnt'))]
    if not complete:
        raise ValueError('coin: no complete market observations; restore a complete snapshot')
    rows = list(weeks_asof(daily, rates))
    if not rows:
        raise ValueError('weekly: insufficient market/protocol/tariff coverage; restore overlapping history including lagged tariffs')
    # Validate all statistical periods before fitting any model.
    from .ingest import validate_weeks
    validate_weeks(rows, context='weekly')
    for label, select in (('through_2017', lambda y: y < 2018),
                          ('2018_2022', lambda y: 2018 <= y <= 2022),
                          ('2023_onward', lambda y: y >= 2023)):
        validate_weeks([r for r in rows if select(r['date'].year)], context=label, minimum=16)
    calibration = (recent_result(root, world, manifest['ember'], metadata, accept_revision=accept_revision)
                   if mode == 'full' else None)
    sim = run_scenarios()
    all_forecasts = {}
    receipts = [{'date': row['date'].isoformat(), 'target_date': row['target_date'].isoformat(),
                 'protocol_date': row['protocol_date'].isoformat()} for row in rows]
    for key in ('target', 'target_hash', 'target_vol'):
        scores, predictions = forecast_scores(rows, key)
        all_forecasts[key] = scores
        for i, row in enumerate(rows):
            receipts[i][key] = row[key]
            for model, values in predictions.items():
                if values[i] == values[i]:
                    receipts[i][f'{key}_{model}'] = values[i]
    result = {
        'schema_version': 2, 'run': metadata, 'protocol': 'beei-pilot-1',
        'vintage': {'id': 'pilot-1-historical', 'sources': ['coin', 'ember', 'eiaapi'],
                    'recent_mobile_sources_used': False},
        'sources': manifest, 'recent': None,
        'coverage': {'market_complete_start': complete[0].isoformat(), 'market_complete_end': complete[-1].isoformat(),
                     'market_complete_rows': len(complete), 'weekly_origins': len(rows),
                     'weekly_first': rows[0]['date'].isoformat(), 'weekly_last': rows[-1]['date'].isoformat()},
        'world_annual_gross_twh': {year: value for year, value in sorted(world.items()) if year >= 2010},
        'granger_hac': causal_diagnostics(rows), 'longrun': diagnostics(rows), 'forecasts': all_forecasts,
        'simulation': {name: {str(r['day']): r for r in sim if r['scenario'] == name and r['day'] in (27, 28, 195)}
                       for name in dict.fromkeys(r['scenario'] for r in sim)},
    }
    if archive is not None:
        differences = compare_with_archive(result, archive)
        if differences:
            raise ValueError('archive comparison: differences\n' + '\n'.join(differences))
    episodes = list(energy_rows(daily, world, rates))
    # Normalize tuples and integer mapping keys so the returned receipt equals its JSON representation.
    result = json.loads(json.dumps(result, allow_nan=False))
    with publish_output(output) as stage:
        table(stage / 'daily_research.csv', episodes)
        table(stage / 'weekly_predictions.csv', receipts)
        table(stage / 'simulation.csv', sim)
        (stage / 'statistics.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        (stage / 'results.md').write_text(auto_report(result), encoding='utf-8')
        historical(episodes, stage)
        scenarios(sim, stage)
        if calibration is not None:
            write_recent(calibration, stage)
    return result


def run_recent(root, output, *, accept_revision=False):
    """Standalone calibration: only Ember and the two recent hashrate sources."""
    output = validate_output(output)
    metadata = run_metadata('recent-calibration', accept_revision)
    world, manifest = read_world(root, accept_revision=accept_revision)
    result = recent_result(root, world, manifest, metadata, accept_revision=accept_revision)
    result = json.loads(json.dumps(result, allow_nan=False))
    with publish_output(output) as stage:
        write_recent(result, stage)
    return result


def main():
    parser = argparse.ArgumentParser(description='Reproducible Bitcoin energy / price pilot')
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=('full', 'historical'), default='historical')
    parser.add_argument('--download', action='store_true')
    parser.add_argument('--accept-revision', action='store_true', help='allow mutable upstream vintages (not exact reproduction)')
    parser.add_argument('--recent-calibration', action='store_true', help='alias for --mode full; writes separate calibration files')
    parser.add_argument('--compare-archive', type=Path)
    args = parser.parse_args()
    mode = 'full' if args.recent_calibration else args.mode
    try:
        validate_archive_path(args.compare_archive, args.output)
        validate_output(args.output)
        if args.download:
            download(args.inputs, mode=mode, accept_revision=args.accept_revision)
        options = {'mode': mode, 'accept_revision': args.accept_revision}
        if args.compare_archive is not None:
            options['compare_archive'] = args.compare_archive
        result = run(args.inputs, args.output, **options)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result['coverage'], indent=2))
    if args.compare_archive is not None:
        print('archive comparison: identical')


if __name__ == '__main__':
    main()
