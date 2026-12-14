import csv
import json
import io
import math
import platform
import tempfile
import unittest
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from beei.__main__ import run, main
from beei.inference import forecast_scores, causal_diagnostics
from beei.ingest import read_inputs, weeks_asof, tariff_month
from beei.longrun import diagnostics
from beei.simulation import run_scenarios
from synthetic import reference_hashes, write_sources


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / 'raw'
        self.output = self.base / 'output'
        write_sources(self.root)
        hashes = reference_hashes(self.root)
        hashes.__enter__()
        self.addCleanup(hashes.__exit__, None, None, None)
        network = patch('urllib.request.urlopen', side_effect=AssertionError('offline test attempted network'))
        network.start()
        self.addCleanup(network.stop)

    def assert_artifacts(self, output, *, calibration=False):
        expected = {
            'statistics.json', 'results.md', 'daily_research.csv', 'weekly_predictions.csv',
            'simulation.csv', '01-storico.png', '02-beei.png', '03-simulazione.png'}
        if calibration: expected.update({'recent_calibration.json', 'recent_calibration.md'})
        self.assertEqual({p.name for p in output.iterdir()}, expected)
        for path in output.glob('*.png'):
            self.assertTrue(path.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
        for path in output.glob('*.csv'):
            with path.open(newline='') as f:
                self.assertGreater(len(list(csv.DictReader(f))), 0)

    def test_historical_without_recent_sources_or_network(self):
        for key in ('mempool', 'blockchain'):
            (self.root / key).unlink()
        with patch('sys.argv', ['beei', '--inputs', str(self.root), '--output', str(self.output)]), patch('sys.stdout', new=io.StringIO()):
            main()
        result = json.loads((self.output / 'statistics.json').read_text())
        self.assert_artifacts(self.output)
        self.assertIsNone(result['recent'])
        self.assertEqual(set(result['sources']), {'coin', 'ember', 'eiaapi'})
        self.assertEqual(result['schema_version'], 2)
        meta = result['run']
        self.assertEqual(meta['mode'], 'historical')
        self.assertEqual(meta['python'], platform.python_version())
        self.assertEqual(meta['parameters']['cutoff_utc'], '2026-12-12')
        self.assertEqual(set(meta['dependencies']), {'numpy', 'scipy', 'matplotlib', 'pandas', 'statsmodels', 'patsy'})
        self.assertRegex(meta['git']['commit'], r'^[0-9a-f]{40}$')
        self.assertIsInstance(meta['git']['dirty'], bool)
        self.assertTrue(meta['run_id'])
        self.assertTrue(meta['started_at_utc'].endswith('+00:00'))
        text = (self.output / 'results.md').read_text()
        self.assertIn('historical', text)
        self.assertNotIn('Hashrate recente', text)
        self.assertEqual(json.loads((self.output / 'statistics.json').read_text()), result)

    def test_full_with_separate_calibration_and_revision_report(self):
        with (self.root / 'ember').open('a') as f:
            f.write('\n')
        result = run(self.root, self.output, mode='full', accept_revision=True)
        self.assert_artifacts(self.output, calibration=True)
        self.assertEqual(result['run']['mode'], 'full')
        self.assertIsNone(result['recent'])
        self.assertEqual(len(result['sources']), 3)
        calibration = json.loads((self.output / 'recent_calibration.json').read_text())
        self.assertEqual(set(calibration['sources']), {'ember', 'mempool', 'blockchain'})
        self.assertEqual(calibration['sources']['ember'], result['sources']['ember'])
        self.assertEqual(calibration['run']['run_id'], result['run']['run_id'])
        self.assertTrue(result['sources']['ember']['revision_accepted'])
        self.assertIn('nuova vintage', (self.output / 'results.md').read_text())

    def test_full_does_not_fall_back_when_recent_missing(self):
        (self.root / 'mempool').unlink()
        with self.assertRaisesRegex(ValueError, 'mempool'):
            run(self.root, self.output, mode='full')
        self.assertFalse(self.output.exists())

    def test_invalid_mode_and_empty_data_are_actionable(self):
        with self.assertRaisesRegex(ValueError, 'mode'):
            run(self.root, self.output, mode='invalid')
        with self.assertRaisesRegex(ValueError, 'weekly.*coverage'):
            list(weeks_asof({}, {}))
        for operation, label in ((forecast_scores, 'forecast'), (causal_diagnostics, 'through_2017'), (diagnostics, 'through_2017')):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ValueError, label):
                    operation([])

    def test_destination_guards(self):
        archive = Path(__file__).resolve().parents[1] / 'results' / 'pilot-1'
        alias = self.base / 'archive-link'
        alias.symlink_to(archive, target_is_directory=True)
        for output in (archive, archive / 'new', alias / 'new'):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'pilot-1'):
                    run(self.root, output, mode='historical')
        self.output.mkdir()
        sentinel = self.output / 'keep'
        sentinel.write_text('untouched')
        with self.assertRaisesRegex(ValueError, 'empty'):
            run(self.root, self.output, mode='historical')
        self.assertEqual(sentinel.read_text(), 'untouched')
        self.assertEqual(list(self.output.iterdir()), [sentinel])

    def test_failed_render_publishes_nothing_and_empty_output_is_allowed(self):
        self.output.mkdir()
        def fail(*args):
            raise RuntimeError('render failed')
        with patch('beei.__main__.historical', side_effect=fail):
            with self.assertRaisesRegex(RuntimeError, 'render failed'):
                run(self.root, self.output, mode='historical')
        self.assertEqual(list(self.output.iterdir()), [])
        self.assertEqual({p.name for p in self.base.iterdir()}, {'raw', 'output'})

    def test_cli_passes_mode_and_revision_policy(self):
        args = ['beei', '--inputs', str(self.root), '--output', str(self.output),
                '--mode', 'historical', '--accept-revision', '--download']
        with patch('sys.stdout', new=io.StringIO()), patch('sys.argv', args), patch('beei.__main__.download') as get, patch('beei.__main__.run', return_value={'coverage': {}}) as execute:
            main()
        get.assert_called_once_with(self.root, mode='historical', accept_revision=True)
        execute.assert_called_once_with(self.root, self.output, mode='historical', accept_revision=True)

    def test_features_use_only_information_at_origin(self):
        daily, _, rates, _ = read_inputs(self.root)
        rows = list(weeks_asof(daily, rates))
        original = next(row for row in rows if row['date'].year == 2025)
        origin = original['date']
        changed = deepcopy(daily)
        for day, obs in changed.items():
            if day > origin:
                obs['PriceUSD'] *= 1.5
            if day > original['protocol_date']:
                for key in ('HashRate', 'difficulty_implied', 'IssTotNtv', 'FeeTotNtv'):
                    obs[key] *= 2
        future_rates = dict(rates)
        for month in future_rates:
            if month > tariff_month(origin): future_rates[month] *= 2
        altered = next(row for row in weeks_asof(changed, future_rates) if row['date'] == origin)
        for key in ('market', 'network', 'tariff', 'beei_proxy', 'price', 'hash'):
            self.assertEqual(original[key], altered[key], key)
        self.assertNotEqual(original['target'], altered['target'])
        self.assertNotEqual(original['target_hash'], altered['target_hash'])
        self.assertEqual(original['protocol_date'], origin - timedelta(days=2))
        self.assertEqual(original['tariff'], math.log(rates[tariff_month(origin)]))

    def test_missing_week_and_insufficient_periods(self):
        daily, _, rates, _ = read_inputs(self.root)
        rows = list(weeks_asof(daily, rates))
        gapped = rows[:10] + rows[11:]
        for operation in (causal_diagnostics, diagnostics, forecast_scores):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ValueError, 'contiguous'):
                    operation(gapped)
        for operation in (diagnostics, causal_diagnostics, forecast_scores):
            with self.subTest(operation=operation.__name__):
                with self.assertRaisesRegex(ValueError, 'coverage|observations|forecast'):
                    operation(rows[-5:])


class PilotCompatibilityTests(unittest.TestCase):
    def test_entire_simulation_matches_frozen_pilot(self):
        folder = Path(__file__).resolve().parents[1] / 'results' / 'pilot-1'
        actual = run_scenarios()
        with (folder / 'simulation.csv').open(newline='') as f:
            saved = list(csv.DictReader(f))
        self.assertEqual(len(actual), 1960)
        self.assertEqual(len(actual), len(saved))
        stats = json.loads((folder / 'statistics.json').read_text())
        for row, expected in zip(actual, saved):
            for key, value in row.items():
                if value is None: self.assertEqual(expected[key], '')
                elif isinstance(value, str): self.assertEqual(value, expected[key])
                else: self.assertTrue(math.isclose(value, float(expected[key]), rel_tol=1e-12, abs_tol=1e-9), (key, value, expected[key]))
            if row['day'] in (27, 28, 195):
                self.assertEqual(row, stats['simulation'][row['scenario']][str(row['day'])])
