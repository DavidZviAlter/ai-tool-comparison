import unittest
from evidence import export_evidence


class EvidenceTests(unittest.TestCase):
    def row(self, name='a', score=100, day='2026-01-02', org='openai'):
        return dict(model_name=name, organization=org, category='overall',
                    leaderboard_publish_date=day, rating=score,
                    rating_lower=score-5, rating_upper=score+5, vote_count=100)

    def snapshot(self, rows):
        return dict(source='fixture', revision='fixture', retrieved_at='fixture',
                    license='fixture', license_url='fixture', attribution='fixture',
                    snapshots=[dict(subset='webdev', observations=rows, quarantined_duplicates=[])])

    def test_latest_date_and_provider_scope(self):
        out=export_evidence(self.snapshot([self.row(),self.row('old',999,'2026-01-01'),self.row('outside',999,org='other')]))
        group=out['groups'][0]
        self.assertEqual([r['model_name'] for r in group['rows']],['a'])
        self.assertEqual(group['excluded_older'],1)

    def test_overlap_does_not_claim_decisive_winner(self):
        group=export_evidence(self.snapshot([self.row('b',96),self.row('a',100)]))['groups'][0]
        self.assertTrue(group['top_interval_overlaps'])
        self.assertEqual(group['rows'][0]['model_name'],'a')

    def test_invalid_measurement(self):
        with self.assertRaises(ValueError):
            export_evidence(self.snapshot([self.row() | {'rating':float('nan')}]))

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            export_evidence(self.snapshot([self.row(),self.row()]))

    def test_newer_outside_provider_does_not_relabel_old_rows(self):
        group=export_evidence(self.snapshot([self.row(),self.row('outside',999,'2026-01-03','other')]))['groups'][0]
        self.assertEqual(group['rows'],[])
        self.assertEqual(group['published_on'],'2026-01-03')
