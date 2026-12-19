MIN64 = -(1 << 63)
MAX64 = (1 << 63) - 1

_TWO = {"||", "&&", "==", "!=", "<=", ">="}
_ONE = set("<>+-*/%!?:()")


class _SyntaxErr(Exception):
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
            continue
        if "0" <= c <= "9":
            j = i
            while j < n and "0" <= text[j] <= "9":
                j += 1
            toks.append(("num", int(text[i:j])))
            i = j
            continue
        two = text[i:i + 2]
        if two in _TWO:
            toks.append(("op", two))
            i += 2
            continue
        if c in _ONE:
            toks.append(("op", c))
            i += 1
            continue
        raise _SyntaxErr()
    return toks


class _Parser:
    def __init__(self, toks):
        self.toks = toks
        self.i = 0

    def peek(self):
        if self.i < len(self.toks):
            return self.toks[self.i]
        return None

    def peek_op(self):
        t = self.peek()
        if t is not None and t[0] == "op":
            return t[1]
        return None

    def expect(self, op):
        if self.peek_op() != op:
            raise _SyntaxErr()
        self.i += 1

    def cond(self):
        c = self.or_()
        if self.peek_op() == "?":
            self.i += 1
            x = self.cond()
            self.expect(":")
            y = self.cond()
            return ("?", c, x, y)
        return c

    def or_(self):
        left = self.and_()
        while self.peek_op() == "||":
            self.i += 1
            left = ("||", left, self.and_())
        return left

    def and_(self):
        left = self.eq()
        while self.peek_op() == "&&":
            self.i += 1
            left = ("&&", left, self.eq())
        return left

    def eq(self):
        left = self.rel()
        op = self.peek_op()
        if op in ("==", "!="):
            self.i += 1
            left = (op, left, self.rel())
        return left

    def rel(self):
        left = self.sum_()
        op = self.peek_op()
        if op in ("<", "<=", ">", ">="):
            self.i += 1
            left = (op, left, self.sum_())
        return left

    def sum_(self):
        left = self.product()
        while self.peek_op() in ("+", "-"):
            op = self.peek_op()
            self.i += 1
            left = (op, left, self.product())
        return left

    def product(self):
        left = self.unary()
        while self.peek_op() in ("*", "/", "%"):
            op = self.peek_op()
            self.i += 1
            left = (op, left, self.unary())
        return left

    def unary(self):
        op = self.peek_op()
        if op in ("!", "-"):
            self.i += 1
            return ("u" + op, self.unary())
        return self.primary()

    def primary(self):
        t = self.peek()
        if t is None:
            raise _SyntaxErr()
        if t[0] == "num":
            self.i += 1
            return ("num", t[1])
        if t[1] == "(":
            self.i += 1
            e = self.cond()
            self.expect(")")
            return e
        raise _SyntaxErr()


def _chk(v):
    if v < MIN64 or v > MAX64:
        raise _EvalErr(3)
    return v


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def _ev(node):
    k = node[0]
    if k == "num":
        return _chk(node[1])
    if k == "u!":
        return 1 if _ev(node[1]) == 0 else 0
    if k == "u-":
        return _chk(-_ev(node[1]))
    if k == "?":
        return _ev(node[2]) if _ev(node[1]) != 0 else _ev(node[3])
    if k == "&&":
        if _ev(node[1]) == 0:
            return 0
        return 1 if _ev(node[2]) != 0 else 0
    if k == "||":
        if _ev(node[1]) != 0:
            return 1
        return 1 if _ev(node[2]) != 0 else 0
    a = _ev(node[1])
    b = _ev(node[2])
    if k == "+":
        return _chk(a + b)
    if k == "-":
        return _chk(a - b)
    if k == "*":
        return _chk(a * b)
    if k == "/":
        if b == 0:
            raise _EvalErr(2)
        return _chk(_tdiv(a, b))
    if k == "%":
        if b == 0:
            raise _EvalErr(2)
        q = _chk(_tdiv(a, b))
        return a - b * q
    if k == "==":
        return int(a == b)
    if k == "!=":
        return int(a != b)
    if k == "<":
        return int(a < b)
    if k == "<=":
        return int(a <= b)
    if k == ">":
        return int(a > b)
    if k == ">=":
        return int(a >= b)
    raise AssertionError(k)


def eval_logic(s: list[int]) -> list[int]:
    try:
        text = "".join(chr(c) for c in s)
        toks = _tokenize(text)
        p = _Parser(toks)
        tree = p.cond()
        if p.i != len(toks):
            raise _SyntaxErr()
    except _SyntaxErr:
        return [1, 0]
    try:
        return [0, _ev(tree)]
    except _EvalErr as e:
        return [e.code, 0]
