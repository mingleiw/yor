def icbrt(n: int) -> int:
    # Floor cube root via exact integer binary search.
    if n >= 0:
        lo, hi = 0, 1
        while hi * hi * hi <= n:
            hi *= 2
        # lo^3 <= n < hi^3
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if mid * mid * mid <= n:
                lo = mid
            else:
                hi = mid
        return lo
    else:
        # floor(cbrt(n)) for n<0: largest r with r^3 <= n
        # = -ceil(cbrt(-n))
        m = -n
        r = icbrt(m)
        if r * r * r == m:
            return -r
        return -(r + 1)
