LO = -(2 ** 63)
HI = 2 ** 63 - 1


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


def _parse(toks):
    pos = [0]

    def peek():
        return toks[pos[0]][0] if pos[0] < len(toks) else None

    def expr():
        node = term()
        while peek() in ('+', '-'):
            op = peek()
            pos[0] += 1
            node = ('b', op, node, term())
        return node

    def term():
        node = unary()
        while peek() in ('*', '/', '%'):
            op = peek()
            pos[0] += 1
            node = ('b', op, node, unary())
        return node

    def unary():
        if peek() == '-':
            pos[0] += 1
            return ('u', unary())
        return primary()

    def primary():
        t = peek()
        if t == 'n':
            v = toks[pos[0]][1]
            pos[0] += 1
            return ('n', v)
        if t == '(':
            pos[0] += 1
            node = expr()
            if peek() != ')':
                raise _Err(1)
            pos[0] += 1
            return node
        raise _Err(1)

    node = expr()
    if pos[0] != len(toks):
        raise _Err(1)
    return node


def _chk(v):
    if v < LO or v > HI:
        raise _Err(3)
    return v


def _eval(node):
    k = node[0]
    if k == 'n':
        return _chk(node[1])
    if k == 'u':
        return _chk(-_eval(node[1]))
    op, l, r = node[1], node[2], node[3]
    a = _eval(l)
    b = _eval(r)
    if op == '+':
        return _chk(a + b)
    if op == '-':
        return _chk(a - b)
    if op == '*':
        return _chk(a * b)
    if b == 0:
        raise _Err(2)
    if op == '/':
        return _chk(a // b)
    return _chk(a % b)


def eval_expr(s: list[int]) -> list[int]:
    try:
        node = _parse(_tokenize(s))
    except _Err as e:
        return [e.code, 0]
    try:
        return [0, _eval(node)]
    except _Err as e:
        return [e.code, 0]
