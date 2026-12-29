"""Function boundaries for local retrieval. Grammar wheels are optional."""
import functools
import importlib
from pathlib import Path
import re
import sys

LANGUAGES = {'.'+ext: language for language, names in {
    'javascript': 'js jsx mjs cjs', 'typescript': 'ts mts cts', 'tsx': 'tsx',
    'cpp': 'cc cpp cxx hh hpp hxx ino', 'c': 'c h', 'go': 'go', 'java': 'java',
    'c_sharp': 'cs', 'rust': 'rs',
}.items() for ext in names.split()}
LIB = Path(__file__).resolve().parents[2]/'work'/'source-parsers'
if LIB.is_dir() and str(LIB) not in sys.path:
    sys.path.append(str(LIB))


@functools.lru_cache(maxsize=12)
def grammar(language):
    try:
        ts = importlib.import_module('tree_sitter')
        pkg = 'typescript' if language == 'tsx' else language
        module = importlib.import_module('tree_sitter_'+pkg)
        factory = 'language_'+language if pkg == 'typescript' else 'language'
        return ts.Language(getattr(module, factory)())
    except (ImportError, AttributeError, TypeError, ValueError, OSError):
        return None


def parsed_marks(language, text):
    """Use declarations, not local variables or control statements, as chunk starts."""
    from tree_sitter import Parser
    root = Parser(language).parse(text.encode('utf8')).root_node
    stack = [root]
    result = {}
    while stack:
        node = stack.pop()
        kind = node.type
        name = node.child_by_field_name('name')
        if kind == 'function_definition':
            declarator = node.child_by_field_name('declarator')
            while declarator is not None:
                name = declarator
                declarator = declarator.child_by_field_name('declarator')
        elif kind == 'variable_declarator':
            if node.parent.parent.type not in ('program', 'export_statement'):
                continue
        elif kind in ('class_declaration','class_specifier','struct_specifier','interface_declaration','struct_item','enum_item'):
            if name is not None:
                result[node.start_point.row+1] = name.text.decode()[:80]
            stack.extend(reversed(node.named_children))
            continue
        elif kind not in ('function_declaration','generator_function_declaration','method_definition',
                          'method_declaration','constructor_declaration','function_item'):
            stack.extend(reversed(node.named_children))
            continue
        if name is not None:
            result[node.start_point.row+1] = name.text.decode()[:80]
    return sorted(result.items())


# Preserve newlines while masking braces in comments and common string literals.
_MASK = re.compile(r'''//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`''')
_NAME = r'[A-Za-z_$][\w$]*'
_CLASS = re.compile(r'^(?:[\w]+\s+)*(?:class|struct|interface|enum|impl)\s+('+_NAME+r')')
_FUNCTION = re.compile(r'^(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s*\*?|func(?:\s*\([^)]*\))?|fn)\s+('+_NAME+r')')
_VARIABLE = re.compile(r'^(?:export\s+)?(?:const|let|var)\s+('+_NAME+r')\s*=')
_METHOD = re.compile(r'('+_NAME+r')\s*(?:<[^;{}()]+>)?\s*\([^;{}]*\)\s*(?:const\s*)?(?:noexcept\s*)?(?:throws\s+[\w., ]+)?(?:\{|$)')
_CONTROL = set('if for switch while try catch finally else do lock using return throw new sizeof'.split())


def portable_marks(text):
    """Conservative declaration scan for machines without compiled grammars."""
    clean = _MASK.sub(lambda m: '\n'*m.group().count('\n'), text)
    depth = 0
    body = None
    marks = []
    lines = clean.split('\n')
    for idx, raw in enumerate(lines):
        line = raw.strip()
        if body is None and line and len(line) <= 2048:
            match = _CLASS.match(line)
            if match:
                marks.append((idx+1, match[1]))
            else:
                match = _FUNCTION.match(line) or _VARIABLE.match(line)
                if not match and '(' in line and line.split()[0] not in _CONTROL:
                    match = _METHOD.search(line)
                    if match and (match[1] in _CONTROL or ('{' not in line and
                           (idx+1 == len(lines) or not lines[idx+1].lstrip().startswith('{')))):
                        match = None
                if match:
                    marks.append((idx+1, match[1]))
                    if '{' in line or (idx+1 < len(lines) and lines[idx+1].lstrip().startswith('{')):
                        body = depth
        depth = max(0, depth + raw.count('{') - raw.count('}'))
        if body is not None and depth <= body and ('{' in raw or '}' in raw):
            body = None
    return marks


def marks(ext, text):
    lang = grammar(LANGUAGES[ext])
    if lang is not None:
        try:
            found = parsed_marks(lang, text)
            if found:
                return found
        except (ValueError, TypeError, AttributeError, RecursionError):
            pass
    return portable_marks(text)
