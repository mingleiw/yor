def _req_int(x, name):
    if type(x) is not int:
        raise TypeError(f"{name} must be int")


def parse_hex_literal(s: list[int], err: int) -> int:
    if not isinstance(s, list):
        raise TypeError("s must be a list")
    _req_int(err, "err")
    if not (-1000 <= err <= -1):
        raise ValueError("err out of range")
    if len(s) > 80:
        raise ValueError("s too long")
    for c in s:
        _req_int(c, "element")
        if not (32 <= c <= 126):
            raise ValueError("element out of printable range")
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
        if 48 <= c <= 57:
            d = c - 48
        elif 97 <= c <= 102:
            d = c - 87
        elif 65 <= c <= 70:
            d = c - 55
        elif c == 95:
            if not prev_digit:
                return err
            prev_digit = False
            i += 1
            continue
        else:
            return err
        value = value * 16 + d
        prev_digit = True
        ndigits += 1
        i += 1
    if not prev_digit or ndigits == 0:
        return err
    if neg:
        value = -value
    if not (-(1 << 63) <= value <= (1 << 63) - 1):
        return err
    return value
