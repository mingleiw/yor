
def reserve(avail: list[int], start: int, length: int, desks: int) -> list[int]:
    out = list(avail)
    for k in range(start, start + length):
        out[k] -= desks
    return out

def fits(avail: list[int], length: int, desks: int) -> list[int]:
    n = len(avail)
    res = []
    run = 0  # consecutive slots ending at k with >= desks free
    for k in range(n):
        if avail[k] >= desks:
            run += 1
        else:
            run = 0
        if run >= length:
            res.append(k - length + 1)
    return res

def _is_digit(c: int) -> bool:
    return 48 <= c <= 57

def parse_time(text: list[int]) -> int:
    n = len(text)
    if n == 4:
        hd = text[0:1]
    elif n == 5:
        hd = text[0:2]
    else:
        return -1
    h = len(hd)
    if text[h] != 58:
        return -1
    md = text[h + 1:]
    if len(md) != 2:
        return -1
    for c in hd + md:
        if not _is_digit(c):
            return -1
    hour = 0
    for c in hd:
        hour = hour * 10 + (c - 48)
    minutes = (md[0] - 48) * 10 + (md[1] - 48)
    if hour > 23 or minutes > 59:
        return -1
    if minutes % 15 != 0:
        return -1
    return 4 * hour + minutes // 15
