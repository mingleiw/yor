import sys

sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))


class _DocErr(Exception):
    def __init__(self, pos):
        self.pos = pos


_LIMIT = 10 ** 15


def _parse_doc(s):
    n = len(s)
    st = {'i': 0}

    def err(p):
        raise _DocErr(p)

    def ws():
        i = st['i']
        while i < n and (s[i] == 32 or s[i] == 10):
            i += 1
        st['i'] = i

    def lit(word, val):
        i = st['i']
        for ch in word:
            if i >= n:
                err(n)
            if s[i] != ch:
                err(i)
            i += 1
        st['i'] = i
        return val

    def pstring():
        i = st['i'] + 1  # past opening quote
        chars = []
        while True:
            if i >= n:
                err(n)
            c = s[i]
            if c == 34:
                i += 1
                break
            if c == 92:
                i += 1
                if i >= n:
                    err(n)
                d = s[i]
                if d == 34 or d == 92:
                    chars.append(d)
                elif d == 110:
                    chars.append(10)
                else:
                    err(i)
                i += 1
            elif 32 <= c <= 126:
                chars.append(c)
                i += 1
            else:
                err(i)
        st['i'] = i
        return tuple(chars)

    def pnumber():
        start = st['i']
        i = start
        if s[i] == 45:
            i += 1
            if i >= n:
                err(n)
        if s[i] == 48:
            i += 1
        elif 49 <= s[i] <= 57:
            while i < n and 48 <= s[i] <= 57:
                i += 1
        else:
            err(i)
        v = int(bytes(s[start:i]).decode())
        if v > _LIMIT or v < -_LIMIT:
            err(start)
        st['i'] = i
        return ('n', v)

    def pvalue():
        i = st['i']
        if i >= n:
            err(n)
        c = s[i]
        if c == 123:
            return pobject()
        if c == 91:
            return parray()
        if c == 34:
            return ('s', len(pstring()))
        if c == 45 or 48 <= c <= 57:
            return pnumber()
        if c == 116:
            return lit(b'true', ('t',))
        if c == 102:
            return lit(b'false', ('f',))
        if c == 110:
            return lit(b'null', ('z',))
        err(i)

    def pobject():
        st['i'] += 1
        ws()
        i = st['i']
        if i >= n:
            err(n)
        members = []
        if s[i] == 125:
            st['i'] = i + 1
            return ('o', members)
        seen = set()
        while True:
            i = st['i']
            if i >= n:
                err(n)
            if s[i] != 34:
                err(i)
            kstart = i
            key = pstring()
            if key in seen:
                err(kstart)
            seen.add(key)
            ws()
            i = st['i']
            if i >= n:
                err(n)
            if s[i] != 58:
                err(i)
            st['i'] = i + 1
            ws()
            val = pvalue()
            members.append((key, val))
            ws()
            i = st['i']
            if i >= n:
                err(n)
            if s[i] == 44:
                st['i'] = i + 1
                ws()
                continue
            if s[i] == 125:
                st['i'] = i + 1
                return ('o', members)
            err(i)

    def parray():
        st['i'] += 1
        ws()
        i = st['i']
        if i >= n:
            err(n)
        elems = []
        if s[i] == 93:
            st['i'] = i + 1
            return ('a', elems)
        while True:
            ws()
            elems.append(pvalue())
            ws()
            i = st['i']
            if i >= n:
                err(n)
            if s[i] == 44:
                st['i'] = i + 1
                continue
            if s[i] == 93:
                st['i'] = i + 1
                return ('a', elems)
            err(i)

    ws()
    v = pvalue()
    ws()
    if st['i'] < n:
        err(st['i'])
    return v


class _PathErr(Exception):
    def __init__(self, pos):
        self.pos = pos


def _is_name(c):
    return (65 <= c <= 90) or (97 <= c <= 122) or (48 <= c <= 57) or c == 95


def _parse_path(p):
    m = len(p)

    def err(x):
        raise _PathErr(x)

    if m == 0:
        err(0)
    if p[0] != 36:
        err(0)
    j = 1
    steps = []

    def read_name(j):
        k = j
        while k < m and _is_name(p[k]):
            k += 1
        return tuple(p[j:k]), k

    while j < m:
        c = p[j]
        if c == 46:  # '.'
            j += 1
            if j >= m:
                err(m)
            c2 = p[j]
            if c2 == 42:
                steps.append(('*',))
                j += 1
            elif c2 == 46:
                j += 1
                if j >= m:
                    err(m)
                if not _is_name(p[j]):
                    err(j)
                name, j = read_name(j)
                steps.append(('..', name))
            elif _is_name(c2):
                name, j = read_name(j)
                steps.append(('.', name))
            else:
                err(j)
        elif c == 91:  # '['
            j += 1
            if j >= m:
                err(m)
            if p[j] == 42:
                j += 1
                if j >= m:
                    err(m)
                if p[j] != 93:
                    err(j)
                j += 1
                steps.append(('*',))
            else:
                neg = False
                if p[j] == 45:
                    neg = True
                    j += 1
                    if j >= m:
                        err(m)
                if not (48 <= p[j] <= 57):
                    err(j)
                ds = j
                cnt = 0
                while j < m and 48 <= p[j] <= 57 and cnt < 9:
                    j += 1
                    cnt += 1
                if j >= m:
                    err(m)
                if p[j] != 93:
                    err(j)
                v = int(bytes(p[ds:j]).decode())
                if neg:
                    v = -v
                j += 1
                steps.append(('i', v))
        else:
            err(j)
    return steps


def _descendants(v, name, out):
    if v[0] == 'o':
        for k, child in v[1]:
            if k == name:
                out.append(child)
            _descendants(child, name, out)
    elif v[0] == 'a':
        for child in v[1]:
            _descendants(child, name, out)


def _apply(step, v, out):
    kind = step[0]
    if kind == '.':
        if v[0] == 'o':
            for k, child in v[1]:
                if k == step[1]:
                    out.append(child)
                    break
    elif kind == '*':
        if v[0] == 'o':
            for _, child in v[1]:
                out.append(child)
        elif v[0] == 'a':
            out.extend(v[1])
    elif kind == '..':
        _descendants(v, step[1], out)
    else:  # index
        if v[0] == 'a':
            idx = step[1]
            L = len(v[1])
            if idx < 0:
                idx += L
            if 0 <= idx < L:
                out.append(v[1][idx])


def json_query(doc: list[int], path: list[int]) -> list[int]:
    try:
        root = _parse_doc(list(doc))
    except _DocErr as e:
        return [-1, e.pos]
    try:
        steps = _parse_path(list(path))
    except _PathErr as e:
        return [-2, e.pos]
    cur = [root]
    for step in steps:
        nxt = []
        for v in cur:
            _apply(step, v, nxt)
        cur = nxt
    res = [len(cur)]
    for v in cur:
        k = v[0]
        if k == 'n':
            res += [0, v[1]]
        elif k == 's':
            res += [1, v[1]]
        elif k == 't':
            res += [2, 1]
        elif k == 'f':
            res += [2, 0]
        elif k == 'z':
            res += [3, 0]
        elif k == 'a':
            res += [4, len(v[1])]
        else:
            res += [5, len(v[1])]
    return res
