def perm_rank(p: list[int]) -> int:
    n = len(p)
    seen = [False] * (n + 1)
    for x in p:
        if not isinstance(x, int) or x < 1 or x > n or seen[x]:
            return -1
        seen[x] = True
    fact = [1] * (n + 1)
    for i in range(1, n + 1):
        fact[i] = fact[i - 1] * i
    used = [False] * (n + 1)
    rank = 0
    for i, x in enumerate(p):
        smaller = 0
        for v in range(1, x):
            if not used[v]:
                smaller += 1
        rank += smaller * fact[n - 1 - i]
        used[x] = True
    return rank
