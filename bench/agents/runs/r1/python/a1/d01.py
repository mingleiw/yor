def second_largest(a: list[int]) -> int:
    if not a:
        return 0
    m = max(a)
    rest = [x for x in a if x < m]
    return max(rest) if rest else 0
