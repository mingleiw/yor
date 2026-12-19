class _Invalid(Exception):
    pass


_SPECIAL = set(map(ord, "()|[.\\*+?{"))
_QUANT = set(map(ord, "*+?{"))


def _parse(pat):
    n = len(pat)
    pos = 0

    def peek():
        return pat[pos] if pos < n else None

    def parse_alt():
        nonlocal pos
        seqs = [parse_seq()]
        while peek() == ord('|'):
            pos += 1
            seqs.append(parse_seq())
        return ('alt', seqs)

    def parse_seq():
        nonlocal pos
        items = []
        while pos < n and pat[pos] not in (ord('|'), ord(')')):
            if pat[pos] in _QUANT:
                raise _Invalid
            atom = parse_atom()
            q = parse_quant()
            if q is not None:
                atom = ('rep', atom, q[0], q[1])
            items.append(atom)
        return ('seq', items)

    def parse_atom():
        nonlocal pos
        c = pat[pos]
        if c == ord('('):
            pos += 1
            inner = parse_alt()
            if peek() != ord(')'):
                raise _Invalid
            pos += 1
            return inner
        if c == ord('.'):
            pos += 1
            return ('any',)
        if c == ord('['):
            return parse_class()
        if c == ord('\\'):
            if pos + 1 >= n:
                raise _Invalid
            ch = pat[pos + 1]
            pos += 2
            return ('set', frozenset([ch]), False)
        pos += 1
        return ('set', frozenset([c]), False)

    def parse_class():
        nonlocal pos
        pos += 1  # '['
        neg = False
        if peek() == ord('^'):
            neg = True
            pos += 1
        members = set()
        first = True

        def read_elem():
            nonlocal pos
            if pos >= n:
                raise _Invalid
            ch = pat[pos]
            if ch == ord('\\'):
                if pos + 1 >= n:
                    raise _Invalid
                ch = pat[pos + 1]
                pos += 2
            else:
                pos += 1
            return ch

        while True:
            if pos >= n:
                raise _Invalid
            if pat[pos] == ord(']') and not first:
                pos += 1
                break
            first = False
            x = read_elem()
            if (pos + 1 < n and pat[pos] == ord('-')
                    and pat[pos + 1] != ord(']')):
                pos += 1
                y = read_elem()
                if x > y:
                    raise _Invalid
                members.update(range(x, y + 1))
            else:
                members.add(x)
        return ('set', frozenset(members), neg)

    def read_num():
        nonlocal pos
        start = pos
        while pos < n and ord('0') <= pat[pos] <= ord('9'):
            pos += 1
        k = pos - start
        if k < 1 or k > 2:
            raise _Invalid
        v = int(bytes(pat[start:pos]).decode())
        if v > 20:
            raise _Invalid
        return v

    def parse_quant():
        nonlocal pos
        c = peek()
        if c == ord('*'):
            pos += 1
            return (0, None)
        if c == ord('+'):
            pos += 1
            return (1, None)
        if c == ord('?'):
            pos += 1
            return (0, 1)
        if c == ord('{'):
            pos += 1
            m = read_num()
            c2 = peek()
            if c2 == ord('}'):
                pos += 1
                return (m, m)
            if c2 != ord(','):
                raise _Invalid
            pos += 1
            if peek() == ord('}'):
                pos += 1
                return (m, None)
            nn = read_num()
            if peek() != ord('}'):
                raise _Invalid
            pos += 1
            if m > nn:
                raise _Invalid
            return (m, nn)
        return None

    tree = parse_alt()
    if pos != n:
        raise _Invalid  # stray ')'
    return tree


def regex_match(pat: list[int], text: list[int]) -> int:
    try:
        tree = _parse(list(pat))
    except _Invalid:
        return -1
    text = list(text)
    L = len(text)
    memo = {}

    def ends(node, i):
        key = (id(node), i)
        r = memo.get(key)
        if r is not None:
            return r
        t = node[0]
        if t == 'any':
            r = frozenset([i + 1]) if i < L else frozenset()
        elif t == 'set':
            if i < L and ((text[i] in node[1]) != node[2]):
                r = frozenset([i + 1])
            else:
                r = frozenset()
        elif t == 'seq':
            cur = {i}
            for it in node[1]:
                nxt = set()
                for p in cur:
                    nxt |= ends(it, p)
                cur = nxt
                if not cur:
                    break
            r = frozenset(cur)
        elif t == 'alt':
            acc = set()
            for s in node[1]:
                acc |= ends(s, i)
            r = frozenset(acc)
        else:  # rep
            child, m, mx = node[1], node[2], node[3]
            cur = {i}
            for _ in range(m):
                nxt = set()
                for p in cur:
                    nxt |= ends(child, p)
                cur = nxt
                if not cur:
                    break
            acc = set(cur)
            if mx is None:
                frontier = set(cur)
                while frontier:
                    nxt = set()
                    for p in frontier:
                        nxt |= ends(child, p)
                    frontier = nxt - acc
                    acc |= nxt
            else:
                frontier = set(cur)
                for _ in range(mx - m):
                    nxt = set()
                    for p in frontier:
                        nxt |= ends(child, p)
                    frontier = nxt
                    acc |= nxt
                    if not frontier:
                        break
            r = frozenset(acc)
        memo[key] = r
        return r

    return 1 if L in ends(tree, 0) else 0
