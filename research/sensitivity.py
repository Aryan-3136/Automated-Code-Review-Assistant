"""Threshold and definition sensitivity on Corpus B, plus the Corpus A breakdown."""
import ast
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from research.corpus import CORPUS_A, corpus_b as corpus_b_files, package_dir, read
from research.tool_comparison import NS, collect

OUT = Path(__file__).parent / 'results'


def count(items, key, t):
    return sum(i[key] > t for i in items)


def naive_nesting(function):
    """First-draft definition: every control statement adds a level, including each elif."""
    ctrl = NS['CONTROL']
    scopes = NS['SCOPES']

    def depth(node, level=0):
        if isinstance(node, ctrl):
            level += 1
        best = level
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, scopes):
                best = max(best, depth(child, level))
        return best
    return depth(function)


def naive_counts(files):
    out = 0
    for path in files:
        for n in ast.walk(ast.parse(read(path))):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and naive_nesting(n) > 3:
                out += 1
    return out


def run():
    funcs, classes = collect()
    sweeps = {
        'long_method_physical_span': (funcs, 'span', range(10, 101, 10)),
        'long_method_statements': (funcs, 'stmts', range(10, 101, 10)),
        'long_method_radon_sloc': ([f for f in funcs if f['sloc'] is not None], 'sloc', range(10, 101, 10)),
        'large_class_all_methods': (classes, 'methods', range(5, 26, 5)),
        'large_class_public_methods': (classes, 'public', range(5, 26, 5)),
        'excessive_parameters': (funcs, 'params', range(3, 10)),
        'deep_nesting': (funcs, 'nest', range(1, 7)),
        'too_many_returns': (funcs, 'returns', range(2, 11)),
    }
    table = {name: {t: count(items, key, t) for t in th} for name, (items, key, th) in sweeps.items()}
    with (OUT / 'threshold_sensitivity.csv').open('w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['measure', 'threshold', 'warnings_gt_threshold'])
        for name, row in table.items():
            for t, c in row.items():
                w.writerow([name, t, c])
    # Corpus A breakdown (the 9 files used in the first revision)
    a_files = {str(package_dir(p) / n) for p, ns in CORPUS_A.items() for n in ns}
    fa = [f for f in funcs if f['file'] in a_files]
    ca = [c for c in classes if c['file'] in a_files]
    long_a = [f for f in fa if f['span'] > 30]
    corpus_a = dict(
        long_method=len(long_a), large_class=sum(c['methods'] > 10 for c in ca), excessive_parameters=sum(f['params'] > 5 for f in fa),
        long_method_with_radon_sloc_le30=sum(f['sloc'] <= 30 for f in long_a),
        long_method_with_statements_le30=sum(f['stmts'] <= 30 for f in long_a),
        long_method_statements_gt30=sum(f['stmts'] > 30 for f in fa), deep_nesting=sum(f['nest'] > 3 for f in fa), too_many_returns=sum(f['returns'] > 6 for f in fa))
    corpus_a['deep_nesting_counting_elif'] = naive_counts(sorted(a_files))
    corpus_a['total_original_three_rules'] = corpus_a['long_method'] + corpus_a['large_class'] + corpus_a['excessive_parameters']
    corpus_b = dict(functions=len(funcs), classes=len(classes), long_method=count(funcs, 'span', 30), long_method_statements_gt30=count(funcs, 'stmts', 30),
                    large_class=count(classes, 'methods', 10), excessive_parameters=count(funcs, 'params', 5),
                    deep_nesting=count(funcs, 'nest', 3), too_many_returns=count(funcs, 'returns', 6),
                    deep_nesting_counting_elif=naive_counts([f for _, f in corpus_b_files()]))
    (OUT / 'sensitivity_summary.json').write_text(json.dumps(dict(corpus_a=corpus_a, corpus_b=corpus_b, sweeps=table), indent=2))
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.4))
    for name, lab, mk in (('long_method_physical_span', 'Physical span L(f)', 'o'), ('long_method_statements', 'Statements S(f)', 's'),
                          ('long_method_radon_sloc', 'Radon SLOC', '^')):
        ax[0].plot(list(table[name]), list(table[name].values()), marker=mk, label=lab)
    ax[0].set(title='(a) Long Method', xlabel='threshold', ylabel='functions flagged'); ax[0].legend(fontsize=7)
    for name, lab in (('large_class_all_methods', 'all direct methods'), ('large_class_public_methods', 'public methods')):
        ax[1].plot(list(table[name]), list(table[name].values()), marker='o', label=lab)
    ax[1].set(title='(b) Large Class', xlabel='threshold'); ax[1].legend(fontsize=7)
    ax[2].plot(list(table['excessive_parameters']), list(table['excessive_parameters'].values()), marker='o')
    ax[2].set(title='(c) Excessive Parameters', xlabel='threshold')
    ax[3].plot(list(table['deep_nesting']), list(table['deep_nesting'].values()), marker='o', label='nesting depth')
    ax[3].plot(list(table['too_many_returns']), list(table['too_many_returns'].values()), marker='s', label='returns')
    ax[3].set(title='(d) Nesting and returns', xlabel='threshold'); ax[3].legend(fontsize=7)
    for a in ax: a.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(OUT / 'fig_threshold_sensitivity.png', dpi=200)
    plt.close(fig)
    return corpus_a, corpus_b, table


if __name__ == '__main__':
    a, b, t = run()
    print('A', a); print('B', b)
    for k, v in t.items(): print(k, v)
