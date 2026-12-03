import ast


def analyze_detailed(source, max_lines=30, max_methods=10, max_parameters=5):
    tree = ast.parse(source)
    findings = []
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    methods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            methods.update(item for item in node.body if isinstance(item, functions))
    for node in ast.walk(tree):
        if isinstance(node, functions):
            span = node.end_lineno - node.lineno + 1
            if span > max_lines:
                findings.append(('LONG_METHOD', node.name, node.lineno, span, max_lines))
            args = node.args
            positionals = args.posonlyargs + args.args
            count = len(positionals) + len(args.kwonlyargs)
            count += int(args.vararg is not None) + int(args.kwarg is not None)
            if node in methods and positionals and positionals[0].arg in ('self', 'cls'):
                count -= 1
            if count > max_parameters:
                findings.append(('EXCESSIVE_PARAMETERS', node.name, node.lineno, count, max_parameters))
        elif isinstance(node, ast.ClassDef):
            count = sum(isinstance(item, functions) for item in node.body)
            if count > max_methods:
                findings.append(('LARGE_CLASS', node.name, node.lineno, count, max_methods))
    return sorted(findings, key=lambda x: (x[2], x[0], x[1]))


def analyze(source, max_lines=30, max_methods=10, max_parameters=5):
    return [row[:3] for row in analyze_detailed(source, max_lines, max_methods, max_parameters)]
