"""Download one revision-pinned, small Arena snapshot. No model inference."""
import hashlib
import io
import json
import math
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError, URLError
import time

import pyarrow.parquet as pq

REPO = 'lmarena-ai/leaderboard-dataset'
SUBSETS = ('text_to_image', 'image_edit', 'webdev', 'search_style_control', 'text_style_control')
LIMIT = 5 * 1024 * 1024


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = response.read(LIMIT + 1)
            break
        except (URLError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    if len(data) > LIMIT:
        raise ValueError('Source exceeded 5 MiB download limit')
    return data


def validate(rows):
    if not rows:
        raise ValueError('Empty leaderboard')
    seen = set()
    for row in rows:
        key = (row['model_name'], row['category'], row['leaderboard_publish_date'])
        if key in seen:
            raise ValueError('Duplicate observation')
        seen.add(key)
        if not all(isinstance(row[k], str) and row[k].strip() for k in ('model_name', 'category')):
            raise ValueError('Missing identity')
        if date.fromisoformat(row['leaderboard_publish_date']) > datetime.now(timezone.utc).date():
            raise ValueError('Future leaderboard date')
        values = [row[k] for k in ('rating_lower', 'rating', 'rating_upper', 'vote_count')]
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in values):
            raise ValueError('Non-finite or missing measurement')
        if not values[0] <= values[1] <= values[2] or values[3] < 0:
            raise ValueError('Invalid bounds/count')


def quarantine_duplicates(rows):
    def key(row):
        return (row['model_name'], row['category'], row['leaderboard_publish_date'])
    counts = Counter(key(row) for row in rows)
    return ([r for r in rows if counts[key(r)] == 1],
            [r for r in rows if counts[key(r)] > 1])


def main():
    metadata = json.loads(fetch(f'https://huggingface.co/api/datasets/{REPO}'))
    if metadata.get('cardData', {}).get('license') != 'cc-by-4.0':
        raise ValueError('Source license missing or changed; review required')
    revision = metadata['sha']
    snapshots = []
    for subset in SUBSETS:
        listing = json.loads(fetch(f'https://huggingface.co/api/datasets/{REPO}/tree/{revision}/{subset}'))
        files = [f['path'] for f in listing if f['path'].split('/')[-1].startswith('latest-') and f['path'].endswith('.parquet')]
        if not files:
            raise ValueError(f'No latest files for {subset}')
        rows, hashes = [], {}
        for path in sorted(files):
            blob = fetch(f'https://huggingface.co/datasets/{REPO}/resolve/{revision}/{path}')
            hashes[path] = hashlib.sha256(blob).hexdigest()
            rows.extend(pq.read_table(io.BytesIO(blob)).to_pylist())
        rows, quarantined = quarantine_duplicates(rows)
        validate(rows)
        excluded_by_scope = 0
        if subset == 'text_style_control':
            selected = [r for r in rows if r['category'] == 'overall']
            excluded_by_scope = len(rows) - len(selected)
            rows = selected
            validate(rows)
        snapshots.append({'subset': subset, 'file_sha256': hashes, 'observations': rows,
                          'selection': 'overall_only' if subset == 'text_style_control' else 'all_categories',
                          'excluded_by_scope': excluded_by_scope,
                          'quarantined_duplicates': quarantined,
                          'coverage_warning': 'Duplicate identities excluded from usable observations' if quarantined else None})
        print(subset, len(rows), 'usable;', len(quarantined), 'quarantined', flush=True)
    result = {
        'schema_version': 1, 'status': 'staging_not_product_rankings',
        'source': f'https://huggingface.co/datasets/{REPO}', 'revision': revision,
        'retrieved_at': datetime.now(timezone.utc).isoformat(),
        'license': 'CC-BY-4.0', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
        'attribution': 'Source: Arena / lmarena-ai. Selected latest subsets converted to JSON by Yedavio. No endorsement implied.',
        'snapshots': snapshots,
    }
    data = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()
    if len(data) > LIMIT:
        raise ValueError('Output exceeded 5 MiB limit')
    target = Path(__file__).parent / 'data' / 'arena-staging.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix('.tmp')
    temporary.write_bytes(data)
    temporary.replace(target)
    print('Saved', len(data), 'bytes; previous snapshot preserved on collection failure.')


if __name__ == '__main__':
    main()
