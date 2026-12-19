import sys

_KW = {'if', 'else', 'while', 'print', 'break'}
_TWO = {'==', '!=', '<=', '>=', '&&', '||'}
_ONE = set('=<>+-*/%!(){};')
_LO, _HI = -(2 ** 63), 2 ** 63 - 1


class _Syn(Exception):
    def __init__(self, pos):
        self.pos = pos


class _Err(Exception):
    def __init__(self, code):
        self.code = code


def _tokenize(s):
    toks = []  # (kind, value, pos); kinds: num, name, kw, sym, bad
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == ' ' or c == '\n':
            i += 1
            continue
        if '0' <= c <= '9':
            j = i
            while j < n and '0' <= s[j] <= '9':
                j += 1
            v = int(s[i:j])
            if v > 10 ** 12:
                toks.append(('bad', None, i))
                return toks
            toks.append(('num', v, i))
            i = j
            continue
        if 'a' <= c <= 'z':
            j = i + 1
            while j < n and ('a' <= s[j] <= 'z' or '0' <= s[j] <= '9'):
                j += 1
            w = s[i:j]
            toks.append(('kw' if w in _KW else 'name', w, i))
            i = j
            continue
        if s[i:i + 2] in _TWO:
            toks.append(('sym', s[i:i + 2], i))
            i += 2
            continue
        if c in _ONE:
            toks.append(('sym', c, i))
            i += 1
            continue
        toks.append(('bad', None, i))
        return toks
    return toks


class _Parser:
    def __init__(self, toks, n):
        self.t = toks
        self.i = 0
        self.n = n

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def fail(self):
        t = self.peek()
        raise _Syn(self.n if t is None else t[2])

    def is_sym(self, v):
        t = self.peek()
        return t is not None and t[0] == 'sym' and t[1] == v

    def is_kw(self, v):
        t = self.peek()
        return t is not None and t[0] == 'kw' and t[1] == v

    def expect(self, v):
        if not self.is_sym(v):
            self.fail()
        self.i += 1

    def program(self):
        out = []
        while self.peek() is not None:
            out.append(self.stmt(False))
        return out

    def block(self, inw):
        self.expect('{')
        out = []
        while not self.is_sym('}'):
            if self.peek() is None:
                self.fail()
            out.append(self.stmt(inw))
        self.i += 1
        return out

    def stmt(self, inw):
        t = self.peek()
        if t is None:
            self.fail()
        if t[0] == 'name':
            self.i += 1
            self.expect('=')
            e = self.expr()
            self.expect(';')
            return ('asg', t[1], e)
        if t[0] == 'kw':
            w = t[1]
            if w == 'print':
                self.i += 1
                e = self.expr()
                self.expect(';')
                return ('print', e)
            if w == 'if':
                self.i += 1
                e = self.expr()
                b = self.block(inw)
                eb = None
                if self.is_kw('else'):
                    self.i += 1
                    eb = self.block(inw)
                return ('if', e, b, eb)
            if w == 'while':
                self.i += 1
                e = self.expr()
                b = self.block(True)
                return ('while', e, b)
            if w == 'break' and inw:
                self.i += 1
                self.expect(';')
                return ('break',)
        self.fail()

    def _bin(self, ops, sub):
        l = sub()
        while True:
            t = self.peek()
            if t is not None and t[0] == 'sym' and t[1] in ops:
                self.i += 1
                r = sub()
                l = ('bin', t[1], l, r)
            else:
                return l

    def expr(self):
        return self._bin(('||',), self.and_)

    def and_(self):
        return self._bin(('&&',), self.eq)

    def eq(self):
        return self._bin(('==', '!='), self.rel)

    def rel(self):
        return self._bin(('<', '<=', '>', '>='), self.add)

    def add(self):
        return self._bin(('+', '-'), self.mul)

    def mul(self):
        return self._bin(('*', '/', '%'), self.unary)

    def unary(self):
        t = self.peek()
        if t is None:
            self.fail()
        if t[0] == 'sym' and t[1] in ('-', '!'):
            self.i += 1
            return ('neg' if t[1] == '-' else 'not', self.unary())
        if t[0] == 'num':
            self.i += 1
            return ('num', t[1])
        if t[0] == 'name':
            self.i += 1
            return ('var', t[1])
        if t[0] == 'sym' and t[1] == '(':
            self.i += 1
            e = self.expr()
            self.expect(')')
            return e
        self.fail()


def _chk(v):
    if v < _LO or v > _HI:
        raise _Err(3)
    return v


def mini_lang(src: list[int]) -> list[int]:
    if sys.getrecursionlimit() < 20000:
        sys.setrecursionlimit(20000)
    s = ''.join(chr(c) for c in src)
    toks = _tokenize(s)
    try:
        prog = _Parser(toks, len(s)).program()
    except _Syn as e:
        return [-1, e.pos]

    env = {}
    out = []
    steps = [0]

    def step():
        if steps[0] >= 5000:
            raise _Err(4)
        steps[0] += 1

    def ev(e):
        k = e[0]
        if k == 'num':
            return e[1]
        if k == 'var':
            if e[1] not in env:
                raise _Err(1)
            return env[e[1]]
        if k == 'neg':
            return _chk(-ev(e[1]))
        if k == 'not':
            return 1 if ev(e[1]) == 0 else 0
        op = e[1]
        if op == '&&':
            if ev(e[2]) == 0:
                return 0
            return 1 if ev(e[3]) != 0 else 0
        if op == '||':
            if ev(e[2]) != 0:
                return 1
            return 1 if ev(e[3]) != 0 else 0
        a = ev(e[2])
        b = ev(e[3])
        if op == '+':
            return _chk(a + b)
        if op == '-':
            return _chk(a - b)
        if op == '*':
            return _chk(a * b)
        if op == '/':
            if b == 0:
                raise _Err(2)
            return _chk(a // b)
        if op == '%':
            if b == 0:
                raise _Err(2)
            return a % b
        if op == '==':
            return int(a == b)
        if op == '!=':
            return int(a != b)
        if op == '<':
            return int(a < b)
        if op == '<=':
            return int(a <= b)
        if op == '>':
            return int(a > b)
        if op == '>=':
            return int(a >= b)
        raise AssertionError(op)

    def run_block(stmts):
        for st in stmts:
            if ex(st):
                return True
        return False

    def ex(st):
        step()
        k = st[0]
        if k == 'asg':
            env[st[1]] = ev(st[2])
            return False
        if k == 'print':
            v = ev(st[1])
            if len(out) >= 30:
                raise _Err(5)
            out.append(v)
            return False
        if k == 'if':
            if ev(st[1]) != 0:
                return run_block(st[2])
            if st[3] is not None:
                return run_block(st[3])
            return False
        if k == 'while':
            while True:
                step()
                if ev(st[1]) == 0:
                    break
                if run_block(st[2]):
                    break
            return False
        return True  # break

    try:
        run_block(prog)
    except _Err as e:
        return [e.code] + out
    return [0] + out
