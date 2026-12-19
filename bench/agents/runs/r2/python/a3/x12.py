def min_raggedness(lens: list[int], width: int) -> int:
    n = len(lens)
    if n == 0:
        return 0
    if any(w > width for w in lens):
        return -1
    INF = float("inf")
    # dp[i] = min cost to lay out words i..n-1
    dp = [INF] * (n + 1)
    dp[n] = 0
    for i in range(n - 1, -1, -1):
        length = -1
        best = INF
        for j in range(i, n):
            length += lens[j] + 1
            if length > width:
                break
            if j == n - 1:
                cost = 0
            else:
                cost = (width - length) ** 2 + dp[j + 1]
            if cost < best:
                best = cost
        dp[i] = best
    return int(dp[0])
