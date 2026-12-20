HOUSE = 0  # account that collects the batch fee
FEE = 1


def transfer(balances: list[int], src: int, dst: int, amount: int) -> list[int]:
    n = len(balances)
    if any(b < 0 for b in balances):
        raise ValueError("negative balance")
    if not (0 <= src < n and 0 <= dst < n) or src == dst:
        raise ValueError("bad account")
    if amount < 1 or amount > balances[src]:
        raise ValueError("bad amount")
    out = list(balances)
    out[src] -= amount
    out[dst] += amount
    return out


def apply_batch(balances: list[int], ops: list[int]) -> list[int]:
    b = list(balances)
    n = len(b)
    for g in range(len(ops) // 3):
        s, d, a = ops[3 * g], ops[3 * g + 1], ops[3 * g + 2]
        if not (0 <= s < n and 0 <= d < n and s != d and a >= 1):
            print(f"REFUSED {s} {d} {a}")
            continue
        fee = 0 if HOUSE in (s, d) else FEE
        if a + fee > b[s]:
            print(f"REFUSED {s} {d} {a}")
            continue
        b[s] -= a + fee
        b[d] += a
        b[HOUSE] += fee
    return b


def richest(balances: list[int]) -> int:
    best = 0
    for i in range(1, len(balances)):
        if balances[i] > balances[best]:
            best = i
    return best
