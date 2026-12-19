def b32(s: list[int]) -> list[int]:
    n = len(s)
    if n == 0:
        return []
    if n % 8 != 0:
        return [-1]

    def val(c):
        if 65 <= c <= 90:
            return c - 65
        if 50 <= c <= 55:
            return c - 50 + 26
        return -1

    # data chars count in last group -> (bytes, unused bits)
    allowed = {8: 5, 7: 4, 5: 3, 4: 2, 2: 1}
    out = []
    groups = n // 8
    for g in range(groups):
        grp = s[g * 8:(g + 1) * 8]
        # count data chars then padding
        k = 0
        while k < 8 and grp[k] != 61:
            k += 1
        for j in range(k, 8):
            if grp[j] != 61:
                return [-1]
        if k != 8 and g != groups - 1:
            return [-1]
        if k not in allowed:
            return [-1]
        nbytes = allowed[k]
        bits = 0
        for j in range(k):
            v = val(grp[j])
            if v < 0:
                return [-1]
            bits = (bits << 5) | v
        total = 5 * k
        extra = total - 8 * nbytes
        if bits & ((1 << extra) - 1):
            return [-1]
        bits >>= extra
        for i in range(nbytes - 1, -1, -1):
            out.append((bits >> (8 * i)) & 0xFF)
    return out
