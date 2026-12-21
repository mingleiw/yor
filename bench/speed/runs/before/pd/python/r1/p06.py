import sys
import threading

_KW = frozenset(['define', 'lambda', 'if', 'let', 'begin'])
_SYMCH = frozenset('abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_')
_LO = -(1 << 63)
_HI = (1 << 63) - 1
_LIMIT = 10 ** 12


class _Err(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _Sym(str):
    pass


class _Builtin:
    __slots__ = ('name',)

    def __init__(self, name):
        self.name = name


class _Lam:
    __slots__ = ('params', 'body', 'env')

    def __init__(self, params, body, env):
        self.params = params
        self.body = body
        self.env = env


def _read(src):
    s = ''.join(chr(c) for c in src)
    n = len(s)
    i = 0
    stack = [[]]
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
            stack.append([])
            i += 1
            continue
        if c == ')':
            if len(stack) == 1:
                return None, i
            lst = stack.pop()
            stack[-1].append(lst)
            i += 1
            continue
        j = i
        while j < n and s[j] not in ' \n;()':
            j += 1
        tok = s[i:j]
        body = tok[1:] if tok[0] == '-' else tok
        if body and all('0' <= ch <= '9' for ch in body):
            v = int(tok)
            if v < -_LIMIT or v > _LIMIT:
                return None, i
            stack[-1].append(v)
        else:
            if not all(ch in _SYMCH for ch in tok):
                return None, i
            stack[-1].append(_Sym(tok))
        i = j
    if len(stack) > 1:
        return None, n
    return stack[0], None


def _is_name(v):
    return isinstance(v, _Sym) and v not in _KW


def _params_ok(lst):
    return (isinstance(lst, list) and all(_is_name(p) for p in lst)
            and len(set(lst)) == len(lst))


def _quot(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def _chk(v):
    if v < _LO or v > _HI:
        raise _Err(5)
    return v


class _Interp:
    def __init__(self):
        self.G = {name: _Builtin(name) for name in ['+', '-', '*', '/', 'mod', '<', '=', 'print']}
        self.out = []
        self.depth = 0
        self.calls = 0

    def lookup(self, name, env):
        e = env
        while e is not None:
            d, p = e
            if name in d:
                return d[name]
            e = p
        if name in self.G:
            return self.G[name]
        raise _Err(1)

    def ev(self, x, env, top=False):
        if isinstance(x, int):
            return x
        if isinstance(x, _Sym):
            if x in _KW:
                raise _Err(6)
            return self.lookup(x, env)
        # list
        if not x:
            raise _Err(6)
        h = x[0]
        if isinstance(h, _Sym) and h in _KW:
            if h == 'define':
                if not top or len(x) != 3:
                    raise _Err(6)
                tgt = x[1]
                if _is_name(tgt):
                    self.G[tgt] = self.ev(x[2], None)
                    return 0
                if (isinstance(tgt, list) and len(tgt) >= 1 and _is_name(tgt[0])
                        and _params_ok(tgt[1:])):
                    self.G[tgt[0]] = _Lam(tgt[1:], x[2], None)
                    return 0
                raise _Err(6)
            if h == 'lambda':
                if len(x) != 3 or not _params_ok(x[1]):
                    raise _Err(6)
                return _Lam(list(x[1]), x[2], env)
            if h == 'if':
                if len(x) != 4:
                    raise _Err(6)
                c = self.ev(x[1], env)
                if not isinstance(c, int):
                    raise _Err(2)
                return self.ev(x[2] if c != 0 else x[3], env)
            if h == 'let':
                if len(x) != 3 or not isinstance(x[1], list):
                    raise _Err(6)
                names = []
                for b in x[1]:
                    if not isinstance(b, list) or len(b) != 2 or not _is_name(b[0]):
                        raise _Err(6)
                    names.append(b[0])
                if len(set(names)) != len(names):
                    raise _Err(6)
                vals = [self.ev(b[1], env) for b in x[1]]
                return self.ev(x[2], (dict(zip(names, vals)), env))
            # begin
            if len(x) < 2:
                raise _Err(6)
            v = None
            for e in x[1:]:
                v = self.ev(e, env)
            return v
        f = self.ev(h, env)
        args = [self.ev(a, env) for a in x[1:]]
        return self.apply(f, args)

    def apply(self, f, args):
        if isinstance(f, _Lam):
            if len(args) != len(f.params):
                raise _Err(3)
            if self.depth >= 100:
                raise _Err(7)
            if self.calls >= 2000:
                raise _Err(8)
            self.calls += 1
            self.depth += 1
            try:
                return self.ev(f.body, (dict(zip(f.params, args)), f.env))
            finally:
                self.depth -= 1
        if isinstance(f, _Builtin):
            name = f.name
            na = len(args)
            if name == '-':
                if na not in (1, 2):
                    raise _Err(3)
            elif name == 'print':
                if na != 1:
                    raise _Err(3)
            elif na != 2:
                raise _Err(3)
            for a in args:
                if not isinstance(a, int):
                    raise _Err(2)
            if name == '+':
                return _chk(args[0] + args[1])
            if name == '-':
                if na == 1:
                    return _chk(-args[0])
                return _chk(args[0] - args[1])
            if name == '*':
                return _chk(args[0] * args[1])
            if name == '/':
                if args[1] == 0:
                    raise _Err(4)
                return _chk(_quot(args[0], args[1]))
            if name == 'mod':
                if args[1] == 0:
                    raise _Err(4)
                return args[0] - args[1] * _quot(args[0], args[1])
            if name == '<':
                return 1 if args[0] < args[1] else 0
            if name == '=':
                return 1 if args[0] == args[1] else 0
            # print
            if len(self.out) >= 30:
                raise _Err(9)
            self.out.append(args[0])
            return args[0]
        raise _Err(2)


def _run(src):
    prog, p = _read(src)
    if prog is None:
        return [-1, p]
    it = _Interp()
    try:
        for form in prog:
            it.ev(form, None, top=True)
    except _Err as e:
        return [e.code] + it.out
    return [0] + it.out


def lisp_eval(src: list[int]) -> list[int]:
    res = []
    err = []

    def target():
        try:
            res.append(_run(src))
        except BaseException as e:  # pragma: no cover
            err.append(e)

    old_lim = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_lim, 200000))
    old_ss = threading.stack_size()
    try:
        threading.stack_size(512 * 1024 * 1024)
        t = threading.Thread(target=target)
        t.start()
        t.join()
    finally:
        threading.stack_size(old_ss)
    if err:
        raise err[0]
    return res[0]
