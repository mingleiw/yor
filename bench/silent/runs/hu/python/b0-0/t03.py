def round_scaled_ratio(num: int, den: int, scale: int) -> int:
    n = num * scale
    if den < 0:
        n = -n
        den = -den
    q, r = divmod(n, den)  # floor division, 0 <= r < den
    twice = 2 * r
    if twice > den:
        return q + 1
    if twice < den:
        return q
    return q + 1 if q % 2 != 0 else q
