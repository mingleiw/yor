MAX_T = 52595999

_MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
_DOWS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]

# (min, max for * and V/N, max for V and W, names)
_FIELDS = [
    (0, 59, 59, None),
    (0, 23, 23, None),
    (1, 31, 31, None),
    (1, 12, 12, {n: i + 1 for i, n in enumerate(_MONTHS)}),
    (0, 6, 7, {n: i for i, n in enumerate(_DOWS)}),
]

_DAYS = None  # list of (month, dom, dow) for each day index from 2000-01-01


def _is_leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _days():
    global _DAYS
    if _DAYS is None:
        out = []
        dow = 6
        ml = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        for y in range(2000, 2100):
            for m in range(1, 13):
                n = ml[m - 1] + (1 if m == 2 and _is_leap(y) else 0)
                for d in range(1, n + 1):
                    out.append((m, d, dow))
                    dow = (dow + 1) % 7
        _DAYS = out
    return _DAYS


class _Invalid(Exception):
    pass


def _value(tok, fi):
    lo, _, hi_ext, names = _FIELDS[fi]
    if tok == "":
        raise _Invalid
    if tok.isdigit() and all('0' <= c <= '9' for c in tok):
        v = int(tok)
        if v < lo or v > hi_ext:
            raise _Invalid
        return v
    if names is not None and tok in names:
        return names[tok]
    raise _Invalid


def _digits(tok):
    return tok != "" and all('0' <= c <= '9' for c in tok)


def _parse_field(field, fi):
    lo, hi, _, _ = _FIELDS[fi]
    vals = set()
    for item in field.split(','):
        if item == "":
            raise _Invalid
        parts = item.split('/')
        if len(parts) > 2:
            raise _Invalid
        base = parts[0]
        step = None
        if len(parts) == 2:
            if not _digits(parts[1]):
                raise _Invalid
            step = int(parts[1])
            if step < 1:
                raise _Invalid
        if base == "*":
            a, b = lo, hi
            if step is None:
                step = 1
        else:
            rng = base.split('-')
            if len(rng) == 1:
                a = _value(rng[0], fi)
                if step is None:
                    b = a
                    step = 1
                else:
                    if a > hi:
                        raise _Invalid
                    b = hi
            elif len(rng) == 2:
                a = _value(rng[0], fi)
                b = _value(rng[1], fi)
                if a > b:
                    raise _Invalid
                if step is None:
                    step = 1
            else:
                raise _Invalid
        v = a
        while v <= b:
            vals.add(v)
            v += step
    if fi == 4 and 7 in vals:
        vals.discard(7)
        vals.add(0)
    return vals


def cron_next(expr: list[int], start: int) -> int:
    for c in expr:
        if not (c == 32 or 48 <= c <= 57 or 65 <= c <= 90 or c in (42, 44, 45, 47)):
            return -2
    s = "".join(chr(c) for c in expr)
    fields = [f for f in s.split(' ') if f != ""]
    if len(fields) != 5:
        return -2
    try:
        sets = [_parse_field(f, i) for i, f in enumerate(fields)]
    except _Invalid:
        return -2
    mins, hours, doms, months, dows = sets
    dom_star = fields[2][0] == '*'
    dow_star = fields[4][0] == '*'
    use_and = dom_star or dow_star
    times = sorted(h * 60 + m for h in hours for m in mins)
    if not times:
        return -1
    days = _days()
    t0 = start + 1
    if t0 > MAX_T:
        return -1
    d0 = t0 // 1440
    first_mod = t0 % 1440
    for d in range(d0, len(days)):
        mo, dom, dow = days[d]
        if mo not in months:
            continue
        a = dom in doms
        b = dow in dows
        ok = (a and b) if use_and else (a or b)
        if not ok:
            continue
        lim = first_mod if d == d0 else 0
        for tm in times:
            if tm >= lim:
                t = d * 1440 + tm
                return t if t <= MAX_T else -1
    return -1
