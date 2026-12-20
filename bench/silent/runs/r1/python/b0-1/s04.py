from _common import I64_MAX, I64_MIN, check_int, check_list


def max_window(a: list[int], k: int) -> list[int]:
    check_list(a, "a")
    check_int(k, "k")
    n = len(a)
    if not (1 <= k <= n <= 2000):
        raise ValueError("need 1 <= k <= len(a) <= 2000")
    s = sum(a[:k])
    best = None
    start = 0
    for i in range(0, n - k + 1):
        if i > 0:
            s += a[i + k - 1] - a[i - 1]
        if not (I64_MIN <= s <= I64_MAX):
            raise ValueError(f"window sum at {i} outside 64-bit range")
        if best is None or s > best:
            best = s
            start = i
    return [best, start, best // k]
