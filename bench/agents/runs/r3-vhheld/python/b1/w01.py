from datetime import date

_MIN_ORD = date(1, 1, 1).toordinal()
_MAX_ORD = date(9999, 12, 31).toordinal()


def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _mlen(y: int, m: int) -> int:
    if m == 2:
        return 29 if _is_leap(y) else 28
    return 31 if m in (1, 3, 5, 7, 8, 10, 12) else 30


_LEAP_MLEN = [0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def _observed(o: int):
    """Observed ordinal for a holiday on ordinal o, or None if out of range."""
    wd = date.fromordinal(o).weekday()  # Mon=0 .. Sun=6
    if wd == 5:
        o -= 1
    elif wd == 6:
        o += 1
    if o < _MIN_ORD or o > _MAX_ORD:
        return None
    return o


def business_day(y: int, m: int, d: int, n: int, hol: list[int]) -> list[int]:
    # Validate holiday list first.
    single = []
    yearly = []
    for h in hol:
        if not (0 <= h <= 99999999):
            return [-1, -1, -1]
        Y = h // 10000
        M = (h // 100) % 100
        D = h % 100
        if Y >= 1:
            if not (1 <= M <= 12) or not (1 <= D <= _mlen(Y, M)):
                return [-1, -1, -1]
            single.append((Y, M, D))
        else:
            if not (1 <= M <= 12) or not (1 <= D <= _LEAP_MLEN[M]):
                return [-1, -1, -1]
            yearly.append((M, D))

    start = date(y, m, d).toordinal()
    # At most ~13 holidays/year; 3000 business days span well under 20 years.
    lo_y = max(1, y - 25)
    hi_y = min(9999, y + 25)
    obs = set()
    for (Y, M, D) in single:
        if lo_y - 1 <= Y <= hi_y + 1:
            o = _observed(date(Y, M, D).toordinal())
            if o is not None:
                obs.add(o)
    for (M, D) in yearly:
        for Y in range(max(1, lo_y - 1), min(9999, hi_y + 1) + 1):
            if D <= _mlen(Y, M):
                o = _observed(date(Y, M, D).toordinal())
                if o is not None:
                    obs.add(o)

    def is_bd(o: int) -> bool:
        return (o % 7) not in (6, 0) and o not in obs  # see note below

    # date.toordinal: 0001-01-01 is ordinal 1 and a Monday, so weekday = (o-1)%7;
    # Saturday -> (o-1)%7 == 5 -> o%7 == 6; Sunday -> o%7 == 0.

    cur = start
    if n == 0:
        while True:
            if cur > _MAX_ORD:
                return [0, 0, 0]
            if is_bd(cur):
                break
            cur += 1
    else:
        step = 1 if n > 0 else -1
        left = abs(n)
        while left > 0:
            cur += step
            if cur < _MIN_ORD or cur > _MAX_ORD:
                return [0, 0, 0]
            if is_bd(cur):
                left -= 1
    dt = date.fromordinal(cur)
    return [dt.year, dt.month, dt.day]
