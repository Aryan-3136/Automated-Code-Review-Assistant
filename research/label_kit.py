"""Create the blinded manual-review sheet: ALL 130 Corpus A warnings, shuffled (seed 2026)."""
import csv
import json
import random
from pathlib import Path

OUT = Path(__file__).parent / 'results'



def run():
    results = json.loads((OUT / 'real_code_evaluation.json').read_text())
    sheet = OUT / 'manual_review_sheet.csv'
    if sheet.exists():
        with sheet.open(encoding='utf-8', newline='') as stream:
            rows = list(csv.DictReader(stream))
        if any(row.get(column) for row in rows for column in
               ('reviewer1_actionable', 'reviewer2_actionable', 'final_label', 'notes')):
            print(f'Preserved {len(rows)} existing review rows with annotations.')
            return len(rows)
    items = []
    for r in results['results']:
        for w in r['warnings_list']:
            items.append((r['package'], r['file'], w['rule'], w['symbol'], w['line']))
    random.Random(2026).shuffle(items)
    with sheet.open('w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['id', 'package', 'file', 'line', 'rule', 'symbol',
                    'reviewer1_actionable', 'reviewer2_actionable', 'notes'])
        for i, (pkg, f, rule, sym, line) in enumerate(items, 1):
            w.writerow([i, pkg, f, line, rule, sym, '', '', ''])
    return len(items)


if __name__ == '__main__':
    print(run(), 'review rows available')
