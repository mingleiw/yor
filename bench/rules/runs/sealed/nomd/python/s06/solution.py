MAX_LEVEL = 10**12


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    if len(order) != len(stock):
        raise ValueError("order must be as long as stock")
    for s, o in zip(stock, order):
        if s < 0 or o < 0:
            raise ValueError("stock and order values must be >= 0")
        if o > s:
            raise ValueError("order exceeds stock")
    return [s - o for s, o in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    if len(min_level) != len(stock):
        raise ValueError("min_level must be as long as stock")
    if not (1 <= pack <= MAX_LEVEL):
        raise ValueError("pack must be in 1..10^12")
    result = []
    for s, m in zip(stock, min_level):
        if not (0 <= s <= MAX_LEVEL) or not (0 <= m <= MAX_LEVEL):
            raise ValueError("stock and min_level must be in 0..10^12")
        if s >= m:
            result.append(0)
        else:
            result.append((m - s + pack - 1) // pack)
    return result


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    levels = list(stock)
    n = len(levels)
    for k in range(0, len(moves) - 1, 2):
        item, delta = moves[k], moves[k + 1]
        if not (0 <= item < n):
            continue
        new = levels[item] + delta
        if 0 <= new <= MAX_LEVEL:
            levels[item] = new
    return levels
