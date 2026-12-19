def digit_sum(n: int, b: int) -> int:
    s = 0
    while n > 0:
        n, r = divmod(n, b)
        s += r
    return s
