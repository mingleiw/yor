KW = {"SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET",
      "AND", "OR", "NOT", "COUNT", "SUM", "MIN", "MAX"}
LIM = 10 ** 18
CMPS = ("=", "<>", "<", "<=", ">", ">=")


class _Syn(Exception):
    def __init__(self, pos):
        self.pos = pos


class _Ovf(Exception):
    pass


def _tokenize(s):
    toks = []
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch == ' ':
            i += 1
            continue
        if '0' <= ch <= '9':
            j = i
            while j < n and '0' <= s[j] <= '9':
                j += 1
            toks.append(('num', int(s[i:j]), i))
            i = j
        elif 'a' <= ch <= 'z':
            j = i
            while j < n and 'a' <= s[j] <= 'z':
                j += 1
            toks.append(('id', s[i:j], i))
            i = j
        elif 'A' <= ch <= 'Z':
            j = i
            while j < n and 'A' <= s[j] <= 'Z':
                j += 1
            w = s[i:j]
            if w in KW:
                toks.append(('kw', w, i))
                i = j
            else:
                toks.append(('bad', None, i))
                break
        elif s[i:i + 2] in ('<=', '>=', '<>'):
            toks.append(('sym', s[i:i + 2], i))
            i += 2
        elif ch in ',()*+-=<>':
            toks.append(('sym', ch, i))
            i += 1
        else:
            toks.append(('bad', None, i))
            break
    return toks


class _Parser:
    def __init__(self, toks, n):
        self.t = toks
        self.i = 0
        self.n = n

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def fail(self):
        tok = self.peek()
        raise _Syn(tok[2] if tok is not None else self.n)

    def is_(self, kind, val=None):
        tok = self.peek()
        return tok is not None and tok[0] == kind and (val is None or tok[1] == val)

    def expect(self, kind, val=None):
        if not self.is_(kind, val):
            self.fail()
        tok = self.t[self.i]
        self.i += 1
        return tok

    def accept(self, kind, val=None):
        if self.is_(kind, val):
            self.i += 1
            return True
        return False

    def query(self):
        self.expect('kw', 'SELECT')
        if self.accept('sym', '*'):
            sel = '*'
        else:
            sel = [self.item()]
            while self.accept('sym', ','):
                sel.append(self.item())
        where = None
        if self.accept('kw', 'WHERE'):
            where = self.cond()
        group = None
        if self.accept('kw', 'GROUP'):
            self.expect('kw', 'BY')
            group = [self.expect('id')[1]]
            while self.accept('sym', ','):
                group.append(self.expect('id')[1])
        order = []
        if self.accept('kw', 'ORDER'):
            self.expect('kw', 'BY')
            order.append(self.okey())
            while self.accept('sym', ','):
                order.append(self.okey())
        limit = offset = None
        if self.accept('kw', 'LIMIT'):
            limit = self.expect('num')[1]
            if self.accept('kw', 'OFFSET'):
                offset = self.expect('num')[1]
        if self.peek() is not None:
            self.fail()
        return sel, where, group, order, limit, offset

    def okey(self):
        num = self.expect('num')[1]
        desc = False
        if self.accept('kw', 'ASC'):
            desc = False
        elif self.accept('kw', 'DESC'):
            desc = True
        return num, desc

    def item(self):
        if self.accept('kw', 'COUNT'):
            self.expect('sym', '(')
            self.expect('sym', '*')
            self.expect('sym', ')')
            return ('count',)
        for agg in ('SUM', 'MIN', 'MAX'):
            if self.accept('kw', agg):
                self.expect('sym', '(')
                e = self.expr()
                self.expect('sym', ')')
                return (agg.lower(), e)
        return ('expr', self.expr())

    def cond(self):
        c = self.conj()
        while self.accept('kw', 'OR'):
            c = ('or', c, self.conj())
        return c

    def conj(self):
        c = self.neg()
        while self.accept('kw', 'AND'):
            c = ('and', c, self.neg())
        return c

    def neg(self):
        if self.accept('kw', 'NOT'):
            return ('not', self.neg())
        if self.accept('sym', '('):
            c = self.cond()
            self.expect('sym', ')')
            return c
        l = self.expr()
        tok = self.peek()
        if tok is None or tok[0] != 'sym' or tok[1] not in CMPS:
            self.fail()
        self.i += 1
        r = self.expr()
        return ('cmp', tok[1], l, r)

    def expr(self):
        e = self.term()
        while True:
            if self.accept('sym', '+'):
                e = ('add', e, self.term())
            elif self.accept('sym', '-'):
                e = ('sub', e, self.term())
            else:
                return e

    def term(self):
        e = self.factor()
        while self.accept('sym', '*'):
            e = ('mul', e, self.factor())
        return e

    def factor(self):
        if self.accept('sym', '-'):
            return ('neg', self.factor())
        if self.is_('num'):
            return ('num', self.expect('num')[1])
        if self.is_('id'):
            return ('id', self.expect('id')[1])
        self.fail()


def _chk(x):
    if x < -LIM or x > LIM:
        raise _Ovf()
    return x


def _ev(e, row, idx):
    k = e[0]
    if k == 'num':
        return e[1]
    if k == 'id':
        return row[idx[e[1]]]
    if k == 'neg':
        return _chk(-_ev(e[1], row, idx))
    a = _ev(e[1], row, idx)
    b = _ev(e[2], row, idx)
    if k == 'add':
        return _chk(a + b)
    if k == 'sub':
        return _chk(a - b)
    return _chk(a * b)


def _evc(c, row, idx):
    k = c[0]
    if k == 'or':
        a = _evc(c[1], row, idx)
        b = _evc(c[2], row, idx)
        return a or b
    if k == 'and':
        a = _evc(c[1], row, idx)
        b = _evc(c[2], row, idx)
        return a and b
    if k == 'not':
        return not _evc(c[1], row, idx)
    op = c[1]
    a = _ev(c[2], row, idx)
    b = _ev(c[3], row, idx)
    if op == '=':
        return a == b
    if op == '<>':
        return a != b
    if op == '<':
        return a < b
    if op == '<=':
        return a <= b
    if op == '>':
        return a > b
    return a >= b


def sql_query(table: list[int], q: list[int]) -> list[int]:
    s = ''.join(chr(x) for x in q)
    toks = _tokenize(s)
    try:
        sel, where, group, order, limit, offset = _Parser(toks, len(s)).query()
    except _Syn as e:
        return [-1, e.pos]
    c = table[0]
    cols = [chr(97 + i) for i in range(c)]
    idx = {name: i for i, name in enumerate(cols)}
    errs = set()
    for tok in toks:
        if tok[0] == 'id' and tok[1] not in idx:
            errs.add(1)
        if tok[0] == 'num' and tok[1] > 1000000:
            errs.add(4)
    agg = group is not None or (sel != '*' and any(it[0] != 'expr' for it in sel))
    if agg:
        if sel == '*':
            errs.add(2)
        else:
            gb = set(group or [])
            for it in sel:
                if it[0] == 'expr' and not (it[1][0] == 'id' and it[1][1] in gb):
                    errs.add(2)
    k = c if sel == '*' else len(sel)
    for num, _ in order:
        if num == 0 or num > k:
            errs.add(3)
    if errs:
        return [-2, min(errs)]

    vals = table[1:]
    rows = [vals[i:i + c] for i in range(0, len(vals) - len(vals) % c if c else 0, c)]
    try:
        kept = []
        for r in rows:
            if where is None or _evc(where, r, idx):
                kept.append(r)
        if not agg:
            if sel == '*':
                res = [list(r) for r in kept]
            else:
                res = [[_ev(it[1], r, idx) for it in sel] for r in kept]
        else:
            if group:
                gmap = {}
                for r in kept:
                    key = tuple(r[idx[g]] for g in group)
                    gmap.setdefault(key, []).append(r)
                groups = list(gmap.values())
            else:
                groups = [kept]
            res = []
            for g in groups:
                out = []
                for it in sel:
                    kind = it[0]
                    if kind == 'count':
                        out.append(len(g))
                    elif kind == 'sum':
                        tot = 0
                        for r in g:
                            tot = _chk(tot + _ev(it[1], r, idx))
                        out.append(tot)
                    elif kind in ('min', 'max'):
                        vs = [_ev(it[1], r, idx) for r in g]
                        out.append((min(vs) if kind == 'min' else max(vs)) if vs else 0)
                    else:
                        out.append(g[0][idx[it[1][1]]])
                res.append(out)
    except _Ovf:
        return [-3]
    for num, desc in reversed(order):
        res.sort(key=lambda r, j=num - 1: r[j], reverse=desc)
    if offset:
        res = res[offset:]
    if limit is not None:
        res = res[:limit]
    flat = [k, len(res)]
    for r in res:
        flat.extend(r)
    return flat
