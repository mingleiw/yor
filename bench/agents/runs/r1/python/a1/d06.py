def rotate_right(a: list[int], k: int) -> list[int]:
    n = len(a)
    if n == 0:
        return []
    k %= n
    return a[n - k:] + a[:n - k] if k else list(a)
