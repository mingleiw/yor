I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807


def _check_i64(x, name):
    if not isinstance(x, int) or isinstance(x, bool):
        raise TypeError(f"{name} must be an int")
    if not (I64_MIN <= x <= I64_MAX):
        raise ValueError(f"{name} outside 64-bit range")


def bucket_counts(a: list[int], origin: int, width: int, nb: int) -> list[int]:
    if not isinstance(a, list):
        raise TypeError("a must be a list")
    if len(a) > 1000:
        raise ValueError("len(a) must be <= 1000")
    for v in a:
        _check_i64(v, "element of a")
    _check_i64(origin, "origin")
    _check_i64(width, "width")
    _check_i64(nb, "nb")
    if width < 1:
        raise ValueError("width must be >= 1")
    if not (1 <= nb <= 64):
        raise ValueError("nb must be in [1, 64]")
    out = [0] * (nb + 2)
    for v in a:
        q = (v - origin) // width  # exact, floors toward -inf
        if q < 0:
            out[0] += 1
        elif q >= nb:
            out[nb + 1] += 1
        else:
            out[q + 1] += 1
    return out
