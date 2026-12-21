import sys
import threading

KEYWORDS = {'define', 'lambda', 'if', 'let', 'begin'}
ALLOWED = set('abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_')
DIGITS = set('0123456789')
LIM = 10 ** 12
LO = -(1 << 63)
HI = (1 << 63) - 1


class LispError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class Builtin:
    __slots__ = ('name',)

    def __init__(self, name):
        self.name = name


class Closure:
    __slots__ = ('params', 'body', 'env')

    def __init__(self, params, body, env):
        self.params = params
        self.body = body
        self.env = env


def _read(src):
    s = ''.join(chr(c) for c in src)
    n = len(s)
    root = []
    stack = [root]
    i = 0
    while i < n:
        c = s[i]
        if c == ' ' or c == '\n':
            i += 1
            continue
        if c == ';':
            while i < n and s[i] != '\n':
                i += 1
            continue
        if c == '(':
            new = []
            stack[-1].append(new)
            stack.append(new)
            i += 1
            continue
        if c == ')':
            if len(stack) == 1:
                return None, i
            stack.pop()
            i += 1
            continue
        j = i
        while j < n and s[j] not in ' \n;()':
            j += 1
        tok = s[i:j]
        body = tok[1:] if tok.startswith('-') else tok
        if body and all(ch in DIGITS for ch in body):
            v = int(tok)
            if v < -LIM or v > LIM:
                return None, i
            stack[-1].append(v)
        elif all(ch in ALLOWED for ch in tok):
            stack[-1].append(tok)
        else:
            return None, i
        i = j
    if len(stack) > 1:
        return None, n
    return root, None


def _is_name(x):
    return isinstance(x, str) and x not in KEYWORDS


def _params_ok(ps):
    if not all(_is_name(p) for p in ps):
        return False
    return len(set(ps)) == len(ps)


class _Interp:
    def __init__(self):
        self.glob = {name: Builtin(name) for name in ('+', '-', '*', '/', 'mod', '<', '=', 'print')}
        self.printed = []
        self.depth = 0
        self.calls = 0

    def lookup(self, name, env):
        while env is not None:
            d, p = env
            if name in d:
                return d[name]
            env = p
        if name in self.glob:
            return self.glob[name]
        raise LispError(1)

    def ev(self, x, env, top=False):
        if isinstance(x, int):
            return x
        if isinstance(x, str):
            if x in KEYWORDS:
                raise LispError(6)
            return self.lookup(x, env)
        if len(x) == 0:
            raise LispError(6)
        h = x[0]
        if isinstance(h, str) and h in KEYWORDS:
            if h == 'define':
                if len(x) != 3:
                    raise LispError(6)
                t = x[1]
                if _is_name(t):
                    if not top:
                        raise LispError(6)
                    v = self.ev(x[2], env)
                    self.glob[t] = v
                    return v
                if isinstance(t, list) and len(t) >= 1 and _is_name(t[0]) and _params_ok(t[1:]):
                    if not top:
                        raise LispError(6)
                    v = Closure(t[1:], x[2], env)
                    self.glob[t[0]] = v
                    return v
                raise LispError(6)
            if h == 'lambda':
                if len(x) != 3 or not isinstance(x[1], list) or not _params_ok(x[1]):
                    raise LispError(6)
                return Closure(x[1], x[2], env)
            if h == 'if':
                if len(x) != 4:
                    raise LispError(6)
                c = self.ev(x[1], env)
                if not isinstance(c, int):
                    raise LispError(2)
                return self.ev(x[2] if c != 0 else x[3], env)
            if h == 'let':
                if len(x) != 3 or not isinstance(x[1], list):
                    raise LispError(6)
                names = []
                for b in x[1]:
                    if not isinstance(b, list) or len(b) != 2 or not _is_name(b[0]):
                        raise LispError(6)
                    names.append(b[0])
                if len(set(names)) != len(names):
                    raise LispError(6)
                vals = [self.ev(b[1], env) for b in x[1]]
                return self.ev(x[2], (dict(zip(names, vals)), env))
            # begin
            if len(x) < 2:
                raise LispError(6)
            v = None
            for e in x[1:]:
                v = self.ev(e, env)
            return v
        f = self.ev(h, env)
        args = [self.ev(a, env) for a in x[1:]]
        return self.apply(f, args)

    def apply(self, f, args):
        if isinstance(f, Builtin):
            name = f.name
            na = len(args)
            if name == '-':
                if na not in (1, 2):
                    raise LispError(3)
            elif name == 'print':
                if na != 1:
                    raise LispError(3)
            elif na != 2:
                raise LispError(3)
            for a in args:
                if not isinstance(a, int):
                    raise LispError(2)
            if name == 'print':
                if len(self.printed) >= 30:
                    raise LispError(9)
                self.printed.append(args[0])
                return args[0]
            if name == '<':
                return 1 if args[0] < args[1] else 0
            if name == '=':
                return 1 if args[0] == args[1] else 0
            if name == '-' and na == 1:
                r = -args[0]
            else:
                x, y = args
                if name == '+':
                    r = x + y
                elif name == '-':
                    r = x - y
                elif name == '*':
                    r = x * y
                else:
                    if y == 0:
                        raise LispError(4)
                    q = abs(x) // abs(y)
                    if (x < 0) != (y < 0):
                        q = -q
                    if name == 'mod':
                        return x - y * q
                    r = q
            if r < LO or r > HI:
                raise LispError(5)
            return r
        if isinstance(f, Closure):
            if len(args) != len(f.params):
                raise LispError(3)
            if self.depth >= 100:
                raise LispError(7)
            if self.calls >= 2000:
                raise LispError(8)
            self.calls += 1
            self.depth += 1
            r = self.ev(f.body, (dict(zip(f.params, args)), f.env))
            self.depth -= 1
            return r
        raise LispError(2)


def _run(src):
    forms, err = _read(src)
    if forms is None:
        return [-1, err]
    it = _Interp()
    try:
        for form in forms:
            it.ev(form, None, True)
    except LispError as e:
        return [e.code] + it.printed
    return [0] + it.printed


def lisp_eval(src: list[int]) -> list[int]:
    if sys.getrecursionlimit() < 1000000:
        sys.setrecursionlimit(1000000)
    result = []
    errs = []

    def target():
        try:
            result.append(_run(src))
        except BaseException as e:  # pragma: no cover
            errs.append(e)

    try:
        old = threading.stack_size(512 * 1024 * 1024)
    except Exception:
        old = None
    try:
        th = threading.Thread(target=target)
        th.start()
        th.join()
    finally:
        if old is not None:
            threading.stack_size(old)
    if errs:
        raise errs[0]
    return result[0]
