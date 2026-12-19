class _Invalid(Exception):
    pass


_QUANT = set(map(ord, '*+?{'))
_NOT_PLAIN = set(map(ord, '()|[.\\*+?{'))


class _Parser:
    def __init__(self, pat):
        self.p = pat
        self.i = 0
        self.n = len(pat)

    def peek(self):
        return self.p[self.i] if self.i < self.n else None

    def parse(self):
        node = self.alt()
        if self.i != self.n:
            raise _Invalid()  # stray ')'
        return node

    def alt(self):
        seqs = [self.seq()]
        while self.peek() == ord('|'):
            self.i += 1
            seqs.append(self.seq())
        return ('alt', seqs)

    def seq(self):
        pieces = []
        while True:
            c = self.peek()
            if c is None or c == ord('|') or c == ord(')'):
                break
            atom = self.atom()
            c = self.peek()
            if c is not None and c in _QUANT:
                lo, hi = self.quant()
                if self.peek() is not None and self.peek() in _QUANT:
                    raise _Invalid()
                atom = ('rep', atom, lo, hi)
            pieces.append(atom)
        return ('seq', pieces)

    def number(self):
        start = self.i
        while self.i < self.n and 48 <= self.p[self.i] <= 57:
            self.i += 1
        k = self.i - start
        if k < 1 or k > 2:
            raise _Invalid()
        return int(bytes(self.p[start:self.i]).decode())

    def quant(self):
        c = self.p[self.i]
        self.i += 1
        if c == ord('*'):
            return 0, None
        if c == ord('+'):
            return 1, None
        if c == ord('?'):
            return 0, 1
        # '{'
        m = self.number()
        if m > 20:
            raise _Invalid()
        c = self.peek()
        if c == ord('}'):
            self.i += 1
            return m, m
        if c != ord(','):
            raise _Invalid()
        self.i += 1
        if self.peek() == ord('}'):
            self.i += 1
            return m, None
        nn = self.number()
        if nn > 20 or m > nn:
            raise _Invalid()
        if self.peek() != ord('}'):
            raise _Invalid()
        self.i += 1
        return m, nn

    def atom(self):
        c = self.p[self.i]
        if c == ord('('):
            self.i += 1
            node = self.alt()
            if self.peek() != ord(')'):
                raise _Invalid()
            self.i += 1
            return node
        if c == ord('.'):
            self.i += 1
            return ('any',)
        if c == ord('['):
            return self.cls()
        if c == ord('\\'):
            if self.i + 1 >= self.n:
                raise _Invalid()
            ch = self.p[self.i + 1]
            self.i += 2
            return ('set', frozenset([ch]), False)
        if c in _NOT_PLAIN:
            # quantifier with no atom, or other special char
            raise _Invalid()
        self.i += 1
        return ('set', frozenset([c]), False)

    def element(self):
        if self.i >= self.n:
            raise _Invalid()
        c = self.p[self.i]
        if c == ord('\\'):
            if self.i + 1 >= self.n:
                raise _Invalid()
            ch = self.p[self.i + 1]
            self.i += 2
            return ch
        self.i += 1
        return c

    def cls(self):
        self.i += 1  # '['
        neg = False
        if self.peek() == ord('^'):
            neg = True
            self.i += 1
        members = set()
        first = True
        while True:
            if self.i >= self.n:
                raise _Invalid()
            if self.p[self.i] == ord(']') and not first:
                self.i += 1
                break
            first = False
            x = self.element()
            if (self.i + 1 < self.n and self.p[self.i] == ord('-')
                    and self.p[self.i + 1] != ord(']')):
                self.i += 1
                y = self.element()
                if x > y:
                    raise _Invalid()
                members.update(range(x, y + 1))
            else:
                members.add(x)
        return ('set', frozenset(members), neg)


def _matcher(text):
    n = len(text)
    memo = {}

    def ends(node, start):
        key = (id(node), start)
        r = memo.get(key)
        if r is not None:
            return r
        t = node[0]
        if t == 'any':
            r = frozenset([start + 1]) if start < n else frozenset()
        elif t == 'set':
            if start < n and ((text[start] in node[1]) != node[2]):
                r = frozenset([start + 1])
            else:
                r = frozenset()
        elif t == 'seq':
            cur = {start}
            for pc in node[1]:
                nxt = set()
                for s in cur:
                    nxt |= ends(pc, s)
                cur = nxt
                if not cur:
                    break
            r = frozenset(cur)
        elif t == 'alt':
            acc = set()
            for sq in node[1]:
                acc |= ends(sq, start)
            r = frozenset(acc)
        else:  # rep
            _, sub, lo, hi = node
            cur = {start}
            result = set()
            if lo == 0:
                result |= cur
            k = 0
            seen_at_least_lo = set()
            while True:
                if hi is not None and k >= hi:
                    break
                nxt = set()
                for s in cur:
                    nxt |= ends(sub, s)
                k += 1
                if k >= lo:
                    if hi is None:
                        new = nxt - seen_at_least_lo
                        result |= nxt
                        seen_at_least_lo |= nxt
                        if not new:
                            break
                        cur = new
                        continue
                    result |= nxt
                cur = nxt
                if not cur:
                    break
            r = frozenset(result)
        memo[key] = r
        return r

    return ends


def regex_match(pat: list[int], text: list[int]) -> int:
    try:
        tree = _Parser(list(pat)).parse()
    except _Invalid:
        return -1
    ends = _matcher(list(text))
    return 1 if len(text) in ends(tree, 0) else 0
