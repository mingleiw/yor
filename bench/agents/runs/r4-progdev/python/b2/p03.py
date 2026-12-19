KEYWORDS = {"SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT",
            "OFFSET", "AND", "OR", "NOT", "COUNT", "SUM", "MIN", "MAX"}
SYMS1 = set(",()*+-=<>")
CMPS = {"=", "<>", "<", "<=", ">", ">="}
LIM = 10 ** 18


class _SynErr(Exception):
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
            toks.append(('NUM', int(s[i:j]), i))
            i = j
        elif 'a' <= ch <= 'z':
            j = i
            while j < n and 'a' <= s[j] <= 'z':
                j += 1
            toks.append(('ID', s[i:j], i))
            i = j
        elif 'A' <= ch <= 'Z':
            j = i
            while j < n and 'A' <= s[j] <= 'Z':
                j += 1
            w = s[i:j]
            if w in KEYWORDS:
                toks.append((w, w, i))
                i = j
            else:
                toks.append(('INV', None, i))
                break
        elif s[i:i + 2] in ("<=", ">=", "<>"):
            toks.append((s[i:i + 2], s[i:i + 2], i))
            i += 2
        elif ch in SYMS1:
            toks.append((ch, ch, i))
            i += 1
        else:
            toks.append(('INV', None, i))
            break
    toks.append(('EOF', None, n))
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def kind(self):
        return self.t[self.i][0]

    def fail(self):
        raise _SynErr(self.t[self.i][2])

    def expect(self, k):
        if self.kind() != k:
            self.fail()
        tok = self.t[self.i]
        self.i += 1
        return tok

    def accept(self, k):
        if self.kind() == k:
            self.i += 1
            return True
        return False

    def query(self):
        self.expect('SELECT')
        sel = self.select()
        where = None
        group = None
        order = []
        limit = None
        offset = None
        if self.accept('WHERE'):
            where = self.cond()
        if self.accept('GROUP'):
            self.expect('BY')
            group = [self.expect('ID')[1]]
            while self.accept(','):
                group.append(self.expect('ID')[1])
        if self.accept('ORDER'):
            self.expect('BY')
            order.append(self.okey())
            while self.accept(','):
                order.append(self.okey())
        if self.accept('LIMIT'):
            limit = self.expect('NUM')[1]
            if self.accept('OFFSET'):
                offset = self.expect('NUM')[1]
        self.expect('EOF')
        return sel, where, group, order, limit, offset

    def select(self):
        if self.accept('*'):
            return None
        items = [self.item()]
        while self.accept(','):
            items.append(self.item())
        return items

    def item(self):
        k = self.kind()
        if k == 'COUNT':
            self.i += 1
            self.expect('(')
            self.expect('*')
            self.expect(')')
            return ('count',)
        if k in ('SUM', 'MIN', 'MAX'):
            self.i += 1
            self.expect('(')
            e = self.expr()
            self.expect(')')
            return ('agg', k, e)
        return ('expr', self.expr())

    def okey(self):
        num = self.expect('NUM')[1]
        desc = False
        if self.accept('DESC'):
            desc = True
        else:
            self.accept('ASC')
        return (num, desc)

    def cond(self):
        parts = [self.conj()]
        while self.accept('OR'):
            parts.append(self.conj())
        return ('or', parts) if len(parts) > 1 else parts[0]

    def conj(self):
        parts = [self.neg()]
        while self.accept('AND'):
            parts.append(self.neg())
        return ('and', parts) if len(parts) > 1 else parts[0]

    def neg(self):
        if self.accept('NOT'):
            return ('not', self.neg())
        if self.accept('('):
            c = self.cond()
            self.expect(')')
            return c
        l = self.expr()
        k = self.kind()
        if k not in CMPS:
            self.fail()
        self.i += 1
        r = self.expr()
        return ('cmp', k, l, r)

    def expr(self):
        e = self.term()
        while self.kind() in ('+', '-'):
            op = self.kind()
            self.i += 1
            e = ('bin', op, e, self.term())
        return e

    def term(self):
        e = self.factor()
        while self.kind() == '*':
            self.i += 1
            e = ('bin', '*', e, self.factor())
        return e

    def factor(self):
        k = self.kind()
        if k == '-':
            self.i += 1
            return ('neg', self.factor())
        if k == 'NUM':
            v = self.t[self.i][1]
            self.i += 1
            return ('num', v)
        if k == 'ID':
            v = self.t[self.i][1]
            self.i += 1
            return ('id', v)
        self.fail()


def _chk(v):
    if v < -LIM or v > LIM:
        raise _Ovf()
    return v


def _ev(e, row):
    t = e[0]
    if t == 'num':
        return e[1]
    if t == 'id':
        return row[ord(e[1]) - 97]
    if t == 'neg':
        return _chk(-_ev(e[1], row))
    l = _ev(e[2], row)
    r = _ev(e[3], row)
    op = e[1]
    if op == '+':
        return _chk(l + r)
    if op == '-':
        return _chk(l - r)
    return _chk(l * r)


def _evc(c, row):
    t = c[0]
    if t == 'or':
        vals = [_evc(x, row) for x in c[1]]
        return any(vals)
    if t == 'and':
        vals = [_evc(x, row) for x in c[1]]
        return all(vals)
    if t == 'not':
        return not _evc(c[1], row)
    op = c[1]
    l = _ev(c[2], row)
    r = _ev(c[3], row)
    if op == '=':
        return l == r
    if op == '<>':
        return l != r
    if op == '<':
        return l < r
    if op == '<=':
        return l <= r
    if op == '>':
        return l > r
    return l >= r


def sql_query(table: list[int], q: list[int]) -> list[int]:
    s = ''.join(chr(x) for x in q)
    toks = _tokenize(s)
    try:
        sel, where, group, order, limit, offset = _Parser(toks).query()
    except _SynErr as ex:
        return [-1, ex.pos]

    c = table[0]
    cols = {chr(97 + i) for i in range(c)}
    errs = []
    if any(tk[0] == 'ID' and tk[1] not in cols for tk in toks):
        errs.append(1)
    is_agg = group is not None or (sel is not None and any(it[0] != 'expr' for it in sel))
    gset = set(group) if group else set()
    if is_agg:
        if sel is None:
            errs.append(2)
        elif any(it[0] == 'expr' and not (it[1][0] == 'id' and it[1][1] in gset) for it in sel):
            errs.append(2)
    k = c if sel is None else len(sel)
    if any(num == 0 or num > k for num, _ in order):
        errs.append(3)
    if any(tk[0] == 'NUM' and tk[1] > 1000000 for tk in toks):
        errs.append(4)
    if errs:
        return [-2, min(errs)]

    nrows = (len(table) - 1) // c
    rows = [table[1 + i * c:1 + (i + 1) * c] for i in range(nrows)]
    try:
        if where is not None:
            flags = [_evc(where, r) for r in rows]
            kept = [r for r, f in zip(rows, flags) if f]
        else:
            kept = list(rows)
        res = []
        if not is_agg:
            for r in kept:
                if sel is None:
                    res.append(list(r))
                else:
                    res.append([_ev(it[1], r) for it in sel])
        else:
            if group:
                gidx = [ord(g) - 97 for g in group]
                gd = {}
                for r in kept:
                    gd.setdefault(tuple(r[j] for j in gidx), []).append(r)
                groups = list(gd.values())
            else:
                groups = [kept]
            for g in groups:
                out = []
                for it in sel:
                    if it[0] == 'count':
                        out.append(len(g))
                    elif it[0] == 'agg':
                        vals = [_ev(it[2], r) for r in g]
                        if it[1] == 'SUM':
                            tot = 0
                            for v in vals:
                                tot = _chk(tot + v)
                            out.append(tot)
                        elif it[1] == 'MIN':
                            out.append(min(vals) if vals else 0)
                        else:
                            out.append(max(vals) if vals else 0)
                    else:
                        out.append(g[0][ord(it[1][1]) - 97])
                res.append(out)
    except _Ovf:
        return [-3]

    for num, desc in reversed(order):
        res.sort(key=lambda r, j=num - 1: r[j], reverse=desc)
    if offset is not None:
        res = res[offset:]
    if limit is not None:
        res = res[:limit]
    flat = [k, len(res)]
    for r in res:
        flat.extend(r)
    return flat
