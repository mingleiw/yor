_DIG = set("0123456789")
_IDCH = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-")


def _num_ok(s: str) -> bool:
    if not s or any(c not in _DIG for c in s):
        return False
    return s == "0" or s[0] != "0"


def _ids(s: str, numeric_strict: bool):
    parts = s.split(".")
    for p in parts:
        if not p or any(c not in _IDCH for c in p):
            return None
        if numeric_strict and all(c in _DIG for c in p) and not _num_ok(p):
            return None
    return parts


def _parse(codes):
    if any(not (0 <= c <= 127) for c in codes):
        return None
    s = "".join(chr(c) for c in codes)
    build = None
    if "+" in s:
        s, build = s.split("+", 1)
        if _ids(build, False) is None:
            return None
    pre = None
    if "-" in s:
        s, pre_s = s.split("-", 1)
        pre = _ids(pre_s, True)
        if pre is None:
            return None
    core = s.split(".")
    if len(core) != 3 or not all(_num_ok(x) for x in core):
        return None
    return [int(x) for x in core], pre


def _cmp(x, y) -> int:
    return (x > y) - (x < y)


def _cmp_id(a: str, b: str) -> int:
    an = all(c in _DIG for c in a)
    bn = all(c in _DIG for c in b)
    if an and bn:
        return _cmp(int(a), int(b))
    if an:
        return -1
    if bn:
        return 1
    return _cmp(a, b)


def semver_compare(a: list[int], b: list[int]) -> int:
    pa = _parse(a)
    pb = _parse(b)
    if pa is None or pb is None:
        return 2
    c = _cmp(pa[0], pb[0])
    if c:
        return c
    ra, rb = pa[1], pb[1]
    if ra is None and rb is None:
        return 0
    if ra is None:
        return 1
    if rb is None:
        return -1
    for x, y in zip(ra, rb):
        c = _cmp_id(x, y)
        if c:
            return c
    return _cmp(len(ra), len(rb))
