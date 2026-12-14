"""Regressions for verified PR #3 review findings."""
import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from beei.__main__ import main, run_recent
from synthetic import reference_hashes, write_sources


class PRIntegrationTests(unittest.TestCase):
    def test_compare_archive_cannot_alias_output(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            output = base / 'out'
            output.mkdir()
            archive = output / 'statistics.json'
            archive.write_text('{"sentinel": true}')
            alias = base / 'alias.json'
            alias.symlink_to(archive)
            for path in (archive, alias):
                args = ['beei', '--inputs', str(base / 'raw'), '--output', str(output),
                        '--compare-archive', str(path)]
                with self.subTest(path=path), patch('sys.stderr', new=io.StringIO()), patch('sys.argv', args), patch('beei.__main__.run') as execute:
                    with self.assertRaises(SystemExit) as exc:
                        main()
                    self.assertNotEqual(exc.exception.code, 0)
                    execute.assert_not_called()
                    self.assertEqual(archive.read_text(), '{"sentinel": true}')

    def test_recent_manifest_includes_ember_and_needs_no_market_data(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / 'raw'
            write_sources(root)
            with reference_hashes(root):
                (root / 'coin').unlink()
                (root / 'eiaapi').unlink()
                result = run_recent(root, base / 'recent')
            self.assertEqual(set(result['sources']), {'ember', 'mempool', 'blockchain'})
            self.assertEqual(result['sources']['ember']['expected_sha256'], result['sources']['ember']['sha256'])
            self.assertEqual(result['vintage']['separate_from'], 'pilot-1-historical')
            self.assertEqual(result, json.loads((base / 'recent' / 'recent_calibration.json').read_text()))
