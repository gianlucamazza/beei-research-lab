import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from beei.__main__ import download
from beei.current import recent
from beei.ingest import read_inputs
from synthetic import reference_hashes, write_sources


class ProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        write_sources(self.root)
        self.hashes = reference_hashes(self.root)
        self.hashes.__enter__()
        self.addCleanup(self.hashes.__exit__, None, None, None)

    def edit_csv(self, source, mutate):
        path = self.root / source
        with path.open(newline='') as f:
            reader = csv.DictReader(f)
            fields, rows = reader.fieldnames, list(reader)
        mutate(rows)
        with path.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_reference_manifest_and_missing_file(self):
        _, _, _, manifest = read_inputs(self.root)
        for row in manifest.values():
            self.assertEqual(row['sha256'], row['expected_sha256'])
            self.assertTrue(row['reference_vintage'])
            self.assertFalse(row['revision_accepted'])
        (self.root / 'coin').unlink()
        with self.assertRaisesRegex(ValueError, 'coin.*download'):
            read_inputs(self.root)

    def test_same_revision_policy_for_local_and_downloaded_sources(self):
        for key in ('ember', 'eiaapi', 'mempool', 'blockchain', 'coin'):
            with self.subTest(source=key):
                path = self.root / key
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                try:
                    with self.assertRaisesRegex(ValueError, key):
                        download(self.root, mode='full')
                    reader = (lambda **kw: read_inputs(self.root, **kw)) if key in ('coin', 'ember', 'eiaapi') else (lambda **kw: recent(self.root, {2025: 30000}, **kw))
                    with self.assertRaisesRegex(ValueError, key):
                        reader()
                    if key == 'coin':
                        for operation in (reader, lambda **kw: download(self.root, mode='full', **kw)):
                            with self.assertRaisesRegex(ValueError, 'coin'):
                                operation(accept_revision=True)
                    else:
                        result = reader(accept_revision=True)
                        self.assertTrue(result[-1][key]['revision_accepted'])
                        download(self.root, accept_revision=True, mode='full')
                    path.unlink()
                    response = MagicMock()
                    response.__enter__.return_value.read.return_value = original + b'\n'
                    with patch('urllib.request.urlopen', return_value=response):
                        with self.assertRaisesRegex(ValueError, key):
                            download(self.root, mode='full')
                        self.assertFalse(path.exists())
                        if key == 'coin':
                            with self.assertRaisesRegex(ValueError, 'coin'):
                                download(self.root, accept_revision=True, mode='full')
                        else:
                            download(self.root, accept_revision=True, mode='full')
                            self.assertEqual(path.read_bytes(), original + b'\n')
                finally:
                    path.write_bytes(original)

    def test_historical_download_ignores_recent_files(self):
        (self.root / 'mempool').unlink()
        (self.root / 'blockchain').unlink()
        with patch('urllib.request.urlopen', side_effect=AssertionError('network')):
            download(self.root, mode='historical')

    def test_invalid_coin_schema_duplicates_and_numbers(self):
        original = (self.root / 'coin').read_bytes()
        cases = [
            (lambda rows: rows.append(rows[0]), 'duplicate'),
            (lambda rows: rows[0].update(PriceUSD='nan'), 'PriceUSD'),
            (lambda rows: rows[0].update(HashRate='-1'), 'HashRate'),
            (lambda rows: rows[0].update(FeeTotNtv='wrong'), 'FeeTotNtv'),
        ]
        for mutate, error in cases:
            with self.subTest(error=error):
                self.edit_csv('coin', mutate)
                with reference_hashes(self.root):
                    with self.assertRaisesRegex(ValueError, f'coin.*{error}'):
                        read_inputs(self.root)
                (self.root / 'coin').write_bytes(original)
        (self.root / 'coin').write_text('time,PriceUSD\n2013-01-01,10\n')
        with reference_hashes(self.root):
            with self.assertRaisesRegex(ValueError, 'coin.*column'):
                read_inputs(self.root)

    def test_initial_missing_values_remain_missing(self):
        self.edit_csv('coin', lambda rows: rows[0].update(PriceUSD='', HashRate=''))
        with reference_hashes(self.root):
            daily, _, _, _ = read_inputs(self.root)
        self.assertIsNone(daily[min(daily)]['PriceUSD'])

    def test_ember_and_eia_validation(self):
        self.edit_csv('ember', lambda rows: rows.append(rows[-1]))
        with self.assertRaisesRegex(ValueError, 'ember.*duplicate'):
            read_inputs(self.root, accept_revision=True)
        write_sources(self.root)
        obj = json.loads((self.root / 'eiaapi').read_text())
        for field, value, message in [('price-units', 'USD/MWh', 'unit'), ('price', '-1', 'price')]:
            altered = json.loads(json.dumps(obj))
            altered['response']['data'][0][field] = value
            (self.root / 'eiaapi').write_text(json.dumps(altered))
            with self.assertRaisesRegex(ValueError, f'eiaapi.*{message}'):
                read_inputs(self.root, accept_revision=True)
        obj['response']['data'].append(obj['response']['data'][0])
        (self.root / 'eiaapi').write_text(json.dumps(obj))
        with self.assertRaisesRegex(ValueError, 'eiaapi.*duplicate'):
            read_inputs(self.root, accept_revision=True)

    def test_pinned_eia_unit_spelling_and_conversion(self):
        path = self.root / 'eiaapi'
        obj = json.loads(path.read_text())
        for unit in ('cents per kilowatt-hour', 'cents per kilowatthour'):
            with self.subTest(unit=unit):
                for row in obj['response']['data']:
                    row['price-units'] = unit
                path.write_text(json.dumps(obj))
                with reference_hashes(self.root):
                    _, _, rates, _ = read_inputs(self.root)
                first = obj['response']['data'][0]
                self.assertAlmostEqual(rates[first['period']], float(first['price']) * 10)

    def test_recent_validation(self):
        path = self.root / 'blockchain'
        original = json.loads(path.read_text())
        cases = [({'unit': 'EH/s'}, 'unit'), ({'values': []}, 'empty'),
                 ({'values': original['values'][:-1]}, 'missing'),
                 ({'values': original['values'] + original['values'][:1]}, 'duplicate'),
                 ({'values': [{'x': 1, 'y': -1}]}, 'positive')]
        for change, message in cases:
            with self.subTest(message=message):
                path.write_text(json.dumps({**original, **change}))
                with self.assertRaisesRegex(ValueError, f'blockchain.*{message}'):
                    recent(self.root, {2025: 30000}, accept_revision=True)
        path.write_text(json.dumps(original))
        with self.assertRaisesRegex(ValueError, 'ember.*2025'):
            recent(self.root, {})
