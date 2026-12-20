def _hexval(c: int) -> int:
    if 48 <= c <= 57:
        return c - 48
    if 97 <= c <= 102:
        return c - 87
    if 65 <= c <= 70:
        return c - 55
    return -1


def parse_hex_literal(s: list[int], err: int) -> int:
    n = len(s)
    i = 0
    neg = False
    if i < n and s[i] in (43, 45):
        neg = s[i] == 45
        i += 1
    if i + 1 >= n or s[i] != 48 or s[i + 1] not in (120, 88):
        return err
    i += 2
    if i >= n:
        return err
    value = 0
    prev_digit = False
    ndigits = 0
    while i < n:
        c = s[i]
        if c == 95:
            if not prev_digit or i + 1 >= n or _hexval(s[i + 1]) < 0:
                return err
            prev_digit = False
        else:
            v = _hexval(c)
            if v < 0:
                return err
            value = value * 16 + v
            prev_digit = True
            ndigits += 1
        i += 1
    if ndigits == 0:
        return err
    if neg:
        value = -value
    if value < -(1 << 63) or value > (1 << 63) - 1:
        return err
    return value
