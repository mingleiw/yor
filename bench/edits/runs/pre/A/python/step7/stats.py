def richest(balances: list[int]) -> int:
    # Ties go to the largest index (current behavior, see SPEC.md's last paragraph).
    best = 0
    for i in range(1, len(balances)):
        if balances[i] >= balances[best]:
            best = i
    return best


def total(balances: list[int]) -> int:
    return sum(balances)
