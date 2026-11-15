"""Owner-only updater: python update_data.py -> upload release/data.js unchanged."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from compare import validate_catalog
from evidence import export_evidence
from scoring import score_models
from api_catalog import validate_snapshot

ROOT=Path(__file__).resolve().parent

def make_payload(catalog_path, snapshot_path):
    catalog=json.loads(Path(catalog_path).read_text(encoding='utf-8'))
    validate_catalog(catalog)
    catalog['evidence']=export_evidence(json.loads(Path(snapshot_path).read_text(encoding='utf-8')))
    present={g['id'] for g in catalog['evidence']['groups']}
    required={k for keys in catalog['evidence']['category_groups'].values() for k in keys}
    if not required<=present:raise ValueError('Incomplete benchmark groups; keeping previous output')
    catalog['model_comparison']=score_models(catalog['evidence'])
    if not catalog['model_comparison']['models']:raise ValueError('No model observations')
    catalog['generated_at']=datetime.now(timezone.utc).isoformat()
    api_path=Path(snapshot_path).with_name('api-catalog.json')
    catalog['api_catalog']=validate_snapshot(json.loads(api_path.read_text(encoding='utf-8'))) if api_path.exists() else None
    # Never advance catalog review dates just because benchmark data was collected.
    return catalog

def write_payload(payload, output):
    blob=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    if len(blob.encode('utf-8'))>5*1024*1024:raise ValueError('Published payload exceeds 5 MiB')
    # Safe for both external scripts and the downloadable inline preview.
    blob=blob.replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    temporary=output.with_suffix('.tmp')
    try:
        temporary.write_text('window.YEDAVIO_DATA='+blob+';\n',encoding='utf-8')
        os.replace(temporary,output)
    finally:
        temporary.unlink(missing_ok=True)
    return output

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offline',action='store_true',help='Rebuild from the last saved source snapshot; no collection')
    p.add_argument('--benchmarks-only',action='store_true',help='Explicitly skip API metadata collection, retaining its original retrieval date')
    p.add_argument('--output',type=Path,default=ROOT/'release/data.js')
    p.add_argument('--catalog',type=Path,default=ROOT/'data/catalog.json',help='Reviewed product facts; not automatically relabeled as current')
    args=p.parse_args(argv)
    validate_catalog(json.loads(args.catalog.read_text(encoding='utf-8')))
    if not args.offline:
        import collect_arena
        print('Collecting Arena benchmarks...', flush=True)
        collect_arena.main()
        if not args.benchmarks_only:
            from api_catalog import collect
            print('Collecting OpenRouter API metadata...', flush=True)
            api=collect()  # Failure aborts publication; the old data.js stays intact.
            snapshot=ROOT/'data/api-catalog.json'
            temporary=snapshot.with_suffix('.tmp')
            temporary.write_text(json.dumps(api,ensure_ascii=False,allow_nan=False),encoding='utf-8')
            os.replace(temporary,snapshot)
    payload=make_payload(args.catalog,ROOT/'data/arena-staging.json')
    output=write_payload(payload,args.output)
    print(f'Ready: {output}\nReplace docs/data.js on GitHub with this complete file. No HTML changes or rebuild required.')
    print('Benchmark source retrieval:',payload['evidence']['retrieved_at'])
    print('Product capability review (not refreshed by collection):',payload['reviewed_on'])
    print('API metadata retrieval:',(payload.get('api_catalog') or {}).get('retrieved_at','not yet collected'))
    return payload

if __name__=='__main__':main()
