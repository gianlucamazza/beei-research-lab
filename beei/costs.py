"""Local cost-source metadata and point-in-time observations; no network access."""
import csv
import json
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path

import yaml

UNITS = {'tariff': {'USD/MWh', 'USD/kWh', 'USc/kWh'},
         'avoidable_cost': {'USD/MWh', 'USD/TH/day'},
         'depreciation': {'USD/TH/day', 'USD/TH'},
         'asic_efficiency': {'J/TH'}, 'market_reference': {'USD/TH/day'}}
CLASSES = {'observed_cost', 'miner_reported_quota', 'endogenous_proxy'}
REQUIRED = {'id', 'name', 'url', 'class', 'endogenous', 'component', 'region', 'unit',
            'coverage', 'first_available_rule', 'revision_policy', 'licence', 'opened_on', 'notes'}


def _date(value):
    if isinstance(value, date) and type(value) is date:
        return value
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError('expected ISO date YYYY-MM-DD')
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value: raise ValueError('expected ISO date YYYY-MM-DD')
        return parsed
    except ValueError as exc:
        raise ValueError(f'invalid ISO date: {value!r}') from exc


def load_registry(path):
    with Path(path).open(encoding='utf-8') as f:
        data = yaml.safe_load(f)
    if not isinstance(data, list): raise ValueError('registry must be a list')
    ids = set()
    for row in data:
        if not isinstance(row, dict) or REQUIRED - row.keys(): raise ValueError('missing registry fields')
        for field in REQUIRED - {'endogenous', 'opened_on'}:
            if not isinstance(row[field], str) or not row[field].strip(): raise ValueError(f'invalid {field}')
        if row['id'] in ids: raise ValueError('duplicate source id')
        ids.add(row['id'])
        if row['class'] not in CLASSES: raise ValueError('invalid class')
        if type(row['endogenous']) is not bool or row['endogenous'] != (row['class'] == 'endogenous_proxy'):
            raise ValueError('inconsistent endogenous flag')
        if row['component'] not in UNITS or row['unit'] not in UNITS[row['component']]: raise ValueError('invalid component or unit')
        if (row['component'] == 'market_reference') != (row['class'] == 'endogenous_proxy'):
            raise ValueError('market reference requires endogenous proxy')
        _date(row['opened_on'])
        releases = row.get('releases', [])
        if not isinstance(releases, list): raise ValueError('invalid releases')
        for release in releases:
            if not isinstance(release, dict) or 'first_available' not in release: raise ValueError('invalid release')
            _date(release['first_available'])
    return data


@dataclass(frozen=True)
class Observation:
    source_id: str
    component: str
    region: str
    unit: str
    period_start: date
    period_end: date
    first_available: date
    revision: int
    value: float
    vintage: str


def _validate(rows, registry=None):
    sources = {r['id']: r for r in registry} if registry is not None else None
    seen = set()
    for row in rows:
        if not isinstance(row, Observation): raise ValueError('expected Observation')
        for field in ('source_id', 'region', 'vintage'):
            if not isinstance(getattr(row, field), str) or not getattr(row, field).strip(): raise ValueError(f'invalid {field}')
        if row.component not in UNITS or row.unit not in UNITS[row.component]: raise ValueError('invalid component or unit')
        start, end, available = (_date(row.period_start), _date(row.period_end), _date(row.first_available))
        if not all(type(d) is date for d in (row.period_start, row.period_end, row.first_available)): raise ValueError('observation dates must be dates')
        if start > end or available < end: raise ValueError('invalid period or first availability')
        if type(row.revision) is not int or row.revision < 0: raise ValueError('invalid revision')
        if isinstance(row.value, bool) or not isinstance(row.value, (int, float)) or not isfinite(row.value): raise ValueError('invalid value')
        if sources is not None:
            source = sources.get(row.source_id)
            if source is None or (row.component, row.unit) != (source['component'], source['unit']): raise ValueError('unknown source or source mismatch')
        key = (row.source_id, row.component, row.region, start, end, row.revision)
        if key in seen: raise ValueError('duplicate observation revision')
        seen.add(key)


def load_observations(path):
    path = Path(path)
    with path.open(encoding='utf-8-sig', newline='') as f:
        if path.suffix.lower() == '.csv': data = list(csv.DictReader(f))
        elif path.suffix.lower() == '.json': data = json.load(f)
        else: raise ValueError('expected CSV or JSON')
    if not isinstance(data, list): raise ValueError('observations must be a list')
    rows = []
    for item in data:
        try:
            if not isinstance(item, dict): raise ValueError('invalid observation')
            revision = item['revision']
            if isinstance(revision, bool) or not str(revision).isdigit(): raise ValueError('invalid revision')
            value = item['value']
            if isinstance(value, bool): raise ValueError('invalid value')
            rows.append(Observation(item['source_id'], item['component'], item['region'], item['unit'],
                                    _date(item['period_start']), _date(item['period_end']), _date(item['first_available']),
                                    int(revision), float(value), item['vintage']))
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f'invalid observation: {exc}') from exc
    _validate(rows)
    return rows


def as_of(observations, as_of_date, *, registry=None):
    cutoff = _date(as_of_date)
    rows = list(observations)
    _validate(rows, registry)
    selected = {}
    for row in rows:
        if row.first_available > cutoff: continue
        key = (row.source_id, row.component, row.region, row.period_start, row.period_end)
        if key not in selected or row.revision > selected[key].revision: selected[key] = row
    return [selected[key] for key in sorted(selected)]


def assert_vintage(observations, vintage='cost-sources-1'):
    if not isinstance(vintage, str) or not vintage.strip(): raise ValueError('vintage must be declared')
    if any(row.vintage != vintage for row in observations): raise ValueError('unexpected vintage')
