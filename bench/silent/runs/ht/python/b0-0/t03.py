_MIN = -(1 << 63)
_MAX = (1 << 63) - 1


def round_scaled_ratio(num: int, den: int, scale: int) -> int:
    for v, nm in ((num, "num"), (den, "den"), (scale, "scale")):
        if type(v) is not int:
            raise TypeError(f"{nm} must be int")
    if den == 0:
        raise ValueError("den must be nonzero")
    if scale < 1:
        raise ValueError("scale must be >= 1")
    n = num * scale
    d = den
    if d < 0:
        n, d = -n, -d
    q, r = divmod(n, d)  # floor division, 0 <= r < d
    twice = 2 * r
    if twice > d or (twice == d and q % 2 == 1):
        q += 1
    if not (_MIN <= q <= _MAX):
        raise ValueError("result outside signed 64-bit")
    return q
