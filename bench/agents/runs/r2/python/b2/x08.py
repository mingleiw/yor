from functools import lru_cache


def _count_upto(n: int, s: int) -> int:
    """Count x in [0, n] with digit sum s. n may be -1 (returns 0)."""
    if n < 0:
        return 0
    digits = list(map(int, str(n)))
    L = len(digits)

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
    for i, d in enumerate(digits):
        for dd in range(d):
            total += free(L - i - 1, rem - dd)
        rem -= d
        if rem < 0:
            return total
    if rem == 0:
        total += 1
    return total


def digit_sum_count(lo: int, hi: int, s: int) -> int:
    total = 0
    # non-negative part
    a, b = max(lo, 0), hi
    if a <= b:
        total += _count_upto(b, s) - _count_upto(a - 1, s)
    # negative part: x in [lo, min(hi, -1)] -> |x| in [max(1, -hi), -lo]
    if lo <= -1:
        a2, b2 = max(1, -hi), -lo
        if a2 <= b2:
            total += _count_upto(b2, s) - _count_upto(a2 - 1, s)
    return total
