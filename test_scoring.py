import unittest
from scoring import score_models,identity

def row(name,value,provider='openai'):
    return dict(model_name=name,organization=provider,rating=value,rating_lower=value-1,rating_upper=value+1,vote_count=100)
def group(key,rows):return dict(id=key,published_on='2026-10-31',rows=rows)

class ScoringTests(unittest.TestCase):
    def test_ties_and_scaling(self):
        result=score_models({'groups':[group('webdev',[row('A',10),row('B',10),row('C',0)])]})
        models={m['name']:m for m in result['models']}
        self.assertEqual(models['A']['scores']['webdev']['percentile'],75)
        self.assertEqual(models['C']['scores']['webdev']['percentile'],0)
        self.assertIsNone(models['A']['weighted_score'])
    def test_weighted_score_and_missing_are_not_zero(self):
        result=score_models({'groups':[group('webdev',[row('A',10),row('B',0)]),group('image_edit',[row('A',0),row('C',10)])]})
        models={m['name']:m for m in result['models']}
        self.assertAlmostEqual(models['A']['weighted_score'],100/1.5)
        self.assertIsNone(models['B']['weighted_score'])
        self.assertNotIn('image_edit',models['B']['scores'])
    def test_formatting_is_merged_but_versions_and_effort_are_not(self):
        self.assertEqual(identity('GPT-6 Astra (Max)','openai'),identity('gpt-6-astra-max','openai'))
        self.assertNotEqual(identity('GPT-6 Astra (Max)','openai'),identity('GPT-6 Astra (High)','openai'))
        self.assertNotEqual(identity('GPT-6.1','openai'),identity('GPT-61','openai'))
    def test_ambiguous_and_single_observation(self):
        with self.assertRaises(ValueError):score_models({'groups':[group('webdev',[row('A-B',1),row('A B',2)])]})
        result=score_models({'groups':[group('webdev',[row('A',10)])]})
        self.assertIsNone(result['models'][0]['scores']['webdev']['percentile'])

if __name__=='__main__':unittest.main()
