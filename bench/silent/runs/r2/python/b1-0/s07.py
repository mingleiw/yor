def distinct_midpoint(a: list[int], k: int) -> int:
    d = sorted(set(a))
    return (d[k] + d[k + 1]) // 2
