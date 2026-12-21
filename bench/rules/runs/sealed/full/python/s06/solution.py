MAX_LEVEL = 10**12  # the most units an item can hold


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    """Return the stock left after an order; raise ValueError on a bad order."""
    if len(order) != len(stock):
        raise ValueError("order and stock have different lengths")
    for i, (have, want) in enumerate(zip(stock, order)):
        if have < 0 or want < 0:
            raise ValueError(f"negative number at item {i}")
        if want > have:
            raise ValueError(f"item {i}: order {want} exceeds stock {have}")
    return [have - want for have, want in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    """Return, per item, the fewest packs that bring it up to its min level."""
    if len(min_level) != len(stock):
        raise ValueError("min_level and stock have different lengths")
    if pack < 1:
        raise ValueError("pack must be at least 1")
    # Ceiling division in exact integer arithmetic.
    return [0 if have >= need else -((have - need) // pack)
            for have, need in zip(stock, min_level)]


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    """Return the levels after applying every valid (item, delta) pair in order."""
    levels = list(stock)
    n = len(levels)
    for k in range(0, len(moves) - 1, 2):
        item, delta = moves[k], moves[k + 1]
        if 0 <= item < n:
            new = levels[item] + delta
            if 0 <= new <= MAX_LEVEL:
                levels[item] = new
    return levels
