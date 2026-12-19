import sys
import threading

_KEYWORDS = frozenset(["define", "lambda", "if", "let", "begin"])
_SYMCHARS = frozenset("abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_")
_LO = -(2 ** 63)
_HI = 2 ** 63 - 1


class _Err(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _Builtin:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name


class _Closure:
    __slots__ = ("params", "body", "env")

    def __init__(self, params, body, env):
        self.params = params
        self.body = body
        self.env = env


def _is_int_token(tok):
    s = tok[1:] if tok.startswith("-") else tok
    return len(s) > 0 and all("0" <= c <= "9" for c in s)


def _read(text):
    """Return (forms, None) or (None, errpos)."""
    n = len(text)
    i = 0
    stack = [[]]
    while i < n:
        c = text[i]
        if c == " " or c == "\n":
            i += 1
        elif c == ";":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "(":
            stack.append([])
            i += 1
        elif c == ")":
            if len(stack) == 1:
                return None, i
            lst = stack.pop()
            stack[-1].append(lst)
            i += 1
        else:
            j = i
            while j < n and text[j] not in " \n;()":
                j += 1
            tok = text[i:j]
            if _is_int_token(tok):
                v = int(tok)
                if v < -10 ** 12 or v > 10 ** 12:
                    return None, i
                stack[-1].append(v)
            else:
                if not all(ch in _SYMCHARS for ch in tok):
                    return None, i
                stack[-1].append(tok)
            i = j
    if len(stack) > 1:
        return None, n
    return stack[0], None


def _is_name(x):
    return isinstance(x, str) and x not in _KEYWORDS


def _check_params(p):
    if not isinstance(p, list):
        return False
    if not all(_is_name(q) for q in p):
        return False
    return len(set(p)) == len(p)


class _Interp:
    def __init__(self):
        self.glob = {name: _Builtin(name)
                     for name in ["+", "-", "*", "/", "mod", "<", "=", "print"]}
        self.printed = []
        self.depth = 0
        self.calls = 0

    def ev(self, x, env, top):
        if isinstance(x, int):
            return x
        if isinstance(x, str):
            if x in _KEYWORDS:
                raise _Err(6)
            e = env
            while e is not None:
                d = e[0]
                if x in d:
                    return d[x]
                e = e[1]
            if x in self.glob:
                return self.glob[x]
            raise _Err(1)
        if len(x) == 0:
            raise _Err(6)
        h = x[0]
        if isinstance(h, str) and h in _KEYWORDS:
            if h == "define":
                if not top or len(x) != 3:
                    raise _Err(6)
                target = x[1]
                if _is_name(target):
                    val = self.ev(x[2], env, False)
                    self.glob[target] = val
                    return val
                if isinstance(target, list) and len(target) >= 1 \
                        and _is_name(target[0]) and _check_params(target[1:]):
                    clo = _Closure(target[1:], x[2], env)
                    self.glob[target[0]] = clo
                    return clo
                raise _Err(6)
            if h == "lambda":
                if len(x) != 3 or not _check_params(x[1]):
                    raise _Err(6)
                return _Closure(x[1], x[2], env)
            if h == "if":
                if len(x) != 4:
                    raise _Err(6)
                c = self.ev(x[1], env, False)
                if not isinstance(c, int):
                    raise _Err(2)
                return self.ev(x[2] if c != 0 else x[3], env, False)
            if h == "let":
                if len(x) != 3 or not isinstance(x[1], list):
                    raise _Err(6)
                names = []
                for b in x[1]:
                    if not isinstance(b, list) or len(b) != 2 or not _is_name(b[0]):
                        raise _Err(6)
                    names.append(b[0])
                if len(set(names)) != len(names):
                    raise _Err(6)
                vals = [self.ev(b[1], env, False) for b in x[1]]
                return self.ev(x[2], (dict(zip(names, vals)), env), False)
            # begin
            if len(x) < 2:
                raise _Err(6)
            v = None
            for sub in x[1:]:
                v = self.ev(sub, env, False)
            return v
        f = self.ev(h, env, False)
        args = [self.ev(a, env, False) for a in x[1:]]
        if isinstance(f, _Closure):
            if len(args) != len(f.params):
                raise _Err(3)
            if self.depth >= 100:
                raise _Err(7)
            if self.calls >= 2000:
                raise _Err(8)
            self.calls += 1
            self.depth += 1
            try:
                return self.ev(f.body, (dict(zip(f.params, args)), f.env), False)
            finally:
                self.depth -= 1
        if isinstance(f, _Builtin):
            return self.builtin(f.name, args)
        raise _Err(2)

    def builtin(self, name, args):
        na = len(args)
        if name == "-":
            if na not in (1, 2):
                raise _Err(3)
        elif name == "print":
            if na != 1:
                raise _Err(3)
        elif na != 2:
            raise _Err(3)
        for a in args:
            if not isinstance(a, int):
                raise _Err(2)
        if name == "print":
            if len(self.printed) >= 30:
                raise _Err(9)
            self.printed.append(args[0])
            return args[0]
        if name == "<":
            return 1 if args[0] < args[1] else 0
        if name == "=":
            return 1 if args[0] == args[1] else 0
        if name == "mod":
            x, y = args
            if y == 0:
                raise _Err(4)
            return x - y * _tdiv(x, y)
        if name == "-" and na == 1:
            r = -args[0]
        else:
            x, y = args
            if name == "+":
                r = x + y
            elif name == "-":
                r = x - y
            elif name == "*":
                r = x * y
            else:  # "/"
                if y == 0:
                    raise _Err(4)
                r = _tdiv(x, y)
        if r < _LO or r > _HI:
            raise _Err(5)
        return r


def _tdiv(x, y):
    q = abs(x) // abs(y)
    return q if (x >= 0) == (y >= 0) else -q


def _run(src):
    text = "".join(chr(c) for c in src)
    forms, perr = _read(text)
    if perr is not None:
        return [-1, perr]
    it = _Interp()
    try:
        for form in forms:
            it.ev(form, None, True)
    except _Err as e:
        return [e.code] + it.printed
    return [0] + it.printed


def lisp_eval(src: list[int]) -> list[int]:
    result = []
    exc = []

    def target():
        try:
            result.append(_run(src))
        except BaseException as e:  # pragma: no cover
            exc.append(e)

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, 200000))
    old_stack = threading.stack_size()
    try:
        try:
            threading.stack_size(512 * 1024 * 1024)
        except (ValueError, RuntimeError):
            threading.stack_size(64 * 1024 * 1024)
        t = threading.Thread(target=target)
        t.start()
        t.join()
    finally:
        threading.stack_size(old_stack)
    if exc:
        raise exc[0]
    return result[0]
