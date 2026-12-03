import ast
from pathlib import Path

from .detectors import (
    SmellDetector, LongMethodDetector, LargeClassDetector,
    ExcessiveParametersDetector, FUNCTIONS,
)
from .models import ReviewConfig, AnalysisResult


class CodeAnalyzer:
    def __init__(self, detectors=None, config=None):
        if detectors is None:
            detectors = [
                LongMethodDetector(),
                LargeClassDetector(),
                ExcessiveParametersDetector(),
            ]
        self._detectors = list(detectors)
        if not all(isinstance(detector, SmellDetector) for detector in self._detectors):
            raise TypeError("Each detector must inherit from SmellDetector")
        self._config = config if config is not None else ReviewConfig()

    def analyze(self, source, filename="<input>"):
        if not isinstance(source, str):
            raise TypeError("Source must be a string")
        try:
            tree = ast.parse(source, filename=filename)
        except SyntaxError as error:
            raise ValueError(
                f"Invalid Python syntax at line {error.lineno}: {error.msg}"
            ) from error

        functions = sum(isinstance(item, FUNCTIONS) for item in ast.walk(tree))
        classes = sum(isinstance(item, ast.ClassDef) for item in ast.walk(tree))
        result = AnalysisResult(filename, metrics={
            "source_lines": len(source.splitlines()),
            "functions": functions,
            "classes": classes,
            "detectors": len(self._detectors),
        })

        for detector in self._detectors:
            result.findings.extend(detector.detect(tree, self._config))
        result.findings.sort(key=lambda item: (item.line, item.rule_id, item.symbol))
        return result

    def analyze_file(self, path):
        file = Path(path)
        if file.suffix.lower() != ".py":
            raise ValueError("Only .py files can be analyzed")
        source = file.read_text(encoding="utf-8")
        return self.analyze(source, str(file))

