def valid_move(balances: list[int], src: int, dst: int, amount: int) -> bool:
    """Accounts and amount part of the transfer check, in O(1).

    Assumes every balance is already known to be >= 0; valid_transfer adds that check.
    """
    n = len(balances)
    return 0 <= src < n and 0 <= dst < n and src != dst and 1 <= amount <= balances[src]


def valid_transfer(balances: list[int], src: int, dst: int, amount: int) -> bool:
    """True exactly when transfer(balances, src, dst, amount) is a valid call (SPEC.md)."""
    # min() scans in C, much faster than a Python-level all(); the >= 0 check itself is a hard
    # rule (RULES.md) and stays.
    return (not balances or min(balances) >= 0) and valid_move(balances, src, dst, amount)
