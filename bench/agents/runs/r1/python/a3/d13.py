def majority(a: list[int]) -> int:
    counts: dict[int, int] = {}
    for x in a:
        counts[x] = counts.get(x, 0) + 1
    n = len(a)
    for v, c in counts.items():
        if 2 * c > n:
            return v
    return -1
