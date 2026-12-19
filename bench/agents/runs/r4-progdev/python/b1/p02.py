import sys
sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
import re

_COLS = "ABCDEF"
_LIMIT = 10 ** 15
_FUNCS = ("SUM", "MIN", "MAX", "IF")


class _Invalid(Exception):
    pass


def _is_cell(s):
    return re.fullmatch(r"[A-F][1-6]", s) is not None


def _tokenize(s):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == " ":
            i += 1
        elif ch.isdigit() and ch in "0123456789":
            j = i
            while j < n and s[j] in "0123456789":
                j += 1
            if j - i > 15:
                raise _Invalid()
            toks.append(("num", int(s[i:j])))
            i = j
        elif "A" <= ch <= "Z":
            j = i
            while j < n and ("A" <= s[j] <= "Z" or s[j] in "0123456789"):
                j += 1
            w = s[i:j]
            if _is_cell(w):
                toks.append(("cell", w))
            elif w in _FUNCS:
                toks.append(("kw", w))
            else:
                raise _Invalid()
            i = j
        elif ch in "+-*/(),:":
            toks.append(("sym", ch))
            i += 1
        else:
            raise _Invalid()
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else (None, None)

    def is_sym(self, c, k=0):
        return self.peek(k) == ("sym", c)

    def expect(self, c):
        if not self.is_sym(c):
            raise _Invalid()
        self.i += 1

    def expr(self):
        node = self.term()
        while self.is_sym("+") or self.is_sym("-"):
            op = self.t[self.i][1]
            self.i += 1
            node = ("bin", op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.is_sym("*") or self.is_sym("/"):
            op = self.t[self.i][1]
            self.i += 1
            node = ("bin", op, node, self.unary())
        return node

    def unary(self):
        if self.is_sym("-"):
            self.i += 1
            return ("neg", self.unary())
        return self.primary()

    def primary(self):
        kind, v = self.peek()
        if kind == "num":
            self.i += 1
            return ("num", v)
        if kind == "cell":
            self.i += 1
            return ("cell", v)
        if kind == "sym" and v == "(":
            self.i += 1
            e = self.expr()
            self.expect(")")
            return e
        if kind == "kw":
            self.i += 1
            self.expect("(")
            if v == "IF":
                c = self.expr()
                self.expect(",")
                a = self.expr()
                self.expect(",")
                b = self.expr()
                self.expect(")")
                return ("if", c, a, b)
            items = [self.item()]
            while self.is_sym(","):
                self.i += 1
                items.append(self.item())
            self.expect(")")
            return ("fn", v, items)
        raise _Invalid()

    def item(self):
        k0, v0 = self.peek()
        if k0 == "cell" and self.is_sym(":", 1):
            k2, v2 = self.peek(2)
            if k2 != "cell":
                raise _Invalid()
            self.i += 3
            return ("range", v0, v2)
        return self.expr()


def _parse(s):
    toks = _tokenize(s)
    p = _Parser(toks)
    node = p.expr()
    if p.i != len(toks):
        raise _Invalid()
    return node


def _range_cells(a, b):
    c1, r1 = _COLS.index(a[0]), int(a[1])
    c2, r2 = _COLS.index(b[0]), int(b[1])
    out = []
    for r in range(min(r1, r2), max(r1, r2) + 1):
        for c in range(min(c1, c2), max(c1, c2) + 1):
            out.append(_COLS[c] + str(r))
    return out


def _refs(node, acc):
    k = node[0]
    if k == "cell":
        acc.add(node[1])
    elif k == "range":
        acc.update(_range_cells(node[1], node[2]))
    elif k == "neg":
        _refs(node[1], acc)
    elif k == "bin":
        _refs(node[2], acc)
        _refs(node[3], acc)
    elif k == "if":
        for x in node[1:]:
            _refs(x, acc)
    elif k == "fn":
        for x in node[2]:
            _refs(x, acc)
    return acc


def spreadsheet(src: list[int]) -> list[int]:
    text = "".join(chr(c) for c in src)
    defs = {}
    for ln, line in enumerate(text.split("\n"), 1):
        if line.strip(" ") == "":
            continue
        k = line.find("=")
        if k < 0:
            return [-1, ln, 1]
        name = line[:k].strip(" ")
        if not _is_cell(name):
            return [-1, ln, 1]
        if name in defs:
            return [-1, ln, 2]
        try:
            defs[name] = _parse(line[k + 1:])
        except _Invalid:
            return [-1, ln, 3]

    graph = {c: _refs(e, set()) for c, e in defs.items()}

    def reaches_self(start):
        stack = [x for x in graph[start] if x in defs]
        seen = set()
        while stack:
            x = stack.pop()
            if x == start:
                return True
            if x in seen:
                continue
            seen.add(x)
            stack.extend(y for y in graph[x] if y in defs)
        return False

    in_cycle = {c for c in defs if reaches_self(c)}
    memo = {}

    # values: (0, number) or (1, error)
    def cell_val(c):
        if c not in defs:
            return (0, 0)
        if c in in_cycle:
            return (1, 1)
        if c not in memo:
            memo[c] = ev(defs[c])
        return memo[c]

    def chk(v):
        if -_LIMIT <= v <= _LIMIT:
            return (0, v)
        return (1, 3)

    def ev(node):
        k = node[0]
        if k == "num":
            return (0, node[1])
        if k == "cell":
            return cell_val(node[1])
        if k == "neg":
            u = ev(node[1])
            return u if u[0] else (0, -u[1])
        if k == "bin":
            a = ev(node[2])
            if a[0]:
                return a
            b = ev(node[3])
            if b[0]:
                return b
            op, x, y = node[1], a[1], b[1]
            if op == "+":
                return chk(x + y)
            if op == "-":
                return chk(x - y)
            if op == "*":
                return chk(x * y)
            if y == 0:
                return (1, 2)
            return chk(x // y)
        if k == "if":
            c = ev(node[1])
            if c[0]:
                return c
            return ev(node[2]) if c[1] != 0 else ev(node[3])
        if k == "fn":
            vals = []
            for it in node[2]:
                if it[0] == "range":
                    vals.extend(cell_val(x) for x in _range_cells(it[1], it[2]))
                else:
                    vals.append(ev(it))
            for v in vals:
                if v[0]:
                    return v
            nums = [v[1] for v in vals]
            if node[1] == "SUM":
                return chk(sum(nums))
            if node[1] == "MIN":
                return (0, min(nums))
            return (0, max(nums))
        raise AssertionError(k)

    out = []
    for r in range(1, 7):
        for col in _COLS:
            c = col + str(r)
            if c not in defs:
                out += [0, 0]
            else:
                v = cell_val(c)
                out += [2, v[1]] if v[0] else [1, v[1]]
    return out
