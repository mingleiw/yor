def _parse(s: list[int]):
    if len(s) == 0:
        return None
    fields = []
    cur = []
    for c in s:
        if c == 46:  # '.'
            if not cur:
                return None
            fields.append(int("".join(cur)))
            cur = []
        elif 48 <= c <= 57:
            cur.append(chr(c))
        else:
            return None
    if not cur:
        return None
    fields.append(int("".join(cur)))
    return fields


def version_compare(a: list[int], b: list[int]) -> int:
    fa = _parse(a)
    fb = _parse(b)
    if fa is None or fb is None:
        return 2
    n = max(len(fa), len(fb))
    fa = fa + [0] * (n - len(fa))
    fb = fb + [0] * (n - len(fb))
    for x, y in zip(fa, fb):
        if x < y:
            return -1
        if x > y:
            return 1
    return 0
