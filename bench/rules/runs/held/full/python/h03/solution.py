
def reserve(avail: list[int], start: int, length: int, desks: int) -> list[int]:
    if desks < 1:
        raise ValueError("desks must be >= 1")
    if length < 1:
        raise ValueError("length must be >= 1")
    if start < 0:
        raise ValueError("start must be >= 0")
    if start + length > len(avail):
        raise ValueError("booking runs past the end of the day")
    if any(free < 0 for free in avail):
        raise ValueError("avail has a negative entry")
    booked = list(avail)
    for k in range(start, start + length):
        if booked[k] < desks:
            raise ValueError(f"slot {k} has fewer than {desks} free desks")
        booked[k] -= desks
    return booked


def fits(avail: list[int], length: int, desks: int) -> list[int]:
    # One pass: track how many consecutive slots ending at k have enough desks.
    starts = []
    run = 0
    for k, free in enumerate(avail):
        run = run + 1 if free >= desks else 0
        if run >= length:
            starts.append(k - length + 1)
    return starts


_ZERO, _NINE, _COLON = 48, 57, 58


def _is_digit(code) -> bool:
    return isinstance(code, int) and _ZERO <= code <= _NINE


def parse_time(text: list[int]) -> int:
    if isinstance(text, str):
        text = [ord(ch) for ch in text]
    try:
        codes = list(text)
    except TypeError:
        return -1
    if len(codes) not in (4, 5) or codes[-3] != _COLON:
        return -1
    hour_codes, minute_codes = codes[:-3], codes[-2:]
    if not all(_is_digit(c) for c in hour_codes + minute_codes):
        return -1
    hour = int("".join(chr(c) for c in hour_codes))
    minutes = int("".join(chr(c) for c in minute_codes))
    if hour > 23 or minutes > 59 or minutes % 15 != 0:
        return -1
    return 4 * hour + minutes // 15
