_HEX = frozenset("0123456789abcdefABCDEF")


def _parse_groups(part: str):
    """Parse a non-empty ':'-separated list of 1..4 hex digit groups; None if bad."""
    out = []
    for g in part.split(":"):
        if not (1 <= len(g) <= 4) or not all(c in _HEX for c in g):
            return None
        out.append(int(g, 16))
    return out


def ipv6(s: list[int]) -> list[int]:
    bad = [-1]
    text = "".join(chr(c) for c in s)
    if not text or any(c != ":" and c not in _HEX for c in text):
        return bad
    if ":::" in text:
        return bad
    n_dc = text.count("::")
    if n_dc > 1:
        return bad
    if n_dc == 1:
        idx = text.index("::")
        left, right = text[:idx], text[idx + 2:]
        lg = [] if left == "" else _parse_groups(left)
        rg = [] if right == "" else _parse_groups(right)
        if lg is None or rg is None:
            return bad
        if len(lg) + len(rg) > 7:
            return bad
        return lg + [0] * (8 - len(lg) - len(rg)) + rg
    groups = _parse_groups(text)
    if groups is None or len(groups) != 8:
        return bad
    return groups
