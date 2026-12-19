def icbrt(n: int) -> int:
    # Largest r with r^3 <= n, for signed 64-bit n.
    lo = -(1 << 21) - 1  # lo^3 < -2^63 <= n always
    hi = (1 << 21) + 1   # hi^3 > 2^63 - 1 >= n always
    # also handle arbitrary ints safely by widening
    while lo * lo * lo > n:
        lo *= 2
    while hi * hi * hi <= n:
        hi *= 2
    # invariant: lo^3 <= n < hi^3
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if mid * mid * mid <= n:
            lo = mid
        else:
            hi = mid
    return lo
