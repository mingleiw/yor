def _days_from_civil(y: int, m: int, d: int) -> int:
    # days since 0001-01-01 (day 0), proleptic Gregorian
    def is_leap(yy: int) -> bool:
        return yy % 4 == 0 and (yy % 100 != 0 or yy % 400 == 0)

    yp = y - 1
    days = yp * 365 + yp // 4 - yp // 100 + yp // 400
    mdays = [31, 29 if is_leap(y) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    days += sum(mdays[: m - 1]) + (d - 1)
    return days


def _week1_monday(y: int) -> int:
    jan4 = _days_from_civil(y, 1, 4)
    wd = jan4 % 7  # 0 = Monday since 0001-01-01 was Monday
    return jan4 - wd


def iso_week(y: int, m: int, d: int) -> list[int]:
    n = _days_from_civil(y, m, d)
    iy = y
    if n < _week1_monday(y):
        iy = y - 1
    elif n >= _week1_monday(y + 1):
        iy = y + 1
    return [iy, (n - _week1_monday(iy)) // 7 + 1]
