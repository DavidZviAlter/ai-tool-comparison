import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from update_data import write_payload,make_payload,ROOT

class UpdaterTests(unittest.TestCase):
    def test_failed_serialization_preserves_old_file(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'data.js';p.write_text('old',encoding='utf-8')
            with self.assertRaises(ValueError):write_payload({'bad':float('nan')},p)
            self.assertEqual(p.read_text(encoding='utf-8'),'old')
    def test_single_file_contains_complete_data_and_safe_inline_string(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'data.js';write_payload({'label':'</script>','version':2},p)
            text=p.read_text(encoding='utf-8');self.assertNotIn('</script>',text)
            self.assertEqual(json.loads(text.removeprefix('window.YEDAVIO_DATA=').strip()[:-1]),{'label':'</script>','version':2})
    def test_failed_collection_leaves_published_file_unchanged(self):
        from update_data import main
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'data.js';p.write_text('previous',encoding='utf-8')
            with patch('collect_arena.main',side_effect=RuntimeError('source unavailable')):
                with self.assertRaises(RuntimeError):main(['--output',str(p)])
            self.assertEqual(p.read_text(encoding='utf-8'),'previous')

if __name__=='__main__':unittest.main()
