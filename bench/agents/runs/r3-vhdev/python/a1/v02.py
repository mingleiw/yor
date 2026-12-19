def _parse(pat):
    """Return list of elements or None if invalid.
    Elements: ('lit', c), ('any',), ('star', double: bool), ('cls', neg, set)."""
    els = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        if c == '*':
            j = i
            while j < n and pat[j] == '*':
                j += 1
            els.append(('star', j - i >= 2))
            i = j
        elif c == '?':
            els.append(('any',))
            i += 1
        elif c == '\\':
            if i + 1 >= n:
                return None
            els.append(('lit', pat[i + 1]))
            i += 2
        elif c == '[':
            i += 1
            neg = False
            if i < n and pat[i] == '!':
                neg = True
                i += 1
            members = set()
            first = True
            closed = False
            while True:
                if i >= n:
                    return None
                ch = pat[i]
                if ch == ']' and not first:
                    closed = True
                    i += 1
                    break
                # read element x
                if ch == '\\':
                    if i + 1 >= n:
                        return None
                    x = pat[i + 1]
                    i += 2
                else:
                    x = ch
                    i += 1
                first = False
                if i + 1 < n and pat[i] == '-' and pat[i + 1] != ']':
                    i += 1
                    if pat[i] == '\\':
                        if i + 1 >= n:
                            return None
                        y = pat[i + 1]
                        i += 2
                    else:
                        y = pat[i]
                        i += 1
                    if ord(x) > ord(y):
                        return None
                    for k in range(ord(x), ord(y) + 1):
                        members.add(chr(k))
                else:
                    members.add(x)
            assert closed
            els.append(('cls', neg, members))
        else:
            els.append(('lit', c))
            i += 1
    return els


def glob_match(pat: list[int], text: list[int]) -> int:
    p = "".join(chr(c) for c in pat)
    t = "".join(chr(c) for c in text)
    els = _parse(p)
    if els is None:
        return -1
    n = len(t)
    hidden = [t[k] == '.' and (k == 0 or t[k - 1] == '/') for k in range(n)]
    m = len(els)
    # dp[i][j]: elements i.. match text j..
    dp = [[False] * (n + 1) for _ in range(m + 1)]
    dp[m][n] = True
    for i in range(m - 1, -1, -1):
        e = els[i]
        for j in range(n, -1, -1):
            kind = e[0]
            if kind == 'star':
                double = e[1]
                res = False
                k = j
                while True:
                    if dp[i + 1][k]:
                        res = True
                        break
                    if k >= n:
                        break
                    if hidden[k] or (not double and t[k] == '/'):
                        break
                    k += 1
                dp[i][j] = res
            else:
                if j >= n:
                    dp[i][j] = False
                    continue
                ch = t[j]
                if kind == 'lit':
                    ok = ch == e[1]
                elif kind == 'any':
                    ok = ch != '/' and not hidden[j]
                else:
                    _, neg, members = e
                    if ch == '/' or hidden[j]:
                        ok = False
                    else:
                        ok = (ch in members) != neg
                dp[i][j] = ok and dp[i + 1][j + 1]
    return 1 if dp[0][0] else 0
