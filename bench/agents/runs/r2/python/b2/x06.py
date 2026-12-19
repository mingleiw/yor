def isqrt(n: int) -> int:
    if n < 0:
        raise ValueError("negative")
    if n < 2:
        return n
    # Newton's method on integers, starting above the root
    x = 1 << ((n.bit_length() + 1) // 2)
    while True:
        y = (x + n // x) // 2
        if y >= x:
            break
        x = y
    while x * x > n:
        x -= 1
    while (x + 1) * (x + 1) <= n:
        x += 1
    return x
