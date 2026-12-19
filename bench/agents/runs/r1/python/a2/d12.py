def longest_run(a: list[int]) -> int:
    best = cur = 0
    for i, v in enumerate(a):
        cur = cur + 1 if i > 0 and v == a[i - 1] else 1
        best = max(best, cur)
    return best
