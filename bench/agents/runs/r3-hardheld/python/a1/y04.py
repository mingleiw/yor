_HEX = frozenset("0123456789abcdefABCDEF")


def _parse_groups(part: str):
    """Parse a ':'-separated run of groups; '' means zero groups. None if invalid."""
    if part == "":
        return []
    out = []
    for g in part.split(":"):
        if not (1 <= len(g) <= 4) or any(ch not in _HEX for ch in g):
            return None
        out.append(int(g, 16))
    return out


def ipv6(s: list[int]) -> list[int]:
    text = "".join(chr(c) for c in s)
    if text == "" or any(ch not in _HEX and ch != ":" for ch in text):
        return [-1]
    if ":::" in text:
        return [-1]
    n_dc = text.count("::")
    if n_dc > 1:
        return [-1]
    if n_dc == 0:
        groups = _parse_groups(text)
        if groups is None or len(groups) != 8:
            return [-1]
        return groups
    left, right = text.split("::")
    lg = _parse_groups(left)
    rg = _parse_groups(right)
    if lg is None or rg is None:
        return [-1]
    fill = 8 - len(lg) - len(rg)
    if fill < 1:
        return [-1]
    return lg + [0] * fill + rg
