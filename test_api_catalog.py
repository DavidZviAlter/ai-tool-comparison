import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from api_catalog import normalize, validate_snapshot, collect
from urllib.error import URLError, HTTPError
from unittest.mock import MagicMock
from update_data import main, ROOT

def sample():
    return {'data':[{'id':'vendor/model-1','name':'Model 1','context_length':128000,
        'pricing':{'prompt':'0.000002','completion':'0'},
        'architecture':{'input_modalities':['text','image'],'output_modalities':['text']}}]}

class ApiTests(unittest.TestCase):
    def test_saved_snapshot_rejects_invalid_values(self):
        for key, value in [('input_usd_per_million', -1), ('context_tokens', True), ('output_tokens', float('nan')), ('name', []), ('input_modalities', 'text')]:
            snapshot = normalize(sample())
            snapshot['models'][0][key] = value
            with self.assertRaises(ValueError): validate_snapshot(snapshot)

    def test_saved_snapshot_rejects_identity_and_date_errors(self):
        for change in ('duplicate', 'future', 'source'):
            snapshot = normalize(sample())
            if change == 'duplicate': snapshot['models'] *= 2
            elif change == 'future': snapshot['retrieved_at'] = '2999-01-01T00:00:00+00:00'
            else: snapshot['source'] = 'other'
            with self.assertRaises(ValueError): validate_snapshot(snapshot)

    def test_transient_failure_retries(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(sample()).encode()
        with patch('api_catalog.urlopen', side_effect=[URLError('temporary'), response]) as request, patch('api_catalog.time.sleep'):
            self.assertEqual(len(collect()['models']), 1)
            self.assertEqual(request.call_count, 2)

    def test_auth_failure_does_not_retry(self):
        with patch('api_catalog.urlopen', side_effect=HTTPError('https://example.com', 401, 'Unauthorized', {}, None)) as request:
            with self.assertRaises(HTTPError): collect()
            self.assertEqual(request.call_count, 1)

    def test_corrupt_offline_api_keeps_published_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'data').mkdir()
            (root/'data/arena-staging.json').write_bytes((ROOT/'data/arena-staging.json').read_bytes())
            (root/'data/api-catalog.json').write_text('{"models":[]}', encoding='utf-8')
            output = root/'data.js'; output.write_text('previous', encoding='utf-8')
            with patch('update_data.ROOT', root):
                with self.assertRaises(ValueError): main(['--offline', '--catalog', str(ROOT/'data/catalog.json'), '--output', str(output)])
            self.assertEqual(output.read_text(), 'previous')

    def test_units_and_unknowns(self):
        m=normalize(sample())['models'][0]
        self.assertEqual(m['input_usd_per_million'],2)
        self.assertEqual(m['output_usd_per_million'],0)
        self.assertIsNone(m['output_tokens'])
    def test_nonfinite_and_negative_are_unknown(self):
        raw=sample();raw['data'][0]['pricing']={'prompt':'nan','completion':'-1'}
        m=normalize(raw)['models'][0]
        self.assertIsNone(m['input_usd_per_million']);self.assertIsNone(m['output_usd_per_million'])
    def test_reject_empty_changed_and_duplicate(self):
        raw=sample();raw['data']*=2
        for value in [{}, {'data':[]}, raw]:
            with self.assertRaises(ValueError):normalize(value)
    def test_full_updater_includes_api_and_retains_review_date(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'data').mkdir()
            (root/'data/arena-staging.json').write_bytes((ROOT/'data/arena-staging.json').read_bytes())
            api=normalize(sample())
            with patch('update_data.ROOT',root),patch('collect_arena.main'),patch('api_catalog.collect',return_value=api):
                payload=main(['--catalog',str(ROOT/'data/catalog.json'),'--output',str(root/'data.js')])
            emitted=json.loads((root/'data.js').read_text(encoding='utf-8').removeprefix('window.YEDAVIO_DATA=').strip()[:-1])
            self.assertEqual(emitted['api_catalog'],api)
            original=json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8'))
            self.assertEqual(emitted['plans'],original['plans'])
            self.assertEqual(emitted['sources'],original['sources'])
            self.assertNotIn('performance_review',emitted)
            self.assertEqual(payload['reviewed_on'],json.loads((ROOT/'data/catalog.json').read_text(encoding='utf-8'))['reviewed_on'])
    def test_api_failure_keeps_previous_output(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'data.js';output.write_text('previous')
            with patch('collect_arena.main'),patch('api_catalog.collect',side_effect=OSError('offline')):
                with self.assertRaises(OSError):main(['--output',str(output)])
            self.assertEqual(output.read_text(),'previous')
