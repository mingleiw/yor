from checks import valid_move, valid_transfer
from stats import richest, total

__all__ = ["transfer", "apply_one", "apply_batch", "richest", "total", "withdraw", "count_empty", "BadGroupError"]

# A batch group asking for more than this is bad: apply_batch raises, apply_one skips it.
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
    """One batch group, judged by the same rule as apply_batch (valid transfer, amount <= cap).

    Returns a new list: the balances with the transfer applied if the group is valid, an unchanged
    copy otherwise. Never raises (unlike apply_batch, which raises BadGroupError on a bad group;
    apply_one is used by other callers that rely on the skip behaviour, so it is kept).
    """
    b = list(balances)
    if any(x < 0 for x in b):
        return b
    _apply_group_in_place(b, src, dst, amount)
    return b


class BadGroupError(ValueError):
    """Raised by apply_batch for the first group it cannot apply.

    Attributes: `position` (0-based index of the group: the group is ops[3*position : 3*position+3]),
    `src`, `dst`, `amount` (the group's three numbers) and `reason` (why it is bad).
    A subclass of ValueError, so callers that already catch ValueError keep working.
    """

    def __init__(self, position: int, src: int, dst: int, amount: int, reason: str) -> None:
        self.position = position
        self.src = src
        self.dst = dst
        self.amount = amount
        self.reason = reason
        super().__init__(
            f"bad group at position {position} (ops[{3 * position}:{3 * position + 3}]): "
            f"src={src}, dst={dst}, amount={amount}: {reason}"
        )


def _group_problem(b: list[int], src: int, dst: int, amount: int) -> str | None:
    """Why the group cannot be applied to `b`, or None if it can. O(1); balances known >= 0."""
    if amount > BATCH_MAX_AMOUNT:
        return f"amount is more than the batch limit {BATCH_MAX_AMOUNT}"
    if valid_move(b, src, dst, amount):
        return None
    n = len(b)
    if not 0 <= src < n:
        return f"source account {src} does not exist ({n} accounts)"
    if not 0 <= dst < n:
        return f"destination account {dst} does not exist ({n} accounts)"
    if src == dst:
        return "source and destination are the same account"
    if amount < 1:
        return "amount must be at least 1"
    return f"amount is more than the source balance {b[src]}"


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    """Apply the complete groups of `ops` in order; raise BadGroupError at the first bad group.

    A bad group is one that is not a valid transfer on the balances at that moment, or whose amount
    is more than BATCH_MAX_AMOUNT. On error nothing is returned and `balances` is not modified.
    A trailing incomplete group (one or two numbers) is still ignored.
    """
    b = list(balances)
    groups = len(ops) // 3
    # The "every balance >= 0" part of valid_transfer is checked once here, not per group,
    # so the batch stays linear: a valid transfer never makes a balance negative, so the
    # answer cannot change between groups. If it fails, the first group is already bad.
    if groups and any(x < 0 for x in b):
        raise BadGroupError(0, ops[0], ops[1], ops[2], "a balance is negative")
    for g in range(groups):
        src, dst, amount = ops[3 * g], ops[3 * g + 1], ops[3 * g + 2]
        if amount <= BATCH_MAX_AMOUNT and valid_move(b, src, dst, amount):
            b[src] -= amount
            b[dst] += amount
        else:
            raise BadGroupError(g, src, dst, amount, _group_problem(b, src, dst, amount) or "invalid")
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


def count_empty(balances: list[int]) -> int:
    """How many accounts have a balance of 0. Does not modify `balances`."""
    return sum(1 for x in balances if x == 0)
