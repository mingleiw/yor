def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


_MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _valid(y: int, m: int, d: int) -> bool:
    if not (1 <= y <= 9999 and 1 <= m <= 12):
        return False
    dim = 29 if (m == 2 and _is_leap(y)) else _MDAYS[m - 1]
    return 1 <= d <= dim


def _ordinal(y: int, m: int, d: int) -> int:
    py = y - 1
    days = py * 365 + py // 4 - py // 100 + py // 400
    days += sum(_MDAYS[: m - 1])
    if m > 2 and _is_leap(y):
        days += 1
    return days + d


def days_between(y1: int, m1: int, d1: int, y2: int, m2: int, d2: int) -> list[int]:
    if not _valid(y1, m1, d1) or not _valid(y2, m2, d2):
        return [1, 0]
    return [0, _ordinal(y2, m2, d2) - _ordinal(y1, m1, d1)]
