import ast

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def long_method(tree, cfg):
    for node in ast.walk(tree):
        if isinstance(node, FUNCTIONS):
            span = node.end_lineno - node.lineno + 1
            if span > cfg['max_lines']:
                yield ('LONG_METHOD', node.name, node.lineno, span, cfg['max_lines'])


def large_class(tree, cfg):
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            count = sum(isinstance(item, FUNCTIONS) for item in node.body)
            if count > cfg['max_methods']:
                yield ('LARGE_CLASS', node.name, node.lineno, count, cfg['max_methods'])


def excessive_parameters(tree, cfg):
    methods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            methods.update(item for item in node.body if isinstance(item, FUNCTIONS))
    for node in ast.walk(tree):
        if isinstance(node, FUNCTIONS):
            args = node.args
            positionals = args.posonlyargs + args.args
            count = len(positionals) + len(args.kwonlyargs)
            count += int(args.vararg is not None) + int(args.kwarg is not None)
            if node in methods and positionals and positionals[0].arg in ('self', 'cls'):
                count -= 1
            if count > cfg['max_parameters']:
                yield ('EXCESSIVE_PARAMETERS', node.name, node.lineno, count, cfg['max_parameters'])


RULES = [long_method, large_class, excessive_parameters]
