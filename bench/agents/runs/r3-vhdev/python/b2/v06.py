MAXI = (1 << 63) - 1
MINI = -(1 << 63)

class _Err(Exception):
    def __init__(self, code):
        self.code = code

_OPS2 = ("||", "&&", "==", "!=", "<=", ">=")
_OPS1 = set("<>+-*/%!?:()")


def _tokenize(text):
    toks = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == ' ':
            i += 1
            continue
        if '0' <= c <= '9':
            j = i
            while j < n and '0' <= text[j] <= '9':
                j += 1
            toks.append(('num', int(text[i:j])))
            i = j
            continue
        two = text[i:i + 2]
        if two in _OPS2:
            toks.append(('op', two))
            i += 2
            continue
        if c in _OPS1:
            toks.append(('op', c))
            i += 1
            continue
        raise _Err(1)
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.p = 0

    def peek(self):
        if self.p < len(self.t) and self.t[self.p][0] == 'op':
            return self.t[self.p][1]
        return None

    def eat(self, op):
        if self.peek() == op:
            self.p += 1
            return True
        return False

    def cond(self):
        c = self.orx()
        if self.eat('?'):
            x = self.cond()
            if not self.eat(':'):
                raise _Err(1)
            y = self.cond()
            return ('?', c, x, y)
        return c

    def orx(self):
        a = self.andx()
        while self.eat('||'):
            a = ('||', a, self.andx())
        return a

    def andx(self):
        a = self.eq()
        while self.eat('&&'):
            a = ('&&', a, self.eq())
        return a

    def eq(self):
        a = self.rel()
        op = self.peek()
        if op in ('==', '!='):
            self.p += 1
            a = (op, a, self.rel())
        return a

    def rel(self):
        a = self.sum()
        op = self.peek()
        if op in ('<', '<=', '>', '>='):
            self.p += 1
            a = (op, a, self.sum())
        return a

    def sum(self):
        a = self.product()
        while True:
            op = self.peek()
            if op in ('+', '-'):
                self.p += 1
                a = (op, a, self.product())
            else:
                return a

    def product(self):
        a = self.unary()
        while True:
            op = self.peek()
            if op in ('*', '/', '%'):
                self.p += 1
                a = (op, a, self.unary())
            else:
                return a

    def unary(self):
        op = self.peek()
        if op == '!':
            self.p += 1
            return ('!', self.unary())
        if op == '-':
            self.p += 1
            return ('neg', self.unary())
        return self.primary()

    def primary(self):
        if self.p >= len(self.t):
            raise _Err(1)
        kind, v = self.t[self.p]
        if kind == 'num':
            self.p += 1
            return ('num', v)
        if v == '(':
            self.p += 1
            e = self.cond()
            if not self.eat(')'):
                raise _Err(1)
            return e
        raise _Err(1)


def _chk(v):
    if v < MINI or v > MAXI:
        raise _Err(3)
    return v


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def _ev(n):
    k = n[0]
    if k == 'num':
        return _chk(n[1])
    if k == 'neg':
        return _chk(-_ev(n[1]))
    if k == '!':
        return 1 if _ev(n[1]) == 0 else 0
    if k == '&&':
        if _ev(n[1]) == 0:
            return 0
        return 1 if _ev(n[2]) != 0 else 0
    if k == '||':
        if _ev(n[1]) != 0:
            return 1
        return 1 if _ev(n[2]) != 0 else 0
    if k == '?':
        if _ev(n[1]) != 0:
            return _ev(n[2])
        return _ev(n[3])
    a = _ev(n[1])
    b = _ev(n[2])
    if k == '+':
        return _chk(a + b)
    if k == '-':
        return _chk(a - b)
    if k == '*':
        return _chk(a * b)
    if k == '/':
        if b == 0:
            raise _Err(2)
        return _chk(_tdiv(a, b))
    if k == '%':
        if b == 0:
            raise _Err(2)
        q = _chk(_tdiv(a, b))
        return a - b * q
    if k == '==':
        return int(a == b)
    if k == '!=':
        return int(a != b)
    if k == '<':
        return int(a < b)
    if k == '<=':
        return int(a <= b)
    if k == '>':
        return int(a > b)
    if k == '>=':
        return int(a >= b)
    raise AssertionError(k)


def eval_logic(s: list[int]) -> list[int]:
    try:
        text = ''.join(chr(c) for c in s)
        toks = _tokenize(text)
        p = _Parser(toks)
        tree = p.cond()
        if p.p != len(toks):
            raise _Err(1)
    except _Err as e:
        return [e.code, 0]
    try:
        return [0, _ev(tree)]
    except _Err as e:
        return [e.code, 0]
