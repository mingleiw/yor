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



def percentile_permille(xs: list[int], q: int) -> int:
    req_list(xs, "xs")
    n = len(xs)
    if not (1 <= n <= 10000):
        raise ValueError("len(xs) must be in 1..10000")
    for v in xs:
        req_int(v, "xs value")
    req_int(q, "q", 0, 1000)
    s = sorted(xs)
    num = q * (n - 1)
    i, r = divmod(num, 1000)
    if r == 0:
        return s[i]
    return s[i] + ((s[i + 1] - s[i]) * r) // 1000
