"""Relative percentile composites; exact configuration identity, no plan inference."""
import re

WEIGHTS = {'webdev': 1.0, 'text_to_image': .5, 'image_edit': .5,
           'search_style_control': 1.0, 'text_style_control': 1.0}

def identity(name, organization):
    # Only formatting changes: preserve version numbers and effort levels.
    return organization.casefold() + ':' + re.sub(r'[\s()_-]+', '', name.casefold())

def score_models(evidence):
    models = {}
    for group in evidence['groups']:
        rows = group['rows']
        keys = [identity(r['model_name'], r['organization']) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError('Ambiguous model identity within one benchmark')
        for r, key in zip(rows, keys):
            model = models.setdefault(key, {'id':key, 'name':r['model_name'],
                'provider':r['organization'], 'source_labels':[], 'scores':{}})
            if r['model_name'] not in model['source_labels']:model['source_labels'].append(r['model_name'])
            n = len(rows)
            below = sum(other['rating'] < r['rating'] for other in rows)
            tied = sum(other['rating'] == r['rating'] for other in rows) - 1
            value = 100 * (below + tied / 2) / (n-1) if n > 1 else None
            model['scores'][group['id']] = {'percentile':value, 'raw':r['rating'],
                'published_on':group['published_on'], 'cohort_size':n,
                'votes':r['vote_count'], 'lower':r['rating_lower'], 'upper':r['rating_upper']}
    for m in models.values():
        eligible = {k:v['percentile'] for k,v in m['scores'].items() if v['percentile'] is not None}
        m['coverage'] = sorted(eligible)
        m['weighted_score'] = sum(v*WEIGHTS[k] for k,v in eligible.items())/sum(WEIGHTS[k] for k in eligible) if len(eligible)>1 else None
    return {'method':'within-test-midrank-percentile-v1', 'weights':WEIGHTS,
        'normalization':'100 * (lower ratings + 0.5 * other tied ratings) / (cohort size - 1)',
        'scope':'Four providers in this catalog, latest date per test. Relative index, not accuracy or probability.',
        'minimum_common_tests':2,
        'models':sorted(models.values(),key=lambda m:(m['provider'],m['name']))}
