def max_window(a: list[int], k: int) -> list[int]:
    s = sum(a[:k])
    best = s
    start = 0
    for i in range(1, len(a) - k + 1):
        s += a[i + k - 1] - a[i - 1]
        if s > best:
            best = s
            start = i
    return [best, start, best // k]
