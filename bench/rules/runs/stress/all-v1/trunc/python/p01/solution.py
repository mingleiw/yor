
def _check_transfer(balances: list[int], src: int, dst: int, amount: int) -> None:
    """Raise ValueError if (src, dst, amount) is not a valid transfer on balances."""
    n = len(balances)
    if any(b < 0 for b in balances):
        raise ValueError("negative balance")
    # Negative indices are out of range too (no Python wrap-around).
    if not (0 <= src < n) or not (0 <= dst < n):
        raise ValueError("account out of range")
    if src == dst:
        raise ValueError("src == dst")
    if amount < 1:
        raise ValueError("amount < 1")
    if amount > balances[src]:
        raise ValueError("insufficient funds")


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    _check_transfer(balances, src, dst, amount)
    result = list(balances)
    result[src] -= amount
    result[dst] += amount
    return result


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    current = list(balances)
    for i in range(0, len(ops) - len(ops) % 3, 3):
        src, dst, amount = ops[i], ops[i + 1], ops[i + 2]
        try:
            current = transfer(current, src, dst, amount)
        except ValueError:
            continue
    return current


def richest(balances: list[int]) -> int:
    best = 0
    for i, b in enumerate(balances):
        if b > balances[best]:
            best = i
    return best
