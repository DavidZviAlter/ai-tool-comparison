import copy
import json
import unittest
from datetime import date
from pathlib import Path
from compare import compare, validate_catalog


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((Path(__file__).parent / 'data/catalog.json').read_text(encoding='utf-8'))

    def test_catalog(self):
        validate_catalog(self.data)

    def test_speed_data_rejects_invalid_values(self):
        for value in (-1, float('nan'), True):
            altered=copy.deepcopy(self.data)
            altered['performance_review']=[dict(model='Synthetic test model',source_id=altered['sources'][0]['id'],reviewed_on='2026-11-01',output_tokens_per_second=10,first_answer_seconds=value)]
            with self.assertRaises(ValueError):validate_catalog(altered)

    def test_unknown_does_not_become_zero_or_winner(self):
        self.data['plans'][2]['capabilities']['image_generation']={'status':'unknown','source_id':None,'note':'Test missing evidence'}
        result = compare(self.data, 'images', ['chatgpt-free', 'claude-free'])
        self.assertIsNone(result['winner'])
        self.assertEqual(result['plans'][1]['capabilities']['image_generation']['status'], 'unknown')
        self.assertIsNone(result['plans'][1]['quality_score'])

    def test_explicit_exclusion_differs_from_unknown(self):
        result = compare(self.data, 'images', ['perplexity-free', 'claude-free'])
        self.assertEqual(result['plans'][0]['capabilities']['image_generation']['status'], 'unknown')
        self.assertEqual(result['plans'][1]['capabilities']['image_generation']['status'], 'not_included')

    def test_conflicting_sources_cannot_be_ranked_as_available(self):
        fact=next(p for p in self.data['plans'] if p['id']=='perplexity-free')['capabilities']['image_generation']
        fact['status']='available'
        with self.assertRaises(ValueError):validate_catalog(self.data)

    def test_usage_limits_require_a_source_and_valid_review_date(self):
        for key,value in [('source_id','missing'),('reviewed_on','2999-01-01'),('note','')]:
            altered=copy.deepcopy(self.data)
            altered['plans'][0]['usage_limits'][key]=value
            with self.assertRaises(ValueError):validate_catalog(altered)

    def test_bad_selections(self):
        for ids in [['chatgpt-free'], ['chatgpt-free']*2, ['missing', 'claude-free']]:
            with self.assertRaises(ValueError):
                compare(self.data, 'coding', ids)
        with self.assertRaises(ValueError):
            compare(self.data, 'missing', ['chatgpt-free', 'claude-free'])

    def test_unsourced_claim_rejected(self):
        self.data['plans'][0]['capabilities']['file_uploads']['source_id'] = 'missing'
        with self.assertRaises(ValueError):
            validate_catalog(self.data)

    def test_paid_price_without_context_rejected(self):
        self.data['plans'][1]['price']['amount'] = 20
        with self.assertRaises(ValueError):
            validate_catalog(self.data)

    def test_unimplemented_verified_mapping_rejected(self):
        self.data['plans'][0]['benchmark_mapping']['status'] = 'verified'
        with self.assertRaises(ValueError):
            validate_catalog(self.data)

    def test_old_review_flagged(self):
        result = compare(self.data, 'coding', ['chatgpt-free', 'claude-free'], date(2026,12,2))
        self.assertTrue(all(p['needs_review'] for p in result['plans']))

    def test_external_scores_validate_source_and_scale(self):
        for field,value in [('source_id','missing'),('feature_score',7),('intelligence_index',float('nan'))]:
            altered=copy.deepcopy(self.data)
            altered['plans'][0]['independent_review']=dict(source_id=altered['sources'][0]['id'],reviewed_on='2026-11-01',reported_model='Synthetic test model',feature_score=3,feature_score_max=6,intelligence_index=None)
            altered['plans'][0]['independent_review'][field]=value
            with self.assertRaises(ValueError):validate_catalog(altered)

    def test_reviewed_facts_and_missing_external_scores_remain_distinct(self):
        free=next(p for p in self.data['plans'] if p['id']=='gemini-free')
        self.assertEqual(free['capabilities']['research_mode']['status'],'limited')
        self.assertNotIn('independent_review',free)
        self.assertEqual(free['capabilities']['image_editing']['reviewed_on'],'2026-11-05')


if __name__ == '__main__':
    unittest.main()
