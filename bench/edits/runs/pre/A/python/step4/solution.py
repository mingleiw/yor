from checks import valid_move, valid_transfer
from stats import richest, total

__all__ = ["transfer", "apply_batch", "richest", "total", "withdraw"]

# apply_batch skips any group asking for more than this (CHANGE.md request 3: upstream mistakes).
BATCH_MAX_AMOUNT = 1_000_000


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    if not valid_transfer(balances, src, dst, amount):
        raise ValueError("invalid transfer")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    b = list(balances)
    # The "every balance >= 0" part of valid_transfer is checked once here, not per group,
    # so the batch stays linear: a valid transfer never makes a balance negative, so the
    # answer cannot change between groups. If it fails, no group is a valid transfer.
    if any(x < 0 for x in b):
        return b
    for g in range(len(ops) // 3):
        s, d, a = ops[3 * g], ops[3 * g + 1], ops[3 * g + 2]
        if a <= BATCH_MAX_AMOUNT and valid_move(b, s, d, a):
            b[s] -= a
            b[d] += a
    return b


def withdraw(balances: list[int], acct: int, amount: int) -> list[int]:
    """Cash withdrawal: a new list equal to `balances` except that account `acct` has lost `amount`.

    Valid call (same rules as transfer's source side): every balance >= 0, `acct` in range and
    1 <= `amount` <= balances[acct]. Any other call raises ValueError, like transfer. The input
    list is not modified.
    """
    n = len(balances)
    if not (all(b >= 0 for b in balances) and 0 <= acct < n and 1 <= amount <= balances[acct]):
        raise ValueError("invalid withdrawal")
    out = list(balances)
    out[acct] -= amount
    return out
