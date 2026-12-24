"""Exact filtering and arithmetic over CSV rows, so the model never adds rows up by hand.

A small expression language: column names, numbers, text in quotes, + - * /, comparisons, in,
and, or, not, lower(), abs() and round(). Nothing is run as Python code.
"""
import ast
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext
import operator
import re

NUMBER = re.compile(r'[+-]?[$\u20ac\u00a3]?(?:\d{1,3}(?:,\d{3})+|\d+)?(?:\.\d+)?(?:[eE][+-]?\d{1,3})?')
LOCAL_DATE = re.compile(r'\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b')
PIECE = re.compile(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|`[^`]+`|<>|[<>=!]=|=|\b(?:AND|OR|NOT|IN)\b")
MATH = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
ORDER = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
HELP = "Use columns, numbers, quoted text, + - * /, == != < <= > >=, in, and, or, not, such as kind == 'bolt' and mm > 2"


class Blank(Exception):
    """A calculation met an empty cell."""


class NotNumber(Exception):
    """A calculation met text."""


class Cell(str):
    """Text from the file. Literals written in the expression are plain str."""


def number(value):
    """Decimal, or None when the text is not a plain finite number."""
    if isinstance(value, Decimal):
        return value
    text = value.strip()
    if not text or not any(c.isdigit() for c in text) or not NUMBER.fullmatch(text):
        return None
    return Decimal(re.sub(r'[$\u20ac\u00a3,]', '', text))


def needed(value):
    found = number(value) if isinstance(value, (str, Decimal)) else None
    if found is None:
        raise Blank if isinstance(value, str) and not value.strip() else NotNumber(str(value)[:40])
    return found


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    # Quoted text means text, so an id such as '007' never equals 7.
    if isinstance(a, str) and isinstance(b, str) and not (isinstance(a, Cell) and isinstance(b, Cell)):
        return a.strip() == b.strip()
    x, y = number(a), number(b)
    return x == y if x is not None and y is not None else str(a).strip() == str(b).strip()


def ordered(op, a, b):
    """Numbers compare as numbers. Text compares alphabetically, which also sorts 2026-12-31 dates."""
    if (isinstance(a, str) and not a.strip()) or (isinstance(b, str) and not b.strip()):
        return False
    x, y = number(a), number(b)
    if x is not None and y is not None:
        return op(x, y)
    if isinstance(a, Decimal) or isinstance(b, Decimal):
        raise NotNumber(str(a if y is not None else b)[:40])
    if any(LOCAL_DATE.match(str(v).strip()) for v in (a, b)):
        raise ValueError('Dates such as 31/12/2026 do not sort as text. Only dates like 2026-12-31 can be compared with < and >')
    return op(str(a).strip(), str(b).strip())


class Expression:
    def __init__(self, text, headers, label):
        if not 0 < len(text) <= 600:
            raise ValueError(f'{label} is limited to 600 characters')
        self.headers, self.label, self.used, self.quoted = headers, label, [], {}

        def tidy(m):
            word = m[0]
            if word[0] == '`':
                key = f'column_{len(self.quoted)}_'
                self.quoted[key] = word[1:-1]
                return key
            return {'=': '==', '<>': '!=', 'AND': 'and', 'OR': 'or', 'NOT': 'not', 'IN': 'in'}.get(word, word)
        try:
            self.tree = ast.parse(PIECE.sub(tidy, text.strip()), mode='eval').body
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            raise ValueError(f'Cannot read {label}. {HELP}. Put column names with spaces or symbols in `backticks`') from exc
        # Every result already lists the total, mean, minimum and maximum.
        if label == 'value' and isinstance(self.tree, ast.Call) and isinstance(self.tree.func, ast.Name) and len(self.tree.args) == 1 \
                and self.tree.func.id.lower() in ('sum', 'total', 'avg', 'mean', 'min', 'max'):
            self.tree = self.tree.args[0]
        self.check(self.tree)

    def column(self, name):
        name = self.quoted.get(name, name).strip()
        close = [i for i, h in enumerate(self.headers) if h == name] or [i for i, h in enumerate(self.headers) if h.casefold() == name.casefold()]
        if len(close) != 1:
            raise ValueError(f'No column {name} for {self.label}. Columns: '+', '.join(self.headers)[:300]+". Put text values in quotes")
        if close[0] not in self.used:
            self.used.append(close[0])
        return close[0]

    def check(self, x):
        """Refuse anything unsupported before the first row, and resolve every column once."""
        if isinstance(x, ast.Name):
            x.at = self.column(x.id)
            return
        kinds = ((ast.Constant, lambda: type(x.value) in (int, float, str)),
                 (ast.BinOp, lambda: type(x.op) in MATH),
                 (ast.UnaryOp, lambda: isinstance(x.op, (ast.USub, ast.UAdd, ast.Not))),
                 (ast.BoolOp, lambda: True), (ast.Tuple, lambda: True), (ast.List, lambda: True),
                 (ast.Compare, lambda: all(type(o) in ORDER or isinstance(o, (ast.Eq, ast.NotEq, ast.In, ast.NotIn)) for o in x.ops)),
                 (ast.Call, lambda: isinstance(x.func, ast.Name) and not x.keywords
                  and len(x.args) in {'lower': (1,), 'abs': (1,), 'round': (1, 2)}.get(x.func.id, ())))
        if not any(isinstance(x, kind) and fine() for kind, fine in kinds):
            raise ValueError(f'Unsupported part in {self.label}. {HELP}')
        for child in ast.iter_child_nodes(x):
            if isinstance(child, ast.expr) and not (isinstance(x, ast.Call) and child is x.func):
                self.check(child)

    def run(self, row):
        def ev(x):
            if isinstance(x, ast.Constant):
                return x.value if isinstance(x.value, str) else Decimal(str(x.value))
            if isinstance(x, ast.Name):
                return Cell(row[x.at])
            if isinstance(x, ast.BinOp):
                return MATH[type(x.op)](needed(ev(x.left)), needed(ev(x.right)))
            if isinstance(x, ast.UnaryOp):
                if isinstance(x.op, ast.Not):
                    return not true(x.operand)
                value = needed(ev(x.operand))
                return -value if isinstance(x.op, ast.USub) else value
            if isinstance(x, ast.BoolOp):
                return (all if isinstance(x.op, ast.And) else any)(true(v) for v in x.values)
            if isinstance(x, (ast.Tuple, ast.List)):
                return [ev(v) for v in x.elts]
            if isinstance(x, ast.Call):
                args = [ev(a) for a in x.args]
                if x.func.id == 'lower':
                    return str(args[0]).lower()
                return abs(needed(args[0])) if x.func.id == 'abs' else round(needed(args[0]), int(needed(args[1])) if len(args) == 2 else 0)
            left = ev(x.left)
            for op, item in zip(x.ops, x.comparators):
                right = ev(item)
                if type(op) in ORDER:
                    good = ordered(ORDER[type(op)], left, right)
                elif isinstance(op, (ast.In, ast.NotIn)):
                    found = any(same(left, v) for v in right) if isinstance(right, list) else str(left) in str(right)
                    good = found == isinstance(op, ast.In)
                else:
                    good = same(left, right) == isinstance(op, ast.Eq)
                if not good:
                    return False
                left = right
            return True

        def true(x):
            value = ev(x)
            if not isinstance(value, bool):
                raise ValueError(f'{self.label} needs a comparison on each side of and, or and not. {HELP}')
            return value
        return true(self.tree) if self.label == 'where' else ev(self.tree)


def plain(value):
    """A JSON number. Whole numbers and ordinary decimals stay exact."""
    return int(value) if value == value.to_integral_value() and abs(value) < 10**18 else float(value)


def totals(values):
    if not values:
        return dict(count=0)
    total = sum(values)
    return dict(count=len(values), total=plain(total), mean=plain(total/len(values)), minimum=plain(min(values)), maximum=plain(max(values)))


def near_misses(headers, rows, where):
    """Spellings that differ only by case or spacing from the text in the filter. They are easy to miss."""
    wanted = {x.value for x in ast.walk(where.tree) if isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.strip()}
    found = {}
    for at in where.used:
        for row in rows:
            text = row[at].strip()
            for value in wanted:
                if text != value.strip() and ' '.join(text.split()).casefold() == ' '.join(value.split()).casefold():
                    key = f'{headers[at]} {text[:60]!r}'
                    found[key] = found.get(key, 0)+1
    return found


def query(headers, rows, where='', value='', group_by=''):
    """Returns the matching rows and the calculated answer."""
    test = Expression(where, headers, 'where') if where.strip() else None
    formula = Expression(value, headers, 'value') if value.strip() else None
    key = Expression('`'+group_by.strip().strip('`')+'`', headers, 'group_by') if group_by.strip() else None
    with localcontext() as ctx:
        ctx.prec = 40
        try:
            kept = [r for r in rows if test is None or test.run(r)]
        except NotNumber as exc:
            raise ValueError(f'where compares text {str(exc)!r} with a number. Check the column') from exc
        except Blank as exc:
            raise ValueError("where calculates with an empty cell. Add a condition such as qty != ''") from exc
        except (InvalidOperation, DivisionByZero, OverflowError) as exc:
            raise ValueError('where divides by zero or leaves the number range') from exc
        answer = dict(rows=len(rows), matching_rows=len(kept))
        groups, everything, blank, bad = {}, [], 0, []
        for row in kept:
            name = row[key.used[0]].strip() if key else ''
            box = groups.setdefault(name, [0, []])
            box[0] += 1
            if formula:
                try:
                    number_here = needed(formula.run(row))
                except Blank:
                    blank += 1
                except NotNumber as exc:
                    bad.append(str(exc))
                except (InvalidOperation, DivisionByZero, OverflowError):
                    bad.append('division by zero or out of range')
                else:
                    box[1].append(number_here)
                    everything.append(number_here)
        if formula:
            answer['value'] = dict(expression=value.strip(), **totals(everything))
        if blank:
            answer['skipped_empty'] = blank
        if bad:
            answer.update(skipped_not_numeric=len(bad), not_numeric_examples=list(dict.fromkeys(bad))[:4])
        if key:
            table = [dict(group=name, rows=n, **(totals(values) if formula else {})) for name, (n, values) in groups.items()]
            table.sort(key=lambda g: (-g.get('total', g['rows']), g['group']))
            answer.update(group_by=headers[key.used[0]], groups=table[:40], group_count=len(table))
    if test:
        close = near_misses(headers, rows, test)
        if close:
            answer['similar_text_treated_as_different'] = dict(sorted(close.items(), key=lambda x: -x[1])[:5])
        if not kept:
            answer['note'] = 'No row matched. Values present: '+'; '.join(
                headers[at]+' '+', '.join(repr(v[:40]) for v in list(dict.fromkeys(r[at].strip() for r in rows))[:8]) for at in test.used[:4])
    return kept, answer
