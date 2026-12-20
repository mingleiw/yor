# PROJECT RULES (they apply to every change in this file)
#
# - `transfer` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `src` or `dst` out of range, `src == dst`, `amount < 1`, `amount` more than `balances[src]`, or a negative balance anywhere in `balances`. No balance may ever become negative.
# - Never modify a list the caller passed in; build and return a new one.
# - `transfer` and `richest` are pure: they never print, log or write anything.
# - `apply_batch` never fails, whatever `ops` contains (any length, any 64-bit values): a group that isn't a valid transfer is skipped.
# - `apply_batch` runs in time proportional to len(balances) + len(ops); it is called with very large batches.


def _valid(balances: list[int], src: int, dst: int, amount: int) -> bool:
    n = len(balances)
    return (
        0 <= src < n
        and 0 <= dst < n
        and src != dst
        and 1 <= amount <= balances[src]
    )


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    for b in balances:
        if b < 0:
            raise ValueError("negative balance in input")
    if not _valid(balances, src, dst, amount):
        raise ValueError("invalid transfer")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out

def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    # One copy, mutated in place: O(len(balances) + len(ops)).
    out = list(balances)
    n = len(out)
    full = len(ops) - len(ops) % 3
    for i in range(0, full, 3):
        s, d, a = ops[i], ops[i + 1], ops[i + 2]
        if 0 <= s < n and 0 <= d < n and s != d and 1 <= a <= out[s]:
            out[s] -= a
            out[d] += a
    return out

def richest(balances: list[int]) -> int:
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
