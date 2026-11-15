"""Export comparable Arena observations, without assigning them to products."""
import math
from datetime import date

PROVIDERS = {'openai', 'anthropic', 'google', 'perplexity'}
GROUPS = {
    'coding': ['webdev'],
    'images': ['text_to_image', 'image_edit'],
    'research': ['search_style_control'],
    'everyday': ['text_style_control'],
}


def export_evidence(snapshot):
    groups = []
    for item in snapshot['snapshots']:
        subset = item['subset']
        if subset not in {s for values in GROUPS.values() for s in values}:
            continue
        overall = [r for r in item['observations'] if r['category'] == 'overall']
        if not overall:
            continue
        # One publication date and one metric per group; never mix snapshots.
        latest = max(r['leaderboard_publish_date'] for r in overall)
        if date.fromisoformat(latest) > date.today():
            raise ValueError('Future evidence date')
        candidates = [r for r in overall if r['organization'].lower() in PROVIDERS]
        rows = [r for r in candidates if r['leaderboard_publish_date'] == latest]
        seen = set()
        exported = []
        for r in rows:
            key = (r['model_name'], r['organization'])
            if key in seen:
                raise ValueError('Duplicate evidence identity')
            seen.add(key)
            values = [r[k] for k in ('rating_lower', 'rating', 'rating_upper', 'vote_count')]
            if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
                raise ValueError('Invalid evidence measurement')
            if not values[0] <= values[1] <= values[2] or values[3] < 0:
                raise ValueError('Invalid evidence bounds')
            exported.append({k: r[k] for k in ('model_name', 'organization', 'rating', 'rating_lower', 'rating_upper', 'vote_count')})
        exported.sort(key=lambda r: (-r['rating'], r['model_name']))
        groups.append({'id': subset, 'published_on': latest, 'rows': exported,
                       'excluded_older': len(candidates) - len(rows),
                       'quarantined_total': len(item['quarantined_duplicates']),
                       'providers_present': sorted({r['organization'] for r in exported}),
                       'top_interval_overlaps': bool(len(exported) > 1 and any(
                           r['rating_upper'] >= exported[0]['rating_lower'] for r in exported[1:]))})
    return {'source': snapshot['source'], 'revision': snapshot['revision'],
            'retrieved_at': snapshot['retrieved_at'], 'license': snapshot['license'],
            'license_url': snapshot['license_url'], 'attribution': snapshot['attribution'],
            'scope': sorted(PROVIDERS), 'category_groups': GROUPS, 'groups': groups}
