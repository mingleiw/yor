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
        data = grp[:4 - pad]
        vals = []
        for c in data:
            v = _val(c)
            if v < 0:
                return [-1]
            vals.append(v)
        bits = 0
        for v in vals:
            bits = (bits << 6) | v
        if pad == 0:
            out.extend([(bits >> 16) & 255, (bits >> 8) & 255, bits & 255])
        elif pad == 1:
            # 18 bits -> 2 bytes, low 2 bits must be 0
            if bits & 0x3:
                return [-1]
            bits >>= 2
            out.extend([(bits >> 8) & 255, bits & 255])
        else:
            # 12 bits -> 1 byte, low 4 bits must be 0
            if bits & 0xF:
                return [-1]
            bits >>= 4
            out.append(bits & 255)
    return out
