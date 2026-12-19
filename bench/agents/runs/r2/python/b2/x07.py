def kth_permutation(n: int, k: int) -> list[int]:
    fact = [1] * (n + 1)
    for i in range(1, n + 1):
        fact[i] = fact[i - 1] * i
    avail = list(range(1, n + 1))
    res: list[int] = []
    for i in range(n, 0, -1):
        f = fact[i - 1]
        idx = k // f
        k %= f
        res.append(avail.pop(idx))
    return res
