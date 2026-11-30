# Automated Code Review Assistant

This is a Python command-line tool that checks source files for a few common code smells. It reads the code with Python's AST parser and does not execute the file being checked.

## Checks

- Long methods: functions exceeding the line limit
- Large classes: classes exceeding the method limit
- Excessive parameters: functions with too many arguments

The limits are configurable. A warning is a suggestion to review the code, not proof that something is wrong.

## Running the project

Use Python 3.10 or newer. Open a terminal in this folder (the folder containing `pyproject.toml`).

```powershell
python -m pip install -e ".[dev]"
oose-review samples/smelly_example.py --max-lines 4 --max-methods 3 --max-params 5
```

To save a JSON report:

```powershell
oose-review samples/smelly_example.py --json --output review.json
```

## Tests

```powershell
python -m pytest -q
python -m pytest --cov=code_review_assistant --cov-report=term-missing
```

## Files

- `analyzer.py`: reads the Python file and runs the checks
- `detectors.py`: the three code-smell checks
- `models.py`: settings and result data
- `reporting.py`: text and JSON reports
- `cli.py`: terminal commands
- `tests/`: automated tests
- `samples/`: example file to check
- `docs/`: diagrams and assignment documentation

## Project limits

The tool only supports Python source files. It uses simple rules, so false positives are possible. It does not automatically refactor code. Results from the initial test suite should not be confused with accuracy on real-world projects.

## Academic submission

Review and understand the project before submitting it. Declare any AI assistance accurately as required by your faculty.
