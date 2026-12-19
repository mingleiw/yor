def _is_ident_char(c: str) -> bool:
    return ("0" <= c <= "9") or ("A" <= c <= "Z") or ("a" <= c <= "z") or c == "-"


def _is_digits(s: str) -> bool:
    return len(s) > 0 and all("0" <= c <= "9" for c in s)


def _parse(codes):
    try:
        s = "".join(chr(c) for c in codes)
    except (ValueError, TypeError, OverflowError):
        return None
    if any(ord(ch) > 127 for ch in s):
        return None
    # split off build metadata (first '+')
    if "+" in s:
        core, build = s.split("+", 1)
        ids = build.split(".")
        for i in ids:
            if i == "" or not all(_is_ident_char(c) for c in i):
                return None
    else:
        core = s
    if "-" in core:
        ver, pre = core.split("-", 1)
        pre_ids = pre.split(".")
        for i in pre_ids:
            if i == "" or not all(_is_ident_char(c) for c in i):
                return None
            if _is_digits(i) and len(i) > 1 and i[0] == "0":
                return None
    else:
        ver = core
        pre_ids = None
    parts = ver.split(".")
    if len(parts) != 3:
        return None
    nums = []
    for p in parts:
        if not _is_digits(p):
            return None
        if len(p) > 1 and p[0] == "0":
            return None
        nums.append(int(p))
    return nums, pre_ids


def _cmp(x, y) -> int:
    return (x > y) - (x < y)


def semver_compare(a: list[int], b: list[int]) -> int:
    pa = _parse(a)
    pb = _parse(b)
    if pa is None or pb is None:
        return 2
    na, prea = pa
    nb, preb = pb
    for x, y in zip(na, nb):
        if x != y:
            return _cmp(x, y)
    if prea is None and preb is None:
        return 0
    if prea is None:
        return 1
    if preb is None:
        return -1
    for x, y in zip(prea, preb):
        xn, yn = _is_digits(x), _is_digits(y)
        if xn and yn:
            c = _cmp(int(x), int(y))
        elif xn:
            c = -1
        elif yn:
            c = 1
        else:
            c = _cmp(x, y)
        if c != 0:
            return c
    return _cmp(len(prea), len(preb))
