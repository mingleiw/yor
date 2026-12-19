_TABLE = {
    "AD": (24, "8n12c"), "BE": (16, "12n"), "CH": (21, "5n12c"),
    "DE": (22, "18n"), "FR": (27, "10n11c2n"), "GB": (22, "4a14n"),
    "IT": (27, "1a10n12c"), "LC": (32, "4a24c"), "MT": (31, "4a5n18c"),
    "NL": (18, "4a10n"), "NO": (15, "11n"), "SA": (24, "2n18c"),
}


def _isL(c):
    return 'A' <= c <= 'Z'


def _isD(c):
    return '0' <= c <= '9'


def _parse_pat(p):
    out = []
    num = ''
    for c in p:
        if c.isdigit():
            num += c
        else:
            out.append((int(num), c))
            num = ''
    return out


def _num(t):
    return int(''.join(str(ord(c) - 55) if _isL(c) else c for c in t))


def iban_check(s: list[int]) -> int:
    text = ''.join(chr(c) for c in s)
    for c in text:
        if not (_isL(c) or _isD(c) or c == ' '):
            return 1
    t = text.replace(' ', '')
    grouped = ' '.join(t[i:i + 4] for i in range(0, len(t), 4))
    if text != t and text != grouped:
        return 1
    if len(t) < 4 or not (_isL(t[0]) and _isL(t[1]) and _isD(t[2]) and _isD(t[3])):
        return 1
    cc = t[:2]
    if cc not in _TABLE:
        return 2
    length, pat = _TABLE[cc]
    if len(t) != length:
        return 3
    acct = t[4:]
    pos = 0
    for k, kind in _parse_pat(pat):
        seg = acct[pos:pos + k]
        pos += k
        if kind == 'n':
            ok = all(_isD(c) for c in seg)
        elif kind == 'a':
            ok = all(_isL(c) for c in seg)
        else:
            ok = all(_isL(c) or _isD(c) for c in seg)
        if not ok:
            return 4
    cd = int(t[2:4])
    if not (2 <= cd <= 98):
        return 5
    if _num(t[4:] + t[:4]) % 97 == 1:
        return 0
    m = _num(t[4:] + t[:2] + "00") % 97
    return 100 + (98 - m)
