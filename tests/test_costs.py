"""Offline tests using invented observations, never supplier data."""
import csv
import json
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from datetime import date
from pathlib import Path
from unittest.mock import patch

import yaml
from beei.costs import Observation, as_of, assert_vintage, load_observations, load_registry

ROOT = Path(__file__).resolve().parents[1]


def obs(source='eia_epm_industrial_state', component='tariff', unit='USc/kWh',
        start=date(2025, 1, 1), end=date(2025, 1, 31), available=date(2025, 2, 1), revision=0):
    return Observation(source, component, 'synthetic', unit, start, end, available, revision, 1.0, 'cost-sources-1')


class CostsTests(unittest.TestCase):
    def setUp(self):
        for name in ('socket.socket.connect', 'socket.create_connection', 'socket.getaddrinfo', 'urllib.request.urlopen'):
            p = patch(name, side_effect=AssertionError('network access attempted'))
            p.start(); self.addCleanup(p.stop)
        self.registry = load_registry(ROOT / 'data/cost_sources.yaml')

    def test_registry(self):
        self.assertEqual(Counter(s['class'] for s in self.registry), {'observed_cost': 3, 'miner_reported_quota': 2, 'endogenous_proxy': 1, 'vendor_spec': 1})
        for s in self.registry:
            self.assertTrue(s['url'].startswith('https://'))
            self.assertEqual(str(s['opened_on']), '2026-12-14')
            self.assertEqual(s['endogenous'], s['class'] == 'endogenous_proxy')
            self.assertIsInstance(s['component'], str)

    def test_invalid_registry(self):
        for change in ('missing', 'class', 'unit', 'duplicate', 'flag', 'date', 'reference'):
            data = [dict(s) for s in self.registry]
            if change == 'missing': del data[0]['coverage']
            if change == 'class': data[0]['class'] = 'bad'
            if change == 'unit': data[0]['unit'] = 'J/TH'
            if change == 'duplicate': data[1]['id'] = data[0]['id']
            if change == 'flag': data[0]['endogenous'] = True
            if change == 'date': data[0]['opened_on'] = '2026-02-30'
            if change == 'reference': data[0]['component'] = 'market_reference'; data[0]['unit'] = 'USD/TH/s/day'
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'registry.yaml'; path.write_text(yaml.safe_dump(data))
                with self.assertRaises(ValueError): load_registry(path)

    def test_as_of_revisions_late_boundary_and_order(self):
        first = obs(); revised = replace(first, revision=1, first_available=date(2025, 3, 1), value=2.0)
        late = obs(start=date(2024, 12, 1), end=date(2024, 12, 31), available=date(2025, 4, 1))
        other = obs('cleanspark_10k_efficiency', 'asic_efficiency', 'J/TH')
        rows = [revised, other, late, first]; original = list(rows)
        self.assertEqual(as_of(rows, date(2025, 1, 31), registry=self.registry), [])
        self.assertEqual(as_of(rows, date(2025, 2, 1), registry=self.registry), sorted([first, other], key=lambda x: (x.source_id, x.component, x.region, x.period_start, x.period_end)))
        self.assertIn(revised, as_of(rows, date(2025, 3, 1), registry=self.registry))
        self.assertNotIn(first, as_of(rows, date(2025, 3, 1), registry=self.registry))
        self.assertNotIn(late, as_of(rows, date(2025, 3, 31), registry=self.registry))
        self.assertIn(late, as_of(rows, date(2025, 4, 1), registry=self.registry))
        self.assertEqual(rows, original)
        assert_vintage(rows)
        with self.assertRaises(ValueError): assert_vintage([replace(first, vintage='other')])

    def test_invalid_observations(self):
        row = obs()
        for rows in ([replace(row, first_available=date(2025, 1, 30))], [row, row],
                     [replace(row, source_id='unknown')], [replace(row, unit='J/TH')],
                     [replace(row, component='asic_efficiency')], [replace(row, value=float('nan'))]):
            with self.subTest(rows=rows), self.assertRaises(ValueError): as_of(rows, date(2026, 1, 1), registry=self.registry)

    def test_load_local_csv_and_json(self):
        row = obs(); data = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in vars(row).items()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'rows.json').write_text(json.dumps([data]))
            with (root / 'rows.csv').open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=data); writer.writeheader(); writer.writerow(data)
            self.assertEqual(load_observations(root / 'rows.json'), [row])
            self.assertEqual(load_observations(root / 'rows.csv'), [row])


class ReviewValidationTests(unittest.TestCase):
    def test_default_registry_and_revision_rules(self):
        row = obs()
        for rows in ([replace(row, source_id='unknown')],
                     [replace(row, unit='USD/MWh')],
                     [row, replace(row, revision=1, first_available=date(2025, 1, 31))],
                     [row, replace(row, revision=1, period_end=date(2025, 1, 30))],
                     [obs('riot_10k_power', 'avoidable_cost', 'USD/MWh')],
                     [obs('eia_api_v2_retail_sales')]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                as_of(rows, date(2026, 1, 1))

    def test_capture(self):
        row = obs('eia_api_v2_retail_sales')
        with self.assertRaises(ValueError): as_of([replace(row, snapshot_sha256='bad')], date(2026, 1, 1))
        self.assertEqual(as_of([replace(row, snapshot_sha256='a' * 64)], date(2026, 1, 1)), [replace(row, snapshot_sha256='a' * 64)])

    def test_registry_family_required(self):
        data = load_registry(ROOT / 'data/cost_sources.yaml')
        data[0]['family'] = ''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'registry.yaml'; path.write_text(yaml.safe_dump(data))
            with self.assertRaises(ValueError): load_registry(path)

    def test_registry_invariants_and_releases(self):
        registry = load_registry(ROOT / 'data/cost_sources.yaml')
        self.assertEqual(len({s['family'] for s in registry if s['id'].startswith('eia_')}), 1)
        for change in ('endogenous', 'releases', 'release_date', 'family'):
            data = [dict(s) for s in registry]
            if change == 'endogenous': data[-1]['endogenous'] = False
            if change == 'releases': data[0]['releases'] = 'bad'
            if change == 'release_date': data[0]['releases'] = [{'first_available': 'invalid'}]
            if change == 'family': data[0]['family'] = ''
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / 'r.yaml'; path.write_text(yaml.safe_dump(data))
                with self.assertRaises(ValueError): load_registry(path)

    def test_load_rejects_bad_rows_and_disabled_source(self):
        row = obs('riot_10k_power', 'avoidable_cost', 'USD/MWh')
        data = {k: (v.isoformat() if isinstance(v, date) else v) for k, v in vars(row).items()}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'rows.json'; path.write_text(json.dumps([data]))
            with self.assertRaises(ValueError): load_observations(path)
            path = Path(tmp) / 'rows.csv'; path.write_text('source_id,component\na,b,extra\n')
            with self.assertRaises(ValueError): load_observations(path)

    def test_component_units_and_equal_revision_dates(self):
        for row in (obs('cleanspark_10k_efficiency', 'asic_efficiency', 'USD/MWh'),
                    obs('braiins_hashprice', 'market_reference', 'USD/TH/day')):
            with self.assertRaises(ValueError): as_of([row], date(2026, 1, 1))
        row = obs()
        revised = replace(row, revision=1)
        self.assertEqual(as_of([row, revised], date(2026, 1, 1)), [revised])


if __name__ == '__main__': unittest.main()
