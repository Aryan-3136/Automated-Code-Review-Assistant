"""Change-localisation experiment (RQ2).

Three designs implement the same three detection rules (version V0):
  monolith           one analyze() function
  function_registry  one plain function per rule, listed in RULES
  oo_modular         the project's SmellDetector class hierarchy (snapshot of src/)

Three change tasks are applied to every design:
  T1 add a Deep Nesting rule         (new rule, needs its own traversal)
  T2 add a Too Many Returns rule     (new rule, simple count)
  T3 change how Long Method measures size: physical span -> statement count
Each edit below is the *complete* set of changes made. The script applies them to
copies of V0, checks all designs still agree on the real code, and measures the diff.
"""
import ast
import difflib
import importlib
import json
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from radon.complexity import cc_visit

from research.corpus import corpus_b, label, read

HERE = Path(__file__).parent
DESIGNS = ('monolith', 'function_registry', 'oo_modular')
TASKS = ('T1_deep_nesting', 'T2_too_many_returns', 'T3_statement_count')

NEST_HELPER = '''CONTROL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)


def max_nesting(node, level=0, is_elif=False):
    """Deepest nesting of control structures; an elif stays at its parent's level."""
    if isinstance(node, CONTROL) and not is_elif:
        level += 1
    best = level
    for field, value in ast.iter_fields(node):
        children = value if isinstance(value, list) else [value]
        for child in children:
            if isinstance(child, ast.AST) and not isinstance(child, SCOPES):
                elif_branch = (isinstance(node, ast.If) and field == 'orelse' and len(value) == 1
                               and isinstance(child, ast.If) and child.col_offset == node.col_offset)
                best = max(best, max_nesting(child, level, elif_branch))
    return best


def function_nesting(function):
    return max_nesting(function)
'''

RETURN_HELPER = '''def count_returns(function):
    """Return statements of this function, not counting nested functions or classes."""
    count, stack = 0, list(function.body)
    while stack:
        node = stack.pop()
        if isinstance(node, ast.Return):
            count += 1
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            stack.extend(ast.iter_child_nodes(node))
    return count
'''

STMT_HELPER = '''def statement_count(function):
    """Number of statements in the function, excluding its docstring and itself."""
    first = function.body[0] if function.body else None
    docstring = (first if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                 and isinstance(first.value.value, str) else None)
    return sum(isinstance(n, ast.stmt) and n is not docstring for n in ast.walk(function)) - 1
'''


def indent(text, n=4):
    return ''.join((' ' * n + line if line.strip() else line) for line in text.splitlines(True))


def oo_detector(cls, rule, label, helper_call, limit, advice):
    return f'''import ast
from .detectors import SmellDetector, FUNCTIONS
from .models import Finding

{{helper}}

class {cls}(SmellDetector):
    def detect(self, tree, config):
        findings = []
        for node in ast.walk(tree):
            if isinstance(node, FUNCTIONS):
                value = {helper_call}(node)
                if value > {limit}:
                    findings.append(Finding('{rule}', '{label}', node.name, node.lineno,
                                            value, {limit}, '{advice}'))
        return findings
'''


MONO_RET = "    return sorted(findings, key=lambda x: (x[2], x[0], x[1]))"
MONO_DEF = "def analyze_detailed(source, max_lines=30, max_methods=10, max_parameters=5):"
FR_RULES = "RULES = [long_method, large_class, excessive_parameters]"
OO_IMPORT = "from .models import ReviewConfig, AnalysisResult"
OO_LIST = "                ExcessiveParametersDetector(),\n            ]"

SPECS = {
 'T1_deep_nesting': {
  'monolith': {'edits': {'analyzer.py': [
      (MONO_DEF, NEST_HELPER + '\n\n' + MONO_DEF),
      (MONO_RET, "    for node in ast.walk(tree):\n        if isinstance(node, functions):\n            value = function_nesting(node)\n            if value > 3:\n"
                 "                findings.append(('DEEP_NESTING', node.name, node.lineno, value, 3))\n" + MONO_RET)]}},
  'function_registry': {'edits': {'rules.py': [
      (FR_RULES, NEST_HELPER + "\n\ndef deep_nesting(tree, cfg):\n    for node in ast.walk(tree):\n"
                 "        if isinstance(node, FUNCTIONS):\n            value = function_nesting(node)\n            if value > 3:\n"
                 "                yield ('DEEP_NESTING', node.name, node.lineno, value, 3)\n\n\n"
                 "RULES = [long_method, large_class, excessive_parameters, deep_nesting]")]}},
  'oo_modular': {'new_files': {'nesting.py': oo_detector('NestingDetector', 'DEEP_NESTING', 'Deep Nesting',
                  'function_nesting', 3, 'Consider simplifying nested control flow.').replace('{helper}', NEST_HELPER)},
                 'edits': {'analyzer.py': [(OO_IMPORT, OO_IMPORT + "\nfrom .nesting import NestingDetector"),
                                           (OO_LIST, "                ExcessiveParametersDetector(),\n                NestingDetector(),\n            ]")]}},
 },
 'T2_too_many_returns': {
  'monolith': {'edits': {'analyzer.py': [
      (MONO_DEF, RETURN_HELPER + '\n\n' + MONO_DEF),
      (MONO_RET, "    for node in ast.walk(tree):\n        if isinstance(node, functions):\n            value = count_returns(node)\n            if value > 6:\n"
                 "                findings.append(('TOO_MANY_RETURNS', node.name, node.lineno, value, 6))\n" + MONO_RET)]}},
  'function_registry': {'edits': {'rules.py': [
      (FR_RULES, RETURN_HELPER + "\n\ndef too_many_returns(tree, cfg):\n    for node in ast.walk(tree):\n"
                 "        if isinstance(node, FUNCTIONS):\n            value = count_returns(node)\n            if value > 6:\n"
                 "                yield ('TOO_MANY_RETURNS', node.name, node.lineno, value, 6)\n\n\n"
                 "RULES = [long_method, large_class, excessive_parameters, too_many_returns]")]}},
  'oo_modular': {'new_files': {'returns.py': oo_detector('ReturnCountDetector', 'TOO_MANY_RETURNS', 'Too Many Returns',
                  'count_returns', 6, 'Consider simplifying the exit paths.').replace('{helper}', RETURN_HELPER)},
                 'edits': {'analyzer.py': [(OO_IMPORT, OO_IMPORT + "\nfrom .returns import ReturnCountDetector"),
                                           (OO_LIST, "                ExcessiveParametersDetector(),\n                ReturnCountDetector(),\n            ]")]}},
 },
 'T3_statement_count': {
  'monolith': {'edits': {'analyzer.py': [
      (MONO_DEF, STMT_HELPER + '\n\n' + MONO_DEF),
      ("            span = node.end_lineno - node.lineno + 1", "            span = statement_count(node)")]}},
  'function_registry': {'edits': {'rules.py': [
      ("def long_method(tree, cfg):", STMT_HELPER + "\n\ndef long_method(tree, cfg):"),
      ("            span = node.end_lineno - node.lineno + 1", "            span = statement_count(node)")]}},
  'oo_modular': {'edits': {'detectors.py': [
      ("class LongMethodDetector(SmellDetector):", STMT_HELPER + "\n\nclass LongMethodDetector(SmellDetector):"),
      ("            line_count = node.end_lineno - node.lineno + 1", "            line_count = statement_count(node)")]}},
 },
}


def materialise(design, task, root):
    """Copy V0 of a design into root/<design>_<task>; apply the task's edits. Returns package dir."""
    dst = Path(root) / f'{design}_{task or "v0"}_{uuid.uuid4().hex[:6]}'
    shutil.copytree(HERE / 'designs' / design, dst, ignore=shutil.ignore_patterns('__pycache__'))
    if task:
        spec = SPECS[task][design]
        for name, pairs in spec.get('edits', {}).items():
            text = (dst / name).read_text()
            for old, new in pairs:
                assert text.count(old) == 1, (design, task, name, old[:40])
                text = text.replace(old, new)
            (dst / name).write_text(text)
        for name, text in spec.get('new_files', {}).items():
            (dst / name).write_text(text)
    return dst


def load(design, pkg_dir, *, detailed=False):
    sys.path.insert(0, str(pkg_dir.parent))
    try:
        mod = importlib.import_module(pkg_dir.name + '.analyzer')
    finally:
        sys.path.pop(0)
    if design == 'oo_modular':
        def run(source):
            findings = mod.CodeAnalyzer().analyze(source).findings
            if detailed:
                return [(f.rule_id, f.symbol, f.line, f.observed, f.threshold) for f in findings]
            return [(f.rule_id, f.symbol, f.line) for f in findings]
        return run
    return mod.analyze_detailed if detailed else mod.analyze


def units(path):
    """qualified function/method name -> (AST dump, AST node count) for one file."""
    tree = ast.parse(Path(path).read_text())
    out = {}
    def visit(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[prefix + node.name] = (ast.dump(node, include_attributes=False), sum(1 for _ in ast.walk(node)))
            elif isinstance(node, ast.ClassDef):
                visit(node.body, prefix + node.name + '.')
    visit(tree.body, '')
    return out


def module_statements(path):
    tree = ast.parse(Path(path).read_text())
    return {ast.dump(n) for n in tree.body
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom))}


def cc_by_unit(path):
    out = {}
    for block in cc_visit(Path(path).read_text()):
        if hasattr(block, 'methods'):
            continue
        name = f'{block.classname}.{block.name}' if getattr(block, 'classname', None) else block.name
        out[name] = block.complexity
    return out


def imports(path):
    return {ast.unparse(node) for node in ast.walk(ast.parse(path.read_text()))
            if isinstance(node, (ast.Import, ast.ImportFrom))}


def measure(design, task, before, after):
    m = dict(design=design, task=task, existing_files_changed=0, new_files=0, lines_added=0, lines_removed=0,
             existing_units_modified=[], module_statements_modified=0, cc_before_after_of_modified_units={},
             ast_nodes_in_modified_units_before=0, imports_added_by_file={},
             dependencies_added=[], test_files_changed=[])
    for f in sorted(after.rglob('*.py')):
        if f.name == '__init__.py':
            continue
        old = before / f.relative_to(after)
        added_imports = imports(f) - (imports(old) if old.exists() else set())
        if added_imports:
            m['imports_added_by_file'][f.name] = sorted(added_imports)
            for code in sorted(added_imports):
                statement = ast.parse(code).body[0]
                if isinstance(statement, ast.Import):
                    roots = [name.name.split('.')[0] for name in statement.names]
                elif statement.level == 0:
                    roots = [statement.module.split('.')[0]]
                else:
                    roots = []
                for root in roots:
                    if root not in sys.stdlib_module_names and root not in m['dependencies_added']:
                        m['dependencies_added'].append(root)
        new_lines = f.read_text().splitlines()
        if not old.exists():
            m['new_files'] += 1
            m['lines_added'] += len(new_lines)
            continue
        old_lines = old.read_text().splitlines()
        diff = list(difflib.unified_diff(old_lines, new_lines, lineterm='', n=0))
        added = sum(l.startswith('+') and not l.startswith('+++') for l in diff)
        removed = sum(l.startswith('-') and not l.startswith('---') for l in diff)
        if added or removed:
            m['existing_files_changed'] += 1
        m['lines_added'] += added
        m['lines_removed'] += removed
        u0, u1 = units(old), units(f)
        c0, c1 = cc_by_unit(old), cc_by_unit(f)
        for name, (dump, nodes) in u0.items():
            if name in u1 and u1[name][0] != dump:
                m['existing_units_modified'].append(f'{f.name}:{name}')
                m['ast_nodes_in_modified_units_before'] += nodes
                m['cc_before_after_of_modified_units'][f'{f.name}:{name}'] = [c0.get(name), c1.get(name)]
        m['module_statements_modified'] += len(module_statements(old) - module_statements(f))
    return m


def compare_modules(files, runners, task):
    comparisons = []
    for package, path in files:
        source = read(path)
        outputs = {design: runner(source) for design, runner in runners.items()}
        reference = outputs[DESIGNS[0]]
        equal = all(rows == reference for rows in outputs.values())
        entry = dict(task=task, file=label(package, path), equal=equal,
                     n=len(reference))
        if not equal:
            entry['outputs'] = outputs
        comparisons.append(entry)
    return comparisons


def run():
    files = corpus_b()
    measurements, comparisons = [], []
    with tempfile.TemporaryDirectory() as tmp:
        v0 = {d: materialise(d, None, tmp) for d in DESIGNS}
        runners = {d: load(d, v0[d], detailed=True) for d in DESIGNS}
        comparisons.extend(compare_modules(files, runners, 'V0'))
        for task in TASKS:
            v1 = {d: materialise(d, task, tmp) for d in DESIGNS}
            runners = {d: load(d, v1[d], detailed=True) for d in DESIGNS}
            comparisons.extend(compare_modules(files, runners, task))
            measurements.extend(measure(d, task, v0[d], v1[d]) for d in DESIGNS)
    summary = dict(
        files=len(files),
        module_by_state_comparisons=len(comparisons),
        compared_fields=['rule_id', 'symbol', 'line', 'observed', 'threshold'],
        all_equal=all(e['equal'] for e in comparisons),
        per_task_total_warnings={task: sum(e['n'] for e in comparisons if e['task'] == task)
                                 for task in ('V0',) + TASKS},
        mismatches=[e for e in comparisons if not e['equal']],
    )
    out = HERE / 'results'
    out.mkdir(exist_ok=True)
    (out / 'change_tasks.json').write_text(json.dumps(
        dict(summary=summary, measurements=measurements, comparisons=comparisons), indent=2))
    return summary, measurements


if __name__ == '__main__':
    s, r = run()
    print(json.dumps(s, indent=2))
    print(f"{'task':22}{'design':19}{'new':>4}{'chg':>4}{'+':>5}{'-':>4}  modified existing units | CC before->after")
    for m in r:
        print(f"{m['task']:22}{m['design']:19}{m['new_files']:>4}{m['existing_files_changed']:>4}{m['lines_added']:>5}{m['lines_removed']:>4}  "
              f"{m['existing_units_modified']} {m['cc_before_after_of_modified_units']} modstmts={m['module_statements_modified']}")
