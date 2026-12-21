MAX_LEVEL = 10**12  # the most units an item can hold


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    """Return the stock left after taking `order`; raise ValueError on a bad order."""
    if len(order) != len(stock):
        raise ValueError(f"order has {len(order)} lines but stock has {len(stock)} items")
    for i, (have, want) in enumerate(zip(stock, order)):
        if have < 0:
            raise ValueError(f"stock[{i}] is negative: {have}")
        if want < 0:
            raise ValueError(f"order[{i}] is negative: {want}")
        if want > have:
            raise ValueError(f"order[{i}] asks for {want} but only {have} in stock")
    return [have - want for have, want in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    """Return, per item, the fewest packs needed to reach min_level (0 if already there)."""
    if len(min_level) != len(stock):
        raise ValueError(f"min_level has {len(min_level)} entries but stock has {len(stock)}")
    if not 1 <= pack <= MAX_LEVEL:
        raise ValueError(f"pack must be in 1..{MAX_LEVEL}, got {pack}")
    for i, (have, need) in enumerate(zip(stock, min_level)):
        if not 0 <= have <= MAX_LEVEL:
            raise ValueError(f"stock[{i}] out of range: {have}")
        if not 0 <= need <= MAX_LEVEL:
            raise ValueError(f"min_level[{i}] out of range: {need}")
    # Ceiling division with exact integers: -(-shortfall // pack).
    return [-(-(need - have) // pack) if have < need else 0
            for have, need in zip(stock, min_level)]


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    """Return the levels after applying each valid (item, delta) pair in order."""
    levels = list(stock)
    n = len(levels)
    for k in range(0, len(moves) - 1, 2):
        item, delta = moves[k], moves[k + 1]
        if 0 <= item < n:
            new_level = levels[item] + delta
            if 0 <= new_level <= MAX_LEVEL:
                levels[item] = new_level
    return levels
