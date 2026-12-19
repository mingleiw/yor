def _val(c: int) -> int:
    if 65 <= c <= 90:
        return c - 65
    if 97 <= c <= 122:
        return c - 97 + 26
    if 48 <= c <= 57:
        return c - 48 + 52
    if c == 43:
        return 62
    if c == 47:
        return 63
    return -1


def b64(s: list[int]) -> list[int]:
    n = len(s)
    if n % 4 != 0:
        return [-1]
    out: list[int] = []
    for g in range(0, n, 4):
        grp = s[g:g + 4]
        last = g + 4 == n
        pad = 0
        if last:
            if grp[3] == 61 and grp[2] == 61:
                pad = 2
            elif grp[3] == 61:
                pad = 1
        vals = []
        for i in range(4 - pad):
            v = _val(grp[i])
            if v < 0:
                return [-1]
            vals.append(v)
        if pad == 0:
            x = (vals[0] << 18) | (vals[1] << 12) | (vals[2] << 6) | vals[3]
            out += [(x >> 16) & 255, (x >> 8) & 255, x & 255]
        elif pad == 1:
            if vals[2] & 3:
                return [-1]
            x = (vals[0] << 18) | (vals[1] << 12) | (vals[2] << 6)
            out += [(x >> 16) & 255, (x >> 8) & 255]
        else:
            if vals[1] & 15:
                return [-1]
            x = (vals[0] << 18) | (vals[1] << 12)
            out += [(x >> 16) & 255]
    return out
