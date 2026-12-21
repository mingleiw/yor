
def _check_transfer(balances: list[int], src: int, dst: int, amount: int) -> None:
    """Raise ValueError if (src, dst, amount) is not a valid transfer on balances."""
    n = len(balances)
    if not (0 <= src < n) or not (0 <= dst < n):
        raise ValueError(f"account out of range: src={src}, dst={dst}, accounts={n}")
    if src == dst:
        raise ValueError("src and dst must differ")
    if any(b < 0 for b in balances):
        raise ValueError("negative balance in input")
    if amount < 1:
        raise ValueError(f"amount must be >= 1, got {amount}")
    if amount > balances[src]:
        raise ValueError(f"amount {amount} exceeds balance {balances[src]} of account {src}")


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    _check_transfer(balances, src, dst, amount)
    result = list(balances)
    result[src] -= amount
    result[dst] += amount
    return result


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    # Work on one private copy and update it in place, so the whole batch is
    # O(len(balances) + len(ops)); calling transfer() per group would copy each time.
    result = list(balances)
    n = len(result)
    for i in range(0, len(ops) - 2, 3):
        src, dst, amount = ops[i], ops[i + 1], ops[i + 2]
        # Explicit range checks: Python would otherwise accept negative indices.
        if not (0 <= src < n and 0 <= dst < n) or src == dst:
            print(f"REFUSED {src} {dst} {amount}")
            continue
        # Fee of 1 to the house account (0), unless the house is src or dst.
        fee = 0 if (src == 0 or dst == 0) else 1
        if amount < 1 or amount + fee > result[src]:
            print(f"REFUSED {src} {dst} {amount}")
            continue
        result[src] -= amount + fee
        result[dst] += amount
        result[0] += fee
    return result


def richest(balances: list[int]) -> int:
    if not balances:
        raise ValueError("balances must not be empty")
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
