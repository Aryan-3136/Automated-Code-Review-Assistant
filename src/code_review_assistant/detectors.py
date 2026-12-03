import ast
from abc import ABC, abstractmethod

from .models import Finding, ReviewConfig


FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


class SmellDetector(ABC):
    @abstractmethod
    def detect(self, tree: ast.AST, config: ReviewConfig) -> list[Finding]:
        pass


class LongMethodDetector(SmellDetector):
    def detect(self, tree, config):
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, FUNCTIONS):
                continue
            line_count = node.end_lineno - node.lineno + 1
            if line_count > config.max_function_lines:
                findings.append(Finding(
                    "LONG_METHOD", "Long Method", node.name, node.lineno,
                    line_count, config.max_function_lines,
                    "Split this function into smaller functions.",
                ))
        return findings


class LargeClassDetector(SmellDetector):
    def detect(self, tree, config):
        findings = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            method_count = sum(isinstance(item, FUNCTIONS) for item in node.body)
            if method_count > config.max_class_methods:
                findings.append(Finding(
                    "LARGE_CLASS", "Large Class", node.name, node.lineno,
                    method_count, config.max_class_methods,
                    "Consider splitting this class by responsibility.",
                ))
        return findings


class ExcessiveParametersDetector(SmellDetector):
    def detect(self, tree, config):
        findings = []
        methods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods.update(item for item in node.body if isinstance(item, FUNCTIONS))

        for node in ast.walk(tree):
            if not isinstance(node, FUNCTIONS):
                continue
            args = node.args
            parameters = args.posonlyargs + args.args
            count = len(parameters) + len(args.kwonlyargs)
            count += int(args.vararg is not None) + int(args.kwarg is not None)

            if node in methods and parameters and parameters[0].arg in ("self", "cls"):
                count -= 1

            if count > config.max_parameters:
                findings.append(Finding(
                    "EXCESSIVE_PARAMETERS", "Excessive Parameters", node.name,
                    node.lineno, count, config.max_parameters,
                    "Group related parameters or simplify this function.",
                ))
        return findings
 
