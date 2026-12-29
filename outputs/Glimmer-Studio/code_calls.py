"""Best-effort static Python call sites on the same redacted text used for project search."""
import ast
from collections import defaultdict
from pathlib import PurePosixPath


def module_name(path):
    return '.'.join(PurePosixPath(path).with_suffix('').parts).removesuffix('.__init__')


def imports(tree, module):
    result = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for item in node.names:
                head = item.name.partition('.')[0]
                result[item.asname or head] = item.name if item.asname else head
        elif isinstance(node, ast.ImportFrom):
            prefix = module.split('.')[:-node.level] if node.level else []
            if node.module:
                prefix.append(node.module)
            for item in node.names:
                result[item.asname or item.name] = '.'.join(prefix + [item.name])
    return result


def index(files):
    """Map lexical calls to names, without importing the project or resolving dynamic dispatch."""
    incoming = defaultdict(list)
    count = 0
    for path, text in files.items():
        if not path.endswith('.py') or '(' not in text:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError, RecursionError, OverflowError):
            continue
        module = module_name(path)
        aliases = imports(tree, module)
        local = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
        stack = [(tree, '', 'module')]
        while stack:
            node, cls, fn = stack.pop()
            if isinstance(node, ast.ClassDef):
                cls, fn = node.name, node.name
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn = (cls+'.' if cls else '') + node.name
            elif isinstance(node, ast.Call):
                head, suffix = node.func, []
                while isinstance(head, ast.Attribute) and len(suffix) < 8:
                    suffix.append(head.attr)
                    head = head.value
                if isinstance(head, ast.Name):
                    name = head.id
                    if cls and name in ('self','cls'):
                        target = module+'.'+cls
                    elif name in local:
                        target = module+'.'+name
                    else:
                        target = aliases.get(name)
                    if target:
                        key = '.'.join([target, *reversed(suffix)])
                        if len(incoming[key]) < 32:
                            incoming[key].append((path, node.lineno, fn))
                            count += 1
                            if count >= 50000:
                                return incoming
            stack.extend((child, cls, fn) for child in reversed(list(ast.iter_child_nodes(node))))
    return incoming


def related(results, folder, files, cache):
    if not folder:
        return []
    targets = list(dict.fromkeys(
        module_name(r['file'].removeprefix(folder+'/'))+'.'+r['symbol']
        for r in results if r['file'].endswith('.py') and r['symbol'] and r['symbol'] != 'module'))
    if not targets:
        return []
    if 'calls' not in cache:
        cache['calls'] = index(files)
    hints = []
    for key in targets:
        for path, line, caller in cache['calls'].get(key, []):
            hints.append(dict(target=key, file=folder+'/'+path, line=line, caller=caller))
            if len(hints) == 6:
                return hints
    return hints
