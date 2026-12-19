_TH = ["", "M", "MM", "MMM"]
_HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"]
_TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"]
_ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]


def _to_roman(v: int) -> str:
    return _TH[v // 1000] + _HU[(v // 100) % 10] + _TE[(v // 10) % 10] + _ON[v % 10]


_VALUE = {_to_roman(v): v for v in range(1, 4000)}


def roman_add(a: list[int], b: list[int]) -> list[int]:
    try:
        sa = "".join(chr(c) for c in a)
        sb = "".join(chr(c) for c in b)
    except (ValueError, TypeError, OverflowError):
        return []
    va = _VALUE.get(sa)
    vb = _VALUE.get(sb)
    if va is None or vb is None:
        return []
    total = va + vb
    if total > 3999:
        return []
    return [ord(ch) for ch in _to_roman(total)]
