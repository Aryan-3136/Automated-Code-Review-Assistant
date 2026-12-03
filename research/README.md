# Reproduction guide

Run commands from the project root with CPython 3.12.14, the audited interpreter. A development-only install can run the production tests. Install the pinned full environment to run research.

```sh
python -m venv .venv
# Activate the virtual environment.
python -m pip install -e ".[dev,research]" -c requirements-research-lock.txt
python -m pytest -q -ra --cov=code_review_assistant --cov-report=term-missing
python -m research.run_all
python experiments.py
```

The three installed source distributions are Requests 2.32.5, Click 8.1.8, and Jinja2 3.1.6. Corpus B includes every recursive .py file in each package. Corpus A is the original nine-file subset, whose selection rationale was not recorded. results/dataset_manifest.csv lists relative paths, SHA-256, versions, subset membership, function and class counts, and baseline warnings. No corpus source is redistributed here.

## Outputs

| Script | Result |
| --- | --- |
| manifest.py | 59-file manifest with hashed inputs and baseline warning counts. |
| evaluate.py | Corpus A warning details and three-design parity. |
| change_tasks.py | 236 per-file checks for five fields and nine scripted patch measurements. |
| tool_comparison.py | Pylint flagged units and disagreements, Radon SLOC and CC, and rank correlations. |
| sensitivity.py | Full threshold sweeps and a four-panel plot. |
| timing.py | Three warm-ups and 15 shuffled repetitions (seed 2026), per-file medians, raw times, sample SD, summed corpus times, and scaling. |
| label_kit.py | 130 baseline warning rows shuffled with seed 2026. Preserves existing annotations and notes. |
| analyze_labels.py | Agreement and precision conditional on determinate adjudicated labels. |

## Scope and comparisons

T1 counts If, For, AsyncFor, While, Try, With, and AsyncWith. An elif at the preceding If column does not add a layer. An except handler adds no independent layer. Match and TryStar add no layer in this experiment, and the traversal can still visit their ordinary children. The analysis starts at one function or method and skips nested class, function, async function, and lambda nodes reached by recursion. Each nested function or method is checked separately by the detector’s outer scan. A directly declared nested helper no longer affects its enclosing function. The archived output flagged 30 Corpus B functions. The final output flags 29.

T2 counts returns in the current function, limited to six. T3 replaces the baseline physical span with an AST statement count limited to 30. Nested declarations and statements are included in T3, but the outer definition and its leading string-expression docstring are excluded. Each task is applied independently to copied V0 snapshots. Sorted warning tuples contain rule ID, symbol, declaration line, observed value, and limit. Text and JSON formatting are outside this comparison. The snapshots add no third-party dependencies for the three changes.

Pylint 4.1.5 runs with a temporary empty configuration, one job, and only R0913, R0904, R0915, R1702, and R0911. Their limits are 5, 10, 30, 3, and 6. Radon 6.0.1 supplies raw SLOC and CC. Tool agreement is descriptive. Timing uses baseline designs on the same source strings. OO also creates finding objects and metrics, so the experiment does not isolate dispatch overhead.

## Independent validation

Calibrate two Python reviewers with separate examples. Give both the same hashed files and a shared rubric. A warning is actionable (Y) when the reviewer records a specific reason a maintainer would investigate. Use N for acceptable code and U for insufficient context. Judge function cohesion and control flow for Long Method, combined responsibilities for Large Class, and usability or repeating argument groups for Excessive Parameters. Document exceptions such as framework signatures and cohesive adapters. Have reviewers work independently, adjudicate afterwards, and report agreement, uncertainty, and the adjudicated Y/(Y+N). For recall and F1, independently label unflagged units as well before seeing the tool’s predictions. No such labels are included.

```sh
python -m research.analyze_labels path/to/adjudicated.csv
```

Only Y, N, and U are accepted. Preserve separate reviewer columns and add final_label. A worksheet with no adjudication cannot provide precision. Files under results/historical record the previous figures and should not be overwritten.
