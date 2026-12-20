
def _valid(balances: list[int], src: int, dst: int, amount: int) -> bool:
    n = len(balances)
    return (
        0 <= src < n
        and 0 <= dst < n
        and src != dst
        and 1 <= amount <= balances[src]
    )


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    if not _valid(balances, src, dst, amount) or any(b < 0 for b in balances):
        raise ValueError("invalid transfer")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    out = list(balances)
    for i in range(0, len(ops) - 2, 3):
        src, dst, amount = ops[i], ops[i + 1], ops[i + 2]
        if _valid(out, src, dst, amount):
            out[src] -= amount
            out[dst] += amount
    return out


def richest(balances: list[int]) -> int:
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
