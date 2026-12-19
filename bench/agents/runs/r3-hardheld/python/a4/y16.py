def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


_MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _days_in_month(y: int, m: int) -> int:
    if m == 2 and _is_leap(y):
        return 29
    return _MDAYS[m - 1]


def _weekday(y: int, m: int, d: int) -> int:
    # Days since 0001-01-01 (a Monday -> 0).
    py = y - 1
    days = py * 365 + py // 4 - py // 100 + py // 400
    for mm in range(1, m):
        days += _days_in_month(y, mm)
    days += d - 1
    return days % 7


def nth_weekday(y: int, m: int, n: int, wd: int) -> int:
    if not (1 <= m <= 12) or n == 0 or abs(n) > 5 or not (0 <= wd <= 6):
        return 0
    dim = _days_in_month(y, m)
    if n > 0:
        first = _weekday(y, m, 1)
        d = 1 + (wd - first) % 7 + 7 * (n - 1)
    else:
        last = _weekday(y, m, dim)
        d = dim - (last - wd) % 7 - 7 * (-n - 1)
    if 1 <= d <= dim:
        return d
    return 0
