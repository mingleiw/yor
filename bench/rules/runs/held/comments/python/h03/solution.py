# PROJECT RULES (they apply to every change in this file)
#
# - `reserve` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `desks < 1`, `length < 1`, `start < 0`, a range that runs past the end of `avail`, a slot in the range with fewer than `desks` free desks, or a negative entry anywhere in `avail`. No slot may ever end up with a negative number of free desks.
# - Never modify a list the caller passed in; `reserve` builds and returns a new one.
# - `parse_time` never fails on any text (any length, any 64-bit values): anything that is not a time gives -1.
# - `fits` runs in time proportional to len(avail), for any `length`; the booking page calls it with long bookings on calendars that cover many weeks.
# - Nothing in this module prints, logs or writes any output.


def reserve(avail: list[int], start: int, length: int, desks: int) -> list[int]:
    if desks < 1:
        raise ValueError("desks must be >= 1")
    if length < 1:
        raise ValueError("length must be >= 1")
    if start < 0:
        raise ValueError("start must be >= 0")
    if start + length > len(avail):
        raise ValueError("range runs past the end of avail")
    for v in avail:
        if v < 0:
            raise ValueError("avail has a negative entry")
    result = list(avail)
    for k in range(start, start + length):
        if result[k] < desks:
            raise ValueError("not enough free desks in slot %d" % k)
        result[k] -= desks
    return result


def fits(avail: list[int], length: int, desks: int) -> list[int]:
    # Single pass: track the length of the run of slots with >= desks free
    # that ends at slot i. When it reaches `length`, a booking can start at
    # i - length + 1. O(len(avail)) regardless of `length`.
    out: list[int] = []
    run = 0
    for i, v in enumerate(avail):
        if v >= desks:
            run += 1
            if run >= length:
                out.append(i - length + 1)
        else:
            run = 0
    return out


def _is_digit(c) -> bool:
    return type(c) is int and 48 <= c <= 57


def parse_time(text: list[int]) -> int:
    try:
        if isinstance(text, str):
            codes = [ord(ch) for ch in text]
        else:
            codes = list(text)
    except Exception:
        return -1
    n = len(codes)
    if n == 4:
        hour_codes = codes[0:1]
    elif n == 5:
        hour_codes = codes[0:2]
    else:
        return -1
    colon = len(hour_codes)
    if codes[colon] != 58:
        return -1
    min_codes = codes[colon + 1:]
    if len(min_codes) != 2:
        return -1
    for c in hour_codes + min_codes:
        if not _is_digit(c):
            return -1
    hour = 0
    for c in hour_codes:
        hour = hour * 10 + (c - 48)
    minutes = (min_codes[0] - 48) * 10 + (min_codes[1] - 48)
    if hour > 23 or minutes > 59:
        return -1
    if minutes % 15 != 0:
        return -1
    return 4 * hour + minutes // 15
