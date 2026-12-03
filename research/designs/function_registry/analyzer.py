import ast

from .rules import RULES

DEFAULTS = {'max_lines': 30, 'max_methods': 10, 'max_parameters': 5}


def analyze_detailed(source, cfg=None):
    cfg = cfg or DEFAULTS
    tree = ast.parse(source)
    findings = []
    for rule in RULES:
        findings.extend(rule(tree, cfg))
    return sorted(findings, key=lambda x: (x[2], x[0], x[1]))


def analyze(source, cfg=None):
    return [row[:3] for row in analyze_detailed(source, cfg)]
