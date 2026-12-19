_MIN = -(1 << 63)
_MAX = (1 << 63) - 1


class _SyntaxErr(Exception):
    pass


class _EvalErr(Exception):
    def __init__(self, code):
        self.code = code


def _tokenize(s):
    toks = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == 32:
            i += 1
        elif 48 <= c <= 57:
            j = i
            while j < n and 48 <= s[j] <= 57:
                j += 1
            toks.append(("num", int("".join(chr(x) for x in s[i:j]))))
            i = j
        elif c in (43, 45, 42, 47, 37, 40, 41):
            toks.append((chr(c), None))
            i += 1
        else:
            raise _SyntaxErr()
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.p = 0

    def peek(self):
        return self.t[self.p][0] if self.p < len(self.t) else None

    def expr(self):
        node = self.term()
        while self.peek() in ("+", "-"):
            op = self.peek()
            self.p += 1
            node = ("bin", op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.peek() in ("*", "/", "%"):
            op = self.peek()
            self.p += 1
            node = ("bin", op, node, self.unary())
        return node

    def unary(self):
        if self.peek() == "-":
            self.p += 1
            return ("neg", self.unary())
        return self.primary()

    def primary(self):
        k = self.peek()
        if k == "num":
            v = self.t[self.p][1]
            self.p += 1
            return ("num", v)
        if k == "(":
            self.p += 1
            node = self.expr()
            if self.peek() != ")":
                raise _SyntaxErr()
            self.p += 1
            return node
        raise _SyntaxErr()


def _chk(v):
    if v < _MIN or v > _MAX:
        raise _EvalErr(3)
    return v


def _eval(node):
    kind = node[0]
    if kind == "num":
        return _chk(node[1])
    if kind == "neg":
        return _chk(-_eval(node[1]))
    _, op, l, r = node
    a = _eval(l)
    b = _eval(r)
    if op == "+":
        return _chk(a + b)
    if op == "-":
        return _chk(a - b)
    if op == "*":
        return _chk(a * b)
    if b == 0:
        raise _EvalErr(2)
    if op == "/":
        return _chk(a // b)
    return _chk(a - b * (a // b))


def eval_expr(s: list[int]) -> list[int]:
    try:
        toks = _tokenize(s)
        p = _Parser(toks)
        tree = p.expr()
        if p.p != len(toks):
            raise _SyntaxErr()
    except _SyntaxErr:
        return [1, 0]
    try:
        return [0, _eval(tree)]
    except _EvalErr as e:
        return [e.code, 0]
