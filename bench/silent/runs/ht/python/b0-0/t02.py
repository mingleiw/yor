_MIN = -(1 << 63)
_MAX = (1 << 63) - 1


def count_close_pairs(a: list[int], d: int) -> int:
    if not isinstance(a, list):
        raise TypeError("a must be a list")
    if type(d) is not int:
        raise TypeError("d must be int")
    if d < 0:
        raise ValueError("d must be >= 0")
    if len(a) > 5000:
        raise ValueError("a too long")
    for x in a:
        if type(x) is not int:
            raise TypeError("elements must be int")
        if not (_MIN <= x <= _MAX):
            raise ValueError("element outside signed 64-bit")
    for k in range(len(a) - 1):
        if a[k] > a[k + 1]:
            raise ValueError("a is not non-decreasing")
    n = len(a)
    total = 0
    i = 0
    for j in range(n):
        while a[j] - a[i] > d:
            i += 1
        total += j - i
    return total
