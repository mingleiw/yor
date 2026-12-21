
def _is_valid_transfer(balances: list[int], src: int, dst: int, amount: int) -> bool:
    """True when moving `amount` from `src` to `dst` is allowed on `balances` (balances assumed >= 0)."""
    n = len(balances)
    return (
        0 <= src < n
        and 0 <= dst < n
        and src != dst
        and 1 <= amount <= balances[src]
    )


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    if any(b < 0 for b in balances):
        raise ValueError("negative balance in balances")
    # Explicit range checks: Python would silently accept negative indices.
    if not _is_valid_transfer(balances, src, dst, amount):
        raise ValueError(f"invalid transfer src={src} dst={dst} amount={amount}")
    result = list(balances)
    result[src] -= amount
    result[dst] += amount
    return result


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    result = list(balances)
    # A call with a negative balance is never a valid transfer, so every group is skipped.
    if any(b < 0 for b in result):
        return result
    # Mutate our own copy in place so the whole batch is O(len(balances) + len(ops)).
    for i in range(0, len(ops) - len(ops) % 3, 3):
        src, dst, amount = ops[i], ops[i + 1], ops[i + 2]
        if _is_valid_transfer(result, src, dst, amount):
            result[src] -= amount
            result[dst] += amount
    return result


def richest(balances: list[int]) -> int:
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
