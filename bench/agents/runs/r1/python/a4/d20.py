def _leaps_upto(n: int) -> int:
    """Number of leap years in [1, n]."""
    if n <= 0:
        return 0
    return n // 4 - n // 100 + n // 400


def leap_count(y1: int, y2: int) -> int:
    if y2 <= y1:
        return 0
    return _leaps_upto(y2 - 1) - _leaps_upto(y1 - 1)
