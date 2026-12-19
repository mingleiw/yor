LO = -(1 << 63)
HI = (1 << 63) - 1


class _Err(Exception):
    def __init__(self, code):
        self.code = code


def _tokenize(text):
    toks = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == ' ':
            i += 1
        elif '0' <= c <= '9':
            j = i
            while j < n and '0' <= text[j] <= '9':
                j += 1
            toks.append(('num', int(text[i:j])))
            i = j
        elif 'a' <= c <= 'z':
            toks.append(('name', c))
            i += 1
        else:
            two = text[i:i + 2]
            if two in ('**', '<<', '>>'):
                toks.append(('op', two))
                i += 2
            elif c in '+-*/%&|^~=;()':
                toks.append(('op', c))
                i += 1
            else:
                raise _Err(1)
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else None

    def is_op(self, op, k=0):
        p = self.peek(k)
        return p is not None and p[0] == 'op' and p[1] == op

    def expect(self, op):
        if not self.is_op(op):
            raise _Err(1)
        self.i += 1

    def program(self):
        stmts = [self.stmt()]
        while self.is_op(';'):
            self.i += 1
            stmts.append(self.stmt())
        if self.i != len(self.t):
            raise _Err(1)
        return stmts

    def stmt(self):
        p = self.peek()
        if p is not None and p[0] == 'name' and self.is_op('=', 1):
            self.i += 2
            return ('assign', p[1], self.expr())
        return ('expr', self.expr())

    def binlevel(self, ops, sub):
        node = sub()
        while True:
            p = self.peek()
            if p is not None and p[0] == 'op' and p[1] in ops:
                self.i += 1
                node = ('bin', p[1], node, sub())
            else:
                return node

    def expr(self):
        return self.binlevel(('|',), self.xor)

    def xor(self):
        return self.binlevel(('^',), self.and_)

    def and_(self):
        return self.binlevel(('&',), self.shift)

    def shift(self):
        return self.binlevel(('<<', '>>'), self.sum)

    def sum(self):
        return self.binlevel(('+', '-'), self.product)

    def product(self):
        return self.binlevel(('*', '/', '%'), self.unary)

    def unary(self):
        if self.is_op('-') or self.is_op('~'):
            op = self.peek()[1]
            self.i += 1
            return ('un', op, self.unary())
        return self.power()

    def power(self):
        base = self.primary()
        if self.is_op('**'):
            self.i += 1
            return ('bin', '**', base, self.unary())
        return base

    def primary(self):
        p = self.peek()
        if p is None:
            raise _Err(1)
        if p[0] == 'num':
            self.i += 1
            return ('num', p[1])
        if p[0] == 'name':
            self.i += 1
            return ('var', p[1])
        if p[1] == '(':
            self.i += 1
            e = self.expr()
            self.expect(')')
            return e
        raise _Err(1)


def _chk(v):
    if v < LO or v > HI:
        raise _Err(3)
    return v


def _ev(node, env):
    k = node[0]
    if k == 'num':
        return _chk(node[1])
    if k == 'var':
        if node[1] not in env:
            raise _Err(6)
        return env[node[1]]
    if k == 'un':
        v = _ev(node[2], env)
        if node[1] == '-':
            return _chk(-v)
        return ~v
    op = node[1]
    a = _ev(node[2], env)
    b = _ev(node[3], env)
    if op == '+':
        return _chk(a + b)
    if op == '-':
        return _chk(a - b)
    if op == '*':
        return _chk(a * b)
    if op in ('/', '%'):
        if b == 0:
            raise _Err(2)
        r = a % abs(b)
        if op == '%':
            return r
        q = (a - r) // b
        return _chk(q)
    if op == '&':
        return a & b
    if op == '|':
        return a | b
    if op == '^':
        return a ^ b
    if op in ('<<', '>>'):
        if b < 0 or b > 63:
            raise _Err(5)
        if op == '<<':
            return _chk(a * (1 << b))
        return a >> b
    if op == '**':
        if b < 0:
            raise _Err(4)
        if a in (0, 1, -1) or b < 64:
            if a == 0:
                return 1 if b == 0 else 0
            if a == 1:
                return 1
            if a == -1:
                return 1 if b % 2 == 0 else -1
            return _chk(a ** b)
        raise _Err(3)
    raise AssertionError(op)


def calc_program(s: list[int]) -> list[int]:
    try:
        text = ''.join(chr(c) for c in s)
        stmts = _Parser(_tokenize(text)).program()
    except _Err as e:
        return [e.code, 0]
    env = {}
    val = 0
    try:
        for st in stmts:
            if st[0] == 'assign':
                val = _ev(st[2], env)
                env[st[1]] = val
            else:
                val = _ev(st[1], env)
    except _Err as e:
        return [e.code, 0]
    return [0, val]
