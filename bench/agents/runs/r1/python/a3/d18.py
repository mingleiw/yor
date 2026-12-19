import math


def gcd_all(a: list[int]) -> int:
    g = 0
    for x in a:
        g = math.gcd(g, abs(x))
    return g
