I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807


def _check_i64(x, name):
    if not isinstance(x, int) or isinstance(x, bool):
        raise TypeError(f"{name} must be an int")
    if not (I64_MIN <= x <= I64_MAX):
        raise ValueError(f"{name} outside 64-bit range")


def max_window(a: list[int], k: int) -> list[int]:
    if not isinstance(a, list):
        raise TypeError("a must be a list")
    for v in a:
        _check_i64(v, "element of a")
    _check_i64(k, "k")
    n = len(a)
    if not (1 <= k <= n <= 2000):
        raise ValueError("need 1 <= k <= len(a) <= 2000")
    s = sum(a[:k])
    if not (I64_MIN <= s <= I64_MAX):
        raise ValueError("window sum at start 0 outside 64-bit range")
    best: int = s
    start = 0
    for i in range(1, n - k + 1):
        s += a[i + k - 1] - a[i - 1]
        if not (I64_MIN <= s <= I64_MAX):
            raise ValueError(f"window sum at start {i} outside 64-bit range")
        if s > best:
            best = s
            start = i
    return [best, start, best // k]
