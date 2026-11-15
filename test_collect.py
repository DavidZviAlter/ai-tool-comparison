import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from unittest.mock import MagicMock
from urllib.error import URLError, HTTPError
import pyarrow as pa
import pyarrow.parquet as pq
import collect_arena
from collect_arena import validate, quarantine_duplicates


class ValidationTests(unittest.TestCase):
    def test_missing_or_changed_source_license_blocks_collection(self):
        for metadata in ({'sha':'fixture'}, {'sha':'fixture','cardData':{'license':'other'}}):
            with patch.object(collect_arena,'fetch',return_value=json.dumps(metadata).encode()) as request:
                with self.assertRaises(ValueError):
                    collect_arena.main()
                self.assertEqual(request.call_count,1)

    def test_network_retry_is_bounded(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'fixture'
        with patch.object(collect_arena, 'urlopen', side_effect=[URLError('timeout'), response]) as request, patch.object(collect_arena.time, 'sleep'):
            self.assertEqual(collect_arena.fetch('https://example.invalid'), b'fixture')
            self.assertEqual(request.call_count, 2)
        with patch.object(collect_arena, 'urlopen', side_effect=URLError('timeout')) as request, patch.object(collect_arena.time, 'sleep'):
            with self.assertRaises(URLError):
                collect_arena.fetch('https://example.invalid')
            self.assertEqual(request.call_count, 3)

    def test_not_found_is_not_retried(self):
        error = HTTPError('https://example.invalid', 404, 'missing', {}, None)
        with patch.object(collect_arena, 'urlopen', side_effect=error) as request:
            with self.assertRaises(HTTPError):
                collect_arena.fetch('https://example.invalid')
            self.assertEqual(request.call_count, 1)

    def test_download_limit(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'12345'
        with patch.object(collect_arena, 'urlopen', return_value=response), patch.object(collect_arena, 'LIMIT', 4):
            with self.assertRaises(ValueError):
                collect_arena.fetch('https://example.invalid')

    def row(self):
        return dict(model_name='fixture-only', category='overall', leaderboard_publish_date='2026-01-01', rating=1000, rating_lower=990, rating_upper=1010, vote_count=30)

    def test_valid(self):
        validate([self.row()])

    def test_reject_empty(self):
        with self.assertRaises(ValueError):
            validate([])

    def test_reject_duplicate(self):
        with self.assertRaises(ValueError):
            validate([self.row(), self.row()])

    def test_conflicts_are_all_quarantined(self):
        other = self.row() | {'model_name': 'other-fixture'}
        conflicting = self.row() | {'rating': 1001}
        usable, excluded = quarantine_duplicates([self.row(), conflicting, other])
        self.assertEqual(usable, [other])
        self.assertEqual(len(excluded), 2)

    def test_invalid_measurements(self):
        for field, value in [('rating', float('nan')), ('rating', None), ('rating_lower', 1100), ('vote_count', -1), ('leaderboard_publish_date', '2999-01-01')]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                validate([self.row() | {field: value}])

    def test_collection_filters_scope_and_keeps_previous_on_failure(self):
        sink = pa.BufferOutputStream()
        pq.write_table(pa.Table.from_pylist([self.row(), self.row() | {'category': 'other'}]), sink)
        parquet = sink.getvalue().to_pybytes()
        def fake_fetch(url):
            if '/resolve/' in url:
                return parquet
            if '/tree/' in url:
                return json.dumps([{'path': 'text_style_control/latest-test.parquet'}]).encode()
            return b'{"sha":"fixture-revision","cardData":{"license":"cc-by-4.0"}}'
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'data' / 'arena-staging.json'
            with patch.object(collect_arena, '__file__', str(Path(directory) / 'collect_arena.py')), patch.object(collect_arena, 'SUBSETS', ('text_style_control',)), patch.object(collect_arena, 'fetch', side_effect=fake_fetch):
                collect_arena.main()
                original = target.read_bytes()
                snapshot = json.loads(original)['snapshots'][0]
                self.assertEqual(len(snapshot['observations']), 1)
                self.assertEqual(snapshot['excluded_by_scope'], 1)
                with patch.object(collect_arena, 'fetch', side_effect=OSError('fixture network failure')):
                    with self.assertRaises(OSError):
                        collect_arena.main()
                self.assertEqual(target.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
