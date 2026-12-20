def capped_stock_value(prices: list[int], cap: int, ops: list[int]) -> int:
    k = len(prices)
    stock = [0] * k
    for j in range(0, len(ops) - len(ops) % 3, 3):
        code, x, y = ops[j], ops[j + 1], ops[j + 2]
        if code == 1:
            stock[x] = min(cap, stock[x] + y)
        elif code == 2:
            if stock[x] >= y:
                stock[x] -= y
        elif code == 3:
            moved = min(stock[x], cap - stock[y])
            if moved > 0:
                stock[x] -= moved
                stock[y] += moved
    return sum(stock[i] * prices[i] for i in range(k))
