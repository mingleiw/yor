def count_close_pairs(a: list[int], d: int) -> int:
    n = len(a)
    if n < 2:
        return 0
    total = 0
    i = 0
    for j in range(n):
        while a[j] - a[i] > d:
            i += 1
        total += j - i
    return total
