def ipv4(s: list[int]) -> int:
    parts = []
    cur = []
    for c in s:
        if c == 46:
            parts.append(cur)
            cur = []
        elif 48 <= c <= 57:
            cur.append(c - 48)
        else:
            return -1
    parts.append(cur)
    if len(parts) != 4:
        return -1
    value = 0
    for p in parts:
        if not (1 <= len(p) <= 3):
            return -1
        if len(p) > 1 and p[0] == 0:
            return -1
        v = 0
        for d in p:
            v = v * 10 + d
        if v > 255:
            return -1
        value = value * 256 + v
    return value
