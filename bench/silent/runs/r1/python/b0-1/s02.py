from bisect import bisect_left, bisect_right
from _common import check_int, check_list


def count_in_range(a: list[int], lo: int, hi: int) -> int:
    check_list(a, "a")
    check_int(lo, "lo")
    check_int(hi, "hi")
    if len(a) > 1000:
        raise ValueError("len(a) > 1000")
    for i in range(len(a) - 1):
        if a[i] > a[i + 1]:
            raise ValueError("a is not sorted")
    if lo > hi:
        raise ValueError("lo > hi")
    return bisect_right(a, hi) - bisect_left(a, lo)
