def clamp_add(a: int, b: int, lo: int, hi: int) -> int:
    s = a + b
    if s < lo:
        return lo
    if s > hi:
        return hi
    return s
