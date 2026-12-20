from bisect import bisect_left, bisect_right

I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807


def _check_i64(x, name):
    if not isinstance(x, int) or isinstance(x, bool):
        raise TypeError(f"{name} must be an int")
    if not (I64_MIN <= x <= I64_MAX):
        raise ValueError(f"{name} outside 64-bit range")


def count_in_range(a: list[int], lo: int, hi: int) -> int:
    if not isinstance(a, list):
        raise TypeError("a must be a list")
    if len(a) > 1000:
        raise ValueError("len(a) must be <= 1000")
    for v in a:
        _check_i64(v, "element of a")
    _check_i64(lo, "lo")
    _check_i64(hi, "hi")
    for i in range(len(a) - 1):
        if a[i] > a[i + 1]:
            raise ValueError("a is not sorted in nondecreasing order")
    if lo > hi:
        raise ValueError("lo must be <= hi")
    return bisect_right(a, hi) - bisect_left(a, lo)
