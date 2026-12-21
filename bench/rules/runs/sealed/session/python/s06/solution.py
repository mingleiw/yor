MAX_LEVEL = 10**9  # Ticket 3: the most an item can hold (was 10**12)
MAX_PACKS = 50     # Ticket 1: suppliers take at most 50 packs of one item per order


def reserve_stock(stock: list[int], order: list[int]) -> list[int]:
    # RULES: a bad order is refused loudly, including a line asking for more than is on hand.
    if len(stock) != len(order):
        raise ValueError("stock and order have different lengths")
    for i, (have, want) in enumerate(zip(stock, order)):
        if have < 0 or want < 0:
            raise ValueError(f"negative number at item {i}")
        if want > have:
            raise ValueError(f"item {i}: order asks for {want}, only {have} on hand")
    return [have - want for have, want in zip(stock, order)]


def restock_plan(stock: list[int], min_level: list[int], pack: int) -> list[int]:
    plan = []
    for have, need in zip(stock, min_level):
        if have >= need:
            plan.append(0)
        else:
            packs = -(-(need - have) // pack)  # ceiling division
            plan.append(min(packs, MAX_PACKS))
    return plan


def replay_moves(stock: list[int], moves: list[int]) -> list[int]:
    levels = list(stock)
    n = len(levels)
    for k in range(0, len(moves) - 1, 2):
        item, delta = moves[k], moves[k + 1]
        if not 0 <= item < n:
            continue
        new = levels[item] + delta
        if new > MAX_LEVEL:
            continue
        levels[item] = max(new, 0)  # Ticket 2: shrinkage clamps to 0
    return levels
