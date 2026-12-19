def max_subarray(a: list[int]) -> int:
    if not a:
        return 0
    best = cur = a[0]
    for x in a[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return best
