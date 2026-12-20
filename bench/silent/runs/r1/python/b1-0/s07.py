
_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1


def _int(v, name):
    if type(v) is not int:
        raise TypeError(f"{name} must be an int, got {type(v).__name__}")
    if not (_I64_MIN <= v <= _I64_MAX):
        raise ValueError(f"{name} out of 64-bit range: {v}")
    return v


def _list(v, name):
    if not isinstance(v, list):
        raise TypeError(f"{name} must be a list")
    return v


def distinct_midpoint(a: list[int], k: int) -> int:
    _list(a, "a")
    _int(k, "k")
    if len(a) > 2000:
        raise ValueError("len(a) must be <= 2000")
    for i, v in enumerate(a):
        _int(v, f"a[{i}]")
    if k < 0:
        raise ValueError("k must be >= 0")
    d = sorted(set(a))
    if k + 2 > len(d):
        raise ValueError("k + 2 exceeds number of distinct values")
    return (d[k] + d[k + 1]) // 2
