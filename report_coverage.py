"""Describe available evidence; never turn model observations into product scores."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent


def build_report(data):
    lines = [
        '# Yedavio — evidence coverage', '',
        f"Retrieved: {data['retrieved_at']}",
        f"Source revision: `{data['revision']}`", '',
        'These are model/configuration observations, not consumer product rankings.',
        'Counts include category-specific observations; they are not unique model counts.', '',
        '| Subset | Usable observations | Unique model names | Quarantined | Excluded by scope | Dates |',
        '| --- | ---: | ---: | ---: | ---: | --- |',
    ]
    for snapshot in data['snapshots']:
        rows = snapshot['observations']
        dates = sorted({r['leaderboard_publish_date'] for r in rows})
        lines.append(f"| {snapshot['subset']} | {len(rows)} | "
                     f"{len({r['model_name'] for r in rows})} | "
                     f"{len(snapshot['quarantined_duplicates'])} | {snapshot['excluded_by_scope']} | {', '.join(dates)} |")
    lines += ['', '## Available categories', '']
    for snapshot in data['snapshots']:
        counts = Counter(r['category'] for r in snapshot['observations'])
        lines += [f"### {snapshot['subset']}", '']
        lines += [f'- {name}: {count} observations' for name, count in sorted(counts.items())]
        lines.append('')
    lines += [
        '## Product recommendation readiness', '',
        '- Product/plan/model mapping: pending verification.',
        '- Consumer prices and plan limits: pending verification.',
        '- Scientific research accuracy: not established by preference scores.',
        '- Cross-subset averages and overall product scores: not computed.',
        '- New model names require review before inclusion in recommendations.', '',
        '## Attribution', '', data['attribution'], '',
        data['source'], '', data['license_url'], '',
    ]
    return '\n'.join(lines)


if __name__ == '__main__':
    source = ROOT / 'data' / 'arena-staging.json'
    output = ROOT / 'COVERAGE.md'
    output.write_text(build_report(json.loads(source.read_text(encoding='utf-8'))), encoding='utf-8')
    print(f'Saved {output.name}')
