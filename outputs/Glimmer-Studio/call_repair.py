"""Accept obvious variants of a tool call instead of spending a model turn on the correction.

Only renames, wrapping and unwrapping. Values are never invented or guessed.
"""
import json

NAMES = {
    'file': ('path', 'filename', 'file_path', 'filepath', 'file_name'),
    'first_line': ('start_line', 'from_line'),
    'first_column': ('start_column',),
    'end_line': ('to_line',),
    'stores': ('domains',),
    'files': ('paths', 'file_paths', 'filenames'),
    'folder': ('cwd', 'path', 'dir', 'directory', 'folder_path', 'project_folder', 'project_path', 'file_path'),
    'commands': ('command', 'cmd', 'cmds'),
    'edits': ('changes', 'patches', 'edit', 'replacements'),
    'expression': ('expr', 'formula', 'calculation', 'query'),
    'query': ('search', 'q', 'text', 'pattern', 'search_term'),
    'safe_search': ('safesearch', 'safeSearch'),
    'topic': ('query', 'q', 'question', 'subject'),
    'repository': ('repo', 'url', 'repo_name'),
    'timeout_seconds': ('timeout', 'timeout_s'),
    'input_text': ('stdin', 'input'),
    'old_text': ('old', 'old_string', 'find'),
    'new_text': ('new', 'new_string', 'replace'),
    'project': ('project_name', 'name'),
    'where': ('filter', 'condition', 'query'),
    'value': ('expression', 'formula', 'sum'),
    'group_by': ('groupby', 'by'),
    'break_code': ('mutation', 'mutations', 'break_edits'),
}
EDIT = {'file': ('path', 'filename', 'file_path'), 'old': ('old_text', 'old_string', 'old_str', 'find', 'search'),
        'new': ('new_text', 'new_string', 'new_str', 'replace', 'replacement'), 'content': ('contents', 'text', 'body')}


def _rename(data, table, allowed):
    changed = 0
    for target, others in table.items():
        if target not in allowed or target in data:
            continue
        found = [x for x in others if x in data and x not in allowed]
        if len(found) == 1:
            data[target] = data.pop(found[0])
            changed += 1
    return changed


def _wants(spec):
    kinds = [spec]+list(spec.get('anyOf', []))
    listed = next((k for k in kinds if k.get('type') == 'array'), None)
    return (listed.get('items') or {}).get('type', '') if listed else None


def repair(arguments, properties):
    """Returns the corrected arguments and how many corrections were made."""
    if not isinstance(arguments, dict):
        return arguments, 0
    data = dict(arguments)
    # Some models wrap the call in one extra level.
    if len(data) == 1:
        key, inner = next(iter(data.items()))
        if key in ('arguments', 'args', 'parameters', 'params', 'input') and key not in properties and isinstance(inner, dict):
            data = dict(inner)
    changed = int(data.keys() != arguments.keys())
    changed += _rename(data, NAMES, properties)
    if data.get('kind') == 'plate' and 'parameters' in properties and isinstance(data.get('parameters'), dict):
        plate = dict(data['parameters'])
        aliases = {'height': ('thickness',), 'radius': ('corner_radius',)}
        changed += _rename(plate, aliases, aliases)
        if 'hole_transform' in data and 'hole_transform' not in plate:
            plate['hole_transform'] = data.pop('hole_transform')
            changed += 1
        data['parameters'] = plate
    for name, value in list(data.items()):
        spec = properties.get(name)
        if spec is None:
            continue
        item = _wants(spec)
        if item is None:
            continue
        if isinstance(value, str) and value.strip():
            try:
                parsed = json.loads(value)
            except (ValueError, RecursionError):
                parsed = None
            if isinstance(parsed, list):
                # MCP already decodes ordinary arrays. Normalize nested edit aliases too.
                if name in ('edits', 'break_code'):
                    data[name] = parsed
                    changed += 1
                continue
            if isinstance(parsed, dict) and item == 'object':
                data[name] = [parsed]
                changed += 1
            elif item == 'string':
                data[name] = [value]
                changed += 1
        elif isinstance(value, dict) and item == 'object':
            data[name] = [value]
            changed += 1
        elif type(value) in (int, float) and item in ('integer', 'number'):
            data[name] = [value]
            changed += 1
    for name in ('edits', 'break_code'):
        if not isinstance(data.get(name), list):
            continue
        fixed = []
        for edit in data[name]:
            if isinstance(edit, dict):
                edit = dict(edit)
                count = _rename(edit, EDIT, EDIT.keys())
                # Models often send both forms with one left empty.
                if edit.get('content') is None and 'content' in edit:
                    edit.pop('content')
                if edit.get('delete') is False:
                    edit.pop('delete')
                changed += count
            fixed.append(edit)
        data[name] = fixed
    return data, changed


def explain_arguments(error, properties, required):
    """One short line instead of a validation dump."""
    problems = []
    for item in error.errors()[:4]:
        where = '.'.join(str(x) for x in item['loc'])
        problems.append(f"{where}: {item['msg'].removeprefix('Input should be ').removeprefix('Value error, ')}"
                        if item['type'] != 'missing' else f'{where} is required')

    def kind(spec):
        inner = _wants(spec)
        return f'list of {inner or "values"}' if inner is not None else '/'.join(map(str, spec['enum'])) if 'enum' in spec else spec.get('type', 'value')
    shape = ', '.join(name+(' (required, ' if name in required else ' (')+kind(spec)+')' for name, spec in list(properties.items())[:12])
    return 'Argument problem. '+'; '.join(problems)+'. This tool takes '+shape
