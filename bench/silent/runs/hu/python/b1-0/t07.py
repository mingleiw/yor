from fractions import Fraction
import math


def percentile_permille(xs: list[int], q: int) -> int:
    s = sorted(xs)
    n = len(s)
    num = q * (n - 1)
    i, rem = divmod(num, 1000)
    if rem == 0:
        return s[i]
    f = Fraction(rem, 1000)
    return math.floor(s[i] + (s[i + 1] - s[i]) * f)
