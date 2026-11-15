"""Compare sourced plan capabilities without inventing quality scores."""
import argparse
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
STATUSES = {'available', 'limited', 'not_included', 'unknown'}


def validate_catalog(data):
    def index(items):
        ids = [item['id'] for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate ID')
        return set(ids)
    sources = index(data['sources'])
    speed_names=set()
    for measurement in data.get('performance_review', []):
        if not isinstance(measurement['model'],str) or not measurement['model'].strip() or measurement['model'] in speed_names or measurement['source_id'] not in sources or date.fromisoformat(measurement['reviewed_on']) > date.today():
            raise ValueError('Invalid performance evidence')
        speed_names.add(measurement['model'])
        for key in ('output_tokens_per_second','first_answer_seconds'):
            value=measurement[key]
            if type(value) not in (int,float) or not math.isfinite(value) or value < 0:
                raise ValueError('Invalid performance measurement')
    products = index(data['products'])
    index(data['plans'])
    index(data['categories'])
    for source in data['sources']:
        if not source['url'].startswith('https://'):
            raise ValueError('Source requires HTTPS')
        if date.fromisoformat(source['accessed_on']) > date.today():
            raise ValueError('Future source date')
    required = {f for c in data['categories'] for f in c['features']}
    for plan in data['plans']:
        if plan['product_id'] not in products or plan['source_id'] not in sources:
            raise ValueError('Unresolved product/source')
        if date.fromisoformat(plan['verified_on']) > date.today():
            raise ValueError('Future review date')
        if type(plan['is_free']) is not bool:
            raise ValueError('Free-tier flag must be boolean')
        if not required <= plan['capabilities'].keys():
            raise ValueError('Missing capability states')
        if plan.get('model_labels_source_id', plan['source_id']) not in sources:
            raise ValueError('Unresolved model-label source')
        review=plan.get('independent_review')
        if review:
            if review['source_id'] not in sources or not isinstance(review['reported_model'],str):
                raise ValueError('Invalid independent comparison source/model')
            date.fromisoformat(review['reviewed_on'])
            for field in ('feature_score','intelligence_index'):
                value=review[field]
                if value is not None and (type(value) not in (int,float) or not 0<=value<100000):
                    raise ValueError('Invalid independent comparison score')
            if review['feature_score_max']!=6 or not 0<=review['feature_score']<=6:
                raise ValueError('Invalid feature score scale')
        for fact in plan['capabilities'].values():
            if fact.get('reviewed_on') and date.fromisoformat(fact['reviewed_on']) > date.today():
                raise ValueError('Future fact review date')
            conflicts = fact.get('conflicting_source_ids')
            if conflicts is not None and (not isinstance(conflicts, list) or len(set(conflicts)) < 2 or any(s not in sources for s in conflicts) or fact['status'] != 'unknown'):
                raise ValueError('Conflicting evidence must remain unknown with at least two sources')
            if fact['status'] not in STATUSES:
                raise ValueError('Invalid capability status')
            if fact['status'] != 'unknown' and fact['source_id'] not in sources:
                raise ValueError('Unsupported capability claim')
        usage = plan.get('usage_limits')
        if usage is not None:
            if usage['source_id'] not in sources or not isinstance(usage['note'], str) or not usage['note'].strip() or date.fromisoformat(usage['reviewed_on']) > date.today():
                raise ValueError('Invalid usage-limit evidence')
        price = plan['price']
        if plan['is_free'] and price['amount'] != 0:
            raise ValueError('Free plan price mismatch')
        if not plan['is_free'] and price['amount'] is not None:
            if type(price['amount']) not in (int, float) or price['amount'] <= 0:
                raise ValueError('Invalid paid price')
            if not price['currency'] or not price['billing_period'] or plan['region'].startswith('not_verified'):
                raise ValueError('Paid price requires currency, period and region')
        mapping = plan['benchmark_mapping']
        if mapping['status'] != 'unverified' or mapping['observation_ids']:
            raise ValueError('Verified benchmark mapping not implemented in this version')


def compare(data, category_id, plan_ids, as_of=None):
    validate_catalog(data)
    if not 2 <= len(plan_ids) <= 3 or len(set(plan_ids)) != len(plan_ids):
        raise ValueError('Select two or three different plans')
    category = next((c for c in data['categories'] if c['id'] == category_id), None)
    if category is None:
        raise ValueError('Unknown category')
    plans = {p['id']: p for p in data['plans']}
    if not set(plan_ids) <= plans.keys():
        raise ValueError('Unknown plan')
    today = as_of or date.today()
    rows = []
    for pid in plan_ids:
        p = plans[pid]
        rows.append({
            'plan_id': pid, 'name': p['name'], 'product_id': p['product_id'],
            'is_free': p['is_free'], 'price': p['price'],
            'capabilities': {f: p['capabilities'][f] for f in category['features']},
            'reviewed_on': p['verified_on'],
            'needs_review': (today - date.fromisoformat(p['verified_on'])).days > 30,
            'quality_score': None, 'benchmark_mapping': p['benchmark_mapping'],
        })
    return {'category': category, 'plans': rows, 'sources': data['sources'],
            'winner': None, 'recommendation_status': 'insufficient_comparable_product_evidence',
            'explanation': 'Availability is not quality. Unknown is not zero. Vendor claims are not independent benchmarks.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('category', choices=['coding', 'images', 'research', 'everyday'])
    parser.add_argument('plans', nargs='+')
    args = parser.parse_args()
    catalog = json.loads((ROOT / 'data/catalog.json').read_text(encoding='utf-8'))
    try:
        result = compare(catalog, args.category, args.plans)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
