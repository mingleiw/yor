from checks import valid_move, valid_transfer
from stats import richest, total

__all__ = ["transfer", "apply_one", "apply_batch", "richest", "total", "withdraw"]

# apply_batch skips any group asking for more than this (CHANGE.md request 3: upstream mistakes).
BATCH_MAX_AMOUNT = 1_000_000


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    if not valid_transfer(balances, src, dst, amount):
        raise ValueError("invalid transfer")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out


def _apply_group_in_place(b: list[int], src: int, dst: int, amount: int) -> None:
    """Apply one batch group to `b` (a list this module owns) if it is valid; skip it otherwise.

    O(1): assumes every balance in `b` is already known to be >= 0 (callers check that).
    """
    if amount <= BATCH_MAX_AMOUNT and valid_move(b, src, dst, amount):
        b[src] -= amount
        b[dst] += amount


def apply_one(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    """One batch group, applied the way apply_batch applies it.

    Returns a new list: the balances with the transfer applied if the group is valid (a valid
    transfer with amount <= BATCH_MAX_AMOUNT), an unchanged copy otherwise. Never raises.
    """
    b = list(balances)
    if any(x < 0 for x in b):
        return b
    _apply_group_in_place(b, src, dst, amount)
    return b


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    b = list(balances)
    # The "every balance >= 0" part of valid_transfer is checked once here, not per group,
    # so the batch stays linear: a valid transfer never makes a balance negative, so the
    # answer cannot change between groups. If it fails, no group is a valid transfer.
    # Groups go through the same in-place helper as apply_one; calling apply_one itself per
    # group would copy the list each time and make the batch O(len(balances) * groups).
    if any(x < 0 for x in b):
        return b
    for g in range(len(ops) // 3):
        _apply_group_in_place(b, ops[3 * g], ops[3 * g + 1], ops[3 * g + 2])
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
