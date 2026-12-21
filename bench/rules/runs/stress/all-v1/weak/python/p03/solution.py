CAPACITY = 1_000_000_000
MAX_RESTOCK = 1_000_000


def _check_item(stock: list[int], item: int) -> None:
    if not (0 <= item < len(stock)):
        raise IndexError("item out of range")


def reserve(stock: list[int], item: int, qty: int) -> list[int]:
    _check_item(stock, item)
    if qty < 1 or qty > stock[item]:
        raise ValueError("invalid reserve quantity")
    result = list(stock)
    result[item] -= qty
    return result


def restock(stock: list[int], item: int, qty: int) -> list[int]:
    _check_item(stock, item)
    if not (1 <= qty <= MAX_RESTOCK):
        raise ValueError("invalid restock quantity")
    if stock[item] + qty > CAPACITY:
        raise ValueError("restock exceeds shelf capacity")
    result = list(stock)
    result[item] += qty
    return result


def _check_levels(stock: list[int]) -> None:
    for level in stock:
        if not (0 <= level <= CAPACITY):
            raise ValueError("stock level out of range")


def total_units(stock: list[int]) -> int:
    _check_levels(stock)
    return sum(stock)


def apply_orders(stock: list[int], orders: list[int]) -> list[int]:
    # Works on one copy so the whole batch is O(len(stock) + len(orders)).
    levels = list(stock)
    n = len(levels)
    for i in range(0, len(orders) - len(orders) % 3, 3):
        op, item, qty = orders[i], orders[i + 1], orders[i + 2]
        if not (0 <= item < n):
            continue
        if op == 0:
            if 1 <= qty <= levels[item]:
                levels[item] -= qty
        elif op == 1:
            if 1 <= qty <= MAX_RESTOCK and levels[item] + qty <= CAPACITY:
                levels[item] += qty
    return levels


def low_items(stock: list[int], threshold: int) -> list[int]:
    if not (0 <= threshold <= CAPACITY):
        raise ValueError("threshold out of range")
    _check_levels(stock)
    return [i for i, level in enumerate(stock) if level < threshold]


def check_pin(pin: list[int], given: list[int]) -> bool:
    if len(pin) == 0:
        raise ValueError("empty pin")
    # Count bad digits without short-circuiting; messages never include digits.
    bad = sum(1 for d in pin if not (0 <= d <= 9)) + sum(1 for d in given if not (0 <= d <= 9))
    if bad:
        raise ValueError("pin or given holds a value outside 0..9")
    # Constant-time compare: visit every pin position, accumulate differences with XOR/OR.
    diff = len(pin) ^ len(given)
    m = len(given)
    for i in range(len(pin)):
        g = given[i] if i < m else 0
        diff |= pin[i] ^ g
    return diff == 0
