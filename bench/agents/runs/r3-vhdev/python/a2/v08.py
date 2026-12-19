TABLE = {
    "AD": (24, "8n12c"), "BE": (16, "12n"), "CH": (21, "5n12c"), "DE": (22, "18n"),
    "FR": (27, "10n11c2n"), "GB": (22, "4a14n"), "IT": (27, "1a10n12c"), "LC": (32, "4a24c"),
    "MT": (31, "4a5n18c"), "NL": (18, "4a10n"), "NO": (15, "11n"), "SA": (24, "2n18c"),
}


def _is_digit(c):
    return "0" <= c <= "9"


def _is_upper(c):
    return "A" <= c <= "Z"


def _parse_pattern(p):
    parts = []
    num = ""
    for ch in p:
        if ch.isdigit():
            num += ch
        else:
            parts.append((int(num), ch))
            num = ""
    return parts


def _to_number(t):
    digits = []
    for c in t:
        if _is_upper(c):
            digits.append(str(ord(c) - ord("A") + 10))
        else:
            digits.append(c)
    return int("".join(digits))


def iban_check(s: list[int]) -> int:
    for c in s:
        if not (48 <= c <= 57 or 65 <= c <= 90 or c == 32):
            return 1
    st = "".join(chr(c) for c in s)
    t = st.replace(" ", "")
    grouped = " ".join(t[i:i + 4] for i in range(0, len(t), 4))
    if st != t and st != grouped:
        return 1
    if len(t) < 4 or not (_is_upper(t[0]) and _is_upper(t[1])) or not (_is_digit(t[2]) and _is_digit(t[3])):
        return 1
    cc = t[:2]
    if cc not in TABLE:
        return 2
    length, pattern = TABLE[cc]
    if len(t) != length:
        return 3
    acct = t[4:]
    pos = 0
    for k, kind in _parse_pattern(pattern):
        seg = acct[pos:pos + k]
        if len(seg) != k:
            return 4
        for c in seg:
            if kind == "n" and not _is_digit(c):
                return 4
            if kind == "a" and not _is_upper(c):
                return 4
            if kind == "c" and not (_is_digit(c) or _is_upper(c)):
                return 4
        pos += k
    if pos != len(acct):
        return 4
    cd = int(t[2:4])
    if not (2 <= cd <= 98):
        return 5
    n = _to_number(t[4:] + t[:4])
    if n % 97 != 1:
        m = _to_number(t[4:] + t[:2] + "00")
        return 100 + (98 - (m % 97))
    return 0
