def reserve(avail: list[int], start: int, length: int, desks: int) -> list[int]:
    if any(a < 0 for a in avail):
        raise ValueError("negative number of free desks")
    if desks < 1:
        raise ValueError("desks must be at least 1")
    if length < 1:
        raise ValueError("length must be at least 1")
    if start < 0 or start > len(avail) - length:
        raise ValueError("range runs outside the day")
    for k in range(start, start + length):
        if avail[k] < desks:
            raise ValueError("not enough free desks")
    out = list(avail)
    for k in range(start, start + length):
        out[k] -= desks
    return out


def fits(avail: list[int], length: int, desks: int) -> list[int]:
    out = []
    run = 0
    for i, a in enumerate(avail):
        run = run + 1 if a >= desks else 0
        if run >= length:
            out.append(i - length + 1)
    return out


def _clock_parts(text: list[int]) -> tuple[int, int] | None:
    """Hour and minutes of `H:MM` or `HH:MM`, or None if text has another form."""
    n = len(text)
    if n not in (4, 5) or text[n - 3] != 58:
        return None
    for i in range(n):
        if i != n - 3 and not 48 <= text[i] <= 57:
            return None
    h = text[0] - 48 if n == 4 else 10 * (text[0] - 48) + (text[1] - 48)
    m = 10 * (text[n - 2] - 48) + (text[n - 1] - 48)
    return h, m


def _meridiem(text: list[int]) -> str | None:
    """'am' or 'pm' if text ends in that suffix (any case), else None."""
    if len(text) < 2 or text[-1] not in (77, 109):  # M, m
        return None
    if text[-2] in (65, 97):  # A, a
        return "am"
    if text[-2] in (80, 112):  # P, p
        return "pm"
    return None


def parse_time(text: list[int]) -> int:
    suffix = _meridiem(text)
    core = text
    if suffix is not None:
        core = text[:-2]
        if core and core[-1] == 32:  # one optional space before the suffix
            core = core[:-1]
    parts = _clock_parts(core)
    if parts is None:
        return -1
    h, m = parts
    if m > 59 or m % 15 != 0:
        return -1
    if suffix is None:
        if h > 23:
            return -1
    else:
        if not 1 <= h <= 12:
            return -1
        h = h % 12 + (12 if suffix == "pm" else 0)
    return 4 * h + m // 15
