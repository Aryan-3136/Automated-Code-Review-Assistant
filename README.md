# Automated Code Review Assistant

This Python command-line prototype reads a UTF-8 source file and reports structural review warnings. It parses the input with the standard AST module, without executing it.

## Install and run

Use Python 3.10 or newer for the production tool. The complete study was verified on CPython 3.12.14.

```sh
python -m venv .venv
# Activate the virtual environment first.
python -m pip install -e .
oose-review samples/smelly_example.py --max-lines 4 --max-methods 3 --max-params 5
oose-review samples/smelly_example.py --json --output report.json
```

| Rule | Default | Observed value |
| --- | ---: | --- |
| Long Method | 30 | Inclusive physical lines from the definition to the AST end line. Counts blank lines, comments, docs, and continuations in that span. Decorators above the definition are outside it. |
| Large Class | 10 | Synchronous and asynchronous function definitions immediately in the class body. Includes all names and excludes inherited and nested-class methods. |
| Excessive Parameters | 5 | Positional-only, positional-or-keyword, keyword-only, and variadic parameters. The first positional parameter of a direct class-body method is subtracted when named self or cls. A bare star adds zero. |

A warning requires a count strictly above the threshold. Findings contain the rule, symbol, declaration line, observed count, limit, and a review suggestion. The CLI uses exit status 2 for invalid input.

## Structure and tests

The CLI calls CodeAnalyzer, which accepts detector instances implementing SmellDetector.detect. ReportGenerator formats AnalysisResult. ReviewConfig and Finding are frozen data objects. See docs/diagrams for the implemented class, use-case, sequence, activity, and component views.

```sh
python -m pip install -e ".[dev,research]" -c requirements-research-lock.txt
python -m pytest -q -ra --cov=code_review_assistant --cov-report=term-missing
python -m research.run_all
```

The complete run passed 39 tests and covered 145/147 production statements. The research modules are collected with the research extras installed. Deep Nesting, Too Many Returns, and statement-based Long Method are isolated research tasks. The production command uses its original three rules.

## Research

[Reproduction guide](research/README.md) describes the pinned input versions, corrected five-field comparison, scope policy, timing protocol, and annotation procedure. The replay uses 59 modules. It found no mismatches in 236 comparisons. Human review of the 130-warning worksheet is pending.

Repository project URL: https://github.com/Aryan-3136/Automated-Code-Review-Assistant
