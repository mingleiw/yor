from datetime import date

_MIN_ORD = date(1, 1, 1).toordinal()
_MAX_ORD = date(9999, 12, 31).toordinal()


def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _mlen(y: int, m: int) -> int:
    if m == 2:
        return 29 if _is_leap(y) else 28
    if m in (4, 6, 9, 11):
        return 30
    return 31


def business_day(y: int, m: int, d: int, n: int, hol: list[int]) -> list[int]:
    singles = set()
    yearly = set()
    for h in hol:
        if not (0 <= h <= 99999999):
            return [-1, -1, -1]
        Y = h // 10000
        M = (h // 100) % 100
        D = h % 100
        if not (1 <= M <= 12):
            return [-1, -1, -1]
        if Y >= 1:
            if not (1 <= D <= _mlen(Y, M)):
                return [-1, -1, -1]
            singles.add(date(Y, M, D).toordinal())
        else:
            if not (1 <= D <= _mlen(2000, M)):
                return [-1, -1, -1]
            yearly.add((M, D))

    def is_holiday(o: int) -> bool:
        if o < _MIN_ORD or o > _MAX_ORD:
            return False
        if o in singles:
            return True
        if yearly:
            dt = date.fromordinal(o)
            return (dt.month, dt.day) in yearly
        return False

    def is_business(o: int) -> bool:
        wd = date.fromordinal(o).weekday()  # Monday = 0
        if wd >= 5:
            return False
        if is_holiday(o):
            return False
        if wd == 4 and is_holiday(o + 1):  # Saturday holiday observed Friday
            return False
        if wd == 0 and is_holiday(o - 1):  # Sunday holiday observed Monday
            return False
        return True

    o = date(y, m, d).toordinal()
    if n == 0:
        while not is_business(o):
            o += 1
            if o > _MAX_ORD:
                return [0, 0, 0]
    else:
        step = 1 if n > 0 else -1
        left = abs(n)
        while left > 0:
            o += step
            if o < _MIN_ORD or o > _MAX_ORD:
                return [0, 0, 0]
            if is_business(o):
                left -= 1
    dt = date.fromordinal(o)
    return [dt.year, dt.month, dt.day]
