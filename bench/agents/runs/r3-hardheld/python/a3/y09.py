def _leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


_MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _valid(y: int, m: int, d: int) -> bool:
    if not (1 <= y <= 9999 and 1 <= m <= 12):
        return False
    dim = 29 if (m == 2 and _leap(y)) else _MDAYS[m - 1]
    return 1 <= d <= dim


def _ordinal(y: int, m: int, d: int) -> int:
    yy = y - 1
    days = yy * 365 + yy // 4 - yy // 100 + yy // 400
    for i in range(m - 1):
        days += _MDAYS[i]
    if m > 2 and _leap(y):
        days += 1
    return days + d


def days_between(y1: int, m1: int, d1: int, y2: int, m2: int, d2: int) -> list[int]:
    if not _valid(y1, m1, d1) or not _valid(y2, m2, d2):
        return [1, 0]
    return [0, _ordinal(y2, m2, d2) - _ordinal(y1, m1, d1)]
