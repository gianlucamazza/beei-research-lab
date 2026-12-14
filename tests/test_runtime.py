import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from beei.runtime import publish_output, run_metadata
from beei.receipts import compare_with_archive
from beei.longrun import diagnostics


class RuntimeTests(unittest.TestCase):
    def test_metadata_outside_git_and_effective_parameters(self):
        with patch('beei.runtime.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'git')):
            result = run_metadata('historical', False)
        self.assertIsNone(result['git']['commit'])
        self.assertIsNone(result['git']['dirty'])
        self.assertIn('unavailable', result['git']['note'])
        params = result['parameters']
        self.assertEqual(params['forecast'], {'minimum': 156, 'ridge': 1.0, 'refit': 13})
        self.assertEqual(params['bootstrap'], {'block': 8, 'draws': 3000, 'seed': 713})
        self.assertEqual(params['chain_lag_days'], 2)
        self.assertEqual(params['tariff_lag_months'], 4)
        self.assertEqual(params['simulation']['days'], 196)
        json.dumps(result, allow_nan=False)

    def test_destination_created_during_run_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'out'
            with self.assertRaisesRegex(ValueError, 'empty'):
                with publish_output(output) as stage:
                    (stage / 'new').write_text('new result')
                    output.mkdir()
                    (output / 'other').write_text('concurrent result')
            self.assertEqual({p.name for p in output.iterdir()}, {'other'})
            self.assertEqual((output / 'other').read_text(), 'concurrent result')
            self.assertEqual({p.name for p in Path(temp).iterdir()}, {'out'})

    def test_empty_destination_is_atomically_replaced(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'out'
            output.mkdir()
            with publish_output(output) as stage:
                (stage / 'result').write_text('complete')
                self.assertEqual(list(output.iterdir()), [])
            self.assertEqual((output / 'result').read_text(), 'complete')

    def test_malformed_archive_sources_are_reported_as_differences(self):
        archive = {'sources': {'coin': {'sha256': 'x'}}}
        for malformed in (None, [], {'coin': None}, {'coin': []}):
            with self.subTest(malformed=malformed):
                differences = compare_with_archive({'sources': malformed}, archive)
                self.assertIn('sources.coin.sha256', differences)

    def test_longrun_rejects_fifteen_observations_before_adf(self):
        from datetime import date, timedelta
        rows = [{'date': date(2013, 1, 7) + timedelta(weeks=i), 'price': i*.01, 'beei_proxy': .5}
                for i in range(15)]
        with patch('beei.longrun.adfuller', side_effect=AssertionError('ADF must not run')):
            with self.assertRaisesRegex(ValueError, 'through_2017.*coverage'):
                diagnostics(rows)
