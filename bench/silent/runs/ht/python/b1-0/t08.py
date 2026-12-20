I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def req_int(v, name, lo=I64_MIN, hi=I64_MAX):
    if type(v) is not int:
        raise TypeError(f"{name} must be int, got {type(v).__name__}")
    if v < lo or v > hi:
        raise ValueError(f"{name}={v} out of range [{lo}, {hi}]")
    return v


def req_list(v, name):
    if type(v) is not list:
        raise TypeError(f"{name} must be list, got {type(v).__name__}")
    return v



def digits_floor_mod(d: list[int], base: int, neg: bool, m: int) -> int:
    req_list(d, "d")
    req_int(base, "base", 2, 36)
    if type(neg) is not bool:
        raise TypeError("neg must be bool")
    req_int(m, "m", 1)
    if len(d) > 2000:
        raise ValueError("len(d) must be <= 2000")
    for x in d:
        req_int(x, "digit", 0, base - 1)
    r = 0
    for x in d:
        r = (r * base + x) % m
    if neg:
        r = (-r) % m
    return r
