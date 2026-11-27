"""Build the source snapshots from files saved in a browser, then rebuild offline.

Use this when the machine running Python cannot reach huggingface.co or
openrouter.ai directly. A browser downloads the raw data; this script applies
the same duplicate quarantine, validation and normalisation as the online
collectors, so the published data.js is produced by the unchanged pipeline.

    python import_snapshot.py --arena arena-rows.json --openrouter openrouter-models.json

The previous snapshots are kept as *.prev.json so check_update.py can compare.
"""
import argparse
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import collect_arena
from api_catalog import normalize

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'


def build_arena(bundle):
    if bundle.get('license') != 'cc-by-4.0':
        raise ValueError('Source license missing or changed; review required')
    if bundle.get('source') != f'https://huggingface.co/datasets/{collect_arena.REPO}':
        raise ValueError('Unexpected source')
    snapshots = []
    for subset in collect_arena.SUBSETS:
        rows = bundle['rows'].get(subset)
        if not rows:
            raise ValueError(f'No rows for {subset}')
        rows, quarantined = collect_arena.quarantine_duplicates(rows)
        collect_arena.validate(rows)
        excluded = 0
        if subset == 'text_style_control':
            # The browser already kept overall rows only; count what was left out.
            if any(r['category'] != 'overall' for r in rows):
                raise ValueError('text_style_control must contain overall rows only')
            excluded = int(bundle['text_style_control_total_rows']) - len(rows) - len(quarantined)
        path = f'{subset}/latest-00000-of-00001.parquet'
        snapshots.append({'subset': subset, 'file_sha256': {path: bundle['file_sha256'][subset]},
                          'observations': rows,
                          'selection': 'overall_only' if subset == 'text_style_control' else 'all_categories',
                          'excluded_by_scope': excluded,
                          'quarantined_duplicates': quarantined,
                          'coverage_warning': 'Duplicate identities excluded from usable observations' if quarantined else None})
        print(subset, len(rows), 'usable;', len(quarantined), 'quarantined')
    return {'schema_version': 1, 'status': 'staging_not_product_rankings',
            'source': bundle['source'], 'revision': bundle['revision'],
            'retrieved_at': bundle['collected_at'].replace('Z', '+00:00'),
            'license': 'CC-BY-4.0', 'license_url': 'https://creativecommons.org/licenses/by/4.0/',
            'attribution': 'Source: Arena / lmarena-ai. Selected latest subsets converted to JSON by Yedavio. No endorsement implied.',
            'collected_via': bundle.get('collected_via', 'browser'),
            'snapshots': snapshots}


def replace_json(target, payload):
    if target.exists():
        shutil.copyfile(target, target.with_name(target.stem + '.prev.json'))
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf-8')
    os.replace(temporary, target)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--arena', type=Path, required=True)
    p.add_argument('--openrouter', type=Path)
    args = p.parse_args(argv)
    arena = build_arena(json.loads(args.arena.read_text(encoding='utf-8')))
    replace_json(DATA / 'arena-staging.json', arena)
    if args.openrouter:
        api = normalize(json.loads(args.openrouter.read_text(encoding='utf-8')))
        api['retrieved_at'] = datetime.fromtimestamp(args.openrouter.stat().st_mtime, timezone.utc).isoformat()
        replace_json(DATA / 'api-catalog.json', api)
        print('OpenRouter models:', len(api['models']))
    print('Snapshots saved. Next: python check_update.py data/arena-staging.prev.json data/arena-staging.json')
    print('Then: python update_data.py --offline')


if __name__ == '__main__':
    main()
