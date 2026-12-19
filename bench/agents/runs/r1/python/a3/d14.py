def trap_water(h: list[int]) -> int:
    n = len(h)
    if n == 0:
        return 0
    left = [0] * n
    right = [0] * n
    m = 0
    for i in range(n):
        m = max(m, h[i])
        left[i] = m
    m = 0
    for i in range(n - 1, -1, -1):
        m = max(m, h[i])
        right[i] = m
    return sum(min(left[i], right[i]) - h[i] for i in range(n))
