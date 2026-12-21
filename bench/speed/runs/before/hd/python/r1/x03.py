INT_MIN = -(1 << 63)
INT_MAX = (1 << 63) - 1


class _Err(Exception):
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
            toks.append(('n', int(bytes(s[i:j]).decode('ascii'))))
            i = j
        elif c in (43, 45, 42, 47, 37, 40, 41):
            toks.append((chr(c), None))
            i += 1
        else:
            raise _Err(1)
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i][0] if self.i < len(self.t) else None

    def expr(self):
        node = self.term()
        while self.peek() in ('+', '-'):
            op = self.peek()
            self.i += 1
            node = (op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.peek() in ('*', '/', '%'):
            op = self.peek()
            self.i += 1
            node = (op, node, self.unary())
        return node

    def unary(self):
        if self.peek() == '-':
            self.i += 1
            return ('neg', self.unary())
        return self.primary()

    def primary(self):
        p = self.peek()
        if p == 'n':
            v = self.t[self.i][1]
            self.i += 1
            return ('n', v)
        if p == '(':
            self.i += 1
            node = self.expr()
            if self.peek() != ')':
                raise _Err(1)
            self.i += 1
            return node
        raise _Err(1)


def _chk(v):
    if v < INT_MIN or v > INT_MAX:
        raise _Err(3)
    return v


def _ev(node):
    k = node[0]
    if k == 'n':
        return _chk(node[1])
    if k == 'neg':
        return _chk(-_ev(node[1]))
    a = _ev(node[1])
    b = _ev(node[2])
    if k == '+':
        return _chk(a + b)
    if k == '-':
        return _chk(a - b)
    if k == '*':
        return _chk(a * b)
    if b == 0:
        raise _Err(2)
    q = a // b
    if k == '/':
        return _chk(q)
    return _chk(a - b * q)


def eval_expr(s: list[int]) -> list[int]:
    try:
        toks = _tokenize(s)
        p = _Parser(toks)
        tree = p.expr()
        if p.i != len(toks):
            raise _Err(1)
    except _Err as e:
        return [e.code, 0]
    except RecursionError:
        return [1, 0]
    try:
        return [0, _ev(tree)]
    except _Err as e:
        return [e.code, 0]
