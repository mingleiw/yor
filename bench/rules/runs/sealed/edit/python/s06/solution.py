LIMIT = 10 ** 12


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    if len(order) != len(stock):
        raise ValueError("the order and the stock list have different lengths")
    for i in range(len(stock)):
        if stock[i] < 0 or order[i] < 0:
            raise ValueError(f"negative quantity for item {i}")
        if order[i] > stock[i]:
            raise ValueError(f"item {i}: the order asks for more than is in stock")
    return [s - o for s, o in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    out = []
    for s, m in zip(stock, min_level):
        # Below min_level: order up to at least twice min_level.
        out.append(0 if s >= m else (2 * m - s + pack - 1) // pack)
    return out


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    b = list(stock)
    n = len(b)
    for g in range(len(moves) // 2):
        item, delta = moves[2 * g], moves[2 * g + 1]
        if 0 <= item < n:
            v = b[item] + delta
            if 0 <= v <= LIMIT:
                b[item] = v
    return b
