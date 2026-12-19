_DIGITS = '0123456789'
_NAME = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_')
_LIMIT = 10 ** 15


class _Err(Exception):
    def __init__(self, p):
        super().__init__(p)
        self.p = p


class _Parser:
    def __init__(self, s):
        self.s = s
        self.n = len(s)
        self.i = 0

    def err(self, p=None):
        raise _Err(self.i if p is None else p)

    def peek(self):
        return self.s[self.i] if self.i < self.n else None

    def ws(self):
        while self.i < self.n and self.s[self.i] in ' \n':
            self.i += 1

    def document(self):
        self.ws()
        v = self.value()
        self.ws()
        if self.i < self.n:
            self.err()
        return v

    def value(self):
        c = self.peek()
        if c is None:
            self.err()
        if c == '{':
            return self.obj()
        if c == '[':
            return self.arr()
        if c == '"':
            _, length = self.string()
            return ('str', length)
        if c == '-' or c in _DIGITS:
            return self.number()
        for lit, val in (('true', ('bool', 1)), ('false', ('bool', 0)),
                         ('null', ('null', 0))):
            if c == lit[0]:
                for ch in lit:
                    if self.peek() != ch:
                        self.err()
                    self.i += 1
                return val
        self.err()

    def string(self):
        self.i += 1  # opening quote
        out = []
        while True:
            c = self.peek()
            if c is None:
                self.err()
            if c == '"':
                self.i += 1
                return ''.join(out), len(out)
            if c == '\\':
                self.i += 1
                c2 = self.peek()
                if c2 is None:
                    self.err()
                if c2 == '"':
                    out.append('"')
                elif c2 == '\\':
                    out.append('\\')
                elif c2 == 'n':
                    out.append('\n')
                else:
                    self.err()
                self.i += 1
                continue
            o = ord(c)
            if o < 32 or o > 126:
                self.err()
            out.append(c)
            self.i += 1

    def number(self):
        start = self.i
        if self.peek() == '-':
            self.i += 1
        c = self.peek()
        if c is None:
            self.err()
        if c == '0':
            self.i += 1
        elif c in '123456789':
            while self.i < self.n and self.s[self.i] in _DIGITS:
                self.i += 1
        else:
            self.err()
        v = int(self.s[start:self.i])
        if v > _LIMIT or v < -_LIMIT:
            self.err(start)
        return ('num', v)

    def obj(self):
        self.i += 1
        self.ws()
        members = []
        keys = set()
        if self.peek() == '}':
            self.i += 1
            return ('obj', members)
        while True:
            if self.peek() != '"':
                self.err()
            kstart = self.i
            key, _ = self.string()
            if key in keys:
                self.err(kstart)
            keys.add(key)
            self.ws()
            if self.peek() != ':':
                self.err()
            self.i += 1
            self.ws()
            v = self.value()
            members.append((key, v))
            self.ws()
            c = self.peek()
            if c == ',':
                self.i += 1
                self.ws()
                continue
            if c == '}':
                self.i += 1
                return ('obj', members)
            self.err()

    def arr(self):
        self.i += 1
        self.ws()
        elems = []
        if self.peek() == ']':
            self.i += 1
            return ('arr', elems)
        while True:
            elems.append(self.value())
            self.ws()
            c = self.peek()
            if c == ',':
                self.i += 1
                self.ws()
                continue
            if c == ']':
                self.i += 1
                return ('arr', elems)
            self.err()


def _parse_path(p):
    n = len(p)
    if n == 0 or p[0] != '$':
        raise _Err(0)
    i = 1
    steps = []
    while i < n:
        c = p[i]
        if c == '.':
            i += 1
            if i >= n:
                raise _Err(n)
            c = p[i]
            if c == '*':
                steps.append(('all', None))
                i += 1
            elif c == '.':
                i += 1
                j = i
                while i < n and p[i] in _NAME:
                    i += 1
                if i == j:
                    raise _Err(i)
                steps.append(('desc', p[j:i]))
            elif c in _NAME:
                j = i
                while i < n and p[i] in _NAME:
                    i += 1
                steps.append(('key', p[j:i]))
            else:
                raise _Err(i)
        elif c == '[':
            i += 1
            if i >= n:
                raise _Err(n)
            c = p[i]
            if c == '*':
                i += 1
                if i >= n:
                    raise _Err(n)
                if p[i] != ']':
                    raise _Err(i)
                i += 1
                steps.append(('all', None))
            else:
                neg = False
                if c == '-':
                    neg = True
                    i += 1
                j = i
                while i < n and p[i] in _DIGITS and i - j < 9:
                    i += 1
                if i == j:
                    raise _Err(i)
                if i >= n:
                    raise _Err(n)
                if p[i] != ']':
                    raise _Err(i)
                v = int(p[j:i])
                steps.append(('idx', -v if neg else v))
                i += 1
        else:
            raise _Err(i)
    return steps


def _desc(v, name, out):
    if v[0] == 'obj':
        for k, x in v[1]:
            if k == name:
                out.append(x)
            _desc(x, name, out)
    elif v[0] == 'arr':
        for x in v[1]:
            _desc(x, name, out)


def _describe(v):
    t = v[0]
    if t == 'num':
        return [0, v[1]]
    if t == 'str':
        return [1, v[1]]
    if t == 'bool':
        return [2, v[1]]
    if t == 'null':
        return [3, 0]
    if t == 'arr':
        return [4, len(v[1])]
    return [5, len(v[1])]


def json_query(doc: list[int], path: list[int]) -> list[int]:
    s = ''.join(chr(c) for c in doc)
    try:
        root = _Parser(s).document()
    except _Err as e:
        return [-1, e.p]
    try:
        steps = _parse_path(''.join(chr(c) for c in path))
    except _Err as e:
        return [-2, e.p]
    cur = [root]
    for kind, arg in steps:
        nxt = []
        for v in cur:
            if kind == 'key':
                if v[0] == 'obj':
                    for k, x in v[1]:
                        if k == arg:
                            nxt.append(x)
                            break
            elif kind == 'all':
                if v[0] == 'obj':
                    nxt.extend(x for _, x in v[1])
                elif v[0] == 'arr':
                    nxt.extend(v[1])
            elif kind == 'idx':
                if v[0] == 'arr':
                    i = arg
                    if i < 0:
                        i += len(v[1])
                    if 0 <= i < len(v[1]):
                        nxt.append(v[1][i])
            else:
                _desc(v, arg, nxt)
        cur = nxt
    out = [len(cur)]
    for v in cur:
        out += _describe(v)
    return out
