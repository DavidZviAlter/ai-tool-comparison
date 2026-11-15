import copy
import unittest
from check_update import check_update
import test_evidence


class UpdateTests(unittest.TestCase):
    def setUp(self):
        factory = test_evidence.EvidenceTests()
        self.old = factory.snapshot([factory.row(str(i)) for i in range(10)])
        self.old['schema_version'] = 1
        self.new = copy.deepcopy(self.old)

    def test_same_models_new_scores_allowed(self):
        r = self.new['snapshots'][0]['observations'][0]
        r.update(rating=102, rating_lower=97, rating_upper=107)
        self.assertTrue(check_update(self.old,self.new)['approved_for_automatic_update'])

    def test_new_model_blocked(self):
        self.new['snapshots'][0]['observations'][0]['model_name'] = 'unreviewed'
        self.assertFalse(check_update(self.old,self.new)['approved_for_automatic_update'])

    def test_license_change_blocked(self):
        self.new['license'] = 'changed'
        self.assertFalse(check_update(self.old,self.new)['approved_for_automatic_update'])

    def test_large_coverage_drop_blocked(self):
        self.new['snapshots'][0]['observations'] = self.new['snapshots'][0]['observations'][:7]
        self.assertFalse(check_update(self.old,self.new)['approved_for_automatic_update'])

    def test_missing_group_blocked(self):
        self.new['snapshots'] = []
        self.assertFalse(check_update(self.old,self.new)['approved_for_automatic_update'])

    def test_older_date_blocked(self):
        for r in self.new['snapshots'][0]['observations']:
            r['leaderboard_publish_date'] = '2026-01-01'
        self.assertFalse(check_update(self.old,self.new)['approved_for_automatic_update'])
