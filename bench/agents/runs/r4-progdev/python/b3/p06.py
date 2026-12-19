import sys

_KEYWORDS = frozenset(('define', 'lambda', 'if', 'let', 'begin'))
_SYMCHARS = frozenset('abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_')
_LIM = 10 ** 12
_MIN = -(2 ** 63)
_MAX = 2 ** 63 - 1


class _Err(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _Builtin:
    __slots__ = ('name',)

    def __init__(self, name):
        self.name = name


class _Lambda:
    __slots__ = ('params', 'body', 'env')

    def __init__(self, params, body, env):
        self.params = params
        self.body = body
        self.env = env


class _Sym(str):
    pass


def _is_int_token(tok):
    t = tok[1:] if tok.startswith('-') else tok
    return len(t) > 0 and all('0' <= c <= '9' for c in t)


def _read(s):
    """Return (forms, None) or (None, errpos)."""
    n = len(s)
    stack = [[]]
    i = 0
    while i < n:
        c = s[i]
        if c == ' ' or c == '\n':
            i += 1
        elif c == ';':
            while i < n and s[i] != '\n':
                i += 1
        elif c == '(':
            stack.append([])
            i += 1
        elif c == ')':
            if len(stack) == 1:
                return None, i
            top = stack.pop()
            stack[-1].append(top)
            i += 1
        else:
            j = i
            while j < n and s[j] not in ' \n;()':
                j += 1
            tok = s[i:j]
            if _is_int_token(tok):
                v = int(tok)
                if v < -_LIM or v > _LIM:
                    return None, i
                stack[-1].append(v)
            elif all(ch in _SYMCHARS for ch in tok):
                stack[-1].append(_Sym(tok))
            else:
                return None, i
            i = j
    if len(stack) > 1:
        return None, n
    return stack[0], None


def _is_name(x):
    return isinstance(x, _Sym) and x not in _KEYWORDS


def _good_params(p):
    return (isinstance(p, list) and all(_is_name(q) for q in p)
            and len(set(p)) == len(p))


def _chk(v):
    if v < _MIN or v > _MAX:
        raise _Err(5)
    return v


def _tdiv(x, y):
    q = abs(x) // abs(y)
    return -q if (x < 0) != (y < 0) else q


def lisp_eval(src: list[int]) -> list[int]:
    s = ''.join(chr(c) for c in src)
    forms, err = _read(s)
    if forms is None:
        return [-1, err]

    if sys.getrecursionlimit() < 200000:
        sys.setrecursionlimit(200000)

    G = {name: _Builtin(name) for name in ('+', '-', '*', '/', 'mod', '<', '=', 'print')}
    printed = []
    st = [0, 0]  # depth, total lambda calls

    def apply_builtin(name, args):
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
        if name == '*':
            return _chk(args[0] * args[1])
        if name == '-':
            if na == 1:
                return _chk(-args[0])
            return _chk(args[0] - args[1])
        if name == '/':
            if args[1] == 0:
                raise _Err(4)
            return _chk(_tdiv(args[0], args[1]))
        if name == 'mod':
            if args[1] == 0:
                raise _Err(4)
            return args[0] - args[1] * _tdiv(args[0], args[1])
        if name == '<':
            return 1 if args[0] < args[1] else 0
        if name == '=':
            return 1 if args[0] == args[1] else 0
        # print
        if len(printed) >= 30:
            raise _Err(9)
        printed.append(args[0])
        return args[0]

    def ev(x, env, top=False):
        if isinstance(x, _Sym):
            if x in _KEYWORDS:
                raise _Err(6)
            e = env
            while e is not None:
                d, e = e
                if x in d:
                    return d[x]
            if x in G:
                return G[x]
            raise _Err(1)
        if isinstance(x, int):
            return x
        # list
        if not x:
            raise _Err(6)
        h = x[0]
        if isinstance(h, _Sym) and h in _KEYWORDS:
            if h == 'define':
                if len(x) != 3:
                    raise _Err(6)
                tgt = x[1]
                if _is_name(tgt):
                    pass
                elif (isinstance(tgt, list) and len(tgt) >= 1 and _is_name(tgt[0])
                      and _good_params(tgt[1:])):
                    pass
                else:
                    raise _Err(6)
                if not top:
                    raise _Err(6)
                if isinstance(tgt, list):
                    G[tgt[0]] = _Lambda(tgt[1:], x[2], env)
                else:
                    G[tgt] = ev(x[2], env)
                return 0
            if h == 'lambda':
                if len(x) != 3 or not _good_params(x[1]):
                    raise _Err(6)
                return _Lambda(x[1], x[2], env)
            if h == 'if':
                if len(x) != 4:
                    raise _Err(6)
                c = ev(x[1], env)
                if not isinstance(c, int):
                    raise _Err(2)
                return ev(x[2] if c != 0 else x[3], env)
            if h == 'let':
                if len(x) != 3 or not isinstance(x[1], list):
                    raise _Err(6)
                names = []
                for b in x[1]:
                    if not (isinstance(b, list) and len(b) == 2 and _is_name(b[0])):
                        raise _Err(6)
                    names.append(b[0])
                if len(set(names)) != len(names):
                    raise _Err(6)
                d = {}
                for b in x[1]:
                    d[b[0]] = ev(b[1], env)
                return ev(x[2], (d, env))
            # begin
            if len(x) < 2:
                raise _Err(6)
            v = 0
            for e in x[1:]:
                v = ev(e, env)
            return v
        # call
        f = ev(h, env)
        args = [ev(a, env) for a in x[1:]]
        if isinstance(f, _Builtin):
            return apply_builtin(f.name, args)
        if isinstance(f, _Lambda):
            if len(args) != len(f.params):
                raise _Err(3)
            if st[0] >= 100:
                raise _Err(7)
            if st[1] >= 2000:
                raise _Err(8)
            st[1] += 1
            st[0] += 1
            try:
                return ev(f.body, (dict(zip(f.params, args)), f.env))
            finally:
                st[0] -= 1
        raise _Err(2)

    code = 0
    try:
        for form in forms:
            ev(form, None, True)
    except _Err as e:
        code = e.code
    return [code] + printed
