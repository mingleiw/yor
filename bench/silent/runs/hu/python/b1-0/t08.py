def digits_floor_mod(d: list[int], base: int, neg: bool, m: int) -> int:
    r = 0
    for digit in d:
        r = (r * base + digit) % m
    if neg:
        r = (-r) % m
    return r % m
