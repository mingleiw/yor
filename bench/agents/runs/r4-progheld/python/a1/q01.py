import sys

sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

_KEYWORDS = {"if", "else", "while", "print", "break"}
_TWO = {"==", "!=", "<=", ">=", "&&", "||"}
_ONE = set("=<>+-*/%!(){};")
_LO, _HI = -(1 << 63), (1 << 63) - 1
_LEVELS = [("||",), ("&&",), ("==", "!="), ("<", "<=", ">", ">="), ("+", "-"), ("*", "/", "%")]


class _SyntaxErr(Exception):
    def __init__(self, pos):
        self.pos = pos


class _RtErr(Exception):
    def __init__(self, code):
        self.code = code


class _Brk(Exception):
    pass


def _tokenize(s):
    toks = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c == " " or c == "\n":
            i += 1
            continue
        if "0" <= c <= "9":
            j = i
            while j < n and "0" <= s[j] <= "9":
                j += 1
            v = int(s[i:j])
            if v > 10 ** 12:
                toks.append(("bad", None, i))
                return toks
            toks.append(("num", v, i))
            i = j
            continue
        if "a" <= c <= "z":
            j = i + 1
            while j < n and ("a" <= s[j] <= "z" or "0" <= s[j] <= "9"):
                j += 1
            w = s[i:j]
            toks.append(("kw" if w in _KEYWORDS else "name", w, i))
            i = j
            continue
        if s[i:i + 2] in _TWO:
            toks.append(("sym", s[i:i + 2], i))
            i += 2
            continue
        if c in _ONE:
            toks.append(("sym", c, i))
            i += 1
            continue
        toks.append(("bad", None, i))
        return toks
    return toks


class _Parser:
    def __init__(self, toks, end):
        self.t = toks
        self.i = 0
        self.end = end
        self.loop = 0

    def peek(self):
        if self.i < len(self.t):
            return self.t[self.i]
        return ("eof", None, self.end)

    def fail(self):
        raise _SyntaxErr(self.peek()[2])

    def is_sym(self, v):
        k = self.peek()
        return k[0] == "sym" and k[1] == v

    def expect_sym(self, v):
        if not self.is_sym(v):
            self.fail()
        self.i += 1

    def starts_stmt(self):
        k = self.peek()
        return k[0] == "name" or (k[0] == "kw" and k[1] in ("print", "if", "while", "break"))

    def program(self):
        out = []
        while self.starts_stmt():
            out.append(self.stmt())
        if self.peek()[0] != "eof":
            self.fail()
        return out

    def block(self):
        self.expect_sym("{")
        out = []
        while self.starts_stmt():
            out.append(self.stmt())
        self.expect_sym("}")
        return out

    def stmt(self):
        k = self.peek()
        if k[0] == "name":
            self.i += 1
            self.expect_sym("=")
            e = self.expr()
            self.expect_sym(";")
            return ("set", k[1], e)
        w = k[1] if k[0] == "kw" else None
        if w == "print":
            self.i += 1
            e = self.expr()
            self.expect_sym(";")
            return ("print", e)
        if w == "if":
            self.i += 1
            e = self.expr()
            b = self.block()
            eb = None
            p = self.peek()
            if p[0] == "kw" and p[1] == "else":
                self.i += 1
                eb = self.block()
            return ("if", e, b, eb)
        if w == "while":
            self.i += 1
            e = self.expr()
            self.loop += 1
            b = self.block()
            self.loop -= 1
            return ("while", e, b)
        if w == "break":
            if self.loop == 0:
                self.fail()
            self.i += 1
            self.expect_sym(";")
            return ("break",)
        self.fail()

    def expr(self, lvl=0):
        if lvl == len(_LEVELS):
            return self.unary()
        ops = _LEVELS[lvl]
        left = self.expr(lvl + 1)
        while True:
            p = self.peek()
            if p[0] == "sym" and p[1] in ops:
                self.i += 1
                right = self.expr(lvl + 1)
                left = ("bin", p[1], left, right)
            else:
                return left

    def unary(self):
        k = self.peek()
        if k[0] == "sym" and k[1] in ("-", "!"):
            self.i += 1
            return ("un", k[1], self.unary())
        if k[0] == "num":
            self.i += 1
            return ("num", k[1])
        if k[0] == "name":
            self.i += 1
            return ("var", k[1])
        if k[0] == "sym" and k[1] == "(":
            self.i += 1
            e = self.expr()
            self.expect_sym(")")
            return e
        self.fail()


def _chk(v):
    if v < _LO or v > _HI:
        raise _RtErr(3)
    return v


class _VM:
    def __init__(self):
        self.vars = {}
        self.out = []
        self.steps = 0

    def step(self):
        if self.steps >= 5000:
            raise _RtErr(4)
        self.steps += 1

    def run(self, stmts):
        for s in stmts:
            self.step()
            k = s[0]
            if k == "set":
                v = self.ev(s[2])
                self.vars[s[1]] = v
            elif k == "print":
                v = self.ev(s[1])
                if len(self.out) >= 30:
                    raise _RtErr(5)
                self.out.append(v)
            elif k == "if":
                if self.ev(s[1]) != 0:
                    self.run(s[2])
                elif s[3] is not None:
                    self.run(s[3])
            elif k == "while":
                while True:
                    self.step()
                    if self.ev(s[1]) == 0:
                        break
                    try:
                        self.run(s[2])
                    except _Brk:
                        break
            else:
                raise _Brk()

    def ev(self, e):
        k = e[0]
        if k == "num":
            return e[1]
        if k == "var":
            if e[1] not in self.vars:
                raise _RtErr(1)
            return self.vars[e[1]]
        if k == "un":
            v = self.ev(e[2])
            if e[1] == "-":
                return _chk(-v)
            return 1 if v == 0 else 0
        op = e[1]
        if op == "&&":
            if self.ev(e[2]) == 0:
                return 0
            return 1 if self.ev(e[3]) != 0 else 0
        if op == "||":
            if self.ev(e[2]) != 0:
                return 1
            return 1 if self.ev(e[3]) != 0 else 0
        a = self.ev(e[2])
        b = self.ev(e[3])
        if op == "+":
            return _chk(a + b)
        if op == "-":
            return _chk(a - b)
        if op == "*":
            return _chk(a * b)
        if op == "/":
            if b == 0:
                raise _RtErr(2)
            return _chk(a // b)
        if op == "%":
            if b == 0:
                raise _RtErr(2)
            return a % b
        if op == "==":
            return 1 if a == b else 0
        if op == "!=":
            return 1 if a != b else 0
        if op == "<":
            return 1 if a < b else 0
        if op == "<=":
            return 1 if a <= b else 0
        if op == ">":
            return 1 if a > b else 0
        if op == ">=":
            return 1 if a >= b else 0
        raise AssertionError(op)


def mini_lang(src: list[int]) -> list[int]:
    s = "".join(chr(c) for c in src)
    toks = _tokenize(s)
    try:
        prog = _Parser(toks, len(s)).program()
    except _SyntaxErr as ex:
        return [-1, ex.pos]
    vm = _VM()
    try:
        vm.run(prog)
    except _RtErr as ex:
        return [ex.code] + vm.out
    return [0] + vm.out
