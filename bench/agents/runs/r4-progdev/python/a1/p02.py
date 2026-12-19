import sys

sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

_COLS = 'ABCDEF'
_ROWS = '123456'
_FUNCS = ('SUM', 'MIN', 'MAX', 'IF')
_DIG = '0123456789'
_UP = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
_LIM = 10 ** 15


def _is_cell(s):
    return len(s) == 2 and s[0] in _COLS and s[1] in _ROWS


class _Bad(Exception):
    pass


def _tokenize(s):
    toks = []
    i = 0
    L = len(s)
    while i < L:
        c = s[i]
        if c == ' ':
            i += 1
        elif c in _DIG:
            j = i
            while j < L and s[j] in _DIG:
                j += 1
            if j - i > 15:
                return None
            toks.append(('num', int(s[i:j])))
            i = j
        elif c in _UP:
            j = i
            while j < L and (s[j] in _UP or s[j] in _DIG):
                j += 1
            w = s[i:j]
            if _is_cell(w):
                toks.append(('cell', w))
            elif w in _FUNCS:
                toks.append(('kw', w))
            else:
                return None
            i = j
        elif c in '+-*/(),:':
            toks.append(('sym', c))
            i += 1
        else:
            return None
    return toks


def _range_cells(p, q):
    c1, c2 = sorted((_COLS.index(p[0]), _COLS.index(q[0])))
    r1, r2 = sorted((int(p[1]), int(q[1])))
    return [_COLS[c] + str(r) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def expect(self, sym):
        if self.peek() != ('sym', sym):
            raise _Bad()
        self.i += 1

    def expr(self):
        a = self.term()
        while self.peek() in (('sym', '+'), ('sym', '-')):
            op = self.t[self.i][1]
            self.i += 1
            b = self.term()
            a = ('bin', op, a, b)
        return a

    def term(self):
        a = self.unary()
        while self.peek() in (('sym', '*'), ('sym', '/')):
            op = self.t[self.i][1]
            self.i += 1
            b = self.unary()
            a = ('bin', op, a, b)
        return a

    def unary(self):
        if self.peek() == ('sym', '-'):
            self.i += 1
            return ('neg', self.unary())
        return self.primary()

    def primary(self):
        t = self.peek()
        if t is None:
            raise _Bad()
        if t[0] == 'num':
            self.i += 1
            return ('num', t[1])
        if t[0] == 'cell':
            self.i += 1
            return ('cell', t[1])
        if t == ('sym', '('):
            self.i += 1
            e = self.expr()
            self.expect(')')
            return e
        if t[0] == 'kw':
            self.i += 1
            self.expect('(')
            if t[1] == 'IF':
                c = self.expr()
                self.expect(',')
                a = self.expr()
                self.expect(',')
                b = self.expr()
                self.expect(')')
                return ('if', c, a, b)
            items = [self.item()]
            while self.peek() == ('sym', ','):
                self.i += 1
                items.append(self.item())
            self.expect(')')
            return ('fn', t[1], items)
        raise _Bad()

    def item(self):
        t = self.peek()
        if t is not None and t[0] == 'cell' and self.peek(1) == ('sym', ':'):
            self.i += 2
            q = self.peek()
            if q is None or q[0] != 'cell':
                raise _Bad()
            self.i += 1
            return ('range', _range_cells(t[1], q[1]))
        return ('expr', self.expr())


def _parse(text):
    toks = _tokenize(text)
    if toks is None:
        return None
    p = _Parser(toks)
    try:
        e = p.expr()
    except _Bad:
        return None
    if p.i != len(toks):
        return None
    return e


def _refs(node, acc):
    k = node[0]
    if k == 'cell':
        acc.add(node[1])
    elif k == 'neg':
        _refs(node[1], acc)
    elif k == 'bin':
        _refs(node[2], acc)
        _refs(node[3], acc)
    elif k == 'if':
        for x in node[1:]:
            _refs(x, acc)
    elif k == 'fn':
        for it in node[2]:
            if it[0] == 'range':
                acc.update(it[1])
            else:
                _refs(it[1], acc)


def _chk(v):
    return ('n', v) if -_LIM <= v <= _LIM else ('e', 3)


def spreadsheet(src: list[int]) -> list[int]:
    text = ''.join(chr(c) for c in src)
    asts = {}
    for lineno, line in enumerate(text.split('\n'), 1):
        if line.strip(' ') == '':
            continue
        k = line.find('=')
        if k < 0:
            return [-1, lineno, 1]
        name = line[:k].strip(' ')
        if not _is_cell(name):
            return [-1, lineno, 1]
        if name in asts:
            return [-1, lineno, 2]
        e = _parse(line[k + 1:])
        if e is None:
            return [-1, lineno, 3]
        asts[name] = e

    succ = {}
    for name, e in asts.items():
        acc = set()
        _refs(e, acc)
        succ[name] = [c for c in acc if c in asts]

    in_cycle = set()
    for x in asts:
        seen = set()
        stack = list(succ[x])
        while stack:
            y = stack.pop()
            if y == x:
                in_cycle.add(x)
                break
            if y in seen:
                continue
            seen.add(y)
            stack.extend(succ[y])

    memo = {}

    def cell_val(c):
        if c not in asts:
            return ('n', 0)
        if c in in_cycle:
            return ('e', 1)
        if c not in memo:
            memo[c] = ev(asts[c])
        return memo[c]

    def ev(node):
        k = node[0]
        if k == 'num':
            return ('n', node[1])
        if k == 'cell':
            return cell_val(node[1])
        if k == 'neg':
            u = ev(node[1])
            return u if u[0] == 'e' else ('n', -u[1])
        if k == 'bin':
            op = node[1]
            a = ev(node[2])
            b = ev(node[3])
            if a[0] == 'e':
                return a
            if b[0] == 'e':
                return b
            x, y = a[1], b[1]
            if op == '+':
                return _chk(x + y)
            if op == '-':
                return _chk(x - y)
            if op == '*':
                return _chk(x * y)
            if y == 0:
                return ('e', 2)
            return _chk(x // y)
        if k == 'if':
            c = ev(node[1])
            if c[0] == 'e':
                return c
            return ev(node[2]) if c[1] != 0 else ev(node[3])
        if k == 'fn':
            vals = []
            for it in node[2]:
                if it[0] == 'range':
                    vals.extend(cell_val(c) for c in it[1])
                else:
                    vals.append(ev(it[1]))
            for v in vals:
                if v[0] == 'e':
                    return v
            nums = [v[1] for v in vals]
            if node[1] == 'SUM':
                return _chk(sum(nums))
            if node[1] == 'MIN':
                return ('n', min(nums))
            return ('n', max(nums))
        raise AssertionError(node)

    res = []
    for r in _ROWS:
        for c in _COLS:
            name = c + r
            if name not in asts:
                res += [0, 0]
            else:
                v = cell_val(name)
                res += [1, v[1]] if v[0] == 'n' else [2, v[1]]
    return res
