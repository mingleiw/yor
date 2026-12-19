_ALPHA = {}
for _i, _c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"):
    _ALPHA[ord(_c)] = _i

# number of data chars in a group -> (number of bytes, unused low bits)
_PARTIAL = {8: (5, 0), 7: (4, 3), 5: (3, 1), 4: (2, 4), 2: (1, 2)}


def b32(s: list[int]) -> list[int]:
    n = len(s)
    if n % 8 != 0:
        return [-1]
    out: list[int] = []
    ngroups = n // 8
    for g in range(ngroups):
        grp = s[8 * g: 8 * g + 8]
        # count leading data characters
        k = 0
        while k < 8 and grp[k] in _ALPHA:
            k += 1
        # the rest must be all '='
        for c in grp[k:]:
            if c != ord('='):
                return [-1]
        if k != 8 and g != ngroups - 1:
            return [-1]
        if k not in _PARTIAL:
            return [-1]
        nbytes, unused = _PARTIAL[k]
        val = 0
        for c in grp[:k]:
            val = (val << 5) | _ALPHA[c]
        if unused and (val & ((1 << unused) - 1)):
            return [-1]
        val >>= unused
        for i in range(nbytes - 1, -1, -1):
            out.append((val >> (8 * i)) & 0xFF)
    return out
