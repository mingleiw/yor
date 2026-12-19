import sys

LO = -(1 << 63)
HI = (1 << 63) - 1


class _Syntax(Exception):
    pass


class _EvalErr(Exception):
    def __init__(self, code):
        self.code = code


def _tokenize(text):
    toks = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == " ":
            i += 1
        elif c.isdigit() and c in "0123456789":
            j = i
            while j < n and text[j] in "0123456789":
                j += 1
            toks.append(("num", int(text[i:j])))
            i = j
        elif "a" <= c <= "z":
            toks.append(("name", c))
            i += 1
        elif text[i:i + 2] in ("**", "<<", ">>"):
            toks.append(("op", text[i:i + 2]))
            i += 2
        elif c in "+-*/%&|^~=;()":
            toks.append(("op", c))
            i += 1
        else:
            raise _Syntax()
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def is_op(self, op, k=0):
        tk = self.peek(k)
        return tk is not None and tk[0] == "op" and tk[1] == op

    def expect(self, op):
        if not self.is_op(op):
            raise _Syntax()
        self.i += 1

    def program(self):
        stmts = [self.stmt()]
        while self.is_op(";"):
            self.i += 1
            stmts.append(self.stmt())
        if self.i != len(self.t):
            raise _Syntax()
        return stmts

    def stmt(self):
        tk = self.peek()
        if tk is not None and tk[0] == "name" and self.is_op("=", 1):
            self.i += 2
            return ("assign", tk[1], self.expr())
        return ("expr", self.expr())

    def _binary(self, sub, ops):
        node = sub()
        while True:
            tk = self.peek()
            if tk is not None and tk[0] == "op" and tk[1] in ops:
                self.i += 1
                node = ("bin", tk[1], node, sub())
            else:
                return node

    def expr(self):
        return self._binary(self.xor, ("|",))

    def xor(self):
        return self._binary(self.and_, ("^",))

    def and_(self):
        return self._binary(self.shift, ("&",))

    def shift(self):
        return self._binary(self.sum, ("<<", ">>"))

    def sum(self):
        return self._binary(self.product, ("+", "-"))

    def product(self):
        return self._binary(self.unary, ("*", "/", "%"))

    def unary(self):
        if self.is_op("-") or self.is_op("~"):
            op = self.peek()[1]
            self.i += 1
            return ("un", op, self.unary())
        return self.power()

    def power(self):
        base = self.primary()
        if self.is_op("**"):
            self.i += 1
            return ("bin", "**", base, self.unary())
        return base

    def primary(self):
        tk = self.peek()
        if tk is None:
            raise _Syntax()
        if tk[0] == "num":
            self.i += 1
            return ("num", tk[1])
        if tk[0] == "name":
            self.i += 1
            return ("var", tk[1])
        if self.is_op("("):
            self.i += 1
            e = self.expr()
            self.expect(")")
            return e
        raise _Syntax()


def _chk(v):
    if v < LO or v > HI:
        raise _EvalErr(3)
    return v


def _pow(a, b):
    if b < 0:
        raise _EvalErr(4)
    if b == 0:
        return 1
    if a == 0 or a == 1:
        return a
    if a == -1:
        return 1 if b % 2 == 0 else -1
    if b >= 64:
        raise _EvalErr(3)
    return _chk(a ** b)


def _eval(node, env):
    kind = node[0]
    if kind == "num":
        return _chk(node[1])
    if kind == "var":
        if node[1] not in env:
            raise _EvalErr(6)
        return env[node[1]]
    if kind == "un":
        v = _eval(node[2], env)
        if node[1] == "-":
            return _chk(-v)
        return ~v
    op = node[1]
    a = _eval(node[2], env)
    b = _eval(node[3], env)
    if op == "+":
        return _chk(a + b)
    if op == "-":
        return _chk(a - b)
    if op == "*":
        return _chk(a * b)
    if op in ("/", "%"):
        if b == 0:
            raise _EvalErr(2)
        r = a % abs(b)
        q = (a - r) // b
        if op == "%":
            return r
        return _chk(q)
    if op == "&":
        return a & b
    if op == "|":
        return a | b
    if op == "^":
        return a ^ b
    if op in ("<<", ">>"):
        if b < 0 or b > 63:
            raise _EvalErr(5)
        if op == "<<":
            return _chk(a << b)
        return a >> b
    if op == "**":
        return _pow(a, b)
    raise AssertionError(op)


def calc_program(s: list[int]) -> list[int]:
    old = sys.getrecursionlimit()
    if old < 20000:
        sys.setrecursionlimit(20000)
    try:
        text = "".join(chr(c) for c in s)
        try:
            prog = _Parser(_tokenize(text)).program()
        except _Syntax:
            return [1, 0]
        env = {}
        val = 0
        try:
            for st in prog:
                if st[0] == "assign":
                    val = _eval(st[2], env)
                    env[st[1]] = val
                else:
                    val = _eval(st[1], env)
        except _EvalErr as e:
            return [e.code, 0]
        return [0, val]
    finally:
        sys.setrecursionlimit(old)
