from functools import lru_cache


def _count_upto(N: int, s: int) -> int:
    """Count x in [0, N] with digit sum s. N may be negative (returns 0)."""
    if N < 0:
        return 0
    digits = list(map(int, str(N)))
    L = len(digits)
    if s > 9 * L:
        return 0

    @lru_cache(maxsize=None)
    def free(pos_left: int, rem: int) -> int:
        # number of digit strings of length pos_left with sum rem
        if rem < 0:
            return 0
        if pos_left == 0:
            return 1 if rem == 0 else 0
        if rem > 9 * pos_left:
            return 0
        return sum(free(pos_left - 1, rem - d) for d in range(10))

    total = 0
    rem = s
    for i, dig in enumerate(digits):
        left = L - i - 1
        for d in range(dig):
            total += free(left, rem - d)
        rem -= dig
        if rem < 0:
            break
    else:
        if rem == 0:
            total += 1
    return total


def _count_range(a: int, b: int, s: int) -> int:
    """Count x in [a, b] (a, b >= 0) with digit sum s."""
    if a > b:
        return 0
    return _count_upto(b, s) - _count_upto(a - 1, s)


def digit_sum_count(lo: int, hi: int, s: int) -> int:
    if lo > hi:
        return 0
    total = 0
    # non-negative part
    a = max(lo, 0)
    if a <= hi:
        total += _count_range(a, hi, s)
    # negative part: x in [lo, min(hi, -1)] -> |x| in [max(1, -hi), -lo]
    if lo < 0:
        b = min(hi, -1)
        total += _count_range(-b, -lo, s)
    return total
