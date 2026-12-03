"""Corpus definitions for the experiments.

Corpus A: the nine files used in the first revision (kept for continuity and
          for manual labelling; the original selection rule was not recorded).
Corpus B: every module of the three installed packages (documented rule:
          all *.py files, no filtering). Used for agreement, sensitivity,
          scaling and timing so results do not depend on hand-picked files.
"""
import hashlib
import importlib.util
from importlib import metadata
from pathlib import Path

CORPUS_A = {'requests': ['sessions.py', 'models.py', 'adapters.py'],
            'click': ['core.py', 'parser.py', 'decorators.py'],
            'jinja2': ['environment.py', 'parser.py', 'compiler.py']}
PACKAGES = ('requests', 'click', 'jinja2')
EXPECTED_VERSIONS = {'requests': '2.32.5', 'click': '8.1.8', 'jinja2': '3.1.6'}


def package_dir(name):
    spec = importlib.util.find_spec(name)
    if spec is None:
        raise RuntimeError(f'{name} is not installed; see research/README.md')
    return Path(spec.origin).parent


def versions():
    return {p: metadata.version(p) for p in PACKAGES}


def corpus_a():
    validate_versions()
    return [(p, package_dir(p) / n) for p, names in CORPUS_A.items() for n in names]


def validate_versions():
    actual = versions()
    if actual != EXPECTED_VERSIONS:
        raise RuntimeError(f"Unexpected corpus versions: {actual}. Expected {EXPECTED_VERSIONS}.")


def corpus_b():
    validate_versions()
    out = []
    for p in PACKAGES:
        root = package_dir(p)
        out += [(p, f) for f in sorted(root.rglob('*.py'))]
    return out


def read(path):
    return Path(path).read_text(encoding='utf-8')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def label(pkg, path):
    return f'{pkg}/{Path(path).relative_to(package_dir(pkg)).as_posix()}'
