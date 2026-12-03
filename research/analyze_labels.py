"""Compute precision (with Wilson 95% CI) and Cohen's kappa from COMPLETED review sheets.

Usage: python -m research.analyze_labels results/manual_review_sheet.csv [adjudicated_column]
Labels: Y (actionable), N (not actionable). 'U' (unsure) rows are excluded and counted.
Only precision of the tool's own warnings can be estimated. Recall needs an independent list of
all true smells in the files, which this study does not have, so it is NOT computed.
"""
import csv
import math
import sys
from collections import defaultdict


def wilson(k, n, z=1.96):
    if n == 0:
        return (float('nan'), float('nan'))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')


def main(path, final_col='final_label'):
    allowed = {'Y', 'N', 'U'}
    reviewer_columns = ('reviewer1_actionable', 'reviewer2_actionable')
    with open(path, encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        fields = set(reader.fieldnames or ())
        if not {'rule', *reviewer_columns} <= fields:
            raise SystemExit('Sheet is missing the rule or reviewer columns.')
        rows = list(reader)
    if not rows:
        raise SystemExit('Sheet contains no warnings.')
    missing = sum(any(row.get(column) not in allowed for column in reviewer_columns)
                  for row in rows)
    if missing:
        raise SystemExit(f'{missing} rows need valid Y/N/U labels from both reviewers.')
    a, b = ([row[column] for row in rows] for column in reviewer_columns)
    agreement = sum(x == y for x, y in zip(a, b)) / len(a)
    print(f'rows={len(rows)} raw agreement={agreement:.3f} Cohen kappa={kappa(a, b):.3f}')
    if final_col not in fields:
        print(f'Add a column "{final_col}" (Y/N/U) with the adjudicated label for every row to get precision.')
        return
    invalid = sum(row.get(final_col) not in allowed for row in rows)
    if invalid:
        raise SystemExit(f'{invalid} rows need valid Y/N/U adjudicated labels.')
    per = defaultdict(lambda: [0, 0, 0])
    for r in rows:
        lab = r[final_col]
        for key in (r['rule'], 'ALL'):
            if lab == 'U':
                per[key][2] += 1
            else:
                per[key][1] += 1
                per[key][0] += lab == 'Y'
    for key, (k, n, u) in sorted(per.items()):
        lo, hi = wilson(k, n)
        print(f'{key:22} precision={k}/{n}={k / n if n else float("nan"):.3f}  95% Wilson CI [{lo:.3f}, {hi:.3f}]  unsure_excluded={u}')


if __name__ == '__main__':
    main(*sys.argv[1:])
