
def _check_transfer(balances: list[int], src: int, dst: int, amount: int) -> None:
    """Raise ValueError unless (src, dst, amount) is a valid transfer on balances."""
    n = len(balances)
    # Explicit range checks: Python would otherwise accept negative indices.
    if not (0 <= src < n) or not (0 <= dst < n):
        raise ValueError(f"account out of range: src={src}, dst={dst}, accounts={n}")
    if src == dst:
        raise ValueError("src and dst must differ")
    if any(b < 0 for b in balances):
        raise ValueError("negative balance in balances")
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


HOUSE = 0  # account that collects the per-transfer fee in apply_batch
FEE = 1


def _refuse(src: int, dst: int, amount: int) -> None:
    """Log a refused batch group so on-call can see it (apply_batch only; transfer stays pure)."""
    print(f"REFUSED {src} {dst} {amount}")


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    result = list(balances)
    n = len(result)
    # A transfer is never valid while any balance is negative, and an applied
    # transfer never creates one, so one upfront check replaces a per-group scan.
    valid_input = all(b >= 0 for b in result)
    # One working copy mutated in place keeps this O(len(balances) + len(ops)).
    for i in range(0, len(ops) - 2, 3):
        src, dst, amount = ops[i], ops[i + 1], ops[i + 2]
        if not valid_input or not (0 <= src < n and 0 <= dst < n) or src == dst or amount < 1:
            _refuse(src, dst, amount)
            continue
        # Transfers touching the house account pay no fee.
        fee = 0 if HOUSE in (src, dst) else FEE
        if amount + fee > result[src]:
            _refuse(src, dst, amount)
            continue
        result[src] -= amount + fee
        result[dst] += amount
        result[HOUSE] += fee
    return result


def richest(balances: list[int]) -> int:
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
