def _parse(s: list[int]):
    if not s:
        return None
    fields = []
    cur = []
    for c in s:
        if c == 46:  # '.'
            if not cur:
                return None
            fields.append(int("".join(map(chr, cur))))
            cur = []
        elif 48 <= c <= 57:
            cur.append(c)
        else:
            return None
    if not cur:
        return None
    fields.append(int("".join(map(chr, cur))))
    return fields


def version_compare(a: list[int], b: list[int]) -> int:
    pa = _parse(a)
    pb = _parse(b)
    if pa is None or pb is None:
        return 2
    n = max(len(pa), len(pb))
    pa = pa + [0] * (n - len(pa))
    pb = pb + [0] * (n - len(pb))
    for x, y in zip(pa, pb):
        if x < y:
            return -1
        if x > y:
            return 1
    return 0
