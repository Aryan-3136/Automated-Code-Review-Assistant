"""Corpus A table: the nine files from the first revision, with the three original rules.

Reproduces the 130 warnings, records exact inputs (version, SHA-256) and checks that the
project's OO analyzer matches the monolithic and function-registry designs.
"""
import ast
import csv
import json
import platform
import tempfile
from pathlib import Path

from research.change_tasks import DESIGNS, load, materialise
from research.corpus import corpus_a, read, sha256, versions

OUT = Path(__file__).parent / 'results'
RULES = ('LONG_METHOD', 'LARGE_CLASS', 'EXCESSIVE_PARAMETERS')


def run():
    OUT.mkdir(exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        fns = {d: load(d, materialise(d, None, tmp), detailed=True) for d in DESIGNS}
        for pkg, f in corpus_a():
            src = read(f)
            outs = {d: fns[d](src) for d in DESIGNS}
            equal = all(o == outs['oo_modular'] for o in outs.values())
            if not equal:
                raise AssertionError(f'designs disagree on {f}')
            w = outs['oo_modular']
            rows.append(dict(package=pkg, file=f.name, sha256=sha256(f), source_lines=len(src.splitlines()),
                             ast_nodes=sum(1 for _ in ast.walk(ast.parse(src))), warnings=len(w),
                             counts={r: sum(x[0] == r for x in w) for r in RULES}, designs_equal=equal,
                             warnings_list=[dict(rule=a, symbol=b, line=c, observed=v, threshold=t) for a, b, c, v, t in w]))
    data = dict(description='Corpus A (nine files). Generated warnings, not verified smells. No accuracy claim.',
                python=platform.python_version(), packages=versions(), files=len(rows),
                total_warnings=sum(r['warnings'] for r in rows), designs_compared=list(DESIGNS),
                all_designs_equal=all(r['designs_equal'] for r in rows), results=rows)
    (OUT / 'real_code_evaluation.json').write_text(json.dumps(data, indent=2))
    with (OUT / 'real_code_summary.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['package', 'file', 'lines', 'ast_nodes', 'warnings', 'long_method', 'large_class', 'excessive_parameters'])
        for r in rows:
            w.writerow([r['package'], r['file'], r['source_lines'], r['ast_nodes'], r['warnings'], *[r['counts'][k] for k in RULES]])
    return data


if __name__ == '__main__':
    d = run()
    print({k: d[k] for k in ('python', 'packages', 'files', 'total_warnings', 'all_designs_equal')})
