"""Agreement of our rules with Pylint and Radon on Corpus B (all modules of 3 packages).

Neither tool is ground truth. Agreement shows how far independent implementations of
similar rules flag the same code; it is NOT accuracy.
"""
import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from radon.complexity import cc_visit
from radon.raw import analyze as raw_analyze
from scipy.stats import spearmanr

from research.change_tasks import NEST_HELPER, RETURN_HELPER, STMT_HELPER
from research.corpus import corpus_b, read, label

FN = (ast.FunctionDef, ast.AsyncFunctionDef)
NS = {'ast': ast}
exec(NEST_HELPER + RETURN_HELPER + STMT_HELPER, NS)
PYLINT_ENABLE = 'R0913,R0904,R0915,R1702,R0911'
PYLINT_OPTS = ['--max-args=5', '--max-public-methods=10', '--max-statements=30',
               '--max-nested-blocks=3', '--max-returns=6']


def params_ours(f, is_method):
    a = f.args
    pos = a.posonlyargs + a.args
    n = len(pos) + len(a.kwonlyargs) + (a.vararg is not None) + (a.kwarg is not None)
    if is_method and pos and pos[0].arg in ('self', 'cls'):
        n -= 1
    return n


def params_pylint_aligned(f, is_method):
    """Counting used by Pylint 4.1.5 R0913 (read from pylint/checkers/design_analysis.py):
    positional-only + positional + keyword-only; first argument dropped for methods and
    classmethods (not staticmethods); *args/**kwargs not counted; names starting with
    '_', 'ignored_' or 'unused_' ignored. Pylint's behaviour differs between versions."""
    a = f.args
    pos = a.posonlyargs + a.args
    static = any(isinstance(d, ast.Name) and d.id == 'staticmethod' for d in f.decorator_list)
    if is_method and not static:
        pos = pos[1:]
    names = [x.arg for x in pos + a.kwonlyargs]
    return sum(not (n.startswith('_') or n.startswith('ignored_') or n.startswith('unused_')) for n in names)


def radon_sloc(src, f):
    lines = src.splitlines()[f.lineno - 1:f.end_lineno]
    try:
        return raw_analyze('if True:\n' + '\n'.join(lines) + '\n').sloc - 1
    except Exception:
        return None


def collect():
    funcs, classes = [], []
    for pkg, path in corpus_b():
        src = read(path)
        tree = ast.parse(src)
        methods = {id(i) for c in ast.walk(tree) if isinstance(c, ast.ClassDef) for i in c.body if isinstance(i, FN)}
        cc = {(b.name, b.endline): b.complexity for b in cc_visit(src) if not hasattr(b, 'methods')}
        for n in ast.walk(tree):
            if isinstance(n, FN):
                funcs.append(dict(file=str(path), relative_file=label(pkg, path), key=(str(path), n.lineno), name=n.name, line=n.lineno, end=n.end_lineno,
                    span=n.end_lineno - n.lineno + 1, stmts=NS['statement_count'](n), sloc=radon_sloc(src, n),
                    cc=cc.get((n.name, n.end_lineno)), params=params_ours(n, id(n) in methods),
                    params_pl=params_pylint_aligned(n, id(n) in methods), nest=NS['function_nesting'](n), returns=NS['count_returns'](n)))
            elif isinstance(n, ast.ClassDef):
                ms = [i for i in n.body if isinstance(i, FN)]
                classes.append(dict(file=str(path), relative_file=label(pkg, path), key=(str(path), n.lineno), name=n.name, line=n.lineno,
                                    methods=len(ms), public=sum(not m.name.startswith('_') for m in ms)))
    return funcs, classes


def run_pylint(paths):
    with tempfile.TemporaryDirectory() as work:
        rc = Path(work) / 'empty.rc'
        rc.write_text('')
        cmd = [sys.executable, '-m', 'pylint', f'--rcfile={rc}', '--disable=all',
               f'--enable={PYLINT_ENABLE}', *PYLINT_OPTS, '--output-format=json',
               '--jobs=1', *paths]
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=work)
    if result.returncode < 0 or result.returncode & (1 | 2 | 32):
        raise RuntimeError(f'Pylint failed ({result.returncode}): {result.stderr.strip()}')
    return json.loads(result.stdout)


def enclosing(funcs_by_file, path, line):
    best = None
    for f in funcs_by_file[path]:
        if f['line'] <= line <= f['end'] and (best is None or f['line'] > best['line']):
            best = f
    return best


def stats(ours, theirs, universe):
    a = np.array([ours(u) for u in universe], bool)
    b = np.array([theirs(u) for u in universe], bool)
    n11, n10, n01 = int((a & b).sum()), int((a & ~b).sum()), int((~a & b).sum())
    n00 = len(a) - n11 - n10 - n01
    po = (n11 + n00) / len(a)
    pe = (a.mean() * b.mean()) + ((1 - a.mean()) * (1 - b.mean()))
    kappa = (po - pe) / (1 - pe) if pe < 1 else float('nan')
    jac = n11 / (n11 + n10 + n01) if (n11 + n10 + n01) else float('nan')
    return dict(units=len(a), both=n11, only_ours=n10, only_other=n01, neither=n00,
                percent_agreement=round(100 * po, 2), cohen_kappa=round(kappa, 3), jaccard=round(jac, 3))


def rho(x, y, seed=1):
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    x, y = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
    r = spearmanr(x, y).statistic
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(2000):
        i = rng.integers(0, len(x), len(x))
        boots.append(spearmanr(x[i], y[i]).statistic)
    return dict(n=len(x), rho=round(float(r), 3), ci95=[round(float(np.percentile(boots, 2.5)), 3),
                                                      round(float(np.percentile(boots, 97.5)), 3)])


def run():
    funcs, classes = collect()
    paths = sorted({f['file'] for f in funcs} | {c['file'] for c in classes})
    msgs = run_pylint(paths)
    by_file = {}
    for f in funcs:
        by_file.setdefault(f['file'], []).append(f)
    flagged = {sym: set() for sym in ('R0913', 'R0915', 'R1702', 'R0911', 'R0904')}
    class_keys = {c['key'] for c in classes}
    unmapped = 0
    for m in msgs:
        mid = m['message-id']
        if mid not in flagged:
            continue
        if mid == 'R0904':
            key = (m['path'], m['line'])
            if key in class_keys:
                flagged[mid].add(key)
            else:
                unmapped += 1
        else:
            f = enclosing(by_file, m['path'], m['line'])
            if f is None:
                unmapped += 1
            else:
                flagged[mid].add(f['key'])
    P = lambda mid: (lambda u: u['key'] in flagged[mid])
    agree = {
      'excessive_parameters_as_defined_vs_R0913': stats(lambda u: u['params'] > 5, P('R0913'), funcs),
      'excessive_parameters_pylint_aligned_vs_R0913': stats(lambda u: u['params_pl'] > 5, P('R0913'), funcs),
      'large_class_all_methods_vs_R0904': stats(lambda u: u['methods'] > 10, P('R0904'), classes),
      'large_class_public_only_vs_R0904': stats(lambda u: u['public'] > 10, P('R0904'), classes),
      'long_method_statements_vs_R0915': stats(lambda u: u['stmts'] > 30, P('R0915'), funcs),
      'long_method_physical_span_vs_R0915': stats(lambda u: u['span'] > 30, P('R0915'), funcs),
      'deep_nesting_vs_R1702': stats(lambda u: u['nest'] > 3, P('R1702'), funcs),
      'too_many_returns_vs_R0911': stats(lambda u: u['returns'] > 6, P('R0911'), funcs),
    }
    long_span = [f for f in funcs if f['span'] > 30]
    corr = {
      'span_vs_radon_sloc': rho([f['span'] for f in funcs], [f['sloc'] for f in funcs]),
      'span_vs_radon_cc': rho([f['span'] for f in funcs], [f['cc'] for f in funcs]),
      'statements_vs_radon_sloc': rho([f['stmts'] for f in funcs], [f['sloc'] for f in funcs]),
    }
    long_def = dict(
      functions=len(funcs), flagged_physical_span_gt30=len(long_span),
      of_those_radon_sloc_le30=sum(f['sloc'] is not None and f['sloc'] <= 30 for f in long_span),
      of_those_radon_sloc_missing=sum(f['sloc'] is None for f in long_span),
      flagged_statements_gt30=sum(f['stmts'] > 30 for f in funcs),
      flagged_radon_sloc_gt30=sum(f['sloc'] is not None and f['sloc'] > 30 for f in funcs))
    disagreements = {}
    for name, field, limit, message in (
        ('params', 'params', 5, 'R0913'),
        ('statements', 'stmts', 30, 'R0915'),
        ('nesting', 'nest', 3, 'R1702'),
    ):
        disagreements[name] = [
            dict(file=f['relative_file'], line=f['line'], name=f['name'],
                 observed=f[field], pylint_flagged=f['key'] in flagged[message])
            for f in funcs if (f[field] > limit) != (f['key'] in flagged[message])
        ]
    out = dict(tool_versions=dict(pylint=subprocess.run([sys.executable, '-m', 'pylint', '--version'], capture_output=True, text=True).stdout.splitlines()[0],
                                  radon=__import__('radon').__version__),
               pylint_command=f'pylint --disable=all --enable={PYLINT_ENABLE} {" ".join(PYLINT_OPTS)}',
               corpus=dict(files=len(paths), functions=len(funcs), classes=len(classes)),
               pylint_messages_total=len(msgs), pylint_unmapped=unmapped,
               pylint_distinct_units={rule: len(keys) for rule, keys in flagged.items()},
               agreement=agree, spearman=corr, long_method_definition_effect=long_def,
               disagreements=disagreements)
    Path(__file__).parent.joinpath('results', 'tool_comparison.json').write_text(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    o = run()
    print(json.dumps({k: v for k, v in o.items() if k != 'disagreements'}, indent=1))
    print('param disagreements (as-defined vs R0913):', len(o['disagreements']['params']))
