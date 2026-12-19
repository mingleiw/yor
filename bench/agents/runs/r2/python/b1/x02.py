_TH = ["", "M", "MM", "MMM"]
_HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"]
_TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"]
_ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]

_TABLE = {}
for _v in range(1, 4000):
    _TABLE[_TH[_v // 1000] + _HU[_v // 100 % 10] + _TE[_v // 10 % 10] + _ON[_v % 10]] = _v


def roman_value(s: list[int]) -> int:
    try:
        text = "".join(chr(c) for c in s)
    except (ValueError, TypeError, OverflowError):
        return 0
    return _TABLE.get(text, 0)
