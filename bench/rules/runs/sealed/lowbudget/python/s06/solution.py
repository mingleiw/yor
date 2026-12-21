MAX_LEVEL = 10**12


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    if len(order) != len(stock):
        raise ValueError("order and stock have different lengths")
    for s, o in zip(stock, order):
        if s < 0 or o < 0:
            raise ValueError("negative number in stock or order")
        if o > s:
            raise ValueError("order asks for more than is in stock")
    return [s - o for s, o in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    if len(min_level) != len(stock):
        raise ValueError("min_level and stock have different lengths")
    if pack < 1:
        raise ValueError("pack must be >= 1")
    # ceil((m - s) / pack) with integer math; 0 when already at or above min.
    return [0 if s >= m else (m - s + pack - 1) // pack for s, m in zip(stock, min_level)]


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    levels = list(stock)
    n = len(levels)
    for k in range(0, len(moves) - 1, 2):
        item, delta = moves[k], moves[k + 1]
        if 0 <= item < n:
            new = levels[item] + delta
            if 0 <= new <= MAX_LEVEL:
                levels[item] = new
    return levels
