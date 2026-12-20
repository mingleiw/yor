
_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1


def _int(v, name):
    if type(v) is not int:
        raise TypeError(f"{name} must be an int, got {type(v).__name__}")
    if not (_I64_MIN <= v <= _I64_MAX):
        raise ValueError(f"{name} out of 64-bit range: {v}")
    return v


def _list(v, name):
    if not isinstance(v, list):
        raise TypeError(f"{name} must be a list")
    return v


def ledger(n: int, cap: int, ops: list[int]) -> list[int]:
    _int(n, "n")
    _int(cap, "cap")
    _list(ops, "ops")
    if not (1 <= n <= 16):
        raise ValueError("n must be in 1..16")
    if cap < 0:
        raise ValueError("cap must be >= 0")
    if len(ops) % 3 != 0:
        raise ValueError("len(ops) must be a multiple of 3")
    if len(ops) > 1500:
        raise ValueError("len(ops) must be <= 1500")
    for i, v in enumerate(ops):
        _int(v, f"ops[{i}]")
    for t in range(0, len(ops), 3):
        op, x, y = ops[t], ops[t + 1], ops[t + 2]
        if op not in (1, 2, 3, 4):
            raise ValueError(f"triple {t // 3}: bad op {op}")
        if not (0 <= x < n):
            raise ValueError(f"triple {t // 3}: account x={x} out of range")
        if op in (1, 2) and y < 1:
            raise ValueError(f"triple {t // 3}: amount must be >= 1")
        if op == 3 and not (0 <= y < n):
            raise ValueError(f"triple {t // 3}: account y={y} out of range")
        if op == 4 and y != 0:
            raise ValueError(f"triple {t // 3}: freeze needs y == 0")
    bal = [0] * n
    frozen = [False] * n
    rejected = 0
    for t in range(0, len(ops), 3):
        op, x, y = ops[t], ops[t + 1], ops[t + 2]
        if op == 1:
            if frozen[x] or bal[x] + y > cap:
                rejected += 1
            else:
                bal[x] += y
        elif op == 2:
            if frozen[x] or bal[x] < y:
                rejected += 1
            else:
                bal[x] -= y
        elif op == 3:
            amt = bal[x] // 2
            if x == y or frozen[x] or frozen[y] or amt == 0 or bal[y] + amt > cap:
                rejected += 1
            else:
                bal[x] -= amt
                bal[y] += amt
        else:
            if frozen[x]:
                rejected += 1
            else:
                frozen[x] = True
    return bal + [rejected]
