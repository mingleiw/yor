from functools import lru_cache

_STAR1, _STAR2, _ANY, _LIT, _CLASS = range(5)


def _tokenize(p):
    toks = []
    n = len(p)
    i = 0
    while i < n:
        c = p[i]
        if c == 42:  # '*'
            j = i
            while j < n and p[j] == 42:
                j += 1
            toks.append((_STAR1 if j - i == 1 else _STAR2,))
            i = j
        elif c == 63:  # '?'
            toks.append((_ANY,))
            i += 1
        elif c == 92:  # '\\'
            if i + 1 >= n:
                return None
            toks.append((_LIT, p[i + 1]))
            i += 2
        elif c == 91:  # '['
            i += 1
            neg = False
            if i < n and p[i] == 33:  # '!'
                neg = True
                i += 1
            members = set()
            first = True
            while True:
                if i >= n:
                    return None
                if p[i] == 93 and not first:  # ']'
                    i += 1
                    break
                # read element x
                if p[i] == 92:
                    if i + 1 >= n:
                        return None
                    x = p[i + 1]
                    i += 2
                else:
                    x = p[i]
                    i += 1
                first = False
                if i + 1 < n and p[i] == 45 and p[i + 1] != 93:  # range
                    i += 1
                    if p[i] == 92:
                        if i + 1 >= n:
                            return None
                        y = p[i + 1]
                        i += 2
                    else:
                        y = p[i]
                        i += 1
                    if x > y:
                        return None
                    members.update(range(x, y + 1))
                else:
                    members.add(x)
            toks.append((_CLASS, neg, frozenset(members)))
        else:
            toks.append((_LIT, c))
            i += 1
    return toks


def glob_match(pat: list[int], text: list[int]) -> int:
    toks = _tokenize(list(pat))
    if toks is None:
        return -1
    t = list(text)
    n = len(t)
    hidden = [t[j] == 46 and (j == 0 or t[j - 1] == 47) for j in range(n)]
    m = len(toks)

    @lru_cache(maxsize=None)
    def go(pi, ti):
        if pi == m:
            return ti == n
        tok = toks[pi]
        kind = tok[0]
        if kind == _STAR1 or kind == _STAR2:
            k = ti
            while True:
                if go(pi + 1, k):
                    return True
                if k < n and not hidden[k] and (kind == _STAR2 or t[k] != 47):
                    k += 1
                else:
                    return False
        if ti >= n:
            return False
        ch = t[ti]
        if kind == _LIT:
            ok = ch == tok[1]
        elif kind == _ANY:
            ok = ch != 47 and not hidden[ti]
        else:
            ok = ch != 47 and not hidden[ti] and ((ch in tok[2]) != tok[1])
        return ok and go(pi + 1, ti + 1)

    return 1 if go(0, 0) else 0
