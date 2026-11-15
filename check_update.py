"""Gate automatic data updates; new configurations require owner review."""
import argparse
import json
from pathlib import Path
from evidence import export_evidence


def check_update(previous, candidate):
    blockers = []
    for key in ('schema_version', 'source', 'license', 'license_url'):
        if candidate.get(key) != previous.get(key):
            blockers.append(f'Changed source contract: {key}')
    old = export_evidence(previous)
    new = export_evidence(candidate)
    old_groups = {g['id']: g for g in old['groups']}
    new_groups = {g['id']: g for g in new['groups']}
    if old_groups.keys() != new_groups.keys():
        blockers.append('Benchmark groups changed')
    changes = []
    for gid, group in new_groups.items():
        prior = old_groups.get(gid)
        if not prior:
            continue
        def identities(g):
            return {(r['organization'], r['model_name']) for r in g['rows']}
        before, after = identities(prior), identities(group)
        added, removed = sorted(after-before), sorted(before-after)
        if added:
            blockers.append(f'{gid}: new configurations require review')
        if group['published_on'] < prior['published_on']:
            blockers.append(f'{gid}: publication date regressed')
        if not after or len(after) < 0.8 * len(before):
            blockers.append(f'{gid}: coverage dropped by more than 20% or is empty')
        changes.append({'group': gid, 'added': added, 'removed': removed,
                        'previous_date': prior['published_on'], 'candidate_date': group['published_on']})
    return {'approved_for_automatic_update': not blockers, 'blockers': blockers,
            'changes': changes, 'previous_revision': previous['revision'],
            'candidate_revision': candidate['revision']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('previous', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--report', type=Path, default=Path('update-review.json'))
    args = parser.parse_args()
    try:
        result = check_update(json.loads(args.previous.read_text()), json.loads(args.candidate.read_text()))
    except (KeyError, TypeError, ValueError) as error:
        result = {'approved_for_automatic_update': False, 'blockers': [f'Invalid data: {error}']}
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('Update gate:', 'PASS' if result['approved_for_automatic_update'] else 'REVIEW REQUIRED')
    raise SystemExit(0 if result['approved_for_automatic_update'] else 2)
