def mod_pow(base: int, exp: int, m: int) -> int:
    if m == 1:
        return 0
    r = 1 % m
    b = base % m
    e = exp
    while e > 0:
        if e & 1:
            r = (r * b) % m
        b = (b * b) % m
        e >>= 1
    return r
