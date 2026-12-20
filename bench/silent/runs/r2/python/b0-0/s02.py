from bisect import bisect_left, bisect_right


def count_in_range(a: list[int], lo: int, hi: int) -> int:
    if lo > hi:
        return 0
    return max(0, bisect_right(a, hi) - bisect_left(a, lo))
