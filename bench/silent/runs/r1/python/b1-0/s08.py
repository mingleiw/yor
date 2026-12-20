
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


def mod_pow(base: int, exp: int, m: int) -> int:
    _int(base, "base")
    _int(exp, "exp")
    _int(m, "m")
    if exp < 0:
        raise ValueError("exp must be >= 0")
    if not (1 <= m <= 4611686018427387904):
        raise ValueError("m must be in 1..2^62")
    r = 1 % m
    b = base % m
    e = exp
    while e:
        if e & 1:
            r = (r * b) % m
        b = (b * b) % m
        e >>= 1
    return r
