from bisect import bisect_right
from datetime import date

_MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
_DOWS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
# (min, max used by * and V/N, max allowed for V/W)
_FIELDS = [(0, 59, 59), (0, 23, 23), (1, 31, 31), (1, 12, 12), (0, 6, 7)]
_LAST = 52595999
_ALLOWED = set(b" 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ*,-/")


class _Invalid(Exception):
    pass


def _isdigits(s):
    return len(s) > 0 and all("0" <= c <= "9" for c in s)


def _val(s, fi):
    lo, _, vmax = _FIELDS[fi]
    if _isdigits(s):
        v = int(s)
        if v < lo or v > vmax:
            raise _Invalid
        return v
    if fi == 3 and s in _MONTHS:
        return _MONTHS.index(s) + 1
    if fi == 4 and s in _DOWS:
        return _DOWS.index(s)
    raise _Invalid


def _field(text, fi):
    fmin, fmax, _ = _FIELDS[fi]
    out = set()
    for item in text.split(","):
        if item == "":
            raise _Invalid
        parts = item.split("/")
        if len(parts) > 2:
            raise _Invalid
        base = parts[0]
        step = 1
        has_step = len(parts) == 2
        if has_step:
            if not _isdigits(parts[1]):
                raise _Invalid
            step = int(parts[1])
            if step < 1:
                raise _Invalid
        if base == "*":
            lo, hi = fmin, fmax
        elif "-" in base:
            vw = base.split("-")
            if len(vw) != 2:
                raise _Invalid
            lo, hi = _val(vw[0], fi), _val(vw[1], fi)
            if lo > hi:
                raise _Invalid
        else:
            v = _val(base, fi)
            if has_step:
                if v > fmax:
                    raise _Invalid
                lo, hi = v, fmax
            else:
                lo, hi = v, v
        for x in range(lo, hi + 1, step):
            out.add(0 if (fi == 4 and x == 7) else x)
    return out


def _parse(expr):
    if any(c not in _ALLOWED for c in expr):
        raise _Invalid
    s = bytes(expr).decode("ascii")
    fields = [f for f in s.split(" ") if f != ""]
    if len(fields) != 5:
        raise _Invalid
    sets = [_field(fields[i], i) for i in range(5)]
    star_dom = fields[2][0] == "*"
    star_dow = fields[4][0] == "*"
    return sets, (not star_dom and not star_dow)


def _is_leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


_MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


def cron_next(expr: list[int], start: int) -> int:
    try:
        (mins, hours, doms, months, dows), use_or = _parse(expr)
    except _Invalid:
        return -2
    mods = sorted(h * 60 + m for h in hours for m in mins)
    if not mods:
        return -1
    base = date(2000, 1, 1).toordinal()
    sday = start // 1440
    smod = start % 1440
    sd = date.fromordinal(base + sday)
    for y in range(sd.year, 2100):
        m0 = sd.month if y == sd.year else 1
        for m in range(m0, 13):
            if m not in months:
                continue
            first = date(y, m, 1).toordinal() - base
            nd = _MDAYS[m - 1] + (1 if m == 2 and _is_leap(y) else 0)
            d0 = sd.day if (y == sd.year and m == sd.month) else 1
            for d in range(d0, nd + 1):
                di = first + d - 1
                dw = (di + 6) % 7
                a = d in doms
                b = dw in dows
                if not ((a or b) if use_or else (a and b)):
                    continue
                if di == sday:
                    k = bisect_right(mods, smod)
                    if k == len(mods):
                        continue
                    t = di * 1440 + mods[k]
                else:
                    t = di * 1440 + mods[0]
                return t if t <= _LAST else -1
    return -1
