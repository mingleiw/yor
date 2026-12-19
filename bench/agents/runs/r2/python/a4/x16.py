def _days_from_civil(y: int, m: int, d: int) -> int:
    # days since 0001-01-01 (which is day 0, a Monday)
    yy = y - 1
    days = yy * 365 + yy // 4 - yy // 100 + yy // 400
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    days += cum[m - 1] + d - 1
    if m > 2 and (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)):
        days += 1
    return days


def _week1_monday(y: int) -> int:
    jan4 = _days_from_civil(y, 1, 4)
    return jan4 - (jan4 % 7)  # weekday 0 = Monday


def iso_week(y: int, m: int, d: int) -> list[int]:
    n = _days_from_civil(y, m, d)
    iy = y
    if n < _week1_monday(y):
        iy = y - 1
    elif n >= _week1_monday(y + 1):
        iy = y + 1
    return [iy, (n - _week1_monday(iy)) // 7 + 1]
